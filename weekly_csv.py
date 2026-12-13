# -*- coding: utf-8 -*-
# VERSION: weekly_csv v3 (13 Dec 2026) = v2 without importing spurt10_live (that early import made the old Alert register page win on /alerts). v2 = v1 with the daily copy at 20:30 (after the last scan of the day) and a catch-up until 09:10 next morning. v1 = NEW FILE (named by Khagen 13 Dec 2026: "make it for weekly download"). Reads the existing CSV pages only; changes no scanner, no bridge, no order.
"""
weekly_csv.py - ONE weekly download of every CSV of the scanner

WHY
  Many CSV links give only the latest scan or only 'today' (the next day they are overwritten). To keep a whole week you had to download them every day.
  Now the scanner keeps a copy by itself and you download once, on Saturday or Sunday.

HOW
  * Every weekday at 20:30 IST (after the close and after the last scan of the day) the scanner opens each CSV page of the app by itself (the same pages and the same files you get with the
    download links) and saves a copy in results/csv_archive/<date>/ (on the persistent disk when the disk is attached). A restart after 20:30 (or before 09:10 next morning) makes the missing snapshot at once.
  * Page /weekly_csv shows the saved days; the button 'Download the last 7 days' gives ONE ZIP with a folder per day. A single day can be downloaded too, and a snapshot can be made by hand.
  * Copies older than KEEP_DAYS are deleted automatically.

It only READS pages that already exist. Any error is caught and logged. Needs no settings.
"""
import os
import re
import io
import json
import time
import shutil
import zipfile
import logging
import tempfile
import threading
from datetime import datetime, timezone, timedelta

log = logging.getLogger("weekly_csv")
IST = timezone(timedelta(hours=5, minutes=30))

ON = True
SNAP_MIN = 20 * 60 + 30            # weekdays at this time (minutes of the day, IST) the daily copy is made (after the last scan of the day)
CATCHUP_UNTIL = 9 * 60 + 10        # a weekday copy that was missed is still made until this time next morning (before the new day's scans overwrite the files)
KEEP_DAYS = 14                     # days kept on the disk
WEEK_DAYS = 7                      # days in the weekly ZIP
MAX_BYTES = 60 * 1024 * 1024       # one file larger than this is not copied

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")      # the same folder as spurt10_live.RESULTS_DIR (app.py links it to the disk); spurt10_live is NOT imported here on purpose
ARCH = os.path.join(RESULTS_DIR, "csv_archive")

_lock = threading.RLock()
_st = {"msg": "-", "running": False, "last": "-"}
_started = False
_app = None


def _now():
    return datetime.now(IST)


def _dmy(day):
    return day[8:10] + "-" + day[5:7] + "-" + day[0:4]


def _safe(name):
    name = re.sub(r"[^A-Za-z0-9._\-() ]", "_", str(name or "")).strip()
    return name[:120] or "file.csv"


def _fname(resp, rule):
    cd = resp.headers.get("Content-Disposition", "") or ""
    m = re.search(r'filename\*?=(?:UTF-8\'\')?"?([^";]+)"?', cd)
    if m:
        return _safe(m.group(1))
    return _safe(rule.strip("/").replace("/", "_") + ".csv")


def _routes(app):
    """Every CSV page of the app without a variable part in its address: [(rule, endpoint)]."""
    out = []
    try:
        for r in app.url_map.iter_rules():
            ru = r.rule
            if "GET" not in (r.methods or ()) or "<" in ru or not ru.lower().endswith(".csv"):
                continue
            if ru.startswith("/weekly_csv") or ru.startswith("/static"):
                continue
            out.append((ru, r.endpoint))
    except Exception as e:
        log.warning("weekly_csv: route list failed: %s", e)
    return sorted(set(out))


def snapshot(app, day=None, routes=None):
    """Copies every CSV page into csv_archive/<day>/. Returns the manifest dict. Never raises."""
    man = {"day": day, "made": "", "files": [], "skipped": 0, "errors": []}
    try:
        day = day or _now().strftime("%Y-%m-%d")
        man["day"] = day
        folder = os.path.join(ARCH, day)
        tmpf = folder + ".tmp"
        os.makedirs(ARCH, exist_ok=True)
        try:
            os.mkdir(tmpf)                                              # atomic: when two workers start together only one makes the copy
        except FileExistsError:
            if time.time() - os.path.getmtime(tmpf) < 1800:
                man["errors"].append("another copy is being made")
                return man
            shutil.rmtree(tmpf, ignore_errors=True)
            os.mkdir(tmpf)
        used = set()
        t0 = time.time()
        for rule, ep in (routes if routes is not None else _routes(app)):
            try:
                with app.test_request_context(rule):
                    rv = app.view_functions[ep]()
                    resp = app.make_response(rv)
                    try:
                        resp.direct_passthrough = False
                    except Exception:
                        pass
                    ok = resp.status_code == 200
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    csvlike = ("csv" in ctype) or ("attachment" in (resp.headers.get("Content-Disposition") or "").lower())
                    data = resp.get_data() if (ok and csvlike) else b""
                if not data or len(data) > MAX_BYTES:
                    man["skipped"] += 1
                    continue
                name = _fname(resp, rule)
                if name in used:
                    name = _safe(rule.strip("/").replace("/", "_")) + "__" + name
                used.add(name)
                with open(os.path.join(tmpf, name), "wb") as f:
                    f.write(data)
                man["files"].append({"name": name, "rule": rule, "bytes": len(data)})
            except Exception as e:
                man["errors"].append("%s: %s" % (rule, str(e)[:120]))
        man["made"] = _now().strftime("%Y-%m-%d %H:%M")
        man["seconds"] = round(time.time() - t0, 1)
        with open(os.path.join(tmpf, "_manifest.json"), "w") as f:
            json.dump(man, f)
        if os.path.isdir(folder):
            shutil.rmtree(folder, ignore_errors=True)
        os.replace(tmpf, folder)
        _tidy()
        _st.update(last="%s: %d files, %d empty/skipped, %d errors, %ss" % (man["made"], len(man["files"]), man["skipped"], len(man["errors"]), man["seconds"]), msg="ok")
        if man["errors"]:
            log.warning("weekly_csv: %d page(s) failed: %s", len(man["errors"]), "; ".join(man["errors"][:5]))
    except Exception as e:
        log.warning("weekly_csv snapshot failed: %s", e)
        man["errors"].append(str(e)[:200])
    return man


def _tidy():
    try:
        lim = (_now() - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        for d in os.listdir(ARCH):
            p = os.path.join(ARCH, d)
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d < lim and os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)
            elif d.endswith(".tmp") and os.path.isdir(p) and time.time() - os.path.getmtime(p) > 3600:
                shutil.rmtree(p, ignore_errors=True)
    except Exception as e:
        log.warning("weekly_csv tidy failed: %s", e)


def days():
    """Saved days, newest first: [(day, manifest-or-{})]."""
    out = []
    try:
        for d in sorted(os.listdir(ARCH), reverse=True):
            p = os.path.join(ARCH, d)
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and os.path.isdir(p):
                try:
                    with open(os.path.join(p, "_manifest.json")) as f:
                        out.append((d, json.load(f)))
                except Exception:
                    out.append((d, {}))
    except Exception:
        pass
    return out


def due(now=None, have=None):
    """The day whose copy should be made now, or None: a weekday after SNAP_MIN, or the morning after (until CATCHUP_UNTIL) when that weekday's copy is missing."""
    now = now or _now()
    have = have if have is not None else {d for d, _m in days()}
    m = now.hour * 60 + now.minute
    day = None
    if m >= SNAP_MIN and now.weekday() < 5:
        day = now
    elif m < CATCHUP_UNTIL and (now - timedelta(days=1)).weekday() < 5:
        day = now - timedelta(days=1)
    if day is None:
        return None
    ds = day.strftime("%Y-%m-%d")
    return None if ds in have else ds


def _run(app, day=None):
    if _st["running"]:
        return
    _st["running"] = True
    try:
        snapshot(app, day)
    finally:
        _st["running"] = False


def _loop(app):
    time.sleep(90)
    while True:
        try:
            dd = due() if ON else None
            if dd:
                _run(app, dd)
            time.sleep(60)
        except Exception as e:
            log.error("weekly_csv cycle failed: %s", e)
            time.sleep(120)


def zip_file(day_list):
    """Builds a ZIP of the given saved days on the disk; returns (path, name). The caller removes the file."""
    fd, path = tempfile.mkstemp(suffix=".zip", prefix="csvweek_")
    os.close(fd)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for d in day_list:
            p = os.path.join(ARCH, d)
            if not os.path.isdir(p):
                continue
            for fn in sorted(os.listdir(p)):
                if fn.startswith("_") or fn.endswith(".tmp"):
                    continue
                z.write(os.path.join(p, fn), "%s/%s" % (_dmy(d), fn))
    last = day_list[0] if day_list else _now().strftime("%Y-%m-%d")
    first = day_list[-1] if day_list else last
    return path, ("csv_week_%s_to_%s.zip" % (_dmy(first), _dmy(last))) if first != last else ("csv_%s.zip" % _dmy(last))


def install(app=None):
    global _started, _app
    try:
        if not ON or app is None:
            return
        _app = app
        if not _started:
            _started = True
            threading.Thread(target=_loop, args=(app,), daemon=True, name="weekly-csv").start()
        if any(r.rule == "/weekly_csv" for r in app.url_map.iter_rules()):
            return
        from flask import send_file, after_this_request, redirect, request, abort

        def page():
            return page_html()

        def run_now():
            threading.Thread(target=_run, args=(app,), daemon=True, name="weekly-csv-now").start()
            time.sleep(0.5)
            return redirect("/weekly_csv")

        def week_zip():
            ds = [d for d, _m in days()][:WEEK_DAYS]
            if not ds:
                return "No copy saved yet. The first one is made at 20:30 on a weekday; or press 'Make a copy now' on /weekly_csv.", 404
            path, name = zip_file(ds)

            @after_this_request
            def _rm(resp):
                try:
                    os.remove(path)
                except Exception:
                    pass
                return resp
            return send_file(path, mimetype="application/zip", as_attachment=True, download_name=name)

        def day_zip(day):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day or "") or not os.path.isdir(os.path.join(ARCH, day)):
                abort(404)
            path, name = zip_file([day])

            @after_this_request
            def _rm(resp):
                try:
                    os.remove(path)
                except Exception:
                    pass
                return resp
            return send_file(path, mimetype="application/zip", as_attachment=True, download_name=name)

        app.add_url_rule("/weekly_csv", "weekly_csv_page", page)
        app.add_url_rule("/weekly_csv/run", "weekly_csv_run", run_now)
        app.add_url_rule("/weekly_csv.zip", "weekly_csv_zip", week_zip)
        app.add_url_rule("/weekly_csv/<day>.zip", "weekly_csv_day_zip", day_zip)
    except Exception as e:
        log.warning("weekly_csv install failed: %s", e)


def page_html():
    import html as _h
    try:
        css = ("<style>body{font-family:Arial,sans-serif;margin:12px;background:#0f1218;color:#e6e9ef}table{border-collapse:collapse;margin:12px 0 22px}th,td{border:1px solid #2a3140;padding:6px 9px;"
               "font-size:14px;text-align:right}th{background:#1b2230}td:first-child{text-align:left}.m{color:#aab;font-size:13px;margin:6px 0 12px;max-width:980px}a{color:#6cb6ff}"
               ".bt{display:inline-block;background:#2563eb;color:#fff;padding:10px 16px;border-radius:6px;text-decoration:none;font-size:15px}.g{background:#334155}</style>")
        ds = days()
        rows = ""
        for d, m in ds:
            nf = len(m.get("files", [])) if m else 0
            mb = sum(x.get("bytes", 0) for x in m.get("files", [])) / 1048576.0 if m else 0
            rows += ("<tr><td>%s (%s)</td><td>%d</td><td>%.1f MB</td><td>%s</td><td>%d</td><td><a href='/weekly_csv/%s.zip' target='_blank' rel='noopener'>download this day</a></td></tr>"
                     % (d, datetime.strptime(d, "%Y-%m-%d").strftime("%a"), nf, mb, _h.escape(str(m.get("made", "-")) if m else "-"), len(m.get("errors", [])) if m else 0, d))
        tbl = ("<table><tr><th>Day</th><th>CSV files</th><th>Size</th><th>Copy made at</th><th>Pages that failed</th><th></th></tr>%s</table>" % rows) if rows else "<p>No copy saved yet.</p>"
        top = ("<h2>WEEKLY CSV DOWNLOAD</h2><div class='m'>The scanner opens every CSV page of the app by itself on weekdays at 20:30 and keeps a copy for %d days. On Saturday or Sunday press the blue button: ONE ZIP with a folder "
               "per day (the last %d saved days). Nothing else needs to be downloaded. Files are the same ones the normal CSV links give; an empty or missing page is left out.</div>"
               "<p><a class='bt' href='/weekly_csv.zip' target='_blank' rel='noopener'>Download the last %d days (one ZIP)</a> &nbsp; <a class='bt g' href='/weekly_csv/run'>Make a copy now</a></p>"
               "<div class='m'>Last copy: %s%s</div>" % (KEEP_DAYS, WEEK_DAYS, WEEK_DAYS, _h.escape(_st["last"]), " (running now - reload in a minute)" if _st["running"] else ""))
        return '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Weekly CSV</title>' + css + "</head><body>" + top + tbl + "</body></html>"
    except Exception as e:
        return "<p>Weekly CSV page error: %s</p>" % _h.escape(str(e))
