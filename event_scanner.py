# VERSION: event_scanner v1 (25 Dec 2026, alerts go to their own topic EVENTS on the Alerts page; Khagen: "remind me when big news is there, or a budget day, or a decision day in Parliament" + "manage it through the scanner") = NEW FILE. Sends reminders only; places no order and changes no other page.
"""
EVENT SCANNER - page /event_scanner. Two parts, each with its own switch on /scan_switches:

1. EVENT REMINDERS (no internet needed): the dates in EVENTS below + the dates you add on the page. Phone alert + Alerts page:
     20:00 the evening before, 08:45 on the day, 15 minutes before an event that has a time in market hours, and every Sunday 19:00 the list of the next 7 days.
2. BIG NEWS WATCH: reads the headlines of Google News (RSS, India) every 5 minutes from 08:00 to 15:45 on weekdays, every 30 minutes otherwise (07:00 - 23:00).
     An alert is sent only when several DIFFERENT news sources carry the same kind of headline within 2 hours (NEWS below), at most once in 6 hours per kind and MAX_NEWS a day.
     It reads headlines, it does not judge if they are true or which way the market goes.
"""
import os
import re
import json
import time
import html
import logging
import threading
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

log = logging.getLogger("event_scanner")
IST = timezone(timedelta(hours=5, minutes=30))
ON = True
MAX_NEWS = 6
WINDOW_MIN = 120
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "event_scanner.json")

# (date, time IST or "", title, note). "" = the whole day. HOLIDAY in the title = market closed.
EVENTS = [
    ("2026-12-29", "15:30", "Nifty monthly expiry", "Last hour can swing sharply."),
    ("2027-01-07", "16:00", "India GDP, first advance estimate", "After market hours. Watch the next morning."),
    ("2027-01-12", "16:00", "India inflation (CPI)", "After market hours. Watch the next morning."),
    ("2027-01-25", "15:30", "Nifty monthly expiry (moved from Tuesday)", "26 January is a holiday."),
    ("2027-01-26", "", "HOLIDAY: Republic Day", ""),
    ("2027-01-28", "00:30", "US Fed rate decision (overnight)", "India reacts at the open on 28 January."),
    ("2027-02-01", "11:00", "UNION BUDGET - expected date, check that it is official", "Very sharp moves both ways during the speech."),
    ("2027-02-05", "10:00", "RBI POLICY DECISION", "Banks, NBFC, auto and realty move most."),
    ("2027-02-12", "16:00", "India inflation (CPI)", "After market hours."),
    ("2027-02-23", "15:30", "Nifty monthly expiry", ""),
    ("2027-02-26", "16:00", "India GDP, second advance estimate", "After market hours."),
    ("2027-03-10", "", "HOLIDAY: Id-Ul-Fitr", ""),
    ("2027-03-12", "16:00", "India inflation (CPI)", "After market hours."),
    ("2027-03-17", "23:30", "US Fed rate decision (tonight)", "India reacts at the open on 18 March."),
    ("2027-03-22", "", "HOLIDAY: Holi", ""),
    ("2027-03-26", "", "HOLIDAY: Good Friday", ""),
    ("2027-03-30", "15:30", "Nifty monthly expiry", ""),
    ("2027-04-14", "", "HOLIDAY: Dr Ambedkar Jayanti", ""),
    ("2027-04-15", "", "HOLIDAY: Shri Ram Navami", ""),
    ("2027-04-19", "", "HOLIDAY: Shri Mahavir Jayanti", ""),
    ("2027-04-28", "23:30", "US Fed rate decision (tonight)", "India reacts at the open on 29 April."),
    ("2027-05-17", "", "HOLIDAY: Bakri Id", ""),
    ("2027-06-09", "23:30", "US Fed rate decision (tonight)", "India reacts at the open on 10 June."),
    ("2027-06-16", "", "HOLIDAY: Muharram", ""),
    ("2027-07-28", "23:30", "US Fed rate decision (tonight)", "India reacts at the open on 29 July."),
    ("2027-09-15", "23:30", "US Fed rate decision (tonight)", "India reacts at the open on 16 September."),
    ("2027-10-29", "", "HOLIDAY: Diwali (Muhurat trading, time to be announced)", ""),
    ("2027-11-18", "00:30", "US Fed rate decision (overnight)", "India reacts at the open on 18 November."),
]

# kind: (title of the alert, search words, every one of these patterns must be in the headline, different sources needed)
NEWS = {
    "budget": ("BUDGET", 'budget (date OR session OR sitharaman OR "economic survey")', [r"\bbudget\b", r"\b(union|sitharaman|parliament|finance minister|economic survey|lok sabha|session)\b", r"\b(announce[sd]?|confirm(s|ed)?|present(s|ed)|tabled?|to be presented|begins?|commence[sd]?|to start)\b"], 3),
    "parliament": ("PARLIAMENT DECISION", '("lok sabha" OR "rajya sabha" OR parliament) (bill OR motion)', [r"\b(lok sabha|rajya sabha|parliament)\b", r"\b(bill|motion|amendment)\b", r"\b(pass(es|ed)|vote[sd]?|voting|clear(s|ed)|reject(s|ed)|defeat(s|ed)|tabled?|introduc(es|ed)|no.confidence)\b"], 3),
    "rbi_sebi": ("RBI / SEBI", "(RBI OR SEBI) (rate OR F&O OR derivatives OR curbs)", [r"\b(rbi|sebi|reserve bank)\b", r"(repo rate|rate (hike|cut)|hikes?\b.*\brate|cuts?\b.*\brate|crr\b|f&o|derivative|weekly expir|lot size|intraday|margin rule|short selling)", r"\b(hike[sd]?|cuts?|raise[sd]?|ban(s|ned)?|bars?|barred|tighten(s|ed)?|announce[sd]?|approve[sd]?|curbs?|unchanged|holds?)\b"], 3),
    "tax": ("TAX / TARIFF", "(STT OR \"capital gains tax\" OR tariff) India", [r"(\bstt\b|securities transaction tax|capital gains|\bltcg\b|\bstcg\b|\btariffs?\b)", r"(india|stt|ltcg|stcg|capital gains|securities)", r"\b(hike[sd]?|raise[sd]?|cuts?|impose[sd]?|announce[sd]?|slap(s|ped)?|scrap(s|ped)?|increase[sd]?|abolish(es|ed)?)\b"], 3),
    "shock": ("MARKET SHOCK", "(sensex OR nifty) (crash OR plunge OR tank OR halt)", [r"\b(sensex|nifty|dalal street)\b", r"\b(crash(es|ed)?|plunge[sd]?|tank(s|ed)?|bloodbath|nosedive[sd]?|circuit breaker|trading halt(ed)?|lower circuit)\b"], 4),
    "war": ("WAR / ATTACK", "(India OR Pakistan OR Iran OR China OR Hormuz) (missile OR airstrike OR war OR ceasefire)", [r"\b(india|pakistan|iran|china|hormuz|israel|loc)\b", r"\b(missiles?|airstrikes?|air strikes?|declares? war|invade[sd]?|invasion|ceasefire|blockade|terror attack)\b"], 6),
    "election": ("ELECTION", '("election commission" OR "exit poll" OR "counting of votes") assembly election', [r"\b(elections?|polls?|counting)\b", r"(schedule|exit polls?|dates?\b.*announc|announc.*\bdates?\b|counting of votes|results? (today|live))", r"\b(eci?|election commission|exit polls?|uttar pradesh|up|punjab|assembly|lok sabha)\b"], 4),
}
SKIP = re.compile(r"\?|\b(may|might|could|likely|expect(s|ed|ations?)?|explained|explainer|history|years? ago|how to|what is|why|preview|opinion|wishlist|wish list|quiz|on this day|stocks to (watch|buy))\b", re.I)

_lock = threading.RLock()
_db = None                       # {"own": [{"id","date","time","title","note"}], "sent": {key: "YYYY-MM-DD HH:MM"}, "news": [{...}]}
_nw = {"at": "-", "err": "", "seen": {}, "now": {}, "next": 0.0}


def _now():
    return datetime.now(IST)


def _load():
    global _db
    with _lock:
        if _db is None:
            try:
                with open(PATH, encoding="utf-8") as f:
                    _db = json.load(f)
            except FileNotFoundError:
                _db = {}
            except Exception as e:
                log.warning("event_scanner: file unreadable, starting new: %s", e)
                _db = {}
            for k, v in (("own", []), ("sent", {}), ("news", [])):
                _db.setdefault(k, v)
        return _db


def _save():
    with _lock:
        os.makedirs(RESULTS_DIR, exist_ok=True)
        with open(PATH + ".tmp", "w", encoding="utf-8") as f:
            json.dump(_db, f)
        os.replace(PATH + ".tmp", PATH)


def _switch(k):
    try:
        import scan_switch
        return scan_switch.on(k)
    except Exception:
        return True


def _phone(title, lines, prio="high"):
    """Alerts page (topic Events) + Telegram + phone push, the same route as the bridge alerts. Lines start with "- " so that no other scan reads a stock name out of them."""
    import early_follow
    early_follow.relay_alert("EVENT", title, "\n".join("- " + x for x in lines), prio)


def _once(key, now):
    """True the first time; kept on the disk, so a restart does not repeat a reminder."""
    with _lock:
        s = _load()["sent"]
        if key in s:
            return False
        s[key] = now.strftime("%Y-%m-%d %H:%M")
        old = (now - timedelta(days=20)).strftime("%Y-%m-%d")
        for k in [k for k, v in s.items() if v < old]:
            s.pop(k)
        _save()
        return True


# ------------------------------------------------------------------ 1. reminders
def events():
    """[(date, time, title, note, own id or "")] sorted."""
    return sorted([e + ("",) for e in EVENTS] + [(x["date"], x["time"], x["title"], x.get("note", ""), x["id"]) for x in _load()["own"]])


def _txt(e, day=False):
    d = datetime.strptime(e[0], "%Y-%m-%d").strftime("%a %d %b")
    t = datetime.strptime(e[1], "%H:%M").strftime("%I:%M %p").lstrip("0") if e[1] else ""
    return " ".join(x for x in ((d if day else ""), t, e[2] + ("." if e[3] else ""), e[3]) if x)


def reminders(now=None, send=None):
    """Sends what is due at this minute. Each reminder has a window, so it still comes when the scanner was restarting at the exact minute."""
    now, send = now or _now(), send or _phone
    m, today = now.hour * 60 + now.minute, now.strftime("%Y-%m-%d")
    ev, n = events(), 0

    def go(key, title, lines, prio="high"):
        if lines and _once(key, now):
            send(title, lines, prio)
            return 1
        return 0
    sig = lambda es: "|".join(sorted(e[2] for e in es))
    if m >= 20 * 60:
        t = (now + timedelta(days=1)).strftime("%Y-%m-%d")
        es = [e for e in ev if e[0] == t]
        n += go("eve %s %s" % (t, sig(es)), "TOMORROW", [_txt(e) for e in es])
    if 8 * 60 + 45 <= m < 10 * 60:
        es = [e for e in ev if e[0] == today]
        n += go("day %s %s" % (today, sig(es)), "TODAY", [_txt(e) for e in es])
    for e in ev:
        if e[0] == today and e[1]:
            h = int(e[1][:2]) * 60 + int(e[1][3:])
            if 9 * 60 + 15 <= h <= 15 * 60 + 30 and h - 15 <= m < h:
                n += go("soon %s %s %s" % (today, e[1], e[2]), "IN %d MINUTES" % (h - m), [_txt(e), "Check your open trades and stop losses."], "urgent")
    if now.weekday() == 6 and 19 * 60 <= m < 23 * 60:
        end = (now + timedelta(days=7)).strftime("%Y-%m-%d")
        es = [e for e in ev if today < e[0] <= end]
        n += go("week " + today, "NEXT 7 DAYS", [_txt(e, True) for e in es] or ["No big event in the list."], "default")
    return n


# ------------------------------------------------------------------ 2. news
def _fetch(q):
    import requests
    u = "https://news.google.com/rss/search?q=" + urllib.parse.quote(q + " when:3h") + "&hl=en-IN&gl=IN&ceid=IN:en"
    r = requests.get(u, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    if len(r.content) > 3000000 or b"<!ENTITY" in r.content[:5000]:
        raise RuntimeError("unexpected answer")
    return r.content


def parse(xml, now):
    """[(minutes old, headline, source, link)] of the items of the last WINDOW_MIN minutes."""
    out = []
    for it in ET.fromstring(xml).iter("item"):
        try:
            src = (it.findtext("source") or "").strip()
            t = (it.findtext("title") or "").strip()
            if src and t.endswith(" - " + src):
                t = t[:-len(src) - 3]
            old = (now - parsedate_to_datetime(it.findtext("pubDate")).astimezone(IST)).total_seconds() / 60.0
            if src and t and -10 <= old <= WINDOW_MIN:
                out.append((round(old), t, src, (it.findtext("link") or "").strip()))
        except Exception:
            continue
    return out


def match(kind, items):
    """The headlines of this kind, one per news source, newest first."""
    pats, seen, out = NEWS[kind][2], set(), []
    for x in sorted(items):
        if x[2].lower() in seen or SKIP.search(x[1]) or not all(re.search(p, x[1], re.I) for p in pats):
            continue
        seen.add(x[2].lower())
        out.append(x)
    return out


def news_look(now=None, fetch=None, send=None):
    """One look at all kinds. Returns the number of alerts sent. Never raises."""
    now, fetch, send = now or _now(), fetch or _fetch, send or _phone
    sent, bad = 0, []
    db = _load()
    for k, (title, q, _p, need) in NEWS.items():
        try:
            hit = match(k, parse(fetch(q), now))
        except Exception as e:
            bad.append("%s: %s" % (k, str(e)[:80]))
            continue
        _nw["seen"][k] = (len(hit), need)
        _nw["now"][k] = hit[:3]
        if len(hit) < need:
            continue
        since = (now - timedelta(hours=6)).strftime("%Y-%m-%d %H:%M")
        today = now.strftime("%Y-%m-%d")
        with _lock:
            if any(x["kind"] == k and x["at"] > since for x in db["news"]) or sum(1 for x in db["news"] if x["at"][:10] == today) >= MAX_NEWS:
                continue
            db["news"] = ([{"kind": k, "at": now.strftime("%Y-%m-%d %H:%M"), "title": title, "n": len(hit), "items": [list(x[1:]) for x in hit[:4]]}] + db["news"])[:60]
            _save()
        try:
            send("BIG NEWS: %s" % title, ["%s (%s)" % (x[1], x[2]) for x in hit[:3]] + ["%d news sources in 2 hours. Check it before you act. Check your open trades." % len(hit)], "high")
            sent += 1
        except Exception as e:
            log.warning("event_scanner: news alert failed: %s", e)
    _nw.update(at=now.strftime("%d %b %H:%M"), err="; ".join(bad)[:400])
    return sent


def news_gap(now):
    """Minutes to the next look, 0 = not now."""
    m = now.hour * 60 + now.minute
    if now.weekday() < 5 and 8 * 60 <= m <= 15 * 60 + 45:
        return 5
    return 30 if 7 * 60 <= m <= 23 * 60 else 0


def _loop():
    time.sleep(60)
    while True:
        try:
            if _switch("events"):
                reminders()
        except Exception as e:
            log.warning("event_scanner reminders: %s", e)
        try:
            g = news_gap(_now())
            if g and time.time() >= _nw["next"] and _switch("bignews"):
                _nw["next"] = time.time() + g * 60 - 5
                news_look()
        except Exception as e:
            log.warning("event_scanner news: %s", e)
        time.sleep(30)


# ------------------------------------------------------------------ page
def page_html(admin, token="", msg=""):
    e = lambda v: html.escape(str(v), quote=True)
    now = _now()
    today = now.strftime("%Y-%m-%d")
    rows = ""
    for x in events():
        if x[0] < today:
            continue
        left = (datetime.strptime(x[0], "%Y-%m-%d").date() - now.date()).days
        t = datetime.strptime(x[1], "%H:%M").strftime("%I:%M %p").lstrip("0") if x[1] else "all day"
        c = "#7a1f1f" if left == 0 else "#6b4a00" if left == 1 else "#1d3a5f" if left <= 7 else "transparent"
        rows += ("<tr style='background:%s'><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td><td>%s</td>%s</tr>"
                 % (c, datetime.strptime(x[0], "%Y-%m-%d").strftime("%a %d %b %Y"), t, e(x[2]), "TODAY" if left == 0 else "tomorrow" if left == 1 else "%d days" % left, e(x[3]),
                    ("<td>%s</td>" % ("<form method=post style='margin:0'><input type=hidden name=k value='%s'><button name=del value='%s'>Delete</button></form>" % (token, e(x[4])) if x[4] else "")) if admin else ""))
    news = ""
    for x in _load()["news"][:20]:
        news += "<li><b>%s</b> %s (%d sources)<ul>%s</ul></li>" % (e(x["at"]), e(x["title"]), x["n"], "".join(
            "<li>%s <small>%s</small></li>" % (("<a href='%s' target=_blank rel='noopener noreferrer'>%s</a>" % (e(i[2]), e(i[0]))) if str(i[2]).startswith("https://") else e(i[0]), e(i[1])) for i in x["items"]))
    see = "".join("<tr><td><b>%s</b></td><td>%d of %d</td><td>%s</td></tr>" % (NEWS[k][0], _nw["seen"][k][0], NEWS[k][3], "<br>".join(
        "%s <small>%s, %d min ago</small>" % (("<a href='%s' target=_blank rel='noopener noreferrer'>%s</a>" % (e(x[3]), e(x[1]))) if x[3].startswith("https://") else e(x[1]), e(x[2]), max(x[0], 0)) for x in v) or "-") for k, v in _nw["now"].items())
    form = ""
    if admin:
        form = ("<form method=post class=f><input type=hidden name=k value='%s'><b>Add an event</b><input type=date name=date required min='%s'><input type=time name=time><input name=title required maxlength=80 placeholder='For example: Bill vote in Lok Sabha' size=34>"
                "<input name=note maxlength=120 placeholder='Note (optional)' size=26><button name=add value=1>Add</button></form>"
                "<form method=post class=f><input type=hidden name=k value='%s'><button name=test value=1>Send a test alert</button><button name=look value=1>Look at the news now</button></form>" % (token, today, token))
    return ("<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Event scanner</title><style>body{font-family:system-ui,sans-serif;background:#0b0f19;color:#e6edf3;margin:14px}"
            ".m{color:#9fb0c0;max-width:1000px;font-size:14px;line-height:1.5}.w{overflow-x:auto}table{border-collapse:collapse;font-size:14px}th,td{border:1px solid #2a3140;padding:6px 9px;text-align:left}th{background:#18202e}a{color:#7ab8ff}"
            ".f{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:12px 0}input{background:#18202e;color:#e6edf3;border:1px solid #2a3140;border-radius:6px;padding:7px;color-scheme:dark}button{background:#2563eb;color:#fff;border:0;border-radius:6px;padding:8px 14px;cursor:pointer}small{color:#9fb0c0}</style></head><body>"
            "<h2>EVENT SCANNER</h2>%s<div class=m>Reminders on the phone and the Alerts page, topic <a href='/alerts?topic=event'>Events</a>: <b>8:00 PM the evening before</b>, <b>8:45 AM on the day</b>, <b>15 minutes before</b> a timed event in market hours, and the next 7 days every Sunday 7:00 PM. "
            "A date marked expected is not official: check it. Dates of Parliament votes and elections are not known in advance: add them here when they are announced.%s</div>%s"
            "<div class=w><table><tr><th>Date</th><th>Time (IST)</th><th>Event</th><th>In</th><th>Note</th>%s</tr>%s</table></div>"
            "<h3>BIG NEWS WATCH%s</h3><div class=m>Alert when several different news sources carry the same kind of headline within 2 hours: Budget, Parliament, RBI / SEBI, tax / tariff, market shock, war, election. It reads headlines only; it can miss news or be early / wrong. "
            "<br>Last look: %s.%s</div><div class=w><table><tr><th>Kind</th><th>Sources</th><th>Headlines of the last 2 hours</th></tr>%s</table></div><h3>NEWS ALERTS SENT</h3><ul>%s</ul><p><a href='/'>Home</a></p></body></html>"
            % (("<p style='color:#3ddc84'><b>%s</b></p>" % e(msg)) if msg else "", "" if _switch("events") else " <b style='color:#ff8a80'>Reminders are switched OFF on /scan_switches.</b>", form, "<th></th>" if admin else "",
               rows or "<tr><td colspan=6>No event in the list.</td></tr>", "" if _switch("bignews") else " - switched OFF", e(_nw["at"]),
               (" <b style='color:#ff8a80'>Problem: %s</b>" % e(_nw["err"])) if _nw["err"] else "", see or "<tr><td colspan=3>Not read yet.</td></tr>", news or "<li>No big news alert yet.</li>"))


def install(app):
    if not ON or "event_scanner_page" in app.view_functions:
        return
    import hmac
    import secrets
    from flask import request, redirect, session, abort

    def tok():
        if not session.get("me_tok"):
            session["me_tok"] = secrets.token_hex(16)
        return session["me_tok"]

    @app.route("/event_scanner", methods=["GET", "POST"])
    def event_scanner_page():
        admin = session.get("role") == "admin"
        if request.method == "GET":
            return page_html(admin, tok() if admin else "", {"1": "Added.", "2": "Deleted.", "3": "Test alert sent. Check your phone and the Alerts page.", "4": "The news is being read. Reload this page in a minute.", "5": "Not added: check the date, time and title.", "6": "The test alert could not be sent."}.get(request.args.get("m", ""), ""))
        f = request.form
        if not admin or not hmac.compare_digest(f.get("k", ""), tok()):
            abort(403)
        m = "5"
        if f.get("add"):
            d, t, ti = f.get("date", ""), f.get("time", "")[:5], " ".join(f.get("title", "").split())[:80]
            try:
                datetime.strptime(d, "%Y-%m-%d")
                if t:
                    datetime.strptime(t, "%H:%M")
                if ti and len(d) == 10 and d >= _now().strftime("%Y-%m-%d"):
                    with _lock:
                        _load()["own"].append({"id": secrets.token_hex(6), "date": d, "time": t, "title": ti, "note": " ".join(f.get("note", "").split())[:120]})
                        _save()
                    m = "1"
            except ValueError:
                pass
        elif f.get("del"):
            with _lock:
                db = _load()
                db["own"] = [x for x in db["own"] if x["id"] != f["del"]]
                _save()
            m = "2"
        elif f.get("test"):
            try:
                _phone("TEST", ["This is a test of the event reminder. Nothing to do."], "default")
                m = "3"
            except Exception as e:
                log.warning("event_scanner test: %s", e)
                m = "6"
        elif f.get("look"):
            threading.Thread(target=news_look, daemon=True, name="market-news-now").start()
            m = "4"
        return redirect("/event_scanner?m=" + m, code=303)

    threading.Thread(target=_loop, daemon=True, name="market-events").start()
