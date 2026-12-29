# VERSION: 28 Dec 2026 = also starts circuits.py (new page /circuits) and lists it on the home page. Nothing else changed.
# VERSION: 25 Dec 2026 (b) = also starts event_scanner.py (new page /event_scanner), lists it on the home page, and the Alerts page has a new topic EVENTS. Nothing else changed.
# (older) 25 Dec 2026 = starts ipo_high.py (new page /ipo_high) and lists it on the home page; pages whose scan is switched off on /scan_switches are not shown. Nothing else changed.
# (older) VERSION: 18 Dec 2026 = home page: /spurts_retrace_daily added to the 'Spurt scanners' tile. Nothing else changed.
# -*- coding: utf-8 -*-
# VERSION: auth_gate v+csv18 (14 Dec 2026) = v+csv17 + the dark Alerts page always wins on /alerts: after a restart (14 Dec 11:06 memory restart) the old Alert register page of spurt10_live could register the same address first and show instead. Nothing else changed.
# (older) VERSION: auth_gate v+csv17 (13 Dec 2026) = v+csv16 + starts box_watch.py (BOX WATCH, record only, page /box_watch) and weekly_csv.py (one weekly ZIP of every CSV page, page /weekly_csv) and lists both in the Combo / First volume tile. Nothing else changed.
# (older) VERSION: auth_gate v+csv16 (9 Dec 2026) = v+csv15 + no more dead-end pages in the app: (1) a page that breaks now shows a friendly 'Something went wrong' page with Home and Back buttons plus the page address and the error line (instead of the bare 'Internal Server Error'); (2) a CSV/download link that has no data yet ('No closed paper trade yet.') now opens as a normal page with the top bar (Home) and a Back button. No scan, alert, signal or CSV content changed.
# (older) VERSION: auth_gate v+csv15 (8 Dec 2026) = v+csv14 + starts order_wins.py (new NSE orders with amount, client and fundamentals, page /order_wins) and lists it in the Swing tile. Nothing else changed.
# (older) VERSION: auth_gate v+csv14 (8 Dec 2026) = v+csv13 + lists /fundamentals in the Swing tile. Nothing else changed.
# (older) VERSION: auth_gate v+csv13 (8 Dec 2026) = v+csv12 + starts sma3_cross.py (5-minute candle crossing all 3 SMAs with volume 2x, scanner only, page /sma3_cross) and lists it in the 'Combo / First volume / Carry-over' tile. Nothing else changed.
# (older) VERSION: auth_gate v+csv12 (8 Dec 2026) = v+csv11 + starts swing_combo.py (STRONG BUY / COMBO BUY / FIRST VOLUME CANDLE on 1-hour and daily candles, page /swing_combo), lists it in the 'Daily scan / Swing / Plan' tile, and the Alerts page has a separate tab 'Swing signals' (every alert whose title starts with SWING, all swing alerts moved there from 'Scanner'). Nothing else changed.
# (older) VERSION: auth_gate v+csv11 (8 Dec 2026) = v+csv9 + starts scanner_paper.py (paper trading of every scanner signal inside the scanner, page /scanner_paper) and lists it in the 'Practice trading' tile.
# VERSION: auth_gate v+csv6 (7 Dec 2026) = v+csv5 + the app icon is now the new Pro Scanner logo (radar with candles) instead of the home-page picture. Nothing else changed.
# VERSION: auth_gate v+csv9 (7 Dec 2026) = v+csv8 + inside the installed app every page except the home page shows a small Home button at the top right corner. Nothing else changed.
# VERSION: auth_gate v+csv8 (7 Dec 2026) = v+csv7 + every alert is written to the Alerts page BEFORE it is sent to ntfy (it used to be written after ntfy answered, so the page came later than the phone). The old '[PHONE PUSH REFUSED]' extra line is no longer added; a refusal is only logged. Nothing else changed.
# VERSION: auth_gate v+csv7 (7 Dec 2026) = v+csv6c + the logo now has the name PRO SCANNER written along the bottom of the circle. Nothing else changed.
# VERSION: auth_gate v+csv6c (7 Dec 2026) = v+csv6b + the app manifest is no longer cached by the phone (so a changed icon or name is picked up at once). Nothing else changed.
# VERSION: auth_gate v+csv6b (7 Dec 2026) = v+csv6 with the icon addresses carrying ?v=8 so the phone shows the new logo at once instead of the cached old picture. Nothing else changed.
# VERSION: auth_gate v+csv5 (7 Dec 2026) = v+csv4 + a small 'Install Pro Scanner' banner (Install / close buttons), shown only when Chrome says the app can be installed and hidden for good after Install or close; and inside the installed app every same-site link that used to open a new tab now opens in the app window itself. Nothing else changed.
# VERSION: auth_gate v+csv4 (7 Dec 2026) = v+csv3 + INSTALL AS AN APP (PWA, like SalonNow): the site offers Chrome "Install app" / "Add to Home screen" as "Pro Scanner" with the icon made from the home page picture (bull + bear + chart); opens full screen. Adds /manifest.webmanifest, /sw.js (does nothing but let the app install - no caching, data stays live) and /icon-192.png, /icon-512.png (open to everybody, as the icon is needed before login); the pages get the app tags in their head. No page, login, alert or CSV changed.
# VERSION: auth_gate v+csv3 (6 Dec 2026) = v+csv2 + the main /alerts view no longer stops in the middle of a day: when today has fewer than 100 alerts (quiet morning / weekend) it shows WHOLE earlier days (newest first) until at least 100 alerts. Nothing else changed.
# VERSION: auth_gate v+csv2 (5 Dec 2026) = v+csv with the columns Date, Time, Symbol, Alert type, Message: one row per stock line of an alert (symbol read from the line; an alert with no stock line gets one row with an empty symbol). Nothing else changed.
# VERSION: auth_gate v+csv (5 Dec 2026) = v+combo + CSV download on the /alerts page: /alerts.csv?topic=all|scanner|bridge|fno&date=YYYY-MM-DD (date optional = all 7 days); links on the page for today, the viewed day, all 7 days and each topic. Nothing else changed.
# VERSION: auth_gate v+combo (4 Dec 2026) = v+dot2 + its own home tile "Combo / First volume / Carry-over" (combo_early, combo_carry, combo_carry_run, combo_plan, combo_missed, early_follow, each with its CSV chip). Nothing else changed.
# VERSION: auth_gate v+dot2 (1 Dec 2026) = the original + the page /alerts shows a red dot on its browser-tab icon and a count in the tab title ("(2) Latest alerts") when alerts came in since the tab was last looked at; the tab checks for new alerts every 5 seconds (/alerts?json=1) and reloads itself when it is in front, staying at the same scroll position; each alert is shown as its own block like the ntfy app (icon, time, big title, one line per stock); alerts are kept for 7 days (was about 1 day / 300 alerts) and /alerts?date=YYYY-MM-DD shows one whole day, with day links on the page; the main view shows ALL of today's alerts (at least the latest 100).
"""Login gate for a Flask scanner app. Add to app.py right after `app = Flask(__name__)`:

    import auth_gate
    auth_gate.install(app)

- Every page needs a login except /health (Render's health check), /login, /register, /setup, /logout.
- First run: open /setup once and create the admin account (only works while there are no accounts).
- Colleagues open /register; the account stays "pending" until the admin approves it at /admin/users.
- Accounts and the session key live in /var/data (the Render disk) when it is writable, so uploads/restarts keep everybody logged in.
- Passwords are stored only as salted hashes.
"""
import os
import json
import time
import secrets
import threading
from html import escape

from flask import request, redirect, session, Response
from werkzeug.security import generate_password_hash, check_password_hash

_LOCK = threading.Lock()
_OPEN = ("/health", "/login", "/register", "/setup", "/logout", "/bg/home.jpg", "/bg/page.jpg", "/signals_in", "/alert_relay", "/manifest.webmanifest", "/sw.js", "/icon-192.png", "/icon-512.png")
_FAILS = {}  # ip -> [timestamps] of recent failed logins


def _data_dir():
    d = "/var/data"
    try:
        if os.path.isdir(d) and os.access(d, os.W_OK):
            return d
    except Exception:
        pass
    return os.path.dirname(os.path.abspath(__file__))


USERS_FILE = os.path.join(_data_dir(), "users.json")
KEY_FILE = os.path.join(_data_dir(), "session.key")
TOPIC_FILE = os.path.join(_data_dir(), "alert_topic.txt")
CONTACT_FILE = os.path.join(_data_dir(), "contact_email.txt")


def contact_email():
    try:
        with open(CONTACT_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def _contact_line():
    e = contact_email()
    return (f"<div style='text-align:center;font-size:12px;color:#8d9bb0;margin:10px 0'>Questions? Contact: <a href='mailto:{escape(e)}' style='color:#7db3ff'>{escape(e)}</a></div>") if e else ""


# ---------------------------------------------------------------- alert feed (alerts also shown on the web pages)
FEED_FILE = os.path.join(_data_dir(), "alerts_feed.jsonl")
_FEED_LOCK = threading.Lock()
_FEED_KEEP = 6000           # rows kept at most (1 Dec: was 300 = about one day); about 7 days of alerts
_FEED_DAYS = 7              # alerts older than this many days are dropped when the file is tidied


def _feed_add(title, msg, prio):
    try:
        rec = {"t": time.time(), "title": str(title)[:160], "msg": str(msg)[:1500], "p": str(prio or "default")}
        with _FEED_LOCK:
            with open(FEED_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            try:
                big = os.path.getsize(FEED_FILE) > 4_000_000
            except Exception:
                big = False
            if big:                                          # tidy only now and then: keep the last _FEED_DAYS days and at most _FEED_KEEP rows
                with open(FEED_FILE, "r", encoding="utf-8") as f:
                    rows = [x for x in f.read().splitlines() if x.strip()]
                lim = time.time() - _FEED_DAYS * 86400
                keep = []
                for x in rows:
                    try:
                        if json.loads(x).get("t", 0) >= lim:
                            keep.append(x)
                    except Exception:
                        pass
                keep = keep[-_FEED_KEEP:]
                tmp = FEED_FILE + ".tmp"
                with open(tmp, "w", encoding="utf-8") as f:
                    f.write("\n".join(keep) + "\n")
                os.replace(tmp, FEED_FILE)
    except Exception:
        pass


def _feed_read(n=100):
    """The newest n alerts, newest first. Reads only the end of the file, so it stays fast when the file holds a week of alerts."""
    out = []
    try:
        size = os.path.getsize(FEED_FILE)
        want = n * 1900 + 4096
        with open(FEED_FILE, "rb") as f:
            if size > want:
                f.seek(size - want)
                f.readline()                                  # the first line is cut in the middle: skip it
            data = f.read().decode("utf-8", "replace")
        for ln in data.splitlines()[-n:]:
            try:
                out.append(json.loads(ln))
            except Exception:
                pass
    except Exception:
        pass
    out.reverse()
    return out


def _feed_all():
    """Every stored alert, newest first (for the day view)."""
    out = []
    try:
        with open(FEED_FILE, "r", encoding="utf-8") as f:
            for ln in f.read().splitlines():
                try:
                    out.append(json.loads(ln))
                except Exception:
                    pass
    except Exception:
        pass
    out.reverse()
    return out


def _ist_day(ts):
    return time.strftime("%Y-%m-%d", time.gmtime(float(ts or 0) + 19800))


def _feed_ntfy(url, kw, note):
    h = kw.get("headers") or {}
    d = kw.get("data")
    if isinstance(d, bytes):
        d = d.decode("utf-8", "replace")
    title = h.get("Title", "Alert")
    if note:
        title = "[%s] %s" % (note, title)
    _feed_add(title, d or "", h.get("Priority", "default"))


def _capture_ntfy():
    """Every phone alert the scanners send to ntfy is also written to the feed, so people without the ntfy app can read it on the web page."""
    try:
        import requests
        if getattr(requests.post, "_ag_wrapped", False):
            return
        orig = requests.post

        def post(url, *a, **kw):
            is_ntfy = isinstance(url, str) and url.startswith("https://ntfy.sh/")
            if is_ntfy:
                # 7 Dec 2026: the alert goes to the Alerts page FIRST, before ntfy is even called (ntfy can take seconds or refuse with 429), so the page is never behind the phone
                try:
                    _feed_ntfy(url, kw, "")
                except Exception:
                    pass
            try:
                resp = orig(url, *a, **kw)
            except Exception as e:
                if is_ntfy:
                    try:
                        print("[ntfy] send failed:", e, flush=True)
                    except Exception:
                        pass
                raise
            try:
                if is_ntfy:
                    sc = getattr(resp, "status_code", 999)
                    if sc >= 300:
                        try:
                            print("[ntfy] refused HTTP", sc, (getattr(resp, "text", "") or "")[:200], flush=True)
                        except Exception:
                            pass
            except Exception:
                pass
            return resp
        post._ag_wrapped = True
        requests.post = post
    except Exception:
        pass


def _ist(ts):
    return time.strftime("%d %b %H:%M", time.gmtime(ts + 19800)) + " IST"


def _feed_icon(title):
    t = str(title).lower()
    if "in a row" in t:
        return "\U0001F6A8"                      # siren
    if "strong buy" in t or "first volume" in t or "combo" in t:
        return "\u26A1\U0001F4C8"               # bolt + chart
    if "strong sell" in t:
        return "\U0001F4C9"
    if "spurt" in t:
        return "\U0001F4C8"
    return "\U0001F514"


_TOPICS = (("all", "All alerts"), ("scanner", "Scanner"), ("bridge", "Dhan bridge"), ("fno", "F&O scanner"), ("swing", "Swing signals"), ("event", "Events"))


def _topic(r):
    """Which topic an alert belongs to: alerts relayed from the bridge / F&O scanner carry a [BRIDGE] / [F&O] tag in the title, everything else is the scanner's own."""
    t = str(r.get("title", ""))
    if t.startswith("[BRIDGE]"):
        return "bridge"
    if t.startswith("[F&O]"):
        return "fno"
    if t.startswith("[EVENT]"):
        return "event"
    if t.upper().startswith(("SWING", "[SWING]", "EARLY SWING")):
        return "swing"
    return "scanner"


def _feed_html(rows):
    """Each alert is its own block (like the ntfy phone app): icon, small time, big title, then one line per stock."""
    if not rows:
        return "<div style='color:#8d9bb0;padding:6px 0'>No alert yet. New alerts appear here as soon as the scanner sends them.</div>"
    out = ""
    for r in rows:
        col = {"urgent": "#ef4444", "high": "#f59e0b"}.get(r.get("p"), "#3b82f6")
        lines = ""
        for ln in str(r.get("msg", "")).splitlines():
            if not ln.strip():
                continue
            dim = ln.startswith(("CONSOL BOX breakouts", "The 5-minute", "PREPARE ONLY", "The page /combo_early", "Candle ", "Buy only"))
            lines += (f"<div class=agln style='font-size:{13 if dim else 15}px;line-height:1.45;margin:4px 0;{'color:#9fb0c0;' if dim else ''}overflow-wrap:anywhere'>{escape(ln)}</div>")
        out += (f"<div class=agcard style='display:flex;gap:12px;align-items:flex-start;border:1px solid #2f3a50;border-left:5px solid {col};background:rgba(24,29,39,.92);border-radius:12px;padding:14px 16px;margin:14px 0;box-shadow:0 4px 14px rgba(0,0,0,.4)'>"
                f"<div style='font-size:24px;line-height:1.1;width:44px;flex:none;text-align:center'>{_feed_icon(r.get('title', ''))}</div>"
                f"<div style='flex:1;min-width:0'><div style='font-size:12px;color:#8d9bb0'>{escape(_ist(r.get('t', 0)))}</div>"
                f"<div class=agtt style='font-size:19px;font-weight:700;margin:2px 0 6px'>{escape(r.get('title', ''))}</div>{lines}</div></div>")
    return out


def alert_topic():
    """The ntfy topic used for the scanner's phone alerts: the one the admin saved (kept on the disk), else the NTFY_TOPIC setting."""
    try:
        with open(TOPIC_FILE, "r", encoding="utf-8") as f:
            t = f.read().strip()
            if t:
                return t
    except Exception:
        pass
    return os.environ.get("NTFY_TOPIC", "").strip()


def _set_topic(t):
    with open(TOPIC_FILE, "w", encoding="utf-8") as f:
        f.write(t)
    os.environ["NTFY_TOPIC"] = t      # the scanners read NTFY_TOPIC each time they send, so the new topic is used at once


def _load():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save(users):
    tmp = USERS_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(users, f)
    os.replace(tmp, USERS_FILE)


def _key():
    try:
        with open(KEY_FILE, "r", encoding="utf-8") as f:
            k = f.read().strip()
            if k:
                return k
    except Exception:
        pass
    k = secrets.token_hex(32)
    try:
        with open(KEY_FILE, "w", encoding="utf-8") as f:
            f.write(k)
    except Exception:
        pass
    return k


def _art():
    """Background artwork (all drawn here, nothing downloaded): a faint candlestick chart, and a bull and a bear."""
    import random
    from urllib.parse import quote
    rnd = random.Random(11)
    w, h, n = 1400, 300, 70
    price, items, last = 150.0, [], None
    pts = []
    for i in range(n):
        o = price
        c = o + rnd.uniform(-22, 24) + 1.2
        hi = max(o, c) + rnd.uniform(3, 16)
        lo = min(o, c) - rnd.uniform(3, 16)
        price = max(40, min(250, c))
        pts.append((o, c, hi, lo))
    x0 = w / n
    for i, (o, c, hi, lo) in enumerate(pts):
        col = "#22c55e" if c >= o else "#ef4444"
        cx = i * x0 + x0 / 2
        y = lambda v: h - v
        items.append(f"<line x1='{cx:.1f}' x2='{cx:.1f}' y1='{y(hi):.1f}' y2='{y(lo):.1f}' stroke='{col}' stroke-width='2'/>"
                     f"<rect x='{cx - x0 * .3:.1f}' y='{y(max(o, c)):.1f}' width='{x0 * .6:.1f}' height='{max(3, abs(c - o)):.1f}' fill='{col}'/>")
    line = " ".join(f"{i * x0 + x0 / 2:.1f},{h - (p[0] + p[1]) / 2:.1f}" for i, p in enumerate(pts))
    candles = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' preserveAspectRatio='none' opacity='0.17'>{''.join(items)}"
               f"<polyline points='{line}' fill='none' stroke='#7db3ff' stroke-width='2.5' stroke-linejoin='round'/></svg>")
    bull = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 160 130'>"
            "<path d='M34 40 C6 34 2 10 20 4 C18 18 30 26 46 30 Z' fill='#22c55e'/><path d='M126 40 C154 34 158 10 140 4 C142 18 130 26 114 30 Z' fill='#22c55e'/>"
            "<path d='M40 30 L120 30 L136 52 L128 92 L108 116 L52 116 L32 92 L24 52 Z' fill='#22c55e'/>"
            "<ellipse cx='80' cy='98' rx='34' ry='20' fill='#0b0f16' opacity='.45'/><ellipse cx='68' cy='100' rx='5' ry='7' fill='#0b0f16'/><ellipse cx='92' cy='100' rx='5' ry='7' fill='#0b0f16'/>"
            "<path d='M48 58 L66 64 L64 70 L46 66 Z' fill='#0b0f16'/><path d='M112 58 L94 64 L96 70 L114 66 Z' fill='#0b0f16'/>"
            "<circle cx='58' cy='68' r='3' fill='#0b0f16'/><circle cx='102' cy='68' r='3' fill='#0b0f16'/><circle cx='80' cy='116' r='7' fill='none' stroke='#0b0f16' stroke-width='3' opacity='.5'/></svg>")
    bear = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 160 130'>"
            "<circle cx='38' cy='28' r='20' fill='#ef4444'/><circle cx='122' cy='28' r='20' fill='#ef4444'/><circle cx='38' cy='28' r='9' fill='#0b0f16' opacity='.4'/><circle cx='122' cy='28' r='9' fill='#0b0f16' opacity='.4'/>"
            "<ellipse cx='80' cy='70' rx='56' ry='52' fill='#ef4444'/><ellipse cx='80' cy='88' rx='25' ry='19' fill='#0b0f16' opacity='.4'/>"
            "<ellipse cx='80' cy='80' rx='9' ry='6' fill='#0b0f16'/><path d='M80 86 L80 96 M70 100 Q80 106 90 100' stroke='#0b0f16' stroke-width='3' fill='none' stroke-linecap='round'/>"
            "<circle cx='56' cy='58' r='5' fill='#0b0f16'/><circle cx='104' cy='58' r='5' fill='#0b0f16'/></svg>")
    u = lambda v: "url(\"data:image/svg+xml," + quote(v) + "\")"
    return u(candles), u(bull), u(bear)


_CANDLES, _BULL, _BEAR = _art()
DISCLAIMER = ("Disclaimer: for education and information only. Nothing here is investment advice or a recommendation to buy or sell. "
              "Trading in stocks, futures and options carries a high risk of loss, including all your money. Past results do not guarantee future results. "
              "You alone are responsible for your own decisions.")
# bright amber disclaimer bar with a slow glow pulse, so nobody can miss it (no pulse for people whose device asks for reduced motion)
_FOOT_CSS = ("#ag-foot{position:fixed;left:0;right:0;bottom:0;z-index:99998;padding:7px 14px;"
             "background:linear-gradient(90deg,#f59e0b,#fbbf24,#f59e0b);border-top:2px solid #fde68a;"
             "color:#1a1200;font:700 12.5px/1.4 system-ui,Arial,sans-serif;text-align:center;letter-spacing:.2px;"
             "animation:agpulse 2s ease-in-out infinite}"
             "#ag-foot .ic{font-size:15px;margin-right:4px;vertical-align:-1px}"
             "@keyframes agpulse{0%,100%{box-shadow:0 -2px 10px rgba(245,158,11,.45);filter:brightness(1)}"
             "50%{box-shadow:0 -4px 26px rgba(251,191,36,1);filter:brightness(1.18)}}"
             "@media(prefers-reduced-motion:reduce){#ag-foot{animation:none}}"
             "#ag-foot .sh{display:none}"
             # phones: short disclaimer (the full text would cover a quarter of the screen), top bar scrolls away instead of sticking
             "@media(max-width:640px){#ag-foot .fl{display:none}#ag-foot .sh{display:inline}#ag-foot{font-size:12px;padding:6px 10px}"
             "#ag-bar{position:static!important}}"
             # phones and tablets: the index strip is one line that scrolls sideways, on its own row
             "#ag-idx{flex-wrap:nowrap!important;overflow-x:auto;max-width:100%;scrollbar-width:none;-webkit-overflow-scrolling:touch}"
             "#ag-idx::-webkit-scrollbar{display:none}#ag-idx>span{flex:0 0 auto}"
             "@media(max-width:1000px){#ag-idx{order:3;flex-basis:100%}}")
DISCLAIMER_SHORT = "Education only - not investment advice. Trading can lose all your money. You alone are responsible for your decisions."
_FOOT = f"<div id=ag-foot><span class=ic>&#9888;</span><span class=fl>{DISCLAIMER}</span><span class=sh>{DISCLAIMER_SHORT}</span></div>"
_IDX_BOX = "<span id=ag-idx style='display:none;gap:6px;flex-wrap:wrap;align-items:center'></span>"
_IDX_JS = ("<script>(function(){var b=document.getElementById('ag-idx');if(!b)return;function f(n){return n==null?'-':n.toLocaleString('en-IN',{maximumFractionDigits:2})}"
           "function go(){fetch('/indices.json',{credentials:'same-origin'}).then(function(r){return r.ok?r.json():null}).then(function(d){"
           "if(!d||!d.rows||!d.rows.length)return;var h='';d.rows.forEach(function(x){if(x.price==null)return;var up=x.pct!=null&&x.pct>=0,c=x.pct==null?'#8d9bb0':(up?'#22c55e':'#ef4444');"
           "h+='<span style=\"background:#161c27;border:1px solid #2f3a50;border-radius:12px;padding:1px 8px;font:12px system-ui,Arial,sans-serif;white-space:nowrap;color:#e6e9ef\">'+x.name+' '+f(x.price)+"
           "' <b style=\"color:'+c+'\">'+(x.pct==null?'':(up?'&#9650; +':'&#9660; ')+x.pct.toFixed(2)+'%')+'</b></span>'});"
           "if(h){b.innerHTML=h;b.style.display='inline-flex';b.title='As of '+(d.asof||'')}}).catch(function(){})}go();setInterval(go,30000)})();</script>")
_BG = "linear-gradient(rgba(6,10,18,.55),rgba(6,10,18,.55)),url(/bg/home.jpg) center/cover no-repeat fixed,#0b0f16"
_ART_CSS = ".b,.g,.t{position:relative;z-index:1}"


_CSS = (_ART_CSS + "body{font-family:system-ui,Arial,sans-serif;background:" + _BG + ";background-attachment:fixed;color:#e6e9ef;display:flex;justify-content:center;padding:40px 16px;min-height:100vh;box-sizing:border-box}"
        ".b{background:rgba(24,29,39,.88);border:1px solid #2f3a50;border-radius:14px;padding:26px;width:100%;max-width:360px;box-shadow:0 12px 40px rgba(0,0,0,.45);align-self:flex-start;backdrop-filter:blur(6px)}"
        "h2{margin:0 0 14px}input{width:100%;box-sizing:border-box;padding:10px;margin:6px 0 12px;border-radius:6px;border:1px solid #2f3748;background:#0f1218;color:#e6e9ef}"
        "button{width:100%;padding:10px;border:0;border-radius:6px;background:#3b82f6;color:#fff;font-size:15px;cursor:pointer}"
        "a{color:#7db3ff}.e{color:#ff8a8a;margin-bottom:10px}.m{color:#8fd19e;margin-bottom:10px}small{color:#8b93a5}"
        "table{width:100%;border-collapse:collapse}td,th{padding:6px;border-bottom:1px solid #2a3140;text-align:left;font-size:14px}"
        ".bt{width:auto;padding:4px 10px;font-size:13px;margin-right:4px}")


def _page(title, body, status=200, wide=False):
    st = _CSS + (".b{max-width:%dpx}" % (wide if (wide and wide is not True) else 640) if wide else ".b{margin-top:110px}")
    html = f"<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><meta name=ag-own content=1><title>{escape(title)}</title><style>{st}{_FOOT_CSS}body{{padding-bottom:76px!important}}</style><div class=b>{body}{_contact_line()}</div>{_FOOT}"
    return Response(html, status=status, mimetype="text/html")


def _form(title, action, extra_link="", msg="", err="", button="Continue", fields="", after=""):
    body = f"<h2>{escape(title)}</h2>"
    if err:
        body += f"<div class=e>{escape(err)}</div>"
    if msg:
        body += f"<div class=m>{escape(msg)}</div>"
    body += (f"<form method=post action='{action}'><input name=u placeholder='Username' autocomplete=username required maxlength=40>"
             f"{fields}<input name=p type=password placeholder='Password (min 8 characters)' autocomplete=current-password required maxlength=100>"
             f"{after}<button>{escape(button)}</button></form>{extra_link}")
    return _page(title, body)


def _clean_name(s):
    s = (s or "").strip().lower()
    return s if 3 <= len(s) <= 40 and all(c.isalnum() or c in "._-" for c in s) else ""


def _clean_phone(s):
    d = "".join(c for c in (s or "") if c.isdigit())
    if d.startswith("91") and len(d) == 12:
        d = d[2:]
    return d if len(d) == 10 else ""


def _clean_email(s):
    s = (s or "").strip().lower()
    import re
    return s if len(s) <= 80 and re.fullmatch(r"[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}", s) else ""


_REG_FIELDS = ("<input name=fn placeholder='Your full name' required maxlength=60 autocomplete=name>"
               "<input name=ph placeholder='WhatsApp mobile number (10 digits)' required maxlength=16 inputmode=tel autocomplete=tel>"
               "<input name=em type=email placeholder='Email address' required maxlength=80 autocomplete=email>")
_REG_NOTE = "<p style='font-size:11px;color:#8d9bb0;margin:2px 0 8px'>Please give the mobile number that has <b>WhatsApp</b>: the admin will message you there. Your name, mobile and email are kept only so the admin can contact you about your access. They are not shown to other users.</p>"


def _too_many(ip):
    now = time.time()
    lst = [t for t in _FAILS.get(ip, []) if now - t < 600]
    _FAILS[ip] = lst
    return len(lst) >= 8


def _admin():
    return session.get("role") == "admin"


def _notify_links(name, rec):
    from urllib.parse import quote
    host = request.host_url.rstrip("/")
    who = rec.get("fullname") or name
    ce = contact_email()
    txt = (f"Hello {who},\n\nYour account on the scanner is now activated.\nLogin here: {host}/login\nUsername: {name}\n"
           "Use the password you chose when you registered. If you forget it, contact me and I will reset it.\n"
           + (f"For any help, write to: {ce}\n" if ce else "") +
           "\nThe pages are for education and information only, not investment advice.")
    out = []
    if rec.get("email"):
        out.append(f"<a class=bt style='display:inline-block;background:#3b82f6;color:#fff;border-radius:6px;text-decoration:none' href='mailto:{escape(rec['email'])}?subject={quote('Your scanner account is activated')}&body={quote(txt)}'>&#9993; Email them</a>")
    if rec.get("phone"):
        out.append(f"<a class=bt style='display:inline-block;background:#16a34a;color:#fff;border-radius:6px;text-decoration:none' href='https://wa.me/91{escape(rec['phone'])}?text={quote(txt)}' target=_blank>WhatsApp them</a>")
    return " ".join(out) or "(no contact details saved for this user)"


def install(app):
    _capture_ntfy()
    try:
        import scanner_paper
        scanner_paper.install(app)
    except Exception as _e:
        print("[scanner_paper] not started:", _e, flush=True)
    try:
        import swing_combo
        swing_combo.install(app)
    except Exception as _e:
        print("[swing_combo] not started:", _e, flush=True)
    try:
        import sma3_cross
        sma3_cross.install(app)
    except Exception as _e:
        print("[sma3_cross] not started:", _e, flush=True)
    try:
        import box_watch
        box_watch.install(app)
    except Exception as _e:
        print("[box_watch] not started:", _e, flush=True)
    try:
        import weekly_csv
        weekly_csv.install(app)
    except Exception as _e:
        print("[weekly_csv] not started:", _e, flush=True)
    try:
        import ipo_high              # 25 Dec 2026: IPO HIGH, new stocks crossing their listing-day high / all-time high
        ipo_high.install(app)
    except Exception as _e:
        print("[ipo_high] not started:", _e, flush=True)
    try:
        import circuits              # 28 Dec 2026: circuit prices of all stocks
        circuits.install(app)
    except Exception as _e:
        print("[circuits] not started:", _e, flush=True)
    try:
        import event_scanner         # 25 Dec 2026: reminders for Budget / RBI / Parliament days + big news watch
        event_scanner.install(app)
    except Exception as _e:
        print("[event_scanner] not started:", _e, flush=True)
    try:
        import order_wins
        order_wins.install(app)
    except Exception as _e:
        print("[order_wins] not started:", _e, flush=True)
    _t = alert_topic()
    if _t:
        os.environ["NTFY_TOPIC"] = _t
    app.secret_key = _key()
    app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),
                      PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30)

    @app.before_request
    def _gate():
        p = request.path
        if p in _OPEN:
            return None
        u = session.get("user")
        if u:
            rec = _load().get(u)
            if rec and rec.get("approved"):
                session["role"] = rec.get("role", "viewer")
                if rec.get("must_change") and p not in ("/password", "/logout"):
                    return redirect("/password")
                if p.startswith("/admin") and not _admin():
                    return _page("Not allowed", "<h2>Admin only</h2><a href='/'>Back</a>", 403)
                if app.config.get("AG_RESTRICT") and not _admin() and p not in ("/", "/alerts", "/indices.json", "/password", "/risk_mgmt"):
                    ok = set(rec.get("pages") or [])
                    if not (p in ok or any(p.startswith(r + "/") for r in ok)):
                        return _page("Not allocated", "<h2>This page is not part of your account</h2><p>Ask the admin if you need it.</p><a href='/'>Back to home</a>", 403)
                return None
            session.clear()
        if not _load():
            return redirect("/setup")
        return redirect("/login")

    @app.route("/setup", methods=["GET", "POST"])
    def _setup():
        with _LOCK:
            users = _load()
            if users:
                return redirect("/login")
            if request.method == "POST":
                name, pw = _clean_name(request.form.get("u")), request.form.get("p") or ""
                if not name or len(pw) < 8:
                    return _form("Create the admin account", "/setup", err="Username 3+ characters (letters, numbers . _ -) and password 8+ characters.", button="Create admin")
                users[name] = {"hash": generate_password_hash(pw), "role": "admin", "approved": True, "created": time.strftime("%Y-%m-%d %H:%M")}
                _save(users)
                session.permanent = True
                session["user"], session["role"] = name, "admin"
                return redirect("/")
        return _form("Create the admin account", "/setup", msg="First run: this account will be the admin (only you can approve others).", button="Create admin")

    @app.route("/login", methods=["GET", "POST"])
    def _login():
        link = "<p><small>No account? <a href='/register'>Request access</a></small></p>"
        if request.method == "POST":
            ip = request.headers.get("X-Forwarded-For", request.remote_addr or "").split(",")[0].strip()
            if _too_many(ip):
                return _form("Login", "/login", link, err="Too many wrong attempts. Try again in 10 minutes.", button="Login")
            name, pw = _clean_name(request.form.get("u")), request.form.get("p") or ""
            rec = _load().get(name)
            if rec and check_password_hash(rec["hash"], pw):
                if not rec.get("approved"):
                    return _form("Login", "/login", link, err="Your account is waiting for approval.", button="Login")
                session.clear()
                session.permanent = True
                session["user"], session["role"] = name, rec.get("role", "viewer")
                return redirect("/")
            _FAILS.setdefault(ip, []).append(time.time())
            return _form("Login", "/login", link, err="Wrong username or password.", button="Login")
        return _form("Login", "/login", link, button="Login")

    @app.route("/register", methods=["GET", "POST"])
    def _register():
        link = "<p><small><a href='/login'>Back to login</a></small></p>"
        if request.method == "POST":
            name, pw = _clean_name(request.form.get("u")), request.form.get("p") or ""
            fn = (request.form.get("fn") or "").strip()[:60]
            ph, em = _clean_phone(request.form.get("ph")), _clean_email(request.form.get("em"))
            rf = dict(fields=_REG_FIELDS, after=_REG_NOTE, button="Request access")
            if not name or len(pw) < 8:
                return _form("Request access", "/register", link, err="Username 3+ characters (letters, numbers . _ -) and password 8+ characters.", **rf)
            if len(fn) < 2 or not ph or not em:
                return _form("Request access", "/register", link, err="Please give your full name, a 10-digit WhatsApp mobile number and a valid email address.", **rf)
            with _LOCK:
                users = _load()
                if not users:
                    return redirect("/setup")
                if name in users:
                    return _form("Request access", "/register", link, err="That username is taken.", **rf)
                if sum(1 for r in users.values() if not r.get("approved")) >= 30:
                    return _form("Request access", "/register", link, err="Too many pending requests. Try later.", **rf)
                users[name] = {"hash": generate_password_hash(pw), "role": "viewer", "approved": False, "created": time.strftime("%Y-%m-%d %H:%M"),
                               "fullname": fn, "phone": ph, "email": em}
                _save(users)
            return _form("Request access", "/register", link, msg="Request sent. You can log in once the admin approves it.", button="Request access")
        return _form("Request access", "/register", link, fields=_REG_FIELDS, after=_REG_NOTE, button="Request access")

    @app.route("/password", methods=["GET", "POST"])
    def _password():
        me = session.get("user", "")
        link = "<p><small><a href='/'>Home</a></small></p>"
        fld = ("<input name=old type=password placeholder='Current (or temporary) password' required maxlength=100>"
               "<input name=new type=password placeholder='New password (min 8 characters)' required maxlength=100>")

        def form(msg="", err=""):
            b = "<h2>Change password</h2>" + (f"<div class=e>{escape(err)}</div>" if err else "") + (f"<div class=m>{escape(msg)}</div>" if msg else "")
            b += f"<form method=post>{fld}<button>Save new password</button></form>{link}"
            return _page("Change password", b)
        if request.method == "POST":
            with _LOCK:
                users = _load()
                rec = users.get(me)
                if not rec or not check_password_hash(rec["hash"], request.form.get("old") or ""):
                    return form(err="Current password is wrong.")
                nw = request.form.get("new") or ""
                if len(nw) < 8:
                    return form(err="New password needs 8+ characters.")
                rec["hash"] = generate_password_hash(nw)
                rec.pop("must_change", None)
                _save(users)
            return form(msg="Password changed.")
        return form(msg=("The admin gave you a temporary password. Please choose your own now." if (_load().get(me) or {}).get("must_change") else ""))

    @app.route("/logout")
    def _logout():
        session.clear()
        return redirect("/login")

    @app.route("/admin/users", methods=["GET", "POST"])
    def _admin_users():
        flash = ""
        with _LOCK:
            users = _load()
            if request.method == "POST":
                act, name = request.form.get("a"), request.form.get("n")
                if act == "contact_set":
                    e = _clean_email(request.form.get("email"))
                    if e or not (request.form.get("email") or "").strip():
                        with open(CONTACT_FILE, "w", encoding="utf-8") as f:
                            f.write(e)
                    return redirect("/admin/users")
                if act in ("topic_set", "topic_new"):
                    t = (request.form.get("topic") or "").strip()
                    if act == "topic_new":
                        t = "scan-" + secrets.token_urlsafe(12).replace("_", "x").replace("-", "y")
                    if 8 <= len(t) <= 64 and all(c.isalnum() or c in "_-" for c in t):
                        _set_topic(t)
                    return redirect("/admin/users")
                rec = users.get(name)
                if rec and name != session.get("user"):
                    if act == "reset":
                        tmp = secrets.token_urlsafe(9).replace("_", "x").replace("-", "y")
                        rec["hash"] = generate_password_hash(tmp)
                        rec["must_change"] = True
                        _save(users)
                        flash = f"Temporary password for <b>{escape(name)}</b>: <b style='font-size:18px;user-select:all'>{escape(tmp)}</b> &nbsp; (tell them; they must choose their own at the next login; it is shown only now)"
                    elif act == "approve":
                        rec["approved"] = True
                        _save(users)
                        flash = f"<b>{escape(name)}</b> is approved. Tell them: " + _notify_links(name, rec)
                    elif act == "remove":
                        users.pop(name, None)
                    _save(users)
                if not flash:
                    return redirect("/admin/users")
        rows = ""
        for n, r in sorted(users.items()):
            st = "admin" if r.get("role") == "admin" else ("approved" if r.get("approved") else "<b>pending</b>")
            btn = ""
            if n != session.get("user"):
                if app.config.get("AG_RESTRICT"):
                    btn += f"<a class=bt style='display:inline-block;background:#3b82f6;color:#fff;border-radius:6px;text-decoration:none' href='/admin/access/{escape(n)}'>Pages ({len(r.get('pages') or [])})</a> "
                btn += f"<form method=post style='display:inline' onsubmit=\"return confirm('Give {escape(n)} a new temporary password?')\"><input type=hidden name=a value=reset><input type=hidden name=n value='{escape(n)}'><button class=bt style='background:#6b7280'>Reset password</button></form> "
                if r.get("approved") and (r.get("email") or r.get("phone")):
                    btn += _notify_links(n, r).replace("class=bt", "class=bt title=notify") + " "
                if not r.get("approved"):
                    btn += f"<form method=post style='display:inline'><input type=hidden name=a value=approve><input type=hidden name=n value='{escape(n)}'><button class=bt>Approve</button></form>"
                btn += f"<form method=post style='display:inline'><input type=hidden name=a value=remove><input type=hidden name=n value='{escape(n)}'><button class=bt style='background:#c0392b'>Remove</button></form>"
            ph, em = r.get("phone", ""), r.get("email", "")
            contact = ""
            if r.get("fullname"):
                contact += f"{escape(r['fullname'])}<br>"
            if ph:
                contact += f"<a href='tel:+91{escape(ph)}'>{escape(ph)}</a> &middot; <a href='https://wa.me/91{escape(ph)}' target=_blank>WhatsApp</a><br>"
            if em:
                contact += f"<a href='mailto:{escape(em)}'>{escape(em)}</a>"
            rows += f"<tr><td>{escape(n)}</td><td style='font-size:12px'>{contact or '-'}</td><td>{st}</td><td>{escape(r.get('created',''))}</td><td>{btn}</td></tr>"
        tp = alert_topic()
        topic_box = (f"<h2>Phone alerts</h2><p>Topic now: <b>{escape(tp) if tp else 'none set'}</b><br><small>Everyone who is logged in sees this on the Alerts page. "
                     "To cut someone off, create a new topic: nobody needs to be told, the Alerts page shows the new name.</small></p>"
                     "<form method=post style='display:inline'><input type=hidden name=a value=topic_new><button class=bt>Create a new random topic</button></form>"
                     "<form method=post><input type=hidden name=a value=topic_set><input name=topic placeholder='or type your own topic name (8-64 letters, numbers, _ -)' maxlength=64>"
                     "<button class=bt>Use this topic</button></form><hr style='border-color:#2a3140'>")
        ce = contact_email()
        topic_box += ("<h2>Your contact email</h2><p><small>Shown to students on the login, sign-up and home pages, and in the activation message.</small></p>"
                      f"<form method=post><input type=hidden name=a value=contact_set><input name=email type=email value='{escape(ce)}' placeholder='your email address' maxlength=80>"
                      "<button class=bt>Save</button></form><hr style='border-color:#2a3140'>")
        body = f"<style>.b{{max-width:980px!important}}</style>{('<div class=m>' + flash + '</div>') if flash else ''}{topic_box}<h2>Users</h2><table><tr><th>Username</th><th>Contact</th><th>Status</th><th>Since</th><th></th></tr>{rows}</table><p><a href='/'>Home</a> · <a href='/alerts'>Alerts page</a> · <a href='/logout'>Logout</a></p>"
        return _page("Users", body, wide=True)


def add_menu(app):
    """Home page "/" for the app: every page in compact sections, CSV downloads as chips beside their page.
    The admin sees everything; any other user sees only the pages the admin allocated to them at /admin/access/<user>.
    Call it at the END of app.py, after all routes exist. Skipped when the app already has its own "/" page."""
    if any(r.rule == "/" for r in app.url_map.iter_rules()):
        return
    app.config["AG_RESTRICT"] = True
    GROUPS = [
        ("Spurt scanners", ["/spurt10", "/spurt10_history", "/zone_touch", "/spurt_daily", "/spurts_retrace_daily", "/spurt_daily_follow", "/daily_rej", "/daily_zone", "/daily_weak", "/spurt_flush", "/spurt_red", "/spurt_buy", "/spurt_sweep", "/spurt_sell", "/spurt_paper", "/spurtpb", "/volspurt", "/spz"]),
        ("Spurt10 sections", ["/spurt10_main", "/spurt10_all_in_one_pro_signals", "/spurt10_all_in_one_pro_signals_daily", "/spurt10_early", "/spurt10_ob", "/spurt10_wick", "/spurt10_rejres", "/spurt10_rejsup", "/spurt10_engbull", "/spurt10_engbear", "/spurt10_room", "/spurt10_roomdown", "/spurt10_zsell", "/spurt10_upper", "/spurt10_gap", "/spurt10_orb", "/spurt10_watch", "/spurt10_news", "/spurt10_thin", "/depth"]),
        ("SMA / Trend", ["/sma200", "/sma200now", "/trendnow"]),
        ("Daily scan / Swing / Plan", ["/event_scanner", "/swing_combo", "/fundamentals", "/fundamentals/pledge", "/fundamentals/fill", "/order_wins", "/ipo_high", "/ipo_high/run", "/daily_scan", "/daily_scan/run", "/plan", "/plan/today", "/swing_signals", "/swing_signals/run", "/daily_strong", "/daily_zone/run", "/invest"]),          # 21 Nov: the swing / investing pages together (Investing had only one button)
        ("Combo / First volume / Carry-over", ["/circuits", "/sma3_cross", "/box_watch", "/weekly_csv", "/combo_early", "/combo_carry", "/combo_carry_run", "/combo_plan", "/combo_missed", "/early_follow"]),          # 4 Dec: its own tile (before these were lost in "Other")
        ("Practice trading", ["/scanner_paper", "/paper", "/paper/history", "/paper/leaderboard", "/paper/help"]),
        ("OI zones / ORB", ["/oizones", "/oizones_signals", "/orb", "/orb_watch"]),
        ("Best setups", ["/best", "/bestnow"]),
        ("Scanner / Swing / Gainers", ["/scanner", "/swing", "/gainers"]),
        ("Bot / Deals", ["/botlog", "/botpnl", "/deals"]),          # 14 Nov: moved down to the empty place at the bottom right
            ]
    SKIP = ("/", "/health", "/login", "/logout", "/register", "/setup", "/alerts", "/indices.json", "/password", "/risk_mgmt")

    def catalog():
        pages, csvs = [], []
        for r in sorted(app.url_map.iter_rules(), key=lambda x: x.rule):
            if "GET" not in r.methods or r.arguments or r.rule in SKIP or r.rule.startswith(("/admin", "/static", "/paper/api")):
                continue
            if r.rule.startswith(("/mcx", "/crypto", "/commodity")):      # 14 Nov: MCX / commodity / crypto are on the F&O scanner now - not listed on this home page (the pages still open by their address)
                continue
            (csvs if r.rule.endswith(".csv") else pages).append(r.rule)
        owner = {}
        for c in csvs:
            base, best = c[:-4], ""
            for p in pages:
                if (base == p or base.startswith(p + "/") or base.startswith(p + "_")) and len(p) > len(best):
                    best = p
            owner[c] = best
        used, groups = set(), []
        for title, plist in GROUPS:
            ps = [p for p in plist if p in pages and p not in used]
            used.update(ps)
            if ps:
                groups.append((title, ps))
        rest = [p for p in pages if p not in used]
        if rest:
            groups.append(("Other", rest))
        orphan = [c for c in csvs if not owner.get(c)]
        return groups, csvs, owner, orphan

    @app.route("/")
    def _menu():
        groups, csvs, owner, orphan = catalog()
        admin = _admin()
        allowed = None if admin else set((_load().get(session.get("user", "")) or {}).get("pages") or [])
        def ok(x):                               # 25 Dec 2026: a page whose scan is switched off (/scan_switches) is not shown
            try:
                import scan_switch
                if scan_switch.off_path(x):
                    return False
            except Exception:
                pass
            return admin or x in allowed

        def chips(p):
            out = ""
            for c in csvs:
                if owner.get(c) == p and ok(c):
                    lab = c[len(p):-4].lstrip("/_") or "csv"
                    out += f"<a class=ch href='{escape(c)}' title='{escape(c)}' target=_blank rel=noopener>{escape(lab)}{'' if lab == 'csv' else ' csv'}</a>"
            return out

        cards = ""
        bot_card = ""
        for title, plist in groups:
            rows = "".join(f"<div class=r><a class=pg href='{escape(p)}' target=_blank rel=noopener>{escape(p[1:])}</a>{chips(p)}</div>" for p in plist if ok(p))
            if rows:
                if title == "Bot / Deals":                                       # 21 Nov: shown last, in the empty place at the bottom right (so the tall "Other" tile can be wide)
                    bot_card = f"<section><h3>{escape(title)}</h3>{rows}</section>"
                    continue
                if title in ("Spurt10 sections", "Spurt scanners", "Other"):      # 21 Nov: "Other" is a wide tile too (2 columns), so the home page is not so tall              # wide tile: the long button list is split into 2 columns, so the row is not so tall and the small tiles can sit below
                    cards += f"<section class=w2><h3>{escape(title)}</h3><div class=cols>{rows}</div></section>"
                else:
                    cards += f"<section><h3>{escape(title)}</h3>{rows}</section>"
        _lk = app.config.get("AG_LINKS") or []
        if _lk:
            cards += "<section><h3>Other scanners</h3>" + "".join(f"<div class=r><a class=pg href='{escape(u)}' target=_blank rel=noopener>{escape(n)} &#8599;</a></div>" for n, u in _lk) + "</section>"
        _rk = app.config.get("AG_RISK_LINKS") or []
        if _rk and admin:   # admin only: these links carry a secret
            cards += "<section><h3>Risk management</h3><div class=r><a class=pg href='/risk_mgmt' target=_blank rel=noopener>Open here (both)</a></div>" + "".join(f"<div class=r><a class=pg href='{escape(u)}' target=_blank rel=noopener>{escape(n)} &#8599;</a></div>" for n, u in _rk) + "</section>"
        oc = [c for c in orphan if ok(c)]
        if oc:
            cards += "<section><h3>OI zones / MCX / ORB / news CSVs</h3><div class=r>" + "".join(f"<a class=ch href='{escape(c)}' target=_blank rel=noopener>{escape(c[1:-4])}</a>" for c in oc) + "</div></section>"
        cards += bot_card
        _recent = [r for r in _feed_read(40) if "read before you trade" not in r.get("title", "")][:3]
        if _recent:
            _first = escape(str(_recent[0].get("title", "")))
            cards = ("<section style='grid-column:1/-1;padding:6px 12px'><details id=ag-al><summary style='cursor:pointer;list-style:none;font-size:13px;display:flex;gap:10px;align-items:center;flex-wrap:wrap'>"
                     f"<b style='color:#8fb4ff;text-transform:uppercase;font-size:12px'>Latest alerts ({len(_recent)}) <span class=agar>&#9656;</span></b>"
                     f"<span style='color:#cfd8e6;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap'>{_recent[0].get('t') and escape(_ist(_recent[0].get('t', 0)))} &middot; {_first}</span>"
                     "<a href='/alerts' target=_blank rel=noopener style='text-transform:none;font-weight:400'>see all &rarr;</a></summary>"
                     + _feed_html(_recent) + "</details>"
                     "<script>(function(){var d=document.getElementById('ag-al');if(!d)return;var a=d.querySelector('.agar');function s(){if(a)a.innerHTML=d.open?'&#9662;':'&#9656;'}"
                     "try{if(localStorage.getItem('ag-al-open')==='1')d.open=true}catch(e){}s();"
                     "d.addEventListener('toggle',function(){s();try{localStorage.setItem('ag-al-open',d.open?'1':'0')}catch(e){}});})();</script></section>") + cards
        else:
            cards = ("<section style='grid-column:1/-1;padding:6px 12px'><span style='font-size:13px'><b style='color:#8fb4ff;text-transform:uppercase;font-size:12px'>Latest alerts</b> &nbsp; none yet &middot; "
                     "<a href='/alerts' target=_blank rel=noopener>see all</a></span></section>") + cards
        if not cards.count("<h3>") > 1:
            cards = cards + "<section><h3>Welcome</h3><div class=r>No pages have been allocated to your account yet. Ask the admin.</div></section>"
        who = escape(str(session.get("user", "")))
        top = ("<a href='/alerts' target=_blank rel=noopener>Alerts</a>" + (" &middot; <a href='/admin/users'>Manage users</a> &middot; <a href='/scan_switches'>Scan switches</a>" if admin else "") + f" &middot; <a href='/password'>Password</a> &middot; <a href='/logout'>Logout ({who})</a>")
        css = (_ART_CSS + "body{margin:0;background:" + _BG + ";background-attachment:fixed;min-height:100vh;color:#e6e9ef;font-family:system-ui,Arial,sans-serif}.t{display:flex;justify-content:space-between;align-items:center;padding:10px 16px;border-bottom:1px solid #2f3a50;background:rgba(11,15,22,.75);backdrop-filter:blur(6px);font-size:14px;gap:10px;flex-wrap:wrap}"
               ".g{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px;padding:12px 14px}section{background:rgba(24,29,39,.82);border:1px solid #2f3a50;border-radius:12px;padding:10px 12px;box-shadow:0 6px 20px rgba(0,0,0,.35);transition:transform .15s,border-color .15s}section:hover{transform:translateY(-2px);border-color:#4a6fb0}"
               "h3{margin:0 0 6px;font-size:13px;color:#8fb4ff;text-transform:uppercase;letter-spacing:.5px}.r{display:flex;flex-wrap:wrap;align-items:center;gap:4px;padding:2px 0;font-size:13px;break-inside:avoid}@media(min-width:760px){.w2{grid-column:span 2}.w2 .cols{column-count:2;column-gap:16px}}"
               ".pg{background:linear-gradient(135deg,#2f6fdc,#4a86f0);box-shadow:0 2px 8px rgba(47,111,220,.4);color:#fff;font-weight:600;padding:2px 9px;border-radius:6px;margin-right:4px}.pg:hover{background:#4a86f0}a{color:#7db3ff;text-decoration:none}"
               ".ch{font-size:11px;background:#1d232e;border:1px dashed #3a4558;border-radius:10px;padding:0 6px;color:#8d9bb0}.ch:before{content:\"\\2193 \"}body{padding-bottom:64px}" + _FOOT_CSS)
        note = "(blue = open the scanner, grey \u2193 = download CSV)"
        html = (f"<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><meta name=ag-own content=1><title>Scanner</title><style>{css}</style>"
                f"<div class=t><span><b style='font-size:16px;letter-spacing:.3px'>&#9889; Scanner pages</b> <span style='color:#8d9bb0;font-size:12px'>{note}</span></span>{_IDX_BOX}<span>{top}</span></div><div class=g>{cards}</div>{_contact_line()}{_FOOT}{_IDX_JS}")
        return Response(html, mimetype="text/html")

    @app.route("/risk_mgmt")
    def _risk_mgmt():
        if not _admin():
            return Response("Admin only", 403)
        rk = app.config.get("AG_RISK_LINKS") or []
        btn = "".join(f"<button class=tb data-i='{i}'>{escape(n)}</button>" for i, (n, u) in enumerate(rk))
        urls = json.dumps([u for n, u in rk])
        html = ("<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><meta name=ag-own content=1><title>Risk management</title>"
                "<style>body{margin:0;background:#0b0f16;color:#e6e9ef;font-family:system-ui,Arial,sans-serif;height:100vh;display:flex;flex-direction:column}"
                ".t{display:flex;gap:8px;align-items:center;padding:8px 12px;border-bottom:1px solid #2f3a50;background:#121826;flex-wrap:wrap}"
                "a{color:#7db3ff;text-decoration:none}.tb{background:#1d232e;color:#cfd8e6;border:1px solid #3a4558;border-radius:8px;padding:6px 14px;cursor:pointer;font-weight:600}"
                ".tb.on{background:#2f6fdc;color:#fff;border-color:#4a86f0}iframe{flex:1;border:0;width:100%;background:#fff}</style>"
                f"<div class=t><a href='/'>&larr; Home</a><b>Risk management</b>{btn}<a id=nt href='#' target=_blank rel=noopener style='margin-left:auto'>open in new tab &#8599;</a></div>"
                "<iframe id=f></iframe>"
                f"<script>var U={urls};function go(i){{document.getElementById('f').src=U[i];document.getElementById('nt').href=U[i];"
                "document.querySelectorAll('.tb').forEach(function(b){b.classList.toggle('on',b.dataset.i==i)})}"
                "document.querySelectorAll('.tb').forEach(function(b){b.onclick=function(){go(b.dataset.i)}});if(U.length)go(0);</script>")
        return Response(html, mimetype="text/html")

    @app.route("/admin/access/<name>", methods=["GET", "POST"])
    def _access(name):
        groups, csvs, owner, orphan = catalog()
        with _LOCK:
            users = _load()
            rec = users.get(name)
            if not rec or rec.get("role") == "admin":
                return redirect("/admin/users")
            if request.method == "POST":
                sel = set(request.form.getlist("p"))
                pages = set()
                for _, plist in groups:
                    for p in plist:
                        if p in sel:
                            pages.add(p)
                            pages.update(c for c in csvs if owner.get(c) == p)
                pages.update(c for c in orphan if c in sel)
                rec["pages"] = sorted(pages)
                _save(users)
                return redirect("/admin/users")
        have = set(rec.get("pages") or [])
        boxes = ""
        for title, plist in groups:
            boxes += f"<h3 style='margin:12px 0 4px;font-size:14px;color:#8fb4ff'>{escape(title)}</h3>"
            for p in plist:
                boxes += f"<label style='display:block;padding:2px 0'><input type=checkbox name=p value='{escape(p)}' {'checked' if p in have else ''} style='width:auto;margin:0 8px 0 0'>{escape(p[1:])}</label>"
        if orphan:
            boxes += "<h3 style='margin:12px 0 4px;font-size:14px;color:#8fb4ff'>OI zones / MCX / ORB / news CSVs</h3>"
            for c in orphan:
                boxes += f"<label style='display:block;padding:2px 0'><input type=checkbox name=p value='{escape(c)}' {'checked' if c in have else ''} style='width:auto;margin:0 8px 0 0'>{escape(c[1:])}</label>"
        js = "<script>function all(v){document.querySelectorAll('input[type=checkbox]').forEach(x=>x.checked=v)}</script>"
        body = (f"<h2>Pages for {escape(name)}</h2><p><small>Tick what this person may open. A page's CSV downloads come with it.</small></p>{js}"
                f"<p><button type=button class=bt onclick='all(true)'>Select all</button><button type=button class=bt onclick='all(false)'>Clear</button></p>"
                f"<form method=post>{boxes}<p><button>Save</button></p></form><p><a href='/admin/users'>Back to users</a></p>")
        return _page("Pages for " + name, body, wide=True)


def add_alerts_page(app):
    """/alerts: the latest scanner alerts as a web page (no phone app needed) + how to get them on a phone."""
    @app.route("/alerts.csv")
    def _alerts_csv():
        """v+csv: the alerts of one topic (scanner / bridge / fno / all) as a CSV, one day (?date=YYYY-MM-DD) or all kept days. Same login as /alerts."""
        import csv
        import io
        sel_t = (request.args.get("topic") or "all").strip()
        if sel_t not in [k for k, _n in _TOPICS]:
            sel_t = "all"
        day = (request.args.get("date") or "").strip()
        rows = [r for r in _feed_all() if sel_t == "all" or _topic(r) == sel_t]
        if day:
            rows = [r for r in rows if _ist_day(r.get("t", 0)) == day]
        rows.sort(key=lambda r: float(r.get("t", 0) or 0))
        import re
        _STOP = {"COMBO", "FIRST", "VOLUME", "STRONG", "BUY", "SELL", "EARLY", "MISSED", "SWING", "SIGNAL", "SPURT", "RS", "NOW", "ENTRY", "SL", "QTY", "T1", "T2", "T3", "CANDLE", "NO", "THE", "ORDER", "NEW", "ALERT", "STOCK", "STOCKS", "IN", "A", "AT", "FOR", "AND", "OR", "OF"}
        def _sym(line):
            for tok in re.split(r"[\s|,:;]+", line.strip())[:5]:
                tk = tok.strip("()[]*.")
                if re.fullmatch(r"[A-Z][A-Z0-9&\-]{1,19}", tk) and tk not in _STOP and not re.fullmatch(r"T\d", tk):
                    return tk
            return ""
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Date", "Time", "Symbol", "Alert type", "Message"])
        for r in rows:
            tt = float(r.get("t", 0) or 0)
            d_ = _ist_day(tt)
            hm = _ist(tt).split(" IST")[0].split(" ")[-1]
            ty = re.sub(r"^(\[[^\]]*\]\s*)+", "", str(r.get("title", ""))).strip()
            lines = [x.strip() for x in str(r.get("msg", "")).splitlines() if x.strip()]
            pairs = [(_sym(x), x) for x in lines]
            sym_rows = [(s, x) for s, x in pairs if s]
            if sym_rows:
                for s, x in sym_rows:
                    w.writerow([d_, hm, s, ty, x])
            else:
                w.writerow([d_, hm, "", ty, " | ".join(lines)])
        fn = "alerts_%s_%s.csv" % (sel_t, time.strftime("%d-%m-%Y", time.gmtime(time.time() + 19800)) if not day else day[8:10] + "-" + day[5:7] + "-" + day[0:4])
        return Response("\ufeff" + buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=" + fn})

    @app.before_request
    def _alerts_win():      # v+csv18: runs after the login check; if the old register page got the address first, still show this page
        if request.path == "/alerts" and request.endpoint and request.endpoint != "_alerts" and "_alerts" in app.view_functions:
            return app.view_functions["_alerts"]()

    @app.route("/alerts")
    def _alerts():
        if request.args.get("json"):          # the page asks this every few seconds to see if a new alert came (same login rules as /alerts)
            return Response(json.dumps([float(r.get("t", 0) or 0) for r in _feed_read(100)]), mimetype="application/json", headers={"Cache-Control": "no-store"})
        tp = alert_topic()
        day = (request.args.get("date") or "").strip()
        allr = _feed_all()
        sel_t = (request.args.get("topic") or "all").strip()
        if sel_t not in [k for k, _n in _TOPICS]:
            sel_t = "all"
        _all_rows = allr
        if sel_t != "all":
            allr = [r for r in allr if _topic(r) == sel_t]
        _tq = "" if sel_t == "all" else "&topic=" + sel_t
        days = []
        for r in allr:
            d_ = _ist_day(r.get("t", 0))
            if d_ not in days:
                days.append(d_)
        q = (request.args.get("q") or "").strip()[:60]
        if q:
            ql = q.lower()
            hit = [r for r in allr if ql in (str(r.get("title", "")) + " " + str(r.get("msg", ""))).lower()]
            feed = ("<p><b>Search \"" + escape(q) + "\"</b>: " + str(len(hit)) + " alert(s) in the last " + str(_FEED_DAYS) + " days" + (" (first 300 shown)" if len(hit) > 300 else "") +
                    " (newest first) &middot; <a href='/alerts" + ("" if sel_t == "all" else "?topic=" + sel_t) + "'>clear search</a></p>" + _feed_html(hit[:300]))
        elif day and day in days:
            sel = [r for r in allr if _ist_day(r.get("t", 0)) == day][:1500]
            feed = "<p><b>" + escape(day) + "</b>: " + str(len(sel)) + " alerts (newest first) &middot; <a href='/alerts" + ("" if sel_t == "all" else "?topic=" + sel_t) + "'>back to the latest</a></p>" + _feed_html(sel)
        else:
            _today = _ist_day(time.time())
            _tr = [r for r in allr if _ist_day(r.get("t", 0)) == _today]
            if len(_tr) >= 100:
                _show = _tr[:1500]
            else:                                   # quiet today (or weekend): add WHOLE earlier days, newest first, until at least 100 alerts - a day is never cut in the middle
                _show = []
                for d_ in days:
                    _show += [r for r in allr if _ist_day(r.get("t", 0)) == d_]
                    if len(_show) >= 100:
                        break
                _show = _show[:1500]
            feed = _feed_html(_show)          # the main view shows ALL of today's alerts; on a quiet day it continues with whole earlier days
        chips = "" if q else " &middot; ".join(f"<a href='/alerts?date={escape(d_)}{_tq}'>{escape(d_)}</a>" for d_ in days[:8])
        if chips:
            feed = f"<p><small>Alerts are kept for {_FEED_DAYS} days. Days: {chips}</small></p>" + feed
        if not tp:
            ph = "<p>No phone alert topic has been set yet. Ask the admin.</p>"
        else:
            ph = ("<ol><li>Install the free <b>ntfy</b> app (Android / iPhone).</li><li>Tap <b>+</b> (Subscribe to topic).</li>"
                  f"<li>Enter this topic name exactly:<br><b style='font-size:18px'>{escape(tp)}</b></li></ol>"
                  "<p><small>Do not share this name with people who have no login. If it stops working, come back here: the admin may have changed it.</small></p>")
        _rows = _feed_read(100)
        _ts = json.dumps([float(r.get("t", 0) or 0) for r in _rows])
        dot = ("<script>(function(){try{var SK='ag-al-y'+location.search;try{var sv=JSON.parse(sessionStorage.getItem(SK)||'null');if(sv&&Date.now()-sv.at<20000&&sv.y>0)window.scrollTo(0,sv.y)}catch(e){}function keep(){try{sessionStorage.setItem(SK,JSON.stringify({y:window.scrollY,at:Date.now()}))}catch(e){}}window.addEventListener('scroll',keep,{passive:true});window.addEventListener('pagehide',keep);window.addEventListener('beforeunload',keep);var T=" + _ts + ",base='Latest alerts',K='ag-alerts-seen',mx=T.length?Math.max.apply(null,T):0;"
               "function get(){try{return parseFloat(localStorage.getItem(K))}catch(e){return NaN}}function put(v){try{localStorage.setItem(K,String(v))}catch(e){}}"
               "var l=document.querySelector(\"link[rel~='icon']\");if(!l){l=document.createElement('link');l.rel='icon';document.head.appendChild(l)}"
               "function icon(d){var c=document.createElement('canvas');c.width=c.height=64;var x=c.getContext('2d');x.fillStyle='#2f6fdc';x.beginPath();x.arc(32,32,28,0,6.3);x.fill();"
               "x.fillStyle='#fff';x.font='bold 34px Arial';x.textAlign='center';x.textBaseline='middle';x.fillText('A',32,35);"
               "if(d){x.fillStyle='#fff';x.beginPath();x.arc(47,17,16,0,6.3);x.fill();x.fillStyle='#e53935';x.beginPath();x.arc(47,17,12,0,6.3);x.fill()}l.type='image/png';l.href=c.toDataURL('image/png')}"
               "function show(){var s=get();if(isNaN(s)){s=mx;put(s)}var n=T.filter(function(v){return v>s}).length;"
               "if(!document.hidden&&document.hasFocus()){put(mx);n=0}document.title=(n?'('+n+') ':'')+base;icon(n>0)}"
               "show();document.addEventListener('visibilitychange',show);window.addEventListener('focus',show);var fresh=false;function poll(){fetch('/alerts?json=1',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null}).then(function(a){if(!a||!a.length)return;var m=Math.max.apply(null,a);if(m>mx){mx=m;T=a;if(!document.hidden&&document.hasFocus()){location.reload()}else{show()}}}).catch(function(){})}setInterval(poll,5000)}catch(e){}})();</script>")
        _today2 = _ist_day(time.time())
        _cnt = {"all": 0, "scanner": 0, "bridge": 0, "fno": 0, "swing": 0, "event": 0}
        _tsmap = {"scanner": [], "bridge": [], "fno": [], "swing": [], "event": []}
        for r in _all_rows:
            _tp = _topic(r)
            _tsmap[_tp].append(float(r.get("t", 0) or 0))
            if _ist_day(r.get("t", 0)) == _today2:
                _cnt[_tp] += 1
                _cnt["all"] += 1
        side = ""
        for k, n_ in _TOPICS:
            act = "background:#22344d;border-left:4px solid #4fc3f7;" if k == sel_t else "border-left:4px solid transparent;"
            href = "/alerts" if k == "all" else "/alerts?topic=" + k
            side += (f"<a class=agtp data-t='{k}' href='{href}' style='display:flex;justify-content:space-between;align-items:center;gap:8px;padding:12px 14px;color:#e6edf3;text-decoration:none;white-space:nowrap;{act}'>"
                     f"<span>{escape(n_)} <small style='color:#8d9bb0'>({_cnt[k]} today)</small></span><b class=agbd style='display:none;background:#e53935;color:#fff;border-radius:10px;padding:1px 8px;font-size:12px'></b></a>")
        lay = ("<style>.b{width:96vw!important;box-sizing:border-box}@media(max-width:600px){.b{width:100vw!important;padding:12px!important;border-radius:0!important}}.agt{display:flex;gap:16px;align-items:flex-start}.agside{flex:0 0 220px;background:rgba(22,32,48,.92);border:1px solid #2f3a50;border-radius:10px;overflow:hidden;position:sticky;top:50px}"
               ".agmain{flex:1;min-width:0}@media(max-width:760px){.agt{display:block}.agside{display:flex;overflow-x:auto;position:static;margin-bottom:10px}.agside a{flex:0 0 auto}}</style>"
               f"<div class=agt><div class=agside>{side}</div><div class=agmain>__MAIN__</div></div>"
               "<script>(function(){try{var TS=" + json.dumps(_tsmap) + ",SEL=" + json.dumps(sel_t) + ",P='ag-tp-seen-';function mx(a){return a.length?Math.max.apply(null,a):0}"
               "function seen(t){var v=parseFloat(localStorage.getItem(P+t));if(isNaN(v)){v=mx(TS[t]);localStorage.setItem(P+t,String(v))}return v}"
               "var tot=0;['scanner','bridge','fno','swing','event'].forEach(function(t){var s=seen(t),n=TS[t].filter(function(v){return v>s}).length;"
               "if(SEL==='all'||SEL===t){localStorage.setItem(P+t,String(mx(TS[t])));n=0}tot+=n;"
               "var b=document.querySelector(\"a.agtp[data-t='\"+t+\"'] .agbd\");if(b&&n){b.textContent=n;b.style.display='inline-block'}});"
               "var ba=document.querySelector(\"a.agtp[data-t='all'] .agbd\");if(ba&&tot){ba.textContent=tot;ba.style.display='inline-block'}}catch(e){}})();</script>")
        _csvbar = ("<p style='margin:6px 0 10px'><small>Download CSV (" + escape(dict(_TOPICS)[sel_t]) + "): <a href='/alerts.csv?topic=" + sel_t + "&date=" + escape(_today2) + "' target=_blank rel=noopener><b>today</b></a>" +
                   ((" &middot; <a href='/alerts.csv?topic=" + sel_t + "&date=" + escape(day) + "' target=_blank rel=noopener><b>" + escape(day) + "</b></a>") if (day and day in days) else "") +
                   " &middot; <a href='/alerts.csv?topic=" + sel_t + "' target=_blank rel=noopener><b>all 7 days</b></a>" +
                   " &nbsp;|&nbsp; every topic (7 days): " + " &middot; ".join("<a href='/alerts.csv?topic=" + k + "' target=_blank rel=noopener>" + escape(n_) + "</a>" for k, n_ in _TOPICS if k != "all") + "</small></p>")
        _main = ("<h2>Latest alerts" + ("" if sel_t in ("all", "scanner") else " - " + escape(dict(_TOPICS)[sel_t])) + "</h2>" + ("<form method=get style='display:flex;gap:8px;flex-wrap:nowrap;align-items:stretch;margin:0 0 12px'>" + ("" if sel_t == "all" else "<input type=hidden name=topic value='" + sel_t + "'>") +
                 "<input id=agq name=q value='" + escape(q) + "' placeholder='Search stock or alert name...' autocomplete=off style='flex:1 1 220px;width:auto!important;margin:0!important;box-sizing:border-box;padding:9px 12px;border-radius:8px;border:1px solid #2f3a50;background:#10161f;color:#e6e9ef;font-size:15px'>"
                 "<button style='width:auto!important;margin:0!important;flex:0 0 auto;padding:9px 16px;border-radius:8px;border:0;background:#2f6fdc;color:#fff;font-size:15px;cursor:pointer'>Search 7 days</button></form>") + "<p><small>Same alerts as the phone. This page refreshes every minute. "
                 "Alerts are information only, not advice to buy or sell.</small></p>" + _csvbar + feed +
                 "<details style='margin-top:14px'><summary style='cursor:pointer;color:#7db3ff'>Also get them on your phone (optional)</summary>" + ph + "</details>"
                 "<p><a href='/'>Home</a></p>")
        _live = ("<script>(function(){var q=document.getElementById('agq');if(!q)return;var srv=" + ("true" if q else "false") + ";function f(){var v=q.value.toLowerCase().trim();document.querySelectorAll('.agcard').forEach(function(c){"
                 "var t=(c.querySelector('.agtt')||c).textContent.toLowerCase(),tm=v&&t.indexOf(v)>=0,any=false;c.querySelectorAll('.agln').forEach(function(l){var m=!v||tm||l.textContent.toLowerCase().indexOf(v)>=0;l.style.display=m?'':'none';if(m)any=true});"
                 "c.style.display=(!v||tm||any)?'':'none'})}q.addEventListener('input',f);if(!srv)setInterval(function(){if(!q.value.trim())location.reload()},60000)})();</script>")
        body = lay.replace("__MAIN__", _main) + dot + _live
        return _page("Alerts", body, wide=1500)


# ---------------------------------------------------------------- 7 Dec 2026: install as an app (PWA). The icon pictures are embedded at the end of this file, so nothing else has to be uploaded.
_PWA_TAGS = ("<link rel=manifest href=/manifest.webmanifest><meta name=theme-color content=#0b0f16><link rel=apple-touch-icon href=/icon-192.png?v=8>"
             "<meta name=mobile-web-app-capable content=yes><meta name=apple-mobile-web-app-capable content=yes><meta name=apple-mobile-web-app-title content='Pro Scanner'>"
             "<script>if('serviceWorker' in navigator){window.addEventListener('load',function(){navigator.serviceWorker.register('/sw.js').catch(function(){})})}</script>"
             '<script>(function(){try{var ip=null,K=\'proInstallHide\';function hid(){try{return localStorage.getItem(K)}catch(e){return null}}function set(){try{localStorage.setItem(K,\'1\')}catch(e){}}function rm(){var b=document.getElementById(\'pro-inst\');if(b)b.remove()}function show(){if(document.getElementById(\'pro-inst\')||!document.body)return;var d=document.createElement(\'div\');d.id=\'pro-inst\';d.style.cssText=\'position:fixed;left:10px;right:10px;bottom:104px;z-index:2147483000;display:flex;align-items:center;gap:10px;padding:10px 12px;background:#18212b;border:1px solid #3a7bd5;border-radius:14px;box-shadow:0 8px 26px rgba(0,0,0,.55);font:14px system-ui,Arial,sans-serif;color:#e8edf2\';d.innerHTML=\'<img src="/icon-192.png?v=8" width="40" height="40" style="border-radius:9px;flex:none;margin:0"><div style="flex:1 1 0%;min-width:0;width:auto;max-width:none;line-height:1.25;margin:0;padding:0"><b>Install Pro Scanner</b><br><span style="color:#8fa3b5;font-size:12px">Opens like an app, full screen</span></div><button id="pro-inst-go" style="background:#2e7d32;color:#fff;border:0;border-radius:9px;padding:9px 16px;font-weight:700;font-size:14px;flex:none;width:auto;margin:0">Install</button><button id="pro-inst-x" aria-label="Close" style="background:none;border:0;color:#8fa3b5;font-size:22px;padding:0 4px;flex:none;width:auto;margin:0">&times;</button>\';document.body.appendChild(d);document.getElementById(\'pro-inst-x\').onclick=function(){set();rm()};document.getElementById(\'pro-inst-go\').onclick=function(){if(!ip){rm();return}ip.prompt();ip.userChoice.then(function(){set();rm()}).catch(function(){rm()})}}window.addEventListener(\'beforeinstallprompt\',function(e){e.preventDefault();ip=e;if(hid())return;if(document.body)show();else document.addEventListener(\'DOMContentLoaded\',show)});window.addEventListener(\'appinstalled\',function(){set();rm()})}catch(e){}})()</script>'
             "<script>(function(){try{var st=(window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||window.navigator.standalone===true;if(!st)return;document.addEventListener('click',function(e){if(e.defaultPrevented||e.button||e.ctrlKey||e.metaKey||e.shiftKey)return;var a=e.target.closest&&e.target.closest('a[href]');if(!a)return;var t=(a.getAttribute('target')||'').toLowerCase();if(t!=='_blank'&&t!=='blank')return;if(a.hasAttribute('download'))return;var u;try{u=new URL(a.href,location.href)}catch(x){return}if(u.origin!==location.origin)return;e.preventDefault();location.href=u.href},true);var wo=window.open;window.open=function(h,t,f){try{var u=new URL(h,location.href);if(u.origin===location.origin){location.href=u.href;return null}}catch(x){}return wo.apply(window,arguments)}}catch(e){}})()</script>"
             '<script>(function(){try{var st=(window.matchMedia&&matchMedia(\'(display-mode: standalone)\').matches)||window.navigator.standalone===true;if(!st)return;var p=location.pathname;if(p===\'/\'||p===\'/login\'||p===\'/register\'||p===\'/setup\')return;function add(){if(document.getElementById(\'pro-home\')||!document.body)return;var a=document.createElement(\'a\');a.id=\'pro-home\';a.href=\'/\';a.setAttribute(\'target\',\'_self\');a.style.cssText=\'position:fixed;top:10px;right:10px;z-index:2147482000;display:flex;align-items:center;gap:6px;padding:8px 14px;background:#18212b;border:1px solid #3a7bd5;border-radius:20px;box-shadow:0 4px 14px rgba(0,0,0,.5);font:600 14px system-ui,Arial,sans-serif;color:#e8edf2;text-decoration:none;width:auto;margin:0\';a.innerHTML=\'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#6aa8ff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 11.5 12 4l9 7.5"/><path d="M5 10v10h5v-6h4v6h5V10"/></svg>Home\';document.body.appendChild(a)}if(document.body)add();else document.addEventListener(\'DOMContentLoaded\',add)}catch(e){}})()</script>')


def _pwa_inject(html):
    import re
    if "rel=manifest" in html or 'rel="manifest"' in html:
        return html
    if re.search(r"<head[^>]*>", html, re.I):
        return re.sub(r"(<head[^>]*>)", lambda m_: m_.group(1) + _PWA_TAGS, html, count=1, flags=re.I)
    if re.match(r"\s*<!doctype[^>]*>", html, re.I):
        return re.sub(r"^(\s*<!doctype[^>]*>)", lambda m_: m_.group(1) + _PWA_TAGS, html, count=1, flags=re.I)
    return _PWA_TAGS + html


def add_theme(app):
    """Gives every existing page of the app the same look: a slim top bar (Home / Phone alerts / Logout) and the faint candlestick
    background with the bull and the bear behind the content. The pages' own tables, colours and numbers are not touched.
    Call it after install(). Works on any HTML page the app serves."""
    import re
    bar = ("<div id=ag-bar style=\"position:sticky;top:0;z-index:99999;display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;"
           "padding:7px 14px;background:rgba(11,15,22,.92);border-bottom:1px solid #2f3a50;font:13px system-ui,Arial,sans-serif;color:#e6e9ef\">"
           "<span><a href='/' style='color:#fff;font-weight:700;text-decoration:none'>&#9889; Home</a></span>" + _IDX_BOX +
           "<span>__LINKS__</span></div>")
    css = ("<style id=ag-theme>html{--agov:rgba(8,12,20,.80)}html::before{content:'';position:fixed;inset:0;z-index:-1;pointer-events:none;"
           "background:linear-gradient(var(--agov),var(--agov)),url(/bg/page.jpg) center/cover no-repeat}" + _FOOT_CSS + "body{padding-bottom:64px!important}"
           "@media(max-width:900px){table{display:block;max-width:100%;overflow-x:auto;-webkit-overflow-scrolling:touch}img{max-width:100%;height:auto}}</style>")
    vp = "<meta name=viewport content='width=device-width,initial-scale=1'>"
    js = ("<script id=ag-js>(function(){try{var b=document.body,c=getComputedStyle(b).backgroundColor,m=c.match(/[\\d.]+/g)||[],a=m.length>3?+m[3]:1;"
          "var dark=a>0&&m.length>=3&&(0.299*m[0]+0.587*m[1]+0.114*m[2])<110;var plain=a===0&&!document.querySelector('table,canvas,svg,img,input,button')&&(b.innerText||'').length<500;if(plain){dark=true}var s=document.createElement('style');"
          "s.textContent='html{background:'+(dark?'#0b0f16':'#e8edf5')+'!important}body{background:transparent!important}'+(plain?'body{color:#e6e9ef!important;font:16px system-ui,Arial,sans-serif!important;padding:18px!important}':'');if(!dark)document.documentElement.style.setProperty('--agov','rgba(236,241,248,.90)');"
          "document.head.appendChild(s)}catch(e){}})();</script>")

    @app.errorhandler(500)
    def _err500(e):
        import traceback, logging
        orig = getattr(e, "original_exception", None) or e
        logging.getLogger("auth_gate").error("Page error on %s: %s", request.path, "".join(traceback.format_exception(type(orig), orig, orig.__traceback__))[-3000:])
        line = escape(("%s: %s" % (type(orig).__name__, orig))[:300])
        body = ("<!doctype html><html><head><title>Something went wrong - Pro Scanner</title></head><body>"
                "<h2>&#9888;&#65039; Something went wrong on this page</h2>"
                "<p>The page could not be shown. Your scans and alerts are still running. Please go back or to Home.</p>"
                "<p><a href='javascript:history.back()' style='display:inline-block;padding:10px 18px;border:1px solid #3a7bd5;border-radius:18px;color:#e8edf2;"
                "text-decoration:none;margin-right:8px'>&#8592; Back</a><a href='/' style='display:inline-block;padding:10px 18px;background:#3a7bd5;"
                "border-radius:18px;color:#fff;text-decoration:none'>&#127968; Home</a></p>"
                "<p style='margin-top:26px;font-size:13px;opacity:.75'>For a fix, send a screenshot of this box:<br>Page: <b>" + escape(request.path) +
                "</b><br>Error: " + line + "</p></body></html>")
        return Response(body, status=500, mimetype="text/html")

    @app.after_request
    def _theme(resp):
        try:
            if (300 <= resp.status_code < 400) or resp.mimetype != "text/html" or resp.direct_passthrough or request.path == "/health":
                return resp
            html = resp.get_data(as_text=True)
            if request.path.endswith((".csv", ".json", ".txt")):
                # a download link answered with a short text message (no data yet) instead of a file: show it as a page with Home / Back
                if len(html) > 2000 or "<" in html:
                    return resp
                html = ("<!doctype html><html><head><title>Pro Scanner</title></head><body><p style='font-size:17px'>" + escape(html) +
                        "</p><p><a href='javascript:history.back()' style='display:inline-block;padding:9px 16px;border:1px solid #3a7bd5;border-radius:18px;"
                        "color:#e8edf2;text-decoration:none;margin-right:8px'>&#8592; Back</a><a href='/' style='display:inline-block;padding:9px 16px;"
                        "background:#3a7bd5;border-radius:18px;color:#fff;text-decoration:none'>&#127968; Home</a></p></body></html>")
                resp.set_data(html)
            _h2 = _pwa_inject(html)
            if "ag-theme" in html or "name=ag-own" in html:
                if _h2 != html:
                    resp.set_data(_h2)
                return resp
            html = _h2
            links = "".join(f"<a href='{escape(u)}' target=_blank rel=noopener style='color:#9fe0b0;text-decoration:none'>{escape(n)} &#8599;</a> &middot; " for n, u in (app.config.get("AG_LINKS") or []))
            links += "<a href='/alerts' target=_blank rel=noopener style='color:#7db3ff;text-decoration:none'>Alerts</a>"
            if _admin():
                links += " &middot; <a href='/admin/users' style='color:#7db3ff;text-decoration:none'>Users</a>"
            links += f" &middot; <a href='/password' style='color:#7db3ff;text-decoration:none'>Password</a> &middot; <a href='/logout' style='color:#7db3ff;text-decoration:none'>Logout ({escape(str(session.get('user', '')))})</a>"
            tb = bar.replace("__LINKS__", links)
            if not re.search(r"<meta[^>]+name\s*=\s*[\"']?viewport", html, re.I):
                if re.search(r"<head[^>]*>", html, re.I):
                    html = re.sub(r"(<head[^>]*>)", lambda m_: m_.group(1) + vp, html, count=1, flags=re.I)
                elif re.match(r"\s*<!doctype[^>]*>", html, re.I):
                    html = re.sub(r"^(\s*<!doctype[^>]*>)", lambda m_: m_.group(1) + vp, html, count=1, flags=re.I)
                else:
                    html = vp + html
            if re.search(r"<body[^>]*>", html, re.I):
                html = re.sub(r"(<body[^>]*>)", lambda m_: m_.group(1) + tb, html, count=1, flags=re.I)
            else:
                html = tb + html
            html = (html + css + _FOOT + js + _IDX_JS) if "</body>" not in html.lower() else re.sub(r"</body>", lambda m_: css + _FOOT + js + _IDX_JS + "</body>", html, count=1, flags=re.I)
            resp.set_data(html)
        except Exception:
            pass
        return resp


def add_backgrounds(app):
    """Serves the two background pictures from the 'bg' folder next to this file (cached by the browser; open to everybody so the login page can use them)."""
    from flask import send_from_directory
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bg")

    @app.route("/manifest.webmanifest")
    def _pwa_manifest():
        import json as _j
        m = {"name": "ALL IN ONE PRO Scanner", "short_name": "Pro Scanner", "id": "/", "start_url": "/", "scope": "/", "display": "standalone",
             "background_color": "#0b0f16", "theme_color": "#0b0f16",
             "icons": [{"src": "/icon-192.png?v=8", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                       {"src": "/icon-512.png?v=8", "sizes": "512x512", "type": "image/png", "purpose": "any"}]}
        r = Response(_j.dumps(m), mimetype="application/manifest+json")
        r.headers["Cache-Control"] = "no-cache"
        return r

    @app.route("/sw.js")
    def _pwa_sw():
        r = Response("// Pro Scanner: lets the browser install the site as an app. It caches nothing, so every page and number stays live.\nself.addEventListener('install',function(){self.skipWaiting()});\nself.addEventListener('activate',function(e){e.waitUntil(self.clients.claim())});\nself.addEventListener('fetch',function(e){});\n", mimetype="application/javascript")
        r.headers["Cache-Control"] = "no-cache"
        r.headers["Service-Worker-Allowed"] = "/"
        return r

    @app.route("/icon-<size>.png")
    def _pwa_icon(size):
        import base64 as _b
        if size not in ("192", "512"):
            return Response("Not found", status=404)
        r = Response(_b.b64decode(_PWA_ICON512 if size == "512" else _PWA_ICON192), mimetype="image/png")
        r.headers["Cache-Control"] = "public, max-age=86400"
        return r

    @app.route("/bg/<name>")
    def _bg(name):
        if name not in ("home.jpg", "page.jpg"):
            return Response("Not found", status=404)
        r = send_from_directory(folder, name, mimetype="image/jpeg")
        r.headers["Cache-Control"] = "public, max-age=86400"
        return r


# ---- app icon (the home page picture, bull + bear + chart, 192 and 512 px; embedded so no extra file is needed) ----
_PWA_ICON512 = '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'
_PWA_ICON192 = 'iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAMAAABlApw1AAABgFBMVEXn6Os6xpAmqZ0mppomppklqJxPhdA7jswplpFBfc86e9U6etQ5etMudaIlb2UkbF/pUlBBVoArXponT4UiaVwiaFkgT2kaPVsZNlUYM1IYMk8XMU0WMEwXL00WL0oZLEYWLkkWLEcVLUcVLEYVLEUVKkQUK0QUKkMUKUIUKUEUKUAUJz8TKUETKEATKD8TJz8TJz4TJz0TJjwSJz4SJjwSJjsSJTwSJTsSJToSJDoSJDkQJTsRIzkSIzgRIzgRIzcRIjcQIjcRIjYRITYQIjYRITUQIjUQITUQITQQITMPITURIDMQIDQQIDMQIDIPIDMRHzYQHzIQHzEPHzEPHjEPHzAQHjAPHjAPHTAPHi8RHSsPHS8PHS4PHS0PHC0OHS4OHC4OHC0OHCwLHjMOGywOGysNGysOGisOGyoOGioNGioNGikNGSkNGigNGSgNGScNGCcMGCYIGi8MFyYMFyUMFiQMFiMLFiMLFSIEFisLFCAKEx8KEh0CEygJERsIDhj6YzHOAAA6n0lEQVR42q19C0Na17YuO01z0kTNUVLAN6gIqLxWkFcVLAlKshWPottSiShqgo9ExTSpSWz++h2vOddagGnvuXdt2p0mRsc3xzeea84xHZ///PPjnx8//fHHHx8+fLi6ury4eP/+/fn52cnp6TE8R0eNg4O9/Xptd3e3urOzs7VVqWxubJQ31vBZLa2WSsWVleLKcuHFiwL+bwme/B2fpaVCYYm+6sWL4jL8rZVSaRW+B3ynDXwq8MDPqO5U67v12n794ODgCJ7jJghzdn4Ogl1dXF1dX3/4AOJ+/PgnPg745+PHj1r+y0uU/+z89OQE5W+g/PXaXg3FRwCVCv6k8loZfihKX0LpXxRfFFA0+N9SHgTN5eHJWZ48/E6O/gg+8GX4PH8BAFZKKwBh9eWaxrD1H/gpO7vV3VqtflDfOzhqHB0fv0UEZ4gABLy6+iAIPmkAIj/82cUlyn92etp8C8vfwOWv12s1+IYo/s4WA8DFX2PxAUCRBOK1z5Os6lnM2R/6U4LBKIqguiJ8GwAB37IMiq1sVra2UAugcYRw0DhoHB8dn7w9OTs9f3f+/vIChLwWBJ8+EoBPIv81rD8SCPhz2my+EfoAgFq9Wq2y9BWWnsmzAj+9+LxAqw8ywf9MUbO5heyC/sB/2tXBdCq8eP6CiARqKJESyhuboISKINitC4uACydNK4s+aBYRgI+aPxeKPyT/0cHBfq2G6y/yb26uA3149eHHAnnU0oPwIv4CiJ6FT+ejkSwKCNYcLMMKImAlwLO5tUkIgEb12oGw6FixCKS8vL5UOgAASCBcf+HPe+TPieaPab6gXCQ/PiUmz4uilp6EXwT5LJJnOj6EQrSRzysI8G2Ah6iFNTEF0DTQCNRe262BCg4aqARmkTIDtgMwA4eSHwyAHRDy38af3V1m/ybT5+XqKomP5Fli7ghrlNwZftKWDz8axGJWuITWgPZMSiiV1kQLFaaRsoM2HVyArEyiT58+Oj4xgA/MH1j/M5M/B0QflH+T6K/Xn/wmL7+YrFp6JXoqDZ+05YO/w0gIwgIYCVIJHrLn50VQQpGNeQMNAXWAzghcIPiiBvmiJiIAIcGQkUXAIQDAFnyNFvCeHVDzRPjzGvlTZeepnc/qKpodLH9BcWcRRDGFz6RR3FSXh5HAF2QzognSQi7P0aGIXpVtGSBUNjZ3/oM0Eh2wLzo9OUMEF+SL2Awc7ECRQUr+puJPDfkj5rtRLrPzIcePngfJY1IHiYNLbBE4mUol6JNsB6LptMDmwEQqvsC4sCpK2NisCIvqNhaxK6JocMUAPlAEYAeEAbgp62/yh9Z/zZSfHH+eyYNkIBNF8UVuI5VMGvhJqA/9p0aChFJcIpPWHsl0RxgSGAHqQLMISXR+JggoIiMAXH8kEAaAUwzAR5o/nDwo+hSR/csvmPug/UWTOylFm2QCJE7c8SSTSiFpNgnCsEDmjBiQnGAJuFZlDGpbikX7+wCgAaKdIovQmYIlkyE7/mAPBPKfIYGU/CZ/dPSStIdW3ySPhTnzSZHTSBjqY/m1wcAAhGhCIciKR6I06TnmR6XuLDo6esM6eGfmFA42YIrASn4EoPhD3rNsdz7K9Yj86TQRB5c+oYROxBOJmJGIG0bMMOIG/PpZnH4fP6gHQ1uDICBTQHe0QineyzYWYUSDxEycKamAo4EDCMQZ3DswAApgpIA6pW/CH8V+cT75/GKOPA9YIi9+IpVk2vBSx+LxWOcDv4lgBCGrASCks4KBXGqhsAwxAUOCnUUqooEzlcxUAwAC6QzureSfezb+kPcEAMtFvfyLC+I1iQtCHBAtnog9s8gcpY8NRUzpARAkhUgAYYG0wLYsQc3OohrmRaiDN28lGlyhGVw6rq+VAZ+dmA4UCLRL/lP4g5lbUZxnXuKW8jsmc+Km4NFoNGL/RDUU0IMoQREpjUpYhIgiDhVS1GKHLwJPhEnFMZYHZ2eSU1w7rjkFwvVHD9rAALxvkV/WH/jD9CHnw+RHx5NM0XLC2mvRYyRxJBKOmA/+GmEohZBhIAZxrMoSMEHiNLvEyR2xCGsccEU1lZo2dVp3dekAD3rFKVzz7RuMAHsgf53S/y1JH1D+4vLzFyQ/5pvww9JEfnQpuPzxZwYxB0QUgTsexoPYGEQilmC/JAjImrUpQ72mWQRZJOkAnCkndjq1hsSaAKD855SBUgjD+kXLvyH85+CF9JHlF/aQ0T6L0fqL9ErkEH/m8N8zGscsglBqMInENOL0qJNFW1QfYFKxR/HsxEyKHNqCoQQ7QvkpgBGBNkX+oskfkH+B0gYSn8kTM4T1RBWUciY05w8EA8FgMBQOhULwi0AgEJwDLAiBNEFqiAuR2BLSSgc5rNeYRS8xOa2YhlxTnuiErQA0gAoAD3qKFowZRH1PJ3Cb5Q2xX5M/HHeV8ZLPZO6I7GEUN/Islc1n0/OJZ5HwXOSZMZ/OFnLpRARwKBBR1gO4LVIC+iPNIopp7IuUDrZEB/uvOaWgpOgMrODCgQbwnlOIo4ZKoVl+HQCIP+z+CYBefQhPcebOLIg/AwKGE9lswjfodjoH4Ont7enp7cVfOZ3uQZ+Ryxlh1AVaRFSsgYmUFIcqCR4hWFYIwJlyjUbRgD0Rh7ML0ABZ8MnpW04havss/xbUX6iA1X+XiD/Mf5KfAi8lPOI3iTuhubkYLHvA4xoAqR91eQDLgMsTyOYzseDcHPulKMY3csFJZcoSEZQvKokZbLMhUzRoCABE4LiAEMA9CAxhdRWBYf3L67z+Jn8WJG9LsfOBqMWOJxyeC8by6TG3c0DJ/rinp+cxPj/99FNPD/2HoBhwusfSecRAajCtmaMaWBizqGDTgZBIpdbHbzAWoBk4JAZLCNuHApItgCNYJ3/I/RD7afVx8eeC0Wx2xDXQI6KjrCA6yd3zX+aDSBjFgGssl40glaIR8qlxQ4U1NISFBYVgZeXfJa4yN6HIrOqkiMIZBQOHTuLIAOocwXZUBOPia4myz0UJX+Q9jYSy3blQOu8V6WGhCYGFOP/V9vxEX4MYJvLpuVB4NhKLEI/QIxOANCGgePB8mepM7hhtSWotAI45HjvYhUIIY/kpBdIZEGZwtP7K/4D48xx6UfxoNByM5FNukv5xDxHnseY7Wq7T2feQnx9sIBiDO5WPBMNEo2dsyvMIgS2ZixxYQSnRdEqxz1YgdowAyAMBgfbQhe6SAW9iCYkRoLhM/MlZ+aPMNwo/vRByDWjpWfZeYLlnZI6+LB3/WZ4nfX2ApQ3DgGsmHw5JYDNUREBT1nnRijS9dDRAO8bi5u0x2bEDXOjJiW6CkgFICUwZRFHkp8pR84edZyicD7l6UWYlPVro0Mz8fGzOP4mPb3LsqTwKxsOH9wQDGUSvKwQQosqfkh2gO12gxAgC2ooYMiVF2ztU5Et9Cdnb+ZkDXRDFgIP6Pnug7S0mUGlV6i9ef+GPCl7RcCj7zIWiw1IqSnjj6XhwcmICZJ+iz6T356fWR0AIn36iv+uKZ0NhRoAsSqTSKqKB7b3gOln6XVukgtpBHWv8N6iCM4eU8QBgX3IgVcKDD2YHJOmn8AfrLJA/mM66e0V8ln5iPh6YnJxQovMzZgcgIJ5qDPj3e93ZVDBCqQXSTkU0YhGZAVXJYsc71RrZMZoB9OoAwBll0ZhE12tcRFYkBS1x/Q4OdEHi1zzxB35UOLI8OKDFB5cyCdL7JqemLNJP4KcLAI3BhDAwWIywEphFWGtSsa/N4CXb8ZYublRCARo4foNJHBRh4IKQQGTAmAJR/4eaPyr+Cn+ioWzU2WOK7zEMlH6a5LdIP+G7AwBjEAhIpB5nLBuKCovMvGgRnSm8R5DEFFSwzbUNdbrIETmkD9E4EBe0wzkQlWBkAWIA6B/QzMB+w9FlTy/LDh/nYDoyiWuvxfeBEcA/vgnf9wAghicMAU2o17McCccwPWUEyCI2A13eYNMUOcSVgTgih66DJYvGJE5CGKZASzkmUEbiL8gfmk/B8qP5ovgj6dDklF9JjwuPorP4Pq9v7OnTO1VggQBOrMeZnp8BO5C8KKXKAyDRsjIDjse7u9oRnZw4KIiZLmiLczjKIcwUmqrfJMevUGFEL//AIIo/rclDooPkEz7vxAR9xp4++RsITKSf0BLGCqEYN484LeJehYSzEnGI6kvliKDAbwIAckGSxekqkop4lQJltPxGNLzsVsvf6wbyTE/7/Sz+xKRIP+H1edUz8vSJeu4wZgUBLcG9HI4Si5Ip5UzJjsmVrnKFzI4Igi4mFG9OHCfSiTNdECjgpYQwVMCiCmBgAJC25J2y/I+dgfmpaXj8tuWfMIX3ese8wyaArhgIwc+EAL+tsxCLaDNABEgickSUUUhejXZMBf7xm2OHKGDfdEEb4EJXqAmE8kN+LgqApQnPp9F5ov8B5x2YCmjpkfvIHJ9V+g4AnRAk0RAlAI3S82Fs6yWlV4F2nMeG44rU+BZHRBmRQzoRNbsLoiSOQoCEMFwVI5wJDAh9BgLGlJ9Xn5ef2aOFHxvDfzoBdGL4mXn0UGx5IJAOUx8VEWB1s0gkWm53RPV9NmOHvMrmLAje4kkbGi1Aahi0YKp/w9mJXpa/x5WD5Q/4/Wy9PgFgEV89XQA8uUMJRCNQrS8bNkwzgP67xOOSckSoAqpsGAAVYvu7mEdv6yQCQhi10HML5EHnMcSHc94epn+vJzsNfQYyX8V+X4fwI/jpBqANws9WGsF37/Hmwpxaq2BgcUSqyaL61QiACjF6F1DZ0i5IqjBVw4MDimj5B6YTUwH/dEBbrwYwpuQfHRkZG8FnqCuANgw/M42ePmQdAIJZDsjptJQGklCwI2JPWn8tANiEGQBvgoAk7oWUMZJDwPpHspMkP9A/Fsb198v6+xCAz7b6IvzIyPDdAJ50U4LSwWQ2AvFgnl1pjl2pFAZS2VAswAYFAKC3GSoIk/wSA5hAnING04Felt+ZwzaVdf1Z/jEBMKKEp+duAE+6AFAIegPpqFiBxRGVimvMIW5QYI/oqOGQ1zFVaUVwHQBBQFxQhi04Nh/V8kNjhxSg3b84nzFT/mF5hoYH7wbwXQTR+Zg4Is7plkwzptKMekSQTxw5juhtQI2DQFl8KBbyKongEJAX/+nMBwKkgGk/+x+7+ZrSgwnD7/kkmesm/89Pv4NgIG8gh9gRLVKj60WRPOn6Bldmu7gfp9FAACw/VTK6E2d1QUkjVnKK/AVseoL0mP9w9sDrr5cfhQdbHh50u10uFxT18sCCtwHoe/I9BM5S1EBHlKHykjIiyOi4zYWv8XknCAGAtGJXmrmqFSRZkLggI7rmxODF64/80QSilFPJP4rij3i9g24XdxaxufhQP30osbn+fff6fn7SBQAhgFDvLEfNnE4yomKJe0QVM6l2gBfdUzYsQWD5OReSi1xGzseKbqrYHw3ksOdMEYADmNX/0Oqj9Ep26qo4H9qevj4F4eeHCOBuBI8euYtRigWclKqUjtOJCrmhGgHQUWxrY33DEgQgC6I+9HwcHehjlN8IBYOsgGntgJT3HwWf6R1R0jtdbrdnCPTBgayPeiqCgbnEGvgegp6pTFw5IrKC4nJJAGBSLW1GR4PbiVzLl6mSkUJsgU3YMJbQgOEbTscCoSBKPy0RYMLif4ZHfEMupwg/BAoZHhoaHBz0ANX7FOn7LBC+BwAj2k+wYAVDe9IlCQUlayyr7SEAKCV1FEMGSS8opyr5aNnJ8nvSgVAoaDcAzZ9hEJ+l90D+gKLzQwCUGWsMaNICoCuCPjHkclS6pcQhLI5XV80uHUaCPcfBPgOocDeI9pG9sCggURikxuEjV4HlBw+qPBAHMJTf63WT+G6WfmhoyASg5BdVCISfvweAEMCaDeYNAsCdxhe4McqMZRyMHRgFdnU3RVViZisikcUIhvoMzITQAqCEIQVMiAfCzGGCuO/0jI0M8WPVQJ8JgRA8FTXcE4PuioDNoDcL4RhDwcIivgV/XuRtXeqtGVFI2kGVLdpSIFFM9VJSqRgRCEJjOBIiBfglhKEFM4FGvGMsvnekTfo2AEIjBQE0wG71LgRIovWYAKCkmiMBcGirIhoACh1QLbYlDFotYRTLqzwukRvllq07GxQFsAtCAnknSP5JjxPJ4+1Y/S4AtD0jgIf430+tCDpJ5M0l5OWfTknXyutUWXKn2nFgbwdBKVPQADKp2NoAKcC5HAizBQdMF8QEmkT2u0a8Q13k93QH0Pfw3g/w/Hjv3r2HT+4AIHXywEuDkuqsAlDkukyyiToAqCsAZXmlqvrRUE4kSm4y4J5wZA5exDAAsQDJICaQPu4JyNu6rX8HADQEcED3EcAP9+/fb/OlNgT3/vWvfz1ylxIZsyoo0hsbLCy5z7v/2nHATnSHMtGXq1SLgQlAPxcYZOR7MYd45M4H4S0eBwGqgnUI8yJ9Br1DmHra5Qfh8enrfJ4+FAAA4W4AT/6FDziPREq1GbE0XlnVfV5Mh+oKwBa/VAUbfs6JHJqAUXaJBwrBmyR4Y41BwMyiMQSj/MD+4fb196iHeWNXggngh3sP24ygD8Xug/Un+e+B+y4b9N7Mnk1Qg6tKFBIGyTsB7kjnqZsFLpgU0AP9t3BYgoBf+SDsoKD8rglO/bvL7+Es4sldAH6AP3tqIhC51YNJXW+G2ozcILIBwNK+hgAok9tQb+U5k8Ni2Fh3iQXjbgexYdIA+iCwAeS/a/K78hOAHx/eqYEfwR2ZAOzy/8wpgGs9odOh5zodYj8KFOKe6H9MAGYilKIYBq4sQXsIOIopBcD6T6L8U8MdADyeNgD3vw+gTyN4YhG/b+Z/xrgHksW6TN4dswZ4/0S1ijZQp1waUlEB8EIDSJTdtALOYigiDJIohnWM1+t36fVnADbj/WcAwIj7MK9gAGwAsvz/MzO97KQs2F1OSkKnAGBJwFZcEw1ARwhzadiWyAzCPSnJlwNkAaMpWP85NuFpTqSxiTgN/t85wSWYjUA2+d1/C+BnE4EVgDs5E06NUhk48DKZFgAvpLliZtSkgaraW7aq+xHZbGplkN7ADJRC9Do7ZFYCGASmPCj/mJTAdxHonwB4wiyC/7UBiIRKVIn3DC6n1Jtj2cLCGoCtB3VHjfYWVJQGivhWIE8M2qY6+JEnB/sywIapFpue1p0IMIBhr0X+oS7i/xMAYABkyE8BicUEojOwpSXnoUrQuZ3gZGKpYGbUsnfCUdfvNcoQx6iaoUwukwtzGy4fpu0cIe4GcRAAAoEBuCdHRv9/AHhKJHraZ/VA7mQI1y03gK9we6K5zEKWMmp5X6bdkALA5ZhKphFAasONffRHrmIYd0SoREgA+IFALv+IakPcyaB/pgEyA/E9YsLJAGyLgrcpLmXG0h2SjLosAIRCqqnILS16L5ZNVph/gUREAJAXklJsyjng9EElMNpmw20uyO1x0z6J+1zQ3wVA+/8n/uQwVg3DyUAIAUQSAabBdlIoJAA26FUNUUh2GJMNU1ORyrFcJh/kv1oiBcwwAOlGeAPggdxTuo81dIcTRfnvQc4JGQP838O7ACjy9w1HJyeCyeRCMhoIzSCAWLjEHArmMou6KOtKIdlfyT0tAJDaZga5gUHRWQkDASnGJsfAA01xJ8vKIM9o30P3oA3AfUw5Ke/88Q4AmvzuqN8rr2sDwRBqIBILF0SMSmqB+3PLFgrtIIWsAJBC4kVTFYYeSuB2RDuACdihMjA4oTtxOo/zjD685xpqA2DG3DsCGYvfO+Ce9uL75ulp3uJIGogl5npwI8lAJZWlnXR4VMWiAaLQblVt0eX90QRAMehlGHbVzGIgMzOhScihXdOWVqJFA1YA7r8HABCYPWhUXtwjMs0AWAPRWOQlm2Iwb7bnzFdNd1Mos+7mSrIQsWjATzYwEXKTArxdADz8vwaA4j/0BCfBrblDE1oDCAA2c8UiRRFkPcN7GXV3jikEAGq7OhCbFEpVnQw8FRMAQaUBWCZYLT+9Dmiz4f8lAJffNzI2Dd+UNOC3USiWYj/krKYWcSuj6YUUgO4UypRBc1jJ4AZ6O4Umg6AAz5TX+7ca+Cc28OP9Jz6IJ15KTdyhDgrFYwWWpJzppFB3LwRv9yBmRMl2nOVIPGZ6IaLQZAjWasr7/wnAvb5ZbMfDg1YQQgoFTACwly6CfR0Mxnl+zbFi90KWSFzW72byoAAPFfPuZdhljnHA4oX84EPdASuA/zcv5BumVyEUW8amp/wMQFEoHlt2U1nuARXYvJAOZDVLIMNcCANZpsqwJ9O4vQP2hpqBbHIGTXhSAIzajOAfAtBdCQLgFwCTg8ShaYsGcANRLD0pRpD5biCDbJQ3OdEL7kyVosBAIUb7m2YtuRAxaBp+4IR3rM2KPQRg8O8AQO72YxcA3mnikF9MQAA8Mwx4u4WRYCfz97kQAYB0Opdd6yUT2IwSAJ3MQTY67cWFgop+fNxrTyWGRkd9EAdGh6wQOgBAV+tf/zKjgAUAcsjrnxIAcxLIjOimE624d50B6I039nRazhqWJJ0uxGhDGbS3cYecSqeDaAMh8BYev3d6/L/7J6xWPDjqgXdi0PCEfw/eCeAJpz1dAPgow/WEYAOJVQPwghSsGLfiGEs5TqdLJTuFapa3GyqdLnl7lA0baoMxc2gy4oY8dNI77fnv/6ZkQtUDo5C3QcoGadu9e313AXgiecOP9zFDwn/dczEA3J4GAd4dmRQAc+SEYBcgvuDC0tBXynFFZitogELEoU2xYj4ptrDpoW3cQ/kY7tFFBUhXZXpqDpga8I1rAKKBQS9YpqRtP5iGYANA7MG8gbDeu4//egg9bWIQvG8LwLeem/LDe1DtRXEbY2GItjN7Nhf4HQfYgNmaYw3wNo+yKurz2aqLtObPJhSAubC8nAFTc4VMAFoFo32WXkl3ACz+Q/foKJY53J32+PiFMm42ghzRCaHGb8kkEEDWT3x2VbP8vp52TPDeMyzq92WjjaUvtJSpkxeF1wsA4FmMVTDHVkw2zACmrQm1FYDWwKAFwA/3SH4wcs/gsHd0Fux91uf3svyoAB/mWN4Ayh9UNoz7bhIZ9iiNjC0VQg1wY4vOnCsAsFe0kCcA4LnWcP8d7NOF2k445J8Bb+0JTFgBjHQBMHQHgL7RUQ8EDPC54LD6fEP4Ql8DmAYrHgxNBxSFGIBhcFrjrGcRgOrMwYEINAFoLe6xBqQ3Cuc1CkvZquQfuE3oGYYy7MzB8Z6AP4LxcsoCQCHw/gMAfR4WHx8CQPIzhYBDUyOg3QhpYI5OOyGDQALJy6rZtmS0qrvT+v0GbXUCI942AdBOe51MTMfclDTaNNAFwGgHAKjI3KODWn4C4B8esTAI9iw7CUAwwAqwa2BgJ7dk2X8pL1r36QWHnDmh9wOogVyFlbZp4GbpGBsBOVJ/DAwt8L8CcO8hLX8bAF5/fOMMy4IOIsZelFJROuyXNDiSDVRyvNvA7E6TFzp4LQAqZbZi6K/n1yh6OytGije7YiiDFxyggTgACCKAcQDA71ipM4EC2QAMdgIYNOUfFgDKAhhBUACgAsiLkg0bFXIpA2s5rIhXrS840Igtr5g2+MwD5BIltvttI8W7veWkUpABhEwAOh/qBIANik4AvPzDdgC4yRfbTZBmueLTqADoSRCDcBuysc0+sZRfKvKeoTK9puQdN/iSjzcLVXQ+WlgqEgBX1aC9QnhaYxYoBAj8zwBAxAJAIegCgGtkC4ChuwCQBYAJRBCAP0B5xKwc6kAALgJQUMl0GSnEe5725DVrlQeP8Ll5SCZMACk670CHxahBjRqI+MYZwLhs9EAVtAEY7A5AyT885O8z8zjc8qsAPLNkcnAyCParGFUGsMKvWfWJIPWaVW863jSbiyaFYLcTqkA1twKogZnpuelfAMDcxPS0VkE3AINDNgoNmfILAMgixIZp828YNYAmMMM2zHuQFYXWcCO+3r8LrK/LVoOaOrrEgQBi8VJ5QAHALdOkAooEoUACADwD4eXpn5CdZv8IgCk/AHBBHjciFkwWMDVFNmAp6Hn7q7HDRlzm3jRvNdiR0zQA4LW553JdGhN5jgPQ1aYdf5hNYDDGWIYUMuUHBNN3ABjqBDCsxcctdcPuEa9YsI/l90M25zLowGtE5RG4ZXJb3Gi+wK3psgZAu1XUAAPzFUEhL5F420jTsQc6NMZvaeJuOwAVjjsBYI3WCUDJDxHMp/jDp56goQhxwB2XKBah84m4cTEpYbUKyXRJdu9uqs0qasPTru6woxvK1/mvVJIZfW4yQrGMAHhsANgTtQMQtlh6owTAIv8Yp9FeLf8UJoqeOPalwxKFaetogsPqQD2n3m5UbBue6ABilTcMcSgr5hoKAOyZQzOO6bIsBslcfzsALO/tANTOiWHK/H/gMsc7pMQfHRkzQ5gGgIniYCwoCqBzcbjfKSV5QSNXtKWiu7SDHTf9oQ38pvI53G2Qa7Ld59XZsfgzbq7MBMMTdwDwdwfgwX0p9/H9QJ9l+SmDIAAYgX1sAVOYKPrCKhGNUxDAfZc59onNnHmSZtvc9Idbp80hDKyCfIMLmkCeZxckDLOwBE/RCcDbqQHiC2TZvlGf5/5DXOth+/pbIgCuP7w9RHqGzFqMTBgEWApyQdPIcUfF3DJH2y5x4+u+PZsoLVWppOwZLaVwz1DSLGtCQaMDAG2ca9OAb8h8fzzqvv9Q+R9ZfSW+12fK7/fHoKQ0gpLHSRCAn18api1LnmqBGQQbXzdlrw1tPW6orbvbvPMVABQqPi7qyyneepzg44eQTwTh8K0NwNw47xu6AwBAQAAW9lgB+DiEIQDciwdOaD7IFhDjo0A4u2Wdi/rJzYJsPd6QvdP7eJJJbf6Wc+jcHFp5mZQyNJXNmAe4SQXxwQ4AuO2gHcCw+XgZwEjb8rMBcwiArfyB6TDacDzELojTIKRQUgr0FB2NNl8R76IJ0/Z7dKQ0ymOL+3OQ0BWqbDf1FI3ASCTlADTGY387ANo71AHA3AaOAGRLPkvP1ov2O4En56awpe4P+NEEAjBCg2JYnKbH4KbR5GtubFWXrG1dzIPoJJbDegqOW7zwvn6pwa3FtYx5iFVOoIcMZ7sG8L13VwC8Fd8LRowvZMdk+U3/o/mDDdFpNIF5sQByQXwGJcPFyUBjCaOYOtMKJvxaHYBoNNQ0mIp6TbDU4OZusKBPIXIwAABpdxsAeG3cBYB5jgMBjLVJT+bL8lMOAYXwDFbEqZBYsIHDMnC/YqYQ5E5/c2l11X6YTx1B4YFOGMu2OZa9XC3UpL2+neEjEOKIEMHsRDsAPEDp9dv6Qr4RfQ5oxEcArOSnAkBlcMQfUIABDJqGQ7kqC5rnE6GpirTXXxdQAZKI0sbpPTxI5uCBKrU9mUcoh4DWkgwbrBg3DumDuFDZzPzSoQEEMGt25u7fc/tGzMNMGoBXkYfZ4+P4yy8EAgFgkCsV4m7WMzXhAABwj6ontbayam73o3NkfAzrjTnRRu88K5WeSza0naFRPMwhNoOZX8bbANDR86DrB7NfOGKeZxIASnhVAMvyQ/z1i/zYcJqf41I+oQ/QZDOSCb0umKUMzZfY5yPFjlOZKMF12dYmx4IlTiZ6jIIe5qEQzLYBkLN8E37uF8K/XMO+MXUUEXD4PD8+9HktnpOdD6//NPEHOikJMGEJYeiAEmpqEjbKH7EJtNVifKi7y2FQjAWFurzd3FZj5FKGjHFqA/BMnUacCM4G/6fvnjvpD1rPg+Ljck+OifyUvE3w6cspPMjLL2QCs6NgwulQNKJjMB99yGyzIJ6DlZLK437DzX489OwNnic+5lCghtqwI9oU4PXMoj4NmqAeUQcAvxzmhuIsCAD8QPYJr/VUqNfv585D+/L7xYCh3ZHCdg2LLwcp+Rhfus7ve5+VLcMlqrt7+zLl5sRxKqNF92TnEzuiUoEjQU+mkFUTJWgggNEFwPS0UgJYsjvoFUHB18hnTHhvLr7Iz/YLx0Ji+OYwHWb+GOocJYyCW0rxVoMGmEB5Q1cCdIwPFdB0nKrZlmqwKzuiwrHssqhm9EwPNoNOAHiokjYSKQATstg+y79Rdt+kACD2419k/oTIAvwx1Y42Z0tkqiLG8XNxQds0bYuCAE4uBA2c0nC/A+2INjdwE3Jpgx3pwOuMnqqSxO8e7wCgTpXBJgQEEEZRJ5TQGoxeew5d02r5sYsSSOBb7mxYBvWYx7lzmToTIbmhO6JUzIsJNwEAzUclT7qvHBG96yg0+a8mXtBcm4weC9AG4BcksZ9O1kxNRAmAHsuArt6nfm1KT+SR98HyOgwT6ahl0BCf5s7lXiR4GZsFc4PHrjkf5i3OlcD5eGo+JzsiemO53HDzbq9aRk5zpHkwRrwLAHoH7vdPJAHA7IQ514POilqeKSldEECAzRcVkMbtO2nqphs0ZoiGeeK2qzpvXXU3ijznaUcfQjxSkz3OacDfMXvS2u5vVVXdb2Rkp07OOtoGXGk7ANoGQtnA1CwDmLJMyNCiy+Jj6jAtoLGPDt2yFG7Ay0Z4qERSzh/yAEnZtbSwUVKbXW0uiADo4TDsiPTB+uIZb7scrGQt04WSHQDUGDbcCUIakDENhGJKpBbRp/ym9EQfaLiGYrj7hYYw2sd6wA/dlm2XZ89pJLVYgHJBb3HgH8wXMoc0ixnzocSV2ihvfD3I5nPmeBX4Mb9Y5B9/hmsYlB2BDIAdq9+UHH49jVELD1EHVOgNhoj+oTAUqQMjqYihhubRYBUcFZbPNni302iN0zg1AFa5IBzVBiOqYL4NjDfQI8JkxuX6WrHBW4+95ZycKlMs+mV8fBwyuv7+/tlnM1joB2UjgmhgmpzMlOXjZ+YgAL/4fmRPCOqXFO5AzYUNaQOl0nrkX648xluPwQLKuhDTLuhEDUjCEU/siHjK4o60GVeabt5931hQI554viXo4JdD4BF0QVx4soCaFbQZJOT1BMQpBVhiLXdAvCYtPpEHDlVAiZp1kQHELf5HHYLONvgElft4Rc/trGr5acbWuczYOuF84kCd6sP33htr/67w9vvJcs46JAlZRL70kNYuRE1T2lgKRhkVg6ZXsubH/N2g8p1zOPMvlMNVyHD+I/yRWXmgAB9vv99aXVPzzPUwc3ZBNCSMZmWrSaN7atI0BoOVM3ZiA40Fc8yWRDQE8AuyF+IPjygkNYiA8ihzNR8cwEjcn+O/lcUt8EnOoDV/sjwycoEoDAo4XZE6pirDDNgF8bxIxyVPKzfHbNWwS7dNk/7WNvgM0NB2TqaUKCUIgBgegUjLfEtEMMfnXYNBE4VFdMX8kAy/jGRAh06c3MnxV/jDG9Vz24NUFfZW1ECPqkwPxjT0Lc0cPWcA7zEWsCfae70Hrd7fZMgKqwAbwzlz1BnVNwxgdp4QpJ7NMYa5cIgtOiTiWj6hQEg9yH2Y8heKp0R+yp8TFv7TLQxVPsLmPlvZsEyLrMu0SB5AfcHDIuXCCo7HOq/G4my3l3OpxoJlWJsRFwAwBZhk8KfneNjlHOqB3RL9w3zhD6oHeD+npqfOpf2EPhGTEXlpWX7iDxCI07iBumoF8RuNvQOR/4SHvjqu9Mh1NgNlx/TOqXTMxX1PprSkhw0Zh62UcUgUgtiJXsTpyUXDUZmVOoOfORS37UOTU1l6aDBFcniC0ZXD+btJnoikh77iBRFFzKOxkjkubahZ+DAXSRQgE1MvaN6oGjmtJu6qcIaDVkpNOYrYXFQD8+K3/Q9aafJCNPIv78GjiLE09hNwgyazaQbHvc7Q0NcQia55j3VjJJyO4fFjTx6zh3ky33g8nuZRlziWKnfMLnSgWbLMDd6zzKyV+d8OHtqMAztl2JbcuUEz+zfW6gE5DFpfYAQgv8MBCIzx8V8MnLoVy/vwNJwnPT+HQ19nQRGzYhHtz6yM3Q2n0nSA1Af7kXg8YSoVb93e/JpVI2tzr7mS7AnW13jY6K4lhEkIoAnsDpjafHXBQ4NPadwZT1pRMztLF7wSPZk1nLK/ZKD8iCD16hcaOZ1MxDLzuJpOby5F446jMuZYdEFrTns3eHhzJJzK4QFGoH86lhTnmUq1+h88mHmV5dHTS2sZ+qGPXBcrZgjeqyv5m6d6gjwODZabB7i0geKS7Jiv3YCkaFcORDdwtAPJ33/7wNF/E5dp99hxyY+SRGPZdBRbsxEefwyM4k8kOhulndyw7SWSxsmegHc0T6VXAufIp9KtB7guufwiAcg3mLm9VSoCtnnMpW16+XueXn7t+HBpuTqhqQeXiyFvVlYbo3IkvblQzNP63y7cOBzjv8ZTcttA0ohnM3Sm2zWUziWotxaV6dk8NRsncmJvOJrIpensvdOdycaF/DjA+uaB4wEuTcvA84bZposMuMfbWOMagO9R2CMDaJ6Yt4kggA+mCiQg49zLOidFwKKVCxel1Y8HG5kW8+fw0OFwHbZ+jWfTana5UQjzsXT3JLQS4rjgem55lF6wRYx0Pu2TLwoXZPg6Os90Ctb/Qetbv8Nz2zpcAQMY5DkWrosSzMDY2jGH44H8b5UB4Mz+6yuH7faEE317yH5NTb7cWGvIWIZw+ZD5Q9o+7B9vzaZ5/jc0T+OpQpSnSjjdw2FwJmkZ6UmNnhT43/Cw+vNoIWUo8dMQVpA/rdY4LE2/ayi7tB2VORaNNYrAOzywud5+hwJdoeCQC1zECk5l7N+Bvn5ja2ujKhbVW2iN999kb1ANQ0gm942RxgyVpzgbqUJqUEZLwMTR0aCRTGMWmJmPBUc9MgfZ6RqEL1ODRbF5a7QOUbEPxh38vFgr9Irf2C2rGpLXXzzQCd4/cKHuH7DdIAKjRy1pXV3e/a2eiUoHqoetxUL+xvCst+jn9beyaX0FATIp/yLscTktk0lwPozTqed9eMKFfIql58Qh/iusxNCti77blrv/wVCrygp/NHi2ivyp/rYrnVCswo7VDRB0nw4B4FuYhESnJ1Ke7ckdClhiVlavyKiwNMjCrsDs+mG6xWv24DCjrm5hCED0QnTMMh1Gz1lxuceiBeBOQl/DAX9ztmUAfcaNlhudw3rr9vbwtQzScV2sCn92mT80aPe0qYaWgwFffpBbUK5NT8S3eMkAYe1MVy+4wQfV6RJuLSVvaty00J0a+gIX5VVTueVCKugd8tCEHpqy4g2mloo5pg5yjq6kgdOCuPQPDm9bxo0bf7GYTjfVT7pY3dT82VODgk8tIYzv0nF8UghoBDjdA6RngJss2jhWA5LewXCH7A2q/MH4N/ipN3inQ5z6sHTpjygilVnMw+6YZbn1As6Wcsc8TeJT1gMDzbMP0CtAbnLICG7T75ys64E3NIRn57fdGr7Nk7n9J2LAF+alXnKRzpXEM0qKMKdo2Fi0s1FdUyOqzopLh0CefnTb8DNvfr2B55WpByo7M/peCLn+RGxWVh6TtnTrMJeDb/ANSWQcpkEZ7kMoIsnaeteqZVz/33b5ZjWTP3wNzQU4UL6NiQD8QVd58Rz/M6UDFdCo07KzdrCgEBwvoh9qfSN3Otsax1Ucbxk5dYEUCZlmJOpCI30jk1zYBFo7dMHiu3kV1m9mF4uHrVZD1r936aC8U7Hz5+hY3wsnt0nxVUZyG9YV3YXyXs8BV+GAJlGjDtYaSUEwsLP5qt9zCMGz31VoDbHzgxjKVxN0uU9K3yUll3plc6C1OPrOFrlkIJEL6GO8LA/I+ieP19SlaiZ/bNcAXV+x/J/M67yurvR1UtTqamfR2vGzXhmUt9C42creYDAwwBs5xrMgxtBhdpFuI6O7gdpv9FI3ki3w1T+5/v6bV/ANXC2MYd8QS/9hNTsggwSfsfyc/9j8z7lKga75Nq8/QQOf9IVqGsGJBDTyRUyjKiLICIJe7++LBcyHVlpgzTOtNDglWEG6wg5O3RhpvA6u/To1wJaGP8ke/hq/QfaNowdqrcwAg+Bj3DRH1XfPkPy7vB1iX+Q/eSvT4ikAsAfCS/kceCei3OglOYUZkmmc+R7PUkUEjSX5GT3ud0VYtvF1ljwNv35wk8ZLodKHN7c3h2nup2KDFu+2y0G4Q3CHN604ePx+Tsn7v5EKmES//e5WgxyXGmvKf+7X5TY1ckDEH7qMTN2L+LHtUkG8VO3SyiKOaKAD6lvvlA82BmjfApjy6uubcaNAibURh/8DFwiVbLblgX7dUAtPJBu/vnqVJii5V4evkDnj/a6bVx7Me9h24Z9bA/6u5/Y/RZrDCt97oFJfk/vsavq6BODPiay/eakg3CkoAD59YldksuhcfJGMQ8YdRTW81nFj99SpBqYO/V5/hf7owW3rdpyyCnD3hx4x6Wx2/SY7PttqpSEb+nXGPX6Yzb3CP7lpIXtQY+TF+m+KBePm98Fe/J6P0UtXN/jmn5rKP+nOjbPTM7gTES8ig5ClL+TDax0/MwJxRZeXnQhUibNL+2MhuVYja4vHhZUtWEg3htMbKJoLadQIpgWu1qtxEtB1k17EsAEMMyiP7YesmVC4mUg32RenBTUGF/IHyP/pHji8NofX/w200cX/EH+uPtgu1kQAeDHiR5UUmSyidzfojCi7xq2B1epW+QpmbvUQjXrdZ/85nOXsenEdIvRzBPAg+831oL+1grH6AUIxyFfy/1PMADRkNDfxBw88r3abbpqijJObh6428M4cubhoT7WAlP+5uNDXCbIB/Pn5s+OzQsB2cGnxpiesAwgIjT2iESlh7f3CgB7bPNncvxkH1re2cK7vSmEdw8KD9G0BhV6HJAFrT1QLLHV6fRbYQ+xPF1sIqQIx/MxnfreFd2vkPDl7s94leC4XYLVdC/qZACCCj0AjvpzPZBHlpidSo4El8A1Tu9WNgzMXKYFGjod/hxTypliErWrFUqF1W8Lldq9jmLudzR4ah5B+g/QPgEzGLQCQNPwGoaXLzRCPQMfld50dbDD763TtEu5FwcnS3flDBmACsF7QqlgEAPQNiRiVyRuhR93auPJZRpcHf//3YhF2kqwWwbU+iN9yiEX7hNphfbG4nnU4DlEFmMP2f0MED24LhfFW9SLo7DGVebWxVaVXqHytLNfveMmAzn8sV4IigM8E4Mvnz3exiEPa2yYZAiHghstude3kwNVjQvA1jzeKcDRhEU2giD6pgrS5jS8ebrWyLZdkGzdb4+hCZ1AD+Y3rhs8Uv8fVaJbxDfYuLf9eg/sneNmJzh8s/ofXH+UXAKwEYdEHbBXxNb9kyadvzXs29/fxR4ASdj5EreP73SvvGuVicctQsqIN3N6ixznEX/Zj8nqziNF7q756ePv6/XO6uUMuYBiIXu1UqHLH5qFm/1u+gU9dB3ptXskqBvD5yxcF4LNVB1fmPa0YlOmiXwlq+zXcVYFKaFzQDQQ9coGC07P6vvHvw8N+dDT7xZdriAN/3QJluL/d3CKs/f7+/Hqx8a7gcfbw1Rc9dPvAVWODrpJVtS9FrzdNyh50/mP3PyaAL6YONAKd2Z3DFR18U5wqldEdceeu8o4c4GMR41Gvc3C1+Q4sunUDxyj2DRWoNiDpLmb3Pf3jh4Wb24vmyqCz95H593rdzXcbcospvkBVxXuTy19Vf5kXylr4gwC+CoI/bSyy1Gh0VRxBwNwIiUQ3PgKRNrev9t10ichjfYmIy2O8fvd7o1Yprt8Wh8ZbN4vrWfdMBd7Snd5+etdMe9SNNfJXet37FztbuyZ5GhR73/DdeyS9mG8bf/4k8VkDDIEBUFKhbvtV112f6XaFBGZ4GUiheat6deQeeGy/xgUaP4OBhUbz9/d/gsgXF1dfrptnBwtT2K6QL5F7Rx4PeI6uqlsofY0Tf3A9R3y1A/ffVPppkd/Kny+iASuLzOuWVWZ0fkbFfvNtk++8FiLBAxA2dy7ejzKhaVF7Htkv0qG2Co6uNf9EfVmPc/T9xc4mNq2YPHsq82TnA8nbOUXfS75D0+7/Wf6vXx1fv379YmeRrnBMS+Cgpm4dZ58KRKJMe6tydpVzm1cZ6duAOp7HFozguJauzra2dlH6mlCfM09sPtN1Y+B+Lq7UBZoovpZf8ccCgFlk80ViyhTU+NLBk7d4c3GDQzPm2VivwajJysHVVcat+CGXSfXYHvV7wjJ35uryYJOOo4JbU56TfT91/yl35ssnL6X+VfHLwh8B0MYiNASo0dS149odIQTd/21QHx6JBPZQ393abFxdLHgUyZX8dKHXY+t1XmginoWLq8ZWhaSv79NblwO1+pj5mM7nQspfS/i1yI+if3X89fWrhUU6r9BKuDTdEb0LpPeZnGZTaIOjjMSl3e2txsXH90uDTuD74+4MgluaBpfef7xo/KeCThPvcT8Qz8OLj99fOx8q3lX/6o9Pf3z6+Gcb/9sAWAwBsCICbhhJ55QQSFzD0Ez2TNYAvQvc+gsvN7d2Ghd/XO1mJj0udaedutHO5ZnM7F6B8PBF2GuAC2/pHvo9i/yY+CN9qHd1IcnnpeVO9471/+svx19//dXJoo+f7JbA2Z10jSA959is3CpxCeSh+h/kqx+dXQAJry7fNY/qe0cnZ5cf4LtdnB3XeNc2fiX+HXI7De75sOeBa8SF/Vx6qeD7xyeL97SuPwPoggCT04+fNI3IEtiYuX96cqqYpNQAAr0+2McYJ/Ny8Mg1llbyznaLTsDDwh+I9ByzGij9G/E8yvPjywsr++3R17r+AoARfLXZgVKCanpdct/LJNIJ/lykEuoBix4Rq443E+6TgdbUvzHHoRbJPhdalG1yzMWK95jCFrU9qfN8oZ0Pi9/h/hnAX19tACyWrAPCR7aEa+WOVJZNCRLUa02mEnnWI/LkQo2DGv17n37Bv+aPOHxkPdP+uPnmLa79qaRt7y/eM3mur+zBy7r+X9T6KwAE4Uu7M7JaAtb7uk7g4IyhDZbuzVuliIaoonHAtq0llqfBwQoXnlb+DSScb5A5UjOS/FfiOsX5tMlvLr/IbwXQLSCIO6KHcmxFJMKATEK/qhSBYgmMBvtZ+qj/PGJ3wzZLzIF6sXnKjsdOHrwCnZuHn9qzNyt/LAD++qsNgebRH2IJUC5LesQe6R1leRTdgMHNplgEfmiNGYn5OTpSpEHh3zSbb8Xrn3PSY5Ln8sO1Nl6WnsU32WMq4C/Ht79sEL586WIJWguXikjMJMnzzlAOWMljLKDfsG2LmyU8x6bg9AVvAe6p5r34HcradOQS+T91Z78pfieATiWQJUj3FM1ZPBKr4fxc7EHT6eQYmzFvj9ufJuxROga2keWQz6G155hL71yYPJcYuYj8+HM7ALTJ/+2b49u3u3WglWCWCVRvUmjTWhAuUXxgPsHtu6gQ+wcKRP4CzNU43p6L+Jd82TPaLsXdDxbXaaNPx/ozAAuCjsSi0xSQSOxVMT6LIlAPpIqzU2ZU54ees5MzJbq59le89tcW8nz6aM2c7d7fKv4dAKw0EgTkDiQ/QnNGDJeE4eK9uNb3CgPhQPNWnzNyNCI60k6slpb+giou8DvXHzoiVzfztcvPANpZ1IVGFiJRni0+idKky/fqAdneYag+P7eCOWNbPde+noUHEsraS8nC5GHf+amTPTbvqeRXAEwIXy2Jhc0dYfsRlubTH2ZgQCXQj7/QzlVDsX8sgpPDQfG19MIdJb1l9T/fzX6RvxOAnUaWrpHySKwErYZrBYN1IaG663OBnLm45ESZGXilvD6LD8uDP+JPM/Ox0adj+a0Avn37DgITgkkk8UnUimQ2oSq4JYaGQR+UWP0af5++4Mqy9iz9XdS/0/l0BfB9LViJxFme6IGaSNfXl1bJLlkh5od/R38BuRwRXbw+Cq9qFjt57qbP9wB0QaDNGV8LorJFD+SXwLdS2i0iXqpP26+v5Gs+XNvMll94tQXetuX/2lV+O4BOGnUoQbI8VIOCYBo1ArnmKNH5IAC0mQ9tK8/M0dzR4n+5w/nY5W8D8JcNgi0odBoD2cNHbRF/fNAPiHiJH6IWKeeSf9d81MpjyELpP9q5byePVXq7+B0a6EajNiKZVGJ7UEHaQqjvPlp0Xnssdtuk/97yf/tbADYEdlPQajD1wPbw0VSE1oaJhZWDcpuii+wq2bdJ/+Vz2/J/T/5v/wd+7QszJd0lCQAAAABJRU5ErkJggg=='
