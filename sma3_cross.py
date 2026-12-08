# -*- coding: utf-8 -*-
# VERSION: sma3_cross v1 (8 Dec 2026) = NEW FILE (named by Khagen 8 Dec 2026, scanner only - no indicator). 5-minute candle that crosses UP all 3 SMAs (9, 21, 60) on the same candle with volume 2x or more. Page /sma3_cross, CSV /sma3_cross.csv.
"""
sma3_cross.py - ALL 3 SMA CROSS (5-minute), scanner only

RULE (judged on the CLOSED 5-minute candle)
  * the candle is GREEN,
  * the candle before it closed BELOW all three SMAs (9, 21 and 60 of the closes) and this candle closes ABOVE all three - it crosses all three on the one candle,
  * volume >= VOL_MIN x the average volume of the 50 candles before it   (VOL_MIN = 2.0 - the tick box of this scan: change the number here to raise or lower it, VOL_ON = False switches the volume test off),
  * price >= MIN_PRICE and the stock is not thin.
  Entry = close of the candle, SL = low of the candle, T1 / T2 = 1R / 2R.

WHICH STOCKS ARE LOOKED AT
  No extra Dhan call to find them: spurt10_live already reads every stock's price and day volume every 2 minutes. A stock is downloaded (5-minute candles) only when the volume of the last 3-10 minutes
  runs at SCREEN_RATIO x its own pace of the day AND its price is up SCREEN_MOVE %. At most SCREEN_MAX stocks per look; candles that early_follow.py has just downloaded are reused, not downloaded again.

EACH NEW SIGNAL: written to /sma3_cross (+ CSV with the date in its name), shown as an alert on the Alerts page, and taken as a PAPER intraday trade (scanner_paper.py: squared off 15:10, then followed 3 days).
Places NO real order. Any error is caught and logged. Needs no settings (defaults are in this file).
"""
import os
import json
import time
import logging
import threading
from datetime import datetime, timezone, timedelta

import numpy as np
import pandas as pd

log = logging.getLogger("sma3_cross")
IST = timezone(timedelta(hours=5, minutes=30))

ON = True
VOL_ON = True
VOL_MIN = 2.0
SCREEN_RATIO = 1.5                 # volume pace of the last minutes vs the stock's own pace of the day (a bit looser than the 2x of the candle itself)
SCREEN_MOVE = 0.1                  # % up over the same minutes
SCREEN_MAX = 30                    # stocks downloaded per look
FROM_MIN, TO_MIN = 9 * 60 + 25, 15 * 60 + 5
GRACE_SEC = 20                     # judge a candle this many seconds after it has closed
KEEP_DAYS = 120
MIN_BARS = 70
CACHE_SEC = 150

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "sma3_cross.json")
_lock = threading.RLock()
_st = {"msg": "-", "last": "-", "slot": "", "cands": 0}
_started = False
_cache = {}                        # security id -> (time, candles) of downloads made by early_follow.py
_patched = False
_judged = set()                    # (symbol, slot) already judged


def _now():
    return datetime.now(IST)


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
        lim = (_now() - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        rows = [r for r in rows if r.get("day", "9") >= lim]
        with open(PATH + ".tmp", "w") as f:
            json.dump(rows, f)
        os.replace(PATH + ".tmp", PATH)
    except Exception as e:
        log.warning("sma3_cross: could not save (%s)", e)


# ------------------------------------------------------------------ the rule
def check(d, vol_on=VOL_ON, vol_min=VOL_MIN):
    """d: 5-minute candles oldest first; the LAST row is the closed candle to judge. Returns a dict or None."""
    n = len(d)
    if n < MIN_BARS:
        return None
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    v = d["volume"].to_numpy(float)
    cs = pd.Series(c)
    m9, m21, m60 = cs.rolling(9).mean().to_numpy(), cs.rolling(21).mean().to_numpy(), cs.rolling(60).mean().to_numpy()
    i = n - 1
    if np.isnan(m60[i]) or np.isnan(m60[i - 1]) or h[i] <= l[i]:
        return None
    if not c[i] > o[i]:
        return None
    if not (c[i - 1] <= m9[i - 1] and c[i - 1] <= m21[i - 1] and c[i - 1] <= m60[i - 1]):
        return None
    if not (c[i] > m9[i] and c[i] > m21[i] and c[i] > m60[i]):
        return None
    avg = float(pd.Series(v).iloc[max(i - 50, 0):i].mean())
    vx = (v[i] / avg) if avg > 0 else 0.0
    if vol_on and vx < vol_min:
        return None
    if c[i] <= l[i]:
        return None
    return {"entry": float(c[i]), "sl": float(l[i]), "vx": float(vx)}


# ------------------------------------------------------------------ candidates and data
def _candidates(now):
    """[(symbol, sid)] from spurt10_live's own 2-minute quote snapshots (no Dhan call). Never raises."""
    try:
        import spurt10_live as sp
        uni = dict(sp._load_universe())
        snaps = list(sp._early.get("snaps") or [])
        if sp._early.get("date") != now.strftime("%Y-%m-%d") or len(snaps) < 2:
            return []
        t1, new = snaps[-1]
        olds = [x for x in snaps if 3 * 60 <= t1 - x[0] <= 10.5 * 60]
        if not olds:
            return []
        t0, old = min(olds, key=lambda x: x[0])
        age = (t1 - t0) / 60.0
        h0 = datetime.fromtimestamp(t0, IST)
        slots0 = max(((h0.hour * 60 + h0.minute) - (9 * 60 + 15)) / 5.0, 3.0)
        out = []
        for sym, (px, vol) in new.items():
            o = old.get(sym)
            if not o or sym not in uni or px < sp.MIN_PRICE or not o[0]:
                continue
            w = vol - o[1]
            pace = max(o[1] / slots0, 500.0)
            if w <= 0 or (w * 5.0 / age) / pace < SCREEN_RATIO or (px / o[0] - 1) * 100.0 < SCREEN_MOVE or sp._thin_now(sym):
                continue
            out.append((sym, str(uni[sym]), (w * 5.0 / age) / pace))
        out.sort(key=lambda x: -x[2])
        return [(s, i) for s, i, _r in out[:SCREEN_MAX]]
    except Exception as e:
        log.warning("sma3_cross: candidate list failed: %s", e)
        return []


def _patch():
    """Passes on (unchanged) every 5-minute download early_follow.py makes and keeps it for a short time, so the same stock is not downloaded twice."""
    global _patched
    if _patched:
        return
    try:
        import early_follow as ef
        o1 = ef._cfetch

        def w1(sid):
            d = o1(sid)
            try:
                if d is not None:
                    _cache[str(sid)] = (time.time(), d)
            except Exception:
                pass
            return d
        ef._cfetch = w1
        _patched = True
    except Exception as e:
        log.warning("sma3_cross: could not share downloads (%s)", e)


def _fetch(sid):
    hit = _cache.get(str(sid))
    if hit and time.time() - hit[0] < CACHE_SEC:
        return hit[1]
    import early_follow as ef
    return ef._cfetch(sid)


# ------------------------------------------------------------------ the look
def look(now=None, candidates=None, fetch=None):
    """One look at the candle that closed last. Returns the list of new rows. Never raises."""
    fresh = []
    try:
        now = now or _now()
        if not ON or now.weekday() >= 5:
            return fresh
        m = now.hour * 60 + now.minute
        if m < FROM_MIN or m > TO_MIN:
            return fresh
        k = (m - (9 * 60 + 15)) // 5
        st_min = 9 * 60 + 15 + k * 5 - 5                                 # start of the candle that closed last
        st = datetime(now.year, now.month, now.day, st_min // 60, st_min % 60)
        if (now.replace(tzinfo=None) - (st + timedelta(minutes=5))).total_seconds() < GRACE_SEC:
            return fresh
        cands = candidates if candidates is not None else _candidates(now)
        _st["cands"] = len(cands)
        fetch = fetch or _fetch
        day = now.strftime("%Y-%m-%d")
        with _lock:
            rows = _load()
        for sym, sid in cands:
            key = (sym, st.strftime("%Y-%m-%d %H:%M"))
            if key in _judged:
                continue
            _judged.add(key)
            try:
                d = fetch(sid)
                if d is None or st not in d.index:
                    _judged.discard(key)                                 # candle not in the data yet: try again at the next look
                    continue
                d = d.loc[:st]
                r = check(d)
                if not r or r["entry"] <= r["sl"]:
                    continue
                rid = "%s|%s" % (sym, st.strftime("%Y-%m-%d %H:%M"))
                if any(x["id"] == rid for x in rows):
                    continue
                risk = r["entry"] - r["sl"]
                row = {"id": rid, "day": day, "time": now.strftime("%H:%M"), "candle": st.strftime("%H:%M"), "symbol": sym, "entry": round(r["entry"], 2), "sl": round(r["sl"], 2),
                       "risk_pct": round(risk / r["entry"] * 100.0, 2), "t1": round(r["entry"] + risk, 2), "t2": round(r["entry"] + 2 * risk, 2), "vx": round(r["vx"], 1)}
                rows.append(row)
                fresh.append(row)
            except Exception as e:
                log.warning("sma3_cross: %s failed: %s", sym, e)
        if len(_judged) > 20000:
            _judged.clear()
        if fresh:
            with _lock:
                _save(rows)
            for row in fresh:
                _paper(row)
            _alert(fresh)
        _st.update(last="%s candle %s - %d candidate(s), %d new" % (now.strftime("%Y-%m-%d %H:%M"), st.strftime("%H:%M"), len(cands), len(fresh)), msg="running")
    except Exception as e:
        log.warning("sma3_cross look failed: %s", e)
    return fresh


def _paper(r):
    try:
        import scanner_paper
        scanner_paper.record("/webhook/sma3_cross", {"symbol": r["symbol"], "side": "buy", "price": r["entry"], "sl": r["sl"], "t1": r["t1"], "t2": r["t2"],
                                                    "tf": 5, "signal": "ALL 3 SMA CROSS 5m"})
    except Exception as e:
        log.warning("sma3_cross paper failed: %s", e)


def _alert(items):
    try:
        import auth_gate
        lines = ["%s Rs %.2f  SL %.2f (%.1f%%)  T1 %.2f  volume %.1fx  candle %s" % (r["symbol"], r["entry"], r["sl"], r["risk_pct"], r["t1"], r["vx"], r["candle"]) for r in items[:25]]
        auth_gate._feed_add("ALL 3 SMA CROSS (5-min) - %d new" % len(items), "\n".join(lines), "default")
    except Exception as e:
        log.warning("sma3_cross alert failed: %s", e)


def _loop():
    _patch()
    while True:
        try:
            look()
            time.sleep(20)
        except Exception as e:
            log.error("sma3_cross cycle failed: %s", e)
            time.sleep(30)


def install(app=None):
    global _started
    try:
        if not ON:
            return
        if not _started:
            _started = True
            threading.Thread(target=_loop, daemon=True, name="sma3-cross").start()
        if app is not None and not any(r.rule == "/sma3_cross" for r in app.url_map.iter_rules()):
            app.add_url_rule("/sma3_cross", "sma3_cross_page", lambda: page_html())
            app.add_url_rule("/sma3_cross.csv", "sma3_cross_csv", _csv)
    except Exception as e:
        log.warning("sma3_cross install failed: %s", e)


def _csv():
    from flask import Response
    cols = ["day", "time", "candle", "symbol", "entry", "sl", "risk_pct", "t1", "t2", "vx"]
    rows = sorted(_load(), key=lambda r: (r["day"], r["time"]), reverse=True)
    df = pd.DataFrame([{c: r.get(c) for c in cols} for r in rows], columns=cols)
    return Response(df.to_csv(index=False), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=sma3_cross_%s.csv" % _now().strftime("%d-%m-%Y")})


def page_html():
    import html as _h
    try:
        rows = sorted(_load(), key=lambda r: (r["day"], r["time"]), reverse=True)
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:22px}th,td{border:1px solid #2a3140;padding:6px 8px;"
               "font-size:14px;text-align:right}th{background:#1b2230}td:nth-child(-n+4){text-align:left}.m{color:#aab;font-size:13px;margin:6px 0 12px}a{color:#6cb6ff}</style>")
        head = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="60"><title>All 3 SMA cross</title>' + css + "</head><body>"
        vtxt = ("at least %gx" % VOL_MIN) if VOL_ON else "any (the volume test is switched off)"
        rule = ("A GREEN 5-minute candle that crosses up all three SMAs (9, 21, 60) on the one candle (the candle before closed below all three, this one closes above all three) with volume " + vtxt +
                " the average of the 50 candles before it. Entry = close, SL = low of the candle, T1 / T2 = 1R / 2R. Only stocks whose volume and price are moving (from the scanner's 2-minute quote reads) "
                "are looked at. Every signal is an alert on the Alerts page and a paper trade (/scanner_paper). No real order.")
        links = '<div class="m"><a href="/sma3_cross.csv">download CSV</a> &middot; <a href="/scanner_paper">paper trades</a> &middot; last look: %s</div>' % _h.escape(_st["last"])
        body = "".join("<tr><td>%s %s</td><td>%s</td><td><b>%s</b></td><td></td><td>%.2f</td><td>%.2f</td><td>%.2f%%</td><td>%.2f</td><td>%.2f</td><td>%sx</td></tr>"
                       % (r["day"], r["time"], r["candle"], _h.escape(r["symbol"]), r["entry"], r["sl"], r["risk_pct"], r["t1"], r["t2"], r["vx"]) for r in rows)
        tbl = ("<table><tr><th>Found</th><th>Candle</th><th>Symbol</th><th></th><th>Entry</th><th>SL</th><th>Risk</th><th>T1</th><th>T2</th><th>Volume</th></tr>%s</table>" % body) if body else "<p>No signal yet.</p>"
        return head + "<h2>ALL 3 SMA CROSS (5-minute)</h2><div class='m'>%s</div>%s%s</body></html>" % (rule, links, tbl)
    except Exception as e:
        return "<p>All 3 SMA cross page error: %s</p>" % _h.escape(str(e))
