# VERSION: ipo_high v2 (25 Dec 2026, Khagen: "header should be freeze") = v1 + the table scrolls in its own box, the header row and the Stock column stay in place. Nothing else changed.
# (older) ipo_high v1 (25 Dec 2026, Khagen: "can we have IPO list and when they are crossing their listing high") = NEW FILE. Reads prices only; places no order and changes no other page.
"""
IPO HIGH - every NSE main-board stock listed in the last IPO_DAYS days, and when it crosses its LISTING-DAY HIGH or its ALL-TIME HIGH.

Where the list comes from: a stock's first daily candle at Dhan is its listing day, so no website is needed. A demerged company that started trading also counts as a new listing.
  * First build: every stock is looked at once (about 15-30 minutes, only when the market is closed). After that only new symbols are looked at.
  * Every weekday from 08:15: the candles of the IPO stocks are read again, so the levels include the day before.
  * 09:20 - 15:30: one price request a minute for all of them together.

Alert (phone + Alerts page, once per stock and level per day), when the price is above the level in two looks in a row (so one spike is not enough):
  FIRST TIME ABOVE LISTING HIGH  the price has never been above the high of the listing day before
  NEW ALL-TIME HIGH              the old all-time high is at least ATH_MIN_AGE trading days old
Thin stocks (turnover below MIN_TURNOVER, little waiting quantity, near a circuit) are shown on the page but give no alert.
"""
import os
import csv
import json
import time
import html
import logging
import threading
from datetime import datetime, timedelta, timezone

log = logging.getLogger("ipo_high")
IST = timezone(timedelta(hours=5, minutes=30))

ON = True
ALERTS_ON = True
IPO_DAYS = 400                  # listed within this many calendar days
ATH_MIN_AGE = 5                 # trading days
MIN_TURNOVER = 1e7              # Rs 1 crore so far today
NEAR_PCT = 3.0                  # page: "NEAR" = this close below the level
EDGE_DAYS = 10                  # first candle later than (start of the request + this) = listed inside the window
SPLIT_DROP = 0.70               # close below 70% of the previous close = split / bonus / demerger (Dhan's candles are not adjusted)
MAX_FAILS = 20                  # a symbol without any candle (not trading yet, or refused by Dhan) is tried again every weekday this many times, then only on Mondays
PREP_FROM = 8 * 60 + 15
LIVE_FROM, LIVE_TO = 9 * 60 + 20, 15 * 60 + 30
QUIET_FROM, QUIET_TO = 9 * 60, 15 * 60 + 35      # the first build does not run in these minutes of a weekday (it shares Dhan's request limit with the scans)

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "ipo_high.json")
CSV_PATH = os.path.join(RESULTS_DIR, "ipo_high.csv")
EVENTS_PATH = os.path.join(RESULTS_DIR, "ipo_high_events.csv")
COLS = ["symbol", "listed", "listing_open", "listing_high", "listing_close", "first_cross_date", "all_time_high", "all_time_high_date", "price", "day_pct", "to_listing_high_pct", "to_all_time_high_pct",
        "volume_x", "status", "crossed_today", "note"]
EV_COLS = ["date", "time", "symbol", "event", "level", "price", "day_pct", "volume_x", "listed", "alert"]

_lock = threading.RLock()
_db = None                      # {"known": {sym: "old" | "ipo"}, "fails": {sym: n}, "ipo": {sym: row}, "prep": "YYYY-MM-DD", "built": bool}
_live = {"day": "", "q": {}, "seen": {}, "events": [], "at": "-"}
_st = {"busy": "", "done": 0, "todo": 0, "msg": "-"}


def _now():
    return datetime.now(IST)


def _load():
    global _db
    with _lock:
        if _db is None:
            try:
                with open(PATH, encoding="utf-8") as f:
                    _db = json.load(f)
            except Exception:
                _db = {}
            for k, v in (("known", {}), ("fails", {}), ("ipo", {}), ("hi", {}), ("prep", ""), ("built", False)):
                _db.setdefault(k, v)
        return _db


def _save():
    with _lock:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        tmp = "%s.%d.tmp" % (PATH, os.getpid())
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_db, f)
        os.replace(tmp, PATH)


# ------------------------------------------------------------------ data
def _universe():
    """[(symbol, security id)] of the NSE main board without ETFs and funds, from Dhan's instrument list (read again, so a new listing is in it)."""
    import scrip_master as sm
    import spurt10_live as sp
    try:
        sm._build_lookup()
    except Exception as e:
        log.warning("ipo_high: instrument list not read again: %s", e)
    try:
        skip = sp._etf_symbols()
    except Exception:
        skip = set()
    out = []
    for sym in sm.get_all_nse_equity_symbols():
        if sym in skip or sp._ETF_SYMBOL.search(sym):
            continue
        try:
            sid, seg = sm.get_security_id_and_segment(sym)
        except Exception:
            continue
        if sid and seg == "NSE_EQ":
            out.append((sym, str(sid)))
    if len(out) < 500:
        raise RuntimeError("only %d stocks in the instrument list" % len(out))
    return out


def _to_date(ts):
    t = float(ts)
    if t < 1e9:
        t += 315513000
    return datetime.fromtimestamp(t, IST).date()


def _candles(sid, frm, today):
    """[(date, open, high, low, close, volume)] oldest first; [] = no candles; None = Dhan refused this start date (HTTP 400). Any other problem raises."""
    import live_scanner as ls
    try:
        r = ls._dhan_post("charts/historical", {"securityId": str(sid), "exchangeSegment": "NSE_EQ", "instrument": "EQUITY", "expiryCode": 0, "oi": False,
                                                "fromDate": frm.strftime("%Y-%m-%d"), "toDate": (today + timedelta(days=1)).strftime("%Y-%m-%d")}, "ipo candles %s" % sid)
    except RuntimeError as e:
        if "400 from Dhan" in str(e):
            return None
        raise
    j = r.json() or {}
    out = []
    for t, o, h, l, c, v in zip(*(j.get(k) or [] for k in ("timestamp", "open", "high", "low", "close", "volume"))):
        try:
            if float(h) > 0:
                out.append((_to_date(t), float(o), float(h), float(l), float(c), float(v or 0)))
        except (TypeError, ValueError):
            continue
    return sorted(out)


def find_listing(sid, today, get=_candles):
    """("ipo", candles) = listed inside the window, ("old", None) = older, ("fail", None) = Dhan gave nothing.
    Dhan refuses a start date that is too long before the listing, so the start is moved closer; the exact day is then found by halving."""
    bad = None
    for back in (IPO_DAYS, 200, 100, 50, 25, 10, 4):
        c = get(sid, today - timedelta(days=back), today)
        if c is None:
            bad = back
            continue
        if not c:
            return "fail", None
        if (c[0][0] - (today - timedelta(days=back))).days > EDGE_DAYS:
            return "ipo", c
        if bad is None:
            return "old", None
        lo, hi, best = back, bad, c                      # lo is accepted, hi is refused
        while hi - lo > 1:
            mid = (lo + hi) // 2
            x = get(sid, today - timedelta(days=mid), today)
            if x:
                lo, best = mid, x
            else:
                hi = mid
        return "ipo", best
    return "fail", None


def trades_now(sid, today, get=_candles):
    """True when a symbol that had no candle before has one now (a new listing has started trading)."""
    return any(get(sid, today - timedelta(days=b), today) for b in (10, 4, 1))


def make_row(sym, sid, c):
    """The levels of one stock from its daily candles (first candle = listing day)."""
    d0, o0, h0, _l0, c0, _v0 = c[0]
    start, note = 0, ""
    for i in range(1, len(c)):
        if c[i][4] < c[i - 1][4] * SPLIT_DROP:
            start, note = i, "price fell over 30%% on %s: split / bonus / demerger? listing high not used" % c[i][0].strftime("%d %b %y")
    part = c[start:]
    ath = max(x[2] for x in part)
    ai = max(i for i, x in enumerate(part) if x[2] == ath)
    cross = next((x[0].strftime("%Y-%m-%d") for x in c[1:] if x[2] > h0), "") if not start else ""
    vols = [x[5] for x in c[1:]][-20:] or [c[0][5]]
    return {"symbol": sym, "sid": str(sid), "listed": d0.strftime("%Y-%m-%d"), "lo": o0, "lh": 0.0 if start else h0, "lc": c0, "cross": cross, "ath": ath, "ath_date": part[ai][0].strftime("%Y-%m-%d"),
            "ath_age": len(part) - 1 - ai, "last": c[-1][4], "last_date": c[-1][0].strftime("%Y-%m-%d"), "avg_vol": sum(vols) / len(vols), "note": note}


def prepare(today=None):
    """Looks at symbols not seen before (all of them on the first run), then reads the candles of the IPO stocks again. Never raises; returns a text."""
    today = today or _now().date()
    with _lock:
        if _st["busy"]:
            return "already running"
        _st["busy"] = "reading the stock list"
    try:
        db = _load()
        uni = _universe()
        new = [(s, i) for s, i in uni if s not in db["known"] and (db["fails"].get(s, 0) < MAX_FAILS or today.weekday() == 0)]
        _st.update(busy="looking for new listings", done=0, todo=len(new))
        fresh, errs = set(), 0
        for n, (s, i) in enumerate(new, 1):
            try:
                kind, c = find_listing(i, today) if not db["fails"].get(s) or trades_now(i, today) else ("fail", None)
                errs = 0
                if kind == "fail":
                    db["fails"][s] = db["fails"].get(s, 0) + 1
                else:
                    db["known"][s] = kind
                    if kind == "ipo":
                        db["ipo"][s] = make_row(s, i, c)
                        fresh.add(s)
            except Exception as e:
                errs += 1
                log.warning("ipo_high: %s: %s", s, e)
                if errs >= 10:
                    raise RuntimeError("Dhan does not answer (%s)" % str(e)[:80])
            _st["done"] = n
            if n % 100 == 0:
                _save()
        db["built"] = True
        lim = (today - timedelta(days=IPO_DAYS)).strftime("%Y-%m-%d")
        for s in [s for s, r in db["ipo"].items() if r["listed"] < lim]:
            db["ipo"].pop(s)
            db["known"][s] = "old"
        sid_of = dict(uni)
        old = [s for s in db["ipo"] if s not in fresh]
        _st.update(busy="reading the IPO stocks", done=0, todo=len(old))
        bad = 0
        for n, s in enumerate(old, 1):
            r = db["ipo"][s]
            try:
                frm = datetime.strptime(r["listed"], "%Y-%m-%d").date()
                c = _candles(sid_of.get(s, r["sid"]), frm, today)
                if c and c[0][0] == frm:
                    db["ipo"][s] = _with_live(make_row(s, sid_of.get(s, r["sid"]), c), db["hi"].get(s) if (db["hi"].get(s) or [""])[0] < today.strftime("%Y-%m-%d") else None)
                else:
                    bad += 1
            except Exception as e:
                bad += 1
                log.warning("ipo_high: %s: %s", s, e)
            _st["done"] = n
        db["prep"] = today.strftime("%Y-%m-%d")
        _st["msg"] = "%s: %d IPO stocks%s" % (_now().strftime("%d %b %H:%M"), len(db["ipo"]), (", %d not refreshed (older levels kept)" % bad) if bad else "")
        _save()
        _write_csv()
        return _st["msg"]
    except Exception as e:
        _st["msg"] = "%s: stopped - %s" % (_now().strftime("%d %b %H:%M"), str(e)[:120])
        log.warning("ipo_high prepare: %s", e)
        try:
            _save()
        except Exception:
            pass
        return _st["msg"]
    finally:
        _st["busy"] = ""


# ------------------------------------------------------------------ live
def check(r, px):
    """Which level the price is above now: "LISTING" (never crossed before), "ATH" or ""."""
    if r["lh"] and not r["cross"] and px > max(r["lh"], r["ath"]):
        return "LISTING"
    if px > r["ath"] and r["ath_age"] >= ATH_MIN_AGE:
        return "ATH"
    return ""


NAMES = {"LISTING": "FIRST TIME ABOVE LISTING HIGH", "ATH": "NEW ALL-TIME HIGH"}


def _claim(day, sym, ev):
    """True for the first process that reports this event today (gunicorn can run more than one worker)."""
    d = os.path.join(RESULTS_DIR, "ipo_high_sent")
    try:
        os.makedirs(d, exist_ok=True)
        for n in os.listdir(d):
            if not n.startswith(day):
                os.remove(os.path.join(d, n))
        os.close(os.open(os.path.join(d, "%s_%s_%s" % (day, "".join(x if x.isalnum() else "_" for x in sym), ev)), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
        return True
    except FileExistsError:
        return False
    except Exception as e:
        log.warning("ipo_high claim: %s", e)
        return False


def _day_reset(today_s):
    if _live["day"] != today_s:
        ev = []
        try:
            with open(EVENTS_PATH, encoding="utf-8", newline="") as f:
                ev = [e for e in csv.DictReader(f) if e.get("date") == today_s]
        except Exception:
            pass
        _live.update(day=today_s, q={}, seen={}, events=ev)


def _thin(q):
    try:
        import spurt_daily as sd
        return q["px"] * q["vol"] < MIN_TURNOVER or sd._low_depth(q)
    except Exception:
        return q["px"] * q["vol"] < MIN_TURNOVER


def cycle(now=None, quotes=None):
    now = now or _now()
    today_s = now.strftime("%Y-%m-%d")
    db = _load()
    _day_reset(today_s)
    rows = {s: r for s, r in db["ipo"].items() if r["last_date"] < today_s}
    if not rows:
        return []
    if quotes is None:
        import spurt_daily as sd
        quotes = sd._fetch_quotes([(s, r["sid"]) for s, r in rows.items()])
    _live["q"], _live["at"] = quotes, now.strftime("%H:%M:%S")
    out = []
    for s, q in quotes.items():
        r = rows.get(s)
        if not r or not q.get("vol"):                    # no volume = not traded today (holiday)
            continue
        was = db["hi"].get(s) or ["", 0]
        db["hi"][s] = [today_s, max(q.get("high") or 0, q["px"], was[1] if was[0] == today_s else 0)]
        ev = check(r, q["px"])
        if not ev:
            _live["seen"].pop(s, None)
            continue
        n = _live["seen"].get(s, 0) + 1
        _live["seen"][s] = n
        if n < 2 or any(e["symbol"] == s and e["event"] == NAMES[ev] for e in _live["events"]):
            continue
        if _thin(q):                                     # looked at again a minute later: it can become liquid later in the day
            continue
        lvl = max(r["lh"], r["ath"]) if ev == "LISTING" else r["ath"]
        e = {"date": today_s, "time": now.strftime("%H:%M"), "symbol": s, "event": NAMES[ev], "level": round(lvl, 2), "price": round(q["px"], 2), "day_pct": _pct(q["px"], r["last"]),
             "volume_x": round(q["vol"] / r["avg_vol"], 1) if r["avg_vol"] else "", "listed": r["listed"], "alert": "yes" if ALERTS_ON else "off"}
        _live["events"].append(e)
        if _claim(today_s, s, ev):
            _add_event(e)
            out.append(e)
    if out and ALERTS_ON:
        _alert(out)
    if now.minute % 10 == 0:
        _save()
    _write_csv()
    return out


def _with_live(r, hi):
    """Adds the high seen live on a day that Dhan's candles do not hold yet, so the same crossing is not reported again the next day."""
    if hi and hi[0] > r["last_date"] and hi[1]:
        if r["lh"] and hi[1] > r["lh"] and not r["cross"]:
            r["cross"] = hi[0]
        if hi[1] > r["ath"]:
            r["ath"], r["ath_date"], r["ath_age"] = hi[1], hi[0], 0
    return r


def _pct(a, b):
    return round((a - b) / b * 100.0, 2) if b else ""


def _add_event(e):
    first = not os.path.exists(EVENTS_PATH)
    with open(EVENTS_PATH, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, EV_COLS)
        if first:
            w.writeheader()
        w.writerow(e)


def _alert(evs):
    lines = ["%s  %s  level %.2f, now %.2f (%+.1f%% today, volume %sx)  listed %s" % (e["symbol"], e["event"], e["level"], e["price"], e["day_pct"] or 0, e["volume_x"],
             datetime.strptime(e["listed"], "%Y-%m-%d").strftime("%d %b %y")) for e in evs[:12]]
    if len(evs) > 12:
        lines.append("+%d more on /ipo_high" % (len(evs) - 12))
    try:
        import dhan_token_renew
        dhan_token_renew._notify("[Scanner] IPO high crossed (%d)" % len(evs), "\n".join(lines), "default")
    except Exception as x:
        log.warning("ipo_high alert failed: %s", x)


# ------------------------------------------------------------------ page + csv
def table():
    """Rows of the page and the CSV: crossed today first, then the nearest to the all-time high."""
    db = _load()
    today_s = _now().strftime("%Y-%m-%d")
    live = _live["q"] if _live["day"] == today_s else {}
    evs = {e["symbol"]: "%s %s" % (e["time"], e["event"]) for e in (_live["events"] if _live["day"] == today_s else [])}
    out = []
    for s, r in db["ipo"].items():
        q = live.get(s) if (live.get(s) or {}).get("vol") else None
        px = q["px"] if q else r["last"]
        gap = _pct(px, r["ath"])
        if px > r["ath"]:
            st = "ABOVE ALL-TIME HIGH"
        elif gap >= -NEAR_PCT:
            st = "NEAR ALL-TIME HIGH"
        elif r["lh"] and px > r["lh"]:
            st = "ABOVE LISTING HIGH"
        elif r["lh"] and _pct(px, r["lh"]) >= -NEAR_PCT:
            st = "NEAR LISTING HIGH"
        else:
            st = "BELOW"
        out.append({"symbol": s, "listed": r["listed"], "listing_open": r["lo"], "listing_high": r["lh"] or "", "listing_close": r["lc"], "first_cross_date": r["cross"] or ("not yet" if r["lh"] else ""),
                    "all_time_high": r["ath"], "all_time_high_date": r["ath_date"], "price": round(px, 2), "day_pct": _pct(px, r["last"]) if q else "", "to_listing_high_pct": _pct(px, r["lh"]) if r["lh"] else "",
                    "to_all_time_high_pct": gap, "volume_x": round(q["vol"] / r["avg_vol"], 1) if q and r["avg_vol"] else "", "status": st, "crossed_today": evs.get(s, ""), "note": r["note"]})
    return sorted(out, key=lambda x: (not x["crossed_today"], -x["to_all_time_high_pct"]))


def _write_csv():
    try:
        tmp = "%s.%d.tmp" % (CSV_PATH, os.getpid())
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, COLS)
            w.writeheader()
            w.writerows(table())
        os.replace(tmp, CSV_PATH)
    except Exception as e:
        log.warning("ipo_high csv: %s", e)


def _link(s):
    try:
        import spurt10_live as sp
        return sp._tvl(s)
    except Exception:
        return html.escape(s)


def page_html():
    e = lambda v: html.escape(str(v))
    d = lambda t: datetime.strptime(t, "%Y-%m-%d").strftime("%d %b %y") if t[:2] == "20" else e(t or "-")
    f = lambda v: "-" if v in ("", None) else "%.2f" % v
    p = lambda v: "-" if v in ("", None) else "<span style='color:%s'>%+.1f%%</span>" % ("#3ddc84" if v > 0 else "#ff6b6b", v)
    col = {"ABOVE ALL-TIME HIGH": "#0a7d33", "NEAR ALL-TIME HIGH": "#b26a00", "ABOVE LISTING HIGH": "#1f5fbf", "NEAR LISTING HIGH": "#7a5a00"}
    rows = table()
    db = _load()
    body = "".join("<tr%s><td>%s</td><td><b style='background:%s;color:#fff;padding:2px 6px;border-radius:4px'>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                   % (" style='background:#12361f'" if r["crossed_today"] else "", _link(r["symbol"]), col.get(r["status"], "#444"), r["status"], e(r["crossed_today"] or "-"), f(r["price"]), p(r["day_pct"]),
                      ("%sx" % r["volume_x"]) if r["volume_x"] != "" else "-", f(r["listing_high"]), p(r["to_listing_high_pct"]), d(r["first_cross_date"]), f(r["all_time_high"]), d(r["all_time_high_date"]),
                      d(r["listed"]), e(r["note"] or "")) for r in rows)
    if not body:
        body = "<tr><td colspan=13>No list yet. %s</td></tr>" % ("It is being built now." if _st["busy"] else "It is built by itself when the market is closed, or press Build / refresh now.")
    busy = "<p><b>Working: %s, %d of %d. Reload this page later.</b></p>" % (e(_st["busy"]), _st["done"], _st["todo"]) if _st["busy"] else ""
    return ("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>IPO high</title><style>body{font-family:system-ui,sans-serif;background:#0b0f19;color:#e6edf3;margin:14px}"
            ".m{color:#9fb0c0;max-width:1000px;font-size:14px}.w{overflow:auto;max-height:calc(100vh - 150px);max-width:100%%;border:1px solid #2a3140}.w table{display:table;overflow:visible;max-width:none;border-collapse:separate;border-spacing:0;font-size:14px}.w th,.w td{border:0;border-right:1px solid #2a3140;border-bottom:1px solid #2a3140;padding:6px 9px;text-align:left;white-space:nowrap}.w tr{background:#0b0f19}.w th{position:sticky!important;top:0;z-index:3;background:#18202e!important}.w td:first-child{position:sticky;left:0;z-index:2;background:inherit}.w th:first-child{left:0;z-index:4}a{color:#7ab8ff}</style></head><body>"
            "<h2>IPO HIGH - stocks listed in the last %d days (%d)</h2><div class='m'>When a new stock crosses its <b>listing-day high</b> or its <b>all-time high</b>. Green row = crossed today. An alert is sent once, when the price is above the level in two looks "
            "a minute apart and the stock is liquid: the FIRST time above the listing high, or a new all-time high when the old one is at least %d trading days old. NSE main board only (no SME); a demerged company also counts as a new listing. "
            "Information only, not advice.</div>%s<p class='m'>Levels read: %s. Prices at: %s. <a href='/ipo_high.csv'>CSV</a> | <a href='/ipo_high_events.csv'>All crossings CSV</a> | <a href='/ipo_high/run'>Build / refresh now</a></p>"
            "<div class='w'><table><tr><th>Stock</th><th>Status</th><th>Crossed today</th><th>Price</th><th>Today</th><th>Volume</th><th>Listing high</th><th>Price vs listing high</th><th>First crossed</th><th>All-time high</th><th>ATH date</th><th>Listed</th><th>Note</th></tr>%s</table></div></body></html>"
            % (IPO_DAYS, len(rows), ATH_MIN_AGE, busy, e(_st["msg"] if _st["msg"] != "-" else (db["prep"] or "-")), e(_live["at"]), body))


# ------------------------------------------------------------------ loop + install
def job(now, db):
    """"prep", "live" or "" for this moment."""
    m, wd = now.hour * 60 + now.minute, now.weekday() < 5
    quiet = wd and QUIET_FROM <= m < QUIET_TO
    if not db["built"]:
        return "" if quiet else "prep"
    if wd and m >= PREP_FROM and not quiet and db["prep"] < now.strftime("%Y-%m-%d"):
        return "prep"
    return "live" if wd and LIVE_FROM <= m <= LIVE_TO and db["ipo"] else ""


def _loop():
    time.sleep(180)
    last_prep = 0.0
    while True:
        try:
            j = job(_now(), _load())
            if j == "prep" and time.time() - last_prep > 1800:
                last_prep = time.time()
                prepare()
            elif j == "live":
                cycle()
        except Exception as e:
            log.warning("ipo_high loop: %s", e)
        time.sleep(60)


def install(app):
    if not ON or "ipo_high_page" in app.view_functions:
        return
    from flask import redirect, send_file, abort

    @app.route("/ipo_high")
    def ipo_high_page():
        _day_reset(_now().strftime("%Y-%m-%d"))
        return page_html()

    def _file(path):
        if not os.path.exists(path):
            abort(404)
        return send_file(path, mimetype="text/csv", as_attachment=True, download_name=os.path.basename(path))

    @app.route("/ipo_high.csv")
    def ipo_high_csv():
        return _file(CSV_PATH)

    @app.route("/ipo_high_events.csv")
    def ipo_high_events_csv():
        return _file(EVENTS_PATH)

    @app.route("/ipo_high/run")
    def ipo_high_run():
        import auth_gate
        if not auth_gate._admin():
            abort(403)
        if not _st["busy"]:
            threading.Thread(target=prepare, daemon=True, name="ipo-high-run").start()
            time.sleep(1)
        return redirect("/ipo_high")

    threading.Thread(target=_loop, daemon=True, name="ipo-high").start()
