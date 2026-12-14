# -*- coding: utf-8 -*-
# VERSION: box_watch v3 (14 Dec 2026) = v2 + MEMORY FIX: v2 kept in memory every 5-minute download that early_follow.py makes for ALL stocks and never let go, so the scanner passed the 512 MB limit at 11:05 on 14 Dec and Render restarted it. v3 keeps only the stocks on the watch list, drops entries older than 15 minutes and never holds more than 250 downloads. Nothing else changed.
# (older) VERSION: box_watch v2 (13 Dec 2026) = v1 without importing spurt10_live at start (that early import made the old Alert register page win on /alerts). v1 = NEW FILE (named by Khagen 13 Dec 2026: "box watch on alerted stocks, any box, pressure recorded, paper only, no bridge"). RECORD ONLY: no order, no phone alert, no bridge.
"""
box_watch.py - BOX WATCH (5-minute), record only, paper only

WHAT IT DOES
  * WATCH LIST = every stock that came in ANY alert today (read from the alert feed of the Alerts page). No other stock is looked at.
  * For each stock it finds the same CONSOLIDATION BOX as the STRONG BUY signal (early_follow.py): 12 candles whose high-low range is <= 3 ATR and whose volume is below the 50-candle average.
    The box ends when a candle CLOSES above its top (UP) or below its bottom (DOWN), or after 80 candles (EXPIRED). ANY box counts - it does not have to become a STRONG BUY.
  * While the price is INSIDE the box it records the PRESSURE (the rules Khagen gave):
      BUY pressure  DIP : of the last 3 candles at least 2 went down during the candle (low below the previous close), had a lower wick >= 35% of the range and CLOSED in the upper 30% of the candle,
                          and their volume is higher than the average volume of the box candles.
      BUY pressure  SQUEEZE : the last 2 candles are small (range <= 35% of the box height) and close in the upper 35% of the box (near the box top, still inside).
      SELL pressure is the mirror image (spike up, closes in the lower 30%, upper wick >= 35%; or a squeeze in the lower 35% of the box).
  * The pressure is judged on the LAST candle inside the box (the candle before the break, or the latest while the box is still open) and also "ever" during the box.
  * A paper trade is followed for the direction of the break: BUY = entry at the box TOP, SL = box LOW; SELL = entry at the box LOW, SL = box TOP; T1 / T2 = 1R / 2R (R = box height).
    Result: SL / T1 / T2 reached (the SL is counted first when a candle touches both) and the best / worst move in R until 15:25.
  * Resistance / support check: the nearest level above the box top (resistance) and below the box bottom (support) from earlier highs / lows / closes of the downloaded days and today's
    high / low before the box. 'near' = the level is within RES_NEAR_R box heights of the box edge.
  * Everything is saved in results/box_watch.json (the persistent disk when the disk is attached), page /box_watch, CSV /box_watch.csv (date in the file name).

IT NEVER SENDS AN ORDER OR AN ALERT. It is not connected to the Dhan bridge, the Fyers bridge or the paper-trading engine. Any error is caught and logged.
"""
import os
import re
import json
import time
import logging
import threading
from datetime import datetime, timezone, timedelta

import numpy as np
import pandas as pd

log = logging.getLogger("box_watch")
IST = timezone(timedelta(hours=5, minutes=30))

ON = True
FROM_MIN, TO_MIN = 9 * 60 + 25, 15 * 60 + 25     # looks run between these times (minutes of the day), weekdays only
GRACE_SEC = 20                                   # judge a candle this many seconds after it has closed
FETCH_MAX = 40                                   # most NEW 5-minute downloads per pass (stocks that early_follow.py just downloaded are reused for free)
CACHE_SEC = 240
WATCH_MAX = 400                                  # most stocks watched in one day
KEEP_DAYS = 120
MIN_BARS = 70

# ---- the box (same numbers as early_follow.py STRONG BUY)
BOX_N = 12
BOX_ATR_X = 3.0
BOX_EXPIRE = 80

# ---- the pressure rules (Khagen 13 Dec 2026)
PR_LAST = 3                                      # candles looked at
PR_NEED = 2                                      # of them must fit
PR_CLV = 0.70                                    # close in the upper 70-100% of the candle range (buy) / lower 0-30% (sell)
PR_WICK = 0.35                                   # lower wick (buy) / upper wick (sell) at least this part of the range
PR_VOL_ON = True                                 # dip / spike candles need more volume than the average box candle
SQ_N = 2                                         # squeeze: this many last candles
SQ_RANGE = 0.35                                  # each candle range <= this part of the box height
SQ_EDGE = 0.35                                   # closes in the top (buy) / bottom (sell) 35% of the box
RES_NEAR_R = 1.0                                 # a level within this many box heights of the box edge is 'near'

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")      # the same folder as spurt10_live.RESULTS_DIR (app.py links it to the disk); spurt10_live is NOT imported here on purpose
PATH = os.path.join(RESULTS_DIR, "box_watch.json")
_lock = threading.RLock()
_st = {"msg": "-", "last": "-", "watch": 0, "fetched": 0}
_started = False
_patched = False
_cache = {}                       # security id -> (time, candles): downloads made by early_follow.py or by this file
_done = {}                        # symbol -> slot string already judged
_sidmap = {"t": 0, "m": {}}
_wlc = {}                         # watch list of the current slot
_want = set()                     # v3: security ids of the watch list - only these downloads are kept in _cache
CACHE_MAX = 250                   # v3: never hold more than this many downloads
CACHE_KEEP_SEC = 900              # v3: a download older than 15 minutes is dropped


def _now():
    return datetime.now(IST)


def _load():
    try:
        with open(PATH) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(rows):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        lim = (_now() - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        rows = {k: v for k, v in rows.items() if v.get("day", "9") >= lim}
        with open(PATH + ".tmp", "w") as f:
            json.dump(rows, f)
        os.replace(PATH + ".tmp", PATH)
    except Exception as e:
        log.warning("box_watch: could not save (%s)", e)


# ------------------------------------------------------------------ the rule
def _pressure(o, h, l, c, v, j, bstart, bhi, blo):
    """Pressure on the last PR_LAST candles ending at candle j (all inside the box). Returns a dict of bools and numbers."""
    H = bhi - blo
    out = {"bp_dip": False, "bp_sq": False, "sp_dip": False, "sp_sq": False, "vr": None}
    if H <= 0 or j - bstart < 3 or j < 3:
        return out
    boxvol = float(np.mean(v[bstart:j + 1])) if j >= bstart else 0.0
    dips, spikes = [], []
    for k in range(j - PR_LAST + 1, j + 1):
        rng = h[k] - l[k]
        if rng <= 0 or k - 1 < 0:
            continue
        clv = (c[k] - l[k]) / rng
        lw = (min(o[k], c[k]) - l[k]) / rng
        uw = (h[k] - max(o[k], c[k])) / rng
        if l[k] < c[k - 1] and clv >= PR_CLV and lw >= PR_WICK:
            dips.append(k)
        if h[k] > c[k - 1] and clv <= 1.0 - PR_CLV and uw >= PR_WICK:
            spikes.append(k)
    if len(dips) >= PR_NEED:
        vr = float(np.mean(v[dips])) / boxvol if boxvol > 0 else 0.0
        out["vr"] = round(vr, 2)
        out["bp_dip"] = bool(vr > 1.0 or not PR_VOL_ON)
    if len(spikes) >= PR_NEED:
        vr = float(np.mean(v[spikes])) / boxvol if boxvol > 0 else 0.0
        out["vr"] = round(vr, 2) if out["vr"] is None else out["vr"]
        out["sp_dip"] = bool(vr > 1.0 or not PR_VOL_ON)
    ks = list(range(j - SQ_N + 1, j + 1))
    small = all((h[k] - l[k]) <= SQ_RANGE * H for k in ks)
    if small:
        out["bp_sq"] = bool(all(blo + (1.0 - SQ_EDGE) * H <= c[k] <= bhi for k in ks))
        out["sp_sq"] = bool(all(blo <= c[k] <= blo + SQ_EDGE * H for k in ks))
    return out


def _levels(df, bstart, today):
    """Earlier levels: per earlier day high / low / close, and today's high / low before the box."""
    lv = []
    try:
        days = df.index.normalize()
        for dday, g in df.iloc[:bstart].groupby(days[:bstart]):
            lv += [float(g["high"].max()), float(g["low"].min()), float(g["close"].iloc[-1])]
    except Exception:
        pass
    return lv


def analyse(df, today=None, now_idx=None):
    """df = 5-minute candles oldest first (index = candle start, IST, naive); the last row is the last CLOSED candle.
    Returns the boxes that ended on `today` or are still open at the last candle: a list of dicts. Never raises."""
    out = []
    try:
        n = len(df)
        if n < MIN_BARS:
            return out
        today = today or df.index[-1].strftime("%Y-%m-%d")
        o = df["open"].to_numpy(float)
        h = df["high"].to_numpy(float)
        l = df["low"].to_numpy(float)
        c = df["close"].to_numpy(float)
        v = df["volume"].to_numpy(float)
        cs, vs = pd.Series(c), pd.Series(v)
        m9, m21, m60 = cs.rolling(9).mean().to_numpy(), cs.rolling(21).mean().to_numpy(), cs.rolling(60).mean().to_numpy()
        pc = np.r_[c[0], c[:-1]]
        tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
        atr = pd.Series(tr).ewm(alpha=1.0 / 14, adjust=False).mean().to_numpy()
        cavg = vs.rolling(50).mean().to_numpy()
        cvolbox = vs.rolling(12).mean().to_numpy()
        hin, lon = pd.Series(h).rolling(BOX_N).max().to_numpy(), pd.Series(l).rolling(BOX_N).min().to_numpy()
        hisma = np.fmax(np.fmax(m9, m21), m60)
        in_box, bhi, blo, bstart, bform, last_end = False, np.nan, np.nan, 0, 0, -1000
        raw = []
        for i in range(n):
            if np.isnan(hin[i]) or np.isnan(atr[i]) or np.isnan(cavg[i]) or np.isnan(cvolbox[i]):
                continue
            if not in_box:
                if (hin[i] - lon[i]) <= atr[i] * BOX_ATR_X and cvolbox[i] < cavg[i] and i >= BOX_N and i - last_end >= BOX_N:
                    bhi, blo, bstart, bform, in_box = hin[i], lon[i], i - BOX_N + 1, i, True
            else:
                up, dn = c[i] > bhi, c[i] < blo
                if up or dn:
                    rng = h[i] - l[i]
                    body = abs(c[i] - o[i]) / rng * 100.0 if rng > 0 else 0.0
                    solid = bool(v[i] >= cavg[i] * 1.5 and body >= 50.0 and c[i] > hisma[i]) if up else False
                    raw.append((bstart, bform, bhi, blo, i, "UP" if up else "DOWN", solid))
                    in_box, last_end = False, i
                elif i - bstart > BOX_EXPIRE:
                    raw.append((bstart, bform, bhi, blo, i, "EXPIRED", False))
                    in_box, last_end = False, i
        if in_box:
            raw.append((bstart, bform, bhi, blo, None, "INSIDE", False))
        for (bs, bf, hi, lo, brk, status, solid) in raw:
            end_i = brk if brk is not None else n - 1
            if df.index[end_i].strftime("%Y-%m-%d") != today:
                continue
            H = hi - lo
            if H <= 0:
                continue
            jend = (brk - 1) if brk is not None else n - 1                    # last candle inside the box
            ever = {"bp_dip": False, "bp_sq": False, "sp_dip": False, "sp_sq": False}
            last = {"bp_dip": False, "bp_sq": False, "sp_dip": False, "sp_sq": False, "vr": None}
            for j in range(bf, jend + 1):
                p = _pressure(o, h, l, c, v, j, bs, hi, lo)
                for k in ever:
                    ever[k] = ever[k] or p[k]
                if j == jend:
                    last = p
            rec = {"form": df.index[bf].strftime("%H:%M"), "start": df.index[bs].strftime("%Y-%m-%d %H:%M"), "day": today, "hi": round(float(hi), 2), "lo": round(float(lo), 2),
                   "candles": int(jend - bs + 1), "height_pct": round(H / lo * 100.0, 2), "status": status,
                   "brk_time": (df.index[brk].strftime("%H:%M") if brk is not None else ""), "strong": bool(solid),
                   "end_bp_dip": last["bp_dip"], "end_bp_sq": last["bp_sq"], "end_sp_dip": last["sp_dip"], "end_sp_sq": last["sp_sq"], "vol_ratio": last["vr"],
                   "ever_bp_dip": ever["bp_dip"], "ever_bp_sq": ever["bp_sq"], "ever_sp_dip": ever["sp_dip"], "ever_sp_sq": ever["sp_sq"]}
            # resistance / support
            lv = _levels(df, bs, today)
            try:
                td = df.index[bs].strftime("%Y-%m-%d")
                seg = df.iloc[:bs]
                seg = seg[seg.index.strftime("%Y-%m-%d") == td]
                if len(seg):
                    lv += [float(seg["high"].max()), float(seg["low"].min())]
            except Exception:
                pass
            above = [x for x in lv if x > hi * 1.0001]
            below = [x for x in lv if x < lo * 0.9999]
            res = min(above) if above else None
            sup = max(below) if below else None
            rec["res"] = round(res, 2) if res else None
            rec["res_r"] = round((res - hi) / H, 2) if res else None
            rec["res_near"] = bool(res and (res - hi) / H <= RES_NEAR_R)
            rec["sup"] = round(sup, 2) if sup else None
            rec["sup_r"] = round((lo - sup) / H, 2) if sup else None
            rec["sup_near"] = bool(sup and (lo - sup) / H <= RES_NEAR_R)
            # paper trade in the direction of the break
            rec.update(entry=None, sl=None, t1_hit=None, t2_hit=None, sl_hit=None, best_r=None, worst_r=None, close_r=None)
            if brk is not None and status in ("UP", "DOWN"):
                up = status == "UP"
                entry, sl = (hi, lo) if up else (lo, hi)
                t1_hit = t2_hit = sl_hit = False
                best = worst = 0.0
                lastc = c[brk]
                for k in range(brk, n):
                    if df.index[k].strftime("%Y-%m-%d") != today or df.index[k].hour * 60 + df.index[k].minute > TO_MIN:
                        break
                    fav = ((h[k] - entry) if up else (entry - l[k])) / H
                    adv = ((entry - l[k]) if up else (h[k] - entry)) / H
                    lastc = c[k]
                    if not sl_hit:
                        if adv >= 1.0:
                            sl_hit = True
                            worst = max(worst, 1.0)
                            break
                        worst = max(worst, adv)
                        best = max(best, fav)
                        if fav >= 1.0:
                            t1_hit = True
                        if fav >= 2.0:
                            t2_hit = True
                rec.update(entry=round(float(entry), 2), sl=round(float(sl), 2), t1_hit=t1_hit, t2_hit=t2_hit, sl_hit=sl_hit, best_r=round(best, 2), worst_r=round(-worst, 2),
                           close_r=round((((lastc - entry) if up else (entry - lastc)) / H), 2))
            out.append(rec)
    except Exception as e:
        log.warning("box_watch analyse failed: %s", e)
    return out


# ------------------------------------------------------------------ watch list and data
_SYM = re.compile(r"^\s*([A-Z][A-Z0-9&\-]{1,19})(?=\s|$)")
_SKIP_TITLE = ("Exit order", "Token", "Swing holdings", "Settings", "Kill", "Risk", "Weekday", "Fyers", "box watch")


def _universe():
    try:
        if time.time() - _sidmap["t"] > 3600 or not _sidmap["m"]:
            import spurt10_live as sp
            _sidmap["m"] = {str(k): str(v) for k, v in dict(sp._load_universe()).items()}
            _sidmap["t"] = time.time()
    except Exception as e:
        log.warning("box_watch: universe failed: %s", e)
    return _sidmap["m"]


def watch_symbols(day, feed=None, uni=None):
    """Symbols that came in any alert on `day` (alert feed of the Alerts page). Returns {symbol: sid}. Never raises."""
    out = {}
    try:
        uni = uni if uni is not None else _universe()
        if feed is None:
            import auth_gate
            feed = auth_gate._feed_all()
            dayf = auth_gate._ist_day
        else:
            dayf = lambda t: time.strftime("%Y-%m-%d", time.gmtime(float(t or 0) + 19800))
        for rec in feed:
            if dayf(rec.get("t")) != day:
                continue
            title = str(rec.get("title", ""))
            if any(x.lower() in title.lower() for x in _SKIP_TITLE):
                continue
            for ln in str(rec.get("msg", "")).splitlines():
                m = _SYM.match(ln)
                if m and m.group(1) in uni:
                    out[m.group(1)] = uni[m.group(1)]
                    if len(out) >= WATCH_MAX:
                        return out
    except Exception as e:
        log.warning("box_watch: watch list failed: %s", e)
    return out


def _patch():
    """Passes on (unchanged) every 5-minute download early_follow.py makes, so the same stock is not downloaded twice."""
    global _patched
    if _patched:
        return
    try:
        import early_follow as ef
        o1 = ef._cfetch

        def w1(sid):
            d = o1(sid)
            try:
                if d is not None and str(sid) in _want:                    # v3: not every stock early_follow looks at - only the watch list
                    _cache[str(sid)] = (time.time(), d)
            except Exception:
                pass
            return d
        ef._cfetch = w1
        _patched = True
    except Exception as e:
        log.warning("box_watch: could not share downloads (%s)", e)


def _fetch(sid):
    hit = _cache.get(str(sid))
    if hit and time.time() - hit[0] < CACHE_SEC:
        return hit[1], False
    import early_follow as ef
    d = ef._cfetch(sid)
    if d is not None:
        _cache[str(sid)] = (time.time(), d)
    return d, True


def _prune(wl):
    """v3: keeps the download memory small: only watch-list stocks, nothing older than 15 minutes, at most CACHE_MAX."""
    try:
        _want.clear()
        _want.update(str(v) for v in wl.values())
        now = time.time()
        for k in list(_cache.keys()):
            hit = _cache.get(k)
            if k not in _want or not hit or now - hit[0] > CACHE_KEEP_SEC:
                _cache.pop(k, None)
        if len(_cache) > CACHE_MAX:
            for k in sorted(_cache, key=lambda x: _cache[x][0])[:len(_cache) - CACHE_MAX]:
                _cache.pop(k, None)
    except Exception:
        pass


# ------------------------------------------------------------------ the look
def look(now=None, watch=None, fetch=None):
    """One pass: judges the candle that closed last for stocks not yet judged in this slot. Returns the number of boxes written. Never raises."""
    n_new = 0
    try:
        now = now or _now()
        if not ON or now.weekday() >= 5:
            return 0
        m = now.hour * 60 + now.minute
        if m < FROM_MIN or m > TO_MIN + 5:
            return 0
        k = (m - (9 * 60 + 15)) // 5
        st_min = 9 * 60 + 15 + k * 5 - 5
        st = datetime(now.year, now.month, now.day, st_min // 60, st_min % 60)
        if (now.replace(tzinfo=None) - (st + timedelta(minutes=5))).total_seconds() < GRACE_SEC:
            return 0
        slot = st.strftime("%Y-%m-%d %H:%M")
        day = now.strftime("%Y-%m-%d")
        if watch is not None:
            wl = watch
        else:
            if _wlc.get("slot") != slot:                                          # the alert feed is read once per 5-minute slot, not at every pass
                _wlc.update(slot=slot, wl=watch_symbols(day))
            wl = _wlc["wl"]
        _st["watch"] = len(wl)
        _prune(wl)
        todo = [(s, sid) for s, sid in wl.items() if _done.get(s) != slot]
        todo.sort(key=lambda x: (x[1] not in _cache, _done.get(x[0], "")))       # downloads already in hand first, then the ones judged longest ago
        fetch = fetch or _fetch
        fetched = 0
        with _lock:
            rows = _load()
        changed = False
        for sym, sid in todo:
            try:
                hit = _cache.get(str(sid))
                if fetch is _fetch and not (hit and time.time() - hit[0] < CACHE_SEC) and fetched >= FETCH_MAX:
                    continue                                                       # the rest waits for the next pass
                d, new = fetch(sid)
                if new:
                    fetched += 1
                if d is None or st not in d.index:
                    continue
                _done[sym] = slot
                d = d.loc[:st]
                for b in analyse(d, day):
                    key = "%s|%s" % (sym, b["start"])
                    b["id"], b["symbol"] = key, sym
                    b["seen"] = rows.get(key, {}).get("seen") or now.strftime("%H:%M")
                    b["updated"] = now.strftime("%H:%M")
                    if rows.get(key) != b:
                        rows[key] = b
                        changed = True
                        n_new += 1
            except Exception as e:
                log.warning("box_watch: %s failed: %s", sym, e)
        if changed:
            with _lock:
                _save(rows)
        if len(_done) > 5000:
            _done.clear()
        _st.update(last="%s candle %s - %d stocks on the watch list, %d new downloads, %d box records changed" % (now.strftime("%Y-%m-%d %H:%M"), st.strftime("%H:%M"), len(wl), fetched, n_new),
                   fetched=fetched, msg="running")
    except Exception as e:
        log.warning("box_watch look failed: %s", e)
    return n_new


def _loop():
    _patch()
    time.sleep(60)
    while True:
        try:
            look()
            time.sleep(20)
        except Exception as e:
            log.error("box_watch cycle failed: %s", e)
            time.sleep(30)


def install(app=None):
    global _started
    try:
        if not ON:
            return
        if not _started:
            _started = True
            threading.Thread(target=_loop, daemon=True, name="box-watch").start()
        if app is not None and not any(r.rule == "/box_watch" for r in app.url_map.iter_rules()):
            app.add_url_rule("/box_watch", "box_watch_page", lambda: page_html())
            app.add_url_rule("/box_watch.csv", "box_watch_csv", _csv)
    except Exception as e:
        log.warning("box_watch install failed: %s", e)


COLS = ["day", "symbol", "form", "start", "candles", "lo", "hi", "height_pct", "status", "brk_time", "strong", "end_bp_dip", "end_bp_sq", "end_sp_dip", "end_sp_sq", "vol_ratio",
        "ever_bp_dip", "ever_bp_sq", "ever_sp_dip", "ever_sp_sq", "res", "res_r", "res_near", "sup", "sup_r", "sup_near", "entry", "sl", "t1_hit", "t2_hit", "sl_hit", "best_r", "worst_r", "close_r", "seen", "updated"]


def _rows():
    return sorted(_load().values(), key=lambda r: (r.get("day", ""), r.get("form", ""), r.get("symbol", "")), reverse=True)


def _csv():
    from flask import Response
    df = pd.DataFrame([{c: r.get(c) for c in COLS} for r in _rows()], columns=COLS)
    return Response(df.to_csv(index=False), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=box_watch_%s.csv" % _now().strftime("%d-%m-%Y")})


def summary(rows):
    """For the pressure groups: how many boxes, how they ended, and the paper result of the trade in the pressure direction. Judged on the last candle inside the box."""
    groups = [("BUY pressure (dip or squeeze)", lambda r: r.get("end_bp_dip") or r.get("end_bp_sq"), "UP"),
              ("  BUY dip: dips, closes high, more volume", lambda r: r.get("end_bp_dip"), "UP"),
              ("  BUY squeeze near the box top", lambda r: r.get("end_bp_sq"), "UP"),
              ("SELL pressure (spike or squeeze)", lambda r: r.get("end_sp_dip") or r.get("end_sp_sq"), "DOWN"),
              ("  SELL spike: spikes, closes low, more volume", lambda r: r.get("end_sp_dip"), "DOWN"),
              ("  SELL squeeze near the box bottom", lambda r: r.get("end_sp_sq"), "DOWN"),
              ("No pressure sign (all boxes)", lambda r: not (r.get("end_bp_dip") or r.get("end_bp_sq") or r.get("end_sp_dip") or r.get("end_sp_sq")), None)]
    out = []
    for name, f, dr in groups:
        g = [r for r in rows if f(r)]
        ended = [r for r in g if r.get("status") in ("UP", "DOWN", "EXPIRED")]
        up = sum(1 for r in ended if r["status"] == "UP")
        dn = sum(1 for r in ended if r["status"] == "DOWN")
        ex = sum(1 for r in ended if r["status"] == "EXPIRED")
        same = [r for r in ended if dr and r["status"] == dr]
        t1 = sum(1 for r in same if r.get("t1_hit"))
        sl = sum(1 for r in same if r.get("sl_hit"))
        clr = [r["close_r"] for r in same if r.get("close_r") is not None]
        out.append({"name": name, "boxes": len(g), "inside": len(g) - len(ended), "up": up, "down": dn, "expired": ex, "same": len(same), "t1": t1, "sl": sl,
                    "avg_close_r": (round(sum(clr) / len(clr), 2) if clr else None)})
    return out


def page_html():
    import html as _h
    try:
        rows = _rows()
        today = _now().strftime("%Y-%m-%d")
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin-bottom:22px}th,td{border:1px solid #2a3140;padding:5px 7px;"
               "font-size:13px;text-align:right}th{background:#1b2230}td:first-child,td:nth-child(2){text-align:left}.m{color:#aab;font-size:13px;margin:6px 0 12px;max-width:1100px}a{color:#6cb6ff}"
               ".b{color:#5fd38d}.s{color:#ff7b7b}.w{color:#f0b429}</style>")
        head = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="60"><title>Box watch</title>'
                + css + "</head><body>")
        rule = ("RECORD ONLY - no order, no alert, not connected to any bridge. Watch list = every stock that came in any alert today. For each one it finds consolidation boxes (the STRONG BUY box rule) "
                "and records the BUY / SELL pressure inside the box (candles that dip but close high or spike but close low on more volume, or a squeeze near the box top / bottom), then how the box ended "
                "and what a paper trade (entry at the box edge that broke, SL at the other edge, T1 / T2 = 1R / 2R) would have done. Resistance / support = the nearest earlier level beyond the box edge. "
                "Judge the groups below only after some weeks of data.")
        links = ('<div class="m"><a href="/box_watch.csv" target="_blank" rel="noopener">download CSV</a> &middot; <a href="/alerts" target="_blank" rel="noopener">alerts</a> &middot; last look: %s</div>' % _h.escape(_st["last"]))
        sm = summary(rows)

        def cell(x):
            return "-" if x is None else x
        srows = "".join("<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%d</td><td>%s</td></tr>"
                        % (_h.escape(g["name"]).replace("  ", "&nbsp;&nbsp;"), g["boxes"], g["inside"], g["up"], g["down"], g["expired"], g["same"], g["t1"], g["sl"], cell(g["avg_close_r"])) for g in sm)
        stbl = ("<h3>Groups (pressure on the last candle inside the box)</h3><table><tr><th>Group</th><th>Boxes</th><th>Still inside</th><th>Broke UP</th><th>Broke DOWN</th><th>Expired</th>"
                "<th>Broke in the pressure direction</th><th>of them T1 reached</th><th>of them SL hit</th><th>avg result at close (R)</th></tr>%s</table>" % srows)

        def flags(r, p):
            f = []
            if r.get("end_%s_dip" % p):
                f.append("dip" if p == "bp" else "spike")
            if r.get("end_%s_sq" % p):
                f.append("squeeze")
            return ", ".join(f) or "-"
        body = ""
        for r in rows[:400]:
            cls = "b" if r.get("status") == "UP" else ("s" if r.get("status") == "DOWN" else "w")
            res = "-"
            if r.get("t1_hit") is not None:
                res = "SL" if r.get("sl_hit") else ("T2" if r.get("t2_hit") else ("T1" if r.get("t1_hit") else "open"))
            body += ("<tr><td>%s %s</td><td><b>%s</b></td><td>%s</td><td>%s-%s</td><td>%s%%</td><td>%s</td><td class='%s'>%s %s</td><td class='b'>%s</td><td class='s'>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                     % (r.get("day", ""), r.get("form", ""), _h.escape(r.get("symbol", "")), r.get("candles", ""), r.get("lo", ""), r.get("hi", ""), r.get("height_pct", ""), cell(r.get("vol_ratio")),
                        cls, r.get("status", ""), r.get("brk_time", ""), flags(r, "bp"), flags(r, "sp"),
                        ("%s (%sR)%s" % (r["res"], r["res_r"], " NEAR" if r.get("res_near") else "")) if r.get("res") else "-",
                        ("%s (%sR)%s" % (r["sup"], r["sup_r"], " NEAR" if r.get("sup_near") else "")) if r.get("sup") else "-",
                        res, cell(r.get("close_r"))))
        tbl = ("<h3>Boxes (newest first)</h3><table><tr><th>Box found</th><th>Symbol</th><th>Candles</th><th>Low-High</th><th>Height</th><th>Volume of pressure candles / box</th><th>Status</th>"
               "<th>BUY pressure</th><th>SELL pressure</th><th>Resistance</th><th>Support</th><th>Paper result</th><th>Result at close (R)</th></tr>%s</table>" % body) if body else "<p>No box recorded yet.</p>"
        return head + "<h2>BOX WATCH (5-minute) - record only</h2><div class='m'>%s</div>%s%s%s</body></html>" % (rule, links, stbl, tbl)
    except Exception as e:
        return "<p>Box watch page error: %s</p>" % _h.escape(str(e))
