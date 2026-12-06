# -*- coding: utf-8 -*-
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
_OPEN = ("/health", "/login", "/register", "/setup", "/logout", "/bg/home.jpg", "/bg/page.jpg", "/signals_in", "/alert_relay")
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
            if "ag-theme" in html or "name=ag-own" in html:
                return resp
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

    @app.route("/bg/<name>")
    def _bg(name):
        if name not in ("home.jpg", "page.jpg"):
            return Response("Not found", status=404)
        r = send_from_directory(folder, name, mimetype="image/jpeg")
        r.headers["Cache-Control"] = "public, max-age=86400"
        return r
