# VERSION: 25 Dec 2026 (v8) = v7 + the volume spurt backtest has a switch too.
# (older) 25 Dec 2026 (v7) = v6 + ON / OFF switches for the scans (scan_switch.py, page /scan_switches). Nothing else changed.
# VERSION: 18 Dec 2026 (v6) = v5 + new page 'Spurts Retracement Daily' /spurts_retrace_daily and download /spurts_retrace_daily.csv (stocks of the STRONG table of /spurt_daily waiting to cross the high of their spurt day). Nothing else changed.
# VERSION: 17 Dec 2026 (v5) = v4.1 + ORB WATCH page /orb_watch (and orb_watch.csv, a tile on the home page) + every stock that comes to the Alerts page (Scanner tab) is watched for its 15-minute opening-range break (a 5-minute candle CLOSING above the range high or below the range low); the alert 'ORB 15-min BREAK UP/DOWN - SYMBOL' is written to the same Alerts page (see orb_watch.py). Nothing else changed.
# VERSION: 16 Dec 2026 (v4.1) = v3 + new download /spurt10_daily.csv (and its link is added to the saved /spurt10 page at once) (one Spurt10 csv per day, see spurt10_live.py v2.7). Nothing else changed.
# VERSION: 16 Dec 2026 (v3) = v2 + the 11 loops that were switched OFF on 2 Dec to save memory are ON again by default (Render now has 1 CPU / 2 GB): gainers, volspurt, spurtpb, sma200, confluence studies, spurt_daily (with its same-day touch watch), oizones, orb, invest, spz, gap_open. MCX and CRYPTO stay off (they moved to the F&O scanner on 14 Nov, not for memory). A Render setting NAME=false still switches any one of them off again. Their PHONE ALERTS stay off (see spurt_daily.py, invest_live.py, spz_live.py, gap_open.py): the pages and CSVs fill as usual. Nothing else changed.
# VERSION: 12 Dec 2026 (v2) - scanner token renewal started from here (dhan_token_renew.py) + admin page /admin/token_renew, nothing else changed.
# CHANGED 2 Dec 2026 (memory): these loops now start OFF by default - gainers, volspurt, spurtpb, sma200, confluence studies, spurt_daily, oizones, orb, invest, spz, gap_open (not used). Switch one back on with its env var = true.
"""
ALL IN ONE PRO Live Scanner - standalone Flask app, separate repo/service
from dhan-bridge entirely (shares no code or imports with it - see
scrip_master.py's header for why). Two background scans run in this process:

  INTRADAY (10m/1H/4H) - every 10 minutes during NSE market hours, on a FIXED
      schedule (the next scan is due 10 minutes after the previous one STARTED,
      not after it finished; if a scan overruns, the next one starts right
      away - scans never overlap). Page: /scanner
  SWING (1D/1W/1M)     - once a day after the close (16:00 IST), plus one seed
      scan if no swing results exist yet (fresh deploy). Page: /swing

By default this process does NOT place orders: it only reads market data and
reports signals. The ONLY exception is the optional Section A bot
(section_a_bot.py), which is OFF unless BOT_ENABLED=true, logs only (paper
mode) unless BOT_LIVE=true, and sends orders only via your dhan-bridge webhook.
"""

import os
import time
import logging
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask, send_file, request, redirect, Response, jsonify


def _link_results_to_disk(disks=("/var/data", "/data")):
    """If a Render persistent disk is attached (mount path /var/data), the whole results folder - spurt history, SELL tracker,
    news list, depth snapshot, scanner results, every CSV - lives on the disk, so an update no longer wipes it. Every module keeps
    using its normal <app folder>/results path: that path becomes a link to the disk folder. No disk -> nothing changes."""
    try:
        import shutil
        disk = next((d for d in disks if os.path.isdir(d) and os.access(d, os.W_OK)), None)
        if not disk:
            return
        here = os.path.dirname(os.path.abspath(__file__))
        link = os.path.join(here, "results")
        target = os.path.join(disk, "results")
        os.makedirs(target, exist_ok=True)
        if os.path.islink(link):
            if os.path.realpath(link) == os.path.realpath(target):
                return
            os.remove(link)
        elif os.path.isdir(link):
            for name in os.listdir(link):
                dst = os.path.join(target, name)
                if not os.path.exists(dst):
                    shutil.move(os.path.join(link, name), dst)
            shutil.rmtree(link, ignore_errors=True)
        elif os.path.exists(link):
            os.remove(link)
        os.symlink(target, link)
        print(f"RESULTS_ON_DISK {link} -> {target}", flush=True)
    except Exception as e:
        print(f"RESULTS_ON_DISK_FAILED {e}", flush=True)


_link_results_to_disk()

app = Flask(__name__)
import auth_gate
auth_gate.install(app)
auth_gate.add_alerts_page(app)
auth_gate.add_theme(app)
auth_gate.add_backgrounds(app)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("all-in-one-pro-live")

IST = ZoneInfo("Asia/Kolkata")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")

def _sw(key):
    """25 Dec 2026: False when this scan is switched off on /scan_switches (scan_switch.py). Any problem = the scan runs as before."""
    try:
        import scan_switch
        return scan_switch.on(key)
    except Exception:
        return True


AUTORUN = os.environ.get("LIVE_SCANNER_AUTORUN", "true").strip().lower() == "true"
POLL_INTERVAL_SECONDS = int(os.environ.get("LIVE_SCANNER_INTERVAL_SECONDS", "600") or "600")  # 10 min
SWING_AUTORUN = os.environ.get("SWING_SCANNER_AUTORUN", "true").strip().lower() == "true"
MARKET_OPEN = (9, 15)
MARKET_CLOSE = (15, 30)
SWING_RUN_AFTER = (16, 0)          # IST - after the daily candle is final
SWING_RETRY_COOLDOWN_SECONDS = 1800  # don't hammer Dhan if a swing run fails


def _within_market_hours(now_ist: datetime) -> bool:
    if now_ist.weekday() >= 5:  # Sat/Sun
        return False
    open_t = now_ist.replace(hour=MARKET_OPEN[0], minute=MARKET_OPEN[1], second=0, microsecond=0)
    close_t = now_ist.replace(hour=MARKET_CLOSE[0], minute=MARKET_CLOSE[1], second=0, microsecond=0)
    return open_t <= now_ist <= close_t


def _intraday_loop():
    log.info(f"Intraday scanner autorun started - every {POLL_INTERVAL_SECONDS}s (fixed schedule) during "
             f"{MARKET_OPEN[0]:02d}:{MARKET_OPEN[1]:02d}-{MARKET_CLOSE[0]:02d}:{MARKET_CLOSE[1]:02d} IST, Mon-Fri.")
    while True:
        try:
            if _within_market_hours(datetime.now(IST)) and _sw("scanner"):
                t0 = time.monotonic()
                try:
                    import live_scanner
                    log.info("Running intraday scan...")
                    _sig_a, _sig_b = live_scanner.run_scan("intraday")
                    log.info("Intraday scan complete.")
                    # Section A auto-trade bot (does nothing unless BOT_ENABLED=true; paper mode unless BOT_LIVE=true).
                    # Isolated: any failure here is swallowed and never affects the scan.
                    try:
                        import section_a_bot
                        section_a_bot.run(_sig_a)
                    except Exception as e:
                        log.error(f"Section A bot error: {e}")
                    # ADDED: link the Section A OB_BUY / OB_SELL signals with volume-spurt stocks (read-only, spurt_link.py)
                    try:
                        import spurt_link
                        spurt_link.process(datetime.now(IST))
                    except Exception as e:
                        log.error(f"Spurt link error: {e}")
                except Exception as e:
                    log.error(f"Error during intraday scan: {e}")
                # fixed-rate: next scan is due POLL_INTERVAL after this one STARTED
                time.sleep(max(5.0, POLL_INTERVAL_SECONDS - (time.monotonic() - t0)))
            else:
                time.sleep(60)  # outside hours: check the clock every minute so 9:15 starts on time
        except Exception as e:
            log.error(f"Error in intraday scanner loop: {e}")
            time.sleep(60)


def _swing_results_path() -> str:
    return os.path.join(RESULTS_DIR, "latest_swing.json")


def _swing_due(now_ist: datetime) -> bool:
    """True if there are no swing results yet (seed), or it's a weekday past
    16:00 IST and the last swing results were written before today."""
    path = _swing_results_path()
    if not os.path.exists(path):
        return True
    if now_ist.weekday() >= 5:
        return False
    after_t = now_ist.replace(hour=SWING_RUN_AFTER[0], minute=SWING_RUN_AFTER[1], second=0, microsecond=0)
    if now_ist < after_t:
        return False
    last_run_date = datetime.fromtimestamp(os.path.getmtime(path), IST).date()
    return last_run_date < now_ist.date()


def _swing_loop():
    log.info(f"Swing scanner autorun started - once a day after {SWING_RUN_AFTER[0]:02d}:{SWING_RUN_AFTER[1]:02d} IST "
             f"(Mon-Fri), plus one seed run if no swing results exist yet.")
    last_attempt = 0.0
    while True:
        try:
            if _sw("swing") and _swing_due(datetime.now(IST)) and (time.monotonic() - last_attempt) >= SWING_RETRY_COOLDOWN_SECONDS:
                last_attempt = time.monotonic()
                try:
                    import live_scanner
                    log.info("Running swing scan...")
                    live_scanner.run_scan("swing")
                    log.info("Swing scan complete.")
                except Exception as e:
                    log.error(f"Error during swing scan: {e}")
            time.sleep(300)
        except Exception as e:
            log.error(f"Error in swing scanner loop: {e}")
            time.sleep(300)


GAINERS_AUTORUN = os.environ.get("GAINERS_STUDY_AUTORUN", "true").strip().lower() == "true"
GAINERS_RUN_AFTER = (16, 30)       # IST - after the intraday/swing scans have had their turn
GAINERS_RETRY_COOLDOWN_SECONDS = 1800


def _gainers_results_path() -> str:
    return os.path.join(RESULTS_DIR, "gainers.json")


def _gainers_due(now_ist: datetime) -> bool:
    """Seed run when there are no results (fresh deploy) - but never during
    market hours, so it cannot steal request budget from the 10-minute
    intraday cycle - and once a day on weekdays after 16:30 IST."""
    path = _gainers_results_path()
    if not os.path.exists(path):
        return not _within_market_hours(now_ist)
    if now_ist.weekday() >= 5:
        return False
    after_t = now_ist.replace(hour=GAINERS_RUN_AFTER[0], minute=GAINERS_RUN_AFTER[1], second=0, microsecond=0)
    if now_ist < after_t:
        return False
    return datetime.fromtimestamp(os.path.getmtime(path), IST).date() < now_ist.date()


def _gainers_loop():
    log.info(f"Gainers study autorun started - once a day after {GAINERS_RUN_AFTER[0]:02d}:{GAINERS_RUN_AFTER[1]:02d} IST "
             f"(Mon-Fri), plus one seed run if no results exist yet (outside market hours).")
    last_attempt = 0.0
    while True:
        try:
            if _sw("gainers") and _gainers_due(datetime.now(IST)) and (time.monotonic() - last_attempt) >= GAINERS_RETRY_COOLDOWN_SECONDS:
                last_attempt = time.monotonic()
                try:
                    import gainers_study
                    log.info("Running gainers study...")
                    gainers_study.run_study()
                    log.info("Gainers study complete.")
                except Exception as e:
                    log.error(f"Error during gainers study: {e}")
            time.sleep(300)
        except Exception as e:
            log.error(f"Error in gainers loop: {e}")
            time.sleep(300)


VOLSPURT_AUTORUN = os.environ.get("VOLSPURT_STUDY_AUTORUN", "true").strip().lower() == "true"
VOLSPURT_RUN_AFTER = (17, 30)      # IST - after the gainers study (16:30) has finished
VOLSPURT_RETRY_COOLDOWN_SECONDS = 1800


def _volspurt_results_path() -> str:
    return os.path.join(RESULTS_DIR, "volspurt.json")


def _volspurt_due(now_ist: datetime) -> bool:
    """Seed run when there are no results, outside market hours, and only once
    the gainers study has produced its file (so the two never run together).
    Afterwards once a day on weekdays after 17:30 IST."""
    path = _volspurt_results_path()
    if not os.path.exists(path):
        return (not _within_market_hours(now_ist)) and os.path.exists(_gainers_results_path())
    if now_ist.weekday() >= 5:
        return False
    after_t = now_ist.replace(hour=VOLSPURT_RUN_AFTER[0], minute=VOLSPURT_RUN_AFTER[1], second=0, microsecond=0)
    if now_ist < after_t:
        return False
    return datetime.fromtimestamp(os.path.getmtime(path), IST).date() < now_ist.date()


def _volspurt_loop():
    log.info(f"Volume-spurt backtest autorun started - once a day after {VOLSPURT_RUN_AFTER[0]:02d}:{VOLSPURT_RUN_AFTER[1]:02d} IST "
             f"(Mon-Fri), plus one seed run if no results exist yet (outside market hours, after the gainers study).")
    last_attempt = 0.0
    while True:
        try:
            if _sw("volspurt") and _volspurt_due(datetime.now(IST)) and (time.monotonic() - last_attempt) >= VOLSPURT_RETRY_COOLDOWN_SECONDS:
                last_attempt = time.monotonic()
                try:
                    import volume_spurt_study
                    log.info("Running volume-spurt backtest...")
                    volume_spurt_study.run_study()
                    log.info("Volume-spurt backtest complete.")
                except Exception as e:
                    log.error(f"Error during volume-spurt backtest: {e}")
            time.sleep(300)
        except Exception as e:
            log.error(f"Error in volume-spurt loop: {e}")
            time.sleep(300)


SPURTPB_AUTORUN = os.environ.get("SPURTPB_STUDY_AUTORUN", "true").strip().lower() == "true"
SPURTPB_RUN_AFTER = (18, 30)       # IST - after the volume-spurt backtest (17:30) has finished
SPURTPB_RETRY_COOLDOWN_SECONDS = 1800


def _spurtpb_results_path() -> str:
    return os.path.join(RESULTS_DIR, "spurtpb.json")


def _spurtpb_due(now_ist: datetime) -> bool:
    """Seed run when there are no results, outside market hours, and only once the
    volume-spurt backtest has produced its file (so the studies never run together).
    Afterwards once a day on weekdays after 18:30 IST."""
    path = _spurtpb_results_path()
    if not os.path.exists(path):
        return (not _within_market_hours(now_ist)) and os.path.exists(_volspurt_results_path())
    if now_ist.weekday() >= 5:
        return False
    after_t = now_ist.replace(hour=SPURTPB_RUN_AFTER[0], minute=SPURTPB_RUN_AFTER[1], second=0, microsecond=0)
    if now_ist < after_t:
        return False
    return datetime.fromtimestamp(os.path.getmtime(path), IST).date() < now_ist.date()


def _spurtpb_loop():
    log.info(f"Spurt-pullback backtest autorun started - once a day after {SPURTPB_RUN_AFTER[0]:02d}:{SPURTPB_RUN_AFTER[1]:02d} IST "
             f"(Mon-Fri), plus one seed run if no results exist yet (outside market hours, after the volume-spurt backtest).")
    last_attempt = 0.0
    while True:
        try:
            if _sw("spurtpb") and _spurtpb_due(datetime.now(IST)) and (time.monotonic() - last_attempt) >= SPURTPB_RETRY_COOLDOWN_SECONDS:
                last_attempt = time.monotonic()
                try:
                    import spurt_pullback_study
                    log.info("Running spurt-pullback backtest...")
                    spurt_pullback_study.run_study()
                    log.info("Spurt-pullback backtest complete.")
                except Exception as e:
                    log.error(f"Error during spurt-pullback backtest: {e}")
            time.sleep(300)
        except Exception as e:
            log.error(f"Error in spurt-pullback loop: {e}")
            time.sleep(300)


SMA200_AUTORUN = os.environ.get("SMA200_STUDY_AUTORUN", "true").strip().lower() == "true"
SMA200_RUN_AFTER = (19, 30)        # IST - after the other research studies (16:30 / 17:30 / 18:30) have finished
SMA200_RETRY_COOLDOWN_SECONDS = 1800


def _sma200_results_path() -> str:
    return os.path.join(RESULTS_DIR, "sma200.json")


def _sma200_due(now_ist: datetime) -> bool:
    """Seed run when there are no results, outside market hours, and only once the spurt-pullback
    study has produced its file (so the studies never run together). Afterwards once a day on
    weekdays after 19:30 IST."""
    path = _sma200_results_path()
    if not os.path.exists(path):
        return (not _within_market_hours(now_ist)) and os.path.exists(_spurtpb_results_path())
    if now_ist.weekday() >= 5:
        return False
    after_t = now_ist.replace(hour=SMA200_RUN_AFTER[0], minute=SMA200_RUN_AFTER[1], second=0, microsecond=0)
    if now_ist < after_t:
        return False
    return datetime.fromtimestamp(os.path.getmtime(path), IST).date() < now_ist.date()


def _sma200_loop():
    log.info(f"SMA200 study autorun started - once a day after {SMA200_RUN_AFTER[0]:02d}:{SMA200_RUN_AFTER[1]:02d} IST "
             f"(Mon-Fri), plus one seed run if no results exist yet (outside market hours, after the spurt-pullback study).")
    last_attempt = 0.0
    while True:
        try:
            if _sw("sma200") and _sma200_due(datetime.now(IST)) and (time.monotonic() - last_attempt) >= SMA200_RETRY_COOLDOWN_SECONDS:
                last_attempt = time.monotonic()
                try:
                    import sma200_study
                    log.info("Running SMA200 study...")
                    sma200_study.run_study()
                    log.info("SMA200 study complete.")
                except Exception as e:
                    log.error(f"Error during SMA200 study: {e}")
            time.sleep(300)
        except Exception as e:
            log.error(f"Error in SMA200 loop: {e}")
            time.sleep(300)


CONFLUENCE_AUTORUN = os.environ.get("CONFLUENCE_STUDY_AUTORUN", "true").strip().lower() == "true"
CONFLUENCE_RUN_AFTER = (20, 30)    # IST - after the SMA200 study (19:30)
CONFLUENCE_RETRY_COOLDOWN_SECONDS = 1800


def _confluence_results_path() -> str:
    return os.path.join(RESULTS_DIR, "confluence.json")


def _confluence_due(now_ist: datetime) -> bool:
    """Seed run when there are no results, outside market hours, and only once the SMA200 study has produced its file.
    Afterwards once a day on weekdays after 20:30 IST."""
    path = _confluence_results_path()
    if not os.path.exists(path):
        return (not _within_market_hours(now_ist)) and os.path.exists(_sma200_results_path())
    if now_ist.weekday() >= 5:
        return False
    after_t = now_ist.replace(hour=CONFLUENCE_RUN_AFTER[0], minute=CONFLUENCE_RUN_AFTER[1], second=0, microsecond=0)
    if now_ist < after_t:
        return False
    return datetime.fromtimestamp(os.path.getmtime(path), IST).date() < now_ist.date()


def _confluence_loop():
    log.info(f"Confluence study autorun started - once a day after {CONFLUENCE_RUN_AFTER[0]:02d}:{CONFLUENCE_RUN_AFTER[1]:02d} IST "
             f"(Mon-Fri), plus one seed run if no results exist yet (outside market hours, after the SMA200 study).")
    last_attempt = 0.0
    while True:
        try:
            if _sw("best") and _confluence_due(datetime.now(IST)) and (time.monotonic() - last_attempt) >= CONFLUENCE_RETRY_COOLDOWN_SECONDS:
                last_attempt = time.monotonic()
                try:
                    import confluence_study
                    log.info("Running confluence study...")
                    confluence_study.run_study()
                    log.info("Confluence study complete.")
                except Exception as e:
                    log.error(f"Error during confluence study: {e}")
            time.sleep(300)
        except Exception as e:
            log.error(f"Error in confluence loop: {e}")
            time.sleep(300)


SPURT10_AUTORUN = os.environ.get("SPURT10_AUTORUN", "true").strip().lower() == "true"

SPURT_DAILY_AUTORUN = os.environ.get("SPURT_DAILY_AUTORUN", "true").strip().lower() == "true"


def _spurt_daily_loop():
    try:
        import spurt_daily
        spurt_daily.loop()
    except Exception as e:
        log.error(f"Spurt daily loop could not start: {e}")


def _gap_open_loop():
    try:
        import gap_open
        gap_open.loop()
    except Exception as e:
        log.error(f"Gap-at-open loop could not start: {e}")


def _swing_page_loop():
    try:
        import swing_page
        swing_page.loop()
    except Exception as e:
        log.error(f"Swing signals loop could not start: {e}")


try:                                                     # ADDED 19 Nov: swing BUY signals page /swing_signals (30m + 60m, top 300 liquid stocks)
    import swing_page as _swing_page
    _swing_page.register(app, auth_gate._admin)
except Exception as _e:
    log.error(f"Swing signals page could not start: {_e}")


def _spurt10_loop():
    try:
        import spurt10_live
        spurt10_live.loop()
    except Exception as e:
        log.error(f"Spurt10 loop could not start: {e}")


# Load these once here, in order, before any background thread starts: when several threads import them for the first time together,
# Python can hand one of them a half-loaded module ("partially initialized module 'invest_live'") and the /invest page fails.
try:
    import spurt10_live  # noqa: F401
    import invest_live  # noqa: F401
except Exception as _e:
    log.error(f"Start-up import of spurt10_live / invest_live failed: {_e}")
try:                                                     # 25 Dec 2026: ON / OFF switches for the scans (page /scan_switches)
    import scan_switch
    scan_switch.apply()
    scan_switch.install(app)
except Exception as _e:
    log.error(f"Scan switches could not start (all scans run as before): {_e}")

OIZONES_AUTORUN = os.environ.get("OIZONES_AUTORUN", "true").strip().lower() == "true"


def _oizones_loop():
    try:
        import oi_zones_live
        oi_zones_live.loop()
    except Exception as e:
        log.error(f"OI zones loop could not start: {e}")


if OIZONES_AUTORUN:
    threading.Thread(target=_oizones_loop, daemon=True, name="oizones-autorun").start()

ORB_AUTORUN = os.environ.get("ORB_AUTORUN", "true").strip().lower() == "true"


def _orb_loop():
    try:
        import orb_live
        orb_live.loop()
    except Exception as e:
        log.error(f"ORB loop could not start: {e}")


if ORB_AUTORUN:
    threading.Thread(target=_orb_loop, daemon=True, name="orb-autorun").start()

ORB_WATCH_AUTORUN = os.environ.get("ORB_WATCH_AUTORUN", "true").strip().lower() == "true"


def _orb_watch_loop():
    try:
        import orb_watch
        orb_watch.loop()
    except Exception as e:
        log.error(f"ORB watch loop could not start: {e}")


if ORB_WATCH_AUTORUN:       # v5 (17 Dec 2026): every stock on the Alerts page is watched for its 15-min ORB break; the alert goes to the same page
    threading.Thread(target=_orb_watch_loop, daemon=True, name="orb-watch").start()

if SPURT10_AUTORUN:
    threading.Thread(target=_spurt10_loop, daemon=True, name="spurt10-autorun").start()
    if os.environ.get("GAP_OPEN_AUTORUN", "true").strip().lower() == "true":
        threading.Thread(target=_gap_open_loop, daemon=True, name="gap-open").start()
    threading.Thread(target=_swing_page_loop, daemon=True, name="swing-page").start()

if SPURT_DAILY_AUTORUN:
    threading.Thread(target=_spurt_daily_loop, daemon=True, name="spurt-daily-autorun").start()

INVEST_AUTORUN = os.environ.get("INVEST_AUTORUN", "true").strip().lower() == "true"


def _invest_loop():
    try:
        import invest_live
        invest_live.loop()
    except Exception as e:
        log.error(f"Investing scan loop could not start: {e}")


if INVEST_AUTORUN:
    threading.Thread(target=_invest_loop, daemon=True, name="invest-autorun").start()

MCX_AUTORUN = os.environ.get("MCX_AUTORUN", "false").strip().lower() == "true"   # 14 Nov: MCX / crypto no longer run in the stock scanner (they are on the F&O scanner / switched off) - set MCX_AUTORUN=true to bring it back


def _mcx_loop():
    """MCX commodity volume spurt + OI zones (read-only)."""
    try:
        import mcx_live
        mcx_live.loop()
    except Exception as e:
        log.error(f"MCX loop could not start: {e}")


if MCX_AUTORUN:
    threading.Thread(target=_mcx_loop, daemon=True, name="mcx-autorun").start()

CRYPTO_AUTORUN = os.environ.get("CRYPTO_AUTORUN", "false").strip().lower() == "true"   # 14 Nov: MCX / crypto no longer run in the stock scanner (they are on the F&O scanner / switched off) - set CRYPTO_AUTORUN=true to bring it back


def _crypto_loop():
    """Crypto (Delta) volume spurt + OI zones + signals (read-only, 24x7)."""
    try:
        import crypto_live
        crypto_live.loop()
    except Exception as e:
        log.error(f"Crypto loop could not start: {e}")


if CRYPTO_AUTORUN:
    threading.Thread(target=_crypto_loop, daemon=True, name="crypto-autorun").start()

SPZ_AUTORUN = os.environ.get("SPZ_AUTORUN", "true").strip().lower() == "true"


def _spz_loop():
    """Spurt-at-OI-zone reversal tracker (PAPER trades + phone alerts only; never sends an order)."""
    try:
        import spz_live
        spz_live.loop()
    except Exception as e:
        log.error(f"SPZ loop could not start: {e}")


if SPZ_AUTORUN:
    threading.Thread(target=_spz_loop, daemon=True, name="spz-autorun").start()

if AUTORUN:
    threading.Thread(target=_intraday_loop, daemon=True, name="intraday-autorun").start()
if SWING_AUTORUN:
    threading.Thread(target=_swing_loop, daemon=True, name="swing-autorun").start()
if GAINERS_AUTORUN:
    threading.Thread(target=_gainers_loop, daemon=True, name="gainers-autorun").start()
if VOLSPURT_AUTORUN:
    threading.Thread(target=_volspurt_loop, daemon=True, name="volspurt-autorun").start()
if SPURTPB_AUTORUN:
    threading.Thread(target=_spurtpb_loop, daemon=True, name="spurtpb-autorun").start()
if SMA200_AUTORUN:
    threading.Thread(target=_sma200_loop, daemon=True, name="sma200-autorun").start()
if CONFLUENCE_AUTORUN:
    threading.Thread(target=_confluence_loop, daemon=True, name="confluence-autorun").start()


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok"}, 200


def _serve_html(filename: str):
    path = os.path.join(RESULTS_DIR, filename)
    if not os.path.exists(path):
        return "No scan has run yet.", 404
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def _serve_csv(filename: str, download_name: str):
    path = os.path.join(RESULTS_DIR, filename)
    if not os.path.exists(path):
        return "No scan has run yet.", 404
    return send_file(path, mimetype="text/csv", as_attachment=True, download_name=download_name)


@app.route("/botlog", methods=["GET"])
def botlog():
    import section_a_bot
    return section_a_bot.log_html()


@app.route("/botpnl", methods=["GET"])
def botpnl():
    import section_a_bot
    return section_a_bot.pnl_html()


@app.route("/botpnl.csv", methods=["GET"])
def botpnl_csv():
    import section_a_bot
    return section_a_bot.pnl_csv(), 200, {"Content-Type": "text/csv",
                                         "Content-Disposition": "attachment; filename=bot_paper_pnl.csv"}


@app.route("/botlog.csv", methods=["GET"])
def botlog_csv():
    import section_a_bot
    return section_a_bot.log_csv(), 200, {"Content-Type": "text/csv",
                                         "Content-Disposition": "attachment; filename=bot_log.csv"}


@app.route("/scanner", methods=["GET"])
def scanner_results():
    try:
        return _scanner_page()
    except Exception:
        log.exception("/scanner page failed")
        return "Scanner page error - see the Render log line '/scanner page failed'.", 200


def _scanner_page():
    page = _serve_html("latest.html")
    no_scan = not isinstance(page, str)
    if no_scan:          # no scan saved yet (e.g. right after a redeploy / outside market hours): still show the extra tables
        page = ('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                '<meta http-equiv="refresh" content="60"><title>Scanner</title><style>body{background:#0e1117;color:#e6e6e6;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:0;padding:24px}table{border-collapse:collapse;width:100%;font-size:13px;margin-bottom:32px}th,td{padding:8px 10px;text-align:left;border-bottom:1px solid #262b36}th{background:#161b22;color:#9aa0a6;font-weight:600}tr:hover{background:#161b22}a{color:#58a6ff}</style></head><body>'
                '<h2>Scanner</h2><p>No intraday scan has run yet today - Section A / B / RSI Flush tables fill in at the next market-hours scan.</p>'
                '</body></html>')
    extra = ""
    # Page order (Khagen 2026-10-25): 0 volume spurt (top-30, watch list, OB signals on spurt stocks), 1 opening range,
    # 2 signals vs OI zones, 3 OI zones, then 4 Section A, 5 RSI Flush, 6 Section B. (/spurt10 still has its own page too.)
    try:
        import spurt10_live as _sp10
        _spurt_on = bool(_sp10.AUTORUN)
    except Exception:
        _spurt_on = False
    for flag, mod in ((_spurt_on, "spurt10_live"), (ORB_AUTORUN, "orb_live"), (OIZONES_AUTORUN, "oi_zones_live")):
        if not flag:
            continue
        try:
            m = __import__(mod)
            extra += m.section_html() or ""
        except Exception as e:
            log.exception(f"{mod} section on /scanner failed: {e}")
    if extra:
        if "<h1>" in page:            # put the extra tables above Section A (first heading of the scanner page)
            page = page.replace("<h1>", extra + "<h1>", 1)
        else:
            page = page.replace("</body>", extra + "</body>", 1) if "</body>" in page else page + extra
    return page if (not no_scan or extra) else (page, 200)


@app.route("/scanner/signals.csv", methods=["GET"])
def scanner_signals_csv():
    return _serve_csv("latest_signals.csv", "all_in_one_pro_intraday_signals.csv")


@app.route("/scanner/signals_b.csv", methods=["GET"])
def scanner_signals_b_csv():
    return _serve_csv("latest_signals_b.csv", "all_in_one_pro_intraday_signals_section_b.csv")


@app.route("/scanner/rsi_flush.csv", methods=["GET"])
def scanner_rsi_flush_csv():
    return _serve_csv("latest_rsi_flush.csv", "all_in_one_pro_intraday_rsi_flush.csv")


@app.route("/spurt10", methods=["GET"])
def spurt10_page():
    # v4.1: /spurt10 is a saved page (written by the last scan), so the "today's CSV" link is added here when the saved page does not have it yet
    r = _serve_html("spurt10.html")
    try:
        if isinstance(r, str) and "/spurt10_daily.csv" not in r:
            a = '<a href="/spurt10_history.csv">history CSV</a>'
            if a in r:
                r = r.replace(a, a + ' &middot; <a href="/spurt10_daily.csv">today\'s CSV</a>', 1)
    except Exception:
        pass
    return r


@app.route("/spurt_daily_follow", methods=["GET"])
def spurt_daily_follow_page():
    try:
        import spurt_daily_follow
        return spurt_daily_follow.page_html()
    except Exception:
        log.exception("/spurt_daily_follow failed")
        return "<p>Follow-up page failed - see the logs.</p>", 500


@app.route("/spurt_daily_follow.csv", methods=["GET"])
def spurt_daily_follow_csv():
    return _serve_csv("spurt_daily_follow.csv", "daily_spurt_follow_30d.csv")


@app.route("/spurts_retrace_daily", methods=["GET"])           # ADDED 18 Dec 2026: stocks of the STRONG table of /spurt_daily that have not yet crossed the high of their spurt day
def spurts_retrace_daily_page():
    try:
        import spurts_retrace_daily
        return spurts_retrace_daily.page_html()
    except Exception:
        log.exception("/spurts_retrace_daily failed")
        return "<p>Spurts Retracement Daily page failed - see the logs.</p>", 500


@app.route("/spurts_retrace_daily.csv", methods=["GET"])
def spurts_retrace_daily_csv():
    return _serve_csv("spurts_retrace_daily.csv", "spurts_retrace_daily_" + datetime.now(IST).strftime("%d-%m-%Y") + ".csv")


@app.route("/spurt_daily", methods=["GET"])
def spurt_daily_page():
    try:
        import spurt_daily
        return spurt_daily.page_html()
    except Exception:
        log.exception("/spurt_daily failed")
        return "<p>Daily spurt page failed - see the logs.</p>", 500


@app.route("/spurt_sweep", methods=["GET"])
def spurt_sweep_page():
    try:
        import spurt_link
        return spurt_link.sweep_page_html()
    except Exception:
        log.exception("/spurt_sweep failed")
        return "<p>Sweep signals page failed - see the logs.</p>", 500


@app.route("/spurt_sweep.csv", methods=["GET"])
def spurt_sweep_csv():
    return _serve_csv("spurt_link.csv", "sweep_and_ob_signals_on_spurt_stocks.csv")


@app.route("/spurt_choch.csv", methods=["GET"])
def spurt_choch_csv():
    return _serve_csv("spurt_choch.csv", "choch_on_spurt_stocks.csv")


@app.route("/gap_open.csv", methods=["GET"])
def gap_open_csv():
    return _serve_csv("gap_open.csv", "gap_at_open_history.csv")


@app.route("/spurt_retrace.csv", methods=["GET"])
def spurt_retrace_csv():
    return _serve_csv("spurt_retrace.csv", "choch_pullback_on_spurt_stocks.csv")


@app.route("/spurt_wick.csv", methods=["GET"])
def spurt_wick_csv():
    return _serve_csv("spurt_wick.csv", "long_wick_spurt_candles.csv")


@app.route("/check", methods=["GET"])
def scanner_check_page():
    try:
        import spurt_flush
        try:
            tf = int(request.args.get("tf", "10"))
        except Exception:
            tf = 10
        return spurt_flush.check_html(request.args.get("symbol", ""), tf)
    except Exception:
        log.exception("/check failed")
        return "<p>Check page failed - see the logs.</p>", 500


@app.route("/spurt_red", methods=["GET"])
def spurt_red_page():
    try:
        import spurt_red
        return spurt_red.page_html()
    except Exception:
        log.exception("/spurt_red failed")
        return "<p>Red spurt page failed - see the logs.</p>", 500


@app.route("/spurt_red.csv", methods=["GET"])
def spurt_red_csv():
    return _serve_csv("spurt_red.csv", "red_spurt_candles.csv")


@app.route("/spurt_buy", methods=["GET"])
def spurt_buy_page():
    try:
        import spurt_buy
        return spurt_buy.page_html()
    except Exception:
        log.exception("/spurt_buy failed")
        return "<p>Spurt buy page failed - see the logs.</p>", 500


@app.route("/spurt_buy.csv", methods=["GET"])
def spurt_buy_csv():
    return _serve_csv("spurt_buy.csv", "spurt_buy_setups.csv")


@app.route("/spurt10_all_in_one_pro_signals", methods=["GET"])
def signals_page():
    try:
        import signals_page
        return signals_page.page_html(request.args.get("all") == "1")
    except Exception:
        log.exception("/signals failed")
        return "<p>Signals page failed - see the logs.</p>", 500


@app.route("/spurt10_all_in_one_pro_signals.csv", methods=["GET"])
def signals_csv():
    import re
    from flask import Response
    import signals_page
    day = request.args.get("date", "")
    day = day if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) else None
    name = "all_in_one_pro_signals_%s.csv" % (day or "all_days")
    return Response(signals_page.csv_text(day), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=" + name})


@app.route("/spurt10_all_in_one_pro_signals_daily", methods=["GET"])
def signals_daily_page():
    try:
        import signals_daily
        return signals_daily.page_html()
    except Exception:
        log.exception("/signals_daily failed")
        return "<p>Daily signals page failed - see the logs.</p>", 500


@app.route("/spurt10_all_in_one_pro_signals_daily/run", methods=["GET"])
def signals_daily_run():
    """Admin only: starts a daily-signal scan now (it also works at the weekend, on the newest daily candles)."""
    try:
        if not auth_gate._admin():
            return "Only the admin can start the scan.", 403
        import signals_daily
        started = signals_daily.run_now()
        return redirect("/spurt10_all_in_one_pro_signals_daily")
    except Exception:
        log.exception("/signals_daily/run failed")
        return "Could not start the scan - see the logs.", 500


@app.route("/spurt10_all_in_one_pro_signals_daily.csv", methods=["GET"])
def signals_daily_csv():
    import re
    from flask import Response
    import signals_daily
    day = request.args.get("date", "")
    day = day if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day) else None
    name = "all_in_one_pro_signals_daily_%s.csv" % (day or "all_days")
    return Response(signals_daily.csv_text(day), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=" + name})


@app.route("/signals_in", methods=["POST"])
def signals_in():
    """Receives the signals the Dhan bridge forwards (token-checked). Open to the bridge (no login), but nothing is stored without the token."""
    try:
        import signals_page
        ok, msg = signals_page.receive(request.get_json(silent=True))
        return jsonify({"ok": ok, "msg": msg}), (200 if ok else 403)
    except Exception:
        log.exception("/signals_in failed")
        return jsonify({"ok": False}), 500


@app.route("/spurt_flush", methods=["GET"])
def spurt_flush_page():
    try:
        import spurt_flush
        return spurt_flush.page_html()
    except Exception:
        log.exception("/spurt_flush failed")
        return "<p>RSI Flush on spurt stocks page failed - see the logs.</p>", 500


@app.route("/spurt_flush.csv", methods=["GET"])
def spurt_flush_csv():
    return _serve_csv("spurt_flush.csv", "rsi_flush_on_spurt_stocks.csv")


@app.route("/daily_rej", methods=["GET"])
def daily_rej_page():
    try:
        import daily_rej_all
        return daily_rej_all.page_html()
    except Exception:
        log.exception("/daily_rej failed")
        return "<p>Daily rejection page failed - see the logs.</p>", 500


@app.route("/daily_rej.csv", methods=["GET"])
def daily_rej_csv():
    return _serve_csv("daily_rej.csv", "daily_resistance_rejection_all.csv")


@app.route("/daily_zone", methods=["GET"])
def daily_zone_page():
    try:
        import daily_zone_rej
        return daily_zone_rej.page_html(request.args.get("p", ""))
    except Exception:
        log.exception("/daily_zone failed")
        return "<p>Daily zone page failed - see the logs.</p>", 500


@app.route("/daily_zone.csv", methods=["GET"])
def daily_zone_csv():
    return _serve_csv("daily_zone.csv", "daily_candle_at_daily_zone.csv")


@app.route("/daily_zone/run", methods=["GET"])
def daily_zone_run():
    try:
        import daily_zone_rej
        return daily_zone_rej.start_now() + '<p><a href="/daily_zone">Back to /daily_zone</a> &middot; <a href="/daily_weak">Weak stocks</a></p>'
    except Exception:
        log.exception("/daily_zone/run failed")
        return "<p>Could not start - see the logs.</p>", 500


@app.route("/daily_weak", methods=["GET"])
def daily_weak_page():
    try:
        import daily_zone_rej
        return daily_zone_rej.weak_page_html()
    except Exception:
        log.exception("/daily_weak failed")
        return "<p>Weak stock page failed - see the logs.</p>", 500


@app.route("/daily_weak.csv", methods=["GET"])
def daily_weak_csv():
    return _serve_csv("daily_weak.csv", "daily_weak_stocks.csv")


@app.route("/daily_weak_history.csv", methods=["GET"])        # ADDED 17 Nov: every day's weak list, with what the stock did next (filled in over the next days)
def daily_weak_history_csv():
    return _serve_csv("daily_weak_history.csv", "daily_weak_history_with_results.csv")


@app.route("/daily_strong", methods=["GET"])                  # ADDED 17 Nov: the mirror of /daily_weak = tomorrow's BUY watch-list
def daily_strong_page():
    try:
        import daily_zone_rej
        return daily_zone_rej.strong_page_html()
    except Exception:
        log.exception("/daily_strong failed")
        return "<p>Strong stock page failed - see the logs.</p>", 500


@app.route("/daily_strong.csv", methods=["GET"])
def daily_strong_csv():
    return _serve_csv("daily_strong.csv", "daily_strong_stocks.csv")


@app.route("/daily_strong_history.csv", methods=["GET"])
def daily_strong_history_csv():
    return _serve_csv("daily_strong_history.csv", "daily_strong_history_with_results.csv")


@app.route("/invest", methods=["GET"])
def invest_page():
    try:
        import invest_live
        return invest_live.page_html()
    except Exception:
        log.exception("/invest failed")
        return "<p>Investing page failed - see the logs.</p>", 500


@app.route("/invest.csv", methods=["GET"])
def invest_csv():
    return _serve_csv("invest.csv", "investing_scan.csv")


@app.route("/invest_history.csv", methods=["GET"])
def invest_history_csv():
    return _serve_csv("invest_history.csv", "investing_scan_history.csv")


@app.route("/spurt10_early.csv", methods=["GET"])
def spurt10_early_csv():
    return _serve_csv("spurt10_early.csv", "volume_spurt_early.csv")


@app.route("/spurt_daily.csv", methods=["GET"])
def spurt_daily_csv():
    return _serve_csv("spurt_daily.csv", "volume_spurt_daily.csv")


@app.route("/spurt_daily_touch.csv", methods=["GET"])
def spurt_daily_touch_csv():
    return _serve_csv("spurt_daily_touch.csv", "volume_spurt_daily_touch.csv")


@app.route("/spurt_daily_rejection.csv", methods=["GET"])
def spurt_daily_rejection_csv():
    return _serve_csv("spurt_daily_rejection.csv", "volume_spurt_daily_rejection.csv")


@app.route("/spurt_daily_upper.csv", methods=["GET"])
def spurt_daily_upper_csv():
    import csv, io
    path = os.path.join(RESULTS_DIR, "spurt_daily_rejection.csv")
    if not os.path.exists(path):
        return "No rejection has been logged yet.", 404
    out = io.StringIO()
    w = csv.writer(out)
    with open(path, newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        head = next(rd, [])
        w.writerow(head)
        ix = head.index("upper_part") if "upper_part" in head else -1
        w.writerows(r for r in rd if ix >= 0 and len(r) > ix and r[ix] == "YES")
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=volume_spurt_daily_upper_rejection.csv"})


@app.route("/spurt_daily_history.csv", methods=["GET"])
def spurt_daily_history_csv():
    return _serve_csv("spurt_daily_history.csv", "volume_spurt_daily_history.csv")


@app.route("/news_day.csv", methods=["GET"])
def news_day_csv():
    return _serve_csv("news_day.csv", "spurt_stocks_with_news.csv")


@app.route("/btst_history.csv", methods=["GET"])
def btst_history_csv():
    return _serve_csv("btst_history.csv", "btst_candidates_history.csv")


@app.route("/strong_signals.csv", methods=["GET"])
def strong_signals_csv():
    return _serve_csv("strong_signals_history.csv", "strong_breakout_signals_history.csv")


@app.route("/walls_history.csv", methods=["GET"])
def walls_history_csv():
    return _serve_csv("walls_history.csv", "depth_walls_history.csv")


@app.route("/depth/<sym>", methods=["GET"])
def depth_stock_page(sym):
    try:
        import spurt10_live
        return spurt10_live.stock_depth_html(sym)
    except Exception:
        log.exception("/depth/<sym> failed")
        return "<p>Stock depth page failed - see the logs.</p>", 500


@app.route("/depth", methods=["GET"])
def depth_page():
    try:
        import spurt10_live
        return spurt10_live.depth_html()
    except Exception:
        log.exception("/depth failed")
        return "<p>Bids / Offers page failed - see the logs.</p>", 500


@app.route("/commodity", methods=["GET"])
def commodity_page():
    import mcx_live
    return mcx_live.page_html()


@app.route("/mcx_signals.csv", methods=["GET"])
def mcx_signals_csv():
    return _serve_csv("mcx_signals.csv", "commodity_signals_vs_oi_zones.csv")


@app.route("/mcx_signals_all.csv", methods=["GET"])
def mcx_signals_all_csv():
    return _serve_csv("mcx_signals_all.csv", "commodity_signals_all.csv")


@app.route("/mcx_spurt.csv", methods=["GET"])
def mcx_spurt_csv():
    return _serve_csv("mcx_spurt.csv", "mcx_volume_spurt_15min.csv")


@app.route("/mcx_oizones.csv", methods=["GET"])
def mcx_oizones_csv():
    return _serve_csv("mcx_oizones.csv", "mcx_oi_zones.csv")


@app.route("/crypto", methods=["GET"])
def crypto_page():
    try:
        import crypto_live
        return crypto_live.page_html()
    except Exception as e:
        import traceback
        log.error(f"Crypto route failed: {traceback.format_exc()}")
        return ("<h2>Crypto page error</h2><p>Please send a screenshot of this page.</p><pre>"
                + traceback.format_exc()[-1800:].replace("<", "&lt;") + "</pre>")


@app.route("/crypto_signals.csv", methods=["GET"])
def crypto_signals_csv():
    return _serve_csv("crypto_signals.csv", "crypto_signals_vs_oi_zones.csv")


@app.route("/crypto_signals_all.csv", methods=["GET"])
def crypto_signals_all_csv():
    return _serve_csv("crypto_signals_all.csv", "crypto_signals_all.csv")


@app.route("/crypto_spurt.csv", methods=["GET"])
def crypto_spurt_csv():
    return _serve_csv("crypto_spurt.csv", "crypto_volume_spurt_30min.csv")


@app.route("/crypto_oizones.csv", methods=["GET"])
def crypto_oizones_csv():
    return _serve_csv("crypto_oizones.csv", "crypto_oi_zones.csv")


@app.route("/deals", methods=["GET", "POST"])
def deals_page():
    try:
        import deals_live
        if request.method == "POST":
            ok, msg = deals_live.handle_upload(request.files.getlist("files"), request.form.get("key", ""))
            return deals_live.page_html(msg, ok)
        import html as _h
        msg = request.args.get("msg", "")[:300]
        return deals_live.page_html(_h.escape(msg) if msg else None, request.args.get("ok", "1") == "1")
    except Exception as e:
        import traceback
        log.error(f"Deals page failed: {traceback.format_exc()}")
        return ("<h2>Deals page error</h2><p>Please send a screenshot of this page.</p><pre>"
                + traceback.format_exc()[-1800:].replace("<", "&lt;") + "</pre>")


@app.route("/deals_backtest", methods=["POST"])
def deals_backtest_start():
    try:
        import deals_live
        from urllib.parse import quote
        ok, msg = deals_live.start_backtest()
        return redirect(f"/deals?ok={1 if ok else 0}&msg={quote(msg)}#bt", code=303)
    except Exception as e:
        import traceback
        log.error(f"Deals backtest start failed: {traceback.format_exc()}")
        return "<h2>Deals backtest error</h2><pre>" + traceback.format_exc()[-1800:].replace("<", "&lt;") + "</pre>"


@app.route("/deals_backtest_events.csv", methods=["GET"])
def deals_backtest_events_csv():
    return _serve_csv("deals_backtest_events.csv", "deals_backtest_events.csv")


@app.route("/deals_onesided.csv", methods=["GET"])
def deals_onesided_csv():
    return _serve_csv("deals_onesided.csv", "one_sided_deals_with_outcomes.csv")


@app.route("/deals_history.csv", methods=["GET"])
def deals_history_csv():
    return _serve_csv("deals_history.csv", "deals_history.csv")


@app.route("/spz", methods=["GET"])
def spz_page():
    import spz_live
    return spz_live.page_html()


@app.route("/spz.csv", methods=["GET"])
def spz_csv():
    return _serve_csv("spz.csv", "spurt_at_zone_today.csv")


@app.route("/spz_history.csv", methods=["GET"])
def spz_history_csv():
    return _serve_csv("spz_history.csv", "spurt_at_zone_history.csv")


@app.route("/spurt10.csv", methods=["GET"])
def spurt10_csv():
    return _serve_csv("spurt10.csv", "volume_spurt_10min_top30.csv")


@app.route("/spurt10_history", methods=["GET"])
def spurt10_history_page():
    try:
        import spurt10_live
        try:
            mn = float(request.args.get("min", "0") or 0)
        except ValueError:
            mn = 0.0
        return spurt10_live.history_html(request.args.get("date"), mn, (request.args.get("sym") or "").strip() or None, request.args.get("only"))
    except Exception as e:
        log.exception("/spurt10_history failed")
        return f"History page error: {e}", 200


def _spurt_watchlist_rows(min_mult, day=None):
    """Symbols that had a volume spurt (the 'multiple' column of spurt10_history.csv) of min_mult x or more on one day (default: the latest day in the file).
    -> (day, [(symbol, peak x, first candle)] sorted by peak x, biggest first). Never raises."""
    import csv
    path = os.path.join(RESULTS_DIR, "spurt10_history.csv")
    if not os.path.exists(path):
        return day or "", []
    best, rows = {}, []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except Exception:
        return day or "", []
    if not day and rows:
        day = max(r.get("date", "") for r in rows)
    for r in rows:
        if r.get("date") != day:
            continue
        try:
            x = float(r.get("multiple") or 0)
        except ValueError:
            continue
        sym = (r.get("symbol") or "").strip()
        if not sym or x < min_mult or (r.get("liq") or "") == "THIN":      # thin / illiquid stocks are left out like everywhere else
            continue
        b = best.get(sym)
        if b is None:
            best[sym] = [x, r.get("candle") or ""]
        elif x > b[0]:
            b[0] = x
    return day or "", sorted(((s_, v[0], v[1]) for s_, v in best.items()), key=lambda t: -t[1])


def _spurt_scan_rows(day=None):
    """All rows of spurt10_history.csv of one day (default: the latest day in the file) -> (day, header, [row dicts]). Never raises."""
    import csv
    path = os.path.join(RESULTS_DIR, "spurt10_history.csv")
    if not os.path.exists(path):
        return day or "", [], []
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            head, rows = list(rd.fieldnames or []), list(rd)
    except Exception:
        return day or "", [], []
    if not day and rows:
        day = max(r.get("date", "") for r in rows)
    return day or "", head, [r for r in rows if r.get("date") == day]


def _scan_filter(rows, candle, min_x, no_thin):
    out = []
    for r in rows:
        if candle and candle != "all" and r.get("candle") != candle:
            continue
        try:
            if float(r.get("multiple") or 0) < min_x:
                continue
        except ValueError:
            continue
        if no_thin and (r.get("liq") or "") == "THIN":
            continue
        out.append(r)
    return out


@app.route("/spurt_scan.csv", methods=["GET"])
def spurt_scan_csv():
    """CSV of ONE scan: ?candle=09:35 (the 10-minute candle of that scan) or ?candle=all for the whole day. Also ?date=YYYY-MM-DD and ?min=<spurt x> (default 0 = everything logged)."""
    import csv, io
    try:
        mn = float(request.args.get("min", "0") or 0)
    except ValueError:
        mn = 0.0
    candle = request.args.get("candle", "all")
    day, head, rows = _spurt_scan_rows(request.args.get("date") or None)
    sel = _scan_filter(rows, candle, mn, False)
    if not sel:
        return "No rows for that scan.", 404
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=head, extrasaction="ignore")
    w.writeheader()
    w.writerows(sel)
    nm = "all_day" if candle == "all" else candle.replace(":", "")
    return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename=spurt_scan_{day}_{nm}.csv"})


@app.route("/spurt_scan.txt", methods=["GET"])
def spurt_scan_txt():
    """TradingView batch watchlist file of ONE scan (?candle=09:35) or the whole day (?candle=all): NSE:SYM,NSE:SYM,... Thin stocks left out. ?min= spurt x (default 10)."""
    try:
        mn = float(request.args.get("min", "10") or 10)
    except ValueError:
        mn = 10.0
    candle = request.args.get("candle", "all")
    day, _h, rows = _spurt_scan_rows(request.args.get("date") or None)
    sel = _scan_filter(rows, candle, mn, True)
    syms = []
    for r in sorted(sel, key=lambda z: -float(z.get("multiple") or 0)):
        if r["symbol"] not in syms:
            syms.append(r["symbol"])
    if not syms:
        return "No stocks in that scan.", 404
    nm = "all_day" if candle == "all" else candle.replace(":", "")
    return Response(",".join("NSE:" + x for x in syms), mimetype="text/plain",
                    headers={"Content-Disposition": f"attachment; filename=spurt_watchlist_{day}_{nm}_min{mn:g}x.txt"})


@app.route("/spurt_scans", methods=["GET"])
def spurt_scans_page():
    """One line per 10-minute scan of the day with its own CSV download and its own TradingView batch watchlist file."""
    import html as _h
    try:
        mn = float(request.args.get("min", "10") or 10)
    except ValueError:
        mn = 10.0
    day, _hd, rows = _spurt_scan_rows(request.args.get("date") or None)
    by = {}
    for r in rows:
        by.setdefault(r.get("candle", ""), []).append(r)
    lines = []
    for c in sorted(by, reverse=True):
        rs = by[c]
        n_all = len(rs)
        n_wl = len({r["symbol"] for r in _scan_filter(rs, c, mn, True)})
        top = max(rs, key=lambda z: float(z.get("multiple") or 0))
        lines.append(f"<tr><td><b>{_h.escape(c)}</b></td><td>{n_all}</td><td>{n_wl}</td><td>{_h.escape(top['symbol'])} {float(top.get('multiple') or 0):.0f}x</td>"
                     f"<td><a href=\"/spurt_scan.csv?candle={c}&date={day}\">CSV</a></td>"
                     f"<td><a href=\"/spurt_scan.txt?candle={c}&date={day}&min={mn:g}\">Watchlist .txt</a></td></tr>")
    body = "".join(lines) or '<tr><td colspan="6">No scan logged yet.</td></tr>'
    return ("<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Spurt scans</title>"
            "<style>body{font-family:Arial,sans-serif;margin:12px}table{border-collapse:collapse}th,td{border:1px solid #ddd;padding:6px 10px;text-align:right}th{background:#222;color:#fff}.m{color:#555;font-size:13px;margin:6px 0 12px}</style></head><body>"
            f"<h2>Volume-spurt scans of {_h.escape(day)}</h2>"
            "<div class=\"m\">One line per 10-minute scan (newest first). <b>CSV</b> = every stock logged in that scan (all columns). <b>Watchlist .txt</b> = the stocks of that scan with a spurt of "
            f"{mn:g}x or more (thin stocks left out) as ONE file you import into a TradingView watchlist in one go: Watchlist menu &gt; Import list. Change the spurt level with <b>?min=20</b>, an earlier day with <b>?date=YYYY-MM-DD</b>.</div>"
            f"<p><a href=\"/spurt_scan.csv?candle=all&date={day}\">Whole day CSV</a> &middot; <a href=\"/spurt_scan.txt?candle=all&date={day}&min={mn:g}\">Whole day watchlist .txt</a> &middot; "
            "<a href=\"/spurt_watchlist\">Day watchlist page</a> &middot; <a href=\"/spurt10\" target=\"_blank\" rel=\"noopener\">live /spurt10</a></p>"
            "<table><tr><th>Scan (candle)</th><th>Stocks logged</th><th>In watchlist</th><th>Biggest spurt</th><th>CSV</th><th>Batch watchlist</th></tr>" + body + "</table></body></html>")


@app.route("/spurt_watchlist.txt", methods=["GET"])
def spurt_watchlist_txt():
    """TradingView watchlist file (Watchlist > Import list): NSE:SYMBOL,NSE:SYMBOL,... of today's volume-spurt stocks. ?min=10 (spurt x), ?date=YYYY-MM-DD."""
    try:
        mn = float(request.args.get("min", "10") or 10)
    except ValueError:
        mn = 10.0
    day, lst = _spurt_watchlist_rows(mn, request.args.get("date") or None)
    if not lst:
        return "No spurt stocks logged yet.", 404
    txt = ",".join("NSE:" + s_ for s_, _x, _t in lst)
    return Response(txt, mimetype="text/plain", headers={"Content-Disposition": f"attachment; filename=spurt_watchlist_{day}_min{mn:g}x.txt"})


@app.route("/spurt_watchlist", methods=["GET"])
def spurt_watchlist_page():
    import html as _h
    try:
        mn = float(request.args.get("min", "10") or 10)
    except ValueError:
        mn = 10.0
    day, lst = _spurt_watchlist_rows(mn, request.args.get("date") or None)
    txt = ",".join("NSE:" + s_ for s_, _x, _t in lst)
    body = "".join(f"<tr><td>{_h.escape(s_)}</td><td>{x:.1f}x</td><td>{_h.escape(t)}</td></tr>" for s_, x, t in lst) or '<tr><td colspan="3">No spurt stocks logged yet.</td></tr>'
    return ("<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Spurt watchlist</title>"
            "<style>body{font-family:Arial,sans-serif;margin:12px}table{border-collapse:collapse}th,td{border:1px solid #ddd;padding:6px 10px;text-align:right}th{background:#222;color:#fff}"
            "textarea{width:100%;max-width:900px;height:110px}.m{color:#555;font-size:13px;margin:6px 0 12px}</style></head><body>"
            f"<h2>Volume-spurt stocks of {_h.escape(day)} &mdash; {len(lst)} stocks with a spurt of {mn:g}x or more</h2>"
            "<div class=\"m\">Only the stocks that had a volume spurt (from the full-day history of the 10-minute scan), biggest spurt first. Use it as a TradingView watchlist and set your own 15-minute alerts on it. "
            "Change the minimum: add <b>?min=20</b> to the address. In TradingView: Watchlist menu &gt; Import list &gt; choose the .txt file below (or paste the text).</div>"
            f"<p><a href=\"/spurt_watchlist.txt?min={mn:g}\" target=\"_blank\" rel=\"noopener\">Download the watchlist file (.txt)</a> &middot; <a href=\"/spurt10\" target=\"_blank\" rel=\"noopener\">live /spurt10</a></p>"
            f"<textarea readonly onclick=\"this.select()\">{_h.escape(txt)}</textarea>"
            "<table><tr><th>Symbol</th><th>Peak spurt</th><th>First seen (candle)</th></tr>" + body + "</table></body></html>")


@app.route("/spurt10_daily.csv", methods=["GET"])
def spurt10_daily_csv():
    # ADDED 16 Dec 2026 (v4): one csv per day, kept adding every cycle; ?date=YYYY-MM-DD for another day (default: the latest day)
    import spurt10_live as _s10
    return _s10.daily_csv_response((request.args.get("date") or "").strip() or None)


@app.route("/spurt10_history.csv", methods=["GET"])
def spurt10_history_csv():
    return _serve_csv("spurt10_history.csv", "volume_spurt_10min_history.csv")


@app.route("/spurt10_track.csv", methods=["GET"])
def spurt10_track_csv():
    return _serve_csv("spurt10_track.csv", "volume_spurt_every_candle_track.csv")


@app.route("/spurt10_roomall.csv", methods=["GET"])
def spurt10_room_csv():
    return _serve_csv("spurt10_room.csv", "spurt10_room_all_followup.csv")


def _room_csv_route(page, side):
    sides = (side,) if isinstance(side, str) else tuple(side)
    """/spurt10_room.csv etc.: the rows of ONE side (BUY / SELL / ZSELL) of spurt10_room.csv."""
    def view():
        import csv, io
        path = os.path.join(RESULTS_DIR, "spurt10_room.csv")
        if not os.path.exists(path):
            return "No alert has been logged yet.", 404
        out = io.StringIO()
        w = csv.writer(out)
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.reader(f)
            w.writerow(next(rd, []))
            w.writerows(r for r in rd if len(r) > 1 and r[1] in sides)
        return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={page}_followup.csv"})
    view.__name__ = "room_csv_" + page
    app.add_url_rule(f"/{page}.csv", view_func=view, methods=["GET"])


for _pg, _sd in (("spurt10_room", "BUY"), ("spurt10_roomdown", "SELL"), ("spurt10_zsell", "ZSELL"), ("spurt10_upper", "UREJ"), ("spurt10_gap", ("GUP", "GDN")), ("spurt10_orb", ("ORBUP", "ORBDN", "ORBIN"))):
    _room_csv_route(_pg, _sd)


@app.route("/spurt10_patterns.csv", methods=["GET"])
def spurt10_patterns_csv():
    return _serve_csv("spurt10_patterns.csv", "spurt10_rejection_engulfing_followup.csv")


def _pattern_csv_route(page, pattern):
    """/spurt10_rejres.csv etc.: the rows of ONE pattern from spurt10_patterns.csv, so the download chip shows beside that section on the home page."""
    def view():
        import csv, io
        path = os.path.join(RESULTS_DIR, "spurt10_patterns.csv")
        if not os.path.exists(path):
            return "No pattern alert has been logged yet.", 404
        out = io.StringIO()
        w = csv.writer(out)
        with open(path, newline="", encoding="utf-8") as f:
            rd = csv.reader(f)
            w.writerow(next(rd, []))
            w.writerows(r for r in rd if len(r) > 1 and r[1] == pattern)
        return Response(out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={page}_followup.csv"})
    view.__name__ = "pattern_csv_" + page
    app.add_url_rule(f"/{page}.csv", view_func=view, methods=["GET"])


for _pg, _pn in (("spurt10_rejres", "TOP REJECTION"), ("spurt10_rejsup", "BOTTOM REJECTION"),
                 ("spurt10_engbull", "BULLISH ENGULFING"), ("spurt10_engbear", "BEARISH ENGULFING")):
    _pattern_csv_route(_pg, _pn)


@app.route("/zone_touch.csv", methods=["GET"])
def zone_touch_csv():
    return _serve_csv("zone_touch_followup.csv", "zone_touch_followup.csv")


@app.route("/spurt_sell", methods=["GET"])
def spurt_sell_page():
    try:
        import spurt_sell_live
        return spurt_sell_live.page_html(request.args.get("date"))
    except Exception as e:
        log.exception("/spurt_sell failed")
        return f"Spurt SELL page error: {e}", 200


@app.route("/spurt_paper", methods=["GET"])
def spurt_paper_page():
    try:
        import spurt_paper
        return spurt_paper.page_html()
    except Exception as e:
        log.exception("/spurt_paper failed")
        return f"<p>Paper trading page error: {e}</p>", 500


@app.route("/spurt_paper.csv", methods=["GET"])
def spurt_paper_csv():
    return _serve_csv("paper_trades.csv", "spurt_paper_trades.csv")


@app.route("/spurt_sell.csv", methods=["GET"])
def spurt_sell_csv():
    return _serve_csv("spurt_sell_history.csv", "spurt_sell_signals_history.csv")


@app.route("/mcx_sell", methods=["GET"])
def mcx_sell_page():
    try:
        import spurt_sell_x
        return spurt_sell_x.page_html("mcx", request.args.get("date"))
    except Exception as e:
        log.exception("/mcx_sell failed")
        return f"Commodity Spurt SELL page error: {e}", 200


@app.route("/mcx_sell.csv", methods=["GET"])
def mcx_sell_csv():
    return _serve_csv("mcx_sell_history.csv", "commodity_spurt_sell_signals_history.csv")


@app.route("/crypto_sell", methods=["GET"])
def crypto_sell_page():
    try:
        import spurt_sell_x
        return spurt_sell_x.page_html("crypto", request.args.get("date"))
    except Exception as e:
        log.exception("/crypto_sell failed")
        return f"Crypto Spurt SELL page error: {e}", 200


@app.route("/crypto_sell.csv", methods=["GET"])
def crypto_sell_csv():
    return _serve_csv("crypto_sell_history.csv", "crypto_spurt_sell_signals_history.csv")


@app.route("/oizones.csv", methods=["GET"])
def oizones_csv():
    return _serve_csv("oizones.csv", "oi_zones_near.csv")


@app.route("/oizones_signals.csv", methods=["GET"])
def oizones_signals_csv():
    return _serve_csv("oizones_signals.csv", "signals_vs_oi_zones.csv")


@app.route("/orb.csv", methods=["GET"])
def orb_csv():
    return _serve_csv("orb.csv", "signals_vs_opening_range.csv")


@app.route("/orb_watch.csv", methods=["GET"])
def orb_watch_csv():
    return _serve_csv("orb_watch.csv", "orb_watch_today.csv")


@app.route("/swing", methods=["GET"])
def swing_results():
    return _serve_html("latest_swing.html")


@app.route("/swing/signals.csv", methods=["GET"])
def swing_signals_csv():
    return _serve_csv("latest_swing_signals.csv", "all_in_one_pro_swing_signals.csv")


@app.route("/swing/signals_b.csv", methods=["GET"])
def swing_signals_b_csv():
    return _serve_csv("latest_swing_signals_b.csv", "all_in_one_pro_swing_signals_section_b.csv")


@app.route("/gainers", methods=["GET"])
def gainers_results():
    return _serve_html("gainers.html")


@app.route("/gainers/picks.csv", methods=["GET"])
def gainers_picks_csv():
    return _serve_csv("gainers_picks.csv", "morning_gainers_all_picks.csv")


@app.route("/gainers/latest.csv", methods=["GET"])
def gainers_latest_csv():
    return _serve_csv("gainers_latest.csv", "morning_gainers_latest_day.csv")


@app.route("/gainers/summary.csv", methods=["GET"])
def gainers_summary_csv():
    return _serve_csv("gainers_summary.csv", "morning_gainers_per_stock.csv")


@app.route("/volspurt", methods=["GET"])
def volspurt_results():
    return _serve_html("volspurt.html")


@app.route("/volspurt/grid.csv", methods=["GET"])
def volspurt_grid_csv():
    return _serve_csv("volspurt_grid.csv", "volume_spurt_rules.csv")


@app.route("/volspurt/signals.csv", methods=["GET"])
def volspurt_signals_csv():
    return _serve_csv("volspurt_signals.csv", "volume_spurt_all_signals.csv")


@app.route("/spurtpb", methods=["GET"])
def spurtpb_results():
    return _serve_html("spurtpb.html")


@app.route("/spurtpb/grid.csv", methods=["GET"])
def spurtpb_grid_csv():
    return _serve_csv("spurtpb_grid.csv", "spurt_pullback_rules.csv")


@app.route("/spurtpb/trades.csv", methods=["GET"])
def spurtpb_trades_csv():
    return _serve_csv("spurtpb_trades.csv", "spurt_pullback_all_trades.csv")


@app.route("/sma200now", methods=["GET"])
def sma200_now_results():
    return _serve_html("sma200_now.html")


@app.route("/sma200now.csv", methods=["GET"])
def sma200_now_csv():
    return _serve_csv("sma200_now.csv", "sma200_setups_today.csv")


@app.route("/trendnow", methods=["GET"])
def trend_now_results():
    return _serve_html("trend_now.html")


@app.route("/trendnow.csv", methods=["GET"])
def trend_now_csv():
    return _serve_csv("trend_now.csv", "trendline_setups_today.csv")


@app.route("/bestnow", methods=["GET"])
def best_now_results():
    return _serve_html("best_now.html")


@app.route("/bestnow.csv", methods=["GET"])
def best_now_csv():
    return _serve_csv("best_now.csv", "best_setups_today.csv")


@app.route("/best", methods=["GET"])
def best_results():
    return _serve_html("confluence.html")


@app.route("/best/effects.csv", methods=["GET"])
def best_effects_csv():
    return _serve_csv("confluence_effects.csv", "what_each_clue_is_worth.csv")


@app.route("/best/grid.csv", methods=["GET"])
def best_grid_csv():
    return _serve_csv("confluence_grid.csv", "setup_clue_rules.csv")


@app.route("/best/trades.csv", methods=["GET"])
def best_trades_csv():
    return _serve_csv("confluence_trades.csv", "all_historical_setups_with_clues.csv")


@app.route("/sma200", methods=["GET"])
def sma200_results():
    return _serve_html("sma200.html")


@app.route("/sma200/live.csv", methods=["GET"])
def sma200_live_csv():
    return _serve_csv("sma200_live.csv", "sma200_setups_now.csv")


@app.route("/sma200/grid.csv", methods=["GET"])
def sma200_grid_csv():
    return _serve_csv("sma200_grid.csv", "sma200_rules.csv")


@app.route("/sma200/trades.csv", methods=["GET"])
def sma200_trades_csv():
    return _serve_csv("sma200_trades.csv", "sma200_all_historical_signals.csv")


# ---- /spurt10 split into separate pages (one per section), built from the same saved spurt10.html - nothing is recomputed
_S10_PARTS = [("main", "Top 30 spurt", None), ("early", "Early spurt (forming)", "\x00early"), ("gapopen", "Gap at open (>4%)", "\x00gapopen"), ("ob", "OB signals", "OB mitigation signals on spurt stocks"),
              ("wick", "Rejected at resistance", "Spurt stocks rejected at resistance"), ("rejres", "Clean rejection: resistance", "Clean top rejection at resistance"), ("rejsup", "Clean rejection: support", "Clean bottom rejection at support"), ("engbull", "Bullish engulfing", "Bullish engulfing at support"), ("engbear", "Bearish engulfing", "Bearish engulfing at resistance"), ("strong", "STRONG breakouts", "Strong breakout signals"), ("smalink", "SMA200 on spurt", "SMA200 setups on spurt stocks"), ("room", "Breakout with room (BUY)", "Breakout with room"), ("roomdown", "Breakdown with room (SELL)", "Breakdown with room"), ("zsell", "SELL at 15m+30m zone", "SELL at 15m+30m resistance zone"), ("gap", "Gap up / gap down + spurt", "Gap up with a volume spurt candle"), ("upper", "Rejected at upper zone", "Rejected at the UPPER part of the resistance zone"), ("orb", "Opening range (ORB)", "Opening range breakout UP"), ("watch", "Watch list", "Watch list &mdash;"),
              ("news", "Left out: news", "Spurt stocks with news today"), ("thin", "Illiquid", "Illiquid stocks with a volume spurt")]


def _off_page(path):
    try:
        import scan_switch
        return scan_switch.off_path(path)
    except Exception:
        return False


def _s10_part(key: str):
    path = os.path.join(RESULTS_DIR, "spurt10.html")
    if not os.path.exists(path):
        if key == "gapopen":                                         # ADDED 16 Nov: gap at open list, works before the first 10-min scan of the day
            import gap_open as _go
            return ("<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Gap at open</title>"
                    "<style>body{font-family:Arial,sans-serif;margin:12px}table{border-collapse:collapse}th,td{border:1px solid #ddd;padding:6px 8px;text-align:right}th{background:#222;color:#fff}"
                    ".m{color:#555;font-size:13px;margin:6px 0 12px}</style></head><body>" + _go.html() + "</body></html>")
        if key == "early":                                           # the early page works before the first 10-min scan of the first day
            import spurt10_live as _s10
            return ("<!doctype html><html><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Early spurt</title>"
                    "<style>body{font-family:Arial,sans-serif;margin:12px}table{border-collapse:collapse}th,td{border:1px solid #ddd;padding:6px 8px;text-align:right}th{background:#222;color:#fff}"
                    ".m{color:#555;font-size:13px;margin:6px 0 12px}</style></head><body>" + _s10.early_html() + "</body></html>")
        return "No scan has run yet.", 404
    with open(path, encoding="utf-8", errors="replace") as f:
        html = f.read()
    try:
        b0 = html.index("<body>") + 6
        end = html.rindex("</body>")
        sj = html.rfind("<script>", 0, end)
        head, core, script = html[:b0], html[b0:sj], html[sj:end]
        first = core.find("<h2>")
        banner, core = core[:first], core[first:]
        marks = []
        for k, _lab, needle in _S10_PARTS[1:]:
            i = core.find(needle)
            if i >= 0:
                marks.append((max(core.rfind("<h2", 0, i), core.rfind("<h3", 0, i)), k))
        marks.sort()
        chunks = {"main": core[:marks[0][0]] if marks else core}
        for n, (pos, k) in enumerate(marks):
            chunks[k] = core[pos:(marks[n + 1][0] if n + 1 < len(marks) else len(core))]
        tabs = '<div style="display:flex;flex-wrap:wrap;gap:6px;margin:0 0 12px">' + "".join(
            f'<a href="/spurt10_{k}" style="padding:5px 12px;border:1px solid #222;border-radius:5px;text-decoration:none;'
            + ("background:#222;color:#fff" if k == key else "color:#222;background:#fff") + f'">{lab}</a>' for k, lab, _n in _S10_PARTS if not _off_page("/spurt10_" + k)) + ("" if _off_page("/depth") else
            '<a href="/depth" style="padding:5px 12px;border:1px solid #222;border-radius:5px;text-decoration:none;color:#222;background:#fff">Bids / Offers</a>') + "</div>"
        if key == "early":                                           # ADDED 5 Nov: live page of the early volume spurt check (kept in memory by spurt10_live)
            import spurt10_live as _s10
            body = _s10.early_html()
        elif key == "gapopen":                                       # ADDED 16 Nov
            import gap_open as _go
            body = _go.html()
        else:
            body = chunks.get(key) or '<div class="m">This section is empty right now.</div>'
        return head + banner + tabs + body + script + "</body></html>"
    except Exception as e:
        log.warning(f"spurt10 split failed: {e}")
        return "This section could not be built from the last scan. Open the full /spurt10 page.", 500


def _s10_route(key):
    def view():
        return _s10_part(key)
    view.__name__ = f"spurt10_{key}_page"
    app.add_url_rule(f"/spurt10_{key}", view_func=view, methods=["GET"])


for _k, _l, _n in _S10_PARTS:
    _s10_route(_k)


# ---- table pages for the results that so far had only a CSV download (same data, shown on a page; the CSV chip stays beside it)
_TABLE_PAGES = [
    ("/zone_touch", "zone_touch_followup.csv", "Zone touch follow-up (what happened after support / resistance)"),
    ("/orb", "orb.csv", "Signals vs opening range"),
    ("/orb_watch", "orb_watch.csv", "ORB watch: stocks from the Alerts page vs their 15-min opening range (break alerts go to the Alerts page, phone and Telegram)"),
    ("/oizones", "oizones.csv", "OI zones near price"),
    ("/oizones_signals", "oizones_signals.csv", "Signals vs OI zones"),
    ("/mcx_oizones", "mcx_oizones.csv", "Commodity OI zones"),
    ("/mcx_signals", "mcx_signals.csv", "Commodity signals vs OI zones"),
    ("/mcx_signals_all", "mcx_signals_all.csv", "Commodity signals (all)"),
    ("/mcx_spurt", "mcx_spurt.csv", "Commodity volume spurt"),
    ("/crypto_oizones", "crypto_oizones.csv", "Crypto OI zones"),
    ("/crypto_signals", "crypto_signals.csv", "Crypto signals vs OI zones"),
    ("/crypto_signals_all", "crypto_signals_all.csv", "Crypto signals (all)"),
    ("/crypto_spurt", "crypto_spurt.csv", "Crypto volume spurt"),
]


def _table_page(route, filename, title):
    import csv
    from html import escape as _e

    def view():
        path = os.path.join(RESULTS_DIR, filename)
        if not os.path.exists(path):
            return ("<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>" + _e(title) + "</title>"
                    "<h2>" + _e(title) + "</h2><p>No scan has run yet. It fills when the scanner next runs.</p>"), 404
        try:
            with open(path, encoding="utf-8", errors="replace", newline="") as f:
                rows = list(csv.reader(f))
        except Exception as e:
            return f"Could not read the file: {e}", 500
        if not rows:
            return "<!doctype html><title>" + _e(title) + "</title><h2>" + _e(title) + "</h2><p>The last scan found nothing.</p>"
        head, body = rows[0], rows[1:]
        shown = body[:1500]
        th = "".join(f"<th>{_e(h)}</th>" for h in head)
        tr = "".join("<tr>" + "".join(f"<td>{_e(c)}</td>" for c in r) + "</tr>" for r in shown)
        mt = time.strftime("%d %b %H:%M", time.gmtime(os.path.getmtime(path) + 19800)) + " IST"
        more = f" (first {len(shown)} shown, download the CSV for all)" if len(body) > len(shown) else ""
        css = ("body{font:13px system-ui,Arial,sans-serif;color:#e6e9ef;padding:14px}h2{margin:4px 0}table{border-collapse:collapse;margin-top:8px;background:rgba(24,29,39,.88)}"
               "th,td{border:1px solid #2f3a50;padding:3px 8px;white-space:nowrap}th{position:sticky;top:34px;background:#1d2a44}tr:nth-child(even) td{background:rgba(255,255,255,.04)}"
               "a{color:#7db3ff}.w{overflow:auto;max-width:100%}")
        return (f"<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>{_e(title)}</title><style>{css}</style>"
                f"<h2>{_e(title)}</h2><div>{len(body)} rows &middot; last updated {mt}{more} &middot; <a href='{route}.csv'>download CSV</a></div>"
                f"<div class=w><table><tr>{th}</tr>{tr}</table></div>")
    view.__name__ = "tbl_" + route.strip("/")
    app.add_url_rule(route, view_func=view, methods=["GET"])


for _r, _f, _t in _TABLE_PAGES:
    _table_page(_r, _f, _t)


import indices_strip
indices_strip.install(app)   # NIFTY / BANKNIFTY / ... strip at the top of every page
app.config["AG_LINKS"] = [("F&O scanner", "https://f-o-scanner-42tp.onrender.com"), ("MCX commodities (F&O scanner)", "https://f-o-scanner-42tp.onrender.com/mcx"), ("Commodity signals + CSVs (F&O scanner)", "https://f-o-scanner-42tp.onrender.com/commodity"), ("Crypto + CSVs (F&O scanner)", "https://f-o-scanner-42tp.onrender.com/crypto")]   # button on the home page and in the top bar
app.config["AG_RISK_LINKS"] = [   # admin-only box "Risk management" on the home page
    ("Crypto risk (Delta)", "https://delta-bridge-leq3.onrender.com/risk/khagenindrajeetsujitakabitakartik"),
    ("Dhan risk (stocks / MCX)", "https://dhan-bridge-tv.onrender.com/risk/khagenindrajeetmuktakabitakartiksanjucta"),
]
try:                                                            # ADDED: practice (paper) trading for students at /paper - a failure here never stops the scanner
    import paper_app
    paper_app.install(app)
except Exception as _pe:
    logging.getLogger("paper").warning(f"Practice trading not started: {_pe}")
try:                                                            # ADDED 12 Dec 2026: the scanner renews its own Dhan token every ~12 hours (dhan_token_renew.py; gunicorn.conf.py starts it too - a second start in the same process does nothing)
    import dhan_token_renew
    dhan_token_renew.start()
    dhan_token_renew.install(app)      # admin page /admin/token_renew (status; ?run=1 renews once now)
except Exception as _te:
    logging.getLogger("tokenrenew").warning(f"Token renewal not started: {_te}")
auth_gate.add_menu(app)   # "/" home page that lists every page after login


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)
