# VERSION: circuits v5 (28 Dec 2026) = v4 + quotes after 15:30 are not kept: Dhan changes to TOMORROW's circuits after the close, and these must not be mixed with today's high.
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


PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Circuits</title><style>
body{font-family:Arial,sans-serif;margin:12px;color:#222}h2{margin:0 0 4px}h3{margin:18px 0 6px}input{font-size:17px;padding:8px;width:100%;max-width:380px;box-sizing:border-box;border:1px solid #888;border-radius:6px;margin:0 0 8px}button{font-size:16px;padding:9px 16px;border:0;border-radius:6px;background:#2f6fdc;color:#fff;margin:0 0 10px;cursor:pointer}small{color:#666;font-weight:normal}.m{color:#555;font-size:13px;margin:4px 0 10px}
.w{overflow-x:auto}table{border-collapse:collapse;font-size:14px}th,td{border:1px solid #ddd;padding:7px 8px;text-align:right;white-space:nowrap}th{background:#222;color:#fff}
td:first-child,th:first-child{text-align:left;font-weight:bold}.r{background:#c62828;color:#fff;font-weight:bold}.o{background:#ffe0b2}.g{color:#0a7d33}#old{background:#c62828;color:#fff;padding:8px;display:none;border-radius:6px;margin:6px 0}
</style></head><body><h2>Circuits</h2><div class="m"><a href="/">Home</a> &middot; real circuit prices from Dhan &middot; read at <b id="at">-</b> &middot; the page refreshes by itself</div>
<div id="old"></div><h3>Alert stocks today (<span id="n">0</span>)</h3><button id="cp">Copy for the tracker</button> <span class="m" id="cpm"></span><br><input id="q" placeholder="Filter this list, e.g. RAMKY" autocomplete="off" autocapitalize="characters"><div class="w" id="fv"></div>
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
function draw(){document.getElementById('at').textContent=(D.day||'')+' '+(D.at||'no data yet, starts at about 09:16');
var o=document.getElementById('old');o.style.display=D.warn?'block':'none';o.textContent=D.warn||'';
list();document.getElementById('n').textContent=D.fv.length}
function txt(){var o=D.day+',',n=0;for(var i=0;i<D.fv.length;i++){var s=D.fv[i][0],r=D.s[s];if(!r)continue;var x=s.replace(/[-&]/g,'_')+' '+f(r[3])+',';if(o.length+x.length>3900)break;o+=x;n++}return [o,n]}
function copy(){var a=txt(),m=document.getElementById('cpm');if(!a[1]){m.textContent='Nothing to copy yet.';return}
var ok=function(){m.textContent='Copied '+a[1]+' stocks ('+D.day+'). Paste it into the last box of the tracker settings.'},no=function(){var t=document.createElement('textarea');t.value=a[0];document.body.appendChild(t);t.select();var g=false;try{g=document.execCommand('copy')}catch(e){}t.remove();if(g)ok();else m.textContent='Could not copy.'};
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(a[0]).then(ok,no);else no()}
document.getElementById('cp').addEventListener('click',copy);
function load(){fetch('/circuits?data=1',{cache:'no-store',credentials:'same-origin'}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){D=j;draw()}).catch(function(){var o=document.getElementById('old');o.style.display='block';o.textContent='Could not refresh. These prices may be old.'})}
document.getElementById('q').addEventListener('input',list);load();setInterval(load,30000);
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
    return {"day": d.get("day", ""), "at": d.get("at", ""), "s": {x[0]: al[x[0]] for x in fv if x[0] in al}, "fv": fv, "warn": warn}


def install(app):
    if "circuits_page" in app.view_functions:
        return
    from flask import request, jsonify

    @app.route("/circuits")
    def circuits_page():
        return jsonify(payload()) if request.args.get("data") else PAGE
