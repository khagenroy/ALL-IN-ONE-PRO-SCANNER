# VERSION: spurts_retrace_daily v4 (24 Dec 2026, Khagen: the page was always one day behind) = v3 + the day just closed is included the same evening. Dhan's daily history holds a day only from the next day, so
#   today's candle is built from today's 15-minute candles (the function daily_scan.py already uses). A CROSSED / DROPPED decided on a built candle is checked once more the next evening with Dhan's official candle.
# (older) VERSION: spurts_retrace_daily v3 (18 Dec 2026) = v2 but the list now takes EVERY stock with spurt volume 10x or more from /spurt_daily (no delivery % or close-near-top condition) and saves it straight after the daily scan. v2 (18 Dec 2026, title "Spurts Retracement Daily") = v1 without the 30-day limit: a stock is DROPPED as soon as a daily CLOSE is below the 50% level of the spurt-day candle (half way between its low and high); the daily candles (spurt day first) are shown as a strip like /spurt10. v1: - NEW page /spurts_retrace_daily (named by Khagen): the stocks of the STRONG table of /spurt_daily (volume 10x+, delivery > 50%, close in the top 25% of the day) are saved,
# and every evening their DAILY high is checked: did the price cross the HIGH OF THE SPURT DAY yet? Display + CSV only. No alert, no order.
"""
SPURT RETRACEMENT LIST  (page: /spurts_retrace_daily   csv: /spurts_retrace_daily.csv)

  * Every evening right after the daily scan, the 10x stocks of /spurt_daily are saved here with the HIGH of the spurt day.
  * Every trading evening after that (19:40 IST, Mon-Fri) the daily candles of each waiting stock are read once:
        WAITING  = no day since the spurt day has traded ABOVE the spurt-day high yet (the stock is retracing / resting). Shows how far it fell (max retracement %),
                   where it is now (% below the spurt high) and how many trading days it has been waiting.
        CROSSED  = a day's high went above the spurt-day high: the date, days it took, and how far it went above.
        DROPPED  = a daily CLOSE came below the 50% level of the spurt-day candle (half way between its low and high): the stock is dropped from the waiting list.
        (There is no day limit: a stock waits until it crosses or is dropped.)
  * A split / bonus (day-to-day close jump above 30%) stops the follow ("split?").
  * Reads Dhan daily candles only (0.2 s per stock), no quotes. Any error is caught and logged.
"""
import os
import json
import time
import logging
from datetime import datetime

import pandas as pd

import spurt10_live as sp
import spurt_daily as sd

log = logging.getLogger("spurts_retrace_daily")
IST = sp.IST
ON = os.environ.get("SPURTS_RETRACE_DAILY", "true").strip().lower() == "true"
CHECK_FROM_MIN = 19 * 60 + 40
PATH = os.path.join(sd.RESULTS_DIR, "spurts_retrace_daily.json")
CSV_PATH = os.path.join(sd.RESULTS_DIR, "spurts_retrace_daily.csv")
_st = {"checked": ""}


def _load():
    try:
        with open(PATH) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d):
    os.makedirs(sd.RESULTS_DIR, exist_ok=True)
    with open(PATH + ".tmp", "w") as f:
        json.dump(d, f)
    os.replace(PATH + ".tmp", PATH)
    cols = ["date", "symbol", "status", "multiple", "deliv_pct", "spurt_high", "spurt_close", "days", "spurt_low", "mid", "max_retrace_pct", "below_high_pct", "last_close", "crossed_date", "crossed_days", "crossed_high", "over_pct", "note"]   # crossed_date / crossed_days also hold the DROPPED day
    rows = sorted(d.values(), key=lambda r: (r.get("date", ""), r.get("symbol", "")), reverse=True)
    pd.DataFrame([{c: r.get(c, "") for c in cols} for r in rows], columns=cols).to_csv(CSV_PATH + ".tmp", index=False)
    os.replace(CSV_PATH + ".tmp", CSV_PATH)


def add_today(today_s):
    """Called by spurt_daily when the delivery % of today's scan is filled: saves today's 10x stocks. Safe to call twice."""
    if not ON:
        return 0
    try:
        with open(sd.JSON_PATH) as f:
            j = json.load(f)
        if j["meta"].get("date") != today_s:
            return 0
        sid_of = dict(sp._load_universe())
        d = _load()
        n = 0
        for r in j["rows"]:
            if (r.get("multiple") or 0) < sd.STRONG_MIN_MULT:       # v3: only the 10x rule
                continue
            key = "%s|%s" % (r["symbol"], today_s)
            if key in d:
                if d[key].get("deliv_pct") is None and r.get("deliv_pct") is not None:      # delivery % arrives later in the evening
                    d[key]["deliv_pct"] = r.get("deliv_pct")
                    n += 1
                continue
            hi = float(r["ohlc"][1])
            o_, l_, c_ = float(r["ohlc"][0]), float(r["ohlc"][2]), float(r["ohlc"][3])
            d[key] = {"key": key, "date": today_s, "symbol": r["symbol"], "sid": str(sid_of.get(r["symbol"], "")), "status": "WAITING", "multiple": r.get("multiple"),
                      "deliv_pct": r.get("deliv_pct"), "spurt_high": round(hi, 2), "spurt_low": round(l_, 2), "mid": round((hi + l_) / 2.0, 2), "candles": [[o_, hi, l_, c_, today_s]], "spurt_close": round(float(r["ohlc"][3]), 2), "days": 0,
                      "max_retrace_pct": 0.0, "below_high_pct": round((hi - float(r["ohlc"][3])) / hi * 100.0, 2), "last_close": round(float(r["ohlc"][3]), 2), "note": ""}
            n += 1
        if n:
            _save(d)
            log.info("Spurts retrace daily: %d new stock(s) saved of %s (10x or more)" % (n, today_s))
        return n
    except Exception as e:
        log.warning(f"Spurts retrace daily add failed: {e}")
        return 0


def _with_today(df, sid, today):
    """(daily candles incl. today, True when today's candle was built from the 15-minute candles). Any problem = the candles as Dhan gave them."""
    try:
        if df["d"].iloc[-1] >= today or datetime.now(IST).date() != today:
            return df, False
        import daily_scan
        import live_scanner
        cols = ["open", "high", "low", "close", "volume"]
        x = df[cols].astype(float)
        x.index = pd.DatetimeIndex(pd.to_datetime(df["d"]))
        y = daily_scan._add_today(x, sid, live_scanner)
        if y is None or len(y) != len(x) + 1:
            return df, False
        y = y.copy()
        y["d"] = [t.date() for t in y.index]
        return y.reset_index(drop=True), True
    except Exception as e:
        log.warning(f"Spurts retrace daily: today's candle could not be built: {e}")
        return df, False


def _check_one(r, today):
    df = sd._daily_candles(r["symbol"], r["sid"], today)
    if df is None:
        return False
    df, built = _with_today(df, r["sid"], today)
    d0 = datetime.strptime(r["date"], "%Y-%m-%d").date()
    after = df[df["d"] > d0].reset_index(drop=True)
    if len(after) == 0:
        return False
    if r.pop("built", None) and r.get("status") != "WAITING":       # v4: last evening's result came from a built candle - decide again from the official one
        r["status"], r["note"] = "WAITING", ""
        for k in ("crossed_date", "crossed_days", "crossed_high", "over_pct"):
            r.pop(k, None)
    hi0 = float(r["spurt_high"])
    prev = float(r["spurt_close"])
    min_low, days, last_close = hi0, 0, prev
    mid = float(r.get("mid") or ((hi0 + float(r.get("spurt_low") or hi0)) / 2.0))
    candles = [list(r["candles"][0])] if r.get("candles") else []
    for _i, x in after.iterrows():
        if abs(float(x["close"]) / prev - 1.0) > sd.SPLIT_JUMP:
            r["status"], r["note"] = "SPLIT?", "close jumped more than %d%% in one day - follow stopped" % int(sd.SPLIT_JUMP * 100)
            break
        days += 1
        candles.append([float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"]), x["d"].strftime("%Y-%m-%d")])
        prev = last_close = float(x["close"])
        min_low = min(min_low, float(x["low"]))
        if float(x["high"]) > hi0:
            r.update(status="CROSSED", crossed_date=x["d"].strftime("%Y-%m-%d"), crossed_days=days, crossed_high=round(float(x["high"]), 2),
                     over_pct=round((float(x["high"]) / hi0 - 1.0) * 100.0, 2))
            break
        if last_close < mid:
            r.update(status="DROPPED", crossed_date=x["d"].strftime("%Y-%m-%d"), crossed_days=days,
                     note="a close (%.2f) below the 50%% level of the spurt candle (%.2f)" % (last_close, mid))
            break
    if built and r["status"] != "WAITING" and candles[-1][4] == today.strftime("%Y-%m-%d"):
        r["built"] = True
    r["candles"] = candles[:1] + candles[1:][-40:]
    r["days"], r["last_close"] = days, round(last_close, 2)
    r["max_retrace_pct"] = round((hi0 - min_low) / hi0 * 100.0, 2)
    r["below_high_pct"] = round((hi0 - last_close) / hi0 * 100.0, 2)
    return True


def check_all(today):
    d = _load()
    todo = [r for r in d.values() if (r.get("status") == "WAITING" or r.get("built")) and r.get("date") < today.strftime("%Y-%m-%d")]
    n = 0
    for r in todo:
        try:
            if _check_one(r, today):
                n += 1
        except Exception as e:
            log.warning(f"Spurts retrace daily: {r.get('symbol')} failed: {e}")
        time.sleep(0.2)
    if todo:
        _save(d)
    log.info("Spurts retrace daily: checked %d of %d waiting stock(s); crossed so far: %d" % (n, len(todo), sum(1 for r in d.values() if r.get("status") == "CROSSED")))


def loop():
    time.sleep(300)
    while True:
        try:
            now = datetime.now(IST)
            t = now.strftime("%Y-%m-%d")
            if ON and now.weekday() < 5 and now.hour * 60 + now.minute >= CHECK_FROM_MIN and _st["checked"] != t:
                _st["checked"] = t
                check_all(now.date())
        except Exception as e:
            log.warning(f"Spurts retrace daily loop error: {e}")
        time.sleep(600)


def page_html():
    head = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="120"><title>Spurts Retracement Daily</title>'
            '<style>body{font-family:Arial,sans-serif;margin:12px;background:#fafafa}table{border-collapse:collapse;background:#fff;margin-bottom:14px}'
            'th,td{border:1px solid #ddd;padding:5px 8px;text-align:right;font-size:13px}th{background:#222;color:#fff;position:sticky;top:0}td:nth-child(1),td:nth-child(2){text-align:left}'
            '.m{color:#555;font-size:13px;margin:6px 0 12px}</style></head><body>')
    try:
        d = _load()
        rows = sorted(d.values(), key=lambda r: (r.get("date", ""), r.get("multiple") or 0), reverse=True)
        wait = [r for r in rows if r.get("status") == "WAITING"]
        cross = sorted([r for r in rows if r.get("status") == "CROSSED"], key=lambda r: r.get("crossed_date", ""), reverse=True)
        rest = [r for r in rows if r.get("status") in ("DROPPED", "SPLIT?")]
        f = lambda v, fmt="%.2f": "-" if v in (None, "") else fmt % v
        sym = lambda r: sp._tvl(r["symbol"])

        def strip(r):
            cs = r.get("candles") or []
            if not cs:
                return "-"
            return '<div style="white-space:nowrap;max-width:560px;overflow-x:auto">' + "".join(
                '<span title="%s">%s</span>' % (("SPURT DAY " if i == 0 else "") + c[4], sp._candle_svg(c[0], c[1], c[2], c[3])) + ('<span style="border-left:2px solid #888;margin:0 3px"></span>' if i == 0 else "")
                for i, c in enumerate(cs)) + "</div>"
        t1 = "".join("<tr><td>%s</td><td>%s</td><td>%sx</td><td>%s%%</td><td>%s</td><td>%s</td><td>%s</td><td>%s%%</td><td><b>%s%%</b></td><td style='text-align:left'>%s</td></tr>" % (
            r["date"], sym(r), f(r.get("multiple")), f(r.get("deliv_pct"), "%.1f"), f(r.get("spurt_high")), f(r.get("last_close")), r.get("days", 0),
            f(r.get("max_retrace_pct")), f(r.get("below_high_pct")), strip(r)) for r in wait) or '<tr><td colspan="10">No stock is waiting.</td></tr>'
        t2 = "".join("<tr><td>%s</td><td>%s</td><td>%sx</td><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s%%</td><td style='text-align:left'>%s</td></tr>" % (
            r["date"], sym(r), f(r.get("multiple")), f(r.get("spurt_high")), r.get("crossed_date", ""), r.get("crossed_days", ""), f(r.get("crossed_high")), f(r.get("over_pct")) + "%", f(r.get("max_retrace_pct")), strip(r))
            for r in cross) or '<tr><td colspan="10">None has crossed yet.</td></tr>'
        t3 = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s%%</td><td style='text-align:left'>%s</td></tr>" % (r["date"], sym(r), r["status"], r.get("crossed_date", ""), f(r.get("spurt_high")), f(r.get("max_retrace_pct")), strip(r)) for r in rest)
        return (head + "<h2>Spurts Retracement Daily</h2><div class='m'>Did the stock cross the HIGH of its spurt day?</div>"
                '<div class="m">Every stock of <a href="/spurt_daily" target="_blank">/spurt_daily</a> with volume %gx or more is saved with the HIGH of their spurt day. '
                'Every trading evening (about 19:40) the daily high is checked. WAITING = not crossed yet; a stock is DROPPED when a daily close is below the 50%% level of the spurt candle (half way between its low and high); no day limit &middot; <a href="/spurts_retrace_daily.csv">CSV</a></div>'
                "<h3>Waiting &mdash; not crossed the spurt high yet (%d)</h3><table><tr><th>Spurt day</th><th>Symbol</th><th>Volume</th><th>Delivery</th><th>Spurt-day high</th><th>Last close</th><th>Trading days</th>"
                "<th>Max retrace from high</th><th>Now below high</th><th>Daily candles (spurt day first)</th></tr>%s</table>"
                "<h3>Crossed the spurt high (%d)</h3><table><tr><th>Spurt day</th><th>Symbol</th><th>Volume</th><th>Spurt-day high</th><th>Crossed on</th><th>Trading days</th><th>Day high</th><th>Over the high</th><th>Max retrace before</th><th>Daily candles</th></tr>%s</table>"
                % (sd.STRONG_MIN_MULT, len(wait), t1, len(cross), t2)
                + ("<h3>Dropped - closed below the 50%% level of the spurt candle (%d)</h3><table><tr><th>Spurt day</th><th>Symbol</th><th>Status</th><th>On</th><th>Spurt-day high</th><th>Max retrace</th><th>Daily candles</th></tr>%s</table>" % (len(rest), t3) if rest else "")
                + "</body></html>")
    except Exception as e:
        log.warning(f"Spurts retrace daily page failed: {e}")
        return head + "<p>The page could not be built. Please refresh later.</p></body></html>"
