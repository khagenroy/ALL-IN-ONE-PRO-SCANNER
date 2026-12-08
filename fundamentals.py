# -*- coding: utf-8 -*-
# VERSION: fundamentals v3 (8 Dec 2026) = v2 + EPS worked out as net profit / shares when Yahoo gives no EPS row; market cap, price from Yahoo's lighter call when the 'info' call is rate limited; book value and PE worked out from the statements.
# (older) VERSION: fundamentals v2 (8 Dec 2026) = v1 + fixed page error ('Stocks checked so far' table, a stray % sign).
# (older) VERSION: fundamentals v1 (8 Dec 2026) = NEW FILE (named by Khagen 8 Dec 2026, from his sheet COMPANY_DETAILS_FOR_TRADING.xlsx). The six fundamental checks + grade for a stock. Page /fundamentals (type a stock to check it live).
"""
fundamentals.py - the six checks of Khagen's sheet COMPANY_DETAILS_FOR_TRADING.xlsx, for any stock

THE SIX CHECKS (each is "better or worse than the year / quarter before")                    1 point each
  1. EPS            increasing                       (Yahoo Finance, annual, diluted EPS)
  2. DEBT           DEcreasing                       (Yahoo, total debt)
  3. RESERVE        increasing                       (Yahoo, retained earnings; stockholders' equity when that is missing)
  4. NET PROFIT     increasing                       (Yahoo, net income)
  5. PROMOTER HOLDING increasing                     (NSE shareholding pattern: latest quarter vs the quarter before; Yahoo has no history)
  6. OPERATING CASH FLOW increasing                  (Yahoo, cash flow from operations)
  Also shown (as in the sheet): market cap (Cr), price, book value, PE, debt (Cr), reserve (Cr), net profit (Cr), promoter %, RESERVE / DEBT ratio. Share capital trend is shown too (Yahoo, shares issued) but is not one of the 6 points.

GRADE (the way the sheet's REMARKS read; the numbers are at the top of this file, change them there)
  6 points                         VERY STRONG
  5 points                         STRONG
  3 - 4 points                     GOOD
  net profit AND reserve both falling, or 2 points or fewer     VERY WEAK
  anything else                    WEAK
  A check whose data could not be read counts as UNKNOWN (no point). The grade is then shown with "(x of y known)" and, when fewer than 4 checks are known, as UNKNOWN.

DATA IS FETCHED ONLY FOR STOCKS THAT ARE ASKED FOR (a swing signal, or the /fundamentals page) and kept 7 days on the disk (results/fundamentals.json): fundamentals change once a quarter, so this is a
few calls a day, not 500. Yahoo and NSE are free, unofficial sources: a field they do not give is shown as "-" and counted as unknown, never guessed. The page shows, per field, where it came from.
Places NO order. Any error is caught and logged.
"""
import os
import json
import time
import logging
import threading
from datetime import datetime

import pandas as pd

log = logging.getLogger("fundamentals")

TTL_DAYS = 7
FLAT_PCT = 0.5                     # a change smaller than this % counts as SAME (no point)
PROMOTER_SAME_PP = 0.05            # promoter holding change smaller than this many percentage points = SAME
MIN_KNOWN = 4                      # fewer known checks than this = grade UNKNOWN
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "fundamentals.json")
_lock = threading.RLock()
_fetching = set()


# ------------------------------------------------------------------ helpers
def _num(v):
    try:
        x = float(v)
        return x if x == x else None
    except Exception:
        return None


def _trend(new, old, flat_pct=FLAT_PCT):
    """'UP' / 'DOWN' / 'SAME' / None."""
    a, b = _num(new), _num(old)
    if a is None or b is None:
        return None
    base = abs(b) if b != 0 else max(abs(a), 1.0)
    ch = (a - b) / base * 100.0
    return "SAME" if abs(ch) < flat_pct else ("UP" if ch > 0 else "DOWN")


def _row(df, names):
    """(latest, previous) of the first row of the statement that exists, newest column first. (None, None) when absent."""
    try:
        if df is None or getattr(df, "empty", True):
            return None, None
        cols = sorted(df.columns, reverse=True)
        for nm in names:
            if nm in df.index:
                vals = [_num(df.loc[nm, c]) for c in cols]
                vals = [v for v in vals if v is not None]
                if len(vals) >= 2:
                    return vals[0], vals[1]
                if len(vals) == 1:
                    return vals[0], None
    except Exception:
        pass
    return None, None


def _cr(v):
    v = _num(v)
    return None if v is None else round(v / 1e7, 2)


# ------------------------------------------------------------------ the data
def _promoter_nse(sym):
    """(latest %, previous %, note) from the NSE shareholding pattern. None values when NSE does not answer."""
    try:
        import requests
        s = requests.Session()
        h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36", "Accept": "application/json,text/plain,*/*",
             "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"}
        s.get("https://www.nseindia.com", headers=h, timeout=15)
        r = s.get("https://www.nseindia.com/api/corporate-share-holdings-master?index=equities&symbol=%s" % sym, headers=h, timeout=20)
        if r.status_code != 200:
            return None, None, "NSE answered HTTP %s" % r.status_code
        data = r.json()
        rows = []
        for x in (data if isinstance(data, list) else data.get("data", [])):
            p = _num(x.get("pr_and_prgrp"))
            dt = x.get("date") or x.get("recordDate")
            if p is None or not dt:
                continue
            try:
                t = datetime.strptime(str(dt).strip(), "%d-%b-%Y")
            except Exception:
                continue
            rows.append((t, p))
        rows.sort(reverse=True)
        if len(rows) >= 2:
            return rows[0][1], rows[1][1], "NSE shareholding %s vs %s" % (rows[0][0].strftime("%b %Y"), rows[1][0].strftime("%b %Y"))
        if len(rows) == 1:
            return rows[0][1], None, "NSE gave only one quarter"
        return None, None, "NSE gave no promoter rows"
    except Exception as e:
        return None, None, "NSE failed: %s" % str(e)[:80]


def fetch(sym):
    """Reads everything for one stock and returns the record. Never raises (a failed source leaves its fields None and says why in rec['src'])."""
    sym = str(sym).strip().upper()
    rec = {"symbol": sym, "t": time.time(), "src": {}}
    t = None
    try:
        import yfinance as yf
        t = yf.Ticker(sym + ".NS")
    except Exception as e:
        rec["src"]["yahoo"] = "yfinance missing: %s" % str(e)[:80]
    info = {}
    if t is not None:
        try:
            info = t.info or {}
            rec["src"]["yahoo info"] = "ok" if info else "empty"
        except Exception as e:
            rec["src"]["yahoo info"] = "failed: %s" % str(e)[:80]
        try:
            inc, bal, cf = t.income_stmt, t.balance_sheet, t.cashflow
        except Exception as e:
            inc = bal = cf = None
            rec["src"]["yahoo statements"] = "failed: %s" % str(e)[:80]
        else:
            rec["src"]["yahoo statements"] = "ok" if (inc is not None and not getattr(inc, "empty", True)) else "empty"
        rec["mcap"] = _cr(info.get("marketCap"))
        rec["price"] = _num(info.get("currentPrice") or info.get("regularMarketPrice"))
        if rec["mcap"] is None or rec["price"] is None:                       # 'info' is often rate limited: the light call usually still answers
            try:
                fi = t.fast_info
                rec["price"] = rec["price"] if rec["price"] is not None else _num(fi.get("lastPrice") if hasattr(fi, "get") else fi["last_price"])
                mc = _num(fi.get("marketCap") if hasattr(fi, "get") else fi["market_cap"])
                if rec["mcap"] is None and mc is not None:
                    rec["mcap"] = _cr(mc)
                rec["src"]["yahoo fast_info"] = "ok"
            except Exception as e:
                rec["src"]["yahoo fast_info"] = "failed: %s" % str(e)[:60]
        rec["bv"] = _num(info.get("bookValue"))
        rec["pe"] = _num(info.get("trailingPE"))
        e1, e0 = _row(inc, ["Diluted EPS", "Basic EPS"])
        d1, d0 = _row(bal, ["Total Debt"])
        r1, r0 = _row(bal, ["Retained Earnings"])
        if r1 is None:
            r1, r0 = _row(bal, ["Stockholders Equity", "Common Stock Equity"])
        n1, n0 = _row(inc, ["Net Income", "Net Income Common Stockholders"])
        s1, s0 = _row(bal, ["Share Issued", "Ordinary Shares Number", "Capital Stock"])
        o1, o0 = _row(cf, ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"])
        h1, h0 = _row(inc, ["Diluted Average Shares", "Basic Average Shares"])
        if h1 is None:
            h1, h0 = s1, s0
        if e1 is None or e0 is None:                                           # no EPS row: EPS = net profit / shares
            if n1 is not None and n0 is not None and h1 and h0:
                e1, e0 = n1 / h1, n0 / h0
                rec["src"]["EPS"] = "worked out: net profit / shares"
        eq1, _eq0 = _row(bal, ["Stockholders Equity", "Common Stock Equity"])
        if rec.get("bv") is None and eq1 is not None and h1:
            rec["bv"] = round(eq1 / h1, 2)
        if rec.get("pe") is None and rec.get("price") and e1 and e1 > 0:
            rec["pe"] = round(rec["price"] / e1, 1)
        rec.update(debt=_cr(d1), reserve=_cr(r1), np=_cr(n1), ocf=_cr(o1),
                   eps_t=_trend(e1, e0), debt_t=_trend(d1, d0), res_t=_trend(r1, r0), np_t=_trend(n1, n0), sc_t=_trend(s1, s0), ocf_t=_trend(o1, o0))
    pr1, pr0, note = _promoter_nse(sym)
    rec["src"]["promoter"] = note
    rec["prom"] = pr1
    rec["prom_t"] = None if pr1 is None or pr0 is None else ("SAME" if abs(pr1 - pr0) < PROMOTER_SAME_PP else ("UP" if pr1 > pr0 else "DOWN"))
    if rec.get("prom") is None and info.get("heldPercentInsiders") is not None:           # fallback: today's insider % (no trend)
        rec["prom"] = round(float(info["heldPercentInsiders"]) * 100.0, 2)
        rec["src"]["promoter"] = (note + "; today's insider % from Yahoo (no trend)")
    grade(rec)
    return rec


def grade(rec):
    """Adds r2d, points, known, grade to rec (in place) and returns rec."""
    d, res = rec.get("debt"), rec.get("reserve")
    rec["r2d"] = round(res / d, 2) if (d not in (None, 0) and res is not None) else None
    checks = [rec.get("eps_t") == "UP", rec.get("debt_t") == "DOWN", rec.get("res_t") == "UP", rec.get("np_t") == "UP", rec.get("prom_t") == "UP", rec.get("ocf_t") == "UP"]
    keys = ["eps_t", "debt_t", "res_t", "np_t", "prom_t", "ocf_t"]
    known = sum(1 for k in keys if rec.get(k) is not None)
    pts = sum(1 for c in checks if c)
    rec["points"], rec["known"] = pts, known
    if known < MIN_KNOWN:
        g = "UNKNOWN"
    elif rec.get("np_t") == "DOWN" and rec.get("res_t") == "DOWN":
        g = "VERY WEAK"
    elif pts >= 6:
        g = "VERY STRONG"
    elif pts == 5:
        g = "STRONG"
    elif pts >= 3:
        g = "GOOD"
    elif pts <= 2:
        g = "VERY WEAK"
    else:
        g = "WEAK"
    rec["grade"] = g
    return rec


# ------------------------------------------------------------------ cache
def _load():
    try:
        with open(PATH) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(PATH + ".tmp", "w") as f:
            json.dump(d, f)
        os.replace(PATH + ".tmp", PATH)
    except Exception as e:
        log.warning("fundamentals: could not save (%s)", e)


def cached(sym):
    """The saved record (whatever its age) or None."""
    return _load().get(str(sym).strip().upper())


def get(sym, max_wait=None, refresh=False):
    """The record of a stock: from the 7-day cache, else fetched now. Never raises; returns None if nothing could be read."""
    sym = str(sym).strip().upper()
    try:
        with _lock:
            d = _load()
            r = d.get(sym)
            if r and not refresh and time.time() - r.get("t", 0) < TTL_DAYS * 86400 and r.get("known", 0) >= 1:
                return r
        rec = fetch(sym)
        with _lock:
            d = _load()
            d[sym] = rec
            _save(d)
        return rec
    except Exception as e:
        log.warning("fundamentals: %s failed: %s", sym, e)
        return cached(sym)


def tag(sym):
    """Short text for an alert / row: 'STRONG 5/6' or '' when nothing is known. Uses the record from get()."""
    r = get(sym)
    if not r:
        return ""
    if r.get("grade") == "UNKNOWN":
        return "fundamentals unknown"
    return "%s %d/%d" % (r["grade"], r["points"], r["known"])


# ------------------------------------------------------------------ page
def _arrow(t, good):
    if t is None:
        return "<span style='color:#888'>-</span>"
    if t == "SAME":
        return "<span style='color:#aaa'>same</span>"
    ok = (t == good)
    return "<span style='color:%s'>%s</span>" % ("#3ddc84" if ok else "#ff6b6b", "increasing" if t == "UP" else "decreasing")


def _f(v, nd=2):
    return "-" if v is None else ("%.*f" % (nd, v))


def _gcol(g):
    return {"VERY STRONG": "#00e676", "STRONG": "#69f0ae", "GOOD": "#cddc39", "WEAK": "#ffb300", "VERY WEAK": "#ff5252"}.get(g, "#aaa")


def page_html(query=None):
    import html as _h
    try:
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:22px}th,td{border:1px solid #2a3140;padding:6px 8px;"
               "font-size:14px;text-align:right}th{background:#1b2230}td:nth-child(1){text-align:left}.m{color:#aab;font-size:13px;margin:6px 0 12px}a{color:#6cb6ff}input,button{padding:6px 10px;font-size:14px}</style>")
        head = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fundamentals</title>' + css + "</head><body>"
        rule = ("The six checks of your sheet COMPANY_DETAILS_FOR_TRADING: EPS increasing, debt DEcreasing, reserve increasing, net profit increasing, promoter holding increasing, operating cash flow increasing. "
                "1 point each. 6 = VERY STRONG, 5 = STRONG, 3-4 = GOOD, net profit and reserve both falling or 2 or fewer = VERY WEAK. Data: Yahoo Finance (annual) and the NSE shareholding pattern, kept 7 days. "
                "A field the sources do not give is shown as - and counts as unknown.")
        form = ("<form method=get style='margin:10px 0'><input name=sym placeholder='stock symbol, e.g. HFCL' value='%s' maxlength=30> <button>Check now</button></form>" % _h.escape(query or ""))
        out = head + "<h2>Fundamentals</h2><div class='m'>%s</div>%s" % (rule, form)
        if query:
            r = get(query, refresh=True)
            if not r:
                out += "<p>Nothing could be read for %s.</p>" % _h.escape(query)
            else:
                out += "<h3>%s &mdash; <span style='color:%s'>%s</span> (%d of %d known checks positive)</h3>" % (_h.escape(r["symbol"]), _gcol(r["grade"]), r["grade"], r["points"], r["known"])
                out += ("<table><tr><th>Check</th><th>Value</th><th>Trend</th></tr>"
                        "<tr><td>EPS</td><td>-</td><td>%s</td></tr><tr><td>Debt (Cr)</td><td>%s</td><td>%s</td></tr><tr><td>Reserve (Cr)</td><td>%s</td><td>%s</td></tr>"
                        "<tr><td>Net profit (Cr)</td><td>%s</td><td>%s</td></tr><tr><td>Promoter holding %%</td><td>%s</td><td>%s</td></tr>"
                        "<tr><td>Operating cash flow (Cr)</td><td>%s</td><td>%s</td></tr><tr><td>Share capital</td><td>-</td><td>%s</td></tr></table>"
                        % (_arrow(r.get("eps_t"), "UP"), _f(r.get("debt")), _arrow(r.get("debt_t"), "DOWN"), _f(r.get("reserve")), _arrow(r.get("res_t"), "UP"),
                           _f(r.get("np")), _arrow(r.get("np_t"), "UP"), _f(r.get("prom")), _arrow(r.get("prom_t"), "UP"), _f(r.get("ocf")), _arrow(r.get("ocf_t"), "UP"),
                           _arrow(r.get("sc_t"), "UP")))
                out += ("<table><tr><th>Market cap (Cr)</th><th>Price</th><th>Book value</th><th>PE</th><th>Reserve / debt</th></tr><tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr></table>"
                        % (_f(r.get("mcap"), 0), _f(r.get("price")), _f(r.get("bv")), _f(r.get("pe")), _f(r.get("r2d"))))
                out += "<div class='m'>Sources: " + "; ".join("%s: %s" % (_h.escape(k), _h.escape(str(v))) for k, v in r["src"].items()) + "</div>"
        allr = sorted(_load().values(), key=lambda r: (-(r.get("points") or 0), r["symbol"]))
        if allr:
            rows = "".join("<tr><td><a href='/fundamentals?sym=%s'>%s</a></td><td style='color:%s'>%s</td><td>%s / %s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                           % (_h.escape(r["symbol"]), _h.escape(r["symbol"]), _gcol(r.get("grade")), r.get("grade", "-"), r.get("points", 0), r.get("known", 0), _f(r.get("mcap"), 0), _f(r.get("pe")),
                              _f(r.get("prom")), _f(r.get("r2d")), time.strftime("%d-%m-%Y", time.localtime(r.get("t", 0)))) for r in allr)
            out += "<h3>Stocks checked so far</h3><table><tr><th>Stock</th><th>Grade</th><th>Points</th><th>Market cap Cr</th><th>PE</th><th>Promoter %%</th><th>Reserve/debt</th><th>Read on</th></tr>%s</table>" % rows
        return out + "</body></html>"
    except Exception as e:
        return "<p>Fundamentals page error: %s</p>" % _h.escape(str(e))


def install(app=None):
    try:
        if app is not None and not any(r.rule == "/fundamentals" for r in app.url_map.iter_rules()):
            from flask import request
            app.add_url_rule("/fundamentals", "fundamentals_page", lambda: page_html((request.args.get("sym") or "").strip().upper() or None))
    except Exception as e:
        log.warning("fundamentals install failed: %s", e)
