# -*- coding: utf-8 -*-
# VERSION: scanner token renew v5 (12 Dec 2026) = v4 + a token older than 20 hours is renewed at any time of day, and the renewal call uses the saved token until it is 23.8 hours old (it could fall back to the dead Render token between 23 and 24 hours); v4: alerts through the scanner's own alert route (Alerts page + Telegram + phone push)
# (v3: = v2 + alerts also go straight to the Alerts page when no phone topic is saved; the status page shows last_alert and token fingerprints (8 characters of a hash, never the token) to prove the renewed token differs from the one in Render = the stock scanner renews its OWN Dhan token about every 12 hours (08:00 and 20:00 IST), no manual paste.
"""SELF-RENEWING DHAN TOKEN for the scanner (same idea as the bridge v7.21).

A Dhan token lives exactly 24 hours. Dhan lets a still-working token ask for a new one (GET /v2/RenewToken); the old one then stops working.
So this module renews while the token is still valid: at 20:00 and again at 08:00 IST (the token is then about 12 hours old, never expired).
The new token is saved on the results disk (/var/data) FIRST, then pushed into the running scanner (environment + every module that holds
DHAN_ACCESS_TOKEN), so nothing needs a restart. The token in Render is only the seed: the first time (no saved token) it is renewed at once.

Safe by design:
- No data disk -> it does NOTHING (a renewed token could not be kept over a restart) and sends one alert.
- A failed renewal never overwrites anything; it sends an alert and tries again after 30 minutes (max 3 tries a day).
- Several workers: only one renews at a time (file lock); the others pick the new token up from the file within a minute.
- Never prints or shows the token anywhere.
Started by gunicorn.conf.py (nothing in app.py is changed). RENEW_ON = False switches it off.
"""
import os
import sys
import json
import time
import logging
import threading
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

log = logging.getLogger("tokenrenew")
IST = ZoneInfo("Asia/Kolkata")

RENEW_ON = True
EVENING_HHMM = "20:00"
MORNING_HHMM = "08:00"
MORNING_UNTIL_HHMM = "12:00"
MAX_TRIES_PER_DAY = 3
RETRY_MINUTES = 30
VALID_HOURS = 23.0
BASE = os.environ.get("DHAN_BASE_URL", "https://api.dhan.co/v2").rstrip("/")

_started = {"on": False}
_seed = {"env": os.environ.get("DHAN_ACCESS_TOKEN", "")}   # what Render gave at start


def _now():
    return datetime.now(IST)


def _dir():
    for d in ("/var/data", "/data"):
        if os.path.isdir(d) and os.access(d, os.W_OK):
            return d
    return ""


def _path():
    return os.path.join(_dir(), "scanner_token_renew.json")


def _fp(t):
    import hashlib
    return hashlib.sha256((t or "").encode()).hexdigest()[:8] if t else ""


def _load():
    try:
        with open(_path(), "r") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def _save(d):
    tmp = _path() + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f)
    os.replace(tmp, _path())


def _note_alert(res):
    """Remember what happened to the last alert (shown on /admin/token_renew as last_alert)."""
    try:
        if _dir():
            st = _load()
            st["last_alert"] = _now().strftime("%d %b %H:%M:%S") + " - " + res
            _save(st)
    except Exception:
        pass


def _notify(title, body, prio="urgent"):
    """Alert through the scanner's own alert route (early_follow.relay_alert = Alerts page + Telegram + phone push), the same one the bridge's alerts use.
    Fallback if that is not available: ntfy + the Alerts page. What happened is kept in last_alert."""
    res = ""
    try:
        import early_follow
        early_follow.relay_alert("Scanner", title.replace("[Scanner] ", "", 1), body, "high" if prio == "urgent" else "default")
        res = "sent through the scanner's alert route (Alerts page + Telegram + phone push)"
    except Exception as e:
        res = "relay not available (%s); " % str(e)[:60]
        try:
            topic = ""
            try:
                import auth_gate
                topic = auth_gate.alert_topic()
            except Exception:
                topic = os.environ.get("NTFY_TOPIC", "").strip()
            if topic:
                r = requests.post("https://ntfy.sh/" + topic, data=body.encode("utf-8"), timeout=8,
                                  headers={"Title": title.encode("ascii", "ignore").decode(), "Priority": "urgent" if prio == "urgent" else "default"})
                res += "ntfy HTTP %s" % getattr(r, "status_code", "?")
            try:
                import auth_gate
                auth_gate._feed_add(title, body, prio)
                res += ", Alerts page written"
            except Exception as e2:
                res += ", Alerts page failed: %s" % str(e2)[:60]
        except Exception as e3:
            res += "alert error: %s" % str(e3)[:100]
            log.warning("token renew alert failed: %s", e3)
    _note_alert(res)


def _apply(token):
    """Make the running scanner use this token: environment + every loaded module that keeps DHAN_ACCESS_TOKEN."""
    if not token:
        return
    os.environ["DHAN_ACCESS_TOKEN"] = token
    for name, mod in list(sys.modules.items()):
        try:
            if mod is not None and isinstance(getattr(mod, "DHAN_ACCESS_TOKEN", None), str):
                setattr(mod, "DHAN_ACCESS_TOKEN", token)
        except Exception:
            pass


def _proxies():
    p = os.environ.get("DHAN_PROXY_URL", "").strip()
    return {"https": p, "http": p} if p else None


def _cid():
    return os.environ.get("DHAN_CLIENT_ID", "").strip()


def _probe(token):
    """True = Dhan accepts the token, False = Dhan rejects it, None = could not tell."""
    try:
        r = requests.get(BASE + "/fundlimit", headers={"access-token": token, "client-id": _cid(), "Content-Type": "application/json"},
                         timeout=15, proxies=_proxies())
        if r.status_code in (401, 403):
            return False
        if r.ok:
            return True
        return None
    except Exception:
        return None


def _extract(body):
    if isinstance(body, dict):
        for k, v in body.items():
            if str(k).lower().replace("_", "") in ("accesstoken", "token") and isinstance(v, str) and len(v) > 20:
                return v.strip()
        for v in body.values():
            if isinstance(v, dict):
                x = _extract(v)
                if x:
                    return x
    return ""


def _renewed(st=None):
    """The saved renewed token if it is younger than VALID_HOURS, else ''."""
    st = _load() if st is None else st
    t = st.get("token") or ""
    at = float(st.get("renewed_at") or 0)
    return t if t and 0 < time.time() - at < VALID_HOURS * 3600 else ""


def _current():
    return _renewed() or os.environ.get("DHAN_ACCESS_TOKEN", "")


def _renewal_token(st):
    """The token to renew: the saved one while it is younger than 23.8 hours (Dhan's token lives 24 hours - between 23 and 23.8 hours it is still good for the renewal call), else Render's."""
    t, at = st.get("token") or "", float(st.get("renewed_at") or 0)
    if t and 0 < time.time() - at < 23.8 * 3600:
        return t
    return os.environ.get("DHAN_ACCESS_TOKEN", "")


def try_once(source="timer"):
    """One renewal attempt, under a file lock so only one worker does it. Returns a short text. Never raises."""
    try:
        if not _dir():
            return "no disk"
        import fcntl
        lk = open(os.path.join(_dir(), "scanner_token_renew.lock"), "w")
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return "another worker is renewing"
        try:
            st = _load()
            today = _now().strftime("%Y-%m-%d")
            if st.get("try_day") != today:
                st["try_day"], st["tries"] = today, 0
            if int(st.get("tries") or 0) >= MAX_TRIES_PER_DAY:
                return "limit: %d tries already made today" % MAX_TRIES_PER_DAY
            if time.time() - float(st.get("last_try") or 0) < RETRY_MINUTES * 60 and source == "timer":
                return "waiting"
            st["tries"] = int(st.get("tries") or 0) + 1
            st["last_try"] = time.time()
            st["last_try_hm"] = _now().strftime("%H:%M:%S")
            _save(st)
            cur = _renewal_token(st)
            if not cur:
                st["last_result"] = "no token"; _save(st)
                _notify("[Scanner] TOKEN RENEWAL FAILED - no token", "The scanner has no Dhan token to renew. Put a fresh token in Render (scanner) now.")
                return "no token"
            if _probe(cur) is False:
                st["last_result"] = "token not working"; _save(st)
                _notify("[Scanner] TOKEN RENEWAL FAILED - token not working", "Dhan already rejects the token the scanner uses, so it cannot be renewed. Generate a new token on Dhan Web (name DHAN-SCANNER) and put it in the scanner's Render now.")
                return "token not working"
            try:
                r = requests.get(BASE + "/RenewToken", headers={"access-token": cur, "dhanClientId": _cid(), "client-id": _cid(), "Content-Type": "application/json"},
                                 timeout=25, proxies=_proxies())
            except Exception as e:
                st["last_result"] = "network error"; _save(st)
                _notify("[Scanner] Token renewal could not reach Dhan", "%s. It is tried again in %d minutes. The old token still works." % (str(e)[:100], RETRY_MINUTES))
                return "network error"
            try:
                body = r.json()
            except Exception:
                body = {}
            if not r.ok:
                st["last_result"] = "refused %s" % r.status_code; _save(st)
                _notify("[Scanner] TOKEN RENEWAL REFUSED by Dhan", "HTTP %s: %s. The old token still works. Tried again in %d min if tries are left." % (r.status_code, str(body)[:140], RETRY_MINUTES))
                return "refused %s" % r.status_code
            new = _extract(body)
            if not new:
                st["last_result"] = "no token in answer"; _save(st)
                _notify("[Scanner] Token renewal: Dhan answered without a token", "Dhan said OK but gave no token. The old token still works.")
                return "no token in answer"
            st.update(token=new, renewed_at=time.time(), renewed_day=today, renewed_hm=_now().strftime("%H:%M:%S"), fp=_fp(new),
                      env_seen=_fp(_seed["env"]), last_result="renewed")
            _save(st)                                                # the old token is dead now: SAVE FIRST
            _apply(new)
            ok = _probe(new)
            if ok is True:
                _notify("[Scanner] Token renewed", "Dhan gave a new token and it works. The scanner keeps it on its own disk. Nothing to do. Renewed again about every 12 hours (08:00 and 20:00).", "default")
            else:
                _notify("[Scanner] Token renewed but NOT confirmed", "Dhan gave a new token but the test call did not confirm it. It is saved; watch the scanner data.")
            return "renewed"
        finally:
            try:
                fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
            except Exception:
                pass
    except Exception as e:
        log.error("token renew error: %s", e)
        return "error: %s" % str(e)[:80]


def status():
    """What the admin page shows. Never contains the token."""
    st = _load() if _dir() else {}
    at = float(st.get("renewed_at") or 0)
    left = round(VALID_HOURS - (time.time() - at) / 3600.0, 1) if at else None
    return {"renew_on": RENEW_ON, "data_disk": bool(_dir()), "now_ist": _now().strftime("%H:%M:%S"), "renews_at": [MORNING_HHMM, EVENING_HHMM],
            "using_renewed_token": bool(_renewed(st)) if st else False, "renewed_at_ist": st.get("renewed_hm"), "renewed_day": st.get("renewed_day"),
            "hours_left_in_renewed_token": left, "tries_today": st.get("tries") if st.get("try_day") == _now().strftime("%Y-%m-%d") else 0,
            "max_tries_per_day": MAX_TRIES_PER_DAY, "last_try_ist": st.get("last_try_hm"), "last_result": st.get("last_result"), "last_alert": st.get("last_alert"),
            "saved_token_fingerprint": st.get("fp"), "render_token_fingerprint": _fp(_seed["env"]),
            "saved_token_differs_from_render_token": (bool(st.get("fp")) and st.get("fp") != _fp(_seed["env"]))}


def install(app):
    """Admin-only page /admin/token_renew (auth_gate already keeps /admin pages for the admin). ?run=1 = renew once now (counts as a try)."""
    from flask import jsonify, request

    def view():
        out = {}
        if request.args.get("run") == "1":
            out["this_call_result"] = try_once("manual")
        out.update(status())
        return jsonify(out)
    app.add_url_rule("/admin/token_renew", "admin_token_renew", view, methods=["GET"])


def _due(st, hm):
    age = time.time() - float(st.get("renewed_at") or 0)
    if not _renewed(st):
        return True                                     # nothing renewed yet (or too old): start / restart the chain now
    if age > 20 * 3600:
        return True                                     # safety net: a token that is 20 hours old is renewed at any time of day (e.g. the tries of the day were used up earlier)
    if EVENING_HHMM <= hm < "23:59" and age > 11 * 3600:
        return True
    if MORNING_HHMM <= hm < MORNING_UNTIL_HHMM and age > 12 * 3600:
        return True
    return False


def _loop():
    time.sleep(90)
    told_nodisk = False
    while True:
        try:
            if RENEW_ON:
                if not _dir():
                    if not told_nodisk:
                        told_nodisk = True
                        _notify("[Scanner] Token renewal OFF - no data disk", "The scanner has no persistent disk (/var/data), so it cannot keep a renewed token. Renewal is switched off; paste a fresh Dhan token in Render each day as before.")
                else:
                    st = _load()
                    env = os.environ.get("DHAN_ACCESS_TOKEN", "")
                    seed = _seed["env"]
                    # a different token was put in Render after the renewal started
                    if seed and st.get("env_seen") and _fp(seed) != st.get("env_seen"):
                        if _renewed(st) and _probe(st["token"]) is False:
                            st["renewed_at"] = 0                 # the renewed one is dead -> start from the new Render token
                            _apply(seed)
                        st["env_seen"] = _fp(seed)
                        _save(st)
                    renewed = _renewed(st)
                    if renewed and env != renewed:               # another worker renewed: take the new token
                        _apply(renewed)
                    if _due(st, _now().strftime("%H:%M")):
                        try_once("timer")
        except Exception as e:
            log.error("token renew loop error: %s", e)
        time.sleep(60)


def start():
    """Start once per worker (called from gunicorn.conf.py). Uses the saved token at once, so a restart never goes back to a dead Render token."""
    if _started["on"] or not RENEW_ON:
        return
    _started["on"] = True
    try:
        if _dir():
            t = _renewed()
            if t:
                _apply(t)
    except Exception:
        pass
    threading.Thread(target=_loop, daemon=True, name="scanner-token-renew").start()
