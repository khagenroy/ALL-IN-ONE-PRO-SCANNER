# -*- coding: utf-8 -*-
# VERSION: fundamentals v29 (25 Dec 2026, Khagen: 'update the pledge percentage') = v28 + admin page /fundamentals/pledge: paste the pledge list of Screener.in (or a CSV) and the pledge % of all those stocks is filled in one go, the grades are worked out again, and fundamentals.csv shows it (new last columns pledge_from, pledge_date). A pledge typed by hand for one stock still wins. Nothing else changed.
# (older) VERSION: fundamentals v28 (20 Dec 2026) = v27 + ETFs, index funds, gilt / gold funds and mutual funds are NOT stocks and are left out (Khagen saw QNIFTY, SBIGOLD, SBIBANKNIF ... in the list: 'listed all ETF and mutual fund also'): (1) Yahoo says what a symbol is (quoteType ETF / MUTUALFUND / INDEX) and the record is marked fund; (2) the names in Dhan's scrip master (ETF, BEES, FUND, GILT, LIQUID, INDEX, NIFTY, SENSEX ...) are used to leave them out of the stock list; (3) funds are hidden from the list, the CSV and the counts and are not read again.
# (older) VERSION: fundamentals v27 (20 Dec 2026) = v26 + NEW-DATA ALERT (Khagen: 'I need alert when the scanner get some new data because then I know something may have to be put manually'): at the end of the Saturday/Sunday read ONE alert (phone, Telegram and the /alerts page, through early_follow.relay_alert) lists the stocks whose NEW data was found this week in ANY of the 15 points (a trend mark changed or newly read, a ratio newly read or its pass/fail flipped, a new quarter, a changed promoter holding) - and marks the ones where you typed numbers by hand (check them). The same list is shown in a box on /fundamentals. Alert only: no order, no change to the swing pages, no change to the grade.
# (older) VERSION: fundamentals v26 (20 Dec 2026) = v25 + WARNING LINE for a very high promoter pledge (Q_PLEDGE_WARN = 30 %, top of file): red line on the stock page, red '! pledge X%' beside the grade in the list, 'warning' column in the CSV, 'WARNING:' text in the alert tags. The grade is NOT changed (Khagen: 'a warning line though it is strong').
# (older) VERSION: fundamentals v25 (20 Dec 2026) = v24 + FIX symbols with & (GVT&D, M&M, J&KBANK...): the links were not encoded, so ?sym=GVT&D opened / SAVED the stock 'GVT' (Khagen: pledge saved but not shown in the list). Links are encoded now and old links are put together again.
# (older) VERSION: fundamentals v24 (20 Dec 2026) = v23 + TYPED NUMBERS ONLY FILL GAPS: at every weekend re-read, a field the scanner can now read by itself (3 quarters / 3 half-years for the six checks, any value for the ratios and market data) keeps the AUTOMATIC value and the number you typed for it is dropped from the manual file (Khagen: 'if later the scanner can read it automatically, why do I need to type'). Fields still missing keep your typed number.
# (older) VERSION: fundamentals v23 (20 Dec 2026) = v22 + the header row of the stock list is FROZEN (stays on top while you scroll the list; the list scrolls inside its own box, 80% of the screen height). The page's How-to-use box comes from page_help.py.
# (older) VERSION: fundamentals v22 (20 Dec 2026) = v21 + DEBT counts when NOT RISING (falling or flat) and PROMOTER HOLDING counts when NOT FALLING (rising or flat) (Khagen: 'means if not raising it is a good sign ... same for promoter holding'). A series with no step in the wrong direction is 'FLAT' = 1 point for these two checks only. Applies to the automatic reads and to numbers typed on the manual page.
# (older) VERSION: fundamentals v21 (20 Dec 2026) = v20 + the six check columns show a third mark: amber ~ when the trend is flat or up-and-down (SAME / MIXED): no point, but not going the wrong way; a red cross now means really the wrong way (debt rising, the others falling). Points and grade are NOT changed.
# (older) VERSION: fundamentals v20 (20 Dec 2026) = v19 but the nine ratio rules are written plainly in the headers (ROCE >15, pledge <10, PEG <1.5 ...) and are now STRICT (above / below the limit, not equal) so the header tells exactly what passes. Nothing else changed.
# (older) VERSION: fundamentals v19 (20 Dec 2026) = v18 + each column header of the list shows its pass rule (rising / falling / >= 15 ...), read from the limits at the top of the file. Nothing else changed.
# (older) VERSION: fundamentals v18 (20 Dec 2026) = v17 + the stock LIST shows all 15 checks, one column each (Khagen: 'can we list all 15 point here'): six check marks (tick / cross / dash) and the nine ratio values coloured green / red / grey by their rule. Nothing else changed.
# (older) VERSION: fundamentals v17 (20 Dec 2026) = v16 + MANUAL DATA (Khagen: 'make the manual version also so that I can input the data when required'): admin-only page /fundamentals/manual?sym=XXX where you type the last 3 quarters of EPS, net profit, debt, reserve, operating cash flow, promoter % and/or the nine ratios (and market cap / price / PE) for a stock; a blank box keeps the automatic value. The trends use the SAME rules as the automatic ones, the stock is re-graded at once, and the weekend refresh never overwrites your numbers (they are put back on top of every automatic read). Saved in results/fundamentals_manual.json on the disk. Remove button per stock. Marked 'manual' on the page and in the CSV.
# (older) VERSION: fundamentals v16 (20 Dec 2026) = v15 but a saved record is kept 6 days (was 49): every Saturday/Sunday ALL stocks are read again, so a published result is picked up at most 1 week later (Khagen: '1 week late only'). Nothing else changed.
# (older) VERSION: fundamentals v15 (20 Dec 2026) = v14 + WEEKLY FRESHNESS (Khagen: 'max 7 weeks late after it publish'): a saved record is kept 49 days (7 weeks, was 100); every Saturday/Sunday the scanner reads again every stock older than 49 days, so a new result is picked up at most 7 weeks after it is published. Nothing else changed.
# (older) VERSION: fundamentals v14 (20 Dec 2026) = v13 but ONE RATING (Khagen: 'make it one rating system not 2 parts'): the six checks and the nine ratios are now 15 checks in the SAME points and the SAME grade (share of known checks that pass: 85%+ VERY STRONG, 70%+ STRONG, 45%+ GOOD, 25%+ WEAK, below VERY WEAK; net profit AND reserve both falling = VERY WEAK; fewer than 4 known = UNKNOWN). No separate quality grade any more.
# (older) VERSION: fundamentals v13 (20 Dec 2026) = v12 + QUALITY RATING (named by Khagen 20 Dec 2026): nine ratios beside the six checks - ROCE, ROE, debt/equity, promoter pledge %, sales growth, profit growth, operating margin, PEG, current ratio - each a pass/fail against a limit at the top of this file, rated VERY STRONG / STRONG / GOOD / WEAK / VERY WEAK like the six checks. The six-check grade and points are NOT changed. Saved records without the ratios are read again on the next weekend pass.
# (older) VERSION: fundamentals v12 (20 Dec 2026) = v11 + QUARTERLY AUTO-REFRESH: once the all-stocks check has finished, every Saturday/Sunday the scanner looks for stocks whose saved record is older than 100 days and reads only those again (about one weekend run per quarter, nothing to press). Nothing else changed.
# (older) VERSION: fundamentals v11 (20 Dec 2026) = v10 + ALL-STOCKS CHECK (named by Khagen 20 Dec 2026): every NSE stock is read ONCE, slowly, in the background, ONLY on Saturday and Sunday (market off), biggest companies first; the result is saved on the disk (results/fundamentals.json) and kept 100 days (was 7), so nothing is read again until new results are out. Page /fundamentals shows the progress, filter links (grade / points) and CSV download /fundamentals.csv (fundamentals_DD-MM-YYYY.csv). No new Render variable. Nothing else changed.
# (older) VERSION: fundamentals v10 (8 Dec 2026) = v9 + yearly revenue (Cr) kept in the record (used by order_wins.py for 'order as % of revenue'). Nothing else changed.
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

GRADE (v14: ONE rating over 15 checks = the six checks above + nine ratios: ROCE, ROE, debt/equity, promoter pledge %, sales growth, profit growth, operating margin, PEG, current ratio; limits Q_* at the top)
  grade = share of the KNOWN checks that pass:  85%+ VERY STRONG, 70%+ STRONG, 45%+ GOOD, 25%+ WEAK, below that VERY WEAK
  net profit AND reserve both falling          VERY WEAK
  A check whose data could not be read counts as UNKNOWN (no point, not counted). Fewer than 4 known checks = UNKNOWN.

DATA IS FETCHED ONLY FOR STOCKS THAT ARE ASKED FOR (a swing signal, or the /fundamentals page) and kept 7 days on the disk (results/fundamentals.json): fundamentals change once a quarter, so this is a
few calls a day, not 500. Yahoo and NSE are free, unofficial sources: a field they do not give is shown as "-" and counted as unknown, never guessed. The page shows, per field, where it came from.
Places NO order. Any error is caught and logged.
"""
import os
import re
import json
import time
import logging
import threading
from urllib.parse import quote as _q
from datetime import datetime, timedelta

import pandas as pd

log = logging.getLogger("fundamentals")

TTL_DAYS = 6                       # v16: 6 days - every weekend all stocks are older than this, so all are read again (v15: 49; v11-v14: 100; before v11: 7)
# v13 quality limits (change here): a ratio passes when it is above (ROCE, ROE, growth, margin, current ratio) or below (debt/equity, pledge, PEG) its limit - v20: strictly, equal does not pass
Q_ROCE_MIN = 15.0                  # return on capital employed %, at least
Q_ROE_MIN = 15.0                   # return on equity %, at least
Q_DE_MAX = 1.0                     # debt / equity, at most
Q_PLEDGE_WARN = 30.0                # v26: promoter pledge % at or above this = a red WARNING line next to the grade (the grade itself is not changed)
Q_PLEDGE_MAX = 10.0                # promoter pledged % of promoter shares, at most
Q_SALES_G_MIN = 10.0               # sales growth %, at least
Q_PROFIT_G_MIN = 10.0              # profit growth %, at least
Q_OPM_MIN = 10.0                   # operating profit margin %, at least
Q_PEG_MAX = 1.5                    # PEG ratio, above 0 and at most
Q_CR_MIN = 1.2                     # current ratio, at least
ALL_PAUSE_SEC = 4.0                # v11: wait between two stocks of the all-stocks check (Yahoo and NSE block fast calls)
ALL_BACKOFF_SEC = 90.0             # v11: wait when a stock came back with nothing (rate limited), then it is tried again at the end
ALL_RUN_DAYS = (5, 6)              # v11: the all-stocks check runs ONLY on Saturday (5) and Sunday (6)
FLAT_PCT = 0.5                     # a change smaller than this % counts as SAME (no point)
PROMOTER_SAME_PP = 0.05            # promoter holding change smaller than this many percentage points = SAME
MIN_KNOWN = 4                      # fewer known checks than this = grade UNKNOWN
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "fundamentals.json")
STATE_PATH = os.path.join(RESULTS_DIR, "fundamentals_all_state.json")
MAN_PATH = os.path.join(RESULTS_DIR, "fundamentals_manual.json")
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


def _series_trend_ok(vals, wrong, same_fn=None):
    """v22: like _series_trend, but a flat or up-and-down series in which NO step goes the wrong way is 'FLAT' (counts as good for debt and promoter holding).
    wrong = the bad step: 'UP' for debt, 'DOWN' for promoter holding."""
    same_fn = same_fn or (lambda new, old: _trend(new, old))
    t = _series_trend(vals, same_fn)
    if t in ("MIXED", "SAME") and len(vals) >= 2:
        steps = [same_fn(vals[i], vals[i + 1]) for i in range(min(len(vals), 3) - 1)]
        if wrong not in steps:
            return "FLAT"
    return t


def _metric(qd, ad, wrong=None):
    """(latest value, trend, basis) from the quarterly dict when it has 3 values, else from the yearly dict (2 values)."""
    qv = _vals(qd, 3)
    _st = (lambda v: _series_trend_ok(v, wrong)) if wrong else _series_trend
    if len(qv) >= 3:
        return qv[0], _st(qv), "3 qtrs"
    av = _vals(ad, 3)
    if len(av) >= 3:
        return av[0], _st(av), "3 yrs"
    if len(av) == 2:
        return av[0], _st(av), "2 yrs"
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
_PLEDGE_SEEN = {}                  # v13: pledge % when NSE's shareholding rows carry it (not all do; then the ratio stays unknown)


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
            _pl = None
            for _k in ("pledged", "pledge", "encumbered", "pledgedPercent", "pr_pledged_pct"):
                if x.get(_k) is not None:
                    _pl = _num(x.get(_k))
                    break
            if _pl is not None:
                _PLEDGE_SEEN[sym] = _pl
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
    inc = bal = None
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
        if str(info.get("quoteType") or "").upper() in ("ETF", "MUTUALFUND", "INDEX"):
            rec["fund"] = True                                                     # v28: Yahoo says it is a fund, not a company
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
        try:
            _qc = [c for c in getattr(qinc, "columns", [])]
            rec["lq"] = max(_qc).strftime("%Y-%m-%d") if _qc else None            # v27: date of the newest quarter Yahoo has (to notice a NEW quarter)
        except Exception:
            rec["lq"] = None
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
        dv, debt_t, basis["debt"] = _metric(*both(["Total Debt"], qbal, bal), wrong="UP")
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
    rec["pledge"] = _PLEDGE_SEEN.pop(sym, None)
    rec["src"]["promoter"] = note
    rec["prom"] = pv[0] if pv else None
    rec["prom_t"] = _series_trend_ok(pv, "DOWN", lambda new, old: None if new is None or old is None else ("SAME" if abs(new - old) < PROMOTER_SAME_PP else ("UP" if new > old else "DOWN")))
    rec.setdefault("basis", {})["prom"] = "3 qtrs" if len(pv) >= 3 else ("2 qtrs" if len(pv) == 2 else "-")
    if rec.get("prom") is None and info.get("heldPercentInsiders") is not None:           # fallback: today's insider % (no trend)
        rec["prom"] = round(float(info["heldPercentInsiders"]) * 100.0, 2)
        rec["src"]["promoter"] = (note + "; today's insider % from Yahoo (no trend)")
    _apply_manual_six(rec, True)                                                      # v17/v24: numbers typed by you fill the gaps; a value the scanner now reads by itself wins and your number is dropped
    quality(rec, info, inc, bal)
    grade(rec)
    return rec


def _pct(v):
    x = _num(v)
    return round(x * 100.0, 2) if x is not None else None


def quality(rec, info, inc, bal):
    """v13: adds the nine quality ratios and q_points / q_known / q_grade to rec. A ratio the sources do not give is unknown (no point, not counted)."""
    info = info or {}
    try:
        ebit, _e1 = _row(inc, ["EBIT", "Operating Income"])
        rev, rev0 = _row(inc, ["Total Revenue", "Operating Revenue"])
        npl, np0 = _row(inc, ["Net Income", "Net Income Common Stockholders"])
        ta, _t1 = _row(bal, ["Total Assets"])
        cl, _c1 = _row(bal, ["Current Liabilities", "Total Current Liabilities"])
        eq, _q1 = _row(bal, ["Stockholders Equity", "Common Stock Equity"])
        roce = round(ebit / (ta - cl) * 100.0, 2) if (ebit is not None and ta is not None and cl is not None and ta - cl > 0) else None
        roe = _pct(info.get("returnOnEquity"))
        de = _num(info.get("debtToEquity"))
        de = round(de / 100.0, 2) if de is not None else None
        if de is None and rec.get("debt") is not None and eq is not None and eq > 0:
            de = round(rec["debt"] / _cr(eq), 2)
        sg = _pct(info.get("revenueGrowth"))
        if sg is None and rev is not None and rev0:
            sg = round((rev - rev0) / abs(rev0) * 100.0, 2)
        pg = _pct(info.get("earningsGrowth"))
        if pg is None and npl is not None and np0:
            pg = round((npl - np0) / abs(np0) * 100.0, 2)
        opm = _pct(info.get("operatingMargins"))
        if opm is None and ebit is not None and rev:
            opm = round(ebit / rev * 100.0, 2)
        peg = _num(info.get("trailingPegRatio") if info.get("trailingPegRatio") is not None else info.get("pegRatio"))
        cr = _num(info.get("currentRatio"))
        rec.update(roce=roce, roe=roe, de=de, sg=sg, pg=pg, opm=opm, peg=peg, cr=cr)
    except Exception as e:
        rec.setdefault("src", {})["quality"] = "failed: %s" % str(e)[:80]
    _apply_manual_ratios(rec, True)
    return _q_score(rec)


def _q_score(rec):
    """v17: the pass / fail of the nine ratios from the values already in rec (also used after a manual entry)."""
    tests = [("roce", lambda v: v > Q_ROCE_MIN), ("roe", lambda v: v > Q_ROE_MIN), ("de", lambda v: v < Q_DE_MAX), ("pledge", lambda v: v < Q_PLEDGE_MAX),
             ("sg", lambda v: v > Q_SALES_G_MIN), ("pg", lambda v: v > Q_PROFIT_G_MIN), ("opm", lambda v: v > Q_OPM_MIN), ("peg", lambda v: 0 < v < Q_PEG_MAX), ("cr", lambda v: v > Q_CR_MIN)]
    known = pts = 0
    flags = {}
    for k, fn in tests:
        v = _num(rec.get(k))
        if v is None:
            flags[k] = None
            continue
        known += 1
        ok = bool(fn(v))
        flags[k] = ok
        pts += 1 if ok else 0
    rec["q_points"], rec["q_known"], rec["q_flags"] = pts, known, flags
    return rec


# ------------------------------------------------------------------ v17: manual data
MAN_SERIES = [("eps", "EPS (Rs)", "eps_t", None), ("np", "Net profit (Cr)", "np_t", "np"), ("debt", "Debt (Cr)", "debt_t", "debt"), ("res", "Reserve (Cr)", "res_t", "reserve"),
              ("ocf", "Operating cash flow (Cr)", "ocf_t", "ocf"), ("prom", "Promoter holding %", "prom_t", "prom")]
MAN_RATIOS = [("roce", "ROCE %"), ("roe", "ROE %"), ("de", "Debt / equity"), ("pledge", "Promoter pledge %"), ("sg", "Sales growth %"), ("pg", "Profit growth %"),
              ("opm", "Operating margin %"), ("peg", "PEG ratio"), ("cr", "Current ratio")]
MAN_EXTRA = [("mcap", "Market cap (Cr)"), ("price", "Price"), ("pe", "PE"), ("bv", "Book value")]


def _man_load():
    try:
        with open(MAN_PATH) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _man_save(d):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(MAN_PATH + ".tmp", "w") as f:
            json.dump(d, f)
        os.replace(MAN_PATH + ".tmp", MAN_PATH)
        return True
    except Exception as e:
        log.warning("fundamentals manual: could not save (%s)", e)
        return False


AUTO_GOOD = ("3 qtrs", "3 half-yrs")        # v24: when the automatic read itself has three quarters (or half-years), the typed numbers are no longer needed


def _man_drop(sym, kind, key):
    """v24: the scanner can read this value by itself now -> forget the number you typed (so you do not have to correct it every quarter)."""
    try:
        with _lock:
            d = _man_load()
            e = d.get(sym)
            if not e or key not in (e.get(kind) or {}):
                return
            e[kind].pop(key, None)
            if not any(e.get(k) for k in ("series", "ratios", "extra")):
                d.pop(sym, None)
            _man_save(d)
    except Exception as ex:
        log.warning("fundamentals manual: could not drop %s %s (%s)", sym, key, ex)


def _apply_manual_six(rec, auto_first=False):
    """Puts the typed series (newest first) on top of the automatic values and works the trend out with the usual rule.
    auto_first=True (a fresh read from the sources): a field the scanner reads by itself with 3 quarters keeps the AUTOMATIC value and your typed number is dropped."""
    sym = str(rec.get("symbol", "")).upper()
    m = _man_load().get(sym)
    if not m:
        return rec
    rec.setdefault("basis", {})
    rec.setdefault("src", {})
    for key, _lbl, tkey, vkey in MAN_SERIES:
        vals = [_num(v) for v in (m.get("series", {}).get(key) or [])]
        vals = [v for v in vals if v is not None]
        if len(vals) < 2:
            continue
        if auto_first and rec["basis"].get(key) in AUTO_GOOD and rec.get(tkey) is not None:
            _man_drop(sym, "series", key)
            continue
        if key == "prom":
            rec[tkey] = _series_trend_ok(vals, "DOWN", lambda new, old: None if new is None or old is None else ("SAME" if abs(new - old) < PROMOTER_SAME_PP else ("UP" if new > old else "DOWN")))
        elif key == "debt":
            rec[tkey] = _series_trend_ok(vals, "UP")
        else:
            rec[tkey] = _series_trend(vals)
        if vkey:
            rec[vkey] = vals[0]
        rec["basis"][key] = "manual %d" % len(vals)
    for k, _lbl in MAN_EXTRA:
        if m.get("extra", {}).get(k) is not None:
            if auto_first and rec.get(k) is not None:
                _man_drop(sym, "extra", k)
                continue
            rec[k] = m["extra"][k]
    m = _man_load().get(sym)
    if not m or not any(m.get(k) for k in ("series", "ratios", "extra")):
        rec["manual"] = False
        rec["src"].pop("manual", None)
        return rec
    rec["src"]["manual"] = "numbers typed by you on %s" % m.get("date", "-")
    rec["manual"] = True
    return rec


# ------------------------------------------------------------------ v29: pledge % of many stocks from a pasted list
PLEDGE_PATH = os.path.join(RESULTS_DIR, "pledge_list.json")      # {"rows": {SYMBOL: [value, "DD-MM-YYYY"]}, "zero": "DD-MM-YYYY" or ""}
_pl_cache = {"mt": None, "d": {"rows": {}, "zero": ""}}


def _pl_load():
    try:
        mt = os.stat(PLEDGE_PATH).st_mtime_ns
        if mt != _pl_cache["mt"]:
            with open(PLEDGE_PATH) as f:
                d = json.load(f)
            _pl_cache.update(mt=mt, d={"rows": dict(d.get("rows") or {}), "zero": d.get("zero") or ""})
    except FileNotFoundError:
        _pl_cache.update(mt=None, d={"rows": {}, "zero": ""})
    except Exception as e:
        log.warning("pledge list unreadable: %s", e)
    return _pl_cache["d"]


def _pl_apply(rec):
    d = _pl_load()
    x = d["rows"].get(str(rec.get("symbol", "")).upper()) or ([0.0, d["zero"]] if d["zero"] else None)
    if x:
        rec["pledge"] = x[0]
        rec["pledge_from"], rec["pledge_date"] = ("Screener list" if x[0] or str(rec.get("symbol", "")).upper() in d["rows"] else "not in the full Screener list = 0"), x[1]
    return rec


def pledge_parse(text):
    """Lines "SYMBOL,12.5" or a CSV with a header (NSE Code / Symbol + a column with 'pledg'). Returns ({symbol: value}, [lines that could not be used])."""
    import csv as _csv
    rows = [r for r in _csv.reader(str(text or "").lstrip("\ufeff").replace("\t", ",").splitlines()) if any(c.strip() for c in r)]
    out, bad = {}, []
    ci, cp = 0, 1
    for r in rows:
        low = [c.strip().lower() for c in r]
        if any("pledg" in c for c in low) and any(c in ("nse code", "nse", "symbol", "nse symbol", "stock") for c in low):
            ci = next(i for i, c in enumerate(low) if c in ("nse code", "nse", "symbol", "nse symbol", "stock"))
            cp = next(i for i, c in enumerate(low) if "pledg" in c)
            continue
        try:
            sym = r[ci].strip().upper()
            v = float(r[cp].replace("%", "").strip())
            if not re.match(r"^[A-Z0-9][A-Z0-9&\-]{0,19}$", sym) or sym.isdigit() or not 0 <= v <= 100:
                raise ValueError
            out[sym] = round(v, 2)
        except Exception:
            bad.append(", ".join(r)[:60])
    return out, bad


def pledge_import(text, zero=False):
    """Adds the pasted rows to the list and works out the grade of every saved stock again. Returns a message."""
    new, bad = pledge_parse(text)
    if not new and not zero:
        return "NOT saved: no line with an NSE symbol and a pledge % was found"
    day = time.strftime("%d-%m-%Y", time.gmtime(time.time() + 19800))
    with _lock:
        d = _pl_load()
        d = {"rows": dict(d["rows"]), "zero": d["zero"]}
        d["rows"].update({k: [v, day] for k, v in new.items()})
        if zero:
            if len(d["rows"]) < 300:
                return "NOT saved: only %d stocks are in the list, so it cannot be the full list yet. Paste all pages first." % len(d["rows"])
            d["zero"] = day
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(PLEDGE_PATH + ".tmp", "w") as f:
            json.dump(d, f)
        os.replace(PLEDGE_PATH + ".tmp", PLEDGE_PATH)
        db = _load()
        hit = ch = 0
        for k, rec in db.items():
            if is_fund(rec) or not (k in new or zero):
                continue
            g0 = rec.get("grade")
            regrade(rec)
            hit += 1
            ch += rec.get("grade") != g0
        _save(db)
    return "Saved %d stocks (%d in the list now). %d of the checked stocks updated, grade changed for %d.%s" % (
        len(new), len(d["rows"]), hit, ch, (" Not used: %d line(s), for example: %s" % (len(bad), bad[0])) if bad else "")


def pledge_clear():
    with _lock:
        syms = set(_pl_load()["rows"])
        z = bool(_pl_load()["zero"])
        if os.path.exists(PLEDGE_PATH):
            os.remove(PLEDGE_PATH)
        _pl_cache.update(mt=None, d={"rows": {}, "zero": ""})
        db = _load()
        for k, rec in db.items():
            if (z or k in syms) and rec.pop("pledge_from", None):
                rec.pop("pledge_date", None)
                rec["pledge"] = None
                regrade(rec)
        _save(db)
    return "The pledge list was removed."


def pledge_html(msg=""):
    import html as _h
    d = _pl_load()
    rows = "".join("<tr><td><a href='/fundamentals?sym=%s'>%s</a></td><td>%.2f</td><td>%s</td></tr>" % (_q(k, safe=""), _h.escape(k), v[0], _h.escape(v[1])) for k, v in sorted(d["rows"].items(), key=lambda x: -x[1][0]))
    return (r"""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Pledge list</title><style>body{font-family:system-ui,sans-serif;margin:14px;background:#0f1218;color:#e6e9ef}
.m{color:#aab;font-size:14px;max-width:900px;line-height:1.6}a{color:#6cb6ff}#p{min-height:90px;max-height:160px;overflow:auto;border:2px dashed #4a5a78;border-radius:8px;padding:10px;background:#fff;color:#222;max-width:900px}textarea{width:100%%;max-width:900px;height:170px;background:#1b2230;color:#e6e9ef;border:1px solid #2a3140;border-radius:8px;padding:8px;font-family:monospace;box-sizing:border-box}
button{background:#2563eb;color:#fff;border:0;border-radius:7px;padding:10px 18px;font-size:15px;cursor:pointer}#i{color:#f0b429;font-weight:700}.w{overflow:auto;max-height:60vh;display:inline-block;margin-top:8px}.w table{display:table!important;border-collapse:separate;border-spacing:0}.w th,.w td{border-right:1px solid #2a3140;border-bottom:1px solid #2a3140;padding:6px 12px}.w th{position:sticky;top:0;background:#1b2230}</style></head><body>
<h2>PROMOTER PLEDGE - fill many stocks in one go</h2>%s<div class=m><b>1.</b> On Screener.in open your <b>Pledged percentage</b> page, 50 results per page. Press <b>Ctrl+A</b>, then <b>Ctrl+C</b>.<br><b>2.</b> Click in the white box and press <b>Ctrl+V</b>. The stock symbols and pledge %% appear below it.<br>
<b>3.</b> Do the same for the next pages. They are added to the same list.<br><b>4.</b> Press <b>Save</b>.</div><p><div id=p contenteditable=true></div><p id=i></p>
<form method=post><textarea name=t id=t placeholder='SYMBOL,pledge    (or paste a CSV with the columns NSE Code and Pledged percentage)'></textarea>
<p class=m><label><input type=checkbox name=zero value=1> I have pasted <b>ALL</b> pages: write 0%% for every other stock. (Leave this empty if you are not sure.)</label></p><button name=save value=1>Save</button></form>
<h3>In the list now: %d stocks%s</h3>%s<form method=post onsubmit="return confirm('Remove the whole pledge list?')"><p><button name=clear value=1 style='background:#7a1f1f'>Remove the whole list</button></p></form><p><a href='/fundamentals'>Fundamentals</a> &middot; <a href='/fundamentals.csv'>Fundamentals CSV</a> &middot; <a href='/'>Home</a></p>
<script>(function(){var p=document.getElementById('p'),t=document.getElementById('t'),n=document.getElementById('i');p.addEventListener('paste',function(ev){ev.preventDefault();var h=(ev.clipboardData||window.clipboardData).getData('text/html');
if(!h){n.textContent='No table found in what you copied. Copy the page itself with Ctrl+A, Ctrl+C.';return}
var d=new DOMParser().parseFromString(h,'text/html'),have={},add=0,bse=0,col=-1,nopl=true;t.value.split('\n').forEach(function(l){var a=l.split(',');if(a[0])have[a[0].trim()]=1});
[].forEach.call(d.querySelectorAll('tr'),function(r){var c=[].slice.call(r.children),k=-1;c.forEach(function(x,i){if(/pledg/i.test(x.textContent)&&!x.querySelector('a[href*="/company/"]'))k=i});if(k>=0){col=k;nopl=false;return}
var a=r.querySelector('a[href*="/company/"]');if(!a||col<0||!c[col])return;var m=/\/company\/([^\/?#]+)/.exec(a.getAttribute('href')||''),v=parseFloat(c[col].textContent.replace(/[%%,\s]/g,''));if(!m||isNaN(v))return;var s=decodeURIComponent(m[1]).toUpperCase();
if(/^\d+$/.test(s)){bse++;return}if(have[s])return;have[s]=1;add++;t.value+=(t.value&&!/\n$/.test(t.value)?'\n':'')+s+','+v});
n.textContent=nopl?'The Pledged column was not found in what you copied. Copy the whole page with Ctrl+A.':add+' stocks added, '+Object.keys(have).length+' ready to save.'+(bse?' '+bse+' BSE-only companies left out.':'')+' Paste the next page or press Save.'})})()</script></body></html>"""
            % (("<p style='color:%s'><b>%s</b></p>" % ("#ff8a80" if msg.startswith("NOT") else "#69f0ae", _h.escape(msg))) if msg else "", len(d["rows"]),
               (", all other stocks = 0%% (since %s)" % _h.escape(d["zero"])) if d["zero"] else "", ("<div class=w><table><tr><th>Stock</th><th>Pledge %%</th><th>Entered</th></tr>%s</table></div>" % rows) if rows else ""))


def _apply_manual_ratios(rec, auto_first=False):
    sym = str(rec.get("symbol", "")).upper()
    m = _man_load().get(sym)
    if m:
        for k, _lbl in MAN_RATIOS:
            if m.get("ratios", {}).get(k) is not None:
                if auto_first and rec.get(k) is not None:       # v24: the scanner read it by itself -> automatic value stays, typed number dropped
                    _man_drop(sym, "ratios", k)
                    continue
                rec[k] = m["ratios"][k]
    typed = _man_load().get(sym) or {}
    if (typed.get("ratios") or {}).get("pledge") is None:
        _pl_apply(rec)                                        # v29: the pasted Screener list (a number typed by hand for this stock wins)
    else:
        rec["pledge_from"], rec["pledge_date"] = "typed by you", typed.get("date", "")
    if auto_first and rec.get("manual"):                  # v24: every typed number may have been dropped just now -> take the star away
        m = _man_load().get(sym)
        if not m or not any(m.get(k) for k in ("series", "ratios", "extra")):
            rec["manual"] = False
            (rec.get("src") or {}).pop("manual", None)
    return rec


def regrade(rec):
    """Re-works the trends, the ratio pass/fail and the grade of a saved record from the manual numbers (no new download)."""
    _apply_manual_six(rec)
    _apply_manual_ratios(rec)
    _q_score(rec)
    grade(rec)
    return rec


def manual_save(sym, form):
    """form = dict of strings. Blank = leave automatic. Returns (ok, message)."""
    sym = str(sym).strip().upper()
    if not sym:
        return False, "type the stock symbol"
    series, ratios, extra = {}, {}, {}
    for key, _l, _t, _v in MAN_SERIES:
        vals = [_num(form.get("%s_%d" % (key, i))) for i in (1, 2, 3)]
        vals = [v for v in vals if v is not None]
        if len(vals) == 1:
            return False, "%s: type at least 2 quarters (latest first) or leave all boxes empty" % _l
        if vals:
            series[key] = vals
    for k, _l in MAN_RATIOS:
        v = _num(form.get("r_" + k))
        if v is not None:
            ratios[k] = v
    for k, _l in MAN_EXTRA:
        v = _num(form.get("x_" + k))
        if v is not None:
            extra[k] = v
    if not (series or ratios or extra):
        return False, "nothing typed"
    with _lock:
        d = _man_load()
        d[sym] = {"series": series, "ratios": ratios, "extra": extra, "date": time.strftime("%d-%m-%Y", time.gmtime(time.time() + 19800))}
        if not _man_save(d):
            return False, "could not save on the disk"
        db = _load()
        rec = db.get(sym) or {"symbol": sym, "t": time.time(), "src": {}, "basis": {}}
        regrade(rec)
        rec.setdefault("basis", {})
        if not rec["basis"]:
            rec["basis"] = {"manual": "manual"}
        if rec.get("q_known") is None:
            rec["q_known"] = 0
        db[sym] = rec
        _save(db)
    return True, "saved %s: %s %s/%s" % (sym, rec.get("grade"), rec.get("points"), rec.get("known"))


def manual_remove(sym):
    sym = str(sym).strip().upper()
    with _lock:
        d = _man_load()
        if sym in d:
            d.pop(sym)
            _man_save(d)
    rec = get(sym, refresh=True)                                                          # read it again from the sources, without the typed numbers
    return "removed manual data of %s%s" % (sym, (": now %s %s/%s" % (rec.get("grade"), rec.get("points"), rec.get("known"))) if rec else "")


def _sym_arg(req):
    """v25: the symbol of the page address. A symbol with & (GVT&D, M&M, J&KBANK ...) written as ?sym=GVT&D (old links without encoding) is put together again."""
    s = (req.values.get("sym") or "").strip()
    for k, v in req.args.items():
        if v == "" and k not in ("sym", "grade", "min", "q", "both", "msg", "run"):
            s += "&" + k
    return s.strip().upper()


def manual_html(sym="", msg=""):
    import html as _h
    sym = (sym or "").strip().upper()
    m = _man_load().get(sym, {})
    rec = _load().get(sym) or {}
    css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:18px}th,td{border:1px solid #2a3140;padding:6px 8px;font-size:14px}"
           "th{background:#1b2230}.m{color:#aab;font-size:13px;margin:6px 0 12px}a{color:#6cb6ff}input,button{padding:6px 8px;font-size:14px}input.n{width:90px}.ok{color:#69f0ae}</style>")
    out = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fundamentals - manual data</title>' + css + "</head><body>"
    out += "<h2>Fundamentals - type the data yourself</h2><div class='m'>Type only what you want to set. <b>A blank box keeps the automatic value.</b> Quarters: latest first (3 boxes; 2 are enough). The trend uses the same rule as the automatic one. Your numbers fill only the GAPS: at the weekend refresh, a value the scanner can now read by itself (3 quarters) is used instead and your typed number is removed - so you type again only for what stays missing. <a href='/fundamentals' target=_blank rel=noopener>back to /fundamentals</a></div>"
    if msg:
        out += "<p class='ok'><b>%s</b></p>" % _h.escape(msg)
    out += "<form method=get style='margin:8px 0'><input name=sym placeholder='stock symbol' value='%s' maxlength=30> <button>Open</button></form>" % _h.escape(sym)
    if sym:
        sv = m.get("series", {})
        out += "<form method=post action='/fundamentals/manual'><input type=hidden name=sym value='%s'><h3>%s</h3>" % (_h.escape(sym), _h.escape(sym))
        if rec:
            out += "<div class='m'>Now: %s %s/%s%s</div>" % (_h.escape(str(rec.get("grade"))), rec.get("points"), rec.get("known"), " (has manual numbers, entered %s)" % _h.escape(str(m.get("date"))) if m else "")
        out += "<table><tr><th>Check</th><th>Latest quarter</th><th>Quarter before</th><th>One more before</th></tr>"
        for key, lbl, _t, _v in MAN_SERIES:
            cur = sv.get(key) or []
            out += "<tr><td>%s</td>%s</tr>" % (_h.escape(lbl), "".join("<td><input class=n name='%s_%d' value='%s'></td>" % (key, i + 1, _h.escape(str(cur[i])) if i < len(cur) else "") for i in range(3)))
        out += "</table><table><tr><th>Ratio</th><th>Value</th><th>Rule</th></tr>"
        rules = {"roce": "> %g" % Q_ROCE_MIN, "roe": "> %g" % Q_ROE_MIN, "de": "< %g" % Q_DE_MAX, "pledge": "< %g" % Q_PLEDGE_MAX, "sg": "> %g" % Q_SALES_G_MIN, "pg": "> %g" % Q_PROFIT_G_MIN,
                 "opm": "> %g" % Q_OPM_MIN, "peg": "< %g" % Q_PEG_MAX, "cr": "> %g" % Q_CR_MIN}
        for k, lbl in MAN_RATIOS:
            v = m.get("ratios", {}).get(k)
            out += "<tr><td>%s</td><td><input class=n name='r_%s' value='%s'></td><td>%s</td></tr>" % (_h.escape(lbl), k, "" if v is None else _h.escape(str(v)), rules[k])
        out += "</table><table><tr><th>Other (optional)</th><th>Value</th></tr>"
        for k, lbl in MAN_EXTRA:
            v = m.get("extra", {}).get(k)
            out += "<tr><td>%s</td><td><input class=n name='x_%s' value='%s'></td></tr>" % (_h.escape(lbl), k, "" if v is None else _h.escape(str(v)))
        out += "</table><button>Save and re-grade now</button></form>"
        if m:
            out += "<form method=post action='/fundamentals/manual' style='margin-top:14px'><input type=hidden name=sym value='%s'><input type=hidden name=remove value=1><button>Remove my numbers for %s (read the sources again)</button></form>" % (_h.escape(sym), _h.escape(sym))
    allm = _man_load()
    if allm:
        out += "<h3>Stocks with manual numbers</h3><table><tr><th>Stock</th><th>Entered</th></tr>%s</table>" % "".join(
            "<tr><td><a href='/fundamentals/manual?sym=%s'>%s</a></td><td>%s</td></tr>" % (_q(k, safe=''), _h.escape(k), _h.escape(str(v.get("date", "-")))) for k, v in sorted(allm.items()))
    return out + "</body></html>"


def grade(rec):
    """Adds r2d, points, known, grade to rec (in place) and returns rec."""
    d, res = rec.get("debt"), rec.get("reserve")
    rec["r2d"] = round(res / d, 2) if (d not in (None, 0) and res is not None) else None
    checks = [rec.get("eps_t") == "UP", rec.get("debt_t") in ("DOWN", "FLAT"), rec.get("res_t") == "UP", rec.get("np_t") == "UP", rec.get("prom_t") in ("UP", "FLAT"), rec.get("ocf_t") == "UP"]
    keys = ["eps_t", "debt_t", "res_t", "np_t", "prom_t", "ocf_t"]
    k6 = sum(1 for k in keys if rec.get(k) is not None)
    p6 = sum(1 for c in checks if c)
    kq, pq = rec.get("q_known") or 0, rec.get("q_points") or 0                    # v14: the nine ratios count in the SAME rating (one rating, 15 checks)
    known, pts = k6 + kq, p6 + pq
    rec["p6"], rec["k6"], rec["points"], rec["known"] = p6, k6, pts, known
    if known < MIN_KNOWN:
        g = "UNKNOWN"
    elif rec.get("np_t") == "DOWN" and rec.get("res_t") == "DOWN":
        g = "VERY WEAK"
    else:
        f = pts / float(known)
        g = "VERY STRONG" if f >= 0.85 else ("STRONG" if f >= 0.70 else ("GOOD" if f >= 0.45 else ("WEAK" if f >= 0.25 else "VERY WEAK")))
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
            if r and not refresh and time.time() - r.get("t", 0) < TTL_DAYS * 86400 and r.get("known", 0) >= 1 and r.get("basis") and r.get("q_known") is not None:                       # older saved records (yearly rule) have no basis: read again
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


def warn(r):
    """v26: a short red-flag text for a record, or ''. Today: very high promoter pledge. The grade is not changed; the line only warns."""
    try:
        p = r.get("pledge")
        if p is not None and float(p) >= Q_PLEDGE_WARN:
            return "promoter pledge %.1f%% is very high" % float(p)
    except Exception:
        pass
    return ""


def tag(sym):
    """Short text for an alert / row: 'STRONG 5/6' or '' when nothing is known. Uses the record from get()."""
    r = get(sym)
    if not r:
        return ""
    if r.get("grade") == "UNKNOWN":
        return "fundamentals unknown"
    w = warn(r)
    return "%s %d/%d%s" % (r["grade"], r["points"], r["known"], (" | WARNING: " + w) if w else "")



# ------------------------------------------------------------------ v11: ALL-STOCKS CHECK (weekend, once)
_all = {"running": False, "msg": "not started", "done": 0, "total": 0, "failed": 0}


def _ist():
    return datetime.utcnow() + timedelta(hours=5, minutes=30)


def _state_load():
    try:
        with open(STATE_PATH) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _state_save(d):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(STATE_PATH + ".tmp", "w") as f:
            json.dump(d, f)
        os.replace(STATE_PATH + ".tmp", STATE_PATH)
    except Exception as e:
        log.warning("fundamentals all: state not saved (%s)", e)


_FUND_NAME = None
_FUND_RX = None


def _fund_names():
    """v28: symbols that Dhan's scrip master shows as ETF / index fund / mutual fund / gilt / liquid fund (by instrument type or by name). Best effort, cached; an empty set when the file cannot be read."""
    global _FUND_NAME, _FUND_RX
    if _FUND_NAME is not None:
        return _FUND_NAME
    out = set()
    try:
        import re
        import scrip_master
        _FUND_RX = re.compile(r"(\bETF\b|\bBEES\b|\bFUND\b|\bGILT\b|\bLIQUID\b|\bINDEX\b|\bNIFTY\b|\bSENSEX\b|\bMUTUAL\b|\bETFS\b|\bG-SEC\b)", re.I)
        scrip_master._ensure_fresh_cache()
        df = pd.read_csv(scrip_master.CACHE_FILE, dtype=str)
        df = df[(df["SEM_EXM_EXCH_ID"].str.upper() == "NSE") & (df["SEM_SERIES"].str.upper() == "EQ")]
        ncols = [c for c in ("SM_SYMBOL_NAME", "SEM_CUSTOM_SYMBOL") if c in df.columns]
        tcol = "SEM_EXCH_INSTRUMENT_TYPE" if "SEM_EXCH_INSTRUMENT_TYPE" in df.columns else None
        for _, row in df.iterrows():
            sym = str(row["SEM_TRADING_SYMBOL"]).strip().upper()
            nm = " ".join(str(row[c]) for c in ncols)
            ty = str(row[tcol]).strip().upper() if tcol else ""
            if _FUND_RX.search(nm) or ty in ("ETF", "MF", "MUTUAL FUND", "IDX", "INDEX"):
                out.add(sym)
    except Exception as e:
        log.warning("fundamentals: fund names not read (%s)", e)
    _FUND_NAME = out
    return out


def is_fund(sym_or_rec):
    """v28: True for an ETF / index fund / mutual fund (a record marked fund, or a symbol Dhan's scrip master shows as one)."""
    try:
        if isinstance(sym_or_rec, dict):
            return bool(sym_or_rec.get("fund")) or str(sym_or_rec.get("symbol", "")).upper() in _fund_names()
        return str(sym_or_rec).upper() in _fund_names()
    except Exception:
        return False


def _universe():
    """Every NSE stock, biggest companies first (market_cap_universe.csv), then the rest of Dhan's NSE equity list."""
    first, seen = [], set()
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "market_cap_universe.csv")
        u = pd.read_csv(p, encoding="utf-8-sig")
        for s_ in u["SYMBOL"].astype(str).str.strip().str.upper():
            if s_ and s_ not in seen:
                seen.add(s_)
                first.append(s_)
    except Exception as e:
        log.warning("fundamentals all: market cap list not read (%s)", e)
    rest = []
    try:
        import scrip_master
        for s_ in scrip_master.get_all_nse_equity_symbols():
            s_ = str(s_).strip().upper()
            if s_ and s_ not in seen:
                seen.add(s_)
                rest.append(s_)
    except Exception as e:
        log.warning("fundamentals all: NSE list not read (%s)", e)
    names = _fund_names()
    saved = _load()
    return [x for x in (first + rest) if x not in names and not (saved.get(x) or {}).get("fund")]       # v28: no ETFs / mutual funds


def _fresh(r):
    return bool(r) and time.time() - r.get("t", 0) < TTL_DAYS * 86400 and r.get("known", 0) >= 1 and r.get("basis") and r.get("q_known") is not None


def _newdata(old, new):
    """v27: what is NEW in a freshly read record compared with the one saved before, over ALL 15 checks (a text, or '' when nothing new).
    Six checks: the trend mark changed (e.g. EPS UP -> DOWN) or was unknown and is now read.
    Nine ratios: a value that was missing and is now read, or the pass / fail flipped (a small move of the number alone is not news).
    Also: a new quarter, a changed promoter holding."""
    try:
        if not old or not new or "q_known" not in old:                              # a record from before the 15-check rating is only the starting point (no flood of alerts); records of this weekend (no quarter date yet) already work for the 15 points
            return ""
        out = []
        if new.get("lq") and old.get("lq") and new["lq"] > old["lq"]:
            out.append("new quarter %s" % new["lq"])
        for k, nm in (("eps_t", "EPS"), ("debt_t", "Debt"), ("res_t", "Reserve"), ("np_t", "Net profit"), ("prom_t", "Promoter"), ("ocf_t", "Op. cash flow")):
            o, n = old.get(k), new.get(k)
            if n is not None and n != o:
                out.append("%s %s -> %s" % (nm, o or "unknown", n))
        tests = {"roce": ("ROCE", lambda v: v > Q_ROCE_MIN), "roe": ("ROE", lambda v: v > Q_ROE_MIN), "de": ("Debt/equity", lambda v: v < Q_DE_MAX),
                 "pledge": ("Pledge", lambda v: v < Q_PLEDGE_MAX), "sg": ("Sales growth", lambda v: v > Q_SALES_G_MIN), "pg": ("Profit growth", lambda v: v > Q_PROFIT_G_MIN),
                 "opm": ("Op. margin", lambda v: v > Q_OPM_MIN), "peg": ("PEG", lambda v: 0 < v < Q_PEG_MAX), "cr": ("Current ratio", lambda v: v > Q_CR_MIN)}
        for k, (nm, fn) in tests.items():
            o, n = _num(old.get(k)), _num(new.get(k))
            if n is None:
                continue
            if o is None:
                out.append("%s now read: %s" % (nm, round(n, 1)))
            elif fn(o) != fn(n):
                out.append("%s %s -> %s (%s)" % (nm, round(o, 1), round(n, 1), "now passes" if fn(n) else "now fails"))
        if new.get("prom") is not None and old.get("prom") is not None and abs(new["prom"] - old["prom"]) >= 0.05:
            out.append("promoter %.1f -> %.1f%%" % (old["prom"], new["prom"]))
        return ", ".join(out)
    except Exception:
        return ""


def _newdata_alert(items):
    """v27: ONE alert with the list (phone + Telegram + /alerts page). Never raises."""
    try:
        if not items:
            return
        lines = []
        for sym, what, typed in items[:40]:
            lines.append("%s: %s%s" % (sym, what, "  [you typed numbers here - check]" if typed else ""))
        more = "\n+%d more on /fundamentals" % (len(items) - 40) if len(items) > 40 else ""
        import early_follow
        early_follow.relay_alert("FUNDAMENTALS", "New data found for %d stocks" % len(items), "\n".join(lines) + more + "\nOpen /fundamentals to check or type the numbers.", "default")
    except Exception as e:
        log.warning("fundamentals new-data alert failed: %s", e)


def _all_worker():
    """Reads every stock that has no fresh record. Pauses outside Saturday/Sunday and carries on the next weekend day; saves every 10 stocks."""
    if _all["running"]:
        return
    _all["running"] = True
    try:
        st = _state_load()
        syms = _universe()
        if not syms:
            _all["msg"] = "no stock list available"
            return
        _all["total"] = len(syms)
        st.update(total=len(syms), started=st.get("started") or _ist().strftime("%d-%m-%Y %H:%M"))
        _state_save(st)
        data = _load()
        pend = {}                                                                   # read but not yet written to the disk
        newd = []                                                                   # v27: (symbol, what is new, typed by hand)
        retry = []
        def _have(x):
            return pend.get(x) or data.get(x)
        def _flush():
            nonlocal data
            with _lock:
                d = _load()
                d.update(pend)
                _save(d)
                data = d
                pend.clear()
        for rnd in (1, 2):
            todo = [s_ for s_ in (syms if rnd == 1 else retry) if not _fresh(_have(s_))]
            if rnd == 2:
                retry = []
            for i, s_ in enumerate(todo):
                while _ist().weekday() not in ALL_RUN_DAYS:                       # market days: wait (weekend only)
                    _flush() if pend else None
                    _all["msg"] = "waiting for Saturday/Sunday (market off) - %d of %d saved" % (len(data), len(syms))
                    time.sleep(1800)
                _all["msg"] = "reading %s (%d of %d)" % (s_, i + 1, len(todo))
                rec = fetch(s_)
                got = rec.get("known", 0) >= 1 or rec.get("price") is not None
                if rnd == 1 and not got:
                    retry.append(s_)
                    time.sleep(ALL_BACKOFF_SEC)
                    continue
                try:
                    _w = _newdata(_have(s_), rec)
                    if _w:
                        newd.append((s_, _w, any(str(v).startswith("manual") for v in (rec.get("basis") or {}).values())))
                except Exception:
                    pass
                pend[s_] = rec
                if len(pend) >= 10:
                    _flush()
                _all["done"] = len(data) + len(pend)
                time.sleep(ALL_PAUSE_SEC)
        _flush()
        try:
            st = _state_load()
            st["newdata"] = [list(x) for x in newd][:300]
            st["newdata_at"] = _ist().strftime("%d-%m-%Y %H:%M")
            _state_save(st)
        except Exception:
            pass
        _newdata_alert(newd)
        done = sum(1 for x in syms if x in data)
        _all["done"], _all["failed"] = done, len(syms) - done
        st.update(finished=_ist().strftime("%d-%m-%Y %H:%M"), done=done, failed=len(syms) - done)
        _state_save(st)
        _all["msg"] = "finished %s - %d stocks read, %d with nothing from the sources" % (st["finished"], done, len(syms) - done)
        log.info("fundamentals all: %s", _all["msg"])
    except Exception as e:
        _all["msg"] = "stopped: %s" % str(e)[:100]
        log.warning("fundamentals all: %s", e)
    finally:
        _all["running"] = False


def _all_start(force=False):
    """Starts the worker once when the check has not finished yet (or when force). Never raises."""
    try:
        if _all["running"]:
            return
        st = _state_load()
        if st.get("finished") and not force:
            _all["msg"] = "finished %s" % st["finished"]
            _all["done"], _all["total"] = st.get("done", 0), st.get("total", 0)
            stale = sum(1 for r in _load().values() if not _fresh(r))                  # v12: records older than TTL_DAYS are read again on a weekend
            if not (stale and _ist().weekday() in ALL_RUN_DAYS):
                return
            st.pop("finished", None)
            st["started"] = _ist().strftime("%d-%m-%Y %H:%M")
            _state_save(st)
            _all["msg"] = "quarterly refresh: %d stocks older than %d days" % (stale, TTL_DAYS)
        if force:
            st.pop("finished", None)
            _state_save(st)
        threading.Thread(target=_all_worker, name="fundamentals_all", daemon=True).start()
    except Exception as e:
        log.warning("fundamentals all not started: %s", e)


def _all_kick_loop():
    """Every hour: if the check has not finished and it is Saturday/Sunday, make sure the worker is running (a restart or upload stops it; this brings it back)."""
    time.sleep(120)
    while True:
        try:
            if _ist().weekday() in ALL_RUN_DAYS:
                _all_start()
        except Exception:
            pass
        time.sleep(3600)


def csv_text():
    import io
    import csv as _csv
    rows = sorted([r for r in _load().values() if not is_fund(r)], key=lambda r: (-(r.get("points") or 0), -(r.get("mcap") or 0)))
    o = io.StringIO()
    w = _csv.writer(o)
    w.writerow(["symbol", "grade", "points", "known_checks", "market_cap_cr", "price", "pe", "book_value", "promoter_pct", "debt_cr", "reserve_cr", "reserve_to_debt", "net_profit_cr", "op_cash_flow_cr",
                "eps_trend", "debt_trend", "reserve_trend", "net_profit_trend", "promoter_trend", "ocf_trend", "six_checks_points", "six_checks_known", "ratio_points", "ratio_known", "manual", "roce_pct", "roe_pct", "debt_to_equity", "pledge_pct", "sales_growth_pct", "profit_growth_pct", "opm_pct", "peg", "current_ratio", "read_on", "warning", "pledge_from", "pledge_date"])
    for r in rows:
        w.writerow([r.get("symbol"), r.get("grade"), r.get("points"), r.get("known"), r.get("mcap"), r.get("price"), r.get("pe"), r.get("bv"), r.get("prom"), r.get("debt"), r.get("reserve"), r.get("r2d"),
                    r.get("np"), r.get("ocf"), r.get("eps_t"), r.get("debt_t"), r.get("res_t"), r.get("np_t"), r.get("prom_t"), r.get("ocf_t"), r.get("p6"), r.get("k6"), r.get("q_points"), r.get("q_known"), "yes" if r.get("manual") else "", r.get("roce"), r.get("roe"), r.get("de"), r.get("pledge"), r.get("sg"), r.get("pg"), r.get("opm"), r.get("peg"), r.get("cr"), time.strftime("%d-%m-%Y", time.localtime(r.get("t", 0))), warn(r), r.get("pledge_from", ""), r.get("pledge_date", "")])
    return o.getvalue()


# ------------------------------------------------------------------ page
def _arrow(t, good):
    if t is None:
        return "<span style='color:#888'>-</span>"
    if t == "FLAT":
        return "<span style='color:#3ddc84'>flat (not the wrong way)</span>"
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


def page_html(query=None, grade=None, minp=None, q=None, both=False):
    import html as _h
    try:
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:22px}th,td{border:1px solid #2a3140;padding:6px 8px;"
               "font-size:14px;text-align:right}th{background:#1b2230}div.fl th{position:sticky;top:0;z-index:3;box-shadow:0 1px 0 #3a4558}td:nth-child(1){text-align:left}.m{color:#aab;font-size:13px;margin:6px 0 12px}a{color:#6cb6ff}input,button{padding:6px 10px;font-size:14px}</style>")
        head = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fundamentals</title>' + css + "</head><body>"
        rule = ("The six checks of your sheet COMPANY_DETAILS_FOR_TRADING: EPS increasing, debt not rising (falling or flat), reserve increasing, net profit increasing, promoter holding not falling (rising or flat), operating cash flow increasing. "
                "The nine ratios (ROCE, ROE, debt/equity, pledge, sales growth, profit growth, operating margin, PEG, current ratio) count in the same rating: 15 checks, 1 point each, one grade = share of known checks that pass (85%+ VERY STRONG, 70%+ STRONG, 45%+ GOOD, 25%+ WEAK). "
                "The six checks: 1 point each, when the last 3 quarters rise (or fall, for debt) one after the other; mixed = no point. net profit and reserve both falling = VERY WEAK. Data: Yahoo Finance (annual) and the NSE shareholding pattern, read again every weekend. "
                "A field the sources do not give is shown as - and counts as unknown.")
        form = ("<form method=get style='margin:10px 0'><input name=sym placeholder='stock symbol, e.g. HFCL' value='%s' maxlength=30> <button>Check now</button></form>" % _h.escape(query or ""))
        out = head + "<h2>Fundamentals <span style='font-size:12px;color:#889'>(v26)</span> <a href='/fundamentals/probe?sym=HFCL' style='font-size:12px'>NSE results probe</a> <a href='/fundamentals/manual' target=_blank rel=noopener style='font-size:12px'>type data yourself</a></h2><div class='m'>%s</div>%s" % (rule, form)
        if query:
            r = get(query, refresh=True)
            if not r:
                out += "<p>Nothing could be read for %s.</p>" % _h.escape(query)
            else:
                out += "<h3>%s &mdash; <span style='color:%s'>%s</span> (%d of %d known checks positive - six checks %s of %s, nine ratios %s of %s)</h3>" % (_h.escape(r["symbol"]), _gcol(r["grade"]), r["grade"], r["points"], r["known"], r.get("p6", "-"), r.get("k6", "-"), r.get("q_points", "-"), r.get("q_known", "-"))
                if warn(r):
                    out += "<div style='background:#4a1414;border:1px solid #ff6b6b;color:#ffb3b3;padding:8px 12px;border-radius:6px;margin:6px 0;font-weight:700'>&#9888; WARNING: %s - check this before you buy, even though the grade is %s.</div>" % (_h.escape(warn(r)), _h.escape(str(r.get("grade"))))
                out += ("<table><tr><th>Check</th><th>Value</th><th>Trend</th></tr>"
                        "<tr><td>EPS</td><td>-</td><td>%s</td></tr><tr><td>Debt (Cr)</td><td>%s</td><td>%s</td></tr><tr><td>Reserve (Cr)</td><td>%s</td><td>%s</td></tr>"
                        "<tr><td>Net profit (Cr)</td><td>%s</td><td>%s</td></tr><tr><td>Promoter holding %%</td><td>%s</td><td>%s</td></tr>"
                        "<tr><td>Operating cash flow (Cr)</td><td>%s</td><td>%s</td></tr><tr><td>Share capital</td><td>-</td><td>%s</td></tr></table>"
                        % (_tb(r, "eps", "eps_t", "UP"), _f(r.get("debt")), _tb(r, "debt", "debt_t", "DOWN"), _f(r.get("reserve")), _tb(r, "res", "res_t", "UP"),
                           _f(r.get("np")), _tb(r, "np", "np_t", "UP"), _f(r.get("prom")), _tb(r, "prom", "prom_t", "UP"), _f(r.get("ocf")), _tb(r, "ocf", "ocf_t", "UP"),
                           _tb(r, "sc", "sc_t", "UP")))
                out += ("<table><tr><th>Market cap (Cr)</th><th>Price</th><th>Book value</th><th>PE</th><th>Reserve / debt</th></tr><tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr></table>"
                        % (_f(r.get("mcap"), 0), _f(r.get("price")), _f(r.get("bv")), _f(r.get("pe")), _f(r.get("r2d"))))
                if r.get("q_known") is not None:
                    _lim = [("roce", "ROCE %", "> %g" % Q_ROCE_MIN), ("roe", "ROE %", "> %g" % Q_ROE_MIN), ("de", "Debt / equity", "< %g" % Q_DE_MAX), ("pledge", "Promoter pledge %", "< %g" % Q_PLEDGE_MAX),
                            ("sg", "Sales growth %", "> %g" % Q_SALES_G_MIN), ("pg", "Profit growth %", "> %g" % Q_PROFIT_G_MIN), ("opm", "Operating margin %", "> %g" % Q_OPM_MIN),
                            ("peg", "PEG ratio", "< %g" % Q_PEG_MAX), ("cr", "Current ratio", "> %g" % Q_CR_MIN)]
                    _fl = r.get("q_flags") or {}
                    out += "<h3>The nine ratios (%s of %s known pass; they are part of the grade above)</h3><table><tr><th>Ratio</th><th>Value</th><th>Rule</th><th>Result</th></tr>" % (r.get("q_points"), r.get("q_known"))
                    for _k, _n_, _rule in _lim:
                        _ok = _fl.get(_k)
                        out += "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (_n_, _f(r.get(_k)), _rule, "<span style='color:#888'>unknown</span>" if _ok is None else ("<span style='color:#69f0ae'>pass</span>" if _ok else "<span style='color:#ff5252'>fail</span>"))
                    out += "</table>"
                out += "<div class='m'><a href='/fundamentals/manual?sym=%s' target=_blank rel=noopener>type or correct the numbers of %s yourself</a>%s</div>" % (_q(r["symbol"], safe=''), _h.escape(r["symbol"]), " &middot; <b>this stock has manual numbers</b>" if r.get("manual") else "")
                out += "<div class='m'>Sources: " + "; ".join("%s: %s" % (_h.escape(k), _h.escape(str(v))) for k, v in r["src"].items()) + "</div>"
        _d = {k: v for k, v in _load().items() if not is_fund(v)}                   # v28: funds are not shown
        _st = _state_load()
        _tot = _all.get("total") or _st.get("total") or 0
        _n = len(_d)
        _stat = _all.get("msg") if (_all.get("running") or not _st.get("finished")) else "finished %s" % _st.get("finished")
        _day = time.strftime("%d-%m-%Y", time.gmtime(time.time() + 19800))
        out += ("<div class='m'><b>All-stocks check (Saturday and Sunday only; each stock is read again when its record is older than %d days):</b> %s. Stocks saved: %d%s. "
                "<a href='/fundamentals.csv' target=_blank rel=noopener>Download CSV (fundamentals_%s.csv)</a></div>" % (TTL_DAYS, _h.escape(str(_stat)), _n, (" of about %d" % _tot) if _tot else "", _day))
        try:
            _nd = _st.get("newdata") or []
            if _nd:
                out += ("<div class='m' style='background:#fff7e0;color:#222;border:1px solid #e0b000;padding:6px'><b>New data found at the last read (%s) - %d stocks:</b> " % (_h.escape(str(_st.get("newdata_at", ""))), len(_nd))
                        + " &middot; ".join("<a style='color:#0645ad' href='/fundamentals?sym=%s' target=_blank rel=noopener>%s</a> (%s)%s" % (_q(x[0], safe=""), _h.escape(x[0]), _h.escape(x[1]), " <b>*typed</b>" if x[2] else "") for x in _nd[:60]) + (" ..." if len(_nd) > 60 else "") + "</div>")
        except Exception:
            pass
        out += ("<div class='m'>Show: <a href='/fundamentals'>all</a> &middot; <a href='/fundamentals?grade=VERY+STRONG'>VERY STRONG</a> &middot; <a href='/fundamentals?grade=STRONG'>STRONG</a> &middot; "
                "<a href='/fundamentals?min=12'>12 points or more</a> &middot; <a href='/fundamentals?min=10'>10 or more</a> &middot; <a href='/fundamentals?grade=UNKNOWN'>UNKNOWN</a></div>")
        allr = sorted(_d.values(), key=lambda r: (-(r.get("points") or 0), -(r.get("mcap") or 0), r["symbol"]))
        if grade:
            allr = [r for r in allr if r.get("grade") == grade]
        if minp is not None:
            allr = [r for r in allr if (r.get("points") or 0) >= minp]
        if q:
            allr = [r for r in allr if r.get("q_grade") == q]
        if both:
            allr = [r for r in allr if (r.get("points") or 0) >= 5 and r.get("q_grade") in ("STRONG", "VERY STRONG")]
        if allr:
            def _six(r, tkey, good):
                t = r.get(tkey)
                if t is None:
                    return "<td style='color:#666;text-align:center'>-</td>"
                if t == good or t == "FLAT":                                                   # v22: FLAT = debt / promoter holding not going the wrong way = good
                    return "<td style='color:#69f0ae;text-align:center' title='%s'>&#10003;</td>" % t
                if t in ("SAME", "MIXED"):                                                    # v21: no point, but NOT going the wrong way (flat / up and down)
                    return "<td style='color:#ffb300;text-align:center' title='%s: no clear trend, but not moving the wrong way - no point'>~</td>" % t
                return "<td style='color:#ff5252;text-align:center' title='%s'>&#10007;</td>" % t
            def _rat(r, k, nd):
                v, ok = r.get(k), (r.get("q_flags") or {}).get(k)
                if ok is None or v is None:
                    return "<td style='color:#666'>-</td>"
                return "<td style='color:%s'>%s</td>" % ("#69f0ae" if ok else "#ff5252", _f(v, nd))
            rows = ""
            for r in allr:
                rows += ("<tr><td><a href='/fundamentals?sym=%s' target=_blank rel=noopener>%s</a>%s</td><td style='color:%s'>%s</td><td>%s / %s</td><td>%s</td><td>%s</td>"
                         % (_q(r["symbol"], safe=''), _h.escape(r["symbol"]), " *" if r.get("manual") else "", _gcol(r.get("grade")), r.get("grade", "-") + ((" <span style='color:#ff6b6b;font-weight:700' title='%s'>&#9888; pledge %.1f%%</span>" % (_h.escape(warn(r)), r.get("pledge"))) if warn(r) else ""), r.get("points", 0), r.get("known", 0), _f(r.get("mcap"), 0), _f(r.get("pe"))))
                rows += _six(r, "eps_t", "UP") + _six(r, "debt_t", "DOWN") + _six(r, "res_t", "UP") + _six(r, "np_t", "UP") + _six(r, "prom_t", "UP") + _six(r, "ocf_t", "UP")
                rows += (_rat(r, "roce", 1) + _rat(r, "roe", 1) + _rat(r, "de", 2) + _rat(r, "pledge", 1) + _rat(r, "sg", 1) + _rat(r, "pg", 1) + _rat(r, "opm", 1) + _rat(r, "peg", 2) + _rat(r, "cr", 2))
                rows += "<td>%s</td></tr>" % time.strftime("%d-%m-%Y", time.localtime(r.get("t", 0)))
            out += ("<h3>Stocks checked (%d shown)</h3><div class='m'>The 15 checks, one column each. Green = passes, red = fails, grey - = unknown (not counted). "
                    "First six (EPS, Debt, Reserve, Net profit, Promoter holding, Operating cash flow): &#10003; = moving the right way (1 point; for debt also flat = not rising, for promoter holding also flat = not falling), <span style='color:#ffb300'>~</span> = flat or up-and-down, not the wrong way (no point), &#10007; = moving the wrong way (debt rising, the others falling). Next nine: the value, coloured by the rule.</div>" % len(allr))
            out += ("<div class=fl style='overflow:auto;max-height:80vh'><table style='font-size:13px;margin-bottom:0'><tr><th>Stock</th><th>Grade</th><th>Points</th><th>Mkt cap Cr</th><th>PE</th>"
                    "<th title='EPS rising'>EPS<br><small>rising</small></th><th title='Debt falling or flat (not rising)'>Debt<br><small>not rising</small></th><th title='Reserve rising'>Resv<br><small>rising</small></th>"
                    "<th title='Net profit rising'>Profit<br><small>rising</small></th><th title='Promoter holding rising or flat (not falling)'>Prom<br><small>not falling</small></th><th title='Operating cash flow rising'>OCF<br><small>rising</small></th>"
                    "<th>ROCE %%<br><small>&gt;%g</small></th><th>ROE %%<br><small>&gt;%g</small></th><th>D/E<br><small>&lt;%g</small></th><th>Pledge %%<br><small>&lt;%g</small></th><th>Sales g %%<br><small>&gt;%g</small></th>"
                    "<th>Profit g %%<br><small>&gt;%g</small></th><th>OPM %%<br><small>&gt;%g</small></th><th>PEG<br><small>&lt;%g</small></th><th>Curr ratio<br><small>&gt;%g</small></th><th>Read on</th></tr>%s</table></div>" % (Q_ROCE_MIN, Q_ROE_MIN, Q_DE_MAX, Q_PLEDGE_MAX, Q_SALES_G_MIN, Q_PROFIT_G_MIN, Q_OPM_MIN, Q_PEG_MAX, Q_CR_MIN, rows))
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
    try:                                                    # v23: the "How to use this page / best result" box on every scanner page (page_help.py, upload it too); a failure here never stops the scanner
        if app is not None and not app.config.get("PAGE_HELP_ON"):
            import page_help
            page_help.install(app)
            app.config["PAGE_HELP_ON"] = True
    except Exception as _ph:
        log.warning("page_help not started: %s", _ph)
    try:
        if app is not None and not any(r.rule == "/fundamentals" for r in app.url_map.iter_rules()):
            from flask import request, Response
            def _page():
                g = (request.args.get("grade") or "").strip().upper() or None
                try:
                    m = int(request.args.get("min")) if request.args.get("min") else None
                except Exception:
                    m = None
                return page_html(_sym_arg(request) or None, g, m, (request.args.get("q") or "").strip().upper() or None, bool(request.args.get("both")))
            def _csv():
                fn = "fundamentals_%s.csv" % time.strftime("%d-%m-%Y", time.gmtime(time.time() + 19800))
                return Response(csv_text(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=" + fn})
            app.add_url_rule("/fundamentals", "fundamentals_page", _page)
            def _admin_only():
                from flask import session
                return session.get("role") == "admin"
            def _manual():
                if not _admin_only():
                    return Response("Manual data entry is for the admin login only.", status=403)
                msg = ""
                sym = _sym_arg(request)
                if request.method == "POST":
                    try:
                        if request.form.get("remove"):
                            msg = manual_remove(sym)
                        else:
                            ok, msg = manual_save(sym, request.form)
                            msg = ("" if ok else "NOT saved: ") + msg
                    except Exception as e:
                        msg = "error: %s" % str(e)[:100]
                return manual_html(sym, msg)
            def _pledge():
                if not _admin_only():
                    return Response("This page is for the admin login only.", status=403)
                msg = ""
                if request.method == "POST":
                    try:
                        msg = pledge_clear() if request.form.get("clear") else pledge_import(request.form.get("t", ""), bool(request.form.get("zero")))
                    except Exception as e:
                        msg = "NOT saved: %s" % str(e)[:100]
                return pledge_html(msg)
            app.add_url_rule("/fundamentals/pledge", "fundamentals_pledge", _pledge, methods=["GET", "POST"])
            app.add_url_rule("/fundamentals.csv", "fundamentals_csv", _csv)
            app.add_url_rule("/fundamentals/manual", "fundamentals_manual", _manual, methods=["GET", "POST"])
            app.add_url_rule("/fundamentals/probe", "fundamentals_probe", lambda: probe_html(_sym_arg(request) or "HFCL"))
            threading.Thread(target=_all_kick_loop, name="fundamentals_all_kick", daemon=True).start()          # v11: weekend all-stocks check
    except Exception as e:
        log.warning("fundamentals install failed: %s", e)
