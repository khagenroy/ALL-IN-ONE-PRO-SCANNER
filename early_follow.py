"""
EARLY SWING FOLLOW LIST  (page: /early_follow    CSV: /early_follow.csv)                                                     ADDED 24 Nov 2026 (named by Khagen)

WHY   The swing scan sees a 30m / 60m signal only AFTER the candle closes, then needs 1-3 minutes to scan ~800 stocks, and it sees the break of the signal candle's high only at the NEXT
      scan (30 minutes later). Result: the confirmed swing signal reached the bridge 15-30 minutes late. The EARLY SWING ALERT (swing_page.early_swing) already knows which few stocks
      are spurting inside the forming candle. This module follows ONLY those stocks, at a fast pace, and buys only AFTER the confirmation.

FLOW  1. EARLY SWING ALERT fires for a stock (BUY side)  ->  the stock goes on today's FOLLOW LIST, status FORMING.
      2. When that 30m / 60m candle has CLOSED (+10 s) the watcher downloads the stock once and runs the SAME swing rules (swing_page.detect + RS cross) on the closed candle.
           rules NOT met  -> NOT CONFIRMED (final).        rules met -> CONFIRMED. A rejection candle (closed more than 25% below its own high) -> SKIPPED, same as the swing page.
      3. CONFIRMED = WAITING for the break: ENTRY = ABOVE the HIGH of the signal candle (a stop entry), SL = as the swing page, T1 / T2 / T6 = 1R / 2R / 6R.
         The break is looked for on closed 5-MINUTE candles after the signal candle (the swing page waits for the next 30m / 60m scan, up to 60 minutes later).
           SL touched before the entry broke -> SKIPPED.   Not broken within 3 candles of its own timeframe -> EXPIRED.
           Break candle closed more than 0.25 R beyond the entry (gapped past) -> SKIPPED.   Break older than 15 minutes -> SKIPPED (a late watcher never replays an old break).
           No order before 09:20 or after 15:15.
      4. Break found -> status saved FIRST (a restart can never send it twice), then 1 SHARE, DELIVERY (CNC), is sent to the bridge route /swing_buy (the same route and payload the swing page
         uses: LIMIT within 0.3% of the price, SL / T2 on the swing tracker). SENT. One order per stock per day from this list.
      The swing page's own (slower) order for the same candle is skipped when this list has already sent it (swing_page._swing_trade asks already_sent()), so a signal is never bought twice.

BUY side only for now (the swing indicator and the swing scan have no sell signal). Needs no settings. The bridge's scanner auto-trade switch (and DRY_RUN_NSE) decide whether the order is real.
Only ONE worker process runs the watcher (a file lock); every error is caught and logged.
"""
import os
import csv
import json
import html
import time
import logging
import threading
import contextlib
from datetime import datetime, timezone, timedelta
from io import StringIO
try:
    import fcntl
except Exception:                      # not on Linux: no cross-process lock (a single process is assumed)
    fcntl = None

import numpy as np
import pandas as pd

import swing_page as sw

log = logging.getLogger("early_follow")
IST = timezone(timedelta(hours=5, minutes=30))

ON = True
POLL = 20                              # seconds between looks
GRACE = 10                             # seconds after the candle closes before the first look
DATA_WAIT = 90                         # seconds the watcher waits for the last 15-minute bar of the candle to show up in Dhan's data
GIVE_UP_MIN = 8                        # minutes after the close without the candle in the data = NOT CONFIRMED
BREAK_WAIT = sw.SWING_TRIGGER_WAIT     # candles of its own timeframe the break may take (3, like the swing page)
FRESH_MIN = 15                         # the break candle must have closed this recently
GAP_TOL_R = 0.25                       # a break candle closing more than this many R beyond the entry = gapped past
FIRST, LAST = (9, 20), (15, 15)        # no order before / after
CLOSE_ZONE_PCT = sw.CLOSE_ZONE_PCT     # signal candle must have closed within 25% of its high
MAX_CANDLE_PCT = 5.0                   # 24 Nov: a signal candle whose range (high - low) is more than this % of its low = already run too far = SKIPPED
MAX_PER_DAY = 80
KEEP_DAYS = 40
GROUP = {10: 2, 30: 2, 60: 4}          # base candles per candle (same as swing_page.early_swing; 10m = two 5-minute candles)
BASE = {10: 5, 30: 15, 60: 15}         # minutes of the downloaded base candles
HIST5 = 10                             # calendar days of 5-minute candles for the 10m rules (about 100+ ten-minute candles are needed)
WAIT5 = {10: 1}                        # 5-minute candles the break may take: the 10m candle gets ONE confirmation candle (so 10 + 5 = 15 minutes); 30m / 60m: 3 candles of their own size
INTRADAY_TF = 10                       # these are bought INTRADAY through the normal scanner route (same as the plan page); 30m / 60m are delivery swing trades

PATH = os.path.join(sw.RESULTS_DIR, "early_follow.json")
_tlock = threading.RLock()
_tried = {}                            # item id -> time of the last download attempt
_b5 = {}                               # item id -> the 5-minute boundary already looked at
_started = False
_leader_fh = None

FINAL = ("SENT", "SKIPPED", "EXPIRED", "NOT CONFIRMED")


def _now():
    return datetime.now(IST)


# ---------------------------------------------------------------------------------------------------------- storage (one file, a day -> items, a file lock across worker processes)
@contextlib.contextmanager
def _flock():
    fh = None
    try:
        os.makedirs(sw.RESULTS_DIR, exist_ok=True)
        fh = open(PATH + ".lock", "w")
        if fcntl:
            fcntl.flock(fh, fcntl.LOCK_EX)
    except Exception:
        pass
    try:
        yield
    finally:
        try:
            if fh:
                if fcntl:
                    fcntl.flock(fh, fcntl.LOCK_UN)
                fh.close()
        except Exception:
            pass


def _read():
    try:
        with open(PATH) as f:
            a = json.load(f)
        return a if isinstance(a, dict) else {}
    except Exception:
        return {}


def _write(a):
    try:
        for k in sorted(a)[:-KEEP_DAYS]:
            a.pop(k, None)
        os.makedirs(sw.RESULTS_DIR, exist_ok=True)
        with open(PATH + ".tmp", "w") as f:
            json.dump(a, f)
        os.replace(PATH + ".tmp", PATH)
    except Exception as e:
        log.warning("early follow: could not save: %s", e)


@contextlib.contextmanager
def _locked():
    """Yields the whole store (day -> items) under the thread + file lock and saves it afterwards."""
    with _tlock, _flock():
        a = _read()
        yield a
        _write(a)


def _find(a, day, iid):
    return next((x for x in a.get(day, []) if x["id"] == iid), None)


def already_sent(symbol, tf, cs):
    """True when this list has already sent (or is sending) the order of that stock / timeframe / signal candle. Used by swing_page._swing_trade to skip its own, slower, order."""
    try:
        for it in _read().get(str(cs)[:10], []):
            if it["symbol"] == symbol and int(it["tf"]) == int(tf) and it["cs"] == cs and it["status"] in ("TRIGGERED", "SENT"):
                return True
    except Exception:
        pass
    return False


def sent_symbols(day):
    return {it["symbol"] for it in _read().get(day, []) if it["status"] in ("TRIGGERED", "SENT")}


# ---------------------------------------------------------------------------------------------------------- 1. the list is filled by the early swing alert
def add(hits, sid_map, now=None):
    """hits = the early swing hits of swing_page.early_swing; sid_map = {symbol: security id}. Only BUY hits are followed. Returns the number of NEW stocks listed. Never raises."""
    try:
        if not ON or not hits:
            return 0
        now = now or _now()
        day = now.strftime("%Y-%m-%d")
        added = 0
        with _locked() as a:
            items = a.setdefault(day, [])
            for h in hits:
                if h.get("kind", "buy") != "buy" or int(h.get("tf", 0)) not in GROUP:
                    continue
                sym, tf = h["symbol"], int(h["tf"])
                sid = (sid_map or {}).get(sym)
                if not sid:
                    continue
                cs = "%s %s" % (day, h["candle"])
                iid = "%s|%d|%s" % (sym, tf, cs)
                old = _find(a, day, iid)
                if old:
                    if h["signal"] not in old["early_signal"]:
                        old["early_signal"] += " + " + h["signal"]
                    continue
                if len(items) >= MAX_PER_DAY:
                    continue
                items.append({"id": iid, "symbol": sym, "sid": str(sid), "tf": tf, "cs": cs, "early_signal": h["signal"], "early_px": round(float(h["price"]), 2),
                              "early_sl": round(float(h["sl"]), 2), "mult": round(float(h.get("mult") or 0), 1), "added": now.strftime("%H:%M:%S"), "status": "FORMING",
                              "reason": "waiting for the %s candle to close" % h["candle"], "entry": None, "sl": None, "t1": None, "t2": None, "t6": None, "sec": "", "signal": "",
                              "cpos": None, "trig": "", "sent_price": None, "fwd": "", "updated": now.strftime("%H:%M:%S")})
                added += 1
        if added:
            log.info("early follow: %d stock(s) added to today's list", added)
        return added
    except Exception as e:
        log.warning("early follow: add failed: %s", e)
        return 0


def add_spurt(stocks, now=None):
    """stocks = [(symbol, security id)] flagged by the early VOLUME spurt (spurt10_live._early_once, the 10-minute candle still forming). Each goes on the list as a 10m item (intraday).
    The rules are checked only after the 10m candle closes. Returns the number of NEW items. Never raises."""
    try:
        if not ON or not stocks:
            return 0
        now = now or _now()
        mins = now.hour * 60 + now.minute
        if now.weekday() >= 5 or mins < 9 * 60 + 15 or mins > LAST[0] * 60 + LAST[1] - 15:
            return 0                                                          # the 10m candle + the 5-minute confirmation candle must close by 15:15
        k = (mins - (9 * 60 + 15)) // 10
        st = 9 * 60 + 15 + k * 10
        day = now.strftime("%Y-%m-%d")
        cs = "%s %02d:%02d" % (day, st // 60, st % 60)
        added = 0
        with _locked() as a:
            items = a.setdefault(day, [])
            for sym, sid in stocks:
                iid = "%s|10|%s" % (sym, cs)
                if _find(a, day, iid) or len(items) >= MAX_PER_DAY or not sid:
                    continue
                items.append({"id": iid, "symbol": sym, "sid": str(sid), "tf": 10, "cs": cs, "early_signal": "10m volume spurt", "early_px": 0.0, "early_sl": 0.0, "mult": 0.0,
                              "added": now.strftime("%H:%M:%S"), "status": "FORMING", "reason": "waiting for the %s 10m candle to close" % cs[11:], "entry": None, "sl": None, "t1": None,
                              "t2": None, "t6": None, "sec": "", "signal": "", "cpos": None, "trig": "", "sent_price": None, "fwd": "", "updated": now.strftime("%H:%M:%S")})
                added += 1
        if added:
            log.info("early follow: %d 10m stock(s) added", added)
        return added
    except Exception as e:
        log.warning("early follow: add_spurt failed: %s", e)
        return 0


# ---------------------------------------------------------------------------------------------------------- data
def _fetch15(sid, tf=30):
    import live_scanner as ls
    if int(tf) == 10:
        return ls.fetch_intraday_history(sid, "NSE_EQ", 5, HIST5)
    return ls.fetch_intraday_history(sid, "NSE_EQ", 15, sw.HIST_DAYS[60])


def _fetch5(sid):
    import live_scanner as ls
    return ls.fetch_intraday_history(sid, "NSE_EQ", 5, 1)


def _candle_end(it):
    start = datetime.strptime(it["cs"], "%Y-%m-%d %H:%M")
    return start, min(start + timedelta(minutes=int(it["tf"])), start.replace(hour=15, minute=30))


def _set(day, iid, expect, **kw):
    """Changes an item only when it still has one of the expected statuses (another worker may have moved it). Returns the item or None."""
    with _locked() as a:
        it = _find(a, day, iid)
        if it is None or it["status"] not in expect:
            return None
        it.update(kw)
        it["updated"] = _now().strftime("%H:%M:%S")
        return dict(it)


# ---------------------------------------------------------------------------------------------------------- 2. the closed candle: are the swing rules met?
def confirm(it, now, fetch15=None):
    """Returns (state, info). state: 'PENDING' (look again), 'NO' (rules not met / no data: info = reason), 'OK' (info = dict(entry, sl, sec, signal, cpos, names))."""
    import live_scanner as ls
    fetch15 = fetch15 or (lambda sid: _fetch15(sid, tf))
    tf = int(it["tf"])
    start, end = _candle_end(it)
    nowv = now.replace(tzinfo=None)
    age = (nowv - end).total_seconds()
    if age < GRACE:
        return "PENDING", ""
    d15 = fetch15(it["sid"])
    if d15 is None or len(d15) == 0:
        return ("NO", "no data from Dhan for this stock") if age > GIVE_UP_MIN * 60 else ("PENDING", "")
    idx = pd.DatetimeIndex(d15.index) + pd.Timedelta(minutes=330)
    have = int(((idx >= start) & (idx < end)).sum())
    expected = int((end - start).total_seconds() // (BASE[tf] * 60))
    if have < expected and age < DATA_WAIT:
        return "PENDING", ""                                                  # the last 15-minute bar of the candle is not in the data yet
    if have == 0:
        return ("NO", "the candle is not in Dhan's data") if age > GIVE_UP_MIN * 60 else ("PENDING", "")
    d = ls.build_merged_bars(d15, GROUP[tf])
    now_utc = pd.Timestamp(nowv - timedelta(minutes=330))
    dc = ls.drop_forming_bars(d, tf, now_utc)
    st_utc = pd.Timestamp(start - timedelta(minutes=330))
    if st_utc not in dc.index:
        return ("NO", "the closed candle is not in the data") if age > GIVE_UP_MIN * 60 else ("PENDING", "")
    pos = dc.index.get_loc(st_utc)
    du = dc.iloc[:pos + 1]
    n = len(du)
    if n < sw.MIN_BARS:
        return "NO", "not enough candles (%d) for the swing rules" % n
    win = np.zeros(n, dtype=bool)
    win[n - 1] = True                                                         # only the signal candle itself
    found = [(r[1], r[2], r[4], r[5]) for r in sw.detect(du, win) if r[0] == n - 1]          # (section, name, sl, volume x)
    try:
        if sw.RS_ON and (sw._NIF["t"] or sw._nifty_ensure(ls)) and (tf != 10 or _nifty10(ls)):
            ist = [t + pd.Timedelta(minutes=330) for t in du.index]
            for i, entry, sl, mult, txt in sw.rs_cross_signals(du, ist, tf):
                if i == n - 1:
                    found.append(("C", "RS CROSS + SPURT", sl, mult))
    except Exception as e:
        log.warning("early follow: RS cross check failed for %s: %s", it["symbol"], e)
    if not found:
        return "NO", "the candle closed WITHOUT the swing rules being met (the early alert said: %s)" % it["early_signal"]
    hi, lo, cl = float(du["high"].iloc[-1]), float(du["low"].iloc[-1]), float(du["close"].iloc[-1])
    sl = min(float(f[2]) for f in found)
    cpos = round((hi - cl) / (hi - lo) * 100.0, 1) if hi > lo else None
    rng = round((hi - lo) / lo * 100.0, 2) if lo > 0 else 0.0
    return "OK", {"rng": rng, "entry": round(hi, 2), "sl": round(sl, 2), "sec": found[0][0], "signal": found[0][1], "cpos": cpos, "names": " + ".join(sorted({f[1] for f in found}))}


def _nifty10(ls):
    """NIFTY 10-minute candles (two 5-minute candles each) as {candle end (IST) -> close} in swing_page._NIF["map10"], refreshed every 10 minutes: the RS vs NIFTY cross on the 10m candle.
    True when available (no NIFTY data = no RS cross on 10m, nothing else changes)."""
    try:
        if sw._NIF.get("map10") and time.time() - sw._NIF.get("map10_at", 0) < 600:
            return True
        now = datetime.now()
        payload = {"securityId": "13", "exchangeSegment": "IDX_I", "instrument": "INDEX", "interval": 5,
                   "fromDate": (now - timedelta(days=HIST5)).strftime("%Y-%m-%d"), "toDate": now.strftime("%Y-%m-%d")}
        df = ls._parse_intraday(ls._dhan_post("charts/intraday", payload, "NIFTY (interval=5)").json())
        if df is None or not len(df):
            return False
        d10 = ls.build_merged_bars(df, 2)
        sw._NIF["map10"] = {(t + pd.Timedelta(minutes=330 + 10)).to_pydatetime().replace(tzinfo=None): float(c) for t, c in zip(d10.index, d10["close"])}
        sw._NIF["map10_at"] = time.time()
        return True
    except Exception as e:
        log.warning("early follow: NIFTY 10m candles not available: %s", e)
        return bool(sw._NIF.get("map10"))


def _stage1(it, now, fetch15):
    day, iid = it["cs"][:10], it["id"]
    t0 = _tried.get(iid)
    if t0 is not None and (now - t0).total_seconds() < 30:
        return 0
    _start, end = _candle_end(it)
    if now.replace(tzinfo=None) < end + timedelta(seconds=GRACE):
        return 0
    _tried[iid] = now
    state, info = confirm(it, now, fetch15)
    if state == "PENDING":
        return 0
    if state == "NO":
        return 1 if _set(day, iid, ("FORMING",), status="NOT CONFIRMED", reason=info) else 0
    if not (info["entry"] > info["sl"] > 0):
        return 1 if _set(day, iid, ("FORMING",), status="SKIPPED", reason="entry / SL not usable (entry %s, SL %s)" % (info["entry"], info["sl"])) else 0
    if info["rng"] > MAX_CANDLE_PCT:
        return 1 if _set(day, iid, ("FORMING",), status="SKIPPED", entry=info["entry"], sl=info["sl"], signal=info["names"],
                         reason="the signal candle is too big: %.1f%% from low to high (limit %.1f%%)" % (info["rng"], MAX_CANDLE_PCT)) else 0
    if info["cpos"] is not None and info["cpos"] > CLOSE_ZONE_PCT:
        return 1 if _set(day, iid, ("FORMING",), status="SKIPPED", entry=info["entry"], sl=info["sl"], cpos=info["cpos"], signal=info["names"],
                         reason="rejection: the signal candle closed %.0f%% below its high (limit %.0f%%)" % (info["cpos"], CLOSE_ZONE_PCT)) else 0
    t1, t2, t6 = sw._levels(info["entry"], info["sl"])
    return 1 if _set(day, iid, ("FORMING",), status="WAITING", entry=info["entry"], sl=info["sl"], t1=round(t1, 2), t2=round(t2, 2), t6=round(t6, 2), sec=info["sec"], signal=info["signal"],
                     cpos=info["cpos"], reason="CONFIRMED (%s) - waiting for a 5-minute candle to break %s" % (info["names"], sw._f(info["entry"]))) else 0


# ---------------------------------------------------------------------------------------------------------- 3. the break of the signal candle's high, on 5-minute candles
def _bars5(sid, now, fetch5):
    import live_scanner as ls
    df = fetch5(sid)
    if df is None or len(df) == 0:
        return None
    df = ls.drop_forming_bars(df, 5, pd.Timestamp(now.replace(tzinfo=None) - timedelta(minutes=330)))
    out = []
    for ts, row in df.iterrows():
        t = (pd.Timestamp(ts) + pd.Timedelta(hours=5, minutes=30)).to_pydatetime().replace(tzinfo=None)
        out.append((t, float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"])))
    return out


def _swing_page_already_sent(it):
    try:
        with sw._lock:
            return any(r.get("symbol") == it["symbol"] and int(r.get("tf", 0)) == int(it["tf"]) and r.get("cs") == it["cs"]
                       and str(r.get("fwd") or "").startswith(("sending", "sent")) for r in sw._load())
    except Exception:
        return False


def _stage2(it, now, fetch5, send_fn):
    import signals_page as spg
    day, iid = it["cs"][:10], it["id"]
    nowv = now.replace(tzinfo=None)
    if (now.hour, now.minute) > LAST:
        return 1 if _set(day, iid, ("WAITING",), status="EXPIRED", reason="no order after %02d:%02d" % LAST) else 0
    b = nowv.replace(minute=nowv.minute - nowv.minute % 5, second=0, microsecond=0)
    t0 = _tried.get(iid)
    if _b5.get(iid) == b or nowv < b + timedelta(seconds=8) or (t0 is not None and (now - t0).total_seconds() < 30):
        return 0
    _tried[iid] = now
    bars = _bars5(it["sid"], now, fetch5)
    if bars is None:
        return 0
    _b5[iid] = b
    _start, end = _candle_end(it)
    after = [(t.strftime("%Y-%m-%d %H:%M"), o, h, l, c) for t, o, h, l, c in bars if t >= end]
    if not after:
        return 0
    mw = WAIT5.get(int(it["tf"])) or BREAK_WAIT * int(it["tf"]) // 5
    res = spg.follow("BUY", it["entry"], it["sl"], after, False, trigger=True, max_wait=mw)
    if res is None:
        return 0
    if res["exit"] == "NO TRIGGER":
        return 1 if _set(day, iid, ("WAITING",), status="SKIPPED", reason="SL %s touched before the entry %s broke - dead" % (sw._f(it["sl"]), sw._f(it["entry"]))) else 0
    if res["exit"] == "NOT TRIGGERED":
        return 1 if _set(day, iid, ("WAITING",), status="EXPIRED", reason=("the 5-minute confirmation candle did not break %s" % sw._f(it["entry"])) if mw == 1 else ("the entry %s did not break within %d candles" % (sw._f(it["entry"]), BREAK_WAIT))) else 0
    if not res.get("trig"):
        return 0                                                                # still waiting
    brk = next((x for x in after if x[0] == res["trig"]), None)
    r = it["entry"] - it["sl"]
    close_at = datetime.strptime(res["trig"], "%Y-%m-%d %H:%M") + timedelta(minutes=5)
    age = (nowv - close_at).total_seconds() / 60.0
    c = brk[4] if brk else it["entry"]
    if c < it["entry"]:
        return 1 if _set(day, iid, ("WAITING",), status="SKIPPED", trig=res["trig"], reason="candle %s touched the entry %s but closed back below it (%s) - not a break" % (res["trig"][11:], sw._f(it["entry"]), sw._f(c))) else 0
    if r > 0 and (c - it["entry"]) > GAP_TOL_R * r:
        return 1 if _set(day, iid, ("WAITING",), status="SKIPPED", trig=res["trig"], reason="gapped past the entry: the break candle %s closed %.2f R beyond it (limit %.2f R)" % (res["trig"][11:], (c - it["entry"]) / r, GAP_TOL_R)) else 0
    if res["exit"] != "OPEN" or (res.get("reached") or 0) > 0:
        return 1 if _set(day, iid, ("WAITING",), status="SKIPPED", trig=res["trig"], reason="the entry broke at %s but the trade has already moved on (%s) - too late" % (res["trig"][11:], res["exit"])) else 0
    if age > FRESH_MIN:
        return 1 if _set(day, iid, ("WAITING",), status="SKIPPED", trig=res["trig"], reason="the break at %s is too old (%.0f min) - not sent" % (res["trig"][11:], age)) else 0
    if brk and brk[2] > brk[3]:                                               # 24 Nov: no rejection from the upper side on the break candle either (a small upper wick is fine)
        cp = (brk[2] - brk[4]) / (brk[2] - brk[3]) * 100.0
        if round(cp, 1) > CLOSE_ZONE_PCT:
            return 1 if _set(day, iid, ("WAITING",), status="SKIPPED", trig=res["trig"], reason="rejection: the break candle %s closed %.0f%% below its high (limit %.0f%%)" % (res["trig"][11:], cp, CLOSE_ZONE_PCT)) else 0
    if (now.hour, now.minute) < FIRST:
        return 0
    price = round(max(c, it["entry"]), 2)
    # claim: the status is saved BEFORE the send, by one process only (a restart or a second worker can never send it twice)
    with _locked() as a:
        cur = _find(a, day, iid)
        if cur is None or cur["status"] != "WAITING":
            return 0
        if any(x["symbol"] == it["symbol"] and x["id"] != iid and x["status"] in ("TRIGGERED", "SENT") for x in a.get(day, [])):
            cur.update(status="SKIPPED", trig=res["trig"], reason="an order for this stock was already sent today from this list", updated=now.strftime("%H:%M:%S"))
            return 1
        if _swing_page_already_sent(cur):
            cur.update(status="SKIPPED", trig=res["trig"], reason="the swing page has already sent the order for this candle", updated=now.strftime("%H:%M:%S"))
            return 1
        cur.update(status="TRIGGERED", trig=res["trig"], sent_price=price, reason="entry %s broke on the %s candle" % (sw._f(it["entry"]), res["trig"][11:]), updated=now.strftime("%H:%M:%S"))
        send_it = dict(cur)
    ans = (send_fn or _send)(send_it)
    _set(day, iid, ("TRIGGERED",), status="SENT", fwd=ans)
    _notify(send_it, ans)
    return 1


# ---------------------------------------------------------------------------------------------------------- sending (same route and payload as swing_page._swing_trade)
def _bridge_url():
    try:
        import scanner_trade
        base = scanner_trade.BRIDGE_URL
    except Exception:
        import plan_page
        base = plan_page.BRIDGE_URL
    return base.replace("/webhook/", "/swing_buy/")


def _plan_url():
    import plan_page
    return plan_page.BRIDGE_URL


def _send(it):
    import requests
    if int(it["tf"]) == INTRADAY_TF:                                          # INTRADAY: the same webhook and payload the plan page uses (planned trade, intraday product); 1 share while testing
        pay = {"type": "SPURT_CHOCH_BUY", "symbol": it["symbol"], "side": "buy", "price": it["sent_price"], "sl": float(it["sl"]), "qty": 1, "fixed_lot": "true", "source": "scanner",
               "tf": int(it["tf"]), "planned": "true"}
        url, payload = _plan_url(), pay
    else:
        url, payload = None, None
    if payload is None:
        payload = _swing_payload(it)
        url = _bridge_url()
    last = ""
    for _n in range(3):
        try:
            x = requests.post(url, json=payload, timeout=20)
            last = "HTTP %s %s" % (x.status_code, (x.text or "")[:80])
            if x.status_code < 500:
                break
        except Exception as e:
            last = "error: %s" % e
        time.sleep(5)
    log.info("early follow order %s %dm -> %s", it["symbol"], int(it["tf"]), last)
    return last


def _swing_payload(it):
    payload = {"symbol": it["symbol"], "side": "buy", "price": it["sent_price"], "sl": it["sl"], "t1": it.get("t1"), "t2": it.get("t2"), "qty": 1, "tf": int(it["tf"]),
               "signal": "%s %s" % (it.get("sec") or "A", it.get("signal") or "EARLY"), "source": "scanner"}
    return {k: v for k, v in payload.items() if v is not None}


def _notify(it, ans):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        return

    def _go():
        try:
            import requests
            body = ("%s  %dm  confirmed %s\nBuy 1 share (%s) near Rs %s | SL %s | T2 %s\nBridge: %s" % (it["symbol"], int(it["tf"]), it.get("signal") or "", "intraday" if int(it["tf"]) == INTRADAY_TF else "delivery", sw._f(it.get("sent_price")),
                                                                                                    sw._f(it.get("sl")), sw._f(it.get("t2")), ans)).encode("utf-8")
            requests.post("https://ntfy.sh/" + topic, data=body, timeout=8, headers={"Title": "EARLY FOLLOW - buy order sent", "Priority": "high", "Tags": "rocket"})
        except Exception:
            pass
    threading.Thread(target=_go, daemon=True, name="early-ntfy").start()


# ---------------------------------------------------------------------------------------------------------- the watcher
def tick(now=None, fetch15=None, fetch5=None, send_fn=None):
    """One look at today's open items. Returns the number of items changed. Injectable fetchers / sender / time for tests."""
    now = now or _now()
    if not ON or now.weekday() >= 5:
        return 0
    day = now.strftime("%Y-%m-%d")
    items = [it for it in _read().get(day, []) if it["status"] in ("FORMING", "WAITING")]
    changed = 0
    for it in items:
        try:
            if it["status"] == "FORMING":
                changed += _stage1(it, now, fetch15)
            else:
                changed += _stage2(it, now, fetch5 or _fetch5, send_fn)
        except Exception as e:
            log.warning("early follow: %s failed: %s", it.get("symbol"), e)
    return changed


def _become_leader():
    """Only one worker process runs the watcher: the one that gets the file lock (kept for the life of the process)."""
    global _leader_fh
    if _leader_fh is not None or fcntl is None:
        return True
    try:
        os.makedirs(sw.RESULTS_DIR, exist_ok=True)
        fh = open(PATH + ".leader", "w")
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        _leader_fh = fh
        return True
    except Exception:
        return False


def _loop():
    while True:
        try:
            if _become_leader():
                tick()
        except Exception as e:
            log.warning("early follow loop: %s", e)
        time.sleep(POLL)


# ---------------------------------------------------------------------------------------------------------- CSV / page
COLS = ["date", "candle", "tf", "symbol", "early_signal", "early_price", "early_sl", "status", "reason", "confirmed_signal", "entry", "sl", "t1", "t2", "break_candle", "order_price", "bridge", "added", "updated"]


def _csv_row(day, it):
    vals = [day, it["cs"][11:], it["tf"], it["symbol"], it["early_signal"], it["early_px"], it["early_sl"], it["status"], it["reason"], it.get("signal"), it.get("entry"), it.get("sl"),
            it.get("t1"), it.get("t2"), (it.get("trig") or "")[11:], it.get("sent_price"), it.get("fwd"), it["added"], it["updated"]]
    return ["" if v is None else v for v in vals]


def csv_text(day=None):
    a = _read()
    out = StringIO()
    w = csv.writer(out)
    w.writerow(COLS)
    for d in ([day] if day else sorted(a)):
        for it in a.get(d, []):
            w.writerow(_csv_row(d, it))
    return out.getvalue()


_CSS = ("<style>body{background:#0f1419;color:#e6edf3;font-family:Arial,sans-serif;margin:18px}table{border-collapse:collapse;width:100%}th,td{padding:7px 10px;border-bottom:1px solid #243040;"
        "text-align:left;font-size:14px;vertical-align:top}th{color:#9fb0c0}a{color:#8ab4f8}</style>")
_COL = {"FORMING": "#ffd54f", "WAITING": "#8ab4f8", "TRIGGERED": "#8ab4f8", "SENT": "#7be08a", "SKIPPED": "#ff7070", "EXPIRED": "#9fb0c0", "NOT CONFIRMED": "#9fb0c0"}


def page_html(day=None):
    a = _read()
    days = sorted(a, reverse=True)
    show = day if day in a else (days[0] if days else _now().strftime("%Y-%m-%d"))
    items = list(reversed(a.get(show, [])))
    body = []
    for it in items:
        tv = "https://www.tradingview.com/chart/?symbol=NSE%3A" + html.escape(it["symbol"]) + "&interval=15"
        lv = "Entry %s<br><span style='color:#ff7070'>SL %s</span><br><span style='color:#7be08a'>T1 %s / T2 %s</span>" % (sw._f(it.get("entry")), sw._f(it.get("sl")), sw._f(it.get("t1")), sw._f(it.get("t2"))) if it.get("entry") else "-"
        body.append("<tr><td>%s</td><td><b><a href='%s' target='_blank' rel='noopener'>%s</a></b></td><td>%dm%s</td><td>%s</td><td>%s<br><span style='color:#9fb0c0'>%s</span></td>"
                    "<td style='color:%s;font-weight:700'>%s</td><td>%s</td><td>%s</td><td style='color:#9fb0c0'>%s</td></tr>" % (
                        html.escape(it["cs"][11:]), tv, html.escape(sw._sym_label(it["symbol"])), it["tf"], "<br><small>intraday</small>" if int(it["tf"]) == INTRADAY_TF else "", html.escape(it["added"]), html.escape(it["early_signal"]),
                        ("Rs %s, %.1fx" % (sw._f(it["early_px"]), it["mult"])) if it.get("mult") else "", _COL.get(it["status"], "#fff"), html.escape(it["status"]), lv,
                        html.escape(it["reason"] + ((" - bridge: " + it["fwd"]) if it.get("fwd") else "")), html.escape(it["updated"])))
    nav = " &middot; ".join("<a href='/early_follow?date=%s'>%s</a>" % (d, d[5:]) for d in days[:20]) or "-"
    dl = " &middot; ".join("<a href='/early_follow.csv?date=%s' target='_blank' rel='noopener'>%s</a>" % (d, d[5:]) for d in days[:20])
    cnt = {}
    for it in items:
        cnt[it["status"]] = cnt.get(it["status"], 0) + 1
    chips = " &middot; ".join("%s %d" % (k, v) for k, v in sorted(cnt.items())) or "no stock yet"
    return ("<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><meta http-equiv='refresh' content='20'><title>Early swing follow</title>"
            + _CSS.replace("%", "%%") + "</head><body><h2>EARLY SWING FOLLOW LIST - %s</h2>"
            "<p style='color:#9fb0c0'>Every stock of an EARLY SWING ALERT (BUY) is listed here and followed at a fast pace: when its 30m / 60m candle closes the swing rules are checked again (CONFIRMED / NOT CONFIRMED); "
            "a confirmed stock waits for a closed 5-minute candle to break the HIGH of the signal candle (3 candles of its own timeframe), then <b>1 share (delivery)</b> is sent to the bridge "
            "(limit within 0.3%%). SL touched first = SKIPPED, gap past the entry = SKIPPED, no order before 09:20 / after 15:15. Refreshes every 20 seconds. Now %s IST. "
            "<a href='/swing_signals' target='_blank' rel='noopener'>Swing signals</a> &middot; <a href='/' target='_blank' rel='noopener'>Home</a></p>"
            "<p>%s</p><p>Days: %s</p><p style='color:#9fb0c0'>Download CSV: <a href='/early_follow.csv' target='_blank' rel='noopener'><b>all days</b></a> &middot; %s</p>"
            "%s</body></html>") % (show, _now().strftime("%H:%M:%S"), chips, nav, dl or "-",
                                   ("<table><tr><th>Candle</th><th>Stock</th><th>TF</th><th>Listed</th><th>Early alert</th><th>Status</th><th>Levels</th><th>What happened</th><th>Updated</th></tr>" + "".join(body) + "</table>")
                                   if body else "<p>No stock on the list for this day.</p>")


def register(app, admin_check=None):
    """Adds /early_follow and /early_follow.csv and starts the watcher (called from daily_scan.register, like the plan page)."""
    global _started
    import re
    from flask import request, Response

    def _page():
        try:
            d = request.args.get("date", "")
            return page_html(d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else None)
        except Exception:
            log.exception("/early_follow failed")
            return "<p>Early follow page failed - see the logs.</p>", 500

    def _csv():
        d = request.args.get("date", "")
        d = d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else None
        name = "early_follow_%s.csv" % (datetime.strptime(d, "%Y-%m-%d").strftime("%d-%m-%Y") if d else "all_days_" + _now().strftime("%d-%m-%Y"))
        return Response(csv_text(d), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=" + name})

    app.add_url_rule("/early_follow", "early_follow_page", _page, methods=["GET"])
    app.add_url_rule("/early_follow.csv", "early_follow_csv", _csv, methods=["GET"])
    if ON and not _started:
        _started = True
        threading.Thread(target=_loop, daemon=True, name="early-follow").start()
