# VERSION: circuits v8 (29 Dec 2026) = v7 + the evening list checks WHICH day Dhan's circuits belong to. On 29 Dec at 19:21 Dhan still gave the circuits of the day that was over (middle of the band = the old close).
#   Then they are shown as today's, and the next day's are CALCULATED from the last price and the band (marked "about"). Stocks without a fixed band (F&O) show none.
# (older) circuits v7 (29 Dec 2026) = v6 + the evening read takes ALL NSE stocks (3 quote calls), works out each stock's price band in % and saves it. The box finds any stock, and a band that is
#   different from the last saved one is marked. The table shows the alert stocks until something is typed.
# (older) circuits v6 (29 Dec 2026) = v5 + after 16:00, before 09:00 and at the weekend the page also shows the circuits of the NEXT trading day for the last alert stocks.
#   They are read from Dhan when the page is opened (at most once an hour, one quote call) and kept apart (circuits_next.json): the day list, the phone alert line and the tracker copy never use them.
# (older) circuits v5 (28 Dec 2026) = v4 + quotes after 15:30 are not kept: Dhan changes to TOMORROW's circuits after the close, and these must not be mixed with today's high.
# (older) circuits v4 (28 Dec 2026) = v3 + a button that copies the circuits of today's alert stocks in one line, to paste into the Position Tracker (v27) on TradingView.
# (older) circuits v3 (28 Dec 2026) = the page lists every stock that came on the Alerts page (/alerts) today, all alert types, newest alert first, with the time and name of its last alert. A stock without an alert is not listed. The box on top only filters this list.
# (older) circuits v2 = only FIRST VOLUME alert stocks.
# (older) circuits v1 (28 Dec 2026) = page /circuits: the real upper / lower circuit price of every NSE stock, straight from the Dhan quotes the scanner already reads every 2 minutes (no extra Dhan calls),
# with "touched today: NO SELL". Also gives the circuit line for the FIRST VOLUME alert. Display only: it sends no orders and changes no signal.
import json
import logging
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone

log = logging.getLogger(__name__)
IST = timezone(timedelta(hours=5, minutes=30))
_lock = threading.Lock()
_mem = {"day": "", "at": "", "ts": 0.0, "s": {}}          # s: symbol -> [price, day high, day low, upper, lower]


def _now():
    return datetime.now(IST)


def _path():
    try:
        import spurt10_live as sp
        base = sp.RESULTS_DIR
    except Exception:
        base = "results"
    return os.path.join(base, "circuits.json")


def row(q, px):
    """[price, day high, day low, upper, lower] of one Dhan quote row, or None when it has no circuit."""
    try:
        up, lo = float(q.get("upper_circuit_limit") or 0), float(q.get("lower_circuit_limit") or 0)
        if up <= 0 or px <= 0:
            return None
        oh = q.get("ohlc") or {}
        hi, lw = float(oh.get("high") or 0), float(oh.get("low") or 0)
        return [px, max(hi, px), min(lw, px) if lw > 0 else px, up, lo]
    except Exception:
        return None


def store(rows, now=None):
    """Keep the rows of one quote read. Before 09:15 nothing is kept (Dhan can still show yesterday's high). Never raises."""
    try:
        now = now or _now()
        if not rows or not 9 * 60 + 15 <= now.hour * 60 + now.minute < 15 * 60 + 30 or now.weekday() >= 5:
            return
        with _lock:
            day = now.strftime("%Y-%m-%d")
            if _mem["day"] != day:
                old = _read()
                _mem.update(day=day, s=(old.get("s") or {}) if old.get("day") == day else {})
            _mem["s"].update(rows)
            _mem.update(at=now.strftime("%H:%M:%S"), ts=now.timestamp())
            p = _path()
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            tmp = "%s.%d.tmp" % (p, os.getpid())
            with open(tmp, "w") as f:
                json.dump(_mem, f, separators=(",", ":"))
            os.replace(tmp, p)
    except Exception as e:
        log.warning("circuits: could not store: %s", e)


def _read():
    try:
        with open(_path()) as f:
            a = json.load(f)
        return a if isinstance(a, dict) else {}
    except Exception:
        return {}


def data():
    with _lock:
        mem = dict(_mem, s=dict(_mem["s"]))
    disk = _read()                                           # the page can run in another process than the scan
    return disk if float(disk.get("ts") or 0) > float(mem["ts"] or 0) else mem


def line(sym, high=0.0, t2=0.0, now=None):
    """One line for the phone alert, '' when there is no quote of today for this stock. Never raises."""
    try:
        d = data()
        if d.get("day") != (now or _now()).strftime("%Y-%m-%d") or sym not in d["s"]:
            return ""
        px, hi, lw, up, lo = d["s"][sym]
        hi = max(hi, float(high or 0))
        s = "Upper circuit %.2f | day high %.2f | %s" % (up, hi, "TOUCHED: NO SELL TODAY" if hi >= up - 0.001 else "not touched")
        if t2 and t2 >= up - 0.001:
            s += "\nT2 is AT / BEYOND the circuit"
        return s
    except Exception:
        return ""


def _alerted(day, known):
    """[[symbol, time of its last alert, alert name], ...] of the stocks on the Alerts page of that day, newest first. known = the symbols that have a quote."""
    try:
        import auth_gate as ag
        seen, out = set(), []
        for r in ag._feed_all():                             # newest first
            t = float(r.get("t", 0) or 0)
            if ag._ist_day(t) != day:
                continue
            name = re.sub(r"^(\[[^\]]*\]\s*)+", "", str(r.get("title", ""))).strip()
            words = re.split(r"[\s|,:;]+", name)
            for ln in str(r.get("msg", "")).splitlines():
                words += re.split(r"[\s|,:;]+", ln.strip())[:5]
            for w in words:
                w = w.strip("()[]*.")
                if w in known and w not in seen:
                    seen.add(w)
                    short = re.sub(r"\s*(-\s*%s|\(\d+\)|-\s*\d+ new.*)\s*$" % re.escape(w), "", name)
                    out.append([w, ag._ist(t).split(" IST")[0].split(" ")[-1], short[:46]])
        return out
    except Exception as e:
        log.warning("circuits: alerts could not be read: %s", e)
        return []


# ---- v6: circuits of the next trading day, only outside market hours -------------------------------------------------
NEXT_KEEP_SEC = 3600
_nx = {"ts": 0.0, "at": "", "day": "", "s": {}, "fv": [], "chg": {}, "kind": ""}
_nx_state = {"busy": False, "err": "", "tried": 0.0}


def _is_night(now):
    m = now.hour * 60 + now.minute
    return now.weekday() >= 5 or m >= 16 * 60 or m < 9 * 60


def _nx_path():
    return os.path.join(os.path.dirname(_path()), "circuits_next.json")


def _session_end(now):
    """16:00 of the last weekday that is over: only prices read after it belong to the next trading day."""
    d = now.replace(hour=16, minute=0, second=0, microsecond=0)
    while d > now or d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.timestamp()


def _band(r):
    """Price band in % from the upper and lower circuit (5, 10, 20 ...), None when it cannot be known."""
    up, lo = r[3], r[4]
    return round((up - lo) / (up + lo) * 100.0, 1) if up > 0 and lo > 0 else None


FIXED_BANDS = (2.0, 5.0, 10.0, 20.0)


def _fixed_band(r):
    b = _band(r)
    for x in FIXED_BANDS:
        if b is not None and abs(b - x) <= 0.25:
            return x
    return None


def _kind(rows):
    """"next" when the middle of Dhan's band is the last price for most stocks (= the band of the coming day), "today" when it is still the older close, "" when it cannot be told."""
    d = sorted(abs((r[3] + r[4]) / 2.0 / r[0] - 1.0) * 100.0 for r in rows.values() if r[0] >= 20 and _fixed_band(r))
    if len(d) < 50:
        return ""
    return "next" if d[int(len(d) * 0.6)] < 0.5 else "today"


def _calc_up(px, band):
    up = px * (1 + band / 100.0)
    t = 0.01 if px < 250 else 0.05 if px <= 1000 else 0.10 if px <= 5000 else 0.5 if px <= 10000 else 1.0
    return round(int(up / t + 1e-6) * t, 2)


def _band_changes(rows, now):
    """{symbol: old band %} against the last saved evening that belongs to an earlier session; on the same evening the marks are kept."""
    try:
        with open(_nx_path()) as f:
            a = json.load(f)
    except Exception:
        return {}
    if float(a.get("ts") or 0) >= _session_end(now):
        return a.get("chg") or {}
    out = {}
    for k, r in (a.get("s") or {}).items():
        if k in rows:
            o, n = _fixed_band(r), _fixed_band(rows[k])
            if o and n and abs(o - n) > 0.6:
                out[k] = o
    return out


def _nx_data(now):
    best = dict(_nx)
    try:
        with open(_nx_path()) as f:
            a = json.load(f)
        if float(a.get("ts") or 0) > best["ts"]:
            best = a
    except Exception:
        pass
    return best if float(best.get("ts") or 0) >= _session_end(now) else None


def _nx_read(now):
    """One read of all NSE stocks. Never raises."""
    try:
        import spurt10_live as sp
        ids = dict(sp._load_universe())
        fv, day = [], ""
        for back in range(0, 6):
            day = (now - timedelta(days=back)).strftime("%Y-%m-%d")
            fv = _alerted(day, ids)
            if fv:
                break
        rows = {}
        syms = list(ids)
        for i in range(0, len(syms), 1000):
            part = {str(ids[x]): x for x in syms[i:i + 1000]}
            resp = sp.ls._dhan_post("marketfeed/quote", {"NSE_EQ": [int(k) for k in part]}, "circuits of the next day")
            for sid, q in ((resp.json().get("data") or {}).get("NSE_EQ") or {}).items():
                sym = part.get(str(sid))
                try:
                    r = row(q, float(q.get("last_price"))) if sym else None
                except (TypeError, ValueError, AttributeError):
                    r = None
                if r:
                    rows[sym] = r
            time.sleep(1.1)
        if not rows:
            _nx_state["err"] = "Dhan gave no circuit prices."
            return
        _nx.update(ts=now.timestamp(), at=now.strftime("%d %b %H:%M"), day=day, s=rows, fv=[x for x in fv if x[0] in rows], chg=_band_changes(rows, now), kind=_kind(rows))
        _nx_state["err"] = ""
        p = _nx_path()
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
        tmp = "%s.%d.tmp" % (p, os.getpid())
        with open(tmp, "w") as f:
            json.dump(_nx, f, separators=(",", ":"))
        os.replace(tmp, p)
    except Exception as e:
        _nx_state["err"] = "Could not read Dhan: " + str(e)[:120]
        log.warning("circuits: next day read failed: %s", e)
    finally:
        _nx_state["busy"] = False


def _next(now):
    """The next-day part of the page data, None in market hours. Starts a read in the background when it is missing or older than an hour."""
    if not _is_night(now):
        return None
    d = _nx_data(now)
    t = now.timestamp()
    with _lock:
        if not _nx_state["busy"] and (d is None or t - d["ts"] > NEXT_KEEP_SEC) and t - _nx_state["tried"] > 60:
            _nx_state.update(busy=True, tried=t)
            threading.Thread(target=_nx_read, args=(now,), daemon=True, name="circuits-next").start()
    out = {"at": "", "day": "", "s": {}, "fv": [], "chg": {}, "kind": "", "busy": _nx_state["busy"], "err": _nx_state["err"]}
    if d:
        out.update(at=d["at"], day=d["day"], fv=d["fv"], chg=d.get("chg") or {}, kind=d.get("kind") or "",
                   s={k: [r[0], r[3], r[4], _fixed_band(r), _calc_up(r[0], _fixed_band(r)) if _fixed_band(r) else 0] for k, r in d["s"].items()})
    return out


PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Circuits</title><style>
body{font-family:Arial,sans-serif;margin:12px;color:#222}h2{margin:0 0 4px}h3{margin:18px 0 6px}input{font-size:17px;padding:8px;width:100%;max-width:380px;box-sizing:border-box;border:1px solid #888;border-radius:6px;margin:0 0 8px}button{font-size:16px;padding:9px 16px;border:0;border-radius:6px;background:#2f6fdc;color:#fff;margin:0 0 10px;cursor:pointer}small{color:#666;font-weight:normal}.m{color:#555;font-size:13px;margin:4px 0 10px}
.w{overflow-x:auto}table{border-collapse:collapse;font-size:14px}th,td{border:1px solid #ddd;padding:7px 8px;text-align:right;white-space:nowrap}th{background:#222;color:#fff}
td:first-child,th:first-child{text-align:left;font-weight:bold}.r{background:#c62828;color:#fff;font-weight:bold}.o{background:#ffe0b2}.g{color:#0a7d33}#old{background:#c62828;color:#fff;padding:8px;display:none;border-radius:6px;margin:6px 0}
</style></head><body><h2>Circuits</h2><div class="m"><a href="/">Home</a> &middot; real circuit prices from Dhan &middot; read at <b id="at">-</b> &middot; the page refreshes by itself</div>
<div id="old"></div><input id="q" placeholder="Find a stock, e.g. RAMKY" autocomplete="off" autocapitalize="characters"><div id="nx"></div><h3>Alert stocks today (<span id="n">0</span>)</h3><button id="cp">Copy for the tracker</button> <span class="m" id="cpm"></span><br><div class="w" id="fv"></div>
<div class="m">A stock with no fixed circuit (F&amp;O) shows Dhan's daily price range, which can be widened during the day.</div>
<script>
var D={s:{},fv:[]};
function f(x){return Number(x).toFixed(2)}
function esc(x){return String(x).replace(/&/g,'&amp;').replace(/</g,'&lt;')}
function tr(s,t,a){var r=D.s[s];if(!r)return '<tr><td>'+esc(s)+'<br><small>'+t+' '+esc(a)+'</small>'+'</td><td colspan=6>no quote yet</td></tr>';
var up=r[3],lo=r[4],T=r[1]>=up-0.001,L=lo>0&&r[2]<=lo+0.001,g=(up-r[0])/r[0]*100;
var st=T?'<td class=r>TOUCHED: NO SELL</td>':(up-r[1])/up<0.01?'<td class=o>very close</td>':'<td class=g>not touched</td>';
return '<tr><td>'+esc(s)+'<br><small>'+t+' '+esc(a)+'</small>'+'</td><td>'+f(r[0])+'</td><td>'+f(r[1])+'</td><td><b>'+f(up)+'</b></td>'+st+'<td>'+g.toFixed(1)+'%</td><td'+(L?' class=r':'')+'>'+(lo>0?f(lo):'-')+(L?' touched':'')+'</td></tr>'}
var H='<table><tr><th>Stock</th><th>Price</th><th>Day high</th><th>Upper circuit</th><th>Today</th><th>Room up</th><th>Lower circuit</th></tr>';
function tab(a){return a.length?H+a.join('')+'</table>':'<div class=m>No stock to show.</div>'}
function list(){var q=document.getElementById('q').value.toUpperCase().trim();document.getElementById('fv').innerHTML=tab(D.fv.filter(function(x){return !q||x[0].indexOf(q)>=0}).map(function(x){return tr(x[0],x[1],x[2])}))}
function nxt(){var n=D.nx,e=document.getElementById('nx');if(!n){e.innerHTML='';return}
var q=document.getElementById('q').value.toUpperCase().trim(),N=Object.keys(n.s).length,h='<h3>Price bands ('+N+' NSE stocks saved)</h3><div class=m>'+(n.at?'Read from Dhan '+esc(n.at)+'. '+(q?'Search in all stocks.':'Shown: the '+n.fv.length+' stocks with an alert on '+esc(n.day)+'. Type a name in the box to find any other stock.')+' For planning only: from 09:16 the list below has the live prices.'+(n.kind=='next'?'':' <b>Dhan has not changed to the next day yet, so "next day, about" is calculated from the last price and the band.</b>'):n.busy?'Reading Dhan now, about 15 seconds...':'No prices yet.')+(n.err?' <b>'+esc(n.err)+'</b>':'')+'</div>';
var A={},L;n.fv.forEach(function(x){A[x[0]]=x});L=q?Object.keys(n.s).filter(function(k){return k.indexOf(q)>=0}).sort(function(a,b){return (b.indexOf(q)==0)-(a.indexOf(q)==0)||(a<b?-1:1)}).slice(0,40):n.fv.map(function(x){return x[0]});
var a=L.map(function(k){var r=n.s[k],x=A[k],o=n.chg[k];return '<tr><td>'+esc(k)+(x?'<br><small>'+x[1]+' '+esc(x[2])+'</small>':'')+'</td><td>'+f(r[0])+'</td><td'+(o?' class=r':'')+'>'+(r[3]?r[3]+'%':'no fixed band')+(o?' (was '+o+'%)':'')+'</td><td>'+(n.kind=='next'?'<b>'+f(r[1])+'</b>':r[4]?'<b>'+f(r[4])+'</b>':'-')+'</td>'+(n.kind=='next'?'':'<td>'+f(r[1])+'</td>')+'</tr>'});
if(a.length)h+='<table><tr><th>Stock</th><th>Last price</th><th>Price band</th><th>'+(n.kind=='next'?'Upper circuit, next day':'Next day, about')+'</th>'+(n.kind=='next'?'':'<th>Dhan now (day that is over)</th>')+'</tr>'+a.join('')+'</table>';else if(q&&N)h+='<div class=m>No stock with this name.</div>';e.innerHTML=h;
if(n.busy&&!nxt.w){nxt.w=1;setTimeout(function(){nxt.w=0;load()},4000)}}
function draw(){nxt();document.getElementById('at').textContent=(D.day||'')+' '+(D.at||'no data yet, starts at about 09:16');
var o=document.getElementById('old');o.style.display=D.warn?'block':'none';o.textContent=D.warn||'';
list();document.getElementById('n').textContent=D.fv.length}
function txt(){var o=D.day+',',n=0;for(var i=0;i<D.fv.length;i++){var s=D.fv[i][0],r=D.s[s];if(!r)continue;var x=s.replace(/[-&]/g,'_')+' '+f(r[3])+',';if(o.length+x.length>3900)break;o+=x;n++}return [o,n]}
function copy(){var a=txt(),m=document.getElementById('cpm');if(!a[1]){m.textContent='Nothing to copy yet.';return}
var ok=function(){m.textContent='Copied '+a[1]+' stocks ('+D.day+'). Paste it into the last box of the tracker settings.'},no=function(){var t=document.createElement('textarea');t.value=a[0];document.body.appendChild(t);t.select();var g=false;try{g=document.execCommand('copy')}catch(e){}t.remove();if(g)ok();else m.textContent='Could not copy.'};
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(a[0]).then(ok,no);else no()}
document.getElementById('cp').addEventListener('click',copy);
function load(){fetch('/circuits?data=1',{cache:'no-store',credentials:'same-origin'}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){D=j;draw()}).catch(function(){var o=document.getElementById('old');o.style.display='block';o.textContent='Could not refresh. These prices may be old.'})}
document.getElementById('q').addEventListener('input',function(){list();nxt()});load();setInterval(load,30000);
</script></body></html>"""


def payload(now=None):
    now = now or _now()
    d = data()
    today = now.strftime("%Y-%m-%d")
    mins = now.hour * 60 + now.minute
    warn = ""
    if d.get("day") and d["day"] != today:
        warn = "OLD DATA of %s. Do not use it for today." % d["day"]
    elif d.get("day") and 9 * 60 + 20 <= mins <= 15 * 60 + 25 and now.timestamp() - float(d.get("ts") or 0) > 360:
        warn = "Last read %s: more than 6 minutes old. Check in Dhan." % d.get("at")
    al = d.get("s") or {}
    fv = _alerted(d.get("day") or today, al)
    return {"day": d.get("day", ""), "at": d.get("at", ""), "s": {x[0]: al[x[0]] for x in fv if x[0] in al}, "fv": fv, "warn": warn, "nx": _next(now)}


def install(app):
    if "circuits_page" in app.view_functions:
        return
    from flask import request, jsonify

    @app.route("/circuits")
    def circuits_page():
        return jsonify(payload()) if request.args.get("data") else PAGE
