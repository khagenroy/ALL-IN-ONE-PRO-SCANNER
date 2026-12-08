# -*- coding: utf-8 -*-
# VERSION: fundamentals v10 (8 Dec 2026) = v9 + yearly revenue (Cr) kept in the record (used by order_wins.py for 'order as % of revenue'). Nothing else changed.
# (older) VERSION: fundamentals v9 (8 Dec 2026) = v8 + RESERVE and OPERATING CASH FLOW now read from NSE half-yearly filings (last 3 half-years; cash flow turned into true half-year amounts); Yahoo yearly figures stay as the fallback; filings older than 11 months are never used.
# (older) VERSION: fundamentals v8 (8 Dec 2026) = v7 + probe now opens the NEWEST Sep / Mar result (the ones that carry the balance sheet and cash flow) and lists the reserve / borrowings / cash-flow tags with values. Test page only.
# (older) VERSION: fundamentals v7 (8 Dec 2026) = v6 + PROBE page /fundamentals/probe?sym=HFCL (test only: shows what NSE returns for the company's half-yearly / quarterly results and their XBRL file, so reserve and operating cash flow can be read from NSE next). Nothing else changed.
# (older) VERSION: fundamentals v6 (8 Dec 2026) = v5 + EPS by quarter also when Yahoo has SOME quarterly share counts (missing ones filled with the latest); the page shows its version.
# (older) VERSION: fundamentals v5 (8 Dec 2026) = v4 + EPS by quarter even when Yahoo has no quarterly share count (latest share count used).
# (older) VERSION: fundamentals v4 (8 Dec 2026) = v3 + TREND OVER THE LAST 3 QUARTERS (as Khagen asked): increasing = each of the last 3 quarters higher than the one before (decreasing = each lower); anything else = MIXED, no point. Where Yahoo has fewer than 3 quarters (Indian balance sheets / cash flows are often half-yearly or yearly) the last 2 yearly figures are used and the page says so.
# (older) VERSION: fundamentals v3 (8 Dec 2026) = v2 + EPS worked out as net profit / shares when Yahoo gives no EPS row; market cap, price from Yahoo's lighter call when the 'info' call is rate limited; book value and PE worked out from the statements.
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
from datetime import datetime, timedelta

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


def _colvals(df, names):
    """{column: value} of the first row of the statement that exists (NaN skipped)."""
    out = {}
    try:
        if df is None or getattr(df, "empty", True):
            return out
        for nm in names:
            if nm in df.index:
                for c in df.columns:
                    v = _num(df.loc[nm, c])
                    if v is not None:
                        out[c] = v
                return out
    except Exception:
        pass
    return out


def _vals(d, n=3):
    """newest-first list of up to n values from a {column: value} dict."""
    return [d[c] for c in sorted(d, reverse=True)][:n]


def _series_trend(vals, same_fn=None):
    """vals newest first. 3 values: UP if both steps rise, DOWN if both fall, else MIXED. 2 values: one step. None if fewer."""
    same_fn = same_fn or (lambda new, old: _trend(new, old))
    if len(vals) >= 3:
        s1, s2 = same_fn(vals[1], vals[2]), same_fn(vals[0], vals[1])       # older step, newer step
        if s1 == "UP" and s2 == "UP":
            return "UP"
        if s1 == "DOWN" and s2 == "DOWN":
            return "DOWN"
        return "MIXED"
    if len(vals) == 2:
        return same_fn(vals[0], vals[1])
    return None


def _metric(qd, ad):
    """(latest value, trend, basis) from the quarterly dict when it has 3 values, else from the yearly dict (2 values)."""
    qv = _vals(qd, 3)
    if len(qv) >= 3:
        return qv[0], _series_trend(qv), "3 qtrs"
    av = _vals(ad, 3)
    if len(av) >= 3:
        return av[0], _series_trend(av), "3 yrs"
    if len(av) == 2:
        return av[0], _series_trend(av), "2 yrs"
    return (av[0] if av else None), None, "-"


def _ratio(nd, dd):
    out = {}
    for c in nd:
        if c in dd and dd[c]:
            out[c] = nd[c] / dd[c]
    return out


def _cr(v):
    v = _num(v)
    return None if v is None else round(v / 1e7, 2)


# ------------------------------------------------------------------ the data
def _promoter_nse(sym):
    """(list of promoter % newest first (up to 3), note) from the NSE shareholding pattern. None values when NSE does not answer."""
    try:
        import requests
        s = requests.Session()
        h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36", "Accept": "application/json,text/plain,*/*",
             "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"}
        s.get("https://www.nseindia.com", headers=h, timeout=15)
        r = s.get("https://www.nseindia.com/api/corporate-share-holdings-master?index=equities&symbol=%s" % sym, headers=h, timeout=20)
        if r.status_code != 200:
            return [], "NSE answered HTTP %s" % r.status_code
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
        if rows:
            top = rows[:3]
            return [x[1] for x in top], "NSE shareholding " + " / ".join(x[0].strftime("%b %Y") for x in top) + " (newest first)"
        return [], "NSE gave no promoter rows"
    except Exception as e:
        return [], "NSE failed: %s" % str(e)[:80]


XB_PATH = os.path.join(RESULTS_DIR, "nse_xbrl_cache.json")
STALE_DAYS = 335                    # a half-yearly filing older than this is not used (falls back to Yahoo)


def _xb_load():
    try:
        with open(XB_PATH) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _xb_values(text):
    """From an NSE XBRL text: {'reserve': Rs, 'ocf': Rs (year-to-date), 'debt': Rs} - None when a tag is not there."""
    import re
    els = re.findall(r"<[\w\-]+:([\w\-]+)([^>]*)>\s*(-?[\d\.]+)\s*</", text)
    def pick(tag, prefer):
        best = None
        for tg, attrs, val in els:
            if tg != tag:
                continue
            m = re.search(r'contextRef="([^"]+)"', attrs)
            ctx = m.group(1) if m else ""
            v = _num(val)
            if v is None:
                continue
            if ctx in prefer:
                return v
            if best is None:
                best = v
        return best
    other = pick("OtherEquity", ("OneD", "OneI"))
    if other is None:
        eq, sc = pick("Equity", ("OneD", "OneI")), pick("EquityShareCapital", ("OneD", "OneI"))
        other = (eq - sc) if (eq is not None and sc is not None) else None
    ocf = pick("CashFlowsFromUsedInOperatingActivities", ("FourD", "OneD"))
    bn, bc = pick("BorrowingsNoncurrent", ("OneD", "OneI")), pick("BorrowingsCurrent", ("OneD", "OneI"))
    debt = (bn or 0) + (bc or 0) if (bn is not None or bc is not None) else None
    return {"reserve": other, "ocf": ocf, "debt": debt}


def _nse_halfyear(sym, today=None, http=None):
    """(result dict or None, note). result: {'reserve': latest Rs cr, 'res_t', 'ocf': latest half-year Rs cr, 'ocf_t', 'res_n', 'ocf_n'}.
    Reserve = 'other equity' of the last 3 half-yearly filings (Sep / Mar). Operating cash flow = true half-year amounts: Sep filing as it is (6 months), Mar filing minus the Sep filing of the same year."""
    try:
        today = today or datetime.now()
        if http is None:
            import requests
            s = requests.Session()
            hd = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36", "Accept": "application/json,text/plain,*/*",
                  "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"}
            s.get("https://www.nseindia.com", headers=hd, timeout=15)
            http = lambda u: s.get(u, headers=hd, timeout=40)
        rows = []
        base = "https://www.nseindia.com/api/corporates-financial-results?index=equities&symbol=%s&period=Quarterly" % sym
        for extra in ("&from_date=%s&to_date=%s" % ((today - timedelta(days=1100)).strftime("%d-%m-%Y"), today.strftime("%d-%m-%Y")), ""):
            r = http(base + extra)
            if r.status_code == 200:
                d = r.json()
                rows = d if isinstance(d, list) else d.get("data", [])
                if rows:
                    break
        if not rows:
            return None, "NSE results: no rows"
        def td(x):
            try:
                return datetime.strptime(str(x.get("toDate", "")).strip()[:11], "%d-%b-%Y")
            except Exception:
                return None
        big = [x for x in rows if x.get("relatingTo") in ("Second Quarter", "Fourth Quarter") and str(x.get("xbrl", "")).startswith("http") and td(x)]
        if not big:
            return None, "NSE results: no Sep / Mar filing with data file"
        cons = [x for x in big if x.get("consolidated") == "Consolidated"]
        use = cons or big                                                         # one basis only: consolidated when the company files it, else standalone
        bydate = {}
        for x in sorted(use, key=lambda x: str(x.get("filingDate", ""))):          # a later filing of the same period replaces the earlier one
            bydate[td(x)] = x
        dates = sorted(bydate, reverse=True)[:4]
        if not dates:
            return None, "NSE results: nothing usable"
        if (today - dates[0]).days > STALE_DAYS:
            return None, "NSE results: newest half-year filing is %s - too old, not used" % dates[0].strftime("%b %Y")
        cache = _xb_load()
        vals = {}
        for dt in dates:
            url = bydate[dt]["xbrl"]
            v = cache.get(url)
            if v is None:
                r = http(url)
                if r.status_code != 200:
                    continue
                v = _xb_values(r.text)
                cache[url] = v
            vals[dt] = v
        try:
            os.makedirs(RESULTS_DIR, exist_ok=True)
            with open(XB_PATH + ".tmp", "w") as f:
                json.dump(cache, f)
            os.replace(XB_PATH + ".tmp", XB_PATH)
        except Exception:
            pass
        order = [d for d in dates if d in vals]
        res = [vals[d]["reserve"] for d in order if vals[d].get("reserve") is not None][:3]
        flows = []
        for d in order:
            ocf = vals[d].get("ocf")
            if ocf is None:
                continue
            if d.month <= 3:                                                      # March filing = 12 months: minus the September filing of the same year
                prev = [k for k in vals if k.year == d.year - 1 and k.month >= 9]
                pv = vals[prev[0]].get("ocf") if prev else None
                if pv is None:
                    continue
                flows.append(ocf - pv)
            else:
                flows.append(ocf)
        flows = flows[:3]
        out = {"res_n": len(res), "ocf_n": len(flows)}
        if res:
            out["reserve"], out["res_t"] = _cr(res[0]), _series_trend(res)
        if flows:
            out["ocf"], out["ocf_t"] = _cr(flows[0]), _series_trend(flows)
        note = "NSE results %s ... %s (%s)" % (order[-1].strftime("%b %Y"), order[0].strftime("%b %Y"), "consolidated" if cons else "standalone")
        return out, note
    except Exception as e:
        return None, "NSE results failed: %s" % str(e)[:80]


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
        try:
            qinc, qbal, qcf = t.quarterly_income_stmt, t.quarterly_balance_sheet, t.quarterly_cashflow
        except Exception as e:
            qinc = qbal = qcf = None
            rec["src"]["yahoo quarterly"] = "failed: %s" % str(e)[:60]
        EPSN, NIN = ["Diluted EPS", "Basic EPS"], ["Net Income", "Net Income Common Stockholders"]
        SHN = ["Diluted Average Shares", "Basic Average Shares"]
        BSH = ["Share Issued", "Ordinary Shares Number", "Capital Stock"]
        RESN, EQN = ["Retained Earnings"], ["Stockholders Equity", "Common Stock Equity"]
        def both(names, q, a):
            return _colvals(q, names), _colvals(a, names)
        basis = {}
        eq_, ea_ = both(EPSN, qinc, inc)
        if len(eq_) < 3 and len(ea_) < 2:                                       # no EPS row: EPS = net profit / shares
            nq, na = both(NIN, qinc, inc)
            hq, ha = both(SHN, qinc, inc)
            if not hq:
                hq = _colvals(qbal, BSH)
            if not ha:
                ha = _colvals(bal, BSH)
            if nq:                                                              # a quarter with no matching share count uses the latest one (shares barely change)
                last = (_vals(hq, 1) or _vals(ha, 1) or _vals(_colvals(bal, BSH), 1))
                if last:
                    miss = [c for c in nq if c not in hq]
                    if miss:
                        hq = dict(hq)
                        for c in miss:
                            hq[c] = last[0]
                        rec["src"]["EPS shares"] = "latest share count used for %d quarter(s) without one" % len(miss)
            eq_, ea_ = _ratio(nq, hq), _ratio(na, ha)
            rec["src"]["EPS"] = "worked out: net profit / shares"
        _e, eps_t, basis["eps"] = _metric(eq_, ea_)
        dv, debt_t, basis["debt"] = _metric(*both(["Total Debt"], qbal, bal))
        rq, ra = both(RESN, qbal, bal)
        if not rq and not ra:
            rq, ra = both(EQN, qbal, bal)
        rv, res_t, basis["res"] = _metric(rq, ra)
        nv, np_t, basis["np"] = _metric(*both(NIN, qinc, inc))
        ov, ocf_t, basis["ocf"] = _metric(*both(["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"], qcf, cf))
        _s, sc_t, basis["sc"] = _metric(*both(BSH, qbal, bal))
        rec["basis"] = basis
        rv_, _rv0 = _row(inc, ["Total Revenue", "Operating Revenue"])
        rec["rev"] = _cr(rv_)
        # book value and PE from the latest yearly figures when Yahoo 'info' did not give them
        h_y = _vals(_colvals(inc, SHN) or _colvals(bal, BSH), 1)
        e_y = _vals(_colvals(inc, EPSN), 1)
        if not e_y:
            n_y = _vals(_colvals(inc, NIN), 1)
            e_y = [n_y[0] / h_y[0]] if (n_y and h_y and h_y[0]) else []
        eq_y = _vals(_colvals(bal, EQN), 1)
        if rec.get("bv") is None and eq_y and h_y and h_y[0]:
            rec["bv"] = round(eq_y[0] / h_y[0], 2)
        if rec.get("pe") is None and rec.get("price") and e_y and e_y[0] > 0:
            rec["pe"] = round(rec["price"] / e_y[0], 1)
        rec.update(debt=_cr(dv), reserve=_cr(rv), np=_cr(nv), ocf=_cr(ov),
                   eps_t=eps_t, debt_t=debt_t, res_t=res_t, np_t=np_t, sc_t=sc_t, ocf_t=ocf_t)
    hy, hnote = _nse_halfyear(sym)                                                    # reserve and operating cash flow from NSE half-yearly filings (Yahoo has them yearly only)
    rec["src"]["NSE results"] = hnote
    if hy:
        rec.setdefault("basis", {})
        if hy.get("res_t") is not None and hy.get("res_n", 0) >= 3:
            rec["reserve"], rec["res_t"], rec["basis"]["res"] = hy["reserve"], hy["res_t"], "3 half-yrs"
        if hy.get("ocf_t") is not None and hy.get("ocf_n", 0) >= 3:
            rec["ocf"], rec["ocf_t"], rec["basis"]["ocf"] = hy["ocf"], hy["ocf_t"], "3 half-yrs"
    pv, note = _promoter_nse(sym)
    rec["src"]["promoter"] = note
    rec["prom"] = pv[0] if pv else None
    rec["prom_t"] = _series_trend(pv, lambda new, old: None if new is None or old is None else ("SAME" if abs(new - old) < PROMOTER_SAME_PP else ("UP" if new > old else "DOWN")))
    rec.setdefault("basis", {})["prom"] = "3 qtrs" if len(pv) >= 3 else ("2 qtrs" if len(pv) == 2 else "-")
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
            if r and not refresh and time.time() - r.get("t", 0) < TTL_DAYS * 86400 and r.get("known", 0) >= 1 and r.get("basis"):                       # older saved records (yearly rule) have no basis: read again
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
    if t == "MIXED":
        return "<span style='color:#ffb300'>mixed</span>"
    ok = (t == good)
    return "<span style='color:%s'>%s</span>" % ("#3ddc84" if ok else "#ff6b6b", "increasing" if t == "UP" else "decreasing")


def _tb(r, key, tkey, good):
    b = (r.get("basis") or {}).get(key, "")
    return _arrow(r.get(tkey), good) + ((" <span style='color:#889;font-size:12px'>(%s)</span>" % b) if (b and b != "-" and r.get(tkey) is not None) else "")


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
                "1 point each, when the last 3 quarters rise (or fall, for debt) one after the other; mixed = no point. 6 = VERY STRONG, 5 = STRONG, 3-4 = GOOD, net profit and reserve both falling or 2 or fewer = VERY WEAK. Data: Yahoo Finance (annual) and the NSE shareholding pattern, kept 7 days. "
                "A field the sources do not give is shown as - and counts as unknown.")
        form = ("<form method=get style='margin:10px 0'><input name=sym placeholder='stock symbol, e.g. HFCL' value='%s' maxlength=30> <button>Check now</button></form>" % _h.escape(query or ""))
        out = head + "<h2>Fundamentals <span style='font-size:12px;color:#889'>(v10)</span> <a href='/fundamentals/probe?sym=HFCL' style='font-size:12px'>NSE results probe</a></h2><div class='m'>%s</div>%s" % (rule, form)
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
                        % (_tb(r, "eps", "eps_t", "UP"), _f(r.get("debt")), _tb(r, "debt", "debt_t", "DOWN"), _f(r.get("reserve")), _tb(r, "res", "res_t", "UP"),
                           _f(r.get("np")), _tb(r, "np", "np_t", "UP"), _f(r.get("prom")), _tb(r, "prom", "prom_t", "UP"), _f(r.get("ocf")), _tb(r, "ocf", "ocf_t", "UP"),
                           _tb(r, "sc", "sc_t", "UP")))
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


def probe_html(sym):
    """TEST PAGE: raw look at the NEWEST Sep / Mar results of a company on NSE and the reserve / borrowings / cash-flow tags inside their XBRL file."""
    import html as _h
    import re
    out = []
    sym = str(sym or "").strip().upper()
    try:
        import requests
        s = requests.Session()
        h = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36", "Accept": "application/json,text/plain,*/*",
             "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.nseindia.com/"}
        s.get("https://www.nseindia.com", headers=h, timeout=15)
        r = s.get("https://www.nseindia.com/api/corporates-financial-results?index=equities&symbol=%s&period=Quarterly" % sym, headers=h, timeout=25)
        out.append("Quarterly list: HTTP %s, %d bytes" % (r.status_code, len(r.content)))
        d = r.json() if r.status_code == 200 else []
        rows = d if isinstance(d, list) else d.get("data", [])
        def fdate(x):
            try:
                return datetime.strptime(str(x.get("filingDate", "")).strip()[:11], "%d-%b-%Y")
            except Exception:
                return datetime(1970, 1, 1)
        rows = sorted(rows, key=fdate, reverse=True)
        out.append("rows: %d (newest first)" % len(rows))
        for x in rows[:8]:
            out.append("  filed %s | %s | to %s | %s | %s" % (x.get("filingDate"), x.get("relatingTo"), x.get("toDate"), x.get("consolidated"), x.get("audited")))
        big = [x for x in rows if x.get("relatingTo") in ("Second Quarter", "Fourth Quarter") and x.get("xbrl", "").startswith("http")]
        pick = ([x for x in big if x.get("consolidated") == "Consolidated"] or big or [None])[0]
        if not pick:
            out.append("No Second / Fourth Quarter result with an XBRL link found.")
        else:
            url = pick["xbrl"]
            out.append("")
            out.append("== opening: %s  (%s, to %s, %s)" % (url, pick.get("relatingTo"), pick.get("toDate"), pick.get("consolidated")))
            r = s.get(url, headers=h, timeout=40)
            out.append("HTTP %s, %d bytes" % (r.status_code, len(r.content)))
            if r.status_code == 200:
                els = re.findall(r"<([\w\-]+):([\w\-]+)([^>]*)>([^<]{1,40})</", r.text)
                out.append("elements read: %d" % len(els))
                pat = re.compile(r"Reserve|OtherEquity|Retained|Borrowing|OperatingActivities|Equity$|ShareCapital", re.I)
                shown = 0
                for pre, tg, attrs, val in els:
                    if pat.search(tg) and val.strip():
                        m = re.search(r'contextRef="([^"]+)"', attrs)
                        out.append("  %s = %s   [%s]" % (tg, val.strip(), (m.group(1) if m else "")[:40]))
                        shown += 1
                        if shown >= 70:
                            break
                if not shown:
                    names = sorted({tg for _p, tg, _a, _v in els})
                    out.append("no match; first 80 distinct tag names: " + ", ".join(names[:80]))
    except Exception as e:
        out.append("probe failed: %s" % str(e)[:200])
    return ("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Fundamentals probe</title></head>"
            "<body style='font-family:Arial;background:#0f1218;color:#e6e9ef;margin:12px'><h3>NSE results probe (test only): %s</h3>"
            "<form method=get><input name=sym value='%s'> <button>Probe</button></form><pre style='white-space:pre-wrap;font-size:12px'>%s</pre></body></html>"
            % (_h.escape(sym), _h.escape(sym), _h.escape("\n".join(out))))


def install(app=None):
    try:
        if app is not None and not any(r.rule == "/fundamentals" for r in app.url_map.iter_rules()):
            from flask import request
            app.add_url_rule("/fundamentals", "fundamentals_page", lambda: page_html((request.args.get("sym") or "").strip().upper() or None))
            app.add_url_rule("/fundamentals/probe", "fundamentals_probe", lambda: probe_html((request.args.get("sym") or "HFCL")))
    except Exception as e:
        log.warning("fundamentals install failed: %s", e)
