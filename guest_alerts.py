# -*- coding: utf-8 -*-
# VERSION: guest_alerts v2 (21 Dec 2026) = v1 but the word ORDER no longer blocks (it blocked "SWING ORDER WINS"); only order sent/placed/rejected/failed block
# VERSION: guest_alerts v1 (20 Dec 2026) - NEW FILE. Named by Khagen on 20 Dec 2026: 'I want that version so that it does not carry my bridge alerts' (he gives a teacher access to the scanner pages).
# WHAT IT DOES
#   * Every alert the scanner or the bridge sends still goes to YOU exactly as before (admin: /alerts page, ntfy topic, Telegram, phone push) - nothing changes for you.
#   * A user who is NOT admin (your teacher) sees only the GUEST alerts: on the /alerts page, on the home page 'Latest alerts' line, in the alerts CSV and in the polling that refreshes the page.
#     A guest alert = a swing / fundamentals / daily-type alert (ALLOW words below) and never a bridge / F&O / order / position / risk alert (BLOCK words below).
#   * The phone topic shown to a non-admin on /alerts is a SEPARATE guest topic (never your own topic), and the guest alerts are pushed to that guest topic too.
#     So he can install ntfy, subscribe to the guest topic, and get only swing / fundamentals alerts on his phone. He never sees your topic name, so he cannot receive your bridge alerts.
#   * /guest_alerts (admin only): shows the guest topic, the rules and the last guest alerts, and a button to make a NEW guest topic (cuts him off the old one).
# Installed by page_help.install(app) (no app.py / auth_gate.py change). It wraps auth_gate's alert readers; if anything fails the normal behaviour stays and the error is only logged.
# Edit the two word lists below to change what he receives (capital letters; a word matches anywhere in the alert title or text).
import os
import time
import json
import secrets
import logging
import threading
import urllib.request

log = logging.getLogger("guest_alerts")

ALLOW_WORDS = ("SWING", "FUNDAMENTALS", "DAILY", "RETRACE", "INVEST", "SMA200", "WEEKLY", "SPURT STUDY")   # alerts that may go to the teacher (title or text)
BLOCK_WORDS = ("[BRIDGE]", "[F&O]", "[DHAN]", "BRIDGE", "ORDER SENT", "ORDER PLACED", "ORDER REJECT", "ORDER FAIL", "POSITION", "KILL", "TOKEN", "P&L", "PNL", "MARGIN", "QTY", "LOCK", "LIMIT",
               "RISK", "PAPER", "STOP-LOSS HIT", "SL HIT", "SQUARE", "EXIT SENT")                                # never go to the teacher, even when an allow word is present


def _dir():
    d = os.environ.get("DATA_DIR") or ("/var/data" if os.path.isdir("/var/data") else os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"))
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        pass
    return d


TOPIC_FILE = os.path.join(_dir(), "guest_alert_topic.txt")
_lock = threading.Lock()


def allowed(rec):
    """True when the alert may be seen by a non-admin user."""
    try:
        t = (str(rec.get("title", "")) + " " + str(rec.get("msg", ""))).upper()
        if any(w in t for w in BLOCK_WORDS):
            return False
        return any(w in t for w in ALLOW_WORDS)
    except Exception:
        return False


def guest_topic(make=True):
    """The guest ntfy topic (kept on the disk). Made once, at random, when first needed."""
    try:
        with open(TOPIC_FILE, "r", encoding="utf-8") as f:
            t = f.read().strip()
        if t:
            return t
    except Exception:
        pass
    if not make:
        return ""
    t = "guest-" + secrets.token_hex(8)
    try:
        with _lock:
            with open(TOPIC_FILE, "w", encoding="utf-8") as f:
                f.write(t)
    except Exception as e:
        log.warning("guest topic not saved: %s", e)
    return t


def _new_topic():
    t = "guest-" + secrets.token_hex(8)
    with _lock:
        with open(TOPIC_FILE, "w", encoding="utf-8") as f:
            f.write(t)
    return t


def _push(title, msg, prio):
    """Send one guest alert to the guest ntfy topic. Uses urllib (not requests), so the scanner's own ntfy capture does not copy it into the feed again. Never raises."""
    try:
        req = urllib.request.Request("https://ntfy.sh/" + guest_topic(), data=str(msg).encode("utf-8"), method="POST",
                                     headers={"Title": str(title).encode("ascii", "ignore").decode()[:100] or "Alert", "Priority": "high" if prio in ("high", "urgent") else "default"})
        urllib.request.urlopen(req, timeout=8).read()
    except Exception as e:
        log.warning("guest push failed: %s", str(e)[:100])


def _is_guest_request():
    """True inside a web request of a logged-in user who is not admin."""
    try:
        from flask import has_request_context, session
        return bool(has_request_context() and session.get("user") and session.get("role") != "admin")
    except Exception:
        return False


def install(app):
    """Wraps auth_gate's alert functions. Never raises."""
    try:
        import auth_gate
        if getattr(auth_gate, "_guest_alerts_on", False):
            return
        global TOPIC_FILE
        try:
            TOPIC_FILE = os.path.join(auth_gate._data_dir(), "guest_alert_topic.txt")     # the same disk folder as the other alert files
        except Exception:
            pass
        o_add, o_read, o_all, o_topic = auth_gate._feed_add, auth_gate._feed_read, auth_gate._feed_all, auth_gate.alert_topic

        def feed_add(title, msg, prio):
            o_add(title, msg, prio)
            try:
                if allowed({"title": title, "msg": msg}):
                    threading.Thread(target=_push, args=(title, msg, prio), daemon=True, name="guest-push").start()
            except Exception:
                pass

        def feed_read(n=100):
            if _is_guest_request():
                try:
                    return [r for r in o_read(max(n * 12, 600)) if allowed(r)][:n]
                except Exception:
                    return []
            return o_read(n)

        def feed_all():
            rows = o_all()
            if _is_guest_request():
                return [r for r in rows if allowed(r)]
            return rows

        def alert_topic():
            if _is_guest_request():
                return guest_topic()
            return o_topic()

        auth_gate._feed_add, auth_gate._feed_read, auth_gate._feed_all, auth_gate.alert_topic = feed_add, feed_read, feed_all, alert_topic
        auth_gate._guest_alerts_on = True

        from flask import request, session, Response
        from html import escape

        def _page():
            if session.get("role") != "admin":
                return Response("Admin only.", 403)
            msg = ""
            if request.method == "POST" and request.form.get("a") == "new":
                _new_topic()
                msg = "<p><b>New guest topic made.</b> Tell your teacher the new name; the old one no longer gets alerts.</p>"
            rows = [r for r in o_read(600) if allowed(r)][:25]
            lst = "".join("<tr><td>%s</td><td>%s</td></tr>" % (escape(time.strftime("%d %b %H:%M", time.gmtime(float(r.get("t", 0)) + 19800))), escape(str(r.get("title", "")))) for r in rows) or "<tr><td colspan=2>No guest alert yet.</td></tr>"
            body = ("<html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Guest alerts</title><style>body{font-family:Arial;margin:14px;background:#0f1218;color:#e6e9ef}"
                    "td,th{border:1px solid #2a3140;padding:5px 9px;font-size:14px;text-align:left}table{border-collapse:collapse}a{color:#7db7ff}.b{background:#2563eb;color:#fff;border:0;padding:6px 12px;border-radius:6px}</style></head><body>"
                    "<h1>Guest alerts (for your teacher)</h1>" + msg +
                    "<p>Your own alerts, topic and Telegram are not changed. A user who is not admin sees only the guest alerts below on the Alerts page, the home page, the alerts CSV and in the ntfy topic shown to him.</p>"
                    "<p>Guest topic: <b style='font-size:18px'>%s</b><br><small>He installs the free ntfy app, taps + and enters this name exactly.</small></p>"
                    "<form method=post><input type=hidden name=a value=new><button class=b>Make a NEW guest topic</button></form>"
                    "<h3>Rules</h3><p><b>Goes to him when the alert contains:</b> %s<br><b>Never goes to him when it contains:</b> %s<br><small>Change the two lists at the top of guest_alerts.py.</small></p>"
                    "<h3>Last guest alerts</h3><table><tr><th>Time</th><th>Title</th></tr>%s</table><p><a href='/'>Home</a></p></body></html>"
                    % (escape(guest_topic()), escape(", ".join(ALLOW_WORDS)), escape(", ".join(BLOCK_WORDS)), lst))
            return Response(body, mimetype="text/html")

        if not any(r.rule == "/guest_alerts" for r in app.url_map.iter_rules()):
            app.add_url_rule("/guest_alerts", "guest_alerts_page", _page, methods=["GET", "POST"])
    except Exception as e:
        log.warning("guest alerts not started: %s", e)
