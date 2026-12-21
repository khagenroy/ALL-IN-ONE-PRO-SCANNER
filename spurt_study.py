# VERSION: spurt_study v9 (21 Dec 2026) = v8 + full list of every stock that gave a spurt: CSV /spurt_study_stocks.csv (dated file name) + link in the Who-spurts section
# VERSION: spurt_study v8 (21 Dec 2026) = v7 + 'Who spurts' tables on the page (Khagen: do all stocks spurt or a specific group): spurts per stock, by price band, top 30 repeaters
# VERSION: spurt_study v7 (21 Dec 2026) = v6 + each night reads the never-read and oldest stocks FIRST (repair: only 2052 of about 5000 were read the first night)
# -*- coding: utf-8 -*-
# VERSION: spurt_study v6 (20 Dec 2026) = v5 + HOW GOOD IS THE WATCH LIST (Khagen: 'does the study keep the record of the watch list, what happened next, how many spurted and how many not; judge after a week or a month; weekly file'): (1) the clue table gets a 'Spurt within 5 days' column worked out from all past days (how often a spurt FOLLOWED when the clue was present, against any day); (2) every night the watch list is SAVED (results/spurt_study_watch.json) and each saved stock is followed for 5, 10 and 20 trading days: did a spurt come, best gain, worst fall, close return; (3) a SCORECARD on the page (all, last 30 days, week by week) and a CSV spurt_watch_scorecard_DD-MM-YYYY.csv (/spurt_study.csv). Study only: no order, no alert.
# (older) VERSION: spurt_study v5 (20 Dec 2026) = v4 but the candles come from DHAN (Khagen: 'it can take from Dhan also, Dhan provides all data'): the first night reads about 2 years of daily candles of each stock from Dhan and SAVES them on the disk (results/spurt_study_candles/); every next night only the last days are asked from Dhan and added. Yahoo is only the fallback for a stock Dhan has no history for. Takes about 20-30 minutes a night instead of 3-4 hours, and does not wait for the /fundamentals read any more (that one uses Yahoo/NSE).
# (older) VERSION: spurt_study v4 (20 Dec 2026) = v3 but EVERY NIGHT all stocks are read again (a record is fresh for 18 hours only), so the table and the watch list are from the last close every morning (Khagen: 'that is the problem, that is why I told everyday night it should run and update').
# (older) VERSION: spurt_study v3 (20 Dec 2026) = v2 but ALL NSE stocks are studied, not only the biggest 800 (Khagen: most spurt stocks are micro and mid cap), about 3 hours a night; thin-stock filter eased to 30,000 shares a day and price Rs 10.
# (older) VERSION: spurt_study v2 (20 Dec 2026) = v1 but it runs only at NIGHT, from 21:30 to 06:00 IST, every night (Khagen: 'let the study run after 21:30 at night, at that time there is nothing'); a stock is read again when its record is older than 6 days.
# (older) VERSION: spurt_study v1 (20 Dec 2026) - NEW FILE. Named by Khagen on 20 Dec 2026 ('check analysis and make this'): can a volume spurt be known BEFORE it happens?
# STUDY ONLY: no signal, no order, no alert, no change to any other page. It answers one question from real daily candles (Dhan, about 2 years):
#   "On the day BEFORE a past 10x volume spurt, which clues were present - and how often are the same clues present on an ordinary day?"
# Clue that appears much more often before a spurt than on an ordinary day (lift 1.5x or more) = a useful early clue. Then the page lists the stocks that show the useful clues TODAY (a watch list, not a signal).
# Runs by itself at night (21:30 to 06:00 IST). Candles from Dhan (saved on the disk, only the last days added each night). Result saved on the disk: results/spurt_study.json.
# Installed by page_help.install(app) (no app.py change). Page: /spurt_study
import os
import json
import time
import logging
import threading
from datetime import datetime, timedelta, timezone

log = logging.getLogger("spurt_study")

STUDY_STOCKS = 5000                # v3: ALL NSE stocks (biggest first); spurts come mostly in small and mid caps
SPURT_MULT = 10.0                  # a spurt = day volume at least this many times the average of the 20 days before
SPURT_UP_PCT = 2.0                 # ... and the day closes up at least this %
MIN_AVG_VOL = 30000                # ignore stocks whose 20-day average volume is below this (thin stocks)
MIN_PRICE = 10.0
PAUSE_SEC = 3.0                    # wait between two stocks when Yahoo is used (Yahoo blocks fast calls)
TTL_HOURS = 18                     # v4: a record read tonight is old by the next night, so every night all stocks are read again (a restart in the middle of the night carries on where it stopped)
RUN_FROM, RUN_UNTIL = (21, 30), (6, 0)   # v2: runs only from 21:30 to 06:00 IST (every night)
USEFUL_LIFT = 1.5                  # a clue is USEFUL when it is this many times more common before a spurt than on an ordinary day
WEAK_LIFT = 1.2
MIN_EVENTS = 30                    # fewer spurt events than this = too few to say anything
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
CANDLE_DIR = os.path.join(RESULTS_DIR, "spurt_study_candles")   # v5: one small file per stock, the daily candles kept on the disk
HIST_DAYS = 760                    # first read: about 2 years of daily candles
TAIL_DAYS = 12                     # next nights: only the last days are asked and added
DHAN_PAUSE_SEC = 0.3
PATH = os.path.join(RESULTS_DIR, "spurt_study.json")
WATCH_PATH = os.path.join(RESULTS_DIR, "spurt_study_watch.json")   # v6: every watch list given, and what happened next
HORIZONS = (5, 10, 20)             # trading days after the day the stock was put on the watch list
IST = timezone(timedelta(hours=5, minutes=30))
_lock = threading.RLock()
_run = {"running": False, "msg": "not started", "done": 0, "total": 0}

CLUES = [
    ("TIGHT", "Tight box", "the last 10 days high-to-low range is 8% of the price or less"),
    ("VOL_BUILD", "Volume building", "the last 3 days average volume is 1.3x the average of the 10 days before them"),
    ("CLOSE_HIGH", "Closing near the high", "in 2 of the last 3 days the close was in the top 25% of the day's range"),
    ("NEAR_BREAK", "Near a breakout", "the close is within 3% of the 20-day high"),
    ("UPTREND", "In an uptrend", "close above the 20-day average and the 20-day average is rising"),
    ("QUIET", "Quiet volume", "the last 5 days average volume is 80% or less of the 20-day average (dry-up)"),
    ("ANY2", "2 or more of the six", "at least 2 of the six clues above together"),
    ("ANY3", "3 or more of the six", "at least 3 of the six clues above together"),
]
BASIC = [c[0] for c in CLUES[:6]]


def _ist():
    return datetime.now(IST)


def _night():
    """True from 21:30 to 06:00 IST."""
    t = _ist()
    hm = (t.hour, t.minute)
    return hm >= RUN_FROM or hm < RUN_UNTIL


def _load():
    try:
        with open(PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        tmp = PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, PATH)
    except Exception as e:
        log.warning("spurt study not saved: %s", e)


def _spurt_series(df):
    """True on the first day of every spurt (day volume SPURT_MULT x the 20 days before and a close up SPURT_UP_PCT % or more; thin / cheap stocks ignored)."""
    c, v = df["Close"], df["Volume"].astype(float)
    avg20 = v.rolling(20).mean()
    mult = v / avg20.shift(1)
    chg = (c / c.shift(1) - 1) * 100.0
    sp = (mult >= SPURT_MULT) & (chg >= SPURT_UP_PCT) & (avg20.shift(1) >= MIN_AVG_VOL) & (c >= MIN_PRICE)
    return sp & ~sp.shift(1, fill_value=False)


def analyse(df):
    """One stock's daily candles (columns Open High Low Close Volume, one row a day, oldest first) -> counts. Never looks at the future:
    the clues are worked out on the day BEFORE each day, with data up to that day only. Returns None when there is too little data."""
    import numpy as np
    import pandas as pd
    try:
        df = df.dropna(subset=["Close", "Volume"]).copy()
        if len(df) < 120:
            return None
        o, h, l, c, v = df["Open"], df["High"], df["Low"], df["Close"], df["Volume"].astype(float)
        avg20 = v.rolling(20).mean()
        spurt = _spurt_series(df)
        rng10 = (h.rolling(10).max() - l.rolling(10).min()) / c * 100.0
        pos = (c - l) / (h - l).replace(0, np.nan)
        sma20 = c.rolling(20).mean()
        cl = {
            "TIGHT": rng10 <= 8.0,
            "VOL_BUILD": (v.rolling(3).mean() / v.shift(3).rolling(10).mean()) >= 1.3,
            "CLOSE_HIGH": (pos >= 0.75).astype(float).rolling(3).sum() >= 2,
            "NEAR_BREAK": c >= 0.97 * h.rolling(20).max(),
            "UPTREND": (c > sma20) & (sma20 > sma20.shift(5)),
            "QUIET": v.rolling(5).mean() <= 0.8 * avg20,
        }
        for k in BASIC:
            cl[k] = cl[k].fillna(False)
        cnt = sum(cl[k].astype(int) for k in BASIC)
        cl["ANY2"] = cnt >= 2
        cl["ANY3"] = cnt >= 3
        valid = (avg20.shift(1) >= MIN_AVG_VOL) & (c >= MIN_PRICE) & (rng10.notna()) & (avg20.notna())
        valid = valid.shift(1, fill_value=False)                               # the day before must have all the clues worked out
        valid.iloc[:30] = False
        before = {k: cl[k].shift(1, fill_value=False) for k in cl}             # clue on the day BEFORE each day
        base_days = valid & ~spurt
        ev_days = valid & spurt
        out = {"n": int(base_days.sum()), "c": {k: int((before[k] & base_days).sum()) for k in cl},
               "sn": int(ev_days.sum()), "sc": {k: int((before[k] & ev_days).sum()) for k in cl}}
        fut = sum(spurt.shift(-k, fill_value=False).astype(int) for k in range(1, 6)) > 0       # a spurt comes in the next 5 days
        ok_t = (avg20 >= MIN_AVG_VOL) & (c >= MIN_PRICE) & rng10.notna() & avg20.notna() & ~spurt
        ok_t.iloc[:30] = False
        ok_t.iloc[-5:] = False                                                 # the next 5 days must exist
        out["h5n"] = int(ok_t.sum())
        out["h5h"] = int((ok_t & fut).sum())
        out["h5c"] = {k: int((cl[k] & ok_t).sum()) for k in cl}
        out["h5ch"] = {k: int((cl[k] & ok_t & fut).sum()) for k in cl}
        out["last"] = str(df.index[-1])[:10]
        out["today"] = [k for k in cl if bool(cl[k].iloc[-1])]
        out["close"] = round(float(c.iloc[-1]), 2)
        out["ev"] = [str(d)[:10] for d in df.index[ev_days.values]][-5:]
        return out
    except Exception as e:
        log.warning("spurt study analyse: %s", e)
        return None


def _universe():
    try:
        import fundamentals
        return fundamentals._universe()[:STUDY_STOCKS]
    except Exception as e:
        log.warning("spurt study: stock list not read (%s)", e)
        return []


def _fund_busy():
    """True while the /fundamentals read is busy reading stocks (Yahoo is busy with it)."""
    try:
        import fundamentals
        # busy only while it is really reading stocks; when it waits for the weekend (Monday-Friday) the study does not wait for it
        return bool(fundamentals._all.get("running")) and str(fundamentals._all.get("msg", "")).startswith("reading")
    except Exception:
        return False


def _fresh(r):
    return bool(r) and (time.time() - (r.get("t") or 0)) < TTL_HOURS * 3600


def _dhan_candles(sym, days):
    """Daily candles of the last `days` days from Dhan as a DataFrame (index = date, columns Open High Low Close Volume), or None. Never raises."""
    try:
        import pandas as pd
        import live_scanner as ls
        import scrip_master
        import spurt_daily
        sid = scrip_master.get_security_id(sym)
        if not sid:
            return None
        today = _ist().date()
        j = None
        for to in (today + timedelta(days=1), today):
            resp = ls._dhan_post("charts/historical", {"securityId": str(sid), "exchangeSegment": "NSE_EQ", "instrument": "EQUITY", "expiryCode": 0, "oi": False,
                                                       "fromDate": (today - timedelta(days=days)).strftime("%Y-%m-%d"), "toDate": to.strftime("%Y-%m-%d")}, "spurt study %s" % sym)
            j = resp.json()
            if j and j.get("close"):
                break
        if not j or not j.get("close"):
            return None
        df = pd.DataFrame({k: j.get(k) for k in ("open", "high", "low", "close", "volume", "timestamp")}).dropna()
        df["d"] = [spurt_daily._to_date(t) for t in df["timestamp"]]
        df = df.drop_duplicates("d", keep="last").sort_values("d")
        out = pd.DataFrame({"Open": df["open"].astype(float), "High": df["high"].astype(float), "Low": df["low"].astype(float),
                            "Close": df["close"].astype(float), "Volume": df["volume"].astype(float)})
        out.index = pd.to_datetime(df["d"].values)
        return out
    except Exception as e:
        log.warning("spurt study dhan %s: %s", sym, str(e)[:80])
        return None


def _yahoo_candles(sym):
    try:
        import yfinance as yf
        df = yf.Ticker(sym + ".NS").history(period="2y", interval="1d", auto_adjust=False)
        if df is None or len(df) == 0:
            return None
        df = df[["Open", "High", "Low", "Close", "Volume"]].copy()
        df.index = df.index.tz_localize(None).normalize() if getattr(df.index, "tz", None) is not None else df.index
        return df
    except Exception as e:
        log.warning("spurt study yahoo %s: %s", sym, str(e)[:80])
        return None


def _saved_candles(sym):
    try:
        import pandas as pd
        p = os.path.join(CANDLE_DIR, sym.replace("/", "_").replace("&", "_AND_") + ".csv")
        if not os.path.exists(p):
            return None, p
        df = pd.read_csv(p, index_col=0, parse_dates=True)
        return (df if len(df) else None), p
    except Exception:
        return None, None


def get_candles(sym):
    """(DataFrame or None, 'dhan' / 'yahoo' / ''). First night: about 2 years from Dhan (Yahoo only when Dhan has too little); next nights: the saved candles + the last days from Dhan."""
    import pandas as pd
    old, path = _saved_candles(sym)
    src = ""
    if old is not None and len(old) >= 120:
        new = _dhan_candles(sym, TAIL_DAYS)
        df = old
        if new is not None and len(new):
            df = pd.concat([old, new])
            df = df[~df.index.duplicated(keep="last")].sort_index()
            src = "dhan"
        time.sleep(DHAN_PAUSE_SEC)
    else:
        df = _dhan_candles(sym, HIST_DAYS)
        time.sleep(DHAN_PAUSE_SEC)
        src = "dhan"
        if df is None or len(df) < 120:
            y = _yahoo_candles(sym)
            time.sleep(PAUSE_SEC)
            if y is not None and len(y) >= 120:
                df, src = y, "yahoo"
    if df is None or len(df) == 0:
        return None, ""
    try:
        if path:
            os.makedirs(CANDLE_DIR, exist_ok=True)
            df.tail(800).to_csv(path)
    except Exception as e:
        log.warning("spurt study candles not saved %s: %s", sym, str(e)[:60])
    return df, src


def _worker():
    if _run["running"]:
        return
    _run["running"] = True
    try:
        syms = _universe()
        if not syms:
            _run["msg"] = "no stock list available"
            return
        _run["total"] = len(syms)
        data = _load()
        todo = [s for s in syms if not _fresh(data.get(s))]
        todo.sort(key=lambda s: (data.get(s) or {}).get("t", 0))      # v7: never-read stocks first, then the oldest, so a short night never leaves the same stocks unread
        if not todo:
            update_log(data)
            _run["msg"] = "finished - all %d stocks are up to date" % len(syms)
            return
        n = 0
        for i, s in enumerate(todo):
            while not _night():
                _run["msg"] = "waiting (runs 21:30 to 06:00 only) - %d of %d done" % (len(syms) - len(todo) + i, len(syms))
                time.sleep(900)
            _run["msg"] = "reading %s (%d of %d)" % (s, i + 1, len(todo))
            res = None
            try:
                df, _src = get_candles(s)
                res = analyse(df) if df is not None else None
            except Exception as e:
                log.warning("spurt study %s: %s", s, str(e)[:80])
            data[s] = dict(res or {"n": 0, "sn": 0, "c": {}, "sc": {}, "today": []}, t=time.time())
            n += 1
            _run["done"] = len(syms) - len(todo) + i + 1
            if n % 10 == 0:
                with _lock:
                    _save(data)
        with _lock:
            _save(data)
        add = update_log(data)                                                 # v6: follow the earlier watch lists + save today's
        _run["msg"] = "finished %s - %d stocks read, %d put on the watch list" % (_ist().strftime("%d-%m-%Y %H:%M"), len(syms), add)
    except Exception as e:
        _run["msg"] = "stopped: %s" % str(e)[:100]
        log.warning("spurt study: %s", e)
    finally:
        _run["running"] = False


def _kick_loop():
    time.sleep(240)
    while True:
        try:
            if _night() and not _run["running"]:
                threading.Thread(target=_worker, name="spurt_study", daemon=True).start()
        except Exception:
            pass
        time.sleep(3600)


def _wlog_load():
    try:
        with open(WATCH_PATH, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, list) else []
    except Exception:
        return []


def _wlog_save(lst):
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        tmp = WATCH_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(lst, f)
        os.replace(tmp, WATCH_PATH)
    except Exception as e:
        log.warning("spurt study watch log not saved: %s", e)


def update_log(data=None):
    """v6: (1) follow the stocks given earlier: for 5 / 10 / 20 trading days after the listing day - did a spurt come, best gain, worst fall, close return; (2) add today's watch list.
    Never raises. Returns the number of stocks added."""
    added = 0
    try:
        data = _load() if data is None else data
        lst = _wlog_load()
        # 1. follow the open ones
        bysym = {}
        for e in lst:
            if not e.get("done"):
                bysym.setdefault(e["s"], []).append(e)
        for sym, es in bysym.items():
            df, _p = _saved_candles(sym)
            if df is None or len(df) < 40:
                continue
            idx = [str(x)[:10] for x in df.index]
            try:
                sp = _spurt_series(df).values
            except Exception:
                continue
            for e in es:
                if e["d"] not in idx:
                    continue
                i = idx.index(e["d"])
                c0 = float(df["Close"].iloc[i])
                if not c0:
                    continue
                for hz in HORIZONS:
                    if i + hz < len(df) and ("h%d" % hz) not in e:
                        seg = df.iloc[i + 1:i + hz + 1]
                        e["h%d" % hz] = {"sp": bool(sp[i + 1:i + hz + 1].any()), "best": round((float(seg["High"].max()) / c0 - 1) * 100, 2),
                                         "worst": round((float(seg["Low"].min()) / c0 - 1) * 100, 2), "ret": round((float(seg["Close"].iloc[-1]) / c0 - 1) * 100, 2)}
                if "h%d" % HORIZONS[-1] in e:
                    e["done"] = True
        # 2. add today's list
        have = set((e["d"], e["s"]) for e in lst)
        for sym, hit, cl_, dt in watch(data):
            if dt and (dt, sym) not in have:
                lst.append({"d": dt, "s": sym, "clues": hit, "close": cl_})
                added += 1
        cut = (_ist() - timedelta(days=500)).strftime("%Y-%m-%d")
        lst = [e for e in lst if e["d"] >= cut]
        _wlog_save(lst)
    except Exception as e:
        log.warning("spurt study watch log: %s", e)
    return added


def scorecard(lst=None, days=None):
    """How the watch list did. days = only the stocks given in the last N days (None = all). Returns {horizon: dict} plus 'given'."""
    lst = _wlog_load() if lst is None else lst
    if days:
        cut = (_ist() - timedelta(days=days)).strftime("%Y-%m-%d")
        lst = [e for e in lst if e["d"] >= cut]
    out = {"given": len(lst)}
    for hz in HORIZONS:
        k = "h%d" % hz
        ev = [e[k] for e in lst if k in e]
        n = len(ev)
        out[hz] = dict(n=n, spurt=sum(1 for x in ev if x["sp"]), pct=(100.0 * sum(1 for x in ev if x["sp"]) / n) if n else None,
                       best=(sum(x["best"] for x in ev) / n) if n else None, worst=(sum(x["worst"] for x in ev) / n) if n else None,
                       ret=(sum(x["ret"] for x in ev) / n) if n else None, win=(100.0 * sum(1 for x in ev if x["ret"] > 0) / n) if n else None)
    return out


def weekly(lst=None):
    """Week by week (week = Monday of the listing day): given, followed 5 days, spurt within 5 days, average 5-day close return."""
    lst = _wlog_load() if lst is None else lst
    wk = {}
    for e in lst:
        try:
            d = datetime.strptime(e["d"], "%Y-%m-%d")
        except Exception:
            continue
        mon = (d - timedelta(days=d.weekday())).strftime("%Y-%m-%d")
        w = wk.setdefault(mon, {"given": 0, "n5": 0, "sp5": 0, "r5": 0.0, "n20": 0, "sp20": 0})
        w["given"] += 1
        if "h5" in e:
            w["n5"] += 1
            w["sp5"] += 1 if e["h5"]["sp"] else 0
            w["r5"] += e["h5"]["ret"]
        if "h20" in e:
            w["n20"] += 1
            w["sp20"] += 1 if e["h20"]["sp"] else 0
    return sorted(wk.items(), reverse=True)


def csv_text():
    """v6: every stock ever put on the watch list and what happened next (one line a stock a day)."""
    import io
    import csv
    buf = io.StringIO()
    w = csv.writer(buf)
    head = ["list_date", "symbol", "clues", "close"]
    for hz in HORIZONS:
        head += ["spurt_in_%dd" % hz, "best_gain_%dd_pct" % hz, "worst_fall_%dd_pct" % hz, "close_return_%dd_pct" % hz]
    head.append("status")
    w.writerow(head)
    names = {c[0]: c[1] for c in CLUES}
    for e in sorted(_wlog_load(), key=lambda x: (x["d"], x["s"]), reverse=True):
        row = [e["d"], e["s"], " + ".join(names.get(k, k) for k in e.get("clues", [])), e.get("close")]
        for hz in HORIZONS:
            x = e.get("h%d" % hz)
            row += [("YES" if x["sp"] else "no"), x["best"], x["worst"], x["ret"]] if x else ["", "", "", ""]
        row.append("complete" if e.get("done") else "following")
        w.writerow(row)
    return buf.getvalue()


def summary(data=None):
    """Totals over all stocks: per clue, % of spurt days and % of ordinary days that had it the day before, lift."""
    data = _load() if data is None else data
    N = sum(r.get("n", 0) for r in data.values())
    SN = sum(r.get("sn", 0) for r in data.values())
    stocks = sum(1 for r in data.values() if r.get("n", 0) > 0)
    H5N = sum(r.get("h5n", 0) for r in data.values())
    H5H = sum(r.get("h5h", 0) for r in data.values())
    hb = 100.0 * H5H / H5N if H5N else None                                    # any stock, any day: how often a spurt comes in the next 5 days
    rows = []
    for key, name, rule in CLUES:
        bc = sum((r.get("c") or {}).get(key, 0) for r in data.values())
        sc = sum((r.get("sc") or {}).get(key, 0) for r in data.values())
        bp = 100.0 * bc / N if N else None
        sp = 100.0 * sc / SN if SN else None
        lift = (sp / bp) if (bp and sp is not None) else None
        if SN < MIN_EVENTS or lift is None:
            verdict = "too few spurts to say"
        elif lift >= USEFUL_LIFT:
            verdict = "USEFUL"
        elif lift >= WEAK_LIFT:
            verdict = "weak"
        else:
            verdict = "no help"
        hn = sum((r.get("h5c") or {}).get(key, 0) for r in data.values())
        hh = sum((r.get("h5ch") or {}).get(key, 0) for r in data.values())
        hp = 100.0 * hh / hn if hn else None
        hlift = (hp / hb) if (hp is not None and hb) else None
        rows.append(dict(key=key, name=name, rule=rule, sp=sp, bp=bp, lift=lift, verdict=verdict, hp=hp, hlift=hlift, hn=hn))
    return dict(N=N, SN=SN, stocks=stocks, rows=rows, hb=hb)


def watch(data=None, summ=None):
    """Stocks that show the USEFUL clues on the last candle: (symbol, [clues], close, date), most clues first."""
    data = _load() if data is None else data
    summ = summ or summary(data)
    useful = [r["key"] for r in summ["rows"] if r["verdict"] == "USEFUL" and r["key"] in BASIC]
    if not useful:
        return []
    need = min(2, len(useful))
    out = []
    for s, r in data.items():
        hit = [k for k in useful if k in (r.get("today") or [])]
        if len(hit) >= need:
            out.append((s, hit, r.get("close"), r.get("last")))
    out.sort(key=lambda x: (-len(x[1]), x[0]))
    return out


def who_spurts(d):
    """v8: do all stocks spurt, or only some? Counts from the saved records: spread of spurts per stock, by price band, and the stocks that spurt most often."""
    import html as _h
    rows = [(k, v) for k, v in d.items() if isinstance(v, dict) and (v.get("n") or 0) >= 120]
    if not rows:
        return "<div class='m'>Not enough stocks read yet.</div>"
    tot = len(rows)
    sns = sorted([int(v.get("sn") or 0) for _k, v in rows], reverse=True)
    allsp = sum(sns) or 1
    out = "<h2>Who spurts - every stock, or only some?</h2>"
    z = sum(1 for x in sns if x == 0)
    out += ("<div class='m'>%d stocks with 120+ days of candles. <b>%d (%.0f%%)</b> never had a spurt in the 2 years. The top 10%% of stocks (%d stocks) gave <b>%.0f%%</b> of all spurts. "
            "So spurts are %s.</div>" % (tot, z, 100.0 * z / tot, max(1, tot // 10), 100.0 * sum(sns[:max(1, tot // 10)]) / allsp,
                                         "NOT spread evenly: a group of stocks repeats" if sum(sns[:max(1, tot // 10)]) / allsp > 0.35 else "fairly spread across stocks"))
    out += "<div class='m'>Full list of every stock that gave a spurt: <a href='/spurt_study_stocks.csv' target=_blank rel=noopener>spurt_stocks_list.csv</a> (%d stocks, most spurts first).</div>" % (tot - z)
    out += "<table><tr><th>Spurts per stock (2 yrs)</th><th>Stocks</th><th>Share of stocks</th></tr>"
    for lab, lo, hi in (("0", 0, 0), ("1", 1, 1), ("2 - 3", 2, 3), ("4 - 6", 4, 6), ("7 or more", 7, 10 ** 6)):
        n = sum(1 for x in sns if lo <= x <= hi)
        out += "<tr><td>%s</td><td>%d</td><td>%.1f%%</td></tr>" % (lab, n, 100.0 * n / tot)
    out += "</table>"
    bands = ((0, 50, "below Rs 50"), (50, 100, "Rs 50-100"), (100, 250, "Rs 100-250"), (250, 500, "Rs 250-500"), (500, 1000, "Rs 500-1000"), (1000, 2500, "Rs 1000-2500"), (2500, 10 ** 9, "Rs 2500 and above"))
    out += "<table><tr><th>Price band (last close)</th><th>Stocks</th><th>With 1+ spurt</th><th>Spurts in all</th><th>Spurts per stock</th></tr>"
    for lo, hi, lab in bands:
        g = [int(v.get("sn") or 0) for _k, v in rows if lo <= (v.get("close") or 0) < hi]
        if g:
            out += "<tr><td>%s</td><td>%d</td><td>%.0f%%</td><td>%d</td><td>%.2f</td></tr>" % (lab, len(g), 100.0 * sum(1 for x in g if x) / len(g), sum(g), sum(g) / float(len(g)))
    out += "</table>"
    top = sorted(rows, key=lambda kv: -int(kv[1].get("sn") or 0))[:30]
    out += "<div class='m'>The 30 stocks with the most spurts (they repeat - a stock that spurted often may spurt again):</div><table><tr><th>Stock</th><th>Spurts</th><th>Last close</th></tr>"
    for k, v in top:
        out += "<tr><td><a href='/fundamentals?sym=%s' target='_blank' rel='noopener'>%s</a></td><td>%d</td><td>%s</td></tr>" % (_h.escape(k), _h.escape(k), int(v.get("sn") or 0), v.get("close", "-"))
    out += "</table>"
    return out


def stocks_csv():
    """v9: every stock that had at least one spurt, most spurts first."""
    d = _load()
    rows = sorted([(k, int(v.get("sn") or 0), v.get("close", "")) for k, v in d.items() if isinstance(v, dict) and int(v.get("sn") or 0) >= 1], key=lambda x: (-x[1], x[0]))
    return "Stock,Spurts in 2 years,Last close\n" + "".join("%s,%d,%s\n" % (k, n, c) for k, n, c in rows)


def page_html():
    import html as _h
    from urllib.parse import quote as _q
    d = _load()
    sm = summary(d)
    wl = watch(d, sm)
    css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin:8px 0}td,th{border:1px solid #2a3140;padding:5px 9px;font-size:14px;text-align:left}"
           "th{background:#1b2230}.m{margin:8px 0;color:#c9d1dd;font-size:14px}.ok{color:#18c55a;font-weight:700}.wk{color:#d9d44a}.no{color:#ff6b6b}a{color:#7db7ff}</style>")
    out = "<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Spurt study - can a spurt be known before?</title>" + css + "</head><body>"
    out += "<h1>Spurt study - can a spurt be known BEFORE it happens?</h1>"
    out += ("<div class='m'>Status: %s. Stocks read: %d of about %d. Past spurts found (day volume %.0fx the 20-day average and closing up %.0f%% or more): <b>%d</b>. Ordinary days compared: %d.</div>"
            % (_h.escape(str(_run.get("msg"))), sm["stocks"], _run.get("total") or STUDY_STOCKS, SPURT_MULT, SPURT_UP_PCT, sm["SN"], sm["N"]))
    out += "<div class='m'>Study only - no signal, no order. It counts, for each clue, how often it was present on the day BEFORE a past spurt, and how often on an ordinary day. <b>Lift</b> = the first divided by the second. Lift %.1f or more = USEFUL clue.</div>" % USEFUL_LIFT
    out += "<table><tr><th>Clue</th><th>Rule</th><th>Before a spurt</th><th>Ordinary day</th><th>Lift</th><th>Verdict</th><th>Spurt within 5 days after the clue</th><th>Lift</th></tr>"
    for r in sm["rows"]:
        cls = {"USEFUL": "ok", "weak": "wk", "no help": "no"}.get(r["verdict"], "")
        out += ("<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td class='%s'>%s</td><td>%s</td><td>%s</td></tr>"
                % (_h.escape(r["name"]), _h.escape(r["rule"]), ("%.1f%%" % r["sp"]) if r["sp"] is not None else "-", ("%.1f%%" % r["bp"]) if r["bp"] is not None else "-",
                   ("%.2fx" % r["lift"]) if r["lift"] is not None else "-", cls, _h.escape(r["verdict"]),
                   ("%.2f%% (of %d days)" % (r["hp"], r["hn"])) if r.get("hp") is not None else "-", ("%.2fx" % r["hlift"]) if r.get("hlift") is not None else "-"))
    out += "</table>"
    if sm.get("hb") is not None:
        out += "<div class='m'>Any stock on any day: a spurt comes within the next 5 days <b>%.2f%%</b> of the time. A clue is only worth using when its own number in the last column is clearly higher.</div>" % sm["hb"]
    out += ("<div class='m'><b>Honest limits:</b> only price and volume (daily candles from Dhan, about 2 years). Delivery %, news and results dates are not in this data. A clue with a high lift raises the chance, it is not a promise; "
            "many stocks with the clue never spurt. Use only clues marked USEFUL, and only when 'Past spurts found' is 30 or more.</div>")
    try:
        out += who_spurts(d)
    except Exception as e:
        out += "<div class='m'>Who-spurts table failed: %s</div>" % _h.escape(str(e)[:80])
    out += "<h2>Watch list - stocks showing the useful clues on the last candle</h2>"
    if not wl:
        out += "<div class='m'>%s</div>" % ("No clue is marked USEFUL yet, so there is no watch list." if sm["SN"] >= MIN_EVENTS else "Not enough past spurts yet - the study is still reading.")
    else:
        out += "<table><tr><th>Stock</th><th>Useful clues present</th><th>Close</th><th>Candle date</th></tr>"
        names = {c[0]: c[1] for c in CLUES}
        for s, hit, cl_, dt in wl[:150]:
            out += ("<tr><td><a href='/fundamentals?sym=%s' target=_blank rel=noopener>%s</a></td><td>%s</td><td>%s</td><td>%s</td></tr>"
                    % (_q(s, safe=""), _h.escape(s), _h.escape(", ".join(names.get(k, k) for k in hit)), cl_ if cl_ is not None else "-", _h.escape(str(dt))))
        out += "</table><div class='m'>Open the chart of a stock before you act. This list is a watch list, not a buy signal.</div>"
    out += _score_html(_h, _q)
    out += "</body></html>"
    return out


def _score_html(_h, _q):
    lst = _wlog_load()
    out = "<h2>Watch list scorecard - what happened next</h2>"
    out += ("<div class='m'>Every night the watch list is saved and each stock is followed for 5, 10 and 20 trading days. <b>Spurt</b> = a day with volume %.0fx and a close up %.0f%% or more came after the listing day. "
            "Download everything: <a href='/spurt_study.csv' target=_blank rel=noopener>spurt_watch_scorecard_%s.csv</a>.</div>" % (SPURT_MULT, SPURT_UP_PCT, _ist().strftime("%d-%m-%Y")))
    if not lst:
        return out + "<div class='m'>Nothing saved yet. The first list is saved the first night a clue is marked USEFUL; results come 5 trading days later.</div>"

    def blk(title, sc):
        o = "<div class='m'><b>%s</b> - stocks given: %d</div><table><tr><th>Followed for</th><th>Stocks followed</th><th>Spurt came</th><th>Did not</th><th>Spurt %%</th><th>Avg best gain</th><th>Avg worst fall</th><th>Avg close return</th><th>Closed higher</th></tr>" % (title, sc["given"])
        for hz in HORIZONS:
            r = sc[hz]
            o += ("<tr><td>%d trading days</td><td>%d</td><td>%d</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                  % (hz, r["n"], r["spurt"], r["n"] - r["spurt"], ("%.1f%%" % r["pct"]) if r["pct"] is not None else "-", ("%+.1f%%" % r["best"]) if r["best"] is not None else "-",
                     ("%+.1f%%" % r["worst"]) if r["worst"] is not None else "-", ("%+.1f%%" % r["ret"]) if r["ret"] is not None else "-", ("%.0f%%" % r["win"]) if r["win"] is not None else "-"))
        return o + "</table>"
    out += blk("Last 30 days", scorecard(lst, 30)) + blk("All so far", scorecard(lst))
    out += "<div class='m'><b>Week by week</b> (week starting Monday of the listing day)</div><table><tr><th>Week</th><th>Given</th><th>Followed 5 days</th><th>Spurt within 5 days</th><th>Avg 5-day close return</th><th>Followed 20 days</th><th>Spurt within 20 days</th></tr>"
    for mon, w in weekly(lst)[:26]:
        out += ("<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td><td>%s</td><td>%d</td><td>%d</td></tr>"
                % (mon, w["given"], w["n5"], w["sp5"], ("%+.1f%%" % (w["r5"] / w["n5"])) if w["n5"] else "-", w["n20"], w["sp20"]))
    out += "</table>"
    out += ("<div class='m'><b>How to judge:</b> wait until at least 30 stocks have been followed for 5 days. Then compare 'Spurt %' with the random rate shown under the clue table: it should be clearly higher (about 2x or more), "
            "and the average close return should be positive. After a month look at 'Last 30 days' and the week-by-week table: if the weeks are mostly good, the watch list helps; if one good week hides many bad ones, it does not.</div>")
    out += "<div class='m'><b>Latest 40 stocks given</b></div><table><tr><th>Listed</th><th>Stock</th><th>Clues</th><th>Close</th><th>5 days</th><th>10 days</th><th>20 days</th></tr>"
    names = {c[0]: c[1] for c in CLUES}
    for e in sorted(lst, key=lambda x: (x["d"], x["s"]), reverse=True)[:40]:
        cells = ""
        for hz in HORIZONS:
            x = e.get("h%d" % hz)
            cells += "<td>%s</td>" % ("%s %+.1f%%" % ("SPURT" if x["sp"] else "no", x["ret"]) if x else "following")
        out += ("<tr><td>%s</td><td><a href='/fundamentals?sym=%s' target=_blank rel=noopener>%s</a></td><td>%s</td><td>%s</td>%s</tr>"
                % (_h.escape(e["d"]), _q(e["s"], safe=""), _h.escape(e["s"]), _h.escape(", ".join(names.get(k, k) for k in e.get("clues", []))), e.get("close", "-"), cells))
    return out + "</table>"


def install(app):
    """Starts the weekend study and adds the page /spurt_study. Never raises."""
    try:
        if app is None or any(r.rule == "/spurt_study" for r in app.url_map.iter_rules()):
            return
        app.add_url_rule("/spurt_study", "spurt_study_page", lambda: page_html())

        def _csv():
            from flask import Response
            return Response(csv_text(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=spurt_watch_scorecard_%s.csv" % _ist().strftime("%d-%m-%Y")})
        app.add_url_rule("/spurt_study.csv", "spurt_study_csv", _csv)
        def _csv2():
            from flask import Response
            return Response(stocks_csv(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=spurt_stocks_list_%s.csv" % _ist().strftime("%d-%m-%Y")})
        app.add_url_rule("/spurt_study_stocks.csv", "spurt_study_stocks_csv", _csv2)
        threading.Thread(target=_kick_loop, name="spurt_study_kick", daemon=True).start()
    except Exception as e:
        log.warning("spurt study not started: %s", e)
