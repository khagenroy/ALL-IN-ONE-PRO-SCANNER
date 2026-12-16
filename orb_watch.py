"""
ORB WATCH  (alerts on the Alerts page, Scanner tab)

Every stock that comes to the Alerts page (a scanner alert: Early Combo Buy, First Volume Candle, Strong Buy, spurt ...) is
watched for the break of its 15-minute OPENING RANGE (high / low of 09:15-09:30 IST; ORB_MINUTES to change).

  BREAK UP    a 5-minute candle CLOSES above the range high  -> alert "ORB 15-min BREAK UP - SYMBOL"
  BREAK DOWN  a 5-minute candle CLOSES below the range low   -> alert "ORB 15-min BREAK DOWN - SYMBOL"

  * It is a real break only: the candle must CLOSE beyond the range (a wick does not count) and the candle before it must NOT
    already have closed beyond the same side (so a stock that was above the range all along is not announced as a break).
  * Only breaks that happen AFTER the stock came to the Alerts page are announced (it is watched from the moment it appears).
  * One alert per stock per side per day. A stock can have one BREAK UP and one BREAK DOWN.
  * Checked once after every 5-minute candle closes (about 20 seconds after), from 09:30 to 15:25 IST, Monday to Friday.
  * The alert goes the same way as every scanner alert: the Alerts page (Scanner tab), the phone (ntfy) and Telegram.
  * Read-only: it places no order and changes no signal.

Cost: one 5-minute candle download per watched stock per check (about 4 a second at most), none for a stock after both of its
sides have been announced. The list of watched stocks is capped (ORB_WATCH_MAX).

ENV (optional): ORB_WATCH_AUTORUN=true  ORB_MINUTES=15  ORB_WATCH_MAX=400  ORB_WATCH_PHONE=true
"""

import os
import re
import json
import time
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd

log = logging.getLogger("orb_watch")
IST = ZoneInfo("Asia/Kolkata")

AUTORUN = os.environ.get("ORB_WATCH_AUTORUN", "true").strip().lower() == "true"
ORB_MINUTES = int(os.environ.get("ORB_MINUTES", "15") or "15")
MAX_WATCH = int(os.environ.get("ORB_WATCH_MAX", "400") or "400")
SPURT10_SRC = os.environ.get("ORB_WATCH_SPURT10", "true").strip().lower() == "true"      # ADDED: also watch every stock listed on the Spurt10 page today
SPURT10_MIN_MULT = float(os.environ.get("ORB_WATCH_SPURT10_MIN_MULT", "0") or "0")        # 0 = every listed stock; e.g. 5 = only stocks at 5x or more
PHONE = os.environ.get("ORB_WATCH_PHONE", "true").strip().lower() == "true"
CALL_GAP = 0.25                      # seconds between two candle downloads
FIRST_CHECK = (9, 30)                # the range is complete when the 09:15 + ORB_MINUTES candle has closed
LAST_CHECK = (15, 25)

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
STATE_PATH = os.path.join(RESULTS_DIR, "orb_watch_state.json")

_TOKEN = re.compile(r"[A-Z0-9][A-Z0-9&\-]{1,19}")
_state = {"date": None, "alerted": [], "ranges": {}, "info": {}}      # alerted: ["SYMBOL|UP", ...]; ranges: {sym: [high, low]}; info: what the page table shows
_ids = {}
_symset = {"set": None}


# ------------------------------------------------------------------ state
def _load_state(today):
    if _state["date"] == today:
        return
    st = {"date": today, "alerted": [], "ranges": {}, "info": {}}
    try:
        with open(STATE_PATH, "r", encoding="utf-8") as f:
            d = json.load(f)
        if d.get("date") == today:
            st["alerted"] = list(d.get("alerted", []))
            st["ranges"] = dict(d.get("ranges", {}))
            st["info"] = dict(d.get("info", {}))
    except Exception:
        pass
    _state.update(st)


def _save_state():
    try:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        tmp = STATE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(_state, f)
        os.replace(tmp, STATE_PATH)
    except Exception as e:
        log.warning("ORB watch: state not saved: %s", e)


# ------------------------------------------------------------------ which stocks came to the Alerts page
def _equity_symbols():
    if _symset["set"] is None:
        try:
            from scrip_master import get_all_nse_equity_symbols
            s = set(get_all_nse_equity_symbols())
            if len(s) >= 500:
                _symset["set"] = s
        except Exception as e:
            log.warning("ORB watch: symbol list not available: %s", e)
    return _symset["set"] or set()


def symbols_in_alert(title, msg, valid):
    """The NSE symbols named in one alert: the first word of each line, and the word after ' - ' in the title."""
    out = []
    parts = [str(l).strip() for l in str(msg or "").splitlines() if str(l).strip()]
    cands = [p.split()[0] for p in parts if p.split()]
    t = str(title or "")
    if " - " in t:
        cands.append(t.rsplit(" - ", 1)[1].strip().split()[0] if t.rsplit(" - ", 1)[1].strip() else "")
    for c in cands:
        c = c.strip(",.;:()[]").upper()
        if c in valid and c not in out:
            out.append(c)
    return out


def watched_stocks(today_day, rows=None):
    """{symbol: (first_seen_epoch, first_title)} for every stock named in a SCANNER alert today (oldest alert first)."""
    valid = _equity_symbols()
    if not valid:
        return {}
    if rows is None:
        import auth_gate
        rows = auth_gate._feed_all()
        topic_of = auth_gate._topic
        day_of = auth_gate._ist_day
    else:
        topic_of = lambda r: "scanner"
        day_of = lambda t: time.strftime("%Y-%m-%d", time.gmtime(float(t or 0) + 19800))
    out = {}
    for r in sorted(rows, key=lambda x: float(x.get("t", 0) or 0)):
        try:
            if day_of(r.get("t", 0)) != today_day or topic_of(r) != "scanner":
                continue
            title = str(r.get("title", ""))
            if title.upper().startswith("ORB 15"):          # its own alerts do not add stocks
                continue
            for s in symbols_in_alert(title, r.get("msg", ""), valid):
                if s not in out:
                    out[s] = (float(r.get("t", 0) or 0), title)
        except Exception:
            continue
        if len(out) >= MAX_WATCH:
            break
    return out


def spurt10_stocks(today_day, hist_path=None):
    """{symbol: (first_seen_epoch, 'Spurt10 12.3x 10:25')} for every stock listed on the Spurt10 page today (its history csv holds the top 30 of each cycle).
    first seen = the time of the first cycle that listed it, so a break needs a candle that closes AFTER that."""
    out = {}
    if not SPURT10_SRC:
        return out
    try:
        import pandas as pd
        p = hist_path or os.path.join(RESULTS_DIR, "spurt10_history.csv")
        if not os.path.exists(p):
            return out
        h = pd.read_csv(p, dtype=str, usecols=["date", "run", "symbol", "multiple"])
        h = h[h["date"] == today_day]
        valid = _equity_symbols()
        for _, r in h.iterrows():                       # the file is written oldest cycle first
            sym = str(r["symbol"]).strip().upper()
            if sym in out or (valid and sym not in valid):
                continue
            try:
                mult = float(r["multiple"])
            except Exception:
                mult = 0.0
            if mult < SPURT10_MIN_MULT:
                continue
            run = str(r["run"])                         # 'YYYY-MM-DD HH:MM:SS IST' or 'HH:MM'
            hhmm = run.split(" ")[1][:5] if " " in run else run[:5]
            try:
                import calendar
                ep = calendar.timegm(time.strptime(today_day + " " + hhmm, "%Y-%m-%d %H:%M")) - 19800      # IST wall clock -> epoch
            except Exception:
                continue
            out[sym] = (ep, "Spurt10 %.1fx at %s" % (mult, hhmm))
    except Exception as e:
        log.warning("ORB watch: Spurt10 list not read: %s", e)
    return out


# ------------------------------------------------------------------ the break test (pure function, tested without Dhan)
def find_breaks(df, now_ist, first_seen_epoch, orb_minutes=ORB_MINUTES):
    """df = 5-minute candles (index = UTC clock of the candle start, columns high/low/close). Returns (range, events)
    where range = (high, low) of today's first orb_minutes minutes or None, and events = [(side, candle_end 'HH:MM', close)]
    for every candle that CLOSED beyond the range after a candle that had not closed beyond that same side."""
    if df is None or len(df) == 0:
        return None, []
    ist = df.index + pd.Timedelta(minutes=330)
    today = now_ist.date()
    keep = [t.date() == today for t in ist]
    d = df[keep]
    if len(d) == 0:
        return None, []
    ist = d.index + pd.Timedelta(minutes=330)
    mins = (ist.hour * 60 + ist.minute) - (9 * 60 + 15)
    need = orb_minutes // 5
    part = d[(mins >= 0) & (mins < orb_minutes)]
    if len(part) < need:
        return None, []
    hi, lo = float(part["high"].max()), float(part["low"].min())
    now_min = now_ist.hour * 60 + now_ist.minute
    events, prev = [], "in"
    for i in range(len(d)):
        m = int(mins[i])
        if m < orb_minutes:
            continue
        end_min = (9 * 60 + 15) + m + 5                     # the candle is closed only when its 5 minutes are over
        if end_min > now_min:
            break
        c = float(d["close"].iloc[i])
        pos = "up" if c > hi else ("down" if c < lo else "in")
        if pos != prev and pos in ("up", "down"):
            end_epoch = datetime(now_ist.year, now_ist.month, now_ist.day, end_min // 60, end_min % 60, tzinfo=IST).timestamp()
            if end_epoch >= first_seen_epoch:
                events.append(("UP" if pos == "up" else "DOWN", "%02d:%02d" % (end_min // 60, end_min % 60), c))
        prev = pos
    return (hi, lo), events


def last_close_info(df, now_ist, orb_minutes=ORB_MINUTES):
    """(candle_end 'HH:MM', close) of the newest CLOSED 5-minute candle after the range, or (None, None)."""
    try:
        ist = df.index + pd.Timedelta(minutes=330)
        d = df[[t.date() == now_ist.date() for t in ist]]
        ist = d.index + pd.Timedelta(minutes=330)
        mins = (ist.hour * 60 + ist.minute) - (9 * 60 + 15)
        now_min = now_ist.hour * 60 + now_ist.minute
        best = None
        for i in range(len(d)):
            m = int(mins[i])
            if m >= orb_minutes and (9 * 60 + 15) + m + 5 <= now_min:
                best = ((9 * 60 + 15) + m + 5, float(d["close"].iloc[i]))
        return ("%02d:%02d" % (best[0] // 60, best[0] % 60), best[1]) if best else (None, None)
    except Exception:
        return (None, None)


# ------------------------------------------------------------------ alert
def _alert(sym, side, hhmm, close, rng, first_title, first_epoch):
    hi, lo = rng
    width = (hi - lo) / lo * 100.0 if lo else 0.0
    t_first = time.strftime("%H:%M", time.gmtime(first_epoch + 19800))
    if side == "UP":
        title = "ORB 15-min BREAK UP - %s" % sym
        l1 = "%s  closed Rs %.2f ABOVE the 15-min range high Rs %.2f (candle ending %s)" % (sym, close, hi, hhmm)
    else:
        title = "ORB 15-min BREAK DOWN - %s" % sym
        l1 = "%s  closed Rs %.2f BELOW the 15-min range low Rs %.2f (candle ending %s)" % (sym, close, lo, hhmm)
    body = "\n".join([l1, "Range 09:15-09:30: low Rs %.2f  high Rs %.2f  (width %.2f%%)" % (lo, hi, width),
                      "Came to the alerts page at %s: %s" % (t_first, first_title[:80])])
    if not _deliver(title, body, side):
        return False
    log.info("ORB watch: %s", title)
    return True


def _deliver(title, body, side):
    """The same route as every other scanner alert: ONE post to ntfy. The scanner itself copies that post to the Alerts page
    (Scanner tab), to Telegram (when TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID are set) and the phone push. If no ntfy topic is set,
    or PHONE is off, it writes the Alerts page and Telegram directly. Returns False only when nothing could be written."""
    topic = ""
    try:
        import auth_gate
        topic = auth_gate.alert_topic()
    except Exception:
        topic = os.environ.get("NTFY_TOPIC", "").strip()
    if PHONE and topic:
        try:
            import requests
            requests.post("https://ntfy.sh/%s" % topic, data=body.encode("utf-8"), timeout=8,
                          headers={"Title": title, "Priority": "high", "Tags": "chart_with_upwards_trend" if side == "UP" else "chart_with_downwards_trend"})
            return True
        except Exception as e:                       # the Alerts page copy is written before ntfy is called, so the page already has it
            log.warning("ORB watch: ntfy failed: %s", e)
            return True
    try:
        import auth_gate
        auth_gate._feed_add(title, body, "high")
    except Exception as e:
        log.warning("ORB watch: alerts page failed: %s", e)
        return False
    try:
        import threading
        import early_follow
        threading.Thread(target=early_follow._tg_push, args=(title, body), daemon=True, name="orb-watch-telegram").start()
    except Exception as e:
        log.warning("ORB watch: telegram failed: %s", e)
    return True


CSV_PATH = os.path.join(RESULTS_DIR, "orb_watch.csv")
CSV_HEAD = ["Symbol", "Came to alerts page", "First alert", "Range low", "Range high", "Last closed candle", "Last close", "Now vs range", "BREAK UP alert", "BREAK DOWN alert"]


def _write_table(watch):
    """results/orb_watch.csv = the table of the /orb_watch page (every watched stock, newest arrival last)."""
    try:
        import csv
        os.makedirs(RESULTS_DIR, exist_ok=True)
        tmp = CSV_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(CSV_HEAD)
            for sym, (seen, title) in watch.items():
                i = _state["info"].get(sym, {})
                w.writerow([sym, time.strftime("%H:%M", time.gmtime(seen + 19800)), title[:70],
                            i.get("lo", ""), i.get("hi", ""), i.get("at", ""), i.get("close", ""), i.get("pos", "range not ready"),
                            i.get("up", ""), i.get("down", "")])
        os.replace(tmp, CSV_PATH)
    except Exception as e:
        log.warning("ORB watch: table not written: %s", e)


# ------------------------------------------------------------------ one check of every watched stock
def _fetch(sym):
    import live_scanner as ls
    from scrip_master import get_security_id_and_segment
    sid = _ids.get(sym)
    if sid is None:
        sid, seg = get_security_id_and_segment(sym)
        if not sid or seg != "NSE_EQ":
            return None
        _ids[sym] = sid
    d = _from_other_scans(str(sid))
    if d is not None:
        _stat["reused"] += 1
        return d
    _stat["own"] += 1
    return ls.fetch_intraday_history(str(sid), "NSE_EQ", 5, 3)


# ------------------------------------------------------------------ ADDED: reuse the 5-minute candles the other scans have just downloaded
# Spurt10, Early spurt / Combo and the other scans already download 5-minute candles from Dhan (no shared store existed). This module
# remembers a small copy (high / low / close of the last 200 candles) of every 5-minute download any scan makes, and uses it when it is
# provably fresh: it must hold the candle that just closed AND must have been downloaded after that candle closed (so it is a complete candle).
# Otherwise this module downloads the stock itself, as before. Set ORB_WATCH_REUSE=false to switch the reuse off.
REUSE = os.environ.get("ORB_WATCH_REUSE", "true").strip().lower() == "true"
_recent = {}                                  # security id -> (download time epoch, DataFrame high/low/close)
_stat = {"reused": 0, "own": 0}
_ctx = {"now": None}
_wrapped = {"done": False}


def _install_recorder():
    if _wrapped["done"] or not REUSE:
        return
    try:
        import live_scanner as ls
        orig = ls.fetch_intraday_history

        def wrapper(security_id, exchange_segment, interval, history_days, *a, **k):
            df = orig(security_id, exchange_segment, interval, history_days, *a, **k)
            try:
                if interval == 5 and exchange_segment == "NSE_EQ" and df is not None and len(df):
                    _recent[str(security_id)] = (time.time(), df[["high", "low", "close"]].iloc[-200:].copy())
            except Exception:
                pass
            return df
        wrapper._orb_wrapped = True
        if not getattr(orig, "_orb_wrapped", False):
            ls.fetch_intraday_history = wrapper
        _wrapped["done"] = True
    except Exception as e:
        log.warning("ORB watch: could not reuse other scans' candles: %s", e)


def _from_other_scans(sid, now_ist=None, now_epoch=None):
    """A fresh copy held by another scan's download, or None. Fresh = it holds the candle that closed last AND was downloaded after that candle ended."""
    try:
        if not REUSE or sid not in _recent:
            return None
        now_ist = now_ist or _ctx["now"]
        if now_ist is None:
            return None
        t_dl, df = _recent[sid]
        ep = now_epoch if now_epoch is not None else time.time()
        if ep - t_dl > 600:
            return None
        # the candle that just closed started at: now minus 5 minutes, rounded down to a 5-minute mark (IST wall clock)
        m = now_ist.hour * 60 + now_ist.minute
        last_start = ((m - 5) // 5) * 5                       # minutes since midnight IST
        # the download must have happened at least 5 seconds after that candle ended
        ended_ist = now_ist.replace(hour=(last_start + 5) // 60, minute=(last_start + 5) % 60, second=0, microsecond=0)
        ended_epoch = ended_ist.timestamp()
        if t_dl < ended_epoch + 5:
            return None
        ist = df.index + pd.Timedelta(minutes=330)
        today = now_ist.date()
        mm = [(t.hour * 60 + t.minute) for t in ist if t.date() == today]
        if not mm or max(mm) < last_start:
            return None
        return df
    except Exception:
        return None


def check_once(now_ist, fetch=None, rows=None):
    """Checks every watched stock once. Returns the number of alerts written."""
    fetch = fetch or _fetch
    today = now_ist.strftime("%Y-%m-%d")
    _load_state(today)
    _ctx["now"] = now_ist
    _stat["reused"] = _stat["own"] = 0
    _install_recorder()
    for _k in [k for k, v in _recent.items() if time.time() - v[0] > 1200]:
        _recent.pop(_k, None)
    watch = watched_stocks(today, rows)
    for _s, _v in spurt10_stocks(today).items():              # ADDED: the Spurt10 page's stocks are watched too (earliest arrival wins)
        if (_s not in watch or _v[0] < watch[_s][0]) and (_s in watch or len(watch) < MAX_WATCH):
            watch[_s] = _v
    sent = 0
    for sym, (seen, first_title) in watch.items():
        if "%s|UP" % sym in _state["alerted"] and "%s|DOWN" % sym in _state["alerted"]:
            continue
        try:
            df = fetch(sym)
        except Exception as e:
            log.warning("ORB watch: %s candles failed: %s", sym, e)
            df = None
        if fetch is _fetch:
            time.sleep(CALL_GAP)
        rng, events = find_breaks(df, now_ist, seen)
        if rng is None:
            continue
        _state["ranges"][sym] = [rng[0], rng[1]]
        at, lc = last_close_info(df, now_ist)
        inf = _state["info"].setdefault(sym, {})
        inf.update(lo=round(rng[1], 2), hi=round(rng[0], 2), at=at or "", close=round(lc, 2) if lc is not None else "")
        inf["pos"] = ("range ready, no closed candle yet" if lc is None else ("ABOVE the range" if lc > rng[0] else ("BELOW the range" if lc < rng[1] else "INSIDE the range")))
        for side, hhmm, close in events:
            key = "%s|%s" % (sym, side)
            if key in _state["alerted"]:
                continue
            if _alert(sym, side, hhmm, close, rng, first_title, seen):
                _state["alerted"].append(key)
                inf["up" if side == "UP" else "down"] = hhmm
                sent += 1
    _write_table(watch)
    _save_state()
    return sent


# ------------------------------------------------------------------ loop
def loop():
    log.info("ORB watch started (range %s min, max %s stocks, phone %s)", ORB_MINUTES, MAX_WATCH, PHONE)
    done_slot = None
    while True:
        try:
            now = datetime.now(IST)
            hm = (now.hour, now.minute)
            if now.weekday() < 5 and FIRST_CHECK <= hm <= LAST_CHECK:
                slot = (now.strftime("%Y-%m-%d"), now.hour, now.minute // 5)
                if slot != done_slot and (now.minute % 5 > 0 or now.second >= 20):      # once per 5-minute slot, from 20 seconds after the candle closed
                    done_slot = slot
                    t0 = time.time()
                    n = check_once(now)
                    log.info("ORB watch: check done in %.0f s, %s new alert(s), candles reused from other scans %s, own Dhan calls %s", time.time() - t0, n, _stat["reused"], _stat["own"])
        except Exception as e:
            log.exception("ORB watch cycle failed: %s", e)
        time.sleep(15)
