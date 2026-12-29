"""
VERSION: v61 (28 Dec 2026, the FIRST VOLUME CANDLE phone alert gets one more line: upper circuit, day high, touched or not (from circuits.py). Signals and orders are unchanged.)
VERSION: v60 (9 Dec 2026, the FIRST VOLUME CANDLE and STRONG BUY orders that this file already sends to the Dhan bridge are ALSO sent, as the same message, to the FYERS swing bridge when its address is given (FYERS_URL below or the Render setting FYERS_BRIDGE_URL). Empty address = nothing changes. The Dhan sending, all rules and the pages are unchanged; COMBO BUY is not sent to Fyers (FYERS_KINDS).)
VERSION: v59 (3 Dec 2026, the carried-over STRONG BUY list (page and CSV) gets two columns for the BOX SIZE: how many candles the box lasted, and its height in % (box top - box bottom) / box bottom. Lists stored before v59 show "-" until the next scan. Nothing else changed from v58.)
VERSION: v58 (3 Dec 2026, the carried-over STRONG BUY list now leaves out thin / illiquid stocks: the median turnover (volume x close) of the stock's last 50 five-minute candles must be at least CARRY_MIN_TURNOVER = Rs 1 lakh per candle (0 = off). The status line shows how many thin stocks were left out. Nothing else changed from v56.)
VERSION: v56 (3 Dec 2026, the TREND CHECK is stricter: on BOTH the daily and the weekly chart the SMA 21 must be rising AND the last close must be above the SMA 60 (FW_TREND_SLOW). Night file and live back-up use the same rule; a night file of the old rule is ignored). VERSION: v55 (3 Dec 2026, the TREND CHECK data (daily + weekly SMA 21 rising yes/no) is now built at NIGHT: after the 15:45 all-stock scan, the same run downloads every stock's daily history (about 2 requests/s, no disk cache, only the yes/no is kept) and saves results/trend_sma21.json; the next morning the order check is an instant lookup, with the live download only as a back-up for a stock that is not in the file). VERSION: v54 (3 Dec 2026, TREND CHECK before an order goes to the bridge: the SMA 21 must be RISING on the DAILY chart and on the WEEKLY chart (this value above the one before), otherwise the order is not sent (row note 'not sent: daily/weekly SMA 21 not rising'); applies to FIRST VOLUME, COMBO BUY and STRONG BUY; alerts are not changed; FW_TREND_ON / FW_TREND_SMA below). VERSION: v53 (3 Dec 2026, the separate STRONG BUY ALERT is back to its old level (box breakout volume 1.5x, every alert as before); only the AUTO-TRADE of a STRONG BUY needs the breakout candle volume >= STRONG_TRADE_MULT = 5x the 50-candle average (checked at the candle close; weaker ones stay alert-only). v52 (replaced by v53: the alert itself was raised to 5x). v51 (3 Dec 2026, STRONG BUY also auto-trades: a CONFIRMED STRONG BUY is sent to the bridge as type STRONG_BUY, 1 share, the same way as COMBO BUY (waits for the price to break the signal high, same checks); needs the bridge app.py that knows STRONG_BUY). v50 (3 Dec 2026, ONLY STRONG BUY / COMBO BUY / FIRST VOLUME may auto-trade: the older ALL IN ONE PRO scanner auto-trade (SWEEP, OB MITIGATION, VS SELL, VS BUY, SPURT BUY, SPURT SELL -> bridge via scanner_trade.py) is switched off here at start-up (ONLY_THREE_AUTO = True); no other file needs replacing). v49 (2 Dec 2026, CSV of the carried-over STRONG BUY list: /combo_carry.csv (link on /combo_carry), file name carries the date). v48 (2 Dec 2026, /top_traded.txt?part=1 and ?part=2 = ranks 1-500 and 501-1000 (a TradingView watchlist holds 500). v47 (2 Dec 2026, MOST TRADED 1000: the scan after 15:45 saves the 1000 stocks with the highest average daily traded value (no extra download); downloads /top_traded.csv and /top_traded.txt (NSE:SYMBOL list to import into a TradingView watchlist), linked on /combo_early. v46 (2 Dec 2026, /combo_early shows the FIRST VOLUME CANDLE list: every stock looked at today, why it is on the list (own avg multiple / turnover / shares / screen) and the result (waiting / checked / SIGNAL). v45 (2 Dec 2026, FIRST VOLUME CANDLE: after the close the all-stock scan saves each stock OWN average volume (last 50 candles) to results/fv_avg50.json (no extra download); next morning, before 09:40, every stock whose day volume is >= 6x its own average is looked at - price-neutral, no turnover; the v44 lists stay as the back-up. v44 (2 Dec 2026, FIRST VOLUME CANDLE: before 09:40 the stocks looked at are the top 120 by turnover PLUS the top 150 by shares traded (price-neutral, so cheaper stocks with a real 10x spurt are no longer hidden behind expensive ones); downloads per look 15 -> 30). v43 (1 Dec 2026, fix: saving the ticked stocks on /combo_plan failed (the re module was not imported in plan_save)). v42 (1 Dec 2026, /combo_plan is a FORM: tick boxes + editable entry / SL / qty / targets; only the ticked stocks are saved into the order watcher (nothing is loaded automatically any more)). v41 (1 Dec 2026, the frozen plan leaves out confirmed signals whose price has already reached T1 or touched the SL later the same day (same test as the missed list); the page names them). v40 (1 Dec 2026, the frozen /combo_plan is loaded into the existing order WATCHER (plan_page): next trading day it follows the stocks on closed 5-minute candles and sends the order to the bridge when the entry breaks (same checks as /plan; planned flag; bridge rules + scanner-auto switch apply). Max 12 stocks, strongest first. A hand-typed /plan is never replaced). v39 (1 Dec 2026, /combo_plan is FROZEN: the plan is made once after 16:15 (after the carry scan) and shown unchanged until the next trading day's freeze; /combo_plan?live=1 = live view, ?refreeze=1 = make it again now). v38 (1 Dec 2026, /combo_plan also lists the day's missed signals (LATE) and the carried-over STRONG BUY list). v37 (1 Dec 2026, new page /combo_plan: the PLAN of the CONFIRMED signals (first volume candle, combo buy, strong buy) for the next trading day, strongest first; read-only, no order). v36 (1 Dec 2026, the table header row stays visible (sticky, below the top bar) while scrolling on /combo_early, /combo_missed, /combo_carry and /early_follow). v35 (1 Dec 2026, the titles of the 5-minute alerts now say so: FIRST VOLUME CANDLE BUY (5-min), EARLY COMBO BUY (5-min), EARLY STRONG BUY (5-min) / 5-MIN, first volume candle forming (5-min)). v34 (1 Dec 2026, the FIRST VOLUME CANDLE look is separate from the 10-minute spurt list again: it uses 5-minute candles only and does not look at the early spurt list first). v33 (1 Dec 2026, FIRST VOLUME CANDLE alerts came up to 10 minutes late: a stock was looked at only ONCE per 5-minute candle, also when Dhan had no data for it yet, and the list was only the top 60 by turnover. Now: stocks on the early spurt list are looked at first, the turnover list is 120 before 09:40, and a stock without today's data is looked at again on the next look). v32 (1 Dec 2026, the MISSED signals have their own page /combo_missed (+ /combo_missed.csv); they no longer appear in the /combo_early list or its CSV). v31 (1 Dec 2026, missed signals whose price has already reached T1 or touched the SL are left out). v30 (1 Dec 2026, ALERT RELAY: POST /alert_relay lets the Dhan bridge and the F&O scanner send their alerts through the scanner's own routes (/alerts page, Telegram, own phone push), tagged [BRIDGE] / [F&O]). v29 (1 Dec 2026, the hourly check now sends ONE phone notification 'EARLY: MISSED SIGNALS (n)' when it adds new missed signals). v28 (1 Dec 2026, the 'near the entry' limit is now +/-0.5 R (half the signal's own risk), not 0.5 %). v27 (1 Dec 2026, HOURLY MISSED-SIGNAL CHECK: every hour 10:05-15:05 the stocks of today's spurts list (spurt10 early hits + top-30 history + followed stocks) are checked for a FIRST VOLUME CANDLE / COMBO the live look missed; those within +/-0.5R of entry are added as LATE rows (no alert, no order). Light: about 1.4 downloads/s, max 150 stocks).
VERSION: v26 (1 Dec 2026, MISSED SIGNALS: the scan after 15:45 (and the morning catch-up) now also checks every stock's FIRST VOLUME CANDLE of the day and every COMBO BUY with the same rules as the live alerts and adds the ones the live look missed to the records / CSV with status LATE (no alert, no bridge order) - only those whose price at the candle close was within +/-0.5% of the entry; the CSV follow-up columns are filled for them as for the others) = v25 (1 Dec 2026, the page /alerts_phone starts like the other pages (<html><head><meta viewport>, no doctype / charset meta) because the scanner's top bar was shown as text on it) = v24 (1 Dec 2026, OWN phone alerts (web push): page /alerts_phone, every ntfy alert is also pushed to the registered Android phones; keys on the persistent disk; needs pywebpush in requirements.txt) = v23 (1 Dec 2026, new phone heads-up 'EARLY: FIRST VOLUME CANDLE FORMING' while the 5-minute candle is still forming (volume already >= 10x, green, closing near its high, above the SMAs): PREPARE ONLY, the buy stays the 'FIRST VOLUME CANDLE BUY' after the close) = v22 (1 Dec 2026, the carried-over STRONG BUY list has its own page /combo_carry; /combo_early shows only the status lines and today's signals; each page links to the other) = v21 (1 Dec 2026, Telegram copy of every phone alert of the scanner service (Render settings TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID; ntfy stays on); an ntfy answer 'alert switched off' is now counted as FAILED, not as sent) = v20 (1 Dec 2026, ntfy.sh refused every alert from 09:57 with HTTP 429 'daily message quota reached' - EARLY STRONG BUYs are now sent as ONE phone message per look instead of one per stock (FIRST VOLUME CANDLE and COMBO BUY stay one message each); a 429 is no longer retried) = v19 (1 Dec 2026, the status paragraph (scan status, last look, 'Phone alerts ... sent OK / FAILED') now sits ABOVE the carried-over list, so it is visible without scrolling past the 300+ rows) = v18 (1 Dec 2026, the TradingView links of /combo_early open his chart layout 0EgLLSCs) = v17 (1 Dec 2026, the 2-day follow-up (fu_ columns of the CSV) now also covers every STRONG BUY alert that was not FADED, with a cap of 400 downloads per run) = v16 (1 Dec 2026, every stock name on /combo_early - the alert rows and the carried-over STRONG BUY list - is now a link that opens its TradingView chart (5-minute, his saved layout) in a new tab) = v15 (1 Dec 2026, the carried-over STRONG BUY list is ALWAYS the newest stored scan on /combo_early whichever day is clicked, with a link to it at the top of the page; page header says v15) = v14 (30 Nov 2026, a COMBO row now also shows the box and the volume / body of its Strong Buy candle, to compare with the chart) = v13 (30 Nov 2026, phone alerts: ntfy's answer is now checked, a refused alert is sent again twice, failures are logged and shown on the page) = v12 (30 Nov 2026, follow-up data: every FIRST VOLUME CANDLE / COMBO signal is followed for the signal day and the next 2 trading days (entry, SL / T1-T3 day, close and open in R) and written into the CSV after 16:00) = v11 (30 Nov 2026, FIRST VOLUME CANDLE and COMBO BUY are sent to the Dhan bridge as a 1-share stop entry when price breaks the signal high; the bridge's scanner-auto switch is the gate) = v10 (30 Nov 2026, + FIRST VOLUME CANDLE alert at about 09:21 for all stocks: first spurt candle of the day, green, strong close, above SMA 9/21/60 in order; Entry = high, SL = low, Qty at Rs 2000 risk) = v9 (30 Nov 2026, the page now says v9, that ALL stocks are screened, and shows the last look: time, candidates, downloads) = v8 (30 Nov 2026, the carry-over scan goes slowly while the market is open so it cannot starve the live alerts) = v7 (30 Nov 2026, a carry-over scan stored before 15:45 is repeated after 15:45) = v6 (30 Nov 2026, + morning catch-up: if yesterday's Strong Buys were never stored, one scan runs before the open) = v5 (30 Nov 2026, gentler on Dhan: fewer downloads per look + a 'combo early: looked at N' log line) = v4 (30 Nov 2026) = the 24 Nov early swing follow list + EARLY COMBO BUY (Strong Buy, then a 5x spurt; Entry = high of the signal candle; Qty at Rs 2000 risk) + a separate EARLY STRONG BUY alert, both for ALL stocks through a cheap quote screen + the end-of-day Strong Buy carry-over scan. Page /combo_early, CSV /combo_early.csv. ALERT ONLY, no order.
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

# ---- v21: TELEGRAM COPY of every phone alert. ntfy.sh refuses messages once its free daily quota is used ("HTTP 429 daily message quota reached"). When the Render settings TELEGRAM_BOT_TOKEN and
#      TELEGRAM_CHAT_ID exist, every ntfy alert that is really sent (not the ones another part of the scanner has switched off) is ALSO sent to Telegram, even when ntfy itself refuses it.
#      This works for ALL alerts of the scanner service (spurt10 alerts too) because it wraps requests.post once. Nothing is sent when the two settings are missing.
_tg = {"on": False, "ok": 0, "fail": 0, "at": "-", "code": "-"}


def _tg_install():
    try:
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        if not token or not chat:
            return
        import requests as _rq
        if getattr(_rq.post, "_tg_mirror", False):
            return
        _prev = _rq.post

        def _tg_send(title, body):
            try:
                text = (title + "\n" + body)[:3900]
                r = _prev("https://api.telegram.org/bot%s/sendMessage" % token, json={"chat_id": chat, "text": text, "disable_web_page_preview": True}, timeout=10)
                _tg["at"], _tg["code"] = datetime.now(IST).strftime("%H:%M:%S"), r.status_code
                if 200 <= r.status_code < 300:
                    _tg["ok"] += 1
                else:
                    _tg["fail"] += 1
                    log.warning("telegram copy refused: HTTP %s %s", r.status_code, (r.text or "")[:120])
            except Exception as e:
                _tg["fail"] += 1
                _tg["at"], _tg["code"] = datetime.now(IST).strftime("%H:%M:%S"), "error"
                log.warning("telegram copy failed: %s", e)

        def _post(url, *a, **kw):
            resp = _prev(url, *a, **kw)
            try:
                if isinstance(url, str) and "ntfy.sh/" in url and "switched off" not in str(getattr(resp, "text", "")):
                    title = str((kw.get("headers") or {}).get("Title", ""))
                    body = kw.get("data", a[0] if a else "")
                    if isinstance(body, (bytes, bytearray)):
                        body = bytes(body).decode("utf-8", "replace")
                    threading.Thread(target=_tg_send, args=(title, str(body or "")), daemon=True, name="telegram-copy").start()
            except Exception:
                pass
            return resp
        _post._tg_mirror = True
        _rq.post = _post
        _tg["on"] = True
        log.info("telegram copy of the phone alerts is ON")
    except Exception as e:
        log.warning("telegram copy could not start: %s", e)


RELAY_KEY = "e771965dfc56a2138f13293b927b3753b0260a5b"            # v30: shared secret of the alert relay (the same text sits in the bridge and F&O files; the page /alert_relay accepts only posts that carry it)


def _tg_push(title, body):
    """v30: sends one message to Telegram directly (for alerts that come through the relay). Never raises."""
    try:
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
        if not token or not chat:
            return
        import requests as _rq
        r = _rq.post("https://api.telegram.org/bot%s/sendMessage" % token, json={"chat_id": chat, "text": (title + "\n" + body)[:3900], "disable_web_page_preview": True}, timeout=10)
        _tg["at"], _tg["code"] = datetime.now(IST).strftime("%H:%M:%S"), r.status_code
        _tg["ok" if 200 <= r.status_code < 300 else "fail"] += 1
    except Exception as e:
        log.warning("relay: telegram failed: %s", e)


def relay_alert(source, title, body, prio="high"):
    """v30: an alert of ANOTHER service (bridge, F&O scanner): the same routes as the scanner's own alerts - /alerts page, Telegram, own phone push - tagged with the source. Not ntfy. Never raises."""
    try:
        src = "".join(ch for ch in str(source or "OTHER").upper() if ch.isalnum() or ch in " &_-")[:12] or "OTHER"
        t = "[%s] %s" % (src, str(title or "Alert")[:140])
        b = str(body or "")[:1500]
        try:
            import auth_gate
            auth_gate._feed_add(t, b, prio)
        except Exception as e:
            log.warning("relay: alerts page failed: %s", e)
        threading.Thread(target=_tg_push, args=(t, b), daemon=True, name="relay-telegram").start()
        threading.Thread(target=_wp_send, args=(t, b), daemon=True, name="relay-push").start()
    except Exception as e:
        log.warning("relay failed: %s", e)


_tg_install()


def _tg_line():
    if not _tg["on"]:
        return "<p style='color:#9fb0c0'>Telegram copy of the alerts: not set up (the Render settings TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are missing).</p>"
    return "<p style='color:#9fb0c0'>Telegram copy of the alerts: %d sent OK, %d FAILED; last %s HTTP %s.</p>" % (_tg["ok"], _tg["fail"], _tg["at"], _tg["code"])


# ---- v24: OWN PHONE ALERTS (web push). The phone opens /alerts_phone once, taps "Allow alerts"; from then on every alert that goes to ntfy is also pushed to the phone by the scanner itself (no ntfy quota, no Telegram).
#      The keys are made automatically and kept on the persistent disk (results folder); nothing to set on Render. Needs the python package pywebpush (requirements.txt); without it the page says so and nothing else is affected.
_wp = {"on": False, "ok": 0, "fail": 0, "at": "-", "code": "-", "err": ""}
_wp_lock = threading.RLock()
WP_KEYS = os.path.join(sw.RESULTS_DIR, "webpush_vapid_private.pem")
WP_SUBS = os.path.join(sw.RESULTS_DIR, "webpush_subs.json")


def _wp_pub():
    """Public key (base64url, uncompressed point) for the browser; makes the key pair the first time."""
    import base64
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    with _wp_lock:
        if not os.path.exists(WP_KEYS):
            os.makedirs(os.path.dirname(WP_KEYS), exist_ok=True)
            key = ec.generate_private_key(ec.SECP256R1())
            with open(WP_KEYS, "wb") as f:
                f.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        with open(WP_KEYS, "rb") as f:
            key = serialization.load_pem_private_key(f.read(), password=None)
    raw = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _wp_subs():
    try:
        with open(WP_SUBS, "r", encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, list) else []
    except Exception:
        return []


def _wp_save(subs):
    os.makedirs(os.path.dirname(WP_SUBS), exist_ok=True)
    tmp = WP_SUBS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(subs, f)
    os.replace(tmp, WP_SUBS)


def _wp_add(sub):
    if not isinstance(sub, dict) or not str(sub.get("endpoint", "")).startswith("https://") or not isinstance(sub.get("keys"), dict):
        return False
    with _wp_lock:
        subs = [x for x in _wp_subs() if x.get("endpoint") != sub["endpoint"]]
        subs.append({"endpoint": sub["endpoint"], "keys": {"p256dh": str(sub["keys"].get("p256dh", "")), "auth": str(sub["keys"].get("auth", ""))}})
        _wp_save(subs[-20:])
    return True


def _wp_send(title, body):
    """Push one alert to every stored phone. Never raises."""
    try:
        subs = _wp_subs()
        if not subs:
            return
        from pywebpush import webpush, WebPushException
        payload = json.dumps({"title": str(title)[:150], "body": str(body)[:1800]})
        dead = []
        for sub in subs:
            try:
                webpush(subscription_info=sub, data=payload, vapid_private_key=WP_KEYS, vapid_claims={"sub": "mailto:scanner@example.com"}, ttl=3600, timeout=10)
                _wp["ok"] += 1
                _wp["code"] = 201
            except WebPushException as e:
                code = getattr(getattr(e, "response", None), "status_code", 0)
                _wp["fail"] += 1
                _wp["code"] = code
                if code in (404, 410):
                    dead.append(sub["endpoint"])
                log.warning("phone push refused: HTTP %s %s", code, str(e)[:120])
            except Exception as e:
                _wp["fail"] += 1
                _wp["code"] = "error"
                log.warning("phone push failed: %s", e)
        _wp["at"] = datetime.now(IST).strftime("%H:%M:%S")
        if dead:
            with _wp_lock:
                _wp_save([x for x in _wp_subs() if x.get("endpoint") not in dead])
    except ImportError:
        _wp["err"] = "the package pywebpush is not installed (add it to requirements.txt)"
    except Exception as e:
        _wp["fail"] += 1
        log.warning("phone push could not start: %s", e)


def _wp_install():
    try:
        import requests as _rq
        if getattr(_rq.post, "_wp_mirror", False):
            return
        _prev = _rq.post

        def _post(url, *a, **kw):
            resp = _prev(url, *a, **kw)
            try:
                if isinstance(url, str) and "ntfy.sh/" in url and "switched off" not in str(getattr(resp, "text", "")):
                    title = str((kw.get("headers") or {}).get("Title", ""))
                    body = kw.get("data", a[0] if a else "")
                    if isinstance(body, (bytes, bytearray)):
                        body = bytes(body).decode("utf-8", "replace")
                    threading.Thread(target=_wp_send, args=(title, str(body or "")), daemon=True, name="phone-push").start()
            except Exception:
                pass
            return resp
        _post._wp_mirror = True
        _rq.post = _post
        _wp["on"] = True
        log.info("own phone alerts (web push) are ON")
    except Exception as e:
        log.warning("own phone alerts could not start: %s", e)


_wp_install()


def _wp_line():
    n = len(_wp_subs())
    if _wp["err"]:
        return "<p style='color:#ff7070'>Own phone alerts: %s.</p>" % html.escape(_wp["err"])
    return "<p style='color:#9fb0c0'>Own phone alerts: %d phone(s) registered, %d sent OK, %d FAILED; last %s HTTP %s. <a href='/alerts_phone' target='_blank' rel='noopener' style='color:#8ab4f8'>Set up / test a phone</a></p>" % (n, _wp["ok"], _wp["fail"], _wp["at"], _wp["code"])


_WP_SW = """self.addEventListener('push', function (e) {
  var d = {title: 'Scanner alert', body: ''};
  try { d = e.data.json(); } catch (x) {}
  e.waitUntil(self.registration.showNotification(d.title || 'Scanner alert', {body: d.body || '', tag: 'scanner-' + Date.now(), requireInteraction: false, data: {url: '/combo_early'}}));
});
self.addEventListener('notificationclick', function (e) {
  e.notification.close();
  e.waitUntil(clients.openWindow((e.notification.data && e.notification.data.url) || '/combo_early'));
});
"""


def wp_page_html():
    try:
        pub = _wp_pub()
        err = ""
    except Exception as e:
        pub, err = "", "keys could not be made: %s" % e
    try:
        import pywebpush  # noqa: F401
    except Exception:
        err = err or "the package pywebpush is not installed on the server - add the line  pywebpush  to requirements.txt and deploy again"
    return ("<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>Own phone alerts</title>"
            "<style>body{font-family:sans-serif;background:#0b1220;color:#e6edf3;padding:16px;max-width:640px;margin:auto}button{font-size:18px;padding:12px 18px;margin:8px 8px 8px 0;border-radius:8px;border:0;background:#2f6feb;color:#fff}"
            "a{color:#8ab4f8}#m{margin-top:14px;padding:10px;background:#16213a;border-radius:8px;min-height:24px}</style></head><body>"
            "<h2>Own phone alerts</h2><p>Open this page on the phone that should get the alerts (Android, Chrome). Tap <b>Allow alerts</b>, accept the question, then tap <b>Send a test alert</b>.</p>"
            + ("<p style='color:#ff7070'>%s</p>" % html.escape(err) if err else "") +
            "<button onclick='allow()'>Allow alerts</button><button onclick='testit()'>Send a test alert</button>"
            "<div id='m'></div><p><a href='/combo_early' target='_blank' rel='noopener'>Today's signals</a> &middot; <a href='/combo_carry' target='_blank' rel='noopener'>Carried-over list</a></p>"
            "<script>var PUB=" + json.dumps(pub) + ";function msg(t){document.getElementById('m').textContent=t}"
            "function b64(s){var p='='.repeat((4-s.length%4)%4),b=(s+p).replace(/-/g,'+').replace(/_/g,'/'),r=atob(b),o=new Uint8Array(r.length);for(var i=0;i<r.length;i++)o[i]=r.charCodeAt(i);return o}"
            "async function allow(){try{if(!('serviceWorker' in navigator)||!('PushManager' in window)){msg('This browser cannot receive alerts. Use Chrome on Android.');return}"
            "var reg=await navigator.serviceWorker.register('/alerts_phone_sw.js');await navigator.serviceWorker.ready;"
            "var perm=await Notification.requestPermission();if(perm!=='granted'){msg('Not allowed. Allow notifications for this site in the browser settings, then try again.');return}"
            "var sub=await reg.pushManager.getSubscription();if(!sub){sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(PUB)})}"
            "var r=await fetch('/alerts_phone_sub',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(sub)});"
            "msg(r.ok?'Done. This phone is registered. Tap Send a test alert.':'The server refused it: HTTP '+r.status)}catch(e){msg('Error: '+e)}}"
            "async function testit(){try{var r=await fetch('/alerts_phone_test',{method:'POST'});msg(await r.text())}catch(e){msg('Error: '+e)}}"
            "</script></body></html>")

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
                combo_tick()
                fv_tick()
                late_tick()
                try:
                    plan_freeze()
                except Exception as e2:
                    log.warning("plan freeze: %s", e2)
                fw_tick()
                fu_tick()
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
        "text-align:left;font-size:14px;vertical-align:top}th{color:#9fb0c0;position:sticky;top:var(--agh,56px);background:#0f1419;z-index:50;box-shadow:0 1px 0 #243040}a{color:#8ab4f8}@media(max-width:900px){.tw{overflow:auto;max-height:calc(100vh - 150px);-webkit-overflow-scrolling:touch}.tw table{display:table!important;min-width:900px}.tw th{top:0}}</style><script>(function(){function f(){var b=document.getElementById('ag-bar');document.documentElement.style.setProperty('--agh',(b?b.offsetHeight:0)+'px')}window.addEventListener('load',f);window.addEventListener('resize',f);document.addEventListener('DOMContentLoaded',f);setTimeout(f,300);setTimeout(f,1500)})()</script>")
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
                                   ("<div class=tw><table><tr><th>Candle</th><th>Stock</th><th>TF</th><th>Listed</th><th>Early alert</th><th>Status</th><th>Levels</th><th>What happened</th><th>Updated</th></tr>" + "".join(body) + "</table></div>")
                                   if body else "<p>No stock on the list for this day.</p>")


# ================================================================================================================ EARLY COMBO BUY  (ADDED 29 Nov 2026, named by Khagen)   page: /combo_early   CSV: /combo_early.csv
# The TradingView indicator SPURT COMBO v12 as an EARLY alert, ALERT ONLY (no order is sent).
#   COMBINED BUY = a CONSOL BOX STRONG BUY first, then within COMBO_SEQ_N 5-minute candles (counted across days, same candle allowed) a VS+SMA or a SPURT TREND (v12.11 rules) signal.
#   EARLY = the spurt candle is judged while it is STILL FORMING (volume so far already >= 10x the average of the 50 candles before it, price so far green, SMA / angle rules on the price now).
#   Which stocks are looked at: ALL stocks go through a cheap screen first (the quote reads spurt10_live already makes every 2 minutes cost no extra Dhan call); only the stocks whose volume pace and price jump
#   (COMBO_SCREEN_*) pass it, plus today's EARLY volume spurt list and the STRONG BUYs carried over from yesterday, have their 5-minute candles downloaded (<= COMBO_MAX_FETCH per look).
#   Two alerts: EARLY STRONG BUY (CONSOL BOX breakout) on its own, and EARLY COMBO BUY (a STRONG BUY first, then a >= COMBO_SPURT_MULT x spurt signal). ENTRY = the HIGH of the signal candle (so far, while it forms).
#   When the 5-minute candle has closed the rules are checked again on the closed candle: CONFIRMED (the signal held) or FADED (it did not). Both are kept on the page / CSV so the early alert can be judged.
#   One combined BUY per STRONG BUY, like the indicator. Entry = price at the alert, SL = lowest low from the Strong Buy candle to now, T1 / T2 / T3 = 1R / 2R / 3R.
COMBO_ON = True
COMBO_SEQ_N = 24                       # the STRONG BUY may be this many candles before the spurt candle
COMBO_SAME_CANDLE = True               # a spurt on the same candle as the STRONG BUY counts
COMBO_FROM, COMBO_TO = (9, 16), (15, 25)
COMBO_DAYS = 6                         # calendar days of 5-minute candles (yesterday's STRONG BUY must be inside)
COMBO_SPURT_MULT = 5.0                 # the spurt part (VS+SMA / SPURT TREND) needs volume >= this x the average of the 50 candles before it (the chart indicator uses 10x; 5x asked by Khagen 30 Nov)
COMBO_RISK_RS = 2000.0                 # risk per trade shown in the alert: Qty = this / (Entry - SL)
STRONG_ON = True                       # ALSO a separate STRONG BUY alert (CONSOL BOX breakout) for every stock that passes the cheap screen below
STRONG_MAX_ALERTS = 60                 # STRONG BUY phone alerts per day
STRONG_TRADE_MULT = 5.0                # v53: a STRONG BUY is sent to the bridge (auto-trade) only when its breakout candle volume >= this x the average of the 50 candles before it; the ALERT is not filtered by it
COMBO_SCREEN_RATIO = 2.0               # cheap screen over ALL stocks (the 2-minute quote reads of spurt10_live): volume of the last minutes per 5 min >= this x the stock's own pace of the day ...
COMBO_SCREEN_MOVE = 0.2                # ... and the price is up at least this % over the same minutes -> the stock's 5-minute candles are downloaded and judged
COMBO_SCREEN_MAX = 15                  # screened stocks downloaded per look (the biggest ratios first)
COMBO_REEVAL_SEC = 100                 # a stock is judged again in the same candle only after this many seconds
COMBO_MAX_FETCH = 15                   # stock downloads per look
COMBO_MAX_ALERTS = 40                  # phone alerts per day
COMBO_HIT_AGE_MIN = 45
CARRY_MIN_TURNOVER = 100000.0           # v58: the carried-over list leaves out thin stocks: the MEDIAN of (volume x close) over the stock's last 50 five-minute candles must be at least this many Rs (1 lakh per candle = about Rs 75 lakh a day). 0 = off
CARRY_FROM = (15, 45)                  # after the close the day's STRONG BUYs are scanned once and stored (also by hand: /combo_carry_run)
CARRY_WORKERS = 2
CARRY_MAX_FETCH = 60                   # carried-over stocks looked at per 5-minute candle                 # a stock stays a candidate for this long after it was on the early spurt list
CPATH = os.path.join(sw.RESULTS_DIR, "combo_early.json")
_cdone = {}                            # (symbol, 5-min slot) -> time it was last judged
_ctried = {}                           # item id -> last confirm attempt time
_ntfy = {"at": "-", "code": "-", "who": "", "txt": "", "ok": 0, "fail": 0}
_look = {"at": "-", "cands": 0, "done": 0}
_carry = {"running": False, "done": 0, "total": 0, "msg": ""}


def _cread():
    try:
        with open(CPATH) as f:
            a = json.load(f)
        return a if isinstance(a, dict) else {}
    except Exception:
        return {}


@contextlib.contextmanager
def _clocked():
    with _tlock, _flock():
        a = _cread()
        yield a
        try:
            for k in sorted(a)[:-KEEP_DAYS]:
                a.pop(k, None)
            os.makedirs(sw.RESULTS_DIR, exist_ok=True)
            with open(CPATH + ".tmp", "w") as f:
                json.dump(a, f)
            os.replace(CPATH + ".tmp", CPATH)
        except Exception as e:
            log.warning("combo early: could not save: %s", e)


def combo_eval(df, seq_n=COMBO_SEQ_N, same_candle=COMBO_SAME_CANDLE, spurt_mult=COMBO_SPURT_MULT):
    """df: 5-minute candles (open, high, low, close, volume), oldest first; the LAST row is the candle being judged (forming or closed).
    Same rules as SPURT_COMBO_v12.pine. Returns None (not enough candles) or a dict about the last candle: combo (bool), a, b, strong_now (+ box_hi, box_lo), strong_ago, strong_time, vx, entry (= HIGH of the candle), sl, risk_pct, atr."""
    n = len(df)
    if n < 80:
        return None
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
    avg50p = vs.rolling(50).mean().shift(1).to_numpy()                       # average of the 50 candles BEFORE the candle (the candle itself is not in it)
    cavg = vs.rolling(50).mean().to_numpy()
    cvolbox = vs.rolling(12).mean().to_numpy()
    hin, lon = pd.Series(h).rolling(12).max().to_numpy(), pd.Series(l).rolling(12).min().to_numpy()
    hisma = np.fmax(np.fmax(m9, m21), m60)
    with np.errstate(divide="ignore", invalid="ignore"):
        vx = np.where(avg50p > 0, v / avg50p, 0.0)
        ang = np.degrees(np.arctan((m9 - np.r_[np.nan, m9[:-1]]) / np.r_[np.nan, atr[:-1]]))
    above = c > hisma
    # ---- signal 3: CONSOL BOX STRONG BUY (state machine, same as the indicator)
    strong = np.zeros(n, dtype=bool)
    sb_hi, sb_lo = np.full(n, np.nan), np.full(n, np.nan)
    sb_len = np.zeros(n)                                                         # v59: how many candles the box lasted before the breakout
    in_box, bhi, blo, bstart, last_end = False, np.nan, np.nan, 0, -1000
    for i in range(n):
        if np.isnan(hin[i]) or np.isnan(atr[i]) or np.isnan(cavg[i]) or np.isnan(cvolbox[i]):
            continue
        if not in_box:
            if (hin[i] - lon[i]) <= atr[i] * 3.0 and cvolbox[i] < cavg[i] and i >= 12 and i - last_end >= 12:
                bhi, blo, bstart, in_box = hin[i], lon[i], i - 12 + 1, True
        else:
            up, dn = c[i] > bhi, c[i] < blo
            if up or dn:
                rng = h[i] - l[i]
                body = abs(c[i] - o[i]) / rng * 100.0 if rng > 0 else 0.0
                solid = v[i] >= cavg[i] * 1.5 and body >= 50.0
                if up:
                    strong[i] = bool(solid and above[i])
                    sb_hi[i], sb_lo[i] = bhi, blo
                    sb_len[i] = i - bstart
                in_box, last_end = False, i
            elif i - bstart > 80:
                in_box, last_end = False, i
    # ---- signal 1: VOLUME SPURT + SMA BUY (armed = first candle of the move only; must cross UP at least 2 of the 3 SMAs itself; coming from below within 5 candles)
    asig = np.zeros(n, dtype=bool)
    armed = True
    gap = c - hisma
    for i in range(60, n):
        if np.isnan(m60[i]):
            continue
        nx = int(c[i - 1] <= m9[i - 1]) + int(c[i - 1] <= m21[i - 1]) + int(c[i - 1] <= m60[i - 1])
        w = gap[i - 5:i]
        frm = bool(len(w) == 5 and not np.isnan(w).any() and w.min() <= 0)
        asig[i] = bool(vx[i] >= spurt_mult and c[i] > o[i] and above[i] and nx >= 2 and frm and armed)
        if asig[i]:
            armed = False
        elif c[i] <= hisma[i]:
            armed = True
    # ---- signal 2: SPURT TREND BUY (v12.11 rules: 10x, green, candle <= 10%, price above all 3 SMAs, SMA 9 > 21 > 60, fast SMA angle >= 40 deg)
    big = (h - l) / np.where(l > 0, l, np.nan) * 100.0 > 10.0
    bsig = (vx >= spurt_mult) & (c > o) & (~big) & above & (m9 > m21) & (m21 > m60) & (np.nan_to_num(ang, nan=0.0) >= 40.0)
    # ---- combination: STRONG BUY first, then a spurt signal within seq_n candles; one combined BUY per STRONG BUY
    last_strong, used, res = -10 ** 9, -1, None
    hits = []                                                                # v26: EVERY combo of the data (for the after-the-close catch-up); the rules are not changed
    for i in range(n):
        if strong[i]:
            last_strong = i
        ago = i - last_strong
        if (asig[i] or bsig[i]) and ago <= seq_n and last_strong != used and (ago > 0 or same_candle):
            lw = float(l[last_strong:i + 1].min())
            rk = h[i] - lw                                                   # ENTRY = the HIGH of the signal candle (so far, while it forms)
            if rk > 0:
                used = last_strong
                _rg0 = h[last_strong] - l[last_strong]
                hits.append({"i": i, "slot": df.index[i], "strong_ago": int(ago), "strong_time": df.index[last_strong], "entry": float(h[i]), "sl": lw, "close": float(c[i]), "vx": float(vx[i]), "a": bool(asig[i]), "b": bool(bsig[i]),
                             "sb": "box %.2f - %.2f, Strong Buy candle volume %.1fx of the 50-candle average, body %d%%" % (sb_lo[last_strong], sb_hi[last_strong], (v[last_strong] / cavg[last_strong]) if cavg[last_strong] > 0 else 0.0, (abs(c[last_strong] - o[last_strong]) / _rg0 * 100.0) if _rg0 > 0 else 0)})
                if i == n - 1:
                    _rg = h[last_strong] - l[last_strong]
                    res = {"combo": True, "strong_ago": int(ago), "strong_time": df.index[last_strong], "entry": float(h[i]), "sl": lw,
                           "risk_pct": rk / h[i] * 100.0,
                           "sb": "box %.2f - %.2f, Strong Buy candle volume %.1fx of the 50-candle average, body %d%%" % (
                               sb_lo[last_strong], sb_hi[last_strong], (v[last_strong] / cavg[last_strong]) if cavg[last_strong] > 0 else 0.0,
                               (abs(c[last_strong] - o[last_strong]) / _rg * 100.0) if _rg > 0 else 0)}
    i = n - 1
    out = res or {"combo": False, "strong_ago": None, "strong_time": None, "entry": float(h[i]), "sl": None, "risk_pct": None}
    out.update(hits=hits, a=bool(asig[i]), b=bool(bsig[i]), vx=float(vx[i]), atr=float(atr[i]), strong_now=bool(strong[i]), box_hi=(float(sb_hi[i]) if strong[i] else None), box_lo=(float(sb_lo[i]) if strong[i] else None), high=float(h[i]),
               last_strong_ago=(int(i - last_strong) if last_strong >= 0 else None), last_strong_time=(df.index[last_strong] if last_strong >= 0 else None), last_close=float(c[i]),
               box_candles=(int(sb_len[last_strong]) if last_strong >= 0 else None),
               box_pct=((float(sb_hi[last_strong] - sb_lo[last_strong]) / float(sb_lo[last_strong]) * 100.0) if last_strong >= 0 and sb_lo[last_strong] > 0 else None))
    return out


def _cfetch(sid):
    import live_scanner as ls
    d = ls.fetch_intraday_history(sid, "NSE_EQ", 5, COMBO_DAYS)
    if d is None or len(d) == 0:
        return None
    d = d.copy()
    d.index = pd.DatetimeIndex(d.index) + pd.Timedelta(minutes=330)           # candle START time in IST (naive)
    return d


def _slot_start(now):
    m = now.hour * 60 + now.minute
    k = (m - (9 * 60 + 15)) // 5
    st = 9 * 60 + 15 + k * 5
    return datetime(now.year, now.month, now.day, st // 60, st % 60)


def _csend(it):
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic:
        return

    def _go():
        try:
            import requests
            r = it["entry"] - it["sl"]
            if it.get("kind") == "FIRSTVOL":
                title = "FIRST VOLUME CANDLE BUY (5-min) - %s" % it["symbol"]
                body = ("%s  now Rs %.2f   first volume candle of the day: %sx volume, green, closed near its high\nEntry = high %.2f | SL = low %.2f (%.1f%%) | Qty %d (risk Rs %d)\nT1 %.2f | T2 %.2f | T3 %.2f\n"
                        "Candle %s is CLOSED. Buy only when price is above the entry high.") % (
                    it["symbol"], it["price"], it["vx"], it["entry"], it["sl"], it["risk_pct"], it["qty"], COMBO_RISK_RS, it["t1"], it["t2"], it["t3"], it["slot"][11:])
                try:                                                          # v61: circuit line
                    import circuits
                    _cl = circuits.line(it["symbol"], it["entry"], it["t2"])
                    body += ("\n" + _cl) if _cl else ""
                except Exception:
                    pass
            elif it.get("kind") == "STRONG":
                title = "EARLY STRONG BUY (5-min) - %s" % it["symbol"]
                body = ("%s  now Rs %.2f   volume %sx   (CONSOL BOX breakout, candle still forming)\nEntry = high %.2f | SL = box bottom %.2f (%.1f%%) | Qty %d (risk Rs %d)\nT1 %.2f | T2 %.2f | T3 %.2f\n"
                        "The page /combo_early shows CONFIRMED / FADED after the candle closes.") % (
                    it["symbol"], it["price"], it["vx"], it["entry"], it["sl"], it["risk_pct"], it["qty"], COMBO_RISK_RS, it["t1"], it["t2"], it["t3"])
            else:
                title = "EARLY COMBO BUY (5-min) - %s" % it["symbol"]
                body = ("%s  now Rs %.2f   %sx volume so far\nSTRONG BUY %s (%d candles ago), then %s\nEntry = high %.2f | SL %.2f (%.1f%%) | Qty %d (risk Rs %d) | T1 %.2f | T2 %.2f | T3 %.2f\n"
                        "The 5-minute candle is STILL FORMING - the page /combo_early shows CONFIRMED / FADED after it closes.") % (
                    it["symbol"], it["price"], it["vx"], it["strong_time"], it["strong_ago"], it["spurt"], it["entry"], it["sl"], it["risk_pct"], it["qty"], COMBO_RISK_RS,
                    it["t1"], it["t2"], it["t3"])
            code, txt = 0, ""
            for _try, _wait in enumerate((0, 6, 25)):          # v13: look at ntfy's answer (it was never checked) and try again when ntfy refuses
                if _wait:
                    time.sleep(_wait)
                try:
                    resp = requests.post("https://ntfy.sh/" + topic, data=body.encode("utf-8"), timeout=10,
                                         headers={"Title": title, "Priority": "high", "Tags": "zap,chart_with_upwards_trend"})
                    code, txt = resp.status_code, (resp.text or "")[:80]
                except Exception as e:
                    code, txt = 0, "error: %s" % e
                if 200 <= code < 300 or code == 429:       # v20: a 429 (daily quota) is not retried
                    break
            _ntfy.update(at=_now().strftime("%H:%M:%S"), code=code, who=it.get("symbol", ""), txt=txt)
            if 200 <= code < 300 and "switched off" not in str(txt).lower():     # v21: a 200 with "alert switched off" is NOT a delivered alert
                _ntfy["ok"] += 1
            else:
                _ntfy["fail"] += 1
                log.warning("combo early: ntfy FAILED for %s: HTTP %s %s", it.get("symbol"), code, txt)
        except Exception as e:
            _ntfy["fail"] += 1
            _ntfy.update(at=_now().strftime("%H:%M:%S"), code=-1, who=it.get("symbol", ""), txt="code error: %s" % e)
            log.warning("combo early: phone alert code failed for %s: %s", it.get("symbol"), e)
    threading.Thread(target=_go, daemon=True, name="combo-ntfy").start()


def _csend_batch(items):
    """v20: ONE phone message for all the EARLY STRONG BUYs found in one look (ntfy.sh allows only a limited number of messages per day, and one message per stock used it up by 09:57)."""
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic or not items:
        return

    def _go():
        try:
            import requests
            lines = []
            for it in items[:25]:
                lines.append("%s  Rs %.2f  %sx | Entry %.2f | SL %.2f (%.1f%%) | Qty %d | T1 %.2f / T2 %.2f / T3 %.2f" % (
                    it["symbol"], it["price"], it["vx"], it["entry"], it["sl"], it["risk_pct"], it["qty"], it["t1"], it["t2"], it["t3"]))
            if len(items) > 25:
                lines.append("... and %d more - see the page /combo_early" % (len(items) - 25))
            title = "EARLY STRONG BUY 5-MIN (%d)" % len(items)
            body = "\n".join(lines) + "\nCONSOL BOX breakouts, candle still forming. The page /combo_early shows CONFIRMED / FADED after the close."
            code, txt = 0, ""
            for _wait in (0, 6, 25):
                if _wait:
                    time.sleep(_wait)
                try:
                    resp = requests.post("https://ntfy.sh/" + topic, data=body.encode("utf-8"), timeout=10,
                                         headers={"Title": title, "Priority": "high", "Tags": "zap,chart_with_upwards_trend"})
                    code, txt = resp.status_code, (resp.text or "")[:80]
                except Exception as e:
                    code, txt = 0, "error: %s" % e
                if 200 <= code < 300 or code == 429:       # a 429 (daily quota) does not get better in 30 seconds
                    break
            _ntfy.update(at=_now().strftime("%H:%M:%S"), code=code, who="%d strong buys" % len(items), txt=txt)
            if 200 <= code < 300 and "switched off" not in str(txt).lower():     # v21: a 200 with "alert switched off" is NOT a delivered alert
                _ntfy["ok"] += 1
            else:
                _ntfy["fail"] += 1
                log.warning("combo early: ntfy FAILED for the strong buy batch: HTTP %s %s", code, txt)
        except Exception as e:
            _ntfy["fail"] += 1
            _ntfy.update(at=_now().strftime("%H:%M:%S"), code=-1, who="strong buys", txt="code error: %s" % e)
            log.warning("combo early: strong buy batch alert failed: %s", e)
    threading.Thread(target=_go, daemon=True, name="combo-ntfy-batch").start()


# ---- STRONG BUYs of the last session, stored after the close, so the next morning ONLY the spurt part has to be watched for those stocks
CARRY_PATH = os.path.join(sw.RESULTS_DIR, "combo_carry.json")


def carry_load(before_day):
    """(date, info) of the newest stored scan whose session date is BEFORE before_day, or (None, None)."""
    try:
        with open(CARRY_PATH) as f:
            a = json.load(f)
        ks = sorted(k for k in a if k < before_day)
        return (ks[-1], a[ks[-1]]) if ks else (None, None)
    except Exception:
        return None, None


LATE_NEAR_R = 0.5                      # v28: a missed signal is kept in the records only if the price when its candle closed was within +/- this many R of the entry (R = entry - SL, the risk of the signal)


def _late_done(d, slot, ent, sl):
    """v31: True when, after the signal candle, the price has already reached T1 (entry + 1R) or touched the SL - such a missed signal is no use any more and is left out."""
    try:
        after = d[d.index > pd.Timestamp(slot)]
        if len(after) == 0:
            return False
        return bool(after["high"].max() >= ent + (ent - sl) or after["low"].min() <= sl)
    except Exception:
        return False


def late_signals(d, sym, sid):
    """v26: signals of the LAST session in the 5-minute candles d that the live look may have missed: the FIRST VOLUME CANDLE of the day and every COMBO BUY (same rules as the live alerts, same functions).
    Only those whose price at the candle close was within LATE_NEAR_R x R of the entry. Returns (session day, [items with status LATE]). Never raises."""
    out = []
    try:
        if d is None or len(d) < 80:
            return None, out
        day = d.index[-1].strftime("%Y-%m-%d")
        end_of_day = pd.Timestamp(day + " 23:59:00")
        near = lambda px, ent, sl: ent > sl and abs(px - ent) <= LATE_NEAR_R * (ent - sl)
        r = fv_eval(d, day, end_of_day, max_age=10 ** 9)
        if r and near(r["close"], r["high"], r["low"]) and not _late_done(d, r["slot"], r["high"], r["low"]):
            risk = r["high"] - r["low"]
            ent, sl = round(r["high"], 2), round(r["low"], 2)
            qty = int(COMBO_RISK_RS // risk) if risk > 0 else 0
            if qty >= 1:
                out.append({"id": "FV|%s|%s" % (sym, day), "kind": "FIRSTVOL", "symbol": sym, "sid": str(sid), "slot": r["slot"].strftime("%Y-%m-%d %H:%M"), "time": (r["slot"] + pd.Timedelta(minutes=5)).strftime("%H:%M:%S"),
                            "status": "LATE", "spurt": "-", "strong_time": r["slot"].strftime("%d %b %H:%M"), "strong_ago": 0, "price": round(r["close"], 2), "entry": ent, "sl": sl, "risk_pct": round(risk / ent * 100.0, 2),
                            "qty": qty, "vx": round(r["vx"], 1), "t1": round(ent + risk, 2), "t2": round(ent + 2 * risk, 2), "t3": round(ent + 3 * risk, 2), "close": round(r["close"], 2), "final_vx": round(r["vx"], 1),
                            "note": "found after the close, NO alert was sent (missed live); close at %.0f%% of its range" % r["pos"], "updated": "-", "fwd": "-"})
        cr = combo_eval(d)
        for hh in (cr or {}).get("hits", []):
            if hh["slot"].strftime("%Y-%m-%d") != day or not near(hh["close"], hh["entry"], hh["sl"]) or _late_done(d, hh["slot"], hh["entry"], hh["sl"]):
                continue
            risk = hh["entry"] - hh["sl"]
            ent, sl = round(hh["entry"], 2), round(hh["sl"], 2)
            qty = int(COMBO_RISK_RS // risk) if risk > 0 else 0
            if qty < 1:
                continue
            out.append({"id": "%s|%s" % (sym, hh["strong_time"].strftime("%Y-%m-%d %H:%M")), "kind": "COMBO", "symbol": sym, "sid": str(sid), "slot": hh["slot"].strftime("%Y-%m-%d %H:%M"),
                        "time": (hh["slot"] + pd.Timedelta(minutes=5)).strftime("%H:%M:%S"), "status": "LATE",
                        "spurt": " + ".join((["VS+SMA"] if hh["a"] else []) + (["SPURT TREND"] if hh["b"] else [])) or "-", "sb": hh["sb"], "strong_time": hh["strong_time"].strftime("%d %b %H:%M"), "strong_ago": hh["strong_ago"],
                        "price": round(hh["close"], 2), "entry": ent, "sl": sl, "risk_pct": round(risk / ent * 100.0, 2), "qty": qty, "vx": round(hh["vx"], 1), "t1": round(ent + risk, 2), "t2": round(ent + 2 * risk, 2),
                        "t3": round(ent + 3 * risk, 2), "close": round(hh["close"], 2), "final_vx": round(hh["vx"], 1), "note": "found after the close, NO alert was sent (missed live)", "updated": "-", "fwd": "-"})
        return day, out
    except Exception as e:
        log.warning("late signals %s failed: %s", sym, e)
        return None, out


def late_store(day, items):
    """v26: adds the missed signals to the records of that day (a signal that already has a live record is not added again). Returns how many were added."""
    if not day or not items:
        return 0
    added = 0
    _new = []
    with _clocked() as a:
        cur = a.setdefault(day, [])
        have = {x["id"] for x in cur}
        for it in items:
            if it["id"] in have:
                continue
            cur.append(it)
            have.add(it["id"])
            added += 1
            _new.append(it)
        cur.sort(key=lambda x: str(x.get("time", "")))
    late_store.new = _new
    return added


def carry_scan(now=None, fetch=None, universe=None):
    """Scans every stock's 5-minute candles once: which stocks had a STRONG BUY (CONSOL BOX breakout) that is still inside the COMBO_SEQ_N window at the END of the last session.
    Stored with the number of candles of the next session it stays valid. Never raises."""
    if _carry["running"]:
        return
    _carry.update(running=True, done=0, total=0, msg="scanning")
    _late_acc = []
    _avg_acc = {}
    _top_acc = {}
    _liq = {}
    try:
        from concurrent.futures import ThreadPoolExecutor
        now = now or _now()
        _own_fetch = fetch is None                                                # v55: the trend download only in the real nightly run
        fetch = fetch or _cfetch
        if universe is None:
            import spurt10_live as sp
            universe = list(sp._load_universe())
        _carry["total"] = len(universe)

        def one(t):
            sym, sid = t
            try:
                _t = _now()
                if 9 * 60 + 10 <= _t.hour * 60 + _t.minute <= 15 * 60 + 40:
                    time.sleep(1.2)          # v8: while the market is open go slowly (about 1.5 requests/s) so the live scanners keep their Dhan share
                d = fetch(str(sid))
                if d is None or len(d) < 80:
                    return None
                r = combo_eval(d)
                try:
                    _vv = d["volume"].to_numpy(float)[-50:]                 # v45: the own average volume of the last 50 candles, kept for tomorrow's first volume look
                    if len(_vv) == 50:
                        _avg_acc[sym] = (d.index[-1].strftime("%Y-%m-%d"), float(_vv.mean()))
                except Exception:
                    pass
                try:
                    _lv = d["volume"].to_numpy(float)[-50:] * d["close"].to_numpy(float)[-50:]       # v58: how thin is the stock (median turnover of one 5-minute candle)
                    _liq[sym] = float(sorted(_lv)[len(_lv) // 2]) if len(_lv) else 0.0
                except Exception:
                    pass
                _tc = top_traded_calc(d)                                    # v47: the same candles, for the most-traded list
                if _tc:
                    _top_acc[sym] = _tc
                try:
                    _ld, _li = late_signals(d, sym, sid)                    # v26: no extra download - the same candles
                    if _li:
                        _late_acc.extend((_ld, x) for x in _li)
                except Exception:
                    pass
                return (sym, str(sid), d.index[-1], r) if r else None
            except Exception:
                return None
            finally:
                _carry["done"] += 1
        with ThreadPoolExecutor(max_workers=CARRY_WORKERS) as ex:
            rows = [x for x in ex.map(one, universe) if x]
        if not rows:
            _carry["msg"] = "no data"
            return
        sess = max(x[2] for x in rows).strftime("%Y-%m-%d")                     # the last session in the data
        fv_avg_store(sess, _avg_acc)
        top_traded_store(sess, _top_acc)
        items = []
        _thin = 0
        for sym, sid, last, r in rows:
            if last.strftime("%Y-%m-%d") != sess or r["last_strong_ago"] is None or r["last_strong_ago"] > COMBO_SEQ_N - 1:
                continue
            if CARRY_MIN_TURNOVER > 0 and _liq.get(sym, 0.0) < CARRY_MIN_TURNOVER:       # v58: thin / illiquid stock, not carried over
                _thin += 1
                continue
            items.append({"symbol": sym, "sid": sid, "strong_time": r["last_strong_time"].strftime("%d %b %H:%M"), "ago_end": r["last_strong_ago"],
                          "valid_candles": COMBO_SEQ_N - r["last_strong_ago"], "close": round(r["last_close"], 2),
                          "box_candles": r.get("box_candles"), "box_pct": (round(r["box_pct"], 2) if r.get("box_pct") is not None else None)})
        items.sort(key=lambda x: -x["valid_candles"])
        _late_n = 0
        try:
            _late_n = late_store(sess, [x for dd_, x in _late_acc if dd_ == sess])        # v26: the signals the live look missed
        except Exception as e:
            log.warning("late signals could not be stored: %s", e)
        with _tlock, _flock():
            try:
                with open(CARRY_PATH) as f:
                    a = json.load(f)
            except Exception:
                a = {}
            a[sess] = {"scanned_at": now.strftime("%Y-%m-%d %H:%M"), "stocks": len(rows), "n": COMBO_SEQ_N, "items": items}
            for k in sorted(a)[:-15]:
                a.pop(k, None)
            os.makedirs(sw.RESULTS_DIR, exist_ok=True)
            with open(CARRY_PATH + ".tmp", "w") as f:
                json.dump(a, f)
            os.replace(CARRY_PATH + ".tmp", CARRY_PATH)
        _carry["msg"] = "done: %d stocks scanned, %d STRONG BUY(s) still valid for the next session (%s); %d thin stock(s) left out; %d missed signal(s) added to the records" % (len(rows), len(items), sess, _thin, _late_n)
        log.info("combo carry: %s", _carry["msg"])
        try:
            if not _own_fetch:
                raise RuntimeError("test run")
            _msg0 = _carry["msg"]
            _tn = trend_scan(universe, sess)                                      # v55: the trend data for tomorrow's order check (slow, after the close)
            _carry["msg"] = _msg0 + "; trend data (daily / weekly SMA %d): %d stocks" % (FW_TREND_SMA, _tn)
        except Exception as e:
            log.warning("trend data hook failed: %s", e)
    except Exception as e:
        _carry["msg"] = "failed: %s" % e
        log.warning("combo carry scan failed: %s", e)
    finally:
        _carry["running"] = False


LATE_HOURLY_MAX = 150                  # v27: most stocks of the spurts list looked at per hourly check
_late_h = {"hour": None, "running": False, "msg": "not run yet"}


def late_candidates(now):
    """v27: today's SPURTS LIST = every stock that spurted today in spurt10_live: early spurt hits + the top-30 history + the stocks it follows all day. [(symbol, sid)]. Never raises."""
    try:
        import spurt10_live as sp
        uni = dict(sp._load_universe())
        today = now.strftime("%Y-%m-%d")
        syms = set()
        try:
            if sp._early.get("date") == today:
                syms.update(h["symbol"] for h in sp._early.get("hits", []))
        except Exception:
            pass
        for pth in (getattr(sp, "HIST_PATH", None), getattr(sp, "TRACK_PATH", None)):
            try:
                if pth and os.path.exists(pth):
                    t = pd.read_csv(pth, usecols=["date", "symbol"])
                    syms.update(t[t["date"].astype(str).str[:10] == today]["symbol"].astype(str))
            except Exception as e:
                log.warning("late hourly: %s unreadable: %s", pth, e)
        return [(x, str(uni[x])) for x in sorted(syms) if x in uni]
    except Exception as e:
        log.warning("late hourly: candidates failed: %s", e)
        return []


def _late_notify(items):
    """v29: ONE phone message per hourly check, only when it added new missed signals (goes through the same routes as the other alerts: ntfy, Telegram, own push, /alerts page)."""
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic or not items:
        return
    try:
        import requests
        lines = []
        for it in items[:20]:
            lines.append("%s %s (candle %s) | now %.2f | Entry %.2f | SL %.2f | Qty %d | T1 %.2f" % (
                "FIRST VOLUME" if it["kind"] == "FIRSTVOL" else "COMBO", it["symbol"], str(it["time"])[:5], it["price"], it["entry"], it["sl"], it["qty"], it["t1"]))
        if len(items) > 20:
            lines.append("... and %d more - see /combo_missed" % (len(items) - 20))
        body = "\n".join(lines) + "\nMISSED live, found by the hourly check. Price was within 0.5R of the entry at the candle close. NO order was sent. Check the chart before taking it."
        requests.post("https://ntfy.sh/" + topic, data=body.encode("utf-8"), timeout=10,
                      headers={"Title": "EARLY: MISSED SIGNALS (%d)" % len(items), "Priority": "high", "Tags": "mag,chart_with_upwards_trend"})
    except Exception as e:
        log.warning("late hourly: notification failed: %s", e)


def late_hourly(now=None, fetch=None, candidates=None):
    """v27: the same missed-signal check as the after-close scan, but every hour and only for the spurts list. Only COMPLETED 5-minute candles count. No alert, no bridge order.
    Returns the number of records added. Never raises."""
    if _late_h["running"] or _carry["running"]:
        return 0
    _late_h["running"] = True
    added = 0
    try:
        now = now or _now()
        fetch = fetch or _cfetch
        cands = candidates if candidates is not None else late_candidates(now)
        cands = cands[:LATE_HOURLY_MAX]
        today = now.strftime("%Y-%m-%d")
        nowv = now.replace(tzinfo=None)
        found = 0
        newitems = []
        for sym, sid in cands:
            try:
                d = fetch(str(sid))
                if d is None or len(d) < 80:
                    continue
                d = d[(d.index + pd.Timedelta(minutes=5)) <= pd.Timestamp(nowv)]          # drop the candle that is still forming
                day, items = late_signals(d, sym, sid)
                if day == today and items:
                    found += len(items)
                    n_ = late_store(day, items)
                    added += n_
                    if n_:
                        newitems.extend(getattr(late_store, "new", []) or [])
            except Exception as e:
                log.warning("late hourly %s: %s", sym, e)
            time.sleep(0.7)                                                          # light on Dhan: about 1.4 requests/s
        _late_h["msg"] = "%s: %d spurt stocks checked, %d missed signal(s) found, %d new added to the records" % (nowv.strftime("%H:%M"), len(cands), found, added)
        log.info("late hourly: %s", _late_h["msg"])
        if newitems:
            _late_notify(newitems)
    except Exception as e:
        _late_h["msg"] = "failed: %s" % e
        log.warning("late hourly failed: %s", e)
    finally:
        _late_h["running"] = False
    return added


def late_tick(now=None):
    """v27: once an hour (first look at/after minute 05 of 10:00 ... 15:00) on weekdays, in the background so the loop is not held up."""
    now = now or _now()
    if now.weekday() >= 5 or not (10 <= now.hour <= 15) or now.minute < 5:
        return
    key = now.strftime("%Y-%m-%d %H")
    if _late_h["hour"] == key:
        return
    _late_h["hour"] = key
    threading.Thread(target=late_hourly, args=(now,), daemon=True).start()


def carry_candidates(now):
    """[(symbol, sid)] stored STRONG BUY stocks whose window still covers the CURRENT 5-minute candle of today (candle number k of the day <= valid_candles). Never raises."""
    try:
        day = now.strftime("%Y-%m-%d")
        d0, info = carry_load(day)
        if not info:
            return []
        k = (_slot_start(now) - datetime(now.year, now.month, now.day, 9, 15)).seconds // 300 + 1
        return [(x["symbol"], x["sid"]) for x in info["items"] if k <= x["valid_candles"]]
    except Exception:
        return []


def _carry_due(now):
    """True when the end-of-day scan of TODAY has not been stored yet and it is after CARRY_FROM on a weekday."""
    if now.weekday() >= 5 or _carry["running"]:
        return False
    mm = now.hour * 60 + now.minute
    if 8 * 60 <= mm <= 9 * 60 + 10:       # v6 MORNING CATCH-UP: if the last session's Strong Buys were never stored (service started late / not deployed yet), scan once before the open
        if _carry.get("morning_try") == now.strftime("%Y-%m-%d"):
            return False
        try:
            with open(CARRY_PATH) as f:
                newest = max(json.load(f) or {"": 0})
        except Exception:
            newest = ""
        prev = now - timedelta(days=3 if now.weekday() == 0 else 1)
        if newest >= prev.strftime("%Y-%m-%d"):
            return False
        _carry["morning_try"] = now.strftime("%Y-%m-%d")
        return True
    if mm < CARRY_FROM[0] * 60 + CARRY_FROM[1]:
        return False
    try:
        with open(CARRY_PATH) as f:
            a = json.load(f)
        e = a.get(now.strftime("%Y-%m-%d"))
        if e is None:
            return True
        # v7: a scan stored BEFORE 15:45 (e.g. run by hand at noon) used half a day of candles - do the real end-of-day scan again
        hm = str(e.get("scanned_at", ""))[11:16]
        return bool(hm) and hm < "%02d:%02d" % CARRY_FROM
    except Exception:
        return True



def combo_candidates(now):
    """[(symbol, security id)] of today's early volume spurt stocks seen in the last COMBO_HIT_AGE_MIN minutes. Never raises."""
    try:
        import spurt10_live as sp
        uni = dict(sp._load_universe())
        today = now.strftime("%Y-%m-%d")
        if sp._early.get("date") != today:
            return []
        nowm = now.hour * 60 + now.minute
        seen, out = set(), []
        for h in reversed(list(sp._early.get("hits", []))):
            hh, mm = [int(x) for x in str(h["time"]).split(":")[:2]]
            if nowm - (hh * 60 + mm) > COMBO_HIT_AGE_MIN or h["symbol"] in seen or h["symbol"] not in uni:
                continue
            seen.add(h["symbol"])
            out.append((h["symbol"], str(uni[h["symbol"]])))
        return out
    except Exception as e:
        log.warning("combo early: candidates failed: %s", e)
        return []


def screen_candidates(now):
    """ALL stocks, no extra Dhan call: spurt10_live already reads every stock's price and day volume every 2 minutes. A stock passes when the volume of the last 3-10 minutes (scaled to 5 minutes)
    is >= COMBO_SCREEN_RATIO x its own pace of the day so far AND its price is up >= COMBO_SCREEN_MOVE % over the same minutes. [(symbol, sid, ratio)] biggest first. Never raises."""
    try:
        import spurt10_live as sp
        uni = dict(sp._load_universe())
        snaps = list(sp._early.get("snaps") or [])
        if sp._early.get("date") != now.strftime("%Y-%m-%d") or len(snaps) < 2:
            return []
        t1, new = snaps[-1]
        ts = now.timestamp()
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
            pace = max(o[1] / slots0, 500.0)                      # the stock's average volume per 5 minutes before the window
            if w <= 0 or (w * 5.0 / age) / pace < COMBO_SCREEN_RATIO or (px / o[0] - 1) * 100.0 < COMBO_SCREEN_MOVE or sp._thin_now(sym):
                continue
            out.append((sym, str(uni[sym]), (w * 5.0 / age) / pace))
        out.sort(key=lambda x: -x[2])
        return out[:COMBO_SCREEN_MAX]
    except Exception as e:
        log.warning("combo early: screen failed: %s", e)
        return []


def _mk_item(kind, sym, sid, slot, now, r, d, iid):
    ent = round(r["entry"], 2) if kind == "COMBO" else round(float(d["high"].iloc[-1]), 2)
    sl = round(r["sl"], 2) if kind == "COMBO" else round(r["box_lo"], 2)
    risk = ent - sl
    px = round(float(d["close"].iloc[-1]), 2)
    return {"id": iid, "kind": kind, "symbol": sym, "sid": sid, "slot": slot.strftime("%Y-%m-%d %H:%M"), "time": now.strftime("%H:%M:%S"), "status": "EARLY",
            "spurt": (" + ".join(([] if not r["a"] else ["VS+SMA"]) + ([] if not r["b"] else ["SPURT TREND"])) or "-") if kind == "COMBO" else "-",
            "sb": (r.get("sb") or "") if kind == "COMBO" else "", "strong_time": r["strong_time"].strftime("%d %b %H:%M") if kind == "COMBO" else slot.strftime("%d %b %H:%M"), "strong_ago": r["strong_ago"] if kind == "COMBO" else 0,
            "price": px, "entry": ent, "sl": sl, "risk_pct": round(risk / ent * 100.0, 2), "qty": int(COMBO_RISK_RS // risk) if risk > 0 else 0, "vx": round(r["vx"], 1),
            "t1": round(ent + risk, 2), "t2": round(ent + 2 * risk, 2), "t3": round(ent + 3 * risk, 2), "close": None, "final_vx": None,
            "note": "candle still forming", "updated": now.strftime("%H:%M:%S")}


def combo_tick(now=None, fetch=None, candidates=None, send_fn=None, batch_fn=None):
    """One look: (1) judge the FORMING 5-minute candle of every candidate -> EARLY STRONG BUY / EARLY COMBO BUY alert; (2) re-judge the closed candle of every EARLY item -> CONFIRMED / FADED.
    Returns the number of changes. Never raises."""
    try:
        now = now or _now()
        if not (COMBO_ON and ON) or now.weekday() >= 5:
            return 0
        fetch = fetch or _cfetch
        send_fn = send_fn or _csend
        batch_fn = batch_fn or _csend_batch
        strong_batch = []
        mins = now.hour * 60 + now.minute
        day = now.strftime("%Y-%m-%d")
        slot = _slot_start(now)
        nowv = now.replace(tzinfo=None)
        if candidates is None and _carry_due(now):
            threading.Thread(target=carry_scan, daemon=True, name="combo-carry").start()
        changed = 0
        # ---- (2) the candles that have closed
        for it in [x for x in _cread().get(day, []) if x["status"] == "EARLY"]:
            st = datetime.strptime(it["slot"], "%Y-%m-%d %H:%M")
            if (nowv - (st + timedelta(minutes=5))).total_seconds() < GRACE:
                continue
            t0 = _ctried.get(it["id"])
            if t0 is not None and (now - t0).total_seconds() < 25:
                continue
            _ctried[it["id"]] = now
            d = fetch(it["sid"])
            if d is None or st not in d.index:
                if (nowv - (st + timedelta(minutes=5))).total_seconds() > GIVE_UP_MIN * 60:
                    with _clocked() as a:
                        for x in a.get(day, []):
                            if x["id"] == it["id"] and x["status"] == "EARLY":
                                x.update(status="NO DATA", note="the closed candle is not in Dhan's data", updated=now.strftime("%H:%M:%S"))
                                changed += 1
                continue
            r = combo_eval(d.loc[:st], COMBO_SEQ_N, COMBO_SAME_CANDLE)
            row = d.loc[st]
            ok = bool(r and (r["combo"] if it.get("kind") != "STRONG" else r["strong_now"]))
            with _clocked() as a:
                for x in a.get(day, []):
                    if x["id"] == it["id"] and x["status"] == "EARLY":
                        if ok and (x.get("kind", "COMBO") == "COMBO" or (x.get("kind") == "STRONG" and float(r["vx"]) >= STRONG_TRADE_MULT)) and not x.get("fwd"):
                            _en = round(max(float(x["entry"]), float(row["high"])), 2)
                            _rk = _en - float(x["sl"])
                            x.update(fwd="WAIT", entry=_en, t1=round(_en + _rk, 2), t2=round(_en + 2 * _rk, 2), t3=round(_en + 3 * _rk, 2),
                                     risk_pct=round(_rk / _en * 100.0, 2), qty=int(COMBO_RISK_RS // _rk) if _rk > 0 else 0)
                        x.update(status="CONFIRMED" if ok else "FADED", close=round(float(row["close"]), 2), final_vx=round(float(r["vx"]), 1) if r else None,
                                 note=("the signal held at the candle close" if ok else "the closed candle no longer met the rules (volume / colour / SMA / box)"),
                                 updated=now.strftime("%H:%M:%S"))
                        changed += 1
        # ---- (1) the forming candle
        if not (COMBO_FROM[0] * 60 + COMBO_FROM[1] <= mins <= COMBO_TO[0] * 60 + COMBO_TO[1]):
            return changed
        if candidates is not None:
            cands = [(c[0], c[1]) for c in candidates]
        else:
            cands, seen = [], set()
            for c in carry_candidates(now) + combo_candidates(now) + [(a, b) for a, b, _r in screen_candidates(now)]:
                if c[0] not in seen:
                    seen.add(c[0])
                    cands.append(c)
        for k in [k for k in _cdone if k[1] != slot]:
            _cdone.pop(k, None)
        done_n = 0
        log.info("combo early: %d candidate(s) this look (max %d downloaded)", len(cands), COMBO_MAX_FETCH)
        _look.update(at=now.strftime("%H:%M:%S"), cands=len(cands), done=0)
        for sym, sid in cands:
            if done_n >= COMBO_MAX_FETCH:
                break
            t_last = _cdone.get((sym, slot))
            if t_last is not None and (now - t_last).total_seconds() < COMBO_REEVAL_SEC:
                continue
            _cdone[(sym, slot)] = now
            done_n += 1
            _look["done"] = done_n
            d = fetch(sid)
            if d is None or len(d) == 0 or d.index[-1] != slot:
                continue                                                      # no forming candle in the data -> nothing to judge early
            r = combo_eval(d)
            if not r:
                continue
            todo = []
            if r["combo"]:
                todo.append(("COMBO", "%s|%s" % (sym, r["strong_time"].strftime("%Y-%m-%d %H:%M"))))
            if STRONG_ON and r["strong_now"] and r["box_lo"] is not None and r["high"] > r["box_lo"]:
                todo.append(("STRONG", "S|%s|%s" % (sym, slot.strftime("%Y-%m-%d %H:%M"))))
            for kind, iid in todo:
                with _clocked() as a:
                    items = a.setdefault(day, [])
                    if any(x["id"] == iid for x in items) or sum(1 for x in items if x.get("kind", "COMBO") == kind) >= (STRONG_MAX_ALERTS if kind == "STRONG" else COMBO_MAX_ALERTS):
                        continue
                    it = _mk_item(kind, sym, sid, slot, now, r, d, iid)
                    if it["qty"] < 1:
                        continue
                    items.append(it)
                changed += 1
                log.info("combo early: %s EARLY %s BUY", sym, kind)
                if kind == "STRONG":
                    strong_batch.append(it)                           # v20: one phone message per look for all the STRONG BUYs
                else:
                    send_fn(it)
        if strong_batch:
            batch_fn(strong_batch)
        return changed
    except Exception as e:
        log.warning("combo early tick failed: %s", e)
        return 0



# ---- FIRST VOLUME CANDLE (same rules as FIRST_VOLUME_CANDLE_v6.pine): the FIRST candle of the day with volume >= FV_MULT x the average of the 50 candles before it; BUY only if it is GREEN, closes at
#      least FV_CLOSE_PCT % up its range and closes above SMA 9/21/60 with SMA 9 > 21 > 60. Entry = its HIGH, SL = its LOW, T1/T2/T3 = 1R/2R/3R, Qty = COMBO_RISK_RS / (Entry - SL). ALERT ONLY.
#      Candidates (no extra scan of all stocks): the biggest turnover so far (quotes already read every 2 minutes) before 09:40, plus the quick price/volume screen all morning.
FV_ON = True
FV_MULT = 10.0
FV_CLOSE_PCT = 60.0
FV_FROM = (9, 20)                      # the first 5-minute candle closes at 09:20
FV_TO = (11, 0)
FV_MAX_AGE_MIN = 12                    # a first volume candle older than this (minutes since it closed) is no longer alerted
FV_TOP_VOLUME = 150                    # v44: ALSO the stocks with the most SHARES traded so far (a Rs 600 stock needs 6x the shares of a Rs 4000 stock for the same turnover, so turnover alone hid the cheaper spurts)
FV_TOP_TURNOVER = 120                  # before 09:40: the biggest turnover stocks are looked at (v33: 60 -> 120; v34: 5-minute candles only, the 10-minute early spurt list is NOT used here)
FV_MAX_FETCH = 30                      # stock downloads per look (a look every 20 s)
FV_MAX_ALERTS = 30
_fvdone = {}                           # (symbol, 5-min slot) -> looked at
_fvstat = {"at": "-", "cands": 0, "done": 0, "alerts": 0}


def fv_eval(d, today, now_naive, mult=FV_MULT, close_pct=FV_CLOSE_PCT, max_age=None):
    """d: 5-minute candles (IST start times), oldest first, today's included. Returns a dict when TODAY'S FIRST VOLUME CANDLE (closed, not older than FV_MAX_AGE_MIN) passes every rule, else None."""
    n = len(d)
    if n < 70:
        return None
    idx = d.index
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    v = d["volume"].to_numpy(float)
    vs, cs = pd.Series(v), pd.Series(c)
    avg50p = vs.rolling(50).mean().shift(1).to_numpy()
    m9, m21, m60 = cs.rolling(9).mean().to_numpy(), cs.rolling(21).mean().to_numpy(), cs.rolling(60).mean().to_numpy()
    first = None
    for i in range(n):
        if idx[i].strftime("%Y-%m-%d") != today:
            continue
        end = idx[i] + pd.Timedelta(minutes=5)
        if end > now_naive:
            break                                                             # still forming: not judged
        if avg50p[i] > 0 and v[i] >= mult * avg50p[i]:
            first = i
            break
    if first is None:
        return None
    i = first
    age = (now_naive - (idx[i] + pd.Timedelta(minutes=5))).total_seconds() / 60.0
    if age > (FV_MAX_AGE_MIN if max_age is None else max_age) or np.isnan(m60[i]) or h[i] <= l[i]:
        return None
    pos = (c[i] - l[i]) / (h[i] - l[i]) * 100.0
    ok = bool(c[i] > o[i] and pos >= close_pct and c[i] > m9[i] and c[i] > m21[i] and c[i] > m60[i] and m9[i] > m21[i] > m60[i])
    if not ok:
        return None
    return {"slot": idx[i], "high": float(h[i]), "low": float(l[i]), "close": float(c[i]), "vx": float(v[i] / avg50p[i]), "pos": float(pos), "last": float(c[-1])}


def fv_forming(d, today, now_naive, mult=FV_MULT, close_pct=FV_CLOSE_PCT):
    """v23: HEADS-UP only. The candle that is still forming (last row, today) already has volume >= mult x the average of the 50 before it, no earlier candle of today had that, and so far it is green,
    closes >= close_pct % up its range so far and is above SMA 9/21/60 in order. Returns a dict or None. Nothing is bought on this."""
    n = len(d)
    if n < 70:
        return None
    idx = d.index
    j = n - 1
    if idx[j].strftime("%Y-%m-%d") != today or idx[j] + pd.Timedelta(minutes=5) <= now_naive:
        return None
    o = d["open"].to_numpy(float)
    h = d["high"].to_numpy(float)
    l = d["low"].to_numpy(float)
    c = d["close"].to_numpy(float)
    v = d["volume"].to_numpy(float)
    vs, cs = pd.Series(v), pd.Series(c)
    avg50p = vs.rolling(50).mean().shift(1).to_numpy()
    m9, m21, m60 = cs.rolling(9).mean().to_numpy(), cs.rolling(21).mean().to_numpy(), cs.rolling(60).mean().to_numpy()
    for i in range(n - 1):
        if idx[i].strftime("%Y-%m-%d") == today and avg50p[i] > 0 and v[i] >= mult * avg50p[i]:
            return None                                                       # an earlier candle today was already the first volume candle
    if not (avg50p[j] > 0) or v[j] < mult * avg50p[j] or np.isnan(m60[j]) or h[j] <= l[j]:
        return None
    pos = (c[j] - l[j]) / (h[j] - l[j]) * 100.0
    if not (c[j] > o[j] and pos >= close_pct and c[j] > m9[j] and c[j] > m21[j] and c[j] > m60[j] and m9[j] > m21[j] > m60[j]):
        return None
    return {"slot": idx[j], "high": float(h[j]), "low": float(l[j]), "last": float(c[j]), "vx": float(v[j] / avg50p[j]), "pos": float(pos)}


_fvwarned = set()                        # (symbol, day): the heads-up is sent once per stock per day


def _fvwarn_send(rows):
    """v23: ONE phone message per look for the heads-ups (title starts with 'EARLY: ' so the scanner's alert filter lets it through)."""
    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if not topic or not rows:
        return

    def _go():
        try:
            import requests
            lines = ["%s  Rs %.2f | volume so far %.1fx | high so far %.2f | low so far %.2f" % (x["symbol"], x["last"], x["vx"], x["high"], x["low"]) for x in rows[:15]]
            title = "EARLY: FIRST VOLUME CANDLE (5-min) FORMING (%d)" % len(rows)
            body = "\n".join(lines) + "\nPREPARE ONLY - NOT a buy signal. The candle is still forming, so the high / low can still change. Buy only after the alert 'FIRST VOLUME CANDLE BUY' (candle closed)."
            code, txt = 0, ""
            for _wait in (0, 6):
                if _wait:
                    time.sleep(_wait)
                try:
                    resp = requests.post("https://ntfy.sh/" + topic, data=body.encode("utf-8"), timeout=10, headers={"Title": title, "Tags": "eyes"})
                    code, txt = resp.status_code, (resp.text or "")[:80]
                except Exception as e:
                    code, txt = 0, "error: %s" % e
                if 200 <= code < 300 or code == 429:
                    break
            _ntfy.update(at=_now().strftime("%H:%M:%S"), code=code, who="%d forming" % len(rows), txt=txt)
            if 200 <= code < 300 and "switched off" not in str(txt).lower():
                _ntfy["ok"] += 1
            else:
                _ntfy["fail"] += 1
                log.warning("first volume heads-up: ntfy FAILED: HTTP %s %s", code, txt)
        except Exception as e:
            _ntfy["fail"] += 1
            log.warning("first volume heads-up failed: %s", e)
    threading.Thread(target=_go, daemon=True, name="fv-warn").start()


_fvlist = {"day": "", "rows": {}}      # v46: the stocks the first volume look has on its list today: {symbol: {"why": ..., "state": ...}}


def _fvl_add(day, sym, why):
    if _fvlist["day"] != day:
        _fvlist["day"] = day
        _fvlist["rows"] = {}
    _fvlist["rows"].setdefault(sym, {"why": why, "state": "waiting", "t": "-"})


def _fvl_mark(day, sym, state):
    if _fvlist["day"] == day and sym in _fvlist["rows"]:
        _fvlist["rows"][sym]["state"] = state
        _fvlist["rows"][sym]["t"] = _now().strftime("%H:%M:%S")


def fvlist_html(show):
    """v46: today's first volume list - every stock looked at, why it is on the list, and what the look found. Never raises."""
    return ("<p style='color:#9fb0c0'>Most traded 1000 stocks (average daily traded value, built after 15:45): <a href='/top_traded.csv' target='_blank' rel='noopener' style='color:#8ab4f8'>CSV</a> &middot; "
            "TradingView watchlist files (.txt, 500 each): <a href='/top_traded.txt?part=1' target='_blank' rel='noopener' style='color:#8ab4f8'>ranks 1-500</a> &middot; <a href='/top_traded.txt?part=2' target='_blank' rel='noopener' style='color:#8ab4f8'>ranks 501-1000</a></p>") + _fvlist_body(show)


def _fvlist_body(show):
    try:
        if _fvlist["day"] != show or not _fvlist["rows"]:
            return "<p style='color:#9fb0c0'>First volume candle list: nothing looked at yet today (it starts at 09:20).</p>"
        rk = {"SIGNAL": 0, "checked": 1, "waiting": 2}
        rows = sorted(_fvlist["rows"].items(), key=lambda kv: (rk.get(kv[1]["state"], 3), kv[0]))
        n_sig = sum(1 for _s, v in rows if v["state"] == "SIGNAL")
        body = "".join("<tr><td><b>%s</b></td><td>%s</td><td style='color:%s'><b>%s</b></td><td>%s</td></tr>" % (
            _tv(sym), html.escape(v["why"]), "#7be08a" if v["state"] == "SIGNAL" else "#e6edf3", html.escape(v["state"]), v["t"]) for sym, v in rows[:400])
        return ("<details><summary style='cursor:pointer;color:#8ab4f8'>First volume candle list: %d stocks looked at today, %d signal(s). 'own avg' = day volume so far as a multiple of the stock's own 50-candle average. Click to open.</summary>"
                "<div class=tw><table><tr><th>Stock</th><th>Why it is on the list</th><th>Result</th><th>Time</th></tr>%s</table></div></details>") % (len(rows), n_sig, body)
    except Exception:
        return ""


TOP_PATH = os.path.join(sw.RESULTS_DIR, "top_traded.json")
TOP_N = 1000


def top_traded_calc(d):
    """v47: (session day, average daily traded value in rupees, average daily volume, last close) from 5-minute candles d; the last day is left out when it is not complete. None when not enough data. Never raises."""
    try:
        if d is None or len(d) < 80:
            return None
        day = d.index.strftime("%Y-%m-%d")
        t = (d["volume"].astype(float) * d["close"].astype(float)).groupby(day).sum()
        v = d["volume"].astype(float).groupby(day).sum()
        if d.index[-1].strftime("%H:%M") < "15:20":
            t, v = t.iloc[:-1], v.iloc[:-1]
        if len(t) < 2:
            return None
        return (d.index[-1].strftime("%Y-%m-%d"), float(t.mean()), float(v.mean()), float(d["close"].iloc[-1]))
    except Exception:
        return None


def top_traded_store(sess, acc):
    """v47: the TOP_N most traded stocks (average daily traded value over the days in the data) saved for /top_traded.csv and /top_traded.txt. No extra download. Never raises."""
    try:
        rows = sorted(((v[1], v[2], v[3], k) for k, v in acc.items() if v[0] == sess and v[1] > 0), reverse=True)[:TOP_N]
        if len(rows) < 200:
            return 0
        tmp = TOP_PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"sess": sess, "built": _now().strftime("%Y-%m-%d %H:%M"), "rows": [[k, round(t / 1e7, 2), int(v), round(p, 2)] for t, v, p, k in rows]}, f)
        os.replace(tmp, TOP_PATH)
        return len(rows)
    except Exception as e:
        log.warning("top traded list could not be stored: %s", e)
        return 0


def top_traded_load():
    try:
        with open(TOP_PATH) as f:
            return json.load(f)
    except Exception:
        return None


def top_traded_csv():
    a = top_traded_load()
    if not a:
        return None
    return "Rank,Symbol,Avg daily traded value (Rs crore),Avg daily volume (shares),Last close,Session\n" + "".join(
        "%d,%s,%s,%s,%s,%s\n" % (i, r[0], r[1], r[2], r[3], a["sess"]) for i, r in enumerate(a["rows"], 1))


def top_traded_txt(part=0, size=500):
    """part 0 = all; part 1, 2, ... = ranks 1-500, 501-1000, ... (a TradingView watchlist holds up to 500 symbols on the Essential plan)."""
    a = top_traded_load()
    if not a:
        return None
    rows = a["rows"] if part < 1 else a["rows"][(part - 1) * size: part * size]
    return ",".join("NSE:" + r[0] for r in rows)


FV_AVG_PATH = os.path.join(sw.RESULTS_DIR, "fv_avg50.json")
FV_AVG_RATIO = 6.0                     # v45: before 09:40 a stock is looked at when its day volume so far is >= this x its OWN 50-candle average (saved after the close; 6 is looser than the 10x rule on purpose)
FV_AVG_MAX = 150
_fvavg_cache = {"mt": None, "sess": None, "avg": {}}


def fv_avg_store(sess, acc):
    """v45: after the close the all-stock scan already has every stock candles: keep each stock average volume of its LAST 50 candles of the session (= what its 09:15 candle is compared with tomorrow). No extra download. Never raises."""
    try:
        avg = {k: round(v[1], 1) for k, v in acc.items() if v[0] == sess and v[1] > 0}
        if len(avg) < 200:
            return 0
        tmp = FV_AVG_PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"sess": sess, "built": _now().strftime("%Y-%m-%d %H:%M"), "avg": avg}, f)
        os.replace(tmp, FV_AVG_PATH)
        return len(avg)
    except Exception as e:
        log.warning("first volume averages could not be stored: %s", e)
        return 0


def fv_avg_load(today):
    """v45: {symbol: average volume of the last 50 candles of the last session} when the saved file is from a session BEFORE today, else {}. Never raises."""
    try:
        mt = os.path.getmtime(FV_AVG_PATH)
        if _fvavg_cache["mt"] != mt:
            with open(FV_AVG_PATH) as f:
                a = json.load(f)
            _fvavg_cache.update(mt=mt, sess=a.get("sess"), avg=a.get("avg") or {})
        return _fvavg_cache["avg"] if _fvavg_cache["sess"] and _fvavg_cache["sess"] < today else {}
    except Exception:
        return {}


def _fv_candidates(now):
    out, seen = [], set()
    try:
        import spurt10_live as sp
        uni = dict(sp._load_universe())
        mins = now.hour * 60 + now.minute
        snaps = list(sp._early.get("snaps") or [])
        if mins < 9 * 60 + 40 and snaps and sp._early.get("date") == now.strftime("%Y-%m-%d"):
            q = snaps[-1][1]
            av = fv_avg_load(now.strftime("%Y-%m-%d"))
            if av:                                                   # v45: every stock judged against its OWN average volume (price-neutral), no turnover
                ra = []
                for sym, (px, vol) in q.items():
                    a = av.get(sym)
                    if a and sym in uni and px >= sp.MIN_PRICE and vol >= FV_AVG_RATIO * a and not sp._thin_now(sym):
                        ra.append((vol / a, sym))
                ra.sort(reverse=True)
                for _r, sym in ra[:FV_AVG_MAX]:
                    seen.add(sym)
                    out.append((sym, str(uni[sym])))
                    _fvl_add(now.strftime("%Y-%m-%d"), sym, "own avg %.1fx" % _r)
            rk = []
            for sym, (px, vol) in q.items():
                if sym in uni and px >= sp.MIN_PRICE and vol > 0 and not sp._thin_now(sym):
                    rk.append((px * vol, sym))
            rk.sort(reverse=True)
            for _t, sym in rk[:FV_TOP_TURNOVER]:
                if sym in seen:
                    continue
                seen.add(sym)
                out.append((sym, str(uni[sym])))
                _fvl_add(now.strftime("%Y-%m-%d"), sym, "top turnover")
            rv = sorted(((vol, sym) for sym, (px, vol) in q.items() if sym in uni and px >= sp.MIN_PRICE and vol > 0 and not sp._thin_now(sym)), reverse=True)
            for _v, sym in rv[:FV_TOP_VOLUME]:                       # v44: busiest by SHARES too (price-neutral)
                if sym not in seen:
                    seen.add(sym)
                    out.append((sym, str(uni[sym])))
                    _fvl_add(now.strftime("%Y-%m-%d"), sym, "top shares traded")
    except Exception as e:
        log.warning("first volume candle: turnover list failed: %s", e)
    for sym, sid, _r in screen_candidates(now):
        if sym not in seen:
            seen.add(sym)
            out.append((sym, sid))
            _fvl_add(now.strftime("%Y-%m-%d"), sym, "price/volume screen")
    return out


def fv_tick(now=None, fetch=None, candidates=None, send_fn=None, warn_fn=None):
    """One look for the FIRST VOLUME CANDLE alert. Returns the number of new alerts. Never raises."""
    try:
        now = now or _now()
        if not (FV_ON and COMBO_ON and ON) or now.weekday() >= 5:
            return 0
        mins = now.hour * 60 + now.minute
        if not (FV_FROM[0] * 60 + FV_FROM[1] <= mins <= FV_TO[0] * 60 + FV_TO[1]) or now.second < 5 and mins == FV_FROM[0] * 60 + FV_FROM[1]:
            return 0
        fetch = fetch or _cfetch
        send_fn = send_fn or _csend
        day = now.strftime("%Y-%m-%d")
        slot = _slot_start(now)
        nowv = now.replace(tzinfo=None)
        cands = candidates if candidates is not None else _fv_candidates(now)
        for k in [k for k in _fvdone if k[1] != slot]:
            _fvdone.pop(k, None)
        _fvstat.update(at=now.strftime("%H:%M:%S"), cands=len(cands), done=0)
        log.info("first volume candle: %d candidate(s) this look (max %d downloaded)", len(cands), FV_MAX_FETCH)
        new, done_n, warn = 0, 0, []
        for sym, sid in cands:
            if done_n >= FV_MAX_FETCH:
                break
            mid = (now.minute % 5) >= 3                                  # v23: in the last 2 minutes of the candle a second look judges the FORMING candle (heads-up)
            key = (sym, slot, "m") if mid else (sym, slot)
            if key in _fvdone or (mid and (sym, day) in _fvwarned):
                continue
            _fvdone[key] = now
            done_n += 1
            _fvstat["done"] = done_n
            d = fetch(sid)
            if not mid:
                _fvl_mark(day, sym, "checked")
            if d is None or len(d) == 0:
                _fvdone.pop(key, None)                                  # v33: no data yet (Dhan lags at the open): look again next time, not only in the next candle
                continue
            try:
                if not mid and d.index[-1].strftime("%Y-%m-%d") != day:
                    _fvdone.pop(key, None)                              # v33: today's first candles are not in the data yet
                    continue
            except Exception:
                pass
            if mid:
                w = fv_forming(d, day, nowv)
                if w:
                    with _clocked() as a:
                        have = any(x["id"] == "FV|%s|%s" % (sym, day) for x in a.get(day, []))
                    if not have:
                        _fvwarned.add((sym, day))
                        warn.append(dict(w, symbol=sym))
                continue
            r = fv_eval(d, day, nowv)
            if not r:
                continue
            iid = "FV|%s|%s" % (sym, day)
            risk = r["high"] - r["low"]
            with _clocked() as a:
                items = a.setdefault(day, [])
                if any(x["id"] == iid for x in items) or sum(1 for x in items if x.get("kind") == "FIRSTVOL") >= FV_MAX_ALERTS:
                    continue
                ent, sl = round(r["high"], 2), round(r["low"], 2)
                it = {"id": iid, "kind": "FIRSTVOL", "symbol": sym, "sid": sid, "slot": r["slot"].strftime("%Y-%m-%d %H:%M"), "time": now.strftime("%H:%M:%S"), "status": "SIGNAL",
                      "spurt": "-", "strong_time": r["slot"].strftime("%d %b %H:%M"), "strong_ago": 0, "price": round(r["last"], 2), "entry": ent, "sl": sl,
                      "risk_pct": round(risk / ent * 100.0, 2), "qty": int(COMBO_RISK_RS // risk) if risk > 0 else 0, "vx": round(r["vx"], 1),
                      "t1": round(ent + risk, 2), "t2": round(ent + 2 * risk, 2), "t3": round(ent + 3 * risk, 2), "close": round(r["close"], 2), "final_vx": round(r["vx"], 1),
                      "note": "candle closed; close at %.0f%% of its range" % r["pos"], "updated": now.strftime("%H:%M:%S"), "fwd": "WAIT"}
                if it["qty"] < 1:
                    continue
                items.append(it)
            new += 1
            _fvl_mark(day, sym, "SIGNAL")
            _fvstat["alerts"] += 1
            log.info("first volume candle: %s %.0fx  entry %.2f sl %.2f", sym, r["vx"], ent, sl)
            send_fn(it)
        if warn:
            log.info("first volume heads-up: %s", [x["symbol"] for x in warn])
            (warn_fn or _fvwarn_send)(warn)
        return new
    except Exception as e:
        log.warning("first volume candle tick failed: %s", e)
        return 0



# ---- SEND TO THE DHAN BRIDGE, 1 SHARE (v11). Same route and payload as scanner_trade.py: "source":"scanner", qty 1, fixed_lot. The bridge's own scanner-auto switch (/scanner_auto page) is the final gate: switch it off and
#      nothing is traded. FIRST VOLUME CANDLE and COMBO BUY are watched as a STOP ENTRY: the order is sent when the price breaks ABOVE the signal candle's high (but not more than FW_MAX_ABOVE_PCT above it = never chase),
#      not before; it is dropped if the price falls to the SL first, or after FW_WAIT_MIN minutes. The price comes from the quote reads already made every 2 minutes (no Dhan call).
FW_ON = True
TREND_PATH = os.path.join(sw.RESULTS_DIR, "trend_sma21.json")
_trend_cache = {"mt": None, "sess": None, "rows": {}}


def _tf_code(c, n, slow):
    """v56: one chart (a series of closes): 1 = SMA n rising AND last close above SMA slow, 0 = SMA n not rising, 2 = close not above SMA slow, 3 = history too short."""
    c = c.astype(float).dropna()
    if len(c) < slow + 2:
        return 3
    m = c.rolling(n).mean()
    if not (m.iloc[-1] > m.iloc[-2]):
        return 0
    if not (c.iloc[-1] > c.rolling(slow).mean().iloc[-1]):
        return 2
    return 1


def trend_calc(d, n=None, slow=None):
    """v56: (daily code, weekly code) for one stock's DAILY candles, see _tf_code (1 = passes). Weekly bars are built from the daily ones."""
    import live_scanner as ls
    n = n or FW_TREND_SMA
    slow = slow or FW_TREND_SLOW
    if d is None or len(d) == 0:
        return 3, 3
    dcode = _tf_code(d["close"], n, slow)
    w = ls.build_weekly_bars(d)
    wcode = 3 if w is None else _tf_code(w["close"], n, slow)
    return dcode, wcode


def _trend_why(code, tf):
    return {0: "%s SMA %d not rising" % (tf, FW_TREND_SMA), 2: "%s close not above SMA %d" % (tf, FW_TREND_SLOW), 3: "%s history too short for SMA %d" % (tf, FW_TREND_SLOW)}.get(code, "%s trend not ok" % tf)


def trend_scan(universe, sess):
    """v55: after the close, one daily download per stock (slow, 2 workers) -> results/trend_sma21.json {symbol: [daily rising, weekly rising]}. Nothing is kept but the yes/no. Never raises."""
    try:
        import live_scanner as ls
        from concurrent.futures import ThreadPoolExecutor
        _carry.update(done=0, total=len(universe), msg="trend data (daily / weekly SMA %d + SMA %d)" % (FW_TREND_SMA, FW_TREND_SLOW))

        def one(t):
            sym, sid = t
            try:
                _t = _now()
                time.sleep(1.2 if 9 * 60 + 10 <= _t.hour * 60 + _t.minute <= 15 * 60 + 40 else 0.8)
                d = ls.fetch_daily_history(str(sid), "NSE_EQ")
                if d is None or len(d) == 0:
                    return None
                return sym, trend_calc(d)
            except Exception:
                return None
            finally:
                _carry["done"] += 1
        with ThreadPoolExecutor(max_workers=CARRY_WORKERS) as ex:
            got = [x for x in ex.map(one, universe) if x]
        if len(got) < 200:
            log.warning("trend data: only %d stocks read - not saved", len(got))
            return 0
        os.makedirs(sw.RESULTS_DIR, exist_ok=True)
        tmp = TREND_PATH + ".tmp"
        with open(tmp, "w") as f:
            json.dump({"sess": sess, "built": _now().strftime("%Y-%m-%d %H:%M"), "sma": FW_TREND_SMA, "slow": FW_TREND_SLOW, "rule": 2, "rows": {a: [b[0], b[1]] for a, b in got}}, f)
        os.replace(tmp, TREND_PATH)
        log.info("trend data saved: %d stocks", len(got))
        return len(got)
    except Exception as e:
        log.warning("trend data failed: %s", e)
        return 0


def trend_load(today):
    """v55: {symbol: [daily, weekly]} from the file saved after a session BEFORE today (at most 5 days old), else {}. Never raises."""
    try:
        mt = os.path.getmtime(TREND_PATH)
        if _trend_cache["mt"] != mt:
            with open(TREND_PATH) as f:
                a = json.load(f)
            _trend_cache.update(mt=mt, sess=a.get("sess") if a.get("rule") == 2 else None, rows=a.get("rows") or {})
        sess = _trend_cache["sess"]
        if not sess or sess >= today:
            return {}
        if (datetime.strptime(today, "%Y-%m-%d") - datetime.strptime(sess, "%Y-%m-%d")).days > 5:
            return {}
        return _trend_cache["rows"]
    except Exception:
        return {}


FW_TREND_ON = True                     # v54: before an order is sent the SMA FW_TREND_SMA must be rising on the daily AND the weekly chart
FW_TREND_SMA = 21
FW_TREND_SLOW = 60                    # v56: AND the last close must be above this SMA, on the daily and the weekly chart


def _fw_trend(it):
    """v56: (ok, reason). On the daily AND the weekly chart: SMA 21 rising and the close above SMA 60. Fails closed (not sent) when the history cannot be read."""
    try:
        _st = trend_load(_now().strftime("%Y-%m-%d")).get(it["symbol"])          # built last night
        if _st is not None:
            if _st[0] != 1:
                return False, _trend_why(_st[0], "daily")
            if _st[1] != 1:
                return False, _trend_why(_st[1], "weekly")
            return True, ""
        import live_scanner as ls
        sid = str(it.get("sid") or "")
        if not sid:
            return False, "trend check: no security id"
        d = ls.fetch_daily_history_cached(it["symbol"], sid, "NSE_EQ")
        if d is None or len(d) < FW_TREND_SLOW + 2:
            return False, "trend check: not enough daily history"
        dc, wc = trend_calc(d)
        if dc != 1:
            return False, _trend_why(dc, "daily")
        if wc != 1:
            return False, _trend_why(wc, "weekly")
        return True, ""
    except Exception as e:
        return False, "trend check failed: %s" % str(e)[:60]


FW_TYPES = {"FIRSTVOL": "FIRST_VOL_BUY", "COMBO": "COMBO_BUY", "STRONG": "STRONG_BUY"}
FW_WAIT_MIN = 45
FW_MAX_ABOVE_PCT = 0.3
FW_UNTIL = (14, 30)
FYERS_URL = os.environ.get("FYERS_BRIDGE_URL", "").strip()    # v60: webhook address of the FYERS swing bridge, like https://YOUR-FYERS-BRIDGE.onrender.com/webhook/YOUR_SECRET  (empty = not sent to Fyers)
FYERS_KINDS = ("STRONG", "FIRSTVOL")                            # v60: which of the forwarded signals also go to Fyers (STRONG BUY and FIRST VOLUME CANDLE; add "COMBO" to include COMBO BUY)
FW_QUOTE_MAX_AGE_SEC = 300


def _fw_price(sym):
    try:
        import spurt10_live as sp
        snaps = list(sp._early.get("snaps") or [])
        if not snaps:
            return None
        t, q = snaps[-1]
        if time.time() - t > FW_QUOTE_MAX_AGE_SEC:
            return None
        v = q.get(sym)
        return float(v[0]) if v else None
    except Exception:
        return None


def _fw_url():
    try:
        import scanner_trade
        return scanner_trade.BRIDGE_URL
    except Exception:
        import plan_page
        return plan_page.BRIDGE_URL


def _fw_post(it, px):
    """Sends one signal to the bridge. Returns the answer text."""
    import requests
    r = it["entry"] - it["sl"]
    payload = {"type": FW_TYPES[it["kind"]], "symbol": it["symbol"], "side": "buy", "price": round(round(px / 0.05) * 0.05, 2), "sl": it["sl"],
               "t1": it["t1"], "t2": it["t2"], "t3": it["t3"], "t4": round(it["entry"] + 4 * r, 2), "t5": round(it["entry"] + 5 * r, 2), "t6": round(it["entry"] + 6 * r, 2),
               "qty": 1, "fixed_lot": "true", "source": "scanner", "tf": 5}
    last = ""
    for _n in range(3):
        try:
            resp = requests.post(_fw_url(), json=payload, timeout=15)
            last = "HTTP %s %s" % (resp.status_code, (resp.text or "")[:80])
            if resp.status_code < 500:
                break
        except Exception as e:
            last = "error: %s" % e
        time.sleep(5)
    if FYERS_URL and it.get("kind") in FYERS_KINDS:                           # v60: the same signal to the FYERS swing bridge (never disturbs the Dhan send above)
        try:
            fres = requests.post(FYERS_URL, json=payload, timeout=15)
            last += " | Fyers: HTTP %s %s" % (fres.status_code, (fres.text or "")[:60])
        except Exception as e:
            last += " | Fyers: error %s" % e
    return last


def fw_tick(now=None, price_fn=None, post_fn=None, trend_fn=None):
    """Looks at every signal of today that waits for its entry (fwd == WAIT) and sends it to the bridge when the price breaks above the signal high. Returns the number sent. Never raises."""
    try:
        now = now or _now()
        if not (FW_ON and COMBO_ON and ON) or now.weekday() >= 5:
            return 0
        day = now.strftime("%Y-%m-%d")
        waiting = [x for x in _cread().get(day, []) if x.get("fwd") == "WAIT"]
        if not waiting:
            return 0
        price_fn = price_fn or _fw_price
        post_fn = post_fn or _fw_post
        trend_fn = trend_fn or _fw_trend
        sent = 0
        for it in waiting:
            px = price_fn(it["symbol"])
            verdict, ans = None, ""
            age = (now.replace(tzinfo=None) - datetime.strptime(day + " " + it["time"], "%Y-%m-%d %H:%M:%S")).total_seconds() / 60.0
            if now.hour * 60 + now.minute > FW_UNTIL[0] * 60 + FW_UNTIL[1] or age > FW_WAIT_MIN:
                verdict, ans = "EXPIRED", "entry (high %.2f) was not broken in time - not sent" % it["entry"]
            elif px is None:
                continue
            elif px <= it["sl"]:
                verdict, ans = "SL FIRST", "price %.2f went to the SL %.2f before the entry - not sent" % (px, it["sl"])
            elif px > it["entry"] * (1 + FW_MAX_ABOVE_PCT / 100.0):
                verdict, ans = "RAN AWAY", "price %.2f is more than %.1f%% above the entry %.2f - not chased" % (px, FW_MAX_ABOVE_PCT, it["entry"])
            elif px >= it["entry"]:
                _tok, _twhy = trend_fn(it) if FW_TREND_ON else (True, "")
                if not _tok and _twhy.startswith("trend check failed"):
                    continue                                              # a read error is tried again on the next look (the verdict is only final for a real "not rising")
                if not _tok:
                    verdict, ans = "NO TREND", "not sent: " + _twhy
                else:
                    ans = post_fn(it, px)
                    verdict = "SENT"
            else:
                continue
            with _clocked() as a:
                for x in a.get(day, []):
                    if x["id"] == it["id"] and x.get("fwd") == "WAIT":
                        x.update(fwd=verdict, fwd_note=ans, fwd_at=now.strftime("%H:%M:%S"))
            log.info("bridge send %s %s: %s %s", it["symbol"], it["kind"], verdict, ans)
            if verdict == "SENT":
                sent += 1
        return sent
    except Exception as e:
        log.warning("bridge send tick failed: %s", e)
        return 0



# ---- FOLLOW-UP DATA (v12): what every FIRST VOLUME CANDLE / COMBO BUY signal did on the signal day and the next 2 trading days, written into the same CSV, so you can decide later which signals can be kept for SWING.
#      Run once a day after FU_FROM; 1 candle download per signal (5-minute candles, the same download the scanner already uses). Entry = the signal high (first candle after the signal that trades at/above it).
FU_ON = True
FU_FROM = (16, 0)
FU_KINDS = ("FIRSTVOL", "COMBO", "STRONG")      # v17: STRONG BUY alerts are followed too (not the FADED ones)
FU_MAX_RUN = 400                       # most candle downloads in one follow-up run (it runs after 16:00, market closed)
FU_DAYS_BACK = 10                      # signals up to this many calendar days old are followed
FU_COLS = ["entered", "entry_time", "d0_result", "d0_close_R", "d1_open_R", "d1_close_R", "d2_open_R", "d2_close_R", "max_R_2d", "min_R_2d", "sl_day", "t1_day", "t2_day", "t3_day", "days_after_seen", "fu_done"]
_fu = {"day": "", "running": False, "msg": ""}


def fu_calc(d, it):
    """d: 5-minute candles (IST start times) holding the signal day and the days after it. it: the stored signal. Returns the follow-up dict (all values plain text / numbers)."""
    ent, sl = float(it["entry"]), float(it["sl"])
    rk = ent - sl
    if rk <= 0:
        return None
    day = it["slot"][:10]
    st = pd.Timestamp(it["slot"]) + pd.Timedelta(minutes=5)
    dates = sorted({x.strftime("%Y-%m-%d") for x in d.index})
    after = [x for x in dates if x > day]
    tg = [float(it["t1"]), float(it["t2"]), float(it["t3"])]
    R = lambda px: round((px - ent) / rk, 2)
    out = {"entered": "N", "entry_time": "", "d0_result": "NOENTRY", "d0_close_R": "", "d1_open_R": "", "d1_close_R": "", "d2_open_R": "", "d2_close_R": "", "max_R_2d": "", "min_R_2d": "",
           "sl_day": "-", "t1_day": "-", "t2_day": "-", "t3_day": "-", "days_after_seen": min(len(after), 2), "fu_done": ("Y" if len(after) >= 2 else "N")}
    keep = [x for x in [day] + after[:2]]
    rows = d[(d.index >= st) & (d.index.strftime("%Y-%m-%d").isin(keep))]
    entered, hi_r, lo_r = False, None, None
    d0_sl, d0_best = False, 0
    for ts, r in rows.iterrows():
        dd = ts.strftime("%Y-%m-%d")
        di = keep.index(dd)
        h, l = float(r["high"]), float(r["low"])
        if not entered:
            if h >= ent:
                entered = True
                out["entered"], out["entry_time"] = "Y", ts.strftime("%d %b %H:%M")
            else:
                continue
        hi_r = R(h) if hi_r is None else max(hi_r, R(h))
        lo_r = R(l) if lo_r is None else min(lo_r, R(l))
        if l <= sl and out["sl_day"] == "-":
            out["sl_day"] = "D%d" % di
            if di == 0:
                d0_sl = True
        for k, lv in enumerate(tg):
            key = "t%d_day" % (k + 1)
            if h >= lv and out[key] == "-" and not (di == 0 and d0_sl):
                out[key] = "D%d" % di
                if di == 0:
                    d0_best = max(d0_best, k + 1)
    if entered:
        out["max_R_2d"], out["min_R_2d"] = hi_r, lo_r
        out["d0_result"] = "SL" if d0_sl else ("T%d" % d0_best if d0_best else "OPEN")
    for i, dd in enumerate(keep):
        sub = d[d.index.strftime("%Y-%m-%d") == dd]
        if len(sub) == 0:
            continue
        if i == 0 and entered:
            out["d0_close_R"] = R(float(sub["close"].iloc[-1]))
        elif i == 1:
            out["d1_open_R"], out["d1_close_R"] = R(float(sub["open"].iloc[0])), R(float(sub["close"].iloc[-1]))
        elif i == 2:
            out["d2_open_R"], out["d2_close_R"] = R(float(sub["open"].iloc[0])), R(float(sub["close"].iloc[-1]))
    return out


def fu_run(now=None, fetch=None):
    """Fills the follow-up of every open signal of the last FU_DAYS_BACK days. Never raises."""
    if _fu["running"]:
        return
    _fu.update(running=True, msg="running")
    try:
        now = now or _now()
        fetch = fetch or _cfetch
        a = _cread()
        todo = []
        for dd in sorted(a)[-FU_DAYS_BACK:]:
            for x in a[dd]:
                if x.get("kind", "COMBO") in FU_KINDS and x.get("status") != "FADED" and (x.get("fu") or {}).get("fu_done") != "Y":
                    todo.append((dd, x["id"], x["sid"], x))
        n = 0
        if len(todo) > FU_MAX_RUN:
            log.warning("follow-up: %d signals open, only the first %d are followed in this run", len(todo), FU_MAX_RUN)
            todo = todo[:FU_MAX_RUN]
        for dd, iid, sid, x in todo:
            try:
                d = fetch(sid)
                if d is None or len(d) == 0:
                    continue
                res = fu_calc(d, x)
                if not res:
                    continue
                with _clocked() as b:
                    for y in b.get(dd, []):
                        if y["id"] == iid:
                            y["fu"] = res
                n += 1
            except Exception as e:
                log.warning("follow-up %s failed: %s", x.get("symbol"), e)
            time.sleep(1.0)
        _fu["msg"] = "done: %d signal(s) followed" % n
        log.info("follow-up data: %s", _fu["msg"])
    except Exception as e:
        _fu["msg"] = "failed: %s" % e
        log.warning("follow-up failed: %s", e)
    finally:
        _fu["running"] = False


def fu_tick(now=None):
    try:
        now = now or _now()
        if not (FU_ON and COMBO_ON and ON) or now.weekday() >= 5 or now.hour * 60 + now.minute < FU_FROM[0] * 60 + FU_FROM[1] or _fu["day"] == now.strftime("%Y-%m-%d") or _fu["running"]:
            return
        _fu["day"] = now.strftime("%Y-%m-%d")
        threading.Thread(target=fu_run, daemon=True, name="combo-followup").start()
    except Exception:
        pass


_CCOLS = ["date", "alert_time", "candle", "kind", "symbol", "status", "price_at_alert", "strong_buy_candle", "candles_after_strong_buy", "spurt_signal", "entry_high", "sl", "risk_pct", "qty_risk_%d" % int(COMBO_RISK_RS),
          "t1", "t2", "t3", "volume_x_at_alert", "volume_x_at_close", "close_of_candle", "note"] + ["fu_" + c for c in FU_COLS]


def _kname(x):
    k = x.get("kind")
    return "FIRST VOLUME CANDLE" if k == "FIRSTVOL" else ("STRONG BUY" if k == "STRONG" else "COMBO BUY")


def combo_csv(day=None, late=False):
    out = StringIO()
    w = csv.writer(out)
    w.writerow(_CCOLS)
    a = _cread()
    for d in sorted(a):
        if day and d != day:
            continue
        for x in a[d]:
            if (x.get("status") == "LATE") != late:
                continue
            w.writerow([d, x["time"], x["slot"][11:], _kname(x), x["symbol"], x["status"], x.get("price", ""), x["strong_time"], x["strong_ago"],
                        x["spurt"], x["entry"], x["sl"], x["risk_pct"], x.get("qty", ""), x["t1"], x["t2"], x["t3"], x["vx"], x.get("final_vx"), x.get("close"), x.get("note", "")] + [(x.get("fu") or {}).get(c, "") for c in FU_COLS])
    return out.getvalue()


def _tv(sym):
    """v16: clickable TradingView link (his saved chart layout, 5-minute) for a stock name; opens in a new tab."""
    from urllib.parse import quote
    u = "https://www.tradingview.com/chart/0EgLLSCs/?symbol=" + quote("NSE:" + str(sym).replace("-", "_"), safe=":_") + "&interval=5"
    return "<a href='%s' target='_blank' rel='noopener' style='color:#8ab4f8'>%s</a>" % (html.escape(u, quote=True), html.escape(str(sym)))


def _carry_parts():
    """v22: (status paragraphs, carried-over list) - the list now has its own page /combo_carry."""
    d0, info = carry_load("9999-99-99")          # v15: ALWAYS the newest stored scan, whichever day is clicked (before, a clicked past day showed none)
    cr = ""
    if info:
        cr = "".join("<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (_tv(x["symbol"]), x["strong_time"], x["ago_end"], x["valid_candles"], x["close"], x.get("box_candles", "-") if x.get("box_candles") is not None else "-", ("%.2f%%" % x["box_pct"]) if x.get("box_pct") is not None else "-") for x in info["items"])
    carry_html = ("<h3 id='carry'>STRONG BUYs carried over from %s (%s stocks scanned %s, %d still valid)</h3>%s" % (
        d0, info["stocks"], info["scanned_at"], len(info["items"]), ("<div class=tw><table><tr><th>Stock</th><th>Strong Buy candle</th><th>Candles before the close</th><th>Valid for this many candles of the next session</th>"
                                                                      "<th>Close</th><th>Box size: candles</th><th>Box size: height %</th></tr>" + cr + "</table></div>") if cr else "<p>None.</p>")) if info else "<h3 id='carry'>No carried-over STRONG BUY scan stored yet.</h3>"
    listing = carry_html
    carry_html = ("<p style='color:#9fb0c0'>Scan status: %s. <a href='/combo_carry_run' target='_blank' rel='noopener'>Run the scan now</a> (about the last session's candles; takes a few minutes). Done automatically after %02d:%02d on every trading day. Last look: %s, %d candidate(s), %d downloaded. First volume candle look: %s, %d candidate(s), %d downloaded, %d alert(s) today. Phone alerts since the last restart: %d sent OK, %d FAILED; last: %s HTTP %s %s %s.</p>" % (
        html.escape(_carry["msg"] or "idle") + ((" %d / %d" % (_carry["done"], _carry["total"])) if _carry["running"] else ""), CARRY_FROM[0], CARRY_FROM[1], _look["at"], _look["cands"], _look["done"], _fvstat["at"], _fvstat["cands"], _fvstat["done"], _fvstat["alerts"], _ntfy["ok"], _ntfy["fail"], _ntfy["at"], _ntfy["code"], html.escape(str(_ntfy["who"])), html.escape(str(_ntfy["txt"])))) + carry_html
    carry_html = _tg_line() + _wp_line() + carry_html
    return carry_html[:len(carry_html) - len(listing)], listing


def combo_html(day=None, late=False):
    a = _cread()
    days = sorted(a)
    show = day or _now().strftime("%Y-%m-%d")
    col = {"SIGNAL": "#7be08a", "EARLY": "#ffd54f", "CONFIRMED": "#7be08a", "FADED": "#ff7070", "NO DATA": "#9fb0c0", "LATE": "#c9a0ff"}
    rows = "".join(
        "<tr><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td style='color:%s'><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s%%</td><td>%s</td><td>%s / %s / %s</td>"
        "<td>%sx</td><td>%s</td><td>%s</td></tr>" % (x["slot"][11:], x["time"], _tv(x["symbol"]), _kname(x), col.get(x["status"], "#e6edf3"),
                                                    x["status"], ("box breakout" if x.get("kind") == "STRONG" else ("first volume candle %sx" % x["vx"] if x.get("kind") == "FIRSTVOL" else "%s (%s candles before) + %s%s" % (x["strong_time"], x["strong_ago"], x["spurt"], (" | " + html.escape(x["sb"])) if x.get("sb") else ""))),
                                                    x.get("price", "-"), x["entry"], x["sl"], x["risk_pct"], x.get("qty", "-"), x["t1"], x["t2"], x["t3"], x["vx"], x.get("close") or "-", html.escape(x.get("note", "") + ((" | bridge: " + x["fwd"] + " " + x.get("fwd_note", "")) if x.get("fwd") else "")))
        for x in reversed([y for y in a.get(show, []) if (y.get("status") == "LATE") == late]))
    chips = " ".join("<a href='?date=%s' style='color:#8ab4f8'>%s</a>" % (d, d) for d in days[-10:])
    carry_html, _listing = _carry_parts()
    if late:
        _hl = ("<p style='color:#9fb0c0'>Hourly missed-signal check (spurts list, price within +/-%sR of the entry, T1/SL not yet touched): %s. The scan after %02d:%02d adds the rest.</p>" % (LATE_NEAR_R, html.escape(_late_h['msg']), CARRY_FROM[0], CARRY_FROM[1]))
        return ("<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><meta http-equiv='refresh' content='60'><title>Missed signals</title>%s</head><body>"
                "<h2>MISSED SIGNALS &mdash; %s</h2><p style='color:#9fb0c0'>FIRST VOLUME CANDLE / COMBO signals the live look missed, found later. NO alert at the time and NO order. Now %s IST. "
                "<a href='/combo_missed.csv' target='_blank' rel='noopener'>CSV (all days)</a> &middot; <a href='/combo_early' target='_blank' rel='noopener'>Early combo buy</a></p>%s<p>Days: %s</p>%s</body></html>") % (
            _CSS, show, _now().strftime("%H:%M:%S"), _hl, chips or "-",
            ("<div class=tw><table><tr><th>Candle</th><th>Found</th><th>Stock</th><th>Type</th><th>Status</th><th>Signal</th><th>Price at candle close</th><th>Entry (high)</th><th>SL</th>"
             "<th>Risk</th><th>Qty (risk Rs 2000)</th><th>T1 / T2 / T3</th><th>Volume x</th><th>Candle close</th><th>Note</th></tr>" + rows + "</table></div>") if rows else "<p>No missed signal on this day.</p>")
    carry_html = fvlist_html(show) + carry_html
    return ("<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><meta http-equiv='refresh' content='20'><title>Early combo buy</title>%s</head><body>"
            "<h2>EARLY COMBO BUY &mdash; %s</h2><p style='color:#9fb0c0'>early_follow v26 &middot; <a href='/combo_carry' target='_blank' rel='noopener' style='color:#8ab4f8'>Carried-over STRONG BUY list (own page)</a> &middot; SPURT COMBO: a CONSOL BOX STRONG BUY first, then within %d five-minute candles a VS+SMA or SPURT TREND signal. "
            "Alert comes while the 5-minute candle is STILL FORMING; after it closes the row becomes CONFIRMED or FADED. Looked at: ALL stocks through the quick price/volume screen, plus the carried-over STRONG BUYs and today's early spurt list. "
            "Alert only, no order. Now %s IST. <a href='/combo_early.csv' target='_blank' rel='noopener'>CSV (all days)</a> &middot; <a href='/early_follow' target='_blank' rel='noopener'>Early follow</a> &middot; <a href='/combo_plan' target='_blank' rel='noopener'>Plan of confirmed signals</a> &middot; <a href='/combo_missed' target='_blank' rel='noopener' style='color:#c9a0ff'>Missed signals (own page)</a></p>"
            "<p>Days: %s</p>%s%s</body></html>") % (_CSS, show, COMBO_SEQ_N, _now().strftime("%H:%M:%S"), chips or "-", carry_html,
                                                    ("<div class=tw><table><tr><th>Candle</th><th>Alert</th><th>Stock</th><th>Alert type</th><th>Status</th><th>Signal</th><th>Price at alert</th><th>Entry (high)</th><th>SL</th>"
                                                     "<th>Risk</th><th>Qty (risk Rs 2000)</th><th>T1 / T2 / T3</th><th>Volume x</th><th>Candle close</th><th>Note</th></tr>" + rows + "</table></div>") if rows else "<p>No early combo alert on this day.</p>")



def carry_csv():
    """v49: the carried-over STRONG BUY list as CSV (newest stored scan). None when there is none."""
    d0, info = carry_load("9999-99-99")
    if not info:
        return None
    return "Stock,Session,Strong Buy candle,Candles before the close,Valid for candles of next session,Close,Box candles,Box height %\n" + "".join(
        "%s,%s,%s,%s,%s,%s,%s,%s\n" % (x["symbol"], d0, x["strong_time"], x["ago_end"], x["valid_candles"], x["close"], x.get("box_candles", ""), x.get("box_pct", "")) for x in info["items"])


def combo_carry_html():
    """v22: the carried-over STRONG BUY list on its own page (it is 300+ rows, so today's signals on /combo_early were far below it)."""
    status, listing = _carry_parts()
    return ("<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><meta http-equiv='refresh' content='60'><title>Carried-over STRONG BUY</title>%s</head><body>"
            "<h2>CARRIED-OVER STRONG BUY LIST</h2><p style='color:#9fb0c0'>early_follow v26 &middot; Stocks that ended the last session with a STRONG BUY (box breakout) that is still inside its %d-candle window; "
            "the scanner watches ONLY the spurt part for them in the morning. Now %s IST. <a href='/combo_early' target='_blank' rel='noopener' style='color:#8ab4f8'>Today's signals</a> &middot; "
            "<a href='/combo_carry.csv' target='_blank' rel='noopener' style='color:#8ab4f8'>CSV (this carried-over list)</a></p>%s%s</body></html>") % (
        _CSS, COMBO_SEQ_N, _now().strftime("%H:%M:%S"), status, listing)


def combo_plan_html(day=None, _raw=False, _drop=None):
    """v37: NEXT-DAY PLAN of the confirmed signals (FIRST VOLUME CANDLE after the candle closed, EARLY COMBO BUY and EARLY STRONG BUY with status CONFIRMED). Read-only: no order is sent from this page."""
    a = _cread()
    days = [d for d in sorted(a) if any(_plan_ok(x) for x in a[d])]
    show = day or (days[-1] if days else _now().strftime("%Y-%m-%d"))
    best = {}
    for x in a.get(show, []):
        if not _plan_ok(x):
            continue
        k = (x["symbol"], x.get("kind"))
        try:
            v = float(x.get("vx") or 0)
        except Exception:
            v = 0.0
        if k not in best or v > best[k][0]:
            best[k] = (v, x)
    items = sorted((b[1] for b in best.values() if not (_drop and (b[1]["symbol"], b[1].get("kind")) in _drop)), key=lambda x: -float(x.get("vx") or 0))
    nm = {"FIRSTVOL": "FIRST VOLUME CANDLE", "STRONG": "STRONG BUY", "COMBO": "COMBO BUY"}
    rows = "".join(
        "<tr><td>%d</td><td><b>%s</b></td><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s%%</td><td>%s</td><td>%s / %s / %s</td><td>%sx</td><td>%s</td></tr>" % (
            i + 1, _tv(x["symbol"]), nm.get(x.get("kind"), _kname(x)), x["slot"][11:], x["entry"], x["sl"], x["risk_pct"], x.get("qty", "-"),
            x["t1"], x["t2"], x["t3"], x["vx"], html.escape(x.get("note", "")[:110]))
        for i, x in enumerate(items))
    chips = " ".join("<a href='?date=%s' style='color:#8ab4f8'>%s</a>" % (d, d) for d in days[-10:])
    lb = {}
    for x in a.get(show, []):
        if x.get("status") == "LATE":
            k = (x["symbol"], x.get("kind"))
            if k not in lb or float(x.get("vx") or 0) > float(lb[k].get("vx") or 0):
                lb[k] = x
    litems = sorted(lb.values(), key=lambda x: -float(x.get("vx") or 0))
    lrows = "".join(
        "<tr><td>%d</td><td><b>%s</b></td><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s%%</td><td>%s</td><td>%s / %s / %s</td><td>%sx</td></tr>" % (
            i + 1, _tv(x["symbol"]), nm.get(x.get("kind"), _kname(x)), x["slot"][11:], x["entry"], x["sl"], x["risk_pct"], x.get("qty", "-"),
            x["t1"], x["t2"], x["t3"], x["vx"]) for i, x in enumerate(litems))
    ltbl = ("<h3>Missed signals of the day (no live alert; price near the entry, T1 / SL not touched)</h3><div class=tw><table><tr><th>#</th><th>Stock</th><th>Signal</th><th>Candle</th><th>BUY ABOVE (entry)</th><th>SL</th><th>Risk</th>"
            "<th>Qty (risk Rs 2000)</th><th>T1 / T2 / T3</th><th>Volume x</th></tr>" + lrows + "</table></div>") if lrows else "<h3>Missed signals of the day</h3><p>None.</p>"
    d0, cinfo = carry_load("9999-99-99")
    crows = "".join("<tr><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td></tr>" % (i + 1, _tv(c["symbol"]), c["strong_time"], c["valid_candles"], c["close"])
                    for i, c in enumerate((cinfo or {}).get("items", [])))
    ctbl = ("<h3>Carried-over STRONG BUY list (from %s)</h3><p style='color:#9fb0c0'>No entry / SL yet: the stock becomes a COMBO BUY only when a 5x volume spurt comes inside its valid window. Watch these in the morning.</p>"
            "<div class=tw><table><tr><th>#</th><th>Stock</th><th>Strong Buy candle</th><th>Valid for this many candles</th><th>Close</th></tr>" % d0 + crows + "</table></div>") if crows else "<h3>Carried-over STRONG BUY list</h3><p>None stored.</p>"
    tbl = ("<h3>Confirmed signals</h3><div class=tw><table><tr><th>#</th><th>Stock</th><th>Signal</th><th>Candle</th><th>BUY ABOVE (entry)</th><th>SL</th><th>Risk</th><th>Qty (risk Rs 2000)</th>"
           "<th>T1 / T2 / T3</th><th>Volume x</th><th>Note</th></tr>" + rows + "</table></div>") if rows else "<h3>Confirmed signals</h3><p>No confirmed signal on this day.</p>"
    tbl = tbl + ltbl + ctbl
    if _raw:
        return show, tbl, items, litems, ctbl
    return ("<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>Plan of confirmed signals</title>%s</head><body>"
            "<h2>PLAN &mdash; CONFIRMED SIGNALS of %s</h2><p style='color:#9fb0c0'>Confirmed signals (held at the candle close: FIRST VOLUME CANDLE, EARLY COMBO BUY, EARLY STRONG BUY), then the missed signals of the day and the carried-over STRONG BUY list. FADED and still-forming signals are not listed. "
            "Strongest first (highest volume multiple). Plan for the NEXT trading day: place a stop-entry BUY above the entry price. "
            "<b>This page places no order.</b> Now %s IST. <a href='/combo_early' target='_blank' rel='noopener'>Today's signals</a> &middot; <a href='/combo_missed' target='_blank' rel='noopener'>Missed signals</a></p>"
            "<div style='border:1px solid #243040;border-radius:8px;padding:8px 12px;margin:8px 0;color:#cfd8e6'><b>Rules for the day:</b> no order before 09:20 (the first candle must close) &middot; "
            "if the price touches the SL before it breaks the entry, drop the stock &middot; if the breaking candle closes more than 0.25 R above the entry (R = entry - SL) it has already run, do not chase &middot; "
            "nothing broke by 14:30 = cancel &middot; pick the top of the list first and take only as many stocks as you can follow.</div>"
            "<p>Days: %s</p>%s</body></html>") % (_CSS, show, _now().strftime("%H:%M:%S"), chips or "-", tbl)


PLAN_SNAP = os.path.join(sw.RESULTS_DIR, "combo_plan_frozen.json")
PLAN_FREEZE_AT = (16, 15)              # v39: every trading day from this time the plan of the day is FROZEN (stored) and shown unchanged until the next freeze


def _plan_snap_read():
    try:
        with open(PLAN_SNAP) as f:
            j = json.load(f)
        return j if isinstance(j, dict) else {}
    except Exception:
        return {}


def plan_freeze(now=None, force=False):
    """v42: stores the rows of the day's plan (confirmed + missed signals, without the ones that already reached T1 / SL) after the close, so the list does NOT change next morning. Nothing goes to the order
    watcher by itself: Khagen ticks the stocks he wants on /combo_plan and saves (plan_save). Weekdays after PLAN_FREEZE_AT and the carry scan; once per day (force = by hand)."""
    now = now or _now()
    day = now.strftime("%Y-%m-%d")
    if not force:
        if now.weekday() >= 5 or (now.hour, now.minute) < PLAN_FREEZE_AT or _plan_snap_read().get("day") == day:
            return False
        if _carry["running"] and (now.hour, now.minute) < (16, 45):
            return False
    show, tbl, its, lits, ctbl = combo_plan_html(day, _raw=True)
    drop, dtxt = set(), []
    for x in its:                                                # v41: a confirmed signal whose price has ALREADY reached T1 or touched the SL later the same day is left out (same test as the missed list)
        try:
            d = _cfetch(x["sid"]) if x.get("sid") else None
            if d is not None and _late_done(d, x["slot"], float(x["entry"]), float(x["sl"])):
                drop.add((x["symbol"], x.get("kind")))
                dtxt.append(x["symbol"])
        except Exception:
            log.exception("plan T1/SL check failed for %s", x.get("symbol"))
    if drop:
        show, tbl, its, lits, ctbl = combo_plan_html(day, _raw=True, _drop=drop)
    rows = []
    for sec, lst in (("C", its), ("M", lits)):
        for x in lst:
            rows.append({"sec": sec, "sym": x["symbol"], "sid": str(x.get("sid") or ""), "kind": _kname(x), "slot": x["slot"][11:], "entry": x["entry"], "sl": x["sl"], "vx": x["vx"],
                         "status": x.get("status"), "note": (x.get("note") or "")[:90]})
    tmp = PLAN_SNAP + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"day": day, "made": now.strftime("%d %b %H:%M"), "show": show, "rows": rows, "ctbl": ctbl, "dropped": dtxt}, f)
    os.replace(tmp, PLAN_SNAP)
    return True


def plan_save(form, now=None):
    """v42: the ticked rows of /combo_plan (entry / SL / quantity as typed) become the plan of the ORDER WATCHER (plan_page) for the next trading day. Returns (message, ok)."""
    import re
    import plan_page as pp
    now = now or _now()
    known = {r["sym"]: r for r in _plan_snap_read().get("rows", [])}
    day = pp.plan_day(now)
    cur = pp.load()
    if cur.get("day") == day and any(i.get("status", "WAITING") != "WAITING" for i in cur.get("items", [])):
        return "NOT saved: the order watcher for %s has already started." % day, False
    uni = {}
    try:
        uni = {a: b for a, b in pp.sw._universe()}
    except Exception:
        pass
    items, errs = [], []
    for k in sorted({int(m.group(1)) for kk in form for m in [re.fullmatch(r"sym_(\d+)", kk)] if m}):
        if not form.get("tick_%d" % k):
            continue
        sym = (form.get("sym_%d" % k) or "").strip().upper()
        r = known.get(sym)
        if not r:
            errs.append("%s: not in the plan list" % sym)
            continue
        try:
            en, sl = float(str(form.get("en_%d" % k, "")).replace(",", "")), float(str(form.get("sl_%d" % k, "")).replace(",", ""))
        except ValueError:
            errs.append("%s: entry or SL is not a number" % sym)
            continue
        if en <= 0 or sl <= 0 or sl >= en:
            errs.append("%s: for a BUY the SL must be below the entry" % sym)
            continue
        qraw = str(form.get("qty_%d" % k, "")).strip().replace(",", "")
        qty = 0
        if qraw:
            try:
                qty = int(float(qraw))
            except ValueError:
                qty = -1
            if qty < 1 or qty > 100000:
                errs.append("%s: quantity must be a whole number of 1 or more (or empty = risk sizing by the bridge)" % sym)
                continue
        sid = r.get("sid") or uni.get(sym) or ""
        if not sid:
            errs.append("%s: no security id" % sym)
            continue
        if any(i["symbol"] == sym for i in items):
            errs.append("%s: ticked twice" % sym)
            continue
        tg = "/".join((form.get("t%d_%d" % (n, k)) or "").strip() for n in (1, 2, 3))
        items.append({"id": "%s-P%d" % (sym, k), "symbol": sym, "sid": sid, "side": "BUY", "entry": round(en, 2), "sl": round(sl, 2), "qty": qty or None,
                      "note": ("combo_plan %s; targets %s (watcher ignores them)" % (r.get("kind"), tg))[:80], "signals": "BUY %s" % r.get("kind"), "status": "WAITING", "reason": "", "brk": "", "updated": ""})
    if len(items) > pp.MAX_ITEMS:
        errs.append("more than %d stocks ticked - not saved" % pp.MAX_ITEMS)
    if errs:
        return "NOT saved: " + " | ".join(errs), False
    with pp._lock:
        pp._save({"day": day, "items": items, "saved": now.strftime("%Y-%m-%d %H:%M"), "from": "combo_plan"})
    return "Saved for %s: %d stock(s) in the order watcher: %s" % (day, len(items), ", ".join(i["symbol"] for i in items) or "-"), True


_PLAN_CSS = ("<style>input.n{width:84px!important;background:#16202b;color:#e6edf3;border:1px solid #35495e;border-radius:4px;padding:3px 5px;font-size:13px}input.q{width:64px!important}"
             "input[type=checkbox]{width:auto!important;transform:scale(1.5);margin:4px 8px}.sv{background:#1b6e3c;color:#fff;border:0;border-radius:6px;padding:9px 22px;font-size:15px;cursor:pointer;width:auto!important}"
             ".msg{border:1px solid #35495e;border-radius:8px;padding:8px 12px;margin:8px 0}</style>")
_PLAN_JS = ("<script>(function(){function r2(x){return Math.round(x*100)/100}function f(e){var n=e.target.name||'';var m=n.match(/^(en|sl)_(\\d+)$/);if(!m)return;var k=m[2],F=document.forms.pf;"
            "var en=parseFloat(F['en_'+k].value),sl=parseFloat(F['sl_'+k].value);if(!(en>0&&sl>0&&sl<en)){document.getElementById('rk_'+k).textContent='-';return}var R=en-sl;"
            "document.getElementById('rk_'+k).textContent=r2(R/en*100)+'%';for(var i=1;i<4;i++)F['t'+i+'_'+k].value=r2(en+i*R)}"
            "document.addEventListener('input',f)})()</script>")


def plan_frozen_html(msg=""):
    """v42: the frozen list as a FORM: tick the stocks, change entry / SL / targets / quantity, Save -> only the ticked ones go to the order watcher. None when nothing is stored yet."""
    try:
        plan_freeze()
    except Exception:
        log.exception("plan_freeze failed")
    j = _plan_snap_read()
    if j.get("day") and "rows" not in j:                       # a list stored by v39-v41 (no rows): make it again in the new form
        try:
            plan_freeze(force=True)
        except Exception:
            log.exception("plan refreeze failed")
        j = _plan_snap_read()
    if "rows" not in j:
        return None
    try:                                                       # v40 loaded ALL stocks into the watcher by itself: that automatic list is cleared (only the ticked stocks may go)
        import plan_page as pp0
        c0 = pp0.load()
        if c0.get("auto") and all(i.get("status", "WAITING") == "WAITING" for i in c0.get("items", [])):
            with pp0._lock:
                pp0._save({"day": c0.get("day", ""), "items": [], "saved": _now().strftime("%Y-%m-%d %H:%M"), "from": "cleared"})
    except Exception:
        log.exception("clearing the automatic list failed")
    sv, saved_txt = {}, "nothing saved yet - tick the stocks you want and press Save"
    try:
        import plan_page as pp
        cur = pp.load()
        if cur.get("day") == pp.plan_day(_now()):
            sv = {i["symbol"]: i for i in cur.get("items", [])}
            if sv:
                saved_txt = "saved for %s: %s" % (cur["day"], ", ".join(sv))
    except Exception:
        log.exception("plan load failed")
    rows = j["rows"]

    def block(sec, title):
        rs = [(i, r) for i, r in enumerate(rows) if r["sec"] == sec]
        if not rs:
            return "<h3>%s</h3><p>None.</p>" % title
        body = ""
        for i, r in rs:
            o = sv.get(r["sym"])
            en = o["entry"] if o else r["entry"]
            sl = o["sl"] if o else r["sl"]
            qt = (o.get("qty") or "") if o else ""
            R = float(en) - float(sl)
            t = [round(float(en) + n * R, 2) for n in (1, 2, 3)]
            body += ("<tr><td><input type=checkbox name='tick_%d' %s></td><td>%d</td><td><input type=hidden name='sym_%d' value='%s'><b>%s</b></td><td>%s</td><td>%s</td>"
                     "<td><input class=n type=text name='en_%d' value='%s' inputmode=decimal></td><td><input class=n type=text name='sl_%d' value='%s' inputmode=decimal></td><td id='rk_%d'>%s%%</td>"
                     "<td><input class='n q' type=text name='qty_%d' value='%s' placeholder=auto inputmode=numeric></td><td>%s</td><td>%sx</td></tr>") % (
                i, "checked" if o else "", i + 1, i, html.escape(r["sym"]), _tv(r["sym"]), html.escape(r["kind"]), r["slot"], i, en, i, sl, i,
                round(R / float(en) * 100, 2) if float(en) else "-", i, qt,
                "".join("<input class=n type=text name='t%d_%d' value='%s'> " % (n + 1, i, t[n]) for n in range(3)), r["vx"])
        return ("<h3>%s</h3><div class=tw><table><tr><th>Tick</th><th>#</th><th></th><th>Stock</th><th>Signal</th><th>Candle</th><th>BUY ABOVE (entry)</th><th>SL</th><th>Risk</th>"
                "<th>Qty (empty = risk sizing)</th><th>T1 / T2 / T3</th><th>Volume x</th></tr>%s</table></div>") % (title, body)
    return ("<html><head><meta name='viewport' content='width=device-width,initial-scale=1'><title>Plan</title>%s%s</head><body>"
            "<h2>PLAN &mdash; %s (signals of %s)</h2><p style='color:#9fb0c0'>The list is made once after the close and does not change. <b>Tick the stocks you want, change entry / SL / targets if needed and press Save</b>: only the ticked stocks go to the "
            "order watcher (next trading day; it follows them on closed 5-minute candles and sends the order only when the entry breaks). The watcher uses entry, SL and quantity; the targets are for your reference (the bridge has its own exit). "
            "Left out because T1 or SL was already reached today: %s. Now %s IST. <a href='/combo_plan?live=1'>Live view</a> &middot; <a href='/combo_plan?refreeze=1'>Make the list again now</a> &middot; "
            "<a href='/plan/today' target='_blank' rel='noopener'>Watcher results (/plan/today)</a> &middot; <a href='/combo_early' target='_blank' rel='noopener'>Today's signals</a></p>"
            "<div class=msg><b>Order watcher:</b> %s</div>%s"
            "<form name=pf method=post action='/combo_plan/save'>%s%s<p><button class=sv type=submit>Save the ticked stocks</button></p></form>"
            "<div style='border:1px solid #243040;border-radius:8px;padding:8px 12px;margin:8px 0;color:#cfd8e6'><b>Rules the watcher applies:</b> no order before 09:20 (the first candle must close) &middot; "
            "SL touched before the entry broke = dropped &middot; a break candle closing more than 0.25 R above the entry = already run, skipped &middot; weak close (rejection) = skipped &middot; nothing broke by 14:30 = expired. "
            "The bridge takes the order only with its own rules and its scanner-auto switch ON.</div>%s%s</body></html>") % (
        _CSS, _PLAN_CSS, j.get("made"), j.get("show"), html.escape(", ".join(j.get("dropped") or []) or "none"), _now().strftime("%H:%M:%S"), html.escape(saved_txt),
        ("<div class=msg style='border-color:#7be08a'>%s</div>" % html.escape(msg)) if msg else "", block("C", "Confirmed signals"), block("M", "Missed signals of the day (no live alert; price near the entry, T1 / SL not touched)"),
        j.get("ctbl") or "", _PLAN_JS)


def _plan_ok(x):
    return x.get("status") == "CONFIRMED" or (x.get("status") == "SIGNAL" and x.get("kind") == "FIRSTVOL")


ONLY_THREE_AUTO = True                 # v50: True = the old ALL IN ONE PRO scanner auto-trade (scanner_trade.py: SWEEP, OB MITIGATION, VS SELL, VS BUY, SPURT BUY, SPURT SELL) sends NOTHING to the bridge; the FIRST VOLUME / COMBO forward (this file) and the planned orders (plan page) are not touched


def _only_three_auto():
    """v50: switch the old scanner auto-trade off by replacing its two send entry points with do-nothing versions (the signals stay on the pages and alerts). Never raises."""
    if not ONLY_THREE_AUTO:
        return
    try:
        import scanner_trade as _st

        def _off(row, *a, **k):
            try:
                if isinstance(row, dict):
                    row["fwd"] = "auto-trade off (only STRONG BUY / COMBO BUY / FIRST VOLUME trade)"
            except Exception:
                pass
        _st.schedule = _off
        _st.schedule_trigger = _off
        log.info("scanner auto-trade of the old signals is OFF (only strong buy / combo buy / first volume trade)")
    except Exception:
        log.exception("could not switch the old scanner auto-trade off")


def register(app, admin_check=None):
    """Adds /early_follow and /early_follow.csv and starts the watcher (called from daily_scan.register, like the plan page)."""
    global _started
    import re
    from flask import request, Response
    _only_three_auto()                  # v50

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

    def _cpage():
        try:
            d = request.args.get("date", "")
            return combo_html(d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else None)
        except Exception:
            log.exception("/combo_early failed")
            return "<p>Early combo page failed - see the logs.</p>", 500

    def _ccsv():
        return Response(combo_csv(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=combo_early_all_days_%s.csv" % _now().strftime("%d-%m-%Y")})

    def _plan():
        try:
            d = request.args.get("date", "")
            if request.args.get("refreeze"):
                plan_freeze(force=True)
            if not d and not request.args.get("live"):
                h = plan_frozen_html(request.args.get("msg", ""))
                if h:
                    return h
            return combo_plan_html(d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else None)
        except Exception:
            log.exception("/combo_plan failed")
            return "<p>Plan page failed - see the logs.</p>", 500

    def _plansave():
        try:
            from urllib.parse import quote
            from flask import redirect
            m, _ok = plan_save(request.form)
            return redirect("/combo_plan?msg=" + quote(m))
        except Exception:
            log.exception("/combo_plan/save failed")
            return "<p>Saving the plan failed - see the logs.</p>", 500

    def _mpage():
        try:
            d = request.args.get("date", "")
            return combo_html(d if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else None, late=True)
        except Exception:
            log.exception("/combo_missed failed")
            return "<p>Missed signals page failed - see the logs.</p>", 500

    def _mcsv():
        return Response(combo_csv(late=True), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=combo_missed_all_days_%s.csv" % _now().strftime("%d-%m-%Y")})

    def _carrycsv():
        t = carry_csv()
        if t is None:
            return "No carried-over list stored yet.", 404
        return Response(t, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=combo_carry_%s.csv" % _now().strftime("%d-%m-%Y")})

    def _topcsv():
        t = top_traded_csv()
        if t is None:
            return "The most-traded list is built by the scan after 15:45 - not ready yet.", 404
        return Response(t, mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=top_traded_%s.csv" % _now().strftime("%d-%m-%Y")})

    def _toptxt():
        try:
            pt = int(request.args.get("part", "0"))
        except Exception:
            pt = 0
        t = top_traded_txt(pt)
        if t is None:
            return "The most-traded list is built by the scan after 15:45 - not ready yet.", 404
        return Response(t, mimetype="text/plain", headers={"Content-Disposition": "attachment; filename=top_traded_tradingview%s_%s.txt" % (("_part" + str(pt)) if pt else "", _now().strftime("%d-%m-%Y"))})

    def _crun():
        if not _carry["running"]:
            threading.Thread(target=carry_scan, daemon=True, name="combo-carry").start()
        return "<meta http-equiv='refresh' content='2;url=/combo_carry'><p>STRONG BUY scan started (or already running). Going back to the page...</p>"

    def _ccarry():
        try:
            return combo_carry_html()
        except Exception:
            log.exception("/combo_carry failed")
            return "<p>Carried-over list failed - see the logs.</p>", 500

    def _relay():
        try:
            import hmac
            j = request.get_json(force=True, silent=True) or {}
            if not hmac.compare_digest(str(j.get("key", "")), RELAY_KEY):
                return "no", 403
            relay_alert(j.get("source"), j.get("title"), j.get("body"), j.get("prio") or "high")
            return "ok", 200
        except Exception:
            log.exception("/alert_relay failed")
            return "error", 500

    def _wpage():
        try:
            return wp_page_html()
        except Exception:
            log.exception("/alerts_phone failed")
            return "<p>Phone alert page failed - see the logs.</p>", 500

    def _wpsw():
        return Response(_WP_SW, mimetype="application/javascript", headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})

    def _wpsub():
        try:
            return ("ok", 200) if _wp_add(request.get_json(force=True, silent=True)) else ("bad subscription", 400)
        except Exception:
            log.exception("/alerts_phone_sub failed")
            return "error", 500

    def _wptest():
        if not _wp_subs():
            return "No phone is registered yet - tap Allow alerts first."
        before = _wp["ok"]
        _wp_send("TEST - own phone alert", "If you see this on your phone, the scanner's own alerts work.")
        if _wp["err"]:
            return "Not sent: " + _wp["err"]
        return "Test sent to %d phone(s): %d delivered to the push service, %d failed so far." % (len(_wp_subs()), _wp["ok"] - before, _wp["fail"])

    app.add_url_rule("/alerts_phone", "alerts_phone_page", _wpage, methods=["GET"])
    app.add_url_rule("/alerts_phone_sw.js", "alerts_phone_sw", _wpsw, methods=["GET"])
    app.add_url_rule("/alert_relay", "alert_relay", _relay, methods=["POST"])
    app.add_url_rule("/alerts_phone_sub", "alerts_phone_sub", _wpsub, methods=["POST"])
    app.add_url_rule("/alerts_phone_test", "alerts_phone_test", _wptest, methods=["POST"])
    app.add_url_rule("/combo_carry", "combo_carry_page", _ccarry, methods=["GET"])
    app.add_url_rule("/combo_early", "combo_early_page", _cpage, methods=["GET"])
    app.add_url_rule("/combo_early.csv", "combo_early_csv", _ccsv, methods=["GET"])
    app.add_url_rule("/combo_plan", "combo_plan_page", _plan, methods=["GET"])
    app.add_url_rule("/combo_plan/save", "combo_plan_save", _plansave, methods=["POST"])
    app.add_url_rule("/combo_missed", "combo_missed_page", _mpage, methods=["GET"])
    app.add_url_rule("/combo_carry.csv", "combo_carry_csv", _carrycsv, methods=["GET"])
    app.add_url_rule("/top_traded.csv", "top_traded_csv", _topcsv, methods=["GET"])
    app.add_url_rule("/top_traded.txt", "top_traded_txt", _toptxt, methods=["GET"])
    app.add_url_rule("/combo_missed.csv", "combo_missed_csv", _mcsv, methods=["GET"])
    app.add_url_rule("/combo_carry_run", "combo_carry_run", _crun, methods=["GET"])
    app.add_url_rule("/early_follow", "early_follow_page", _page, methods=["GET"])
    app.add_url_rule("/early_follow.csv", "early_follow_csv", _csv, methods=["GET"])
    if ON and not _started:
        _started = True
        threading.Thread(target=_loop, daemon=True, name="early-follow").start()
