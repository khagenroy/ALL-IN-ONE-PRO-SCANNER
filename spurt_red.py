# VERSION: spurt_red v4 (5 Dec 2026) = v3 + the FAST CHECK (own thread, right after every 5-minute candle close: the alert comes about 10 seconds after the close instead of about 5 minutes later). v3 = v2 + the spurt candle is now a closed 5-MINUTE candle (volume >= 20x the previous 50 five-minute candles; both 5-min candles of each scan are checked). v2 = the RSI rule is OFF (RSI_MAX = 0): every red spurt candle of 20x or more is listed; the RSI is still written in the rsi column for information. Nothing else changed.
"""
RED SPURT CANDLES  (page: /spurt_red   csv: /spurt_red.csv)                                                ADDED 11 Nov

Every stock whose volume-spurt candle (a closed 5-minute candle with volume RED_MIN_MULT x or more of its 50-candle average, the same candles and
the same multiple as the Spurt10 page) is a RED candle (close below open). Listed with the candle, the wicks, the zone it was at, and what the
price did afterwards (10 / 30 / 60 minutes, best / worst) so the red spurts can be studied. PHONE ALERT with the HIGHEST priority (ntfy "urgent").

  * Uses the rows the spurt scan has ALREADY built: NO extra Dhan call, no orders. Any error is caught and logged.
  * Moves after the alert are the plain price change from the spurt candle close: + = price up, - = price down (no direction is assumed).
  * Set NTFY_ALERT False to switch the phone alert off; RED_MIN_MULT sets how big the spurt must be.
"""
import os
import json
import time
import logging
import threading
from datetime import datetime

import pandas as pd

import spurt10_live as sp

log = logging.getLogger("spurt_red")
IST = sp.IST

ON = True
RED_MIN_MULT = 20.0           # CHANGED 11 Nov: 20x (was 10x). The red candle volume must be this many x the 50-candle average
RSI_MAX = 0.0  # CHANGED 5 Dec: 0 = the RSI rule is OFF (the RSI is still written in the rsi column, for information only). Was 50.                # CHANGED 17 Nov: 50 (was 30) so more red spurts are listed and alerted. ADDED 12 Nov: the RSI(14) of the 5-minute closes, at the close of the red spurt candle, must be BELOW this (0 = switch the RSI rule off)
RSI_LEN = 14
RED_AVG_LEN = 50              # 5 Dec: average = the previous 50 five-minute candles
NTFY_ALERT = True             # phone alert, highest priority
NTFY_PRIORITY = "urgent"      # ntfy: min / low / default / high / urgent (urgent = the highest)

PATH = os.path.join(sp.RESULTS_DIR, "spurt_red.csv")
STATE = os.path.join(sp.RESULTS_DIR, "spurt_red_state.json")
COLS = ["date", "candle", "alert_time", "symbol", "price", "candle_pct", "spurt_x", "upper_wick", "lower_wick", "vol_prev_x", "day_chg_pct", "rsi", "at_zone", "support", "resistance",
        "mv_10m", "mv_30m", "mv_60m", "best_pct", "worst_pct", "last_pct"]
_st = {"date": "", "rows": []}
_lk = threading.RLock()       # 5 Dec: the fast check (own thread) and the normal scan both write the list


def _load(today_s):
    try:
        with open(STATE) as f:
            s_ = json.load(f)
        if s_.get("date") == today_s:
            _st.update(date=today_s, rows=list(s_.get("rows") or []))
            return
    except Exception:
        pass
    _st.update(date=today_s, rows=[])


def _write(today_s):
    try:
        os.makedirs(sp.RESULTS_DIR, exist_ok=True)
        df = pd.DataFrame(_st["rows"], columns=COLS)
        if os.path.exists(PATH):
            try:
                old = pd.read_csv(PATH)
                df = pd.concat([old[old["date"].astype(str) != today_s], df], ignore_index=True)
            except Exception as e:
                log.warning(f"spurt_red csv could not be read, writing today only: {e}")
        df.to_csv(PATH + ".tmp", index=False)
        os.replace(PATH + ".tmp", PATH)
        with open(STATE + ".tmp", "w") as f:
            json.dump(_st, f)
        os.replace(STATE + ".tmp", STATE)
    except Exception as e:
        log.warning(f"spurt_red write failed: {e}")


def _notify(rows):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not (NTFY_ALERT and sp.NTFY_ON and topic and rows):
        return
    try:
        import requests
        lines = [f"{r['symbol']}  Rs {r['price']:.2f}  candle {r['candle']}  spurt {r['spurt_x']:.1f}x  RED {r['candle_pct']:+.2f}%"
                 + (f"  at {str(r['at_zone']).lower()} {r['support'] if r['at_zone'] == 'SUPPORT' else r['resistance']}" if r.get("at_zone") else "") for r in rows[:12]]
        extra = f"\n+{len(rows) - 12} more on /spurt_red" if len(rows) > 12 else ""
        requests.post(f"https://ntfy.sh/{topic}", data=("\n".join(lines) + extra).encode("utf-8"), timeout=8,
                      headers={"Title": f"RED spurt candle ({len(rows)})", "Priority": NTFY_PRIORITY, "Tags": "rotating_light,chart_with_downwards_trend"})
    except Exception as e:
        log.warning(f"spurt_red ntfy failed: {e}")


def _rsi_at_close(d5, as_of):
    """Wilder RSI(RSI_LEN) of the closed 5-minute candles (the last one = the spurt candle), or None. Never raises."""
    try:
        import live_scanner as ls
        d = ls.drop_forming_bars(d5, 5, as_of)
        cl = d["close"].to_numpy(dtype=float)
        if len(cl) < RSI_LEN + 2:
            return None
        diff = cl[1:] - cl[:-1]
        up = diff.clip(min=0.0)
        dn = (-diff).clip(min=0.0)
        au, ad = up[:RSI_LEN].mean(), dn[:RSI_LEN].mean()
        for i in range(RSI_LEN, len(diff)):
            au = (au * (RSI_LEN - 1) + up[i]) / RSI_LEN
            ad = (ad * (RSI_LEN - 1) + dn[i]) / RSI_LEN
        return 100.0 if ad == 0 else round(100.0 - 100.0 / (1.0 + au / ad), 1)
    except Exception:
        return None


def _follow(px_now, now_ist):
    """Follow-up: plain price change since the spurt candle close (needs the lock)."""
    hm_now = now_ist.hour * 60 + now_ist.minute
    for x in _st["rows"]:                                       # follow-up: plain price change since the spurt candle close
        px = px_now.get(x["symbol"])
        if px is None or not x.get("price"):
            continue
        try:
            e = float(x["price"])
            mv = round((px / e - 1.0) * 100.0, 2)
            el = hm_now - (int(x["alert_time"][:2]) * 60 + int(x["alert_time"][3:5]))
            x["best_pct"] = mv if x["best_pct"] in ("", None) else max(float(x["best_pct"]), mv)
            x["worst_pct"] = mv if x["worst_pct"] in ("", None) else min(float(x["worst_pct"]), mv)
            x["last_pct"] = mv
            for lab, mm in (("mv_10m", 10), ("mv_30m", 30), ("mv_60m", 60)):
                if x[lab] in ("", None) and el >= mm:
                    x[lab] = mv
        except Exception:
            continue


def update(rows, now_ist):
    """Called by spurt10_live.run_once with the scored rows (before the zones are popped). Never raises."""
    if not ON:
        return
    with _lk:
        _update(rows, now_ist)


def _update(rows, now_ist):
    try:
        today_s = now_ist.strftime("%Y-%m-%d")
        if _st["date"] != today_s:
            _load(today_s)
        px_now, new = {}, []
        for r in rows:
            try:
                px_now[r["symbol"]] = float(r["price"])
                d5 = r.get("_df5")
                if d5 is None:
                    continue
                import live_scanner as ls
                d = ls.drop_forming_bars(d5, 5, r.get("_as_of"))     # 5 Dec: the spurt candle is a closed 5-MINUTE candle (both 5-min candles of the last 10 minutes are checked)
                n = len(d)
                if n < 12:
                    continue
                vol = d["volume"].to_numpy(dtype=float)
                for k in (n - 2, n - 1):
                    if k < 11:
                        continue
                    base = vol[max(0, k - RED_AVG_LEN):k]
                    base = base[base > 0]
                    if len(base) < 10:
                        continue
                    mult = float(vol[k] / base.mean())
                    o, h, l, c = (float(d["open"].iloc[k]), float(d["high"].iloc[k]), float(d["low"].iloc[k]), float(d["close"].iloc[k]))
                    if mult < RED_MIN_MULT or not c < o:             # the spurt candle must be RED
                        continue
                    t = sp._ist(d.index[k]).strftime("%H:%M")
                    dup = [x for x in _st["rows"] if x["symbol"] == r["symbol"] and x["candle"] == t]
                    if dup:                                          # already listed by the fast check: only fill the blanks (zone, day change)
                        try:
                            zf0 = sp._zone_fields(r.get("_zones"), c, None)
                            for key in ("at_zone", "support", "resistance"):
                                if dup[0].get(key, "") in ("", None) and zf0.get(key):
                                    dup[0][key] = zf0[key]
                            if dup[0].get("day_chg_pct", "") in ("", None) and r.get("day_chg_pct") is not None:
                                dup[0]["day_chg_pct"] = r["day_chg_pct"]
                        except Exception:
                            pass
                        continue
                    rsi = _rsi_at_close(d.iloc[:k + 1], r.get("_as_of"))      # 5 Dec: always read, shown for information
                    if RSI_MAX > 0 and (rsi is None or not rsi < RSI_MAX):   # only when a limit is set (0 = off)
                        continue
                    rng = h - l
                    zf = {}
                    try:
                        zf = sp._zone_fields(r.get("_zones"), c, None)
                    except Exception:
                        pass
                    pv = vol[k - 1] if k >= 1 else 0
                    row = {kk: "" for kk in COLS}
                    row.update(date=today_s, candle=t, alert_time=now_ist.strftime("%H:%M"), symbol=r["symbol"], price=round(c, 2),
                              candle_pct=round((c / o - 1.0) * 100.0, 2), spurt_x=round(mult, 2),
                              upper_wick=(round((h - max(o, c)) / rng * 100.0, 0) if rng > 0 else ""), lower_wick=(round((min(o, c) - l) / rng * 100.0, 0) if rng > 0 else ""),
                              vol_prev_x=(round(float(vol[k]) / pv, 2) if pv else ""), day_chg_pct=r.get("day_chg_pct", ""), rsi=("" if rsi is None else rsi),
                              at_zone=zf.get("at_zone", ""), support=zf.get("support", ""), resistance=zf.get("resistance", ""))
                    _st["rows"].append(row)
                    new.append(row)
            except Exception:
                continue
        _follow(px_now, now_ist)
        if _st["rows"]:
            _write(today_s)
        if new:
            _notify(new)
            log.info(f"spurt_red: new red spurt candles: {[r['symbol'] for r in new]}")
    except Exception as e:
        log.warning(f"spurt_red step failed: {e}")


# ---------------------------------------------------------------------------------------------------------------- FAST CHECK (ADDED 5 Dec 2026)
# The normal scan alerts only after the whole 10-minute scan of the market is finished (about 5 minutes after the candle closed). The fast check runs in its own thread right after EVERY 5-minute
# candle close (+FAST_DELAY_S seconds): ONE quote call for all stocks, the volume of the candle that just closed (quote volume now minus the volume ~5 minutes ago, kept by the early spurt check)
# picks the stocks worth looking at (FAST_PRE x the normal 5-minute volume), only those few (at most FAST_MAX) get their 5-minute candles read, and a RED candle with RED_MIN_MULT x volume is listed
# and alerted at once. The normal scan later skips the same candle (it only fills the zone / day-change blanks). No orders. Any error is caught and logged.
FAST_ON = True
FAST_DELAY_S = 8             # seconds after the 5-minute candle close
FAST_PRE = 10.0              # pre-filter: the quote volume of the last ~5 minutes must be at least this many x the stock's average 5-minute volume (real test is RED_MIN_MULT on the candle)
FAST_MAX = 25                # at most this many stocks have their candles read per tick
_fast = {"started": False}


def _fast_tick_times(now):
    """The next 5-minute candle close + FAST_DELAY_S."""
    from datetime import timedelta
    cand = now.replace(second=0, microsecond=0) - timedelta(minutes=now.minute % 5) + timedelta(seconds=FAST_DELAY_S)
    while cand <= now:
        cand += timedelta(minutes=5)
    return cand


def fast_once(now_ist):
    """One fast check for the 5-minute candle that has just closed. Never raises."""
    try:
        from datetime import timedelta
        mins = now_ist.hour * 60 + now_ist.minute
        if not (FAST_ON and ON) or now_ist.weekday() >= 5 or not (9 * 60 + 20 <= mins <= 15 * 60 + 31):
            return
        import live_scanner as ls
        uni = sp._load_universe()
        quotes = sp._fetch_quotes(uni)
        if not quotes:
            return
        sp._early_snap(quotes, now_ist)                                   # keeps the quote history of the early check going (same data)
        t_close = now_ist.replace(second=0, microsecond=0) - timedelta(minutes=now_ist.minute % 5)    # the candle that just closed ended here
        t_start = t_close - timedelta(minutes=5)
        want = t_start.strftime("%H:%M")
        start_ts = t_start.timestamp()
        snaps = [x for x in sp._early["snaps"] if abs(x[0] - start_ts) <= 150]
        if not snaps:
            return
        t0, old = min(snaps, key=lambda x: abs(x[0] - start_ts))
        slot0 = max(((t_start.hour * 60 + t_start.minute) - (9 * 60 + 15)) / 10.0, 3.0)
        cand = []
        for sym, (px, vol) in quotes.items():
            o = old.get(sym)
            if not o or px < sp.MIN_PRICE:
                continue
            w = vol - o[1]
            if w <= 0:
                continue
            base10 = sp._early["base"].get(sym)
            avg5 = (base10 / 2.0) if base10 else (max(o[1] / slot0, 1000.0) / 2.0)
            if avg5 > 0 and w / avg5 >= FAST_PRE:
                cand.append((w / avg5, sym))
        if not cand:
            return
        cand.sort(reverse=True)
        sid_of = dict(uni)
        syms = [s for _r, s in cand[:FAST_MAX] if s in sid_of and not sp._thin_now(s)]
        found = []

        def _one(sym):
            for attempt in range(2):                                      # the last candle may arrive a few seconds late: one retry
                try:
                    as_of = sp.pd.Timestamp(sp.datetime.now(sp.timezone.utc).replace(tzinfo=None))
                    d5 = ls.fetch_intraday_history(sid_of[sym], "NSE_EQ", 5, sp.HISTORY_DAYS)
                    d = ls.drop_forming_bars(d5, 5, as_of)
                    if d is None or len(d) < 12:
                        return None
                    if sp._ist(d.index[-1]).strftime("%H:%M") != want and attempt == 0:
                        time.sleep(8)
                        continue
                    if sp._ist(d.index[-1]).strftime("%H:%M") != want:
                        return None
                    return d
                except Exception:
                    return None
            return None

        with sp.ThreadPoolExecutor(max_workers=sp.WORKERS) as ex:
            frames = list(ex.map(_one, syms))
        today_s = now_ist.strftime("%Y-%m-%d")
        with _lk:
            if _st["date"] != today_s:
                _load(today_s)
            new = []
            for sym, d in zip(syms, frames):
                if d is None:
                    continue
                k = len(d) - 1
                vol = d["volume"].to_numpy(dtype=float)
                base = vol[max(0, k - RED_AVG_LEN):k]
                base = base[base > 0]
                if len(base) < 10:
                    continue
                mult = float(vol[k] / base.mean())
                o, h, l, c = (float(d["open"].iloc[k]), float(d["high"].iloc[k]), float(d["low"].iloc[k]), float(d["close"].iloc[k]))
                if mult < RED_MIN_MULT or not c < o:
                    continue
                if any(x["symbol"] == sym and x["candle"] == want for x in _st["rows"]):
                    continue
                rsi = None
                try:
                    cl = d["close"].to_numpy(dtype=float)
                    if len(cl) >= RSI_LEN + 2:
                        diff = cl[1:] - cl[:-1]
                        up, dn = diff.clip(min=0.0), (-diff).clip(min=0.0)
                        au, ad = up[:RSI_LEN].mean(), dn[:RSI_LEN].mean()
                        for i in range(RSI_LEN, len(diff)):
                            au = (au * (RSI_LEN - 1) + up[i]) / RSI_LEN
                            ad = (ad * (RSI_LEN - 1) + dn[i]) / RSI_LEN
                        rsi = 100.0 if ad == 0 else round(100.0 - 100.0 / (1.0 + au / ad), 1)
                except Exception:
                    rsi = None
                if RSI_MAX > 0 and (rsi is None or not rsi < RSI_MAX):
                    continue
                rng = h - l
                pv = vol[k - 1] if k >= 1 else 0
                row = {kk: "" for kk in COLS}
                row.update(date=today_s, candle=want, alert_time=now_ist.strftime("%H:%M"), symbol=sym, price=round(c, 2),
                          candle_pct=round((c / o - 1.0) * 100.0, 2), spurt_x=round(mult, 2),
                          upper_wick=(round((h - max(o, c)) / rng * 100.0, 0) if rng > 0 else ""), lower_wick=(round((min(o, c) - l) / rng * 100.0, 0) if rng > 0 else ""),
                          vol_prev_x=(round(float(vol[k]) / pv, 2) if pv else ""), rsi=("" if rsi is None else rsi))
                _st["rows"].append(row)
                new.append(row)
            _follow({s: float(v[0]) for s, v in quotes.items()}, now_ist)       # fresh prices for the follow-up columns of today's earlier red spurts
            if _st["rows"]:
                _write(today_s)
        if new:
            _notify(new)
            log.info(f"spurt_red FAST: new red spurt candles: {[r['symbol'] for r in new]}")
    except Exception as e:
        log.warning(f"spurt_red fast check failed: {e}")


def _fast_loop():
    from datetime import datetime as _dt
    while True:
        try:
            now = _dt.now(IST)
            nxt = _fast_tick_times(now)
            time.sleep(max((nxt - now).total_seconds(), 1))
            fast_once(_dt.now(IST))
        except Exception as e:
            log.warning(f"spurt_red fast loop error: {e}")
            time.sleep(30)


def start_fast():
    """Starts the fast-check thread once (called from spurt10_live.loop). Never raises."""
    try:
        if FAST_ON and ON and not _fast["started"]:
            _fast["started"] = True
            threading.Thread(target=_fast_loop, name="spurt_red_fast", daemon=True).start()
            log.info("spurt_red: fast check started (right after every 5-minute candle close, 09:20-15:31 IST)")
    except Exception as e:
        log.warning(f"spurt_red fast start failed: {e}")



def page_html():
    """The /spurt_red page: today's red spurt candles. Never raises."""
    head = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta http-equiv="refresh" content="60"><title>Red Spurt Candles</title>'
            '<style>body{font-family:Arial,sans-serif;margin:12px;background:#fafafa}table{border-collapse:collapse;width:100%;background:#fff}'
            'th,td{border:1px solid #ddd;padding:6px 8px;text-align:right;font-size:14px}th{background:#222;color:#fff;position:sticky;top:0}'
            'td:nth-child(3){text-align:left}.m{color:#555;font-size:13px;margin:6px 0 12px}</style></head><body>')
    try:
        today_s = datetime.now(IST).strftime("%Y-%m-%d")
        with _lk:
            if os.path.exists(STATE):                               # ADDED 13 Nov: always re-read the saved file, so the page matches the alerts even if the scanner ran in another worker
                _load(today_s)
            rows = list(_st["rows"]) if _st["date"] == today_s else []
        pc = lambda v: "-" if v in ("", None) else f'<span style="color:{"#0a7d33" if float(v) > 0 else "#c62828" if float(v) < 0 else "#555"}">{float(v):+.2f}%</span>'
        body = "".join(
            f"<tr><td>{r['candle']}</td><td>{r['alert_time']}</td><td>{sp._tvl(r['symbol'])}</td><td>{float(r['price']):.2f}</td><td>{pc(r['candle_pct'])}</td>"
            f"<td><b>{float(r['spurt_x']):.1f}x</b></td><td>{'-' if r['upper_wick'] == '' else format(float(r['upper_wick']), '.0f') + '%'}</td>"
            f"<td>{'-' if r['lower_wick'] == '' else format(float(r['lower_wick']), '.0f') + '%'}</td><td>{'-' if r['vol_prev_x'] == '' else str(r['vol_prev_x']) + 'x'}</td>"
            f"<td>{pc(r['day_chg_pct'])}</td><td>{'-' if r.get('rsi', '') in ('', None) else r['rsi']}</td><td>{r['at_zone'] or '-'}</td><td>{pc(r['mv_10m'])}</td><td>{pc(r['mv_30m'])}</td><td>{pc(r['mv_60m'])}</td>"
            f"<td>{pc(r['best_pct'])}</td><td>{pc(r['worst_pct'])}</td><td>{pc(r['last_pct'])}</td></tr>"
            for r in reversed(rows)) or '<tr><td colspan="17" style="text-align:center">No red spurt candle yet today.</td></tr>'
        return (head + f'<h2>Red spurt candles &mdash; today ({len(rows)})</h2>'
                f'<div class="m">Stocks whose closed 5-minute volume-spurt candle ({RED_MIN_MULT:g}x or more of the 50-candle average) is a <b style="color:#c62828">RED</b> candle (close below open){(" and the RSI(14) of the 5-minute closes is BELOW %g" % RSI_MAX) if RSI_MAX > 0 else ""}. '
                f'Phone alert with the highest priority for each. Moves are the plain price change from the spurt candle close (+ up, - down). Information only. '
                f'<a href="/spurt_red.csv" target="_blank" rel="noopener">CSV (all days)</a> &middot; <a href="/spurt10" target="_blank" rel="noopener">Spurt10</a></div>'
                '<table><tr><th>Candle</th><th>Alert</th><th>Symbol</th><th>Price</th><th>Candle</th><th>Spurt</th><th>Upper wick</th><th>Lower wick</th><th>Vol vs prev</th><th>Day</th><th>RSI</th>'
                '<th>At zone</th><th>10m</th><th>30m</th><th>60m</th><th>Best</th><th>Worst</th><th>Last</th></tr>' + body + '</table></body></html>')
    except Exception as e:
        log.warning(f"spurt_red page failed: {e}")
        return head + "<p>The page could not be built - see the logs.</p></body></html>"
