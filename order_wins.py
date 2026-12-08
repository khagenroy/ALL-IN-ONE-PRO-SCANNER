# -*- coding: utf-8 -*-
# VERSION: order_wins v2 (8 Dec 2026) = v1 + ALERT in the 'Swing signals' tab for every run that finds new order filings (title starts with SWING; not on the very first run, not for VERY WEAK companies while the tick box hides them).
# (older) VERSION: order_wins v1 (8 Dec 2026) = NEW FILE (named by Khagen 8 Dec 2026). Companies that announced a NEW ORDER / CONTRACT on NSE: amount, client, order as % of market cap and of yearly revenue, with the fundamentals grade of the company (fundamentals.py). Page /order_wins, CSV /order_wins.csv, test page /order_wins/probe. Runs every day at 08:45 and 18:30 IST. No order is placed. New order filings are alerted in the Swing signals tab.
"""
order_wins.py - which company got a new order, how big, from whom (NSE corporate announcements)

SOURCE   NSE corporate announcements (the filing category "Bagging / Receiving of orders / contracts"), read once for every day of the look-back (10 days the first time, 3 days afterwards).
         Only that category is taken (precision over coverage): "General updates" that happen to mention an order are NOT taken.
AMOUNT   read from the announcement text: Rs / INR / crore / lakh / million. A foreign-currency amount (USD, EUR) is shown as written and not converted. No amount in the text = "-" (never guessed).
CLIENT   the name after "from / by / awarded by / placed by" in the text. Not found = "-". The announcement text itself is always shown, so you can read it.
SIZE     order as % of market cap and as % of yearly revenue (market cap / revenue from Yahoo through fundamentals.py). A Rs 250 Cr order is huge for a Rs 1,000 Cr company and nothing for a Rs 1,00,000 Cr one.
FUNDAMENTALS  the six checks of fundamentals.py (grade + points), read for every company with an order (7-day cache, at most 40 new companies per run, the rest on the next run).
Tick box on the page: hide VERY WEAK companies (ON). Nothing is deleted, the rows only hide.
"""
import os
import re
import json
import time
import logging
import threading
from datetime import datetime, timezone, timedelta

log = logging.getLogger("order_wins")
IST = timezone(timedelta(hours=5, minutes=30))

ON = True
RUN_TIMES = [(8, 45), (18, 30)]
FIRST_LOOKBACK_DAYS = 10
LOOKBACK_DAYS = 3
MAX_FUND_PER_RUN = 40
KEEP_DAYS = 120
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "order_wins.json")
FILTER_PATH = os.path.join(RESULTS_DIR, "order_wins_filter.json")
_lock = threading.RLock()
_st = {"last": "not run yet", "msg": "waiting", "on": False, "seen": 0, "orders": 0}
_started = False


def _now():
    return datetime.now(IST)


# ------------------------------------------------------------------ reading the text
_AMT = re.compile(r"(?:Rs\.?|INR|₹)\s*([\d,]+(?:\.\d+)?)\s*(crores?|cr\.?|lakhs?|lacs?|million|mn|billion|bn)?", re.I)
_FX = re.compile(r"((?:USD|US\$|\$|EUR|€|GBP|£)\s*[\d,]+(?:\.\d+)?\s*(?:million|mn|billion|bn|crores?|cr)?)", re.I)
_CLIENT = re.compile(r"(?:order|orders|contract|work order|letter of award|LoA|purchase order|PO)?[^.]{0,60}?\b(?:from|by|awarded by|placed by|received from|secured from)\s+([A-Z][^,.;()]{2,70}?)(?=\s+(?:for|worth|of|amounting|valued|to|towards|aggregating|at|having|which|dated|in|on|with)\b|[,.;(]|$)")


def parse_amount(text):
    """(amount in Rs crore or None, amount as written or '')."""
    t = text or ""
    best = None
    for m in _AMT.finditer(t):
        try:
            v = float(m.group(1).replace(",", ""))
        except Exception:
            continue
        u = (m.group(2) or "").lower().rstrip(".")
        if u.startswith("cr"):
            cr = v
        elif u.startswith(("lakh", "lac")):
            cr = v / 100.0
        elif u in ("million", "mn"):
            cr = v / 10.0
        elif u in ("billion", "bn"):
            cr = v * 100.0
        else:
            cr = v / 1e7 if v >= 1e6 else None            # plain rupees (large number) -> crore; a bare small number is not trusted
        if cr is not None and (best is None or cr > best[0]):
            best = (cr, m.group(0).strip())
    if best:
        return round(best[0], 2), best[1]
    m = _FX.search(t)
    return None, (m.group(1).strip() if m else "")


def parse_client(text):
    m = _CLIENT.search(text or "")
    if not m:
        return ""
    c = re.sub(r"\s+", " ", m.group(1)).strip(" -:")
    return c[:70]


# ------------------------------------------------------------------ storage
def _load():
    try:
        with open(PATH) as f:
            d = json.load(f)
        return d if isinstance(d, list) else []
    except Exception:
        return []


def _save(rows):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(PATH + ".tmp", "w") as f:
            json.dump(rows, f)
        os.replace(PATH + ".tmp", PATH)
    except Exception as e:
        log.warning("order_wins: could not save (%s)", e)


def _hide_weak():
    try:
        with open(FILTER_PATH) as f:
            return bool(json.load(f).get("hide_weak", True))
    except Exception:
        return True


# ------------------------------------------------------------------ NSE
def _session():
    import requests
    s = requests.Session()
    h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36", "Accept": "application/json,text/plain,*/*",
         "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"}
    s.get("https://www.nseindia.com", headers=h, timeout=15)
    return lambda u: s.get(u, headers=h, timeout=40)


def _day_rows(http, day):
    ds = day.strftime("%d-%m-%Y")
    r = http("https://www.nseindia.com/api/corporate-announcements?index=equities&from_date=%s&to_date=%s" % (ds, ds))
    if r.status_code != 200:
        return None, "HTTP %s" % r.status_code
    d = r.json()
    return (d if isinstance(d, list) else d.get("data", [])), "ok"


def is_order(x):
    d = str(x.get("desc") or x.get("subject") or "").lower()
    return ("bagging" in d) or ("receiving of orders" in d) or ("orders/contracts" in d)


def _row_of(x):
    sym = str(x.get("symbol") or "").strip().upper()
    text = re.sub(r"\s+", " ", str(x.get("attchmntText") or x.get("text") or x.get("desc") or "")).strip()
    dt = str(x.get("an_dt") or x.get("exchdisstime") or x.get("dt") or "")
    day, tm = "", ""
    for fmt in ("%d-%b-%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%d-%b-%Y %H:%M"):
        try:
            t = datetime.strptime(dt.strip()[:19] if "%S" in fmt else dt.strip()[:17], fmt)
            day, tm = t.strftime("%Y-%m-%d"), t.strftime("%H:%M")
            break
        except Exception:
            continue
    if not day:
        day = _now().strftime("%Y-%m-%d")
    cr, amt_txt = parse_amount(text)
    rid = str(x.get("seq_id") or "%s|%s|%s" % (sym, dt, text[:60]))
    return {"id": rid, "day": day, "time": tm, "symbol": sym, "company": str(x.get("sm_name") or x.get("comp") or sym), "text": text[:600], "amount_cr": cr, "amount_txt": amt_txt,
            "client": parse_client(text), "pdf": str(x.get("attchmntFile") or "")}


# ------------------------------------------------------------------ the run
def run_once(label="", http=None, today=None):
    if _st["on"]:
        return False
    _st.update(on=True, msg="reading NSE announcements")
    try:
        today = today or _now()
        with _lock:
            rows = _load()
        have = {r["id"] for r in rows}
        first_run = not rows
        look = LOOKBACK_DAYS if rows else FIRST_LOOKBACK_DAYS
        new_ids = []
        http = http or _session()
        seen = orders = new = 0
        errs = []
        for k in range(look):
            day = today - timedelta(days=k)
            if day.weekday() >= 5 and k > 0:
                pass                                                   # weekends are read too (announcements can be filed any day)
            try:
                lst, note = _day_rows(http, day)
            except Exception as e:
                lst, note = None, str(e)[:60]
            if lst is None:
                errs.append("%s: %s" % (day.strftime("%d-%m"), note))
                continue
            seen += len(lst)
            for x in lst:
                if not is_order(x):
                    continue
                orders += 1
                r = _row_of(x)
                if r["symbol"] and r["id"] not in have:
                    rows.append(r)
                    have.add(r["id"])
                    new += 1
                    new_ids.append(r["id"])
        _st.update(seen=seen, orders=orders, msg="reading fundamentals")
        try:
            import fundamentals
            todo = [r for r in rows if not r.get("fund")]
            done = {}
            for r in sorted(todo, key=lambda r: r["day"], reverse=True):
                if r["symbol"] not in done and len(done) >= MAX_FUND_PER_RUN:
                    continue
                if r["symbol"] not in done:
                    done[r["symbol"]] = fundamentals.get(r["symbol"])
                    time.sleep(1.5)
                f = done.get(r["symbol"])
                if f:
                    r.update(fund=f.get("grade", ""), fpts="%s/%s" % (f.get("points", 0), f.get("known", 0)), mcap=f.get("mcap"), pe=f.get("pe"), prom=f.get("prom"), rev=f.get("rev"))
        except Exception as e:
            log.warning("order_wins fundamentals failed: %s", e)
        cut = (today - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        rows = [r for r in rows if r["day"] >= cut]
        with _lock:
            _save(rows)
        if new_ids and not first_run:
            _alert([r for r in rows if r["id"] in set(new_ids)])
        _st.update(last="%s IST (%s) - %d announcements read, %d order filings, %d new%s" % (_now().strftime("%Y-%m-%d %H:%M"), label or "run", seen, orders, new,
                                                                                        ("; problems: " + ", ".join(errs[:3])) if errs else ""), msg="finished")
        return True
    except Exception as e:
        log.warning("order_wins run failed: %s", e)
        _st.update(last="%s IST failed: %s" % (_now().strftime("%Y-%m-%d %H:%M"), str(e)[:120]), msg="failed")
        return False
    finally:
        _st["on"] = False


def _alert(items):
    try:
        if _hide_weak():
            items = [r for r in items if r.get("fund") != "VERY WEAK"]
        if not items:
            return
        import auth_gate
        items = sorted(items, key=lambda r: -(r.get("amount_cr") or 0))
        lines = []
        for r in items[:12]:
            mp, rp = _pct(r.get("amount_cr"), r.get("mcap")), _pct(r.get("amount_cr"), r.get("rev"))
            amt = ("Rs %s Cr" % _f(r.get("amount_cr"), 0)) if r.get("amount_cr") is not None else (r.get("amount_txt") or "amount not stated")
            sz = (" | %s%% of mcap" % _f(mp)) if mp is not None else ""
            sz += (", %s%% of revenue" % _f(rp)) if rp is not None else ""
            lines.append("%s %s from %s%s | %s %s" % (r["symbol"], amt, r.get("client") or "client not stated", sz, r.get("fund") or "fundamentals unknown", r.get("fpts") or ""))
        if len(items) > 12:
            lines.append("... and %d more on /order_wins" % (len(items) - 12))
        auth_gate._feed_add("SWING ORDER WINS - %d new" % len(items), "\n".join(lines), "default")
    except Exception as e:
        log.warning("order_wins alert failed: %s", e)


def _loop():
    time.sleep(90)
    done = set()
    if not _load():
        run_once("first run")
    while True:
        try:
            n = _now()
            for (h, m) in RUN_TIMES:
                key = "%s %02d:%02d" % (n.strftime("%Y-%m-%d"), h, m)
                if n.hour * 60 + n.minute >= h * 60 + m and key not in done and n.hour * 60 + n.minute < h * 60 + m + 50:
                    done.add(key)
                    run_once("daily %02d:%02d" % (h, m))
        except Exception as e:
            log.warning("order_wins loop: %s", e)
        time.sleep(60)


# ------------------------------------------------------------------ pages
def _f(v, nd=1):
    return "-" if v is None else ("%.*f" % (nd, v))


def _gcol(g):
    return {"VERY STRONG": "#00e676", "STRONG": "#69f0ae", "GOOD": "#cddc39", "WEAK": "#ffb300", "VERY WEAK": "#ff5252"}.get(g, "#aaa")


def _pct(a, b):
    try:
        return a / b * 100.0 if (a is not None and b) else None
    except Exception:
        return None


def _csv():
    from flask import Response
    import pandas as pd
    cols = ["day", "time", "symbol", "company", "amount_cr", "amount_txt", "client", "mcap_pct", "rev_pct", "fund", "fpts", "mcap", "pe", "prom", "text", "pdf"]
    out = []
    for r in sorted(_load(), key=lambda r: (r["day"], r["time"]), reverse=True):
        r = dict(r)
        r["mcap_pct"] = _pct(r.get("amount_cr"), r.get("mcap"))
        r["rev_pct"] = _pct(r.get("amount_cr"), r.get("rev"))
        out.append({c: r.get(c) for c in cols})
    return Response(pd.DataFrame(out, columns=cols).to_csv(index=False), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=order_wins_%s.csv" % _now().strftime("%d-%m-%Y")})


def page_html():
    import html as _h
    try:
        rows = sorted(_load(), key=lambda r: (r["day"], r["time"]), reverse=True)
        hide = _hide_weak()
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:22px}th,td{border:1px solid #2a3140;padding:6px 8px;"
               "font-size:13px;text-align:right}th{background:#1b2230}td.l{text-align:left}.m{color:#aab;font-size:13px;margin:6px 0 12px}a{color:#6cb6ff}</style>")
        head = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="600"><title>Order wins</title>' + css + "</head><body>"
        rule = ("Companies that announced a NEW ORDER / CONTRACT on NSE (filing category 'Bagging / Receiving of orders / contracts'), read every day at 08:45 and 18:30 IST. Amount and client are read from the "
                "announcement text, '-' when the text does not say (never guessed); the text is shown so you can read it. 'Of mcap' / 'of revenue' = order size against the company's market cap and yearly revenue "
                "(green from 10%). Fundamentals = the six checks of the Fundamentals page. No order is placed.")
        st = "Last run: %s &middot; now: %s" % (_h.escape(_st["last"]), _h.escape(_st["msg"]))
        links = ('<div class="m"><a href="/order_wins.csv">download CSV</a> &middot; <a href="/order_wins/run">run now</a> &middot; <a href="/order_wins/probe">NSE test page</a> &middot; <a href="/fundamentals">fundamentals</a> &middot; %s</div>'
                 '<div class="m"><label><input type="checkbox" %s onchange="location=\'/order_wins/filter?on=\'+(this.checked?1:0)"> hide VERY WEAK companies</label></div>' % (st, "checked" if hide else ""))
        body = ""
        shown = 0
        for r in rows:
            if hide and r.get("fund") == "VERY WEAK":
                continue
            shown += 1
            mp, rp = _pct(r.get("amount_cr"), r.get("mcap")), _pct(r.get("amount_cr"), r.get("rev"))
            big = lambda v: ("<td style='color:#3ddc84'><b>%s%%</b></td>" % _f(v)) if (v is not None and v >= 10) else ("<td>%s%%</td>" % _f(v) if v is not None else "<td>-</td>")
            link = ("<a href='%s' target='_blank'>pdf</a>" % _h.escape(r["pdf"], quote=True)) if r.get("pdf", "").startswith("http") else ""
            body += ("<tr><td class=l>%s %s</td><td class=l><b>%s</b><br><span style='color:#889'>%s</span></td><td>%s</td><td class=l>%s</td>%s%s<td style='color:%s' class=l><b>%s</b> %s</td><td>%s</td><td>%s</td><td class=l>%s %s</td></tr>"
                     % (r["day"], r["time"], _h.escape(r["symbol"]), _h.escape(r.get("company", "")[:30]), _h.escape(r.get("amount_txt") or "-") + ("<br>%s Cr" % _f(r.get("amount_cr"), 0) if r.get("amount_cr") is not None else ""),
                        _h.escape(r.get("client") or "-"), big(mp), big(rp), _gcol(r.get("fund")), _h.escape(r.get("fund") or "-"), _h.escape(r.get("fpts") or ""), _f(r.get("mcap"), 0), _f(r.get("pe")),
                        _h.escape(r.get("text", "")[:260]), link))
        tbl = ("<table><tr><th>Date</th><th>Stock</th><th>Amount</th><th>Client</th><th>Of mcap</th><th>Of revenue</th><th>Fundamentals</th><th>Mcap Cr</th><th>PE</th><th>Announcement</th></tr>%s</table>" % body) if body else "<p>No order filings yet.</p>"
        return head + "<h2>Order wins (NSE announcements) <span style='font-size:12px;color:#889'>%d shown of %d</span></h2><div class='m'>%s</div>%s%s</body></html>" % (shown, len(rows), rule, links, tbl)
    except Exception as e:
        return "<p>Order wins page error: %s</p>" % _h.escape(str(e))


def probe_html():
    import html as _h
    out = []
    try:
        http = _session()
        for k in range(3):
            day = _now() - timedelta(days=k)
            lst, note = _day_rows(http, day)
            if lst is None:
                out.append("%s: %s" % (day.strftime("%d-%m-%Y"), note))
                continue
            od = [x for x in lst if is_order(x)]
            out.append("%s: %d announcements, %d order filings" % (day.strftime("%d-%m-%Y"), len(lst), len(od)))
            if k == 0 and lst:
                out.append("  fields: " + ", ".join(sorted(lst[0].keys())))
                out.append("  sample categories: " + " | ".join(sorted({str(x.get('desc'))[:40] for x in lst})[:12]))
            for x in od[:3]:
                r = _row_of(x)
                out.append("  %s | amount=%s (%s) | client=%s | %s" % (r["symbol"], r["amount_cr"], r["amount_txt"], r["client"] or "-", r["text"][:200]))
    except Exception as e:
        out.append("probe failed: %s" % str(e)[:200])
    return ("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Order wins test</title></head><body style='font-family:Arial;background:#0f1218;color:#e6e9ef;margin:12px'>"
            "<h3>Order wins - NSE test page</h3><pre style='white-space:pre-wrap;font-size:12px'>%s</pre></body></html>" % _h.escape("\n".join(out)))


def _ff():
    from flask import request, redirect
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(FILTER_PATH, "w") as f:
            json.dump({"hide_weak": request.args.get("on", "1") == "1"}, f)
    except Exception as e:
        log.warning("order_wins filter save failed: %s", e)
    return redirect("/order_wins")


def _run_now():
    from flask import redirect
    threading.Thread(target=run_once, args=("manual",), daemon=True).start()
    return redirect("/order_wins")


def install(app=None):
    global _started
    try:
        if not ON:
            return
        if not _started:
            _started = True
            threading.Thread(target=_loop, daemon=True, name="order-wins").start()
        if app is not None and not any(r.rule == "/order_wins" for r in app.url_map.iter_rules()):
            app.add_url_rule("/order_wins", "order_wins_page", lambda: page_html())
            app.add_url_rule("/order_wins.csv", "order_wins_csv", _csv)
            app.add_url_rule("/order_wins/run", "order_wins_run", _run_now)
            app.add_url_rule("/order_wins/filter", "order_wins_filter", _ff)
            app.add_url_rule("/order_wins/probe", "order_wins_probe", lambda: probe_html())
    except Exception as e:
        log.warning("order_wins install failed: %s", e)
