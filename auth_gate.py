# -*- coding: utf-8 -*-
# VERSION: auth_gate v+csv6 (7 Dec 2026) = v+csv5 + the app icon is now the new Pro Scanner logo (radar with candles) instead of the home-page picture. Nothing else changed.
# VERSION: auth_gate v+csv6c (7 Dec 2026) = v+csv6b + the app manifest is no longer cached by the phone (so a changed icon or name is picked up at once). Nothing else changed.
# VERSION: auth_gate v+csv6b (7 Dec 2026) = v+csv6 with the icon addresses carrying ?v=7 so the phone shows the new logo at once instead of the cached old picture. Nothing else changed.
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
            try:
                resp = orig(url, *a, **kw)
            except Exception as e:
                if is_ntfy:
                    _feed_ntfy(url, kw, "NOT SENT (%s)" % type(e).__name__)
                    try:
                        print("[ntfy] send failed:", e, flush=True)
                    except Exception:
                        pass
                raise
            try:
                if is_ntfy:
                    sc = getattr(resp, "status_code", 999)
                    if sc < 300:
                        _feed_ntfy(url, kw, "")
                    else:
                        # ntfy refused it (e.g. 429 = daily limit): still keep it on the Alerts page and say why in the log
                        _feed_ntfy(url, kw, "PHONE PUSH REFUSED (HTTP %s)" % sc)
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


_TOPICS = (("all", "All alerts"), ("scanner", "Scanner"), ("bridge", "Dhan bridge"), ("fno", "F&O scanner"))


def _topic(r):
    """Which topic an alert belongs to: alerts relayed from the bridge / F&O scanner carry a [BRIDGE] / [F&O] tag in the title, everything else is the scanner's own."""
    t = str(r.get("title", ""))
    if t.startswith("[BRIDGE]"):
        return "bridge"
    if t.startswith("[F&O]"):
        return "fno"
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
        ("Spurt scanners", ["/spurt10", "/spurt10_history", "/zone_touch", "/spurt_daily", "/spurt_daily_follow", "/daily_rej", "/daily_zone", "/daily_weak", "/spurt_flush", "/spurt_red", "/spurt_buy", "/spurt_sweep", "/spurt_sell", "/spurt_paper", "/spurtpb", "/volspurt", "/spz"]),
        ("Spurt10 sections", ["/spurt10_main", "/spurt10_all_in_one_pro_signals", "/spurt10_all_in_one_pro_signals_daily", "/spurt10_early", "/spurt10_ob", "/spurt10_wick", "/spurt10_rejres", "/spurt10_rejsup", "/spurt10_engbull", "/spurt10_engbear", "/spurt10_room", "/spurt10_roomdown", "/spurt10_zsell", "/spurt10_upper", "/spurt10_gap", "/spurt10_orb", "/spurt10_watch", "/spurt10_news", "/spurt10_thin", "/depth"]),
        ("SMA / Trend", ["/sma200", "/sma200now", "/trendnow"]),
        ("Daily scan / Swing / Plan", ["/daily_scan", "/daily_scan/run", "/plan", "/plan/today", "/swing_signals", "/swing_signals/run", "/daily_strong", "/daily_zone/run", "/invest"]),          # 21 Nov: the swing / investing pages together (Investing had only one button)
        ("Combo / First volume / Carry-over", ["/combo_early", "/combo_carry", "/combo_carry_run", "/combo_plan", "/combo_missed", "/early_follow"]),          # 4 Dec: its own tile (before these were lost in "Other")
        ("Practice trading", ["/paper", "/paper/history", "/paper/leaderboard", "/paper/help"]),
        ("OI zones / ORB", ["/oizones", "/oizones_signals", "/orb"]),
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
        ok = (lambda x: True) if admin else (lambda x: x in allowed)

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
        top = ("<a href='/alerts' target=_blank rel=noopener>Alerts</a>" + (" &middot; <a href='/admin/users'>Manage users</a>" if admin else "") + f" &middot; <a href='/password'>Password</a> &middot; <a href='/logout'>Logout ({who})</a>")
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
        _cnt = {"all": 0, "scanner": 0, "bridge": 0, "fno": 0}
        _tsmap = {"scanner": [], "bridge": [], "fno": []}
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
               "var tot=0;['scanner','bridge','fno'].forEach(function(t){var s=seen(t),n=TS[t].filter(function(v){return v>s}).length;"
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
_PWA_TAGS = ("<link rel=manifest href=/manifest.webmanifest><meta name=theme-color content=#0b0f16><link rel=apple-touch-icon href=/icon-192.png?v=7>"
             "<meta name=mobile-web-app-capable content=yes><meta name=apple-mobile-web-app-capable content=yes><meta name=apple-mobile-web-app-title content='Pro Scanner'>"
             "<script>if('serviceWorker' in navigator){window.addEventListener('load',function(){navigator.serviceWorker.register('/sw.js').catch(function(){})})}</script>"
             '<script>(function(){try{var ip=null,K=\'proInstallHide\';function hid(){try{return localStorage.getItem(K)}catch(e){return null}}function set(){try{localStorage.setItem(K,\'1\')}catch(e){}}function rm(){var b=document.getElementById(\'pro-inst\');if(b)b.remove()}function show(){if(document.getElementById(\'pro-inst\')||!document.body)return;var d=document.createElement(\'div\');d.id=\'pro-inst\';d.style.cssText=\'position:fixed;left:10px;right:10px;bottom:104px;z-index:2147483000;display:flex;align-items:center;gap:10px;padding:10px 12px;background:#18212b;border:1px solid #3a7bd5;border-radius:14px;box-shadow:0 8px 26px rgba(0,0,0,.55);font:14px system-ui,Arial,sans-serif;color:#e8edf2\';d.innerHTML=\'<img src="/icon-192.png?v=7" width="40" height="40" style="border-radius:9px;flex:none;margin:0"><div style="flex:1 1 0%;min-width:0;width:auto;max-width:none;line-height:1.25;margin:0;padding:0"><b>Install Pro Scanner</b><br><span style="color:#8fa3b5;font-size:12px">Opens like an app, full screen</span></div><button id="pro-inst-go" style="background:#2e7d32;color:#fff;border:0;border-radius:9px;padding:9px 16px;font-weight:700;font-size:14px;flex:none;width:auto;margin:0">Install</button><button id="pro-inst-x" aria-label="Close" style="background:none;border:0;color:#8fa3b5;font-size:22px;padding:0 4px;flex:none;width:auto;margin:0">&times;</button>\';document.body.appendChild(d);document.getElementById(\'pro-inst-x\').onclick=function(){set();rm()};document.getElementById(\'pro-inst-go\').onclick=function(){if(!ip){rm();return}ip.prompt();ip.userChoice.then(function(){set();rm()}).catch(function(){rm()})}}window.addEventListener(\'beforeinstallprompt\',function(e){e.preventDefault();ip=e;if(hid())return;if(document.body)show();else document.addEventListener(\'DOMContentLoaded\',show)});window.addEventListener(\'appinstalled\',function(){set();rm()})}catch(e){}})()</script>'
             "<script>(function(){try{var st=(window.matchMedia&&matchMedia('(display-mode: standalone)').matches)||window.navigator.standalone===true;if(!st)return;document.addEventListener('click',function(e){if(e.defaultPrevented||e.button||e.ctrlKey||e.metaKey||e.shiftKey)return;var a=e.target.closest&&e.target.closest('a[href]');if(!a)return;var t=(a.getAttribute('target')||'').toLowerCase();if(t!=='_blank'&&t!=='blank')return;if(a.hasAttribute('download'))return;var u;try{u=new URL(a.href,location.href)}catch(x){return}if(u.origin!==location.origin)return;e.preventDefault();location.href=u.href},true);var wo=window.open;window.open=function(h,t,f){try{var u=new URL(h,location.href);if(u.origin===location.origin){location.href=u.href;return null}}catch(x){}return wo.apply(window,arguments)}}catch(e){}})()</script>")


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

    @app.after_request
    def _theme(resp):
        try:
            if resp.status_code not in (200, 404) or resp.mimetype != "text/html" or resp.direct_passthrough or request.path.endswith((".csv", ".json")) or request.path == "/health":
                return resp
            html = resp.get_data(as_text=True)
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
             "icons": [{"src": "/icon-192.png?v=7", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                       {"src": "/icon-512.png?v=7", "sizes": "512x512", "type": "image/png", "purpose": "any"}]}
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
_PWA_ICON192 = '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'
