# -*- coding: utf-8 -*-
# VERSION: swing_combo v3 (8 Dec 2026) = v2 + FUNDAMENTALS: every new signal gets the six checks of your sheet (fundamentals.py): grade + points shown on the page, in the CSV and in the alert. Tick box on the page: 'no paper trade for VERY WEAK companies' (ON). Signals are never hidden.
# (older) VERSION: swing_combo v2 (8 Dec 2026) = v1 + NO EXTRA DHAN CALLS: the candles the swing page (60-minute) and the daily scan have just downloaded are reused (kept in memory a few minutes); a stock is downloaded here only if they have not done it.
# (older) VERSION: swing_combo v1 (8 Dec 2026) = NEW FILE. STRONG BUY, COMBO BUY and FIRST VOLUME CANDLE BUY on the 1-HOUR and DAILY candles (swing). Page /swing_combo, CSV /swing_combo.csv.
"""
swing_combo.py - the three SPURT COMBO / FIRST VOLUME signals on the 1-hour and the daily chart (named by Khagen 8 Dec 2026)

  STRONG BUY            the CONSOL BOX breakout (same code as the 5-minute one: early_follow.combo_eval) on the closed 60-minute / daily candle.
                        Entry = close of the breakout candle, SL = bottom of the box.
  COMBO BUY             a STRONG BUY first, then a volume spurt (>= COMBO_SPURT_MULT x the average of the 50 candles before it) within 24 candles - same code as the 5-minute one.
                        Entry = close of the spurt candle, SL = lowest low from the STRONG BUY candle to the spurt candle.
  FIRST VOLUME CANDLE   a higher timeframe has no "first candle of the day", so here it is: the FIRST candle with volume >= FV_MULT x the average of the 50 candles before it,
                        after QUIET candles without such a spurt; the candle is GREEN, closes at least FV_CLOSE_PCT % up its own range and above the SMA 9 / 21 / 60 with SMA 9 > 21 > 60
                        (the same candle rules as the 5-minute FIRST VOLUME CANDLE). Entry = close, SL = low of the candle.
  T1 / T2 = 1R / 2R (R = entry - SL).

WHERE      the liquid list of the swing page (top 500). 60-minute candles are scanned a few minutes after every hour candle closes (10:19 ... 15:34), the daily candles once after the
           close (16:10). Each new signal is: written to /swing_combo (+ CSV), shown as an alert on the Alerts page, and taken as a PAPER swing trade (scanner_paper.py, followed up to 10 days).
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

log = logging.getLogger("swing_combo")
IST = timezone(timedelta(hours=5, minutes=30))

ON = True
FILTER_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results', 'swing_fund_filter.json')


def _skip_weak():
    # tick box (default ON): no paper trade for VERY WEAK companies; the signal is still shown and alerted
    try:
        with open(FILTER_PATH) as f:
            return bool(json.load(f).get('skip_weak', True))
    except Exception:
        return True


def _fund(r):
    try:
        import fundamentals
        f = fundamentals.get(r['symbol'])
        if f:
            r['fund'] = f.get('grade', '')
            r['fpts'] = '%s/%s' % (f.get('points', 0), f.get('known', 0))
            r['fpe'] = f.get('pe')
            r['fprom'] = f.get('prom')
    except Exception as e:
        log.warning('swing_combo fundamentals failed: %s', e)

FV_MULT = 10.0
FV_CLOSE_PCT = 60.0
FV_QUIET = 20                      # candles before the signal candle with no spurt of FV_MULT x
TFS = ("60m", "D")
MIN_BARS = 100
HOUR_CLOSES = [10 * 60 + 15, 11 * 60 + 15, 12 * 60 + 15, 13 * 60 + 15, 14 * 60 + 15, 15 * 60 + 15, 15 * 60 + 30]   # 60-minute candles close (the last one is cut at 15:30)
HOUR_DELAY_MIN = 4                 # scan this many minutes after a candle has closed (the swing page scans at +40 s)
DAILY_AT = 16 * 60 + 10
KEEP_DAYS = 120
MAX_ALERT_LINES = 25

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "swing_combo.json")
_lock = threading.RLock()
_run_lock = threading.Lock()
_st = {"on": False, "msg": "-", "last": "-", "slot": "", "done": 0, "total": 0}
_started = False
_c60 = {}                          # security id -> (time, 60-minute candles) taken from the swing page's own download
_cd = {}                           # symbol -> (time, daily candles) taken from the daily scan's own download
_patched = False
SHARE_60_SEC = 15 * 60
SHARE_D_SEC = 4 * 3600


def _patch():
    """Listens to the downloads the swing page and the daily scan make anyway (their results are passed on unchanged), so this scan usually needs no Dhan call of its own."""
    global _patched
    if _patched:
        return
    try:
        import swing_page as sw
        import daily_scan
        o1 = sw._candles_all

        def w1(sid, tfs, as_of, ls_):
            out = o1(sid, tfs, as_of, ls_)
            try:
                if 60 in tfs and out.get(60) is not None:
                    _c60[sid] = (time.time(), out[60])
            except Exception:
                pass
            return out
        sw._candles_all = w1
        o2 = daily_scan._daily

        def w2(sym, sid, ls_):
            d = o2(sym, sid, ls_)
            try:
                if d is not None:
                    _cd[sym] = (time.time(), d)
            except Exception:
                pass
            return d
        daily_scan._daily = w2
        _patched = True
    except Exception as e:
        log.warning("swing_combo: could not share downloads (%s) - it will download itself", e)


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
        log.warning("swing_combo: could not save (%s)", e)


# ------------------------------------------------------------------ the rules
def first_volume(d, mult=FV_MULT, close_pct=FV_CLOSE_PCT, quiet=FV_QUIET):
    """d: candles oldest first. Looks at the LAST candle only. Returns a dict or None."""
    n = len(d)
    if n < 70:
        return None
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    v = d["volume"].to_numpy(float)
    vs, cs = pd.Series(v), pd.Series(c)
    avg50p = vs.rolling(50).mean().shift(1).to_numpy()
    m9, m21, m60 = cs.rolling(9).mean().to_numpy(), cs.rolling(21).mean().to_numpy(), cs.rolling(60).mean().to_numpy()
    i = n - 1
    if not (avg50p[i] > 0) or v[i] < mult * avg50p[i] or h[i] <= l[i] or np.isnan(m60[i]):
        return None
    for j in range(max(i - quiet, 0), i):                                  # an earlier spurt in the quiet window = not the first one
        if avg50p[j] > 0 and v[j] >= mult * avg50p[j]:
            return None
    pos = (c[i] - l[i]) / (h[i] - l[i]) * 100.0
    if not (c[i] > o[i] and pos >= close_pct and c[i] > m9[i] and c[i] > m21[i] and c[i] > m60[i] and m9[i] > m21[i] > m60[i]):
        return None
    return {"close": float(c[i]), "sl": float(l[i]), "vx": float(v[i] / avg50p[i])}


def signals_of(d):
    """[(kind, entry, sl, vx, note)] for the LAST (closed) candle of d. Never raises."""
    out = []
    try:
        import early_follow as ef
        r = ef.combo_eval(d)
        if r:
            c = float(d["close"].iloc[-1])
            if r.get("strong_now") and r.get("box_lo") is not None and c > r["box_lo"]:
                out.append(("STRONG BUY", c, float(r["box_lo"]), r.get("vx") or 0.0,
                            "box %.2f - %.2f, %s candles" % (r["box_lo"], r["box_hi"], r.get("box_candles") if r.get("box_candles") is not None else "?")))
            if r.get("combo") and r.get("sl") is not None and c > r["sl"]:
                out.append(("COMBO BUY", c, float(r["sl"]), r.get("vx") or 0.0, "Strong Buy %s candles before the spurt" % r.get("strong_ago")))
    except Exception as e:
        log.warning("swing_combo combo_eval failed: %s", e)
    try:
        f = first_volume(d)
        if f and f["close"] > f["sl"]:
            out.append(("FIRST VOLUME CANDLE", f["close"], f["sl"], f["vx"], "first spurt candle after %d quiet candles" % FV_QUIET))
    except Exception as e:
        log.warning("swing_combo first_volume failed: %s", e)
    return out


def _cand_text(tf, idx):
    t = pd.Timestamp(idx)
    if tf == "60m":
        t = t + pd.Timedelta(minutes=330)                                  # Dhan gives UTC open time -> IST
        return t.strftime("%Y-%m-%d %H:%M")
    return t.strftime("%Y-%m-%d")


def _add(rows, tf, sym, kind, cand, entry, sl, vx, note):
    risk = entry - sl
    if risk <= 0 or entry <= 0:
        return None
    rid = "%s|%s|%s|%s" % (sym, tf, kind, cand)
    if any(r["id"] == rid for r in rows):
        return None
    r = {"id": rid, "day": _now().strftime("%Y-%m-%d"), "time": _now().strftime("%H:%M"), "tf": tf, "kind": kind, "symbol": sym, "candle": cand,
         "entry": round(entry, 2), "sl": round(sl, 2), "risk_pct": round(risk / entry * 100.0, 2), "t1": round(entry + risk, 2), "t2": round(entry + 2 * risk, 2),
         "vx": round(float(vx), 1), "note": note}
    rows.append(r)
    return r


def _paper(r):
    try:
        if r.get('fund') == 'VERY WEAK' and _skip_weak():
            return
        import scanner_paper
        scanner_paper.record("/swing_buy/swing_combo", {"symbol": r["symbol"], "side": "buy", "price": r["entry"], "sl": r["sl"], "t1": r["t1"], "t2": r["t2"],
                                                         "tf": r["tf"], "signal": "%s %s" % (r["kind"], r["tf"])}, any_time=True)
    except Exception as e:
        log.warning("swing_combo paper failed: %s", e)


def _alert(items, tf):
    try:
        import auth_gate
        lines = ["%s Rs %.2f  SL %.2f (%.1f%%)  T1 %.2f  %s" % (r["symbol"], r["entry"], r["sl"], r["risk_pct"], r["t1"], r["kind"] + ((" | " + r["fund"] + " " + r["fpts"]) if r.get("fund") else "")) for r in items[:MAX_ALERT_LINES]]
        if len(items) > MAX_ALERT_LINES:
            lines.append("... and %d more on /swing_combo" % (len(items) - MAX_ALERT_LINES))
        title = "SWING %s BUY - %d new (%s)" % ("1-HOUR" if tf == "60m" else "DAILY", len(items), ", ".join(sorted({r["kind"] for r in items})))
        auth_gate._feed_add(title, "\n".join(lines), "default")
    except Exception as e:
        log.warning("swing_combo alert failed: %s", e)


# ------------------------------------------------------------------ the scan
def run_scan(tf, label=""):
    """Scans the liquid list on one timeframe ('60m' or 'D'). False if a scan is already running."""
    if not _run_lock.acquire(blocking=False):
        return False
    try:
        import live_scanner as ls
        import swing_page as sw
        _st.update(on=True, msg="%s: building the liquid list" % tf, done=0, total=0)
        uni = sw._universe()
        _st.update(total=len(uni))
        as_of = pd.Timestamp(datetime.now(timezone.utc).replace(tzinfo=None))
        today = _now().strftime("%Y-%m-%d")
        fresh = []
        with _lock:
            rows = _load()
        for k, (sym, sid) in enumerate(uni):
            try:
                d = None
                if tf == "60m":
                    hit = _c60.get(sid)
                    if hit and time.time() - hit[0] < SHARE_60_SEC:
                        d = hit[1]                                           # already downloaded by the swing page: no Dhan call
                    else:
                        d = sw._candles_all(sid, (60,), as_of, ls).get(60)
                else:
                    import daily_scan
                    hit = _cd.get(sym)
                    if hit and time.time() - hit[0] < SHARE_D_SEC and _cand_text("D", hit[1].index[-1]) == today:
                        d = hit[1]                                           # already downloaded by the daily scan: no Dhan call
                    else:
                        d = daily_scan._daily(sym, sid, ls)
                if d is None or len(d) < MIN_BARS:
                    continue
                cand = _cand_text(tf, d.index[-1])
                if tf == "D" and cand != today:                              # the day just closed must be in the data
                    continue
                if tf == "60m" and cand[:10] != today:
                    continue
                for kind, entry, sl, vx, note in signals_of(d):
                    r = _add(rows, tf, sym, kind, cand, entry, sl, vx, note)
                    if r:
                        fresh.append(r)
            except Exception as e:
                log.warning("swing_combo: %s %s failed: %s", sym, tf, e)
            _st.update(done=k + 1, msg="%s: scanning %d / %d" % (tf, k + 1, len(uni)))
        for _k in [k for k, v in _cd.items() if time.time() - v[0] > SHARE_D_SEC]:
            _cd.pop(_k, None)
        for _k in [k for k, v in _c60.items() if time.time() - v[0] > SHARE_60_SEC]:
            _c60.pop(_k, None)
        if fresh:
            with _lock:
                _save(rows)
            for r in fresh:
                _fund(r)
            with _lock:
                _save(rows)
            for r in fresh:
                _paper(r)
            _alert(fresh, tf)
        _st.update(last="%s %s IST (%s) - %d new" % (_now().strftime("%Y-%m-%d %H:%M"), tf, label or "scan", len(fresh)), msg="finished")
        log.info("swing_combo: %s scan done, %d new", tf, len(fresh))
        return True
    except Exception as e:
        _st.update(msg="failed: %s" % e)
        log.warning("swing_combo scan failed: %s", e)
        return True
    finally:
        _st.update(on=False)
        _run_lock.release()


def _loop():
    _patch()
    while True:
        try:
            now = _now()
            if not ON or now.weekday() >= 5:
                time.sleep(300)
                continue
            m = now.hour * 60 + now.minute
            today = now.strftime("%Y-%m-%d")
            due = [cm for cm in HOUR_CLOSES if m >= cm + HOUR_DELAY_MIN and m <= cm + HOUR_DELAY_MIN + 25]
            if due:
                tag = "%s 60m %d" % (today, due[-1])
                if _st["slot"] != tag and not _st["on"]:
                    _st["slot"] = tag
                    run_scan("60m", "%02d:%02d" % (due[-1] // 60, due[-1] % 60))
            elif DAILY_AT <= m <= DAILY_AT + 120:
                tag = "%s D" % today
                if _st["slot"] != tag and not _st["on"]:
                    _st["slot"] = tag
                    run_scan("D", "after close")
            time.sleep(20)
        except Exception as e:
            log.error("swing_combo cycle failed: %s", e)
            time.sleep(30)


def install(app=None):
    global _started
    try:
        if not ON:
            return
        if not _started:
            _started = True
            threading.Thread(target=_loop, daemon=True, name="swing-combo").start()
        if app is not None and not any(r.rule == "/swing_combo" for r in app.url_map.iter_rules()):
            app.add_url_rule("/swing_combo", "swing_combo_page", lambda: page_html())
            app.add_url_rule("/swing_combo.csv", "swing_combo_csv", _csv)
            app.add_url_rule("/swing_combo/run", "swing_combo_run", _run_now)
            app.add_url_rule("/swing_combo/fund_filter", "swing_combo_ff", _ff)
            try:
                import fundamentals
                fundamentals.install(app)
            except Exception as e:
                log.warning("fundamentals not started: %s", e)
    except Exception as e:
        log.warning("swing_combo install failed: %s", e)


def _ff():
    from flask import request, redirect
    try:
        os.makedirs(os.path.dirname(FILTER_PATH), exist_ok=True)
        with open(FILTER_PATH, "w") as f:
            json.dump({"skip_weak": request.args.get("on", "1") == "1"}, f)
    except Exception as e:
        log.warning("swing_combo filter save failed: %s", e)
    return redirect("/swing_combo")


def _run_now():
    from flask import redirect
    if not _st["on"]:
        threading.Thread(target=run_scan, args=("60m", "manual"), daemon=True, name="swing-combo-now").start()
    return redirect("/swing_combo")


def _csv():
    from flask import Response
    cols = ["day", "time", "tf", "kind", "symbol", "candle", "entry", "sl", "risk_pct", "t1", "t2", "vx", "fund", "fpts", "fpe", "fprom", "note"]
    rows = sorted(_load(), key=lambda r: (r["day"], r["time"]), reverse=True)
    df = pd.DataFrame([{c: r.get(c) for c in cols} for r in rows], columns=cols)
    return Response(df.to_csv(index=False), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=swing_combo_%s.csv" % _now().strftime("%d-%m-%Y")})


# ------------------------------------------------------------------ page
def page_html():
    import html as _h
    try:
        rows = sorted(_load(), key=lambda r: (r["day"], r["time"]), reverse=True)
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:22px}th,td{border:1px solid #2a3140;padding:6px 8px;"
               "font-size:14px;text-align:right}th{background:#1b2230}td:nth-child(-n+5){text-align:left}.m{color:#aab;font-size:13px;margin:6px 0 12px}a{color:#6cb6ff}</style>")
        head = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="300"><title>Swing 1H / Daily</title>' + css + "</head><body>"
        rule = ("STRONG BUY (consol box breakout), COMBO BUY (Strong Buy then volume spurt) and FIRST VOLUME CANDLE BUY on the closed 1-HOUR and DAILY candles of the liquid list. "
                "Entry = close of the signal candle, SL = box bottom / lowest low / candle low as per the signal, T1 / T2 = 1R / 2R. 1-hour candles are scanned a few minutes after every hour candle closes, "
                "daily candles once after the close (16:10). Every signal is also an alert on the Alerts page and a paper swing trade (/scanner_paper, up to 10 days). No real order.")
        st = "Last scan: %s &middot; now: %s" % (_h.escape(_st["last"]), _h.escape(_st["msg"]) + ((" (%d / %d)" % (_st["done"], _st["total"])) if _st["on"] else ""))
        links = '<div class="m"><a href="/swing_combo.csv">download CSV</a> &middot; <a href="/swing_combo/run">scan the 1-hour candles now</a> &middot; <a href="/scanner_paper">paper trades</a> &middot; %s</div>' % st
        links += ('<div class="m"><label><input type="checkbox" %s onchange="location=\'/swing_combo/fund_filter?on=\'+(this.checked?1:0)"> no paper trade for VERY WEAK companies (signal still shown) &middot; <a href="/fundamentals">fundamentals check</a></label></div>' % ("checked" if _skip_weak() else ""))
        body = ""
        for r in rows:
            body += ("<tr><td>%s %s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%.2f</td><td>%.2f</td><td>%.2f%%</td><td>%.2f</td><td>%.2f</td><td>%sx</td><td style='text-align:left'><b>%s</b> %s</td><td style='text-align:left'>%s</td></tr>"
                     % (r["day"], r["time"], r["tf"], _h.escape(r["symbol"]), _h.escape(r["kind"]), _h.escape(str(r["candle"])), r["entry"], r["sl"], r["risk_pct"], r["t1"], r["t2"], r["vx"], _h.escape(r.get("fund", "-")), _h.escape(r.get("fpts", "")), _h.escape(r.get("note", ""))))
        tbl = ("<table><tr><th>Found</th><th>TF</th><th>Symbol</th><th>Signal</th><th>Candle</th><th>Entry</th><th>SL</th><th>Risk</th><th>T1</th><th>T2</th><th>Volume</th><th>Fundamentals</th><th>Note</th></tr>%s</table>" % body) if body else "<p>No signal yet.</p>"
        return head + "<h2>Swing 1-hour / daily: STRONG BUY, COMBO BUY, FIRST VOLUME CANDLE</h2><div class='m'>%s</div>%s%s</body></html>" % (rule, links, tbl)
    except Exception as e:
        return "<p>Swing combo page error: %s</p>" % _h.escape(str(e))
