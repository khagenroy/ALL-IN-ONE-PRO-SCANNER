# -*- coding: utf-8 -*-
# VERSION: scanner_paper v3 (8 Dec 2026) = v2 + record() can take a swing trade outside market hours (used by swing_combo.py for the daily signals after the close).
# (older) VERSION: scanner_paper v2 (8 Dec 2026) = v1 + every INTRADAY paper trade is still squared off at 15:10, but the stock is FOLLOWED for the next 3 trading days and a daily row is filled (close / best / worst move in the trade's direction); table on the page + /scanner_paper_follow.csv.
# (older) scanner_paper v1 (8 Dec 2026) = NEW FILE. Paper trading INSIDE the scanner, so the Dhan bridge is not needed for it.
"""
scanner_paper.py - PAPER TRADING of every scanner signal, inside ALL-IN-ONE-PRO-SCANNER   (page: /scanner_paper   csv: /scanner_paper.csv)

WHAT IT DOES
  Every signal the scanner used to send to the Dhan bridge (scanner_trade, early_follow, swing_page, plan_page ... all of them) is caught on its way out
  and taken as a PAPER trade instead: nothing is sent to the bridge, no real order exists anywhere. The senders are not changed - they think the bridge
  said "OK" - so the scanner works the same with the bridge suspended.

HOW A PAPER TRADE RUNS
  entry   at the price the signal carried (BUY or SELL as the signal says).
  size    quantity = RISK_RS / (distance entry to stop loss), at least 1 share.
  exits   followed on closed 5-minute candles (Dhan data) until:
            stop loss      -> whole position out at the stop (a gap through the stop fills at the candle open, worse than the stop)
            target 1       -> half the quantity out at T1, the stop moves to the entry price (breakeven)
            target 2       -> the rest out at T2
            back to entry  -> after T1 the rest out at the entry price
          if a stop and a target fall in the same 5-minute candle the STOP is counted first (pessimistic).
          INTRADAY trades are closed at 15:10 IST at the last price. SWING trades (the swing buys) are carried over the days, no square-off,
          and closed at the last price after SWING_MAX_DAYS days.
          T1 / T2 are the signal's own; when a signal has none they are 1R and 2R of the stop distance.
  costs   a flat % of the traded value (brokerage + taxes estimate) is deducted, higher for swing (delivery).
  one open paper trade per stock at a time; the same signal for the same stock on the same day is taken once.

FOLLOW-UP OF INTRADAY SIGNALS (v2)
  The trade itself still ends at 15:10. After that the stock is only WATCHED for the next FOLLOW_DAYS trading days (no trade, no stop): once a day (after the close)
  the day's close, best and worst price are written as % of the entry price in the trade's direction (+ = went the signal's way) and the close in R (1R = entry-to-stop distance).
  So you can see what the signals do on the following days. File: results/scanner_paper_follow.csv (and /scanner_paper_follow.csv).

Defaults live here (no Render setting needed). Data: results/scanner_paper_open.json and results/scanner_paper_trades.csv
(the results folder sits on the Render disk when a disk is attached, so redeploys keep it).
"""
import os
import json
import time
import logging
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

log = logging.getLogger("scanner_paper")
IST = ZoneInfo("Asia/Kolkata")

ENABLED = True              # False = signals are sent to the bridge again, as before
RISK_RS = 1000.0            # virtual risk per trade (quantity = RISK_RS / stop distance)
COST_INTRA = 0.05           # % of traded value, intraday
COST_SWING = 0.15           # % of traded value, swing / delivery
SQ_MIN = 15 * 60 + 10       # 15:10 IST intraday square-off
SWING_MAX_DAYS = 10
BRIDGE_HOST = "dhan-bridge-tv.onrender.com"
LOOP_SEC = 60
FOLLOW_DAYS = 3

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
OPEN_PATH = os.path.join(RESULTS_DIR, "scanner_paper_open.json")
CSV_PATH = os.path.join(RESULTS_DIR, "scanner_paper_trades.csv")
FOLLOW_CSV_PATH = os.path.join(RESULTS_DIR, "scanner_paper_follow.csv")
COLS = ["date", "symbol", "signal", "product", "tf", "side", "entry_time", "entry", "sl", "t1", "t2", "qty", "exit_reason", "t1_hit",
        "exit_date", "exit_time", "exit_price", "gross_pnl", "cost", "net_pnl", "r_multiple", "days_held"]

_lock = threading.RLock()
_started = False


# ------------------------------------------------------------------ storage
def _load():
    try:
        if os.path.exists(OPEN_PATH):
            with open(OPEN_PATH) as f:
                d = json.load(f)
            if isinstance(d, dict):
                d.setdefault("follow", [])
                return d
    except Exception as e:
        log.warning("scanner_paper: could not read open trades (%s)", e)
    return {"open": [], "seen": [], "follow": []}


def _save(d):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        tmp = OPEN_PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump(d, f)
        os.replace(tmp, OPEN_PATH)
    except Exception as e:
        log.warning("scanner_paper: could not save (%s)", e)


def _append_closed(row):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    new_file = not os.path.exists(CSV_PATH)
    pd.DataFrame([row], columns=COLS).to_csv(CSV_PATH, mode="a", header=new_file, index=False)


def _num(v):
    try:
        x = float(v)
        return x if x == x else None
    except Exception:
        return None


def _now():
    return datetime.now(IST)


def _key(day, mn):
    return datetime.strptime(day, "%Y-%m-%d").toordinal() * 1440 + mn


# ------------------------------------------------------------------ open
def record(url, payload, any_time=False):
    """Takes one signal that was on its way to the bridge as a paper trade. Never raises. Returns a short text."""
    try:
        sym = str(payload.get("symbol") or "").strip().upper()
        side = str(payload.get("side") or "").strip().lower()
        entry, sl = _num(payload.get("price")), _num(payload.get("sl"))
        if not sym or side not in ("buy", "sell") or not entry or not sl or entry <= 0:
            return "paper: signal had no symbol/side/price/sl - not taken"
        buy = side == "buy"
        risk = (entry - sl) if buy else (sl - entry)
        if risk <= 0:
            return "paper: stop is on the wrong side of the entry - not taken"
        t1, t2 = _num(payload.get("t1")), _num(payload.get("t2"))
        if t1 is None or (t1 <= entry if buy else t1 >= entry):
            t1 = entry + risk if buy else entry - risk
        if t2 is None or (t2 <= t1 if buy else t2 >= t1):
            t2 = entry + 2 * risk if buy else entry - 2 * risk
        product = "swing" if "/swing_buy/" in str(url) else "intraday"
        label = str(payload.get("signal") or payload.get("type") or "signal")
        now = _now()
        day = now.strftime("%Y-%m-%d")
        mn = now.hour * 60 + now.minute
        if not (any_time and product == "swing") and (now.weekday() >= 5 or mn < 9 * 60 + 15 or mn > 15 * 60 + 30 or (product == "intraday" and mn >= SQ_MIN)):
            return "paper: market closed (or past the 15:10 intraday cut-off) - not taken"
        qty = max(int(RISK_RS // risk), 1)
        with _lock:
            d = _load()
            sk = "%s|%s|%s|%s" % (day, sym, label, side)
            if any(t["symbol"] == sym for t in d["open"]):
                return "paper: %s already has an open paper trade - skipped" % sym
            if sk in d["seen"]:
                return "paper: same signal for %s already taken today - skipped" % sym
            d["seen"] = (d["seen"] + [sk])[-3000:]
            d["open"].append({
                "date": day, "symbol": sym, "signal": label, "product": product, "tf": payload.get("tf") or "", "side": "BUY" if buy else "SELL",
                "entry_time": now.strftime("%H:%M"), "entry": entry, "sl": sl, "sl_cur": sl, "t1": t1, "t2": t2, "qty": qty, "q_left": qty,
                "t1_hit": False, "realized": 0.0, "last_key": _key(day, mn - mn % 5), "last_price": entry,
            })
            _save(d)
        log.info("scanner_paper: opened %s %s %s qty %s", "BUY" if buy else "SELL", sym, label, qty)
        return "paper trade opened"
    except Exception as e:
        log.warning("scanner_paper record failed: %s", e)
        return "paper: error"


# ------------------------------------------------------------------ follow
def _close(t, reason, exit_price, day, hhmm):
    qty, entry = t["qty"], t["entry"]
    sgn = 1.0 if t["side"] == "BUY" else -1.0
    gross = t["realized"] + sgn * (exit_price - entry) * t["q_left"]
    avg_exit = entry + sgn * gross / qty if qty else exit_price
    pct = COST_SWING if t["product"] == "swing" else COST_INTRA
    cost = (entry * qty + abs(avg_exit) * qty) * pct / 100.0
    net = gross - cost
    risk_total = abs(entry - t["sl"]) * qty
    held = max(_key(day, 0) // 1440 - _key(t["date"], 0) // 1440, 0)
    return {
        "date": t["date"], "symbol": t["symbol"], "signal": t["signal"], "product": t["product"], "tf": t["tf"], "side": t["side"],
        "entry_time": t["entry_time"], "entry": round(entry, 2), "sl": round(t["sl"], 2), "t1": round(t["t1"], 2), "t2": round(t["t2"], 2), "qty": qty,
        "exit_reason": reason, "t1_hit": "yes" if t["t1_hit"] else "no", "exit_date": day, "exit_time": hhmm, "exit_price": round(avg_exit, 2),
        "gross_pnl": round(gross, 2), "cost": round(cost, 2), "net_pnl": round(net, 2),
        "r_multiple": round(net / risk_total, 2) if risk_total else None, "days_held": held,
    }


def advance(t, bars):
    """bars = [(day 'YYYY-MM-DD', start_min, open, high, low, close), ...] oldest first. Returns the closed row or None (t updated in place)."""
    buy = t["side"] == "BUY"
    for (day, mn, o, h, l, c) in bars:
        k = _key(day, mn)
        if k <= t["last_key"]:
            continue
        hhmm = "%02d:%02d" % ((mn + 5) // 60, (mn + 5) % 60)
        if t["product"] == "intraday" and (day != t["date"] or mn >= SQ_MIN):
            break                                           # intraday: nothing after 15:10 of its own day
        if t["product"] == "swing" and _key(day, 0) // 1440 - _key(t["date"], 0) // 1440 > SWING_MAX_DAYS:
            return _close(t, "MAX HOLD %d DAYS" % SWING_MAX_DAYS, t["last_price"], day, hhmm)
        t["last_key"] = k
        t["last_price"] = c
        sl = t["sl_cur"]
        hit_sl = (l <= sl) if buy else (h >= sl)
        if hit_sl:                                           # stop first; a gap through it fills at the open
            fill = min(sl, o) if buy else max(sl, o)
            return _close(t, "STOP LOSS" if not t["t1_hit"] else "BACK TO ENTRY (after T1)", fill, day, hhmm)
        if not t["t1_hit"]:
            if (h >= t["t1"]) if buy else (l <= t["t1"]):
                q1 = t["qty"] // 2
                fill = max(t["t1"], o) if buy else min(t["t1"], o)
                t["realized"] += (1.0 if buy else -1.0) * (fill - t["entry"]) * q1
                t["q_left"] -= q1
                t["t1_hit"] = True
                t["sl_cur"] = t["entry"]
        if t["t1_hit"] and ((h >= t["t2"]) if buy else (l <= t["t2"])):
            fill = max(t["t2"], o) if buy else min(t["t2"], o)
            return _close(t, "TARGET 2", fill, day, hhmm)
    return None


def _fetch5(sym):
    """Closed 5-minute candles of one stock (today and the day before) from Dhan. None on any problem."""
    try:
        import live_scanner as ls
        from scrip_master import get_security_id_and_segment
        sid, seg = get_security_id_and_segment(sym)
        if not sid:
            return None
        as_of = pd.Timestamp(datetime.utcnow())
        df = ls.fetch_intraday_history(sid, seg or "NSE_EQ", 5, 12)
        return ls.drop_forming_bars(df, 5, as_of)
    except Exception as e:
        log.debug("scanner_paper fetch %s failed: %s", sym, e)
        return None


def _bars(df):
    out = []
    if df is None or not len(df):
        return out
    for ts, r in df.iterrows():
        ti = pd.Timestamp(ts) + pd.Timedelta(minutes=330)
        out.append((ti.strftime("%Y-%m-%d"), ti.hour * 60 + ti.minute, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    out.sort(key=lambda b: (b[0], b[1]))
    return out


def _to_follow(d, t, res):
    """An intraday trade just ended: from now on only watch the stock for the next days."""
    try:
        if t.get("product") != "intraday":
            return
        d.setdefault("follow", []).append({
            "date": t["date"], "symbol": t["symbol"], "signal": t["signal"], "side": t["side"], "entry": t["entry"], "sl": t["sl"],
            "exit_reason": res["exit_reason"], "r_today": res["r_multiple"], "days": [], "done": False, "last_run": ""})
        d["follow"] = d["follow"][-1500:]
    except Exception as e:
        log.warning("scanner_paper follow add failed: %s", e)


def _write_follow_csv(d):
    try:
        cols = ["date", "symbol", "signal", "side", "entry", "sl", "exit_reason", "r_today"]
        for i in range(1, FOLLOW_DAYS + 1):
            cols += ["day%d_date" % i, "day%d_close_pct" % i, "day%d_best_pct" % i, "day%d_worst_pct" % i, "day%d_close_R" % i]
        rows = []
        for f in d.get("follow", []):
            r = {c: f.get(c) for c in cols[:8]}
            for i, x in enumerate(f["days"][:FOLLOW_DAYS], 1):
                r.update({"day%d_date" % i: x["day"], "day%d_close_pct" % i: x["close"], "day%d_best_pct" % i: x["best"], "day%d_worst_pct" % i: x["worst"], "day%d_close_R" % i: x["closeR"]})
            rows.append(r)
        if rows:
            os.makedirs(RESULTS_DIR, exist_ok=True)
            pd.DataFrame(rows, columns=cols).to_csv(FOLLOW_CSV_PATH, index=False)
    except Exception as e:
        log.warning("scanner_paper follow csv failed: %s", e)


def update_follow(fetch5=None, force=False):
    """Once a day after the close: fills the next unfilled day of every followed stock. Never raises."""
    try:
        with _lock:
            d = _load()
            now = _now()
            today = now.strftime("%Y-%m-%d")
            mins = now.hour * 60 + now.minute
            fetch5 = fetch5 or _fetch5
            changed = False
            for f in d["follow"]:
                if f.get("done") or f.get("last_run") == today:
                    continue
                try:
                    bars = _bars(fetch5(f["symbol"]))
                    by = {}
                    for (day, mn, o, h, l, c) in bars:
                        if day <= f["date"]:
                            continue
                        if day == today and mins < 15 * 60 + 35 and not force:
                            continue                         # today is not finished yet
                        by.setdefault(day, []).append((mn, h, l, c))
                    buy = f["side"] == "BUY"
                    sg = 1.0 if buy else -1.0
                    e = f["entry"]
                    risk = abs(e - f["sl"]) or 1.0
                    days = []
                    for day in sorted(by)[:FOLLOW_DAYS]:
                        v = sorted(by[day])
                        hi, lo, cl = max(x[1] for x in v), min(x[2] for x in v), v[-1][3]
                        best, worst = (hi, lo) if buy else (lo, hi)
                        days.append({"day": day, "close": round(sg * (cl - e) / e * 100, 2), "best": round(sg * (best - e) / e * 100, 2),
                                     "worst": round(sg * (worst - e) / e * 100, 2), "closeR": round(sg * (cl - e) / risk, 2)})
                    if days != f["days"]:
                        f["days"] = days
                        changed = True
                    f["last_run"] = today
                    if len(days) >= FOLLOW_DAYS:
                        f["done"] = True
                except Exception as ex:
                    log.warning("scanner_paper follow %s failed: %s", f.get("symbol"), ex)
            if changed or force:
                _write_follow_csv(d)
            _save(d)
    except Exception as e:
        log.warning("scanner_paper update_follow failed: %s", e)


def update(fetch5=None):
    """Moves every open paper trade forward and closes the finished ones. Never raises."""
    try:
        with _lock:
            d = _load()
            if not d["open"]:
                return
            fetch5 = fetch5 or _fetch5
            now = _now()
            today = now.strftime("%Y-%m-%d")
            mins = now.hour * 60 + now.minute
            keep = []
            for t in d["open"]:
                try:
                    if t["product"] == "intraday" and t["date"] != today:     # left over (service was down at 15:10)
                        _r = _close(t, "EOD (carried over)", t["last_price"], t["date"], "15:10")
                        _append_closed(_r)
                        _to_follow(d, t, _r)
                        continue
                    res = advance(t, _bars(fetch5(t["symbol"])))
                    if res is None and t["product"] == "intraday" and mins >= SQ_MIN:
                        res = _close(t, "SQUARE-OFF 15:10", t["last_price"], today, "15:10")
                    if res is not None:
                        _append_closed(res)
                        _to_follow(d, t, res)
                        log.info("scanner_paper: %s closed %s net %s", t["symbol"], res["exit_reason"], res["net_pnl"])
                    else:
                        keep.append(t)
                except Exception as e:
                    log.warning("scanner_paper: could not update %s: %s", t.get("symbol"), e)
                    keep.append(t)
            d["open"] = keep
            _save(d)
    except Exception as e:
        log.warning("scanner_paper update failed: %s", e)


def _loop():
    while True:
        try:
            n = _now()
            m = n.hour * 60 + n.minute
            if n.weekday() < 5 and (9 * 60 + 15) <= m <= (15 * 60 + 40):
                update()
            if n.weekday() < 5 and (15 * 60 + 35) <= m <= (15 * 60 + 50):
                update_follow()
        except Exception as e:
            log.warning("scanner_paper loop: %s", e)
        time.sleep(LOOP_SEC)


# ------------------------------------------------------------------ catching the bridge posts
class _Resp(object):
    status_code = 200
    ok = True
    content = b""
    text = '{"status":"paper_trade_in_scanner"}'

    def json(self):
        return {"status": "paper_trade_in_scanner"}

    def raise_for_status(self):
        return None


def install(app=None):
    """Starts the follow-up thread, catches the posts to the bridge, and (when app is given) adds /scanner_paper and /scanner_paper.csv."""
    global _started
    try:
        if not ENABLED:
            return
        import requests
        if not getattr(requests.post, "_sp_wrapped", False):
            orig = requests.post

            def post(url, *a, **kw):
                try:
                    u = str(url)
                    if BRIDGE_HOST in u and ("/webhook/" in u or "/swing_buy/" in u) and isinstance(kw.get("json"), dict):
                        record(u, kw["json"])
                        return _Resp()
                except Exception:
                    pass
                return orig(url, *a, **kw)
            post._sp_wrapped = True
            requests.post = post
        if not _started:
            _started = True
            threading.Thread(target=_loop, daemon=True, name="scanner-paper").start()
        if app is not None and not any(r.rule == "/scanner_paper" for r in app.url_map.iter_rules()):
            app.add_url_rule("/scanner_paper", "scanner_paper_page", lambda: page_html())
            app.add_url_rule("/scanner_paper.csv", "scanner_paper_csv", _csv)
            app.add_url_rule("/scanner_paper_follow.csv", "scanner_paper_follow_csv", _follow_csv)
    except Exception as e:
        log.warning("scanner_paper install failed: %s", e)


def _csv():
    from flask import send_file
    if not os.path.exists(CSV_PATH):
        return "No closed paper trade yet.", 404
    return send_file(CSV_PATH, mimetype="text/csv", as_attachment=True, download_name="scanner_paper_trades_%s.csv" % _now().strftime("%d-%m-%Y"))


def _follow_csv():
    from flask import send_file
    if not os.path.exists(FOLLOW_CSV_PATH):
        return "No followed trade yet.", 404
    return send_file(FOLLOW_CSV_PATH, mimetype="text/csv", as_attachment=True, download_name="scanner_paper_follow_%s.csv" % _now().strftime("%d-%m-%Y"))


# ------------------------------------------------------------------ page
def _rs(v):
    c = "#3ddc84" if v > 0 else "#ff6b6b" if v < 0 else "#aaa"
    return '<span style="color:%s">%s&#8377;%s</span>' % (c, "-" if v < 0 else "+" if v > 0 else "", format(abs(v), ",.0f"))


def _follow_html(d):
    import html as _h
    fl = [f for f in d.get("follow", []) if f["days"]]
    if not fl:
        return "<h3>What the intraday signals did on the next days</h3><div class='m'>Nothing filled yet. After each close the next day of every intraday signal is filled here (up to %d days).</div>" % FOLLOW_DAYS
    # average by signal: % moved in the signal's direction, at the close of day 1 / 2 / 3
    sig = {}
    for f in fl:
        for i, x in enumerate(f["days"][:FOLLOW_DAYS]):
            sig.setdefault(f["signal"], [[] for _ in range(FOLLOW_DAYS)])[i].append(x["close"])
    srows = ""
    for k, v in sorted(sig.items(), key=lambda kv: -len(kv[1][0])):
        cells = "".join("<td>%s</td>" % (("%+.2f%% (%d up of %d)" % (sum(a) / len(a), sum(1 for z in a if z > 0), len(a))) if a else "-") for a in v)
        srows += "<tr><td>%s</td>%s</tr>" % (_h.escape(k), cells)
    out = ("<h3>What the intraday signals did on the next days</h3><div class='m'>Moves are in the signal's direction (+ = went the signal's way), measured from the entry price. "
           "Close = the day's closing price; best / worst = the day's best and worst price. Only watched - no trade, no stop.</div>"
           "<table><tr><th>Signal</th>" + "".join("<th>Day %d close (average)</th>" % (i + 1) for i in range(FOLLOW_DAYS)) + "</tr>" + srows + "</table>")
    rows = ""
    for f in sorted(fl, key=lambda f: f["date"], reverse=True):
        cells = ""
        for i in range(FOLLOW_DAYS):
            if i < len(f["days"]):
                x = f["days"][i]
                cells += "<td>%+.2f%% <small>(%+.1fR) best %+.1f worst %+.1f</small></td>" % (x["close"], x["closeR"], x["best"], x["worst"])
            else:
                cells += "<td>-</td>"
        rows += "<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td>%s</tr>" % (f["date"], _h.escape(f["symbol"]), _h.escape(f["signal"]), f["side"], _h.escape(str(f["exit_reason"])), cells)
    out += ("<table><tr><th>Day</th><th>Symbol</th><th>Signal</th><th>Side</th><th>How the trade ended</th>" + "".join("<th>Day %d</th>" % (i + 1) for i in range(FOLLOW_DAYS)) + "</tr>" + rows + "</table>")
    return out


def page_html():
    import html as _h
    try:
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:22px}"
               "th,td{border:1px solid #2a3140;padding:6px 8px;text-align:right;font-size:14px}th{background:#1b2230}td:nth-child(1),td:nth-child(2),td:nth-child(3){text-align:left}"
               ".m{color:#aab;font-size:13px;margin:6px 0 12px}.k{display:flex;flex-wrap:wrap;gap:10px;margin:10px 0 18px}"
               ".k div{background:#161b25;border:1px solid #2a3140;border-radius:8px;padding:10px 14px;min-width:120px}.k b{display:block;font-size:20px}.k small{color:#99a}"
               "a{color:#6cb6ff}</style>")
        head = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="120"><title>Scanner paper trading</title>' + css + "</head><body>"
        rule = ("Every scanner signal is taken as a virtual trade: entry at the signal price, risk &#8377;%s per trade (quantity = risk / stop distance), stop loss as in the signal, "
                "half out at T1 with the stop moved to entry, the rest at T2 or back at entry. Intraday trades close at 15:10; swing trades are carried up to %d days. "
                "Stop is counted first if a stop and a target fall in the same 5-minute candle. Costs %g%% (intraday) / %g%% (swing) of traded value are deducted. "
                "No real order is ever placed." % (format(RISK_RS, ",.0f"), SWING_MAX_DAYS, COST_INTRA, COST_SWING))
        links = '<div class="m"><a href="/scanner_paper.csv">download trades CSV</a> &middot; <a href="/scanner_paper_follow.csv">download next-days CSV</a> &middot; refreshes every 2 min &middot; the follow-up runs during market hours</div>'
        d = _load()
        orows = ""
        for t in d["open"]:
            sgn = 1.0 if t["side"] == "BUY" else -1.0
            unreal = t["realized"] + sgn * (t["last_price"] - t["entry"]) * t["q_left"]
            orows += ("<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%s</td><td>%s</td><td>%.2f</td><td>%s</td></tr>"
                      % (t["date"], _h.escape(t["symbol"]), _h.escape(t["signal"]), t["product"], t["side"], t["entry"], t["sl_cur"], t["t1"], t["t2"], t["qty"],
                         "T1 done" if t["t1_hit"] else "waiting", t["last_price"], _rs(unreal)))
        fol = _follow_html(d)
        open_tbl = ""
        if orows:
            open_tbl = ('<h3>Open paper trades</h3><table><tr><th>Day</th><th>Symbol</th><th>Signal</th><th>Type</th><th>Side</th><th>Entry</th><th>Stop now</th><th>T1</th><th>T2</th>'
                        '<th>Qty</th><th>Status</th><th>Last price</th><th>Open P&amp;L</th></tr>' + orows + "</table>")
        if not os.path.exists(CSV_PATH):
            return head + "<h2>Scanner paper trading</h2><div class='m'>%s</div>%s%s<p>No closed paper trade yet.</p>%s</body></html>" % (rule, links, open_tbl, fol)
        df = pd.read_csv(CSV_PATH)
        if df.empty:
            return head + "<h2>Scanner paper trading</h2><div class='m'>%s</div>%s%s<p>No closed paper trade yet.</p>%s</body></html>" % (rule, links, open_tbl, fol)
        n = len(df)
        wins = int((df["net_pnl"] > 0).sum())
        tot = float(df["net_pnl"].sum())
        gp = float(df.loc[df["net_pnl"] > 0, "net_pnl"].sum())
        gl = float(-df.loc[df["net_pnl"] < 0, "net_pnl"].sum())
        pf = "%.2f" % (gp / gl) if gl > 0 else "-"
        kp = ('<div class="k"><div><small>Closed trades</small><b>%d</b></div><div><small>Win rate</small><b>%.0f%%</b></div><div><small>Net P&amp;L</small><b>%s</b></div>'
              '<div><small>Average R</small><b>%+.2fR</b></div><div><small>Profit factor</small><b>%s</b></div></div>'
              % (n, wins / n * 100, _rs(tot), float(df["r_multiple"].mean()), pf))

        def grp(col, title):
            g = df.groupby(col).agg(trades=("symbol", "count"), wins=("net_pnl", lambda v: int((v > 0).sum())), net=("net_pnl", "sum"), r=("r_multiple", "mean"))
            g = g.sort_values("net", ascending=False)
            rows = "".join("<tr><td>%s</td><td></td><td></td><td>%d</td><td>%d</td><td>%s</td><td>%+.2fR</td></tr>" % (_h.escape(str(i)), r_.trades, r_.wins, _rs(float(r_.net)), r_.r)
                           for i, r_ in g.iterrows())
            return "<h3>%s</h3><table><tr><th>%s</th><th></th><th></th><th>Trades</th><th>Winners</th><th>Net P&amp;L</th><th>Average R</th></tr>%s</table>" % (title, col.title(), rows)
        by_sig = grp("signal", "Which signal makes money")
        by_day = grp("date", "By day")
        df = df.sort_values(["exit_date", "exit_time"], ascending=[False, False])
        trows = "".join(
            "<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%.2f</td><td>%.2f</td><td>%s</td><td>%s</td><td>%s %s</td><td>%.2f</td><td>%s</td><td>%s</td></tr>"
            % (r.date, _h.escape(str(r.symbol)), _h.escape(str(r.signal)), r.product, r.side, r.entry, r.sl, r.qty, r.t1_hit, r.exit_date, r.exit_time, r.exit_price,
               _rs(float(r.net_pnl)), ("%+.2fR" % float(r.r_multiple)) if r.r_multiple == r.r_multiple else "-")
            + "" for r in df.itertuples())
        trade_tbl = ('<h3>Every closed trade (newest first)</h3><table><tr><th>Day</th><th>Symbol</th><th>Signal</th><th>Type</th><th>Side</th><th>Entry</th><th>Stop</th><th>Qty</th>'
                     '<th>T1 hit</th><th>Closed</th><th>Avg exit</th><th>Net P&amp;L</th><th>R</th></tr>' + trows + "</table>")
        return head + "<h2>Scanner paper trading</h2><div class='m'>%s</div>%s%s%s%s%s%s%s</body></html>" % (rule, links, kp, open_tbl, by_sig, by_day, trade_tbl, fol)
    except Exception as e:
        return "<p>Paper trading page error: %s</p>" % _h.escape(str(e))
