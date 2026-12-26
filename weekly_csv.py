# VERSION: weekly_csv v6 (26 Dec 2026, Khagen: "why there is overlapping in the days") = v5 + the weekly ZIP is now ONE CALENDAR WEEK (Monday to Friday), not the last 7 saved days, so two weekly ZIPs never share a day.
#   Before the first copy of a new week is made (Monday until 20:30) the button still gives the finished week. Second button: the week before. The daily copies and the order book saving are unchanged.
# (older) VERSION: weekly_csv v5 (25 Dec 2026) = v4 + CSVs of scans that are switched off on /scan_switches are left out of the daily copy.
# -*- coding: utf-8 -*-
# VERSION: weekly_csv v4 (24 Dec 2026, Khagen: "the order book of dhan daily will be saved and weekends I will download") = v3 + DHAN ORDER BOOK: every weekday after 15:45 IST the day's order list is read
#   from Dhan (read only) and kept on the disk; it is added to the same weekly ZIP and day ZIP, ONLY when the admin downloads (a guest gets the ZIP exactly as before). All other CSV copies are unchanged.
# (older) VERSION: weekly_csv v3 (13 Dec 2026) = v2 without importing spurt10_live (that early import made the old Alert register page win on /alerts). v2 = v1 with the daily copy at 20:30 (after the last scan of the day) and a catch-up until 09:10 next morning. v1 = NEW FILE (named by Khagen 13 Dec 2026: "make it for weekly download"). Reads the existing CSV pages only; changes no scanner, no bridge, no order.
"""
weekly_csv.py - ONE weekly download of every CSV of the scanner

WHY
  Many CSV links give only the latest scan or only 'today' (the next day they are overwritten). To keep a whole week you had to download them every day.
  Now the scanner keeps a copy by itself and you download once, on Saturday or Sunday.

HOW
  * Every weekday at 20:30 IST (after the close and after the last scan of the day) the scanner opens each CSV page of the app by itself (the same pages and the same files you get with the
    download links) and saves a copy in results/csv_archive/<date>/ (on the persistent disk when the disk is attached). A restart after 20:30 (or before 09:10 next morning) makes the missing snapshot at once.
  * Page /weekly_csv shows the saved days; the button 'Download this week' gives ONE ZIP of that calendar week (Monday to Friday) with a folder per day. A single day can be downloaded too, and a snapshot can be made by hand.
  * Copies older than KEEP_DAYS are deleted automatically.

It only READS pages that already exist. Any error is caught and logged. Needs no settings.
"""
import os
import re
import io
import csv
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
MAX_BYTES = 60 * 1024 * 1024       # one file larger than this is not copied

RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")      # the same folder as spurt10_live.RESULTS_DIR (app.py links it to the disk); spurt10_live is NOT imported here on purpose
ARCH = os.path.join(RESULTS_DIR, "csv_archive")

ORDERS_ON = True
ORDER_SLOTS = (15 * 60 + 45, 20 * 60 + 35, 23 * 60 + 40)     # IST minutes: the order book is read after each of these times (the last read has the final status, also of MCX orders)
ORDER_RETRY_SEC = 600              # a failed read is tried again after this long
ORDER_ALERT_MIN = 21 * 60          # still nothing saved at this time: one alert, so the CSV can be downloaded from Dhan by hand the same day
ORDERS_KEEP_DAYS = 400
ORDERS_DIR = os.path.join(RESULTS_DIR, "dhan_orders")
ORDER_COLS = ["Date", "Time", "Last update", "Stock", "Buy/Sell", "Product", "Qty", "Filled qty", "Order type", "Price", "Trigger price", "Avg price", "Status", "Reason", "Order tag"]
WEEK_EXTRA = ["First SL (fill in)", "Setup (fill in)", "Rule followed (fill in)"]

_lock = threading.RLock()
_ost = {"try_at": 0.0, "msg": "-", "alerted": ""}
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


def _switched_off(rule):
    try:
        import scan_switch
        return scan_switch.off_path(rule)
    except Exception:
        return False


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
                if _switched_off(rule):                                 # v5: the CSV of a scan that is switched off is not copied again every day
                    man["skipped"] += 1
                    continue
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


def week_days(day_list, back=0):
    """The saved days of ONE calendar week (Monday to Friday), newest first. back=0: the week of the newest saved day; back=1: the week before."""
    if not day_list:
        return [], "", ""
    n = datetime.strptime(max(day_list), "%Y-%m-%d")
    mon = n - timedelta(days=n.weekday() + 7 * back)
    a, b = mon.strftime("%Y-%m-%d"), (mon + timedelta(days=4)).strftime("%Y-%m-%d")
    return [d for d in sorted(day_list, reverse=True) if a <= d <= b], a, b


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


# ------------------------------------------------------------------ DHAN ORDER BOOK (v4) - read only, never places / changes / cancels anything
def _is_admin():
    """True only inside a page request of the logged-in admin. Any doubt = False."""
    try:
        from flask import has_request_context, session
        return bool(has_request_context() and session.get("user") and session.get("role") == "admin")
    except Exception:
        return False


def _opath(day):
    return os.path.join(ORDERS_DIR, day + ".json")


def _oload(day):
    try:
        with open(_opath(day), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) and isinstance(d.get("orders"), dict) else {}
    except Exception:
        return {}


def order_days():
    """Days with a saved order book, newest first."""
    try:
        return sorted((n[:-5] for n in os.listdir(ORDERS_DIR) if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", n)), reverse=True)
    except Exception:
        return []


def _dhan_list(path):
    """(list, "") or (None, reason). The token is read at every call, so a renewed token is used at once. The reason never contains the token."""
    try:
        import requests
        tok, cid = os.environ.get("DHAN_ACCESS_TOKEN", "").strip(), os.environ.get("DHAN_CLIENT_ID", "").strip()
        if not tok:
            return None, "no Dhan token"
        base = os.environ.get("DHAN_BASE_URL", "https://api.dhan.co/v2").rstrip("/")
        px = os.environ.get("DHAN_PROXY_URL", "").strip()
        r = requests.get(base + path, headers={"access-token": tok, "client-id": cid, "Content-Type": "application/json"}, timeout=20, proxies={"https": px, "http": px} if px else None)
        if r.status_code != 200:
            return None, "Dhan answered HTTP %s" % r.status_code
        j = r.json()
        return (j, "") if isinstance(j, list) else (None, "unexpected answer from Dhan")
    except Exception as e:
        return None, "Dhan could not be reached (%s)" % type(e).__name__


def _num(v):
    try:
        f = float(v)
        return "" if f == 0 else round(f, 4)
    except (TypeError, ValueError):
        return ""


def _int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return ""


def _tag(cid):
    """The order's own tag (correlation id): the bridge writes one, e.g. ...-SWSL-... for its swing SL. Blank when there is none."""
    c = str(cid or "").strip()
    me = os.environ.get("DHAN_CLIENT_ID", "").strip()
    return "" if c in ("NA", "None", "null", "0") or (me and me in c) else c


def _row(o, day, otype=None, parent=None):
    """One order -> plain dict, or None when it belongs to another day (Dhan can still list the previous trading day on a holiday). No client id is kept."""
    p = parent or o
    t = str(o.get("createTime") or p.get("createTime") or "")
    if re.match(r"\d{4}-\d{2}-\d{2}", t) and t[:10] != day:
        return None
    u = str(o.get("updateTime") or p.get("updateTime") or "")
    status = str(o.get("orderStatus") or o.get("legStatus") or "")
    reason = str(o.get("omsErrorDescription") or "")
    if reason.strip().upper() in ("NA", "NONE", "NULL", "CONFIRMED", "TRADE CONFIRMED", "TRADED"):
        reason = ""
    qty = _int(o.get("quantity") if o.get("quantity") is not None else p.get("quantity"))
    filled = o.get("filledQty")
    return {"Date": day, "Time": t[11:19], "Last update": u[11:19], "Stock": str(o.get("tradingSymbol") or p.get("tradingSymbol") or o.get("securityId") or p.get("securityId") or ""),
            "Buy/Sell": str(o.get("transactionType") or p.get("transactionType") or ""), "Product": str(o.get("productType") or p.get("productType") or ""),
            "Qty": qty, "Filled qty": _int(filled) if filled is not None else (qty if status.upper() == "TRADED" else ""), "Order type": otype or str(o.get("orderType") or ""),
            "Price": _num(o.get("price")), "Trigger price": _num(o.get("triggerPrice")), "Avg price": _num(o.get("averageTradedPrice")), "Status": status, "Reason": reason,
            "Order tag": _tag(p.get("correlationId"))}


def save_orders(day=None):
    """Reads today's order list from Dhan and saves it. Returns (ok, text). Orders saved earlier are kept, their status is refreshed. Never raises."""
    now = _now()
    today = now.strftime("%Y-%m-%d")
    day = day or today
    if day != today:
        return False, "Dhan gives the order list of the current day only"
    try:
        _ost["try_at"] = time.time()
        rows, why = _dhan_list("/orders")
        if rows is None:
            _ost["msg"] = "%s: not saved - %s" % (now.strftime("%d %b %H:%M"), why)
            log.warning("dhan orders not saved: %s", why)
            return False, why
        sup, _w2 = _dhan_list("/super/orders")                      # best effort: orders with their own target + SL
        new = {}
        for o in rows:
            if isinstance(o, dict):
                r = _row(o, day)
                if r and o.get("orderId"):
                    new[str(o["orderId"])] = r
        for o in (sup or []):
            if not isinstance(o, dict) or not o.get("orderId"):
                continue
            oid = str(o["orderId"])
            r = _row(o, day, "SUPER " + str(o.get("orderType") or ""))
            if not r:
                continue
            new.setdefault(oid, r)
            for lg in (o.get("legDetails") or []):
                nm = str(lg.get("legName") or "")
                lid = str(lg.get("orderId") or "")
                if nm in ("", "ENTRY_LEG") or (lid and lid != oid and lid in new):
                    continue
                l = dict(lg)
                l.setdefault("quantity", lg.get("totalQuantity") or lg.get("remainingQuantity") or o.get("quantity"))
                l["transactionType"] = lg.get("transactionType") or {"BUY": "SELL", "SELL": "BUY"}.get(str(o.get("transactionType")), "")
                x = _row(l, day, "SUPER " + nm, parent=o)
                if x:
                    new[oid + "/" + nm] = x
        if not new and now.weekday() >= 5:
            return True, "no orders today (weekend)"
        with _lock:
            have = _oload(day).get("orders", {})
            have.update(new)
            os.makedirs(ORDERS_DIR, exist_ok=True)
            tmp = "%s.%d.tmp" % (_opath(day), os.getpid())
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"day": day, "saved": now.strftime("%Y-%m-%d %H:%M:%S"), "orders": have}, f)
            os.replace(tmp, _opath(day))
        _ost["msg"] = "%s: %d orders saved" % (now.strftime("%d %b %H:%M"), len(have))
        lim = (now - timedelta(days=ORDERS_KEEP_DAYS)).strftime("%Y-%m-%d")
        for d in order_days():
            if d < lim:
                os.remove(_opath(d))
        return True, "%d orders saved" % len(have)
    except Exception as e:
        _ost["msg"] = "%s: not saved - %s" % (now.strftime("%d %b %H:%M"), type(e).__name__)
        log.warning("dhan orders not saved: %s", e)
        return False, type(e).__name__


def orders_due(now=None, saved=None):
    """True on a weekday when the last slot that has passed is newer than the saved copy of today."""
    now = now or _now()
    if not ORDERS_ON or now.weekday() >= 5:
        return False
    m = now.hour * 60 + now.minute
    past = [s for s in ORDER_SLOTS if m >= s]
    if not past:
        return False
    day = now.strftime("%Y-%m-%d")
    saved = saved if saved is not None else _oload(day).get("saved", "")
    return (saved or "") < "%s %02d:%02d:00" % (day, past[-1] // 60, past[-1] % 60)


def _orders_cycle():
    now = _now()
    if not orders_due(now) or time.time() - _ost["try_at"] < ORDER_RETRY_SEC:
        return
    ok, why = save_orders()
    day = now.strftime("%Y-%m-%d")
    if not ok and now.hour * 60 + now.minute >= ORDER_ALERT_MIN and _ost["alerted"] != day and not _oload(day):
        _ost["alerted"] = day
        try:
            import dhan_token_renew
            dhan_token_renew._notify("[Scanner] Today's Dhan order book is NOT saved", "Reason: %s. Download today's orders CSV from Dhan by hand before midnight. The scanner keeps trying." % why, "high")
        except Exception as e:
            log.warning("dhan orders alert failed: %s", e)


def _csv_text(rows, cols):
    s = io.StringIO()
    w = csv.writer(s, lineterminator="\r\n")
    w.writerow(cols)
    for r in rows:
        w.writerow([r.get(c, "") for c in cols])
    return "\ufeff" + s.getvalue()                                  # the mark lets Excel open it correctly


def _orows(day):
    return sorted(_oload(day).get("orders", {}).values(), key=lambda r: (r.get("Time", ""), r.get("Stock", "")))


def _zip_orders(z, day_list, week):
    """Adds the saved order books of these days to an open ZIP."""
    ds = sorted(d for d in day_list if os.path.exists(_opath(d)))
    for d in ds:
        z.writestr("%s/dhan_orders_%s.csv" % (_dmy(d), d), _csv_text(_orows(d), ORDER_COLS))
    if week and ds:
        z.writestr("dhan_orders_week.csv", _csv_text([r for d in ds for r in _orows(d)], ORDER_COLS + WEEK_EXTRA))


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
            _orders_cycle()
        except Exception as e:
            log.warning("dhan orders cycle failed: %s", e)
        try:
            dd = due() if ON else None
            if dd:
                _run(app, dd)
            time.sleep(60)
        except Exception as e:
            log.error("weekly_csv cycle failed: %s", e)
            time.sleep(120)


def zip_file(day_list, order_list=None, week=False):
    """Builds a ZIP of the given saved days on the disk; returns (path, name). The caller removes the file. order_list = days whose Dhan order book is added (admin only)."""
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
        if order_list:
            _zip_orders(z, order_list, week)
    if order_list:
        day_list = sorted(set(day_list) | set(order_list), reverse=True)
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
            if ORDERS_ON and _is_admin():
                save_orders()
            threading.Thread(target=_run, args=(app,), daemon=True, name="weekly-csv-now").start()
            time.sleep(0.5)
            return redirect("/weekly_csv")

        def week_zip():
            back = 1 if request.args.get("week") == "before" else 0
            have = [d for d, _m in days()]
            ds, a, b = week_days(have, back)
            od = []
            if _is_admin():
                od = order_days()
                od = [d for d in od if a <= d <= b] if have else week_days(od, back)[0]
            if not ds and not od:
                return "No copy saved for this week. A copy is made at 20:30 on every weekday; or press 'Make a copy now' on /weekly_csv.", 404
            path, name = zip_file(ds, od, True)

            @after_this_request
            def _rm(resp):
                try:
                    os.remove(path)
                except Exception:
                    pass
                return resp
            return send_file(path, mimetype="application/zip", as_attachment=True, download_name=name)

        def day_zip(day):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day or ""):
                abort(404)
            od = [day] if (_is_admin() and os.path.exists(_opath(day))) else []
            if not os.path.isdir(os.path.join(ARCH, day)) and not od:
                abort(404)
            path, name = zip_file([day], od)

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


def _wl(ds, back):
    w = week_days([d for d, _m in ds], back)[0]
    return (" (%s to %s, %d days)" % (_dmy(w[-1])[:5], _dmy(w[0])[:5], len(w))) if w else " (no days saved)"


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
               "per day (Monday to Friday of one week, so two weekly ZIPs never share a day). Nothing else needs to be downloaded. Files are the same ones the normal CSV links give; an empty or missing page is left out.</div>"
               "<p><a class='bt' href='/weekly_csv.zip' target='_blank' rel='noopener'>Download this week%s</a> &nbsp; <a class='bt g' href='/weekly_csv.zip?week=before' target='_blank' rel='noopener'>The week before%s</a> &nbsp; <a class='bt g' href='/weekly_csv/run'>Make a copy now</a></p>"
               "<div class='m'>Last copy: %s%s</div>" % (KEEP_DAYS, _wl(ds, 0), _wl(ds, 1), _h.escape(_st["last"]), " (running now - reload in a minute)" if _st["running"] else ""))
        if _is_admin():
            orow = "".join("<tr><td>%s (%s)</td><td>%d</td><td>%s</td><td><a href='/weekly_csv/%s.zip' target='_blank' rel='noopener'>download this day</a></td></tr>"
                           % (d, datetime.strptime(d, "%Y-%m-%d").strftime("%a"), len(o.get("orders", {})), _h.escape(str(o.get("saved", "-"))[11:16]), d)
                           for d, o in ((d, _oload(d)) for d in order_days()[:10]))
            tbl += ("<h3>DHAN ORDER BOOK (only you, the admin, see this and get it in the ZIP)</h3><div class='m'>Read from Dhan on weekdays after 15:45 and refreshed in the evening. In the ZIP: one dhan_orders file per day and "
                    "dhan_orders_week.csv with all days in one sheet. Last read: %s</div>" % _h.escape(_ost["msg"])
                    + (("<table><tr><th>Day</th><th>Orders</th><th>Saved at</th><th></th></tr>%s</table>" % orow) if orow else "<p>No order book saved yet.</p>"))
        return '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Weekly CSV</title>' + css + "</head><body>" + top + tbl + "</body></html>"
    except Exception as e:
        return "<p>Weekly CSV page error: %s</p>" % _h.escape(str(e))
