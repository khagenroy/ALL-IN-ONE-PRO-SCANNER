# VERSION: scan_switch v3 (25 Dec 2026) = v2 + switches for the event reminders and the big news watch (event_scanner.py).
# (older) scan_switch v2 (25 Dec 2026, Khagen: "make switches for all the scan" + "mention the dependency of each other") = v1 + a switch for every other scan (these start ON) + every card shows what the scan NEEDS and what NEEDS IT.
# (older) v1 (25 Dec 2026, Khagen: "just keep the switch off for those marked scans, if required later I will make it on") = NEW FILE.
"""
SCAN SWITCHES - one ON / OFF switch per scan, page /scan_switches (admin only). The scans marked by Khagen on 25 Dec 2026 start OFF, all the others start ON.

OFF = the scan does no work and sends no alert, its button leaves the home page and its page says "switched off". Its old files stay on the disk.
ON  = it starts again by itself within a few minutes, no new upload and no restart needed.
Never switched: login / users, Dhan token renewal, the daily Dhan order book copy, the weekly ZIP, the alerts feed, the student paper-trading pages. If this file has any problem, all scans simply run as before.
"""
import os
import json
import html
import logging

log = logging.getLogger("scan_switch")
RESULTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
PATH = os.path.join(RESULTS_DIR, "scan_switches.json")

# key: (name, pages, what it is, needs)
SCANS = {
    "scanner": ("Intraday scanner (every 10 min)", ["/scanner", "/sma200now", "/trendnow", "/bestnow", "/botlog", "/botpnl"], "The heavy Section A / B scan of all stocks. SMA200 now, Trend now, Best now and the bot pages come from it.", ""),
    "sweep": ("Sweep signals on spurt stocks", ["/spurt_sweep"], "", "scanner spurt10"),
    "ob": ("OB signals on spurt stocks", ["/spurt10_ob", "/spurt10_smalink"], "", "scanner spurt10"),
    "swing": ("Swing scanner (daily, 16:00)", ["/swing"], "The old /swing page. The swing_signals and swing_combo pages are not touched.", ""),
    "gainers": ("Morning gainers study (16:30)", ["/gainers"], "", ""),
    "spurtpb": ("Spurt pullback backtest (18:30)", ["/spurtpb"], "", ""),
    "sma200": ("SMA200 study (19:30)", ["/sma200"], "", ""),
    "best": ("Best setups study (20:30)", ["/best"], "", ""),
    "oizones": ("OI zones", ["/oizones", "/oizones_signals"], "", ""),
    "orb": ("Signals vs opening range", ["/orb"], "The orb_watch page is not touched.", "scanner"),
    "spz": ("Spurt at OI zone (paper)", ["/spz"], "", "oizones"),
    "gapopen": ("Gap at open (09:16)", ["/spurt10_gapopen", "/gap_open"], "", ""),
    "wick": ("Rejected at resistance", ["/spurt10_wick"], "", "spurt10"),
    "clean": ("Clean rejection: resistance + support", ["/spurt10_rejres", "/spurt10_rejsup"], "", "spurt10"),
    "engulf": ("Engulfing: bullish + bearish", ["/spurt10_engbull", "/spurt10_engbear"], "", "spurt10"),
    "room": ("Breakout / breakdown with room", ["/spurt10_room", "/spurt10_roomdown"], "", "spurt10"),
    "zsell": ("SELL at 15m+30m zone", ["/spurt10_zsell"], "", "spurt10"),
    "upper": ("Rejected at upper zone", ["/spurt10_upper"], "", "spurt10"),
    "gap": ("Gap up / gap down + spurt", ["/spurt10_gap"], "", "spurt10"),
    "s10orb": ("Opening range (spurt stocks)", ["/spurt10_orb"], "", "spurt10"),
    "news": ("News list of spurt stocks", ["/spurt10_news", "/news_day"], "The NEWS tag beside a stock stays.", "spurt10"),
    "thin": ("Illiquid list", ["/spurt10_thin"], "Only the list. Illiquid stocks are still kept out of the other pages.", "spurt10"),
    "depth": ("Bids / Offers + selling-pressure alert", ["/depth"], "", "spurt10"),
    "zonetouch": ("Zone touch follow-up", ["/zone_touch"], "Only the page. Its small record is part of the main spurt10 tracking and keeps being written.", "spurt10"),
    "dailyrej": ("Daily-zone rejection, all stocks", ["/daily_rej"], "", "dailytouch"),
    "dailyweak": ("Daily weak stocks", ["/daily_weak"], "daily_zone and daily_strong are not touched.", "spurtdaily"),
    "spurtpaper": ("Spurt SELL paper trades", ["/spurt_paper"], "The spurt_sell signals are not touched.", "spurtsell"),
    "signals": ("ALL IN ONE PRO signals page", ["/spurt10_all_in_one_pro_signals"], "Only the page. Signals sent by the bridge are still stored.", ""),
    "signalsd": ("ALL IN ONE PRO signals, daily", ["/spurt10_all_in_one_pro_signals_daily"], "", "spurtdaily"),
    "deals": ("Bulk / block deals", ["/deals", "/deals_backtest", "/deals_backtest_events", "/deals_onesided"], "Only the page. The invest page reads deals by itself.", ""),
    # ---- 25 Dec 2026 (v2): all the other scans - these start ON
    "spurt10": ("SPURT10 - the main 10-min scan", ["/spurt10", "/spurt10_main", "/spurt10_watch", "/spurt10_strong", "/spurt10_patterns", "/spurt10_roomall", "/spurt10_track", "/spurt10_daily", "/strong_signals", "/spurt_scan", "/spurt_scan.txt", "/spurt_scans", "/spurt_watchlist", "/spurt_watchlist.txt"],
                "The MAIN scan: reads the price and volume of all stocks every 2 minutes and the candles every 10 minutes.", ""),
    "early": ("Early volume spurt alerts", ["/spurt10_early"], "Alerts while the candle is still forming: early spurt, 3 spurt candles in a row, box crossed.", "spurt10"),
    "spurtred": ("Red spurt candles", ["/spurt_red"], "", "spurt10"),
    "spurtsell": ("Spurt SELL signals", ["/spurt_sell"], "", "spurt10"),
    "spurtbuy": ("Spurt BUY list", ["/spurt_buy"], "Only the page: no running scan writes to it now.", ""),
    "spurtflush": ("Spurt flush list", ["/spurt_flush"], "Only the page: no running scan writes to it now.", ""),
    "combo": ("COMBO BUY / STRONG BUY (5 min) + evening carry list", ["/combo_early", "/combo_carry", "/combo_carry_run", "/combo_missed", "/combo_plan", "/top_traded", "/top_traded.txt"],
              "Off = signals still waiting for their entry are not sent on, and the evening list of most traded stocks is not renewed.", "spurt10"),
    "firstvol": ("FIRST VOLUME CANDLE", [], "Its signals are shown on the combo_early page.", "combo spurt10"),
    "sma3": ("SMA cross (sma3_cross)", ["/sma3_cross"], "", "spurt10"),
    "boxwatch": ("Box watch", ["/box_watch"], "Watches the stocks that came in any alert of the day: fewer scans on = fewer stocks here.", ""),
    "orbwatch": ("ORB watch (opening range break)", ["/orb_watch"], "Watches the stocks of the alerts and of the spurt10 list: fewer scans on = fewer stocks here.", ""),
    "earlyfollow": ("Early follow list", ["/early_follow"], "At present no other scan sends stocks to this list.", ""),
    "plan": ("Intraday plan watcher", ["/plan"], "Off = the levels you typed on /plan are NOT watched. The page shows stocks from the daily scan to choose from.", ""),
    "scanpaper": ("Scanner paper trades", ["/scanner_paper", "/scanner_paper_follow"], "Off = open paper trades are not moved forward. The signals are still caught as paper trades, so nothing goes to the bridge because of this switch.", ""),
    "spurtdaily": ("SPURT DAILY - the evening scan (16:45)", ["/spurt_daily", "/spurt_daily_upper"], "The MAIN evening scan: daily candles of all liquid stocks, delivery % and the evening list.", ""),
    "dailylive": ("Spurt daily, live list in the day", [], "Fills the spurt_daily page every few minutes from 09:30 to 15:30.", "spurtdaily"),
    "dailytouch": ("Spurt daily, same-day zone touch alert", ["/spurt_daily_touch", "/spurt_daily_rejection"], "Prepares all stocks at 08:45, then looks from 09:20 to 15:25.", ""),
    "retrace": ("Spurts Retracement list", ["/spurts_retrace_daily"], "", "spurtdaily"),
    "dailyfollow": ("Spurt daily follow-up (30 days)", ["/spurt_daily_follow"], "", "spurtdaily"),
    "dailyzone": ("Daily zone rejections", ["/daily_zone"], "", "spurtdaily"),
    "dailystrong": ("Daily strong stocks", ["/daily_strong"], "", "spurtdaily"),
    "swingsig": ("Swing signals (30m + 60m)", ["/swing_signals"], "Reads all stocks after every 30-minute candle.", ""),
    "dailyscan": ("Daily scan (15:50)", ["/daily_scan", "/daily_scan_hold", "/zone_alerts"], "The plan page takes its list of stocks from here; without it you can still type levels there.", ""),
    "swingcombo": ("Swing combo (60m + daily)", ["/swing_combo"], "", ""),
    "invest": ("Investing scan (17:15)", ["/invest"], "", ""),
    "volspurt": ("Volume spurt backtest (17:30)", ["/volspurt"], "Heavy evening study.", ""),
    "spurtstudy": ("Spurt study (night, 21:30 to 06:00)", ["/spurt_study", "/spurt_study_stocks"], "", ""),
    "fundamentals": ("Fundamentals check (weekend)", ["/fundamentals"], "Off = no weekend reading of all companies. Grades already saved are still used by other pages.", ""),
    "orderwins": ("Order wins (NSE announcements)", ["/order_wins"], "", ""),
    "events": ("Event reminders (Budget, RBI, holidays)", ["/event_scanner"], "Evening before, 8:45 AM on the day and 15 minutes before.", ""),
    "bignews": ("Big news watch", [], "Reads news headlines every 5 minutes in market hours. Shown on the event_scanner page.", "events"),
    "ipohigh": ("IPO: above listing high / all-time high", ["/ipo_high", "/ipo_high_events"], "", ""),
}
FIRST_OFF = set("scanner sweep ob swing gainers spurtpb sma200 best oizones orb spz gapopen wick clean engulf room zsell upper gap s10orb news thin depth zonetouch dailyrej dailyweak spurtpaper signals signalsd deals".split())   # the ones marked on 25 Dec
GROUPS = [("Spurt scans in market hours", "spurt10 early spurtred spurtsell spurtpaper spurtbuy spurtflush wick clean engulf room zsell upper gap s10orb news thin depth zonetouch gapopen signals"),
          ("BUY signals and watchers in market hours", "combo firstvol sma3 boxwatch orbwatch earlyfollow plan scanpaper"),
          ("Section A / B scanner", "scanner sweep ob orb oizones spz swing best sma200 gainers spurtpb"),
          ("Daily candles", "spurtdaily dailylive dailytouch dailyrej retrace dailyfollow dailyzone dailystrong dailyweak signalsd dailyscan"),
          ("Swing and investing", "swingsig swingcombo invest"),
          ("Studies and data", "volspurt spurtstudy fundamentals orderwins events bignews ipohigh deals")]


def needs(key):
    """Every scan this one cannot work without (also the needs of its needs)."""
    out, todo = [], SCANS[key][3].split()
    while todo:
        k = todo.pop(0)
        if k not in out:
            out.append(k)
            todo += SCANS[k][3].split()
    return out


def needed_by(key):
    return [k for k in SCANS if key in needs(k)]


_cache = {"mt": None, "on": {}}


def _read():
    try:
        mt = os.stat(PATH).st_mtime_ns
    except OSError:
        mt = 0
    if mt != _cache["mt"]:
        d = {}
        if mt:
            try:
                with open(PATH, encoding="utf-8") as f:
                    d = json.load(f)
            except Exception as e:
                log.warning("scan switches unreadable: %s", e)
        _cache.update(on={k: bool(d.get(k, k not in FIRST_OFF)) for k in SCANS}, mt=mt)
    return _cache["on"]


def on(key):
    """True when this scan may run. A key that is not in the list is always on."""
    try:
        return _read().get(key, True)
    except Exception:
        return True


def set_on(keys):
    old = dict(_read())
    os.makedirs(RESULTS_DIR, exist_ok=True)
    tmp = "%s.%d.tmp" % (PATH, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({k: k in keys for k in SCANS}, f)
    os.replace(tmp, PATH)
    for k in keys:                                                              # switched on again on a day its daily run was skipped: let it run today
        if not old.get(k) and k in _skipped:
            _skipped.discard(k)
            try:
                _AGAIN[k]()
            except Exception as e:
                log.warning("scan switch %s: %s", k, e)


def key_of(path):
    """The scan that owns this address (page, its CSVs and sub-pages), or ""."""
    p = path[:-4] if path.endswith(".csv") else path
    for k, (_n, pages, _d, _need) in SCANS.items():
        for g in pages:
            if p == g or p == g + "_history" or p.startswith(g + "/"):
                return k
    return ""


def off_path(path):
    k = key_of(path)
    return bool(k) and not on(k)


# ------------------------------------------------------------------ the switches themselves: each function below is called by name inside its own module, so a guard in front of it is enough
_skipped, _AGAIN = set(), {}


def _guard(mod, name, test, result=None, key=""):
    f = getattr(mod, name)
    if getattr(f, "_sw", False):
        return

    def g(*a, **k):
        if test():
            return f(*a, **k)
        if key:
            _skipped.add(key)
        return result() if callable(result) else result
    g._sw = True
    g.__name__ = name
    setattr(mod, name, g)


def _spurt10():
    import spurt10_live as s

    def wick(top, now_ist, sid_of, _f=s._wick_alerts):
        if not any(on(k) for k in ("wick", "clean", "engulf", "upper")):       # these four share one step
            s._cands_last.clear()
            return
        keep = s.WICK_ALERT_MAX
        if not on("wick"):
            s.WICK_ALERT_MAX = 0
        try:
            _f(top, now_ist, sid_of)
        finally:
            s.WICK_ALERT_MAX = keep

    def room(top, quotes, now_ist, _f=s._room_update):
        s.ZSELL_ON, s.UREJ_ON, s.GAP_ON, s.ORB_ON = on("zsell"), on("upper"), on("gap"), on("s10orb")
        if on("room") or s.ZSELL_ON or s.UREJ_ON or s.GAP_ON or s.ORB_ON:
            _f(top, quotes, now_ist)

    def send(side, hs, _f=s._room_send):
        if side not in ("BUY", "SELL") or on("room"):
            _f(side, hs)
    if not getattr(s, "_sw_done", False):
        s._wick_alerts, s._room_update, s._room_send, s._sw_done = wick, room, send, True
    _guard(s, "_clean_alerts", lambda: on("clean"))
    _guard(s, "_engulf_alerts", lambda: on("engulf"))
    _guard(s, "_send_offers_alerts", lambda: on("depth"))
    _guard(s, "_save_depth_snapshot", lambda: on("depth"))
    _guard(s, "_news_day_update", lambda: on("news"), list)
    _guard(s, "_wick_html", lambda: on("wick"), "")                            # the sections of the /spurt10 page
    _guard(s, "_clean_html", lambda: on("clean"), "")
    _guard(s, "_engulf_html", lambda: on("engulf"), "")
    _guard(s, "_link_html", lambda: on("ob"), "")
    _guard(s, "_room_html", lambda: any(on(k) for k in ("room", "zsell", "upper", "gap", "s10orb")), "")
    _guard(s, "_news_html", lambda: on("news"), "")
    _guard(s, "_thin_html", lambda: on("thin"), "")


def _link():
    import spurt_link as m
    full = set(m.SIGNALS)
    f = m.process

    def process(now_ist=None):
        m.SIGNALS = {x for x in full if on("sweep" if x.startswith("SWEEP") else "ob")}
        if m.SIGNALS and on("scanner"):
            f(now_ist)
    if not getattr(m, "_sw_done", False):
        m.process, m._sw_done = process, True


def _paper():
    import spurt_paper as m
    _guard(m, "update", lambda: on("spurtpaper"))
    _guard(m, "open_trades", lambda: on("spurtpaper"))


def _daily():
    import daily_rej_all as a
    import daily_zone_rej as z
    import signals_daily as d
    _guard(a, "cycle", lambda: on("dailyrej"))
    _guard(z, "_weak_score", lambda: on("dailyweak"))
    _guard(z, "_weak_html", lambda: on("dailyweak"), "")
    h = z._history_update
    if not getattr(z, "_sw_done", False):
        z._history_update = lambda kind, *a_, **k_: h(kind, *a_, **k_) if kind != "weak" or on("dailyweak") else None
        z._sw_done = True
    for n in ("begin", "scan_stock", "finish"):
        _guard(d, n, lambda: on("signalsd"))


def _loops():
    import gap_open as g
    import oi_zones_live as o
    import orb_live as r
    import spz_live as z
    for n in ("_scan", "_candle_pass", "_retrace_pass", "_close_pass"):
        _guard(g, n, lambda: on("gapopen"))
    _guard(o, "build_zones", lambda: on("oizones"))
    _guard(o, "refresh_live", lambda: on("oizones"))
    _guard(r, "refresh", lambda: on("orb"))
    _guard(z, "run_once", lambda: on("spz"))


def _more():
    """v2: the scans that had no switch before."""
    from importlib import import_module as mod

    def g(m, names, key, result=None, again=False):
        try:
            for n in names.split():
                _guard(mod(m), n, lambda: on(key), result, key if again else "")
        except Exception as e:
            log.error("scan switches: %s not switched (runs as before): %s", key, e)
    g("spurt10_live", "run_once _early_once", "spurt10")
    g("spurt10_live", "_early_send _send_run5_alerts _run5_early _box_early_once", "early")
    g("spurt_red", "update fast_once", "spurtred")
    g("spurt_sell_live", "update_tracker process", "spurtsell")
    g("early_follow", "combo_tick late_tick carry_scan plan_freeze fw_tick fu_tick", "combo", 0)
    g("early_follow", "fv_tick", "firstvol", 0)
    g("early_follow", "tick", "earlyfollow", 0)
    g("sma3_cross", "look", "sma3", list)
    g("box_watch", "look", "boxwatch", 0)
    g("orb_watch", "check_once", "orbwatch", 0)
    g("plan_page", "tick", "plan", 0)
    g("scanner_paper", "update update_follow", "scanpaper")
    g("spurt_daily", "run_once", "spurtdaily", again=True)
    g("spurt_daily", "_deliv_cycle _fund_start_saved", "spurtdaily")
    g("spurt_daily", "_live_cycle", "dailylive")
    g("spurt_daily", "_prep_today _touch_cycle", "dailytouch")
    g("spurts_retrace_daily", "add_today", "retrace", 0)
    g("spurts_retrace_daily", "check_all", "retrace", again=True)
    g("spurt_daily_follow", "run", "dailyfollow")
    g("swing_page", "run_scan _hold5_pass", "swingsig", False)
    g("daily_scan", "run_scan", "dailyscan", again=True)
    g("swing_combo", "run_scan", "swingcombo", False)
    g("invest_live", "run_once", "invest", again=True)
    g("spurt_study", "_worker", "spurtstudy")
    g("fundamentals", "_all_start", "fundamentals")
    g("order_wins", "run_once", "orderwins", False)
    g("ipo_high", "prepare cycle", "ipohigh")
    try:
        import daily_zone_rej as z
        _guard(z, "run", lambda: on("dailyzone") or on("dailystrong") or on("dailyweak"))      # one step makes the three lists
        _guard(z, "_notify", lambda: on("dailyzone"))
        _guard(z, "_strong_score", lambda: on("dailystrong"))
        if not getattr(z, "_sw2_done", False):
            h = z._history_update
            z._history_update = lambda kind, *a, **k: h(kind, *a, **k) if kind != "strong" or on("dailystrong") else None
            z._sw2_done = True
    except Exception as e:
        log.error("scan switches: daily zone not switched (runs as before): %s", e)
    _AGAIN.update({
        "spurtdaily": lambda: mod("spurt_daily")._state.update(last_run_date=None),
        "retrace": lambda: mod("spurts_retrace_daily")._st.update(checked=None),
        "dailyscan": lambda: mod("daily_scan")._set(run_day="", tries=0),
        "invest": lambda: mod("invest_live")._state.update(last_run_date=None)})


def apply():
    """Called once by app.py, after spurt10_live is loaded and before the scans start."""
    for part in (_spurt10, _link, _paper, _daily, _loops, _more):
        try:
            part()
        except Exception as e:
            log.error("scan switches: %s not switched (runs as before): %s", part.__name__, e)


# ------------------------------------------------------------------ page
def install(app):
    from flask import request, session, redirect, Response

    @app.before_request
    def _scan_switch_gate():
        k = key_of(request.path)
        if not k or on(k):
            return None
        if request.path.endswith(".csv"):
            return Response("This scan is switched off.", 404)
        more = "<p><a href='/scan_switches'>Open the scan switches</a> to turn it on again.</p>" if session.get("role") == "admin" else ""
        return Response("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Switched off</title><body style='font-family:system-ui;background:#0b0f19;color:#e6edf3;padding:24px'>"
                        "<h2>%s is switched off</h2>%s<p><a href='/' style='color:#7ab8ff'>Home</a></p></body>" % (html.escape(SCANS[k][0]), more.replace("<a ", "<a style='color:#7ab8ff' ")), mimetype="text/html")

    @app.route("/scan_switches", methods=["GET", "POST"])
    def scan_switches_page():
        if session.get("role") != "admin":
            return Response("Admin only", 403)
        if request.method == "POST":
            want = {k for k in request.form.getlist("on") if k in SCANS}
            for k in list(want):                               # a scan that needs another one takes it along
                want.update(needs(k))
            set_on(want)
            return redirect("/scan_switches?saved=1", code=303)
        st = _read()
        chips = lambda ks: ", ".join("<a href='#c_%s'>%s</a>" % (x, html.escape(SCANS[x][0])) for x in ks)
        rows = ""
        for title, ks in GROUPS:
            rows += "<h3>%s</h3>" % html.escape(title)
            for k in ks.split():
                n, pages, d, _need = SCANS[k]
                nd, by = needs(k), needed_by(k)
                rows += ("<div class='r%s' id=c_%s><label><input type=checkbox name=on value='%s' data-n='%s'%s><span><b>%s</b> <i>%s</i></span></label><small>%s%s</small>%s%s</div>"
                         % (" on" if st[k] else "", k, k, " ".join(nd), " checked" if st[k] else "", html.escape(n), "ON" if st[k] else "OFF",
                            html.escape(", ".join(p[1:] for p in pages if "." not in p)), (" &middot; " if pages and d else "") + html.escape(d),
                            "<p class=n>&#8593; <b>Needs:</b> %s</p>" % chips(nd) if nd else "", "<p class=b>&#8595; <b>Needed by:</b> %s</p>" % chips(by) if by else ""))
        return ("""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Scan switches</title><style>
body{font-family:system-ui,sans-serif;background:#0b0f19;color:#e6edf3;margin:14px}.m{color:#9fb0c0;max-width:900px;font-size:14px;line-height:1.5}
form{max-width:1200px;display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:8px;margin:12px 0 80px;align-items:start}h3{grid-column:1/-1;margin:16px 0 2px;font-size:16px}
.r{background:#18202e;border:1px solid #2a3140;border-radius:8px;padding:9px 12px;scroll-margin-top:120px}.r.on{border-color:#1f9d55;background:#12291d}.r.ch{outline:2px solid #f0b429}
.r:target{outline:2px solid #7ab8ff}label{display:flex;gap:10px;cursor:pointer;align-items:center}input{width:20px;height:20px;flex:none}i{font-style:normal;font-size:12px;color:#ff8a80}.on i{color:#3ddc84}
small{color:#9fb0c0;display:block;margin-top:4px}.r p{font-size:12.5px;margin:6px 0 0;color:#c9d4df}.n>b{color:#f0b429}.b>b{color:#7ab8ff}a{color:#7ab8ff}
.bar{position:sticky;top:44px;z-index:5;grid-column:1/-1;background:#0b0f19;padding:6px 0;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
button{background:#2563eb;color:#fff;border:0;border-radius:8px;padding:12px 26px;font-size:16px;cursor:pointer}#msg{color:#f0b429;font-size:14px}</style></head><body>
<h2>SCAN SWITCHES (%d of %d on)</h2>%s<div class=m>Tick = the scan runs. No tick = it does no work, sends no alert and its button is not on the home page. Press <b>Save</b> after a change; no upload or restart needed.
A run that has already started finishes first.<br><b style='color:#f0b429'>Needs</b> = it cannot work without these; ticking it ticks them too. <b style='color:#7ab8ff'>Needed by</b> = these stop when you switch this one off; their ticks go away too.
Changed cards get a yellow line until you save.<br>Always on, no switch: login, Dhan token renewal, Dhan order book saving, weekly ZIP, alerts page, student paper trading. <a href='/'>Home</a></div>
<form method=post><div class=bar><button>Save</button><span id=msg></span></div>%s</form><script>
(function(){var q=[].slice.call(document.querySelectorAll('input[name=on]')),was={},nm=function(x){return x.parentNode.querySelector('b').textContent};q.forEach(function(x){was[x.value]=x.defaultChecked;x.checked=x.defaultChecked});
function show(){q.forEach(function(x){var c=x.closest('.r');c.classList.toggle('on',x.checked);c.classList.toggle('ch',x.checked!==was[x.value]);c.querySelector('i').textContent=x.checked?'ON':'OFF'})}
q.forEach(function(x){x.addEventListener('change',function(){var also=[];q.forEach(function(y){if(y===x)return;
if(x.checked&&x.dataset.n.split(' ').indexOf(y.value)>=0&&!y.checked){y.checked=true;also.push(nm(y))}
if(!x.checked&&y.dataset.n.split(' ').indexOf(x.value)>=0&&y.checked){y.checked=false;also.push(nm(y))}});
document.getElementById('msg').textContent=nm(x)+(x.checked?' ON':' OFF')+(also.length?' - also '+(x.checked?'ON: ':'OFF: ')+also.join(', '):'')+'. Press Save.';show()})})})()
</script></body></html>""" % (sum(st.values()), len(st), "<p style='color:#3ddc84'><b>Saved.</b></p>" if request.args.get("saved") else "", rows))
