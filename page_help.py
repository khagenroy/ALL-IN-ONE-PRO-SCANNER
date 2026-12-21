# -*- coding: utf-8 -*-
# VERSION: page_help v3.8 (21 Dec 2026) = v3.7 + /swing_combo and /order_wins added to the rated pages (they were not in the list at all) + pages that already had their own old Fundamentals column (e.g. /swing_combo showed 3/6) now show the live 15-point rating
# VERSION: page_help v3.7 (20 Dec 2026) = v3.6 + starts guest_alerts.py (a teacher login sees only guest alerts, never the bridge alerts; upload it too).
# (older) VERSION: page_help v3.6 (20 Dec 2026) = v3.5 + the Fundamentals column (grade + points) on MORE stock pages (Khagen: 'those pages are not linked to the rating'): the six sections of /swing_signals (/swing_signals/s/a ... /f, each with its own how-to text), every spurt10 section page, the spurt scanner pages (spurt_flush, spurt_red, spurt_buy, spurt_sweep, spurt_sell, spurtpb, volspurt, spz, zone_touch, spurt_daily_follow), combo_*, early_follow, sma3_cross, sma200 pages, scanner, gainers, best pages. Pages without a stock table, and history pages, are left alone.
# (older) VERSION: page_help v3.5 (20 Dec 2026) = v3.4 + csv chip beside spurt_study on the home page and the study how-to text with the scorecard. Nothing else changed.
# (older) VERSION: page_help v3.4 (20 Dec 2026) = v3.3 + a 'spurt_study' button on the home page, in the Spurt scanners tile right after spurts_retrace_daily (Khagen: 'where is the study page'). Nothing else changed.
# (older) VERSION: page_help v3.3 (20 Dec 2026, study text: runs at night) = v3.2 + starts spurt_study.py (the 'Spurt study' page /spurt_study, upload it too) + its how-to box + Fundamentals column on that page. Nothing else changed.
# (older) VERSION: page_help v3.2 (20 Dec 2026, red pledge warning beside the grade; symbol links with & encoded; /spurt_daily and /spurts_retrace_daily tables included) = v2 + a FUNDAMENTALS column (grade + points, link to /fundamentals) added to the stock tables of the swing / daily pages listed in FUND_PAGES (named by Khagen 20 Dec 2026: 'connect the rating to those pages'). Read-only: it only reads the saved records of /fundamentals, it never starts a data read.
# (older) VERSION: page_help v2 (20 Dec 2026) = v1 + the box is OPEN when the page opens (click its title line to wrap / fold it)
# (older) VERSION: page_help v1 (20 Dec 2026)
"""page_help.py - a "How to use this page / how to get the best result" box on every scanner page (asked by Khagen 20 Dec 2026).

Each page has its OWN three short lines:   RESULT = what the page shows,   USE = how to use it,   BEST = how to get the best result from it.
The box is OPEN when the page opens; click its title line to fold it. It is added to the page on its way out, so no page file is changed.
Nothing is read or written on the disk, no Dhan call, no Render setting. A page that is not in the table below simply gets no box.
To change a text later, edit the table HELP at the top of this file (the key is the page address).

Add to app.py (at the end, just before  auth_gate.add_menu(app) ):
    import page_help
    page_help.install(app)
"""
import os
import re
from html import escape
from urllib.parse import quote as _quote

# address: (RESULT, USE, BEST)
HELP = {
    "/swing_signals/s/a": (
        "Section A of the swing BUY signals: a green candle with volume 10x or more of the average of the 50 candles before it, closing above the 9, 21 and 60 SMA, coming from below. 30-minute and 60-minute candles, with the stock's Fundamentals grade.",
        "Use it for delivery swing buys during and after the day. Entry is the close of the signal candle; the page follows every signal for 10 days with the stop cascade. Check the daily chart before you hold.",
        "Best: a STRONG / VERY STRONG Fundamentals grade, no red pledge warning, the daily trend also up, and a stock that shows up again on the next candle. Skip VERY WEAK companies.",
    ),
    "/swing_signals/s/b": (
        "Section B: the ALL IN ONE PRO BUY rules (SWEEP, OB MITIGATION, VS BUY, SPURT BUY) on 30-minute and 60-minute candles, with the SMA 9/21/60 distance rule and the Fundamentals grade.",
        "Use it as the second list of swing setups next to section A. Each row is a candidate, not an order.",
        "Best: a signal that also appears in section A or C on the same candle (see section E), with a good Fundamentals grade and the daily trend up.",
    ),
    "/swing_signals/s/c": (
        "Section C: the stock's line against NIFTY crossed UP through its SMA 21 on this candle or the one before, on a green candle with volume 5x or more (the green arrow of the RS-NIFTY indicator).",
        "Use it to find stocks that start to beat the index. Good for swing entries when the market is weak but the stock is strong.",
        "Best: volume far above 5x and a STRONG Fundamentals grade, with the daily trend up. Check the chart before you buy.",
    ),
    "/swing_signals/s/d": (
        "Section D: EXIT WARNING for stocks you HOLD. The stock's line against NIFTY crossed DOWN through its SMA 21 with volume 5x or more (the red arrow of the RS-NIFTY indicator).",
        "Use it only for stocks you already hold: it warns that the stock starts to lag the index. It is not a short signal.",
        "Best: act on it when your stock also breaks its own stop or support, and especially when its Fundamentals grade is weak or it has a red pledge warning.",
    ),
    "/swing_signals/s/e": (
        "Section E: stocks that gave 2 or more different BUY signals (sections A, B, C) on the SAME candle and timeframe, listed together.",
        "Use it as the shortlist of the strongest candidates. More signals on one candle means more agreement.",
        "Best: 3 signals together, a STRONG / VERY STRONG Fundamentals grade, and the daily trend up. This is the first list to look at.",
    ),
    "/swing_signals/s/f": (
        "Section F: stocks that NOW have a green volume spurt (5x or more) within the last 10 closed candles (5, 15, 30 or 60 minutes) and whose latest close is still near it, as the page's own rule says (list only, no alert).",
        "Use it to see which spurt stocks are holding their gains and could be bought on a small pullback.",
        "Best: the stock holds its gains on a quiet pullback, you can place a close stop loss, and the Fundamentals grade is STRONG. Check the chart before you buy.",
    ),
    "/spurt_study": (
        "A study of past 10x volume spurts: for each clue (tight box, volume building, closing near the high, near a breakout, uptrend, quiet volume) it shows how often the clue was present on the day BEFORE a spurt compared with an ordinary day (lift). Below it is a watch list of stocks showing the useful clues on the last candle, and a SCORECARD: every watch list is saved and each stock is followed for 5, 10 and 20 trading days (did a spurt come, best gain, worst fall, close return), last 30 days and week by week.",
        "Read the Verdict column first. Only clues marked USEFUL (lift 1.5x or more) are worth using, and only when 'Past spurts found' is 30 or more. The study reads the daily candles from Dhan by itself at night (21:30 to 06:00), so the page fills up during the first night and is refreshed EVERY night (the watch list is from the last close).",
        "To judge the watch list: wait until 30 or more stocks have been followed for 5 days, then compare the scorecard 'Spurt %' with the random rate under the clue table (about 2x or more is good) and look at the average close return; after a month check the week-by-week table. Download the file (csv chip on the home page, spurt_watch_scorecard_DD-MM-YYYY.csv) on Saturday / Sunday. Open the chart of every stock in the watch list and wait for the real signal (spurt, STRONG BUY) before you buy: the watch list only tells you where to look. Prefer a watch-list stock with a VERY STRONG / STRONG Fundamentals grade and no red pledge warning. It is a study, not a signal.",
    ),
    "/scanner": (
        "The live intraday signals of ALL IN ONE PRO (Section A and Section B, 10-minute / 1-hour / 4-hour candles) plus the RSI Flush list, refreshed every 10 minutes while the market is open. OI zones and the opening-range check are shown at the bottom.",
        "Open it after 09:30. Read the newest rows first. Check the entry, SL and targets of a row on your chart before you act. Use the CSV chip to download the signals.",
        "Prefer a signal that is ALIGNED with the opening range (bottom table), sits at an OI support / resistance zone and comes with a volume spurt on /spurt10. Skip rows marked AGAINST or INSIDE. Always trade with the stop loss.",
    ),
    "/swing": (
        "The swing signals on the daily / weekly / monthly candles. It is scanned once a day after the close, so the list does not change during the day.",
        "Look at it in the evening, pick stocks, mark the levels on your chart and decide the next day's plan. Do not expect new rows during market hours.",
        "Take a daily signal only when the weekly signal or the trend (price above the 21 and 60 SMA) agrees, and check /fundamentals for the stock. Fewer, stronger stocks beat many.",
    ),
    "/gainers": (
        "A study of the morning top gainers: do they keep their strength through the rest of the day, and how does volume relate to it. It is research, it places nothing.",
        "Read the summary first, then the picks table to see which pick time and volume level worked best.",
        "Use it to decide the rule (which time to look, how much volume to demand) - not to buy a stock directly from the page.",
    ),
    "/spurt10": (
        "The TOP 30 stocks by volume of the last closed 10-minute candle compared with the average of the 50 candles before it (stocks below Rs 50 left out). It refreshes every 10 minutes. Other tabs on this page (Early spurt, Gap at open, signals, rejections) are sections of the same scan.",
        "Open it just after a 10-minute candle closes. Start at the top (biggest multiple), look at the colour of the candle, the zone it is at, then open the chart. Click the tabs for the sections.",
        "A big multiple on a GREEN candle that closes near its high and breaks a zone is the strong one. A big multiple on a candle with a long wick or at a resistance is a warning, not a buy. Many stocks at once = news / index day: pick only the cleanest chart.",
    ),
    "/spurt10_main": (
        "The Top 30 spurt table (same as /spurt10, main tab): the biggest last-candle volume multiples of the whole NSE market.",
        "Read from the top; check candle colour, multiple and zone columns; open the chart of the interesting ones.",
        "Choose spurts that close in the top part of a green candle with room to the next resistance. Ignore spurts in illiquid or news stocks.",
    ),
    "/spurt10_history": (
        "The history of the 10-minute spurt scans: which stocks appeared before and when.",
        "Use it to look back at a stock that appeared earlier today or on earlier days, and how it moved afterwards.",
        "A stock that appears again and again over days with rising price is a stronger candidate than one that appeared once.",
    ),
    "/spurt10_early": (
        "Early spurt: stocks whose volume is already high while the 10-minute candle is still FORMING (before it closes).",
        "Use it as a heads-up list. Confirm on the closed candle (/spurt10) before you act.",
        "Take only the ones that are still strong when the candle closes - an early spurt that fades is not a signal.",
    ),
    "/spurt10_gapopen": (
        "Stocks that opened more than 4% away from the previous close (gap up or gap down), with or without a volume spurt. Read at about 09:16-09:19.",
        "Open it in the first minutes of the day to build your watch list. A gap with a spurt is stronger than a gap alone.",
        "Do not buy the gap blindly: wait for the first 15 minutes, then prefer the stock that holds above its opening range high (gap up) with volume.",
    ),
    "/spurt10_gap": (
        "Stocks that opened more than 4% away from the previous close (gap up or gap down), with or without a volume spurt.",
        "Open it in the first minutes of the day to build your watch list.",
        "Wait for the first 15 minutes; prefer the stock that holds above its opening range high (gap up) with volume.",
    ),
    "/spurt10_ob": (
        "Order-block (OB) mitigation signals found on stocks that have a volume spurt today.",
        "Open the stock chart, check that price really reacted at the order-block zone, then use the entry / SL shown.",
        "OB signal + volume spurt + trend in the same direction + not against the opening range = best.",
    ),
    "/spurt10_wick": (
        "Spurt stocks that were REJECTED at a resistance (a long upper wick on a spurt candle).",
        "Read it as a SELL / avoid list. A stock here is showing sellers at that level.",
        "Do not buy a stock listed here until it closes above that wick high. For selling, wait for the red candle after the rejection.",
    ),
    "/spurt10_rejres": (
        "Clean rejection at resistance: spurt stocks where a candle was turned back from a resistance zone.",
        "Use it as a SELL / avoid list; open the chart to see the zone.",
        "The cleaner the zone and the longer the wick, the better. Sell only after a red confirmation candle with a stop above the zone.",
    ),
    "/spurt10_rejsup": (
        "Clean rejection at support: spurt stocks where a candle was turned back UP from a support zone.",
        "Use it as a BUY watch list; open the chart to see the zone.",
        "Buy only after a green confirmation candle with the stop below the zone. Skip it if the whole market is falling.",
    ),
    "/spurt10_engbull": (
        "Bullish engulfing candles on spurt stocks.",
        "Use it as a BUY watch list; check the zone and trend on the chart.",
        "Strongest when the engulfing candle is at a support zone with higher volume than the candle before it.",
    ),
    "/spurt10_engbear": (
        "Bearish engulfing candles on spurt stocks.",
        "Use it as a SELL / avoid list; check the zone and trend on the chart.",
        "Strongest at a resistance zone with higher volume than the candle before it.",
    ),
    "/spurt10_room": (
        "Spurt stocks that have ROOM to move UP: the distance to the next resistance zone.",
        "Look at the room column. Prefer a stock with a wide gap to the resistance.",
        "Take a buy only when the room is at least 2-3 times your stop-loss distance.",
    ),
    "/spurt10_roomdown": (
        "Spurt stocks that have ROOM to move DOWN: the distance to the next support zone.",
        "Look at the room column. Prefer a stock with a wide gap to the support.",
        "Take a sell only when the room is at least 2-3 times your stop-loss distance.",
    ),
    "/spurt10_zsell": (
        "Spurt stocks at a daily resistance zone where a SELL setup is forming.",
        "Use it as a SELL watch list (intraday only; delivery cannot be sold short).",
        "Sell only after the red confirmation candle; stop above the zone high.",
    ),
    "/spurt10_upper": (
        "Spurt stocks rejected at the UPPER part of the daily resistance zone.",
        "Use it as a SELL watch list.",
        "The higher in the zone the rejection, the tighter the stop; wait for the confirmation candle.",
    ),
    "/spurt10_orb": (
        "Spurt stocks compared with their 15-minute opening range.",
        "Prefer BUY stocks above the range high and SELL stocks below the range low.",
        "A spurt stock that breaks out of the opening range with volume is better than one still inside it.",
    ),
    "/spurt10_watch": (
        "The watch list of spurt stocks being followed during the day.",
        "Keep it open as your list of stocks to check for a trigger.",
        "Remove from your mind the stocks that have faded; act only on the ones that make a fresh volume candle.",
    ),
    "/spurt10_news": (
        "Spurt stocks that were LEFT OUT because there is news today.",
        "Read the news first. News-driven moves are less predictable for a chart rule.",
        "Trade them only if you have read the news and the chart is still clean; otherwise stay out.",
    ),
    "/spurt10_thin": (
        "Illiquid (thin) stocks with a volume spurt - left out of the main list.",
        "Treat this list as AVOID. It is shown only so you know why a stock is missing from the main list.",
        "Thin stocks can jump on small volume and trap you with a wide spread; do not trade them with real money.",
    ),
    "/spurt10_all_in_one_pro_signals": (
        "The six ALL IN ONE PRO signals (SWEEP, OB MITIGATION, VS SELL, VS BUY, SPURT BUY, SPURT SELL) found on spurt stocks today, each with entry / SL / targets and what happened afterwards (target or stop loss).",
        "Read today's rows, then use the history (CSV) to see which signal type won most often over weeks.",
        "Take only the signal types that have a good record in the history; ignore the rest. Precision over coverage.",
    ),
    "/spurt10_all_in_one_pro_signals_daily": (
        "The same six signals on the DAILY candle, found once a day at 16:45 for spurt stocks.",
        "Use it in the evening to prepare the next day / swing plan.",
        "A daily signal with the stock above its 21 and 60 SMA and good fundamentals is the better swing candidate.",
    ),
    "/spurt_daily": (
        "After the close (16:45): every liquid stock whose full-day volume was 2x or more of its 50-day average, with daily support / resistance zones. The STRONG table keeps only volume 10x+, delivery above 50% and a close in the top 25% of the day's range.",
        "Open it in the evening. Start with the STRONG table, then the rest by multiple. Green row = price at a daily support, red row = at a resistance.",
        "Best: STRONG table stocks that close near the high with delivery above 50% (real buying, not just day traders). Watch them next day / on /spurts_retrace_daily for the pullback.",
    ),
    "/spurt_daily_follow": (
        "Every stock of /spurt_daily followed for the next 30 trading days: gap on the next day and the close after 1, 2, 3, 5, 10, 15, 20 and 30 days.",
        "Use it to study which kind of daily spurt (multiple, close position, zone) kept rising. Download the CSV for the numbers.",
        "Look for the rule with the highest win % and enough stocks (not 3-4 stocks). Use that rule, not the whole list.",
    ),
    "/daily_rej": (
        "Daily-zone rejection on ALL stocks: a closed 15-minute candle turned back from the upper part of a DAILY resistance zone.",
        "Use it as a SELL / avoid list during the day.",
        "Sell only after the rejection candle closes and the next candle is also weak; stop above the zone.",
    ),
    "/daily_zone": (
        "Once a day after 16:45: stocks whose finished DAILY candle is at a daily zone with a wick / order-block / rejection pattern.",
        "Use it in the evening to prepare buy (support) or sell (resistance) plans for tomorrow.",
        "A support-zone setup with a long lower wick and volume in an uptrend is the best; confirm on the next day's candle.",
    ),
    "/daily_weak": (
        "Tomorrow's WEAK list: stocks that closed weak with signs of selling.",
        "Use it as an avoid-buying list, and as sell candidates for the intraday plan.",
        "Check the history CSV to see how past weak lists behaved before you trust it.",
    ),
    "/daily_strong": (
        "Tomorrow's STRONG list: the mirror of the weak list - stocks that closed strong.",
        "Use it to prepare the next day's buy plan.",
        "Prefer the ones also on /spurt_daily STRONG and with good /fundamentals grade.",
    ),
    "/spurt_flush": (
        "RSI Flush setups on today's spurt stocks (10-minute candles): signal candle, break, then ACTIVE / STOPPED / T6 DONE, with entry, stop and T1..T6.",
        "Look at ACTIVE rows; check the entry and stop on the chart.",
        "Best when the stock also holds above its opening range and the market direction agrees. Do not enter after T2 is already hit.",
    ),
    "/spurt_red": (
        "Every spurt candle that is RED (close below open) on a 5-minute chart, with the wicks, the zone and what the price did after 10 / 30 / 60 minutes.",
        "Use it as a SELL / avoid list. A red spurt means heavy selling.",
        "Sell after a weak retest; do not buy a stock that has a fresh red spurt.",
    ),
    "/spurt_buy": (
        "SPURT RETRACEMENT BUY (5-minute): a green spurt, then a pullback with lower lows, then a candle that breaks the pullback high.",
        "Look at rows that reached the trigger; use the entry and stop shown.",
        "Best when the pullback is shallow (holds above half the spurt candle) and the break comes with volume.",
    ),
    "/spurt_sweep": (
        "Liquidity-sweep and order-block signals on spurt stocks (rejection candles with a 70% wick).",
        "Use it as a watch list of reversal candles; confirm on the chart.",
        "A sweep at a daily zone with a volume spurt is stronger than a sweep in the middle of nowhere.",
    ),
    "/spurt_sell": (
        "SPURT SELL (10-minute): a big green spurt candle followed by a solid red candle - the same rule as the TradingView indicator.",
        "It is for intraday SELL only. Use the entry, stop and targets shown.",
        "Best in a weak market; skip it when the index is rising strongly. Keep to the stop loss.",
    ),
    "/spurt_paper": (
        "Paper (virtual-money) trades of every Spurt SELL signal, to judge the rule on real data. It places no order.",
        "Read the win rate and profit factor; look at which exit worked.",
        "Trust the rule only after many trades with a positive profit factor.",
    ),
    "/spz": (
        "SPURT-AT-ZONE reversal: a spurt candle reaching an OI zone, then a confirming candle. Paper trades and phone alerts only - it never sends an order.",
        "Use the alerts as ideas; check the zone on the chart.",
        "Best when the OI zone is fresh and the price reaction is quick.",
    ),
    "/zone_touch": (
        "What happened after a stock touched a support / resistance zone (follow-up study).",
        "Use it to see which zones held and which broke.",
        "Trust zones of the type that held most often, not every zone.",
    ),
    "/volspurt": (
        "A backtest of volume-spurt rules (research page).",
        "Read the best rows of the grid to see which volume multiple and holding time worked.",
        "Use the rule with a good result over MANY trades, not the single best row.",
    ),
    "/spurtpb": (
        "A backtest of the spurt-pullback idea: watch early spurt stocks, buy the pullback / sell the bounce.",
        "Read the grid to see which pullback depth and exit worked.",
        "Prefer settings that win in most weeks, not one lucky week.",
    ),
    "/sma200": (
        "A study of the SMA200 support / rejection rule (research page).",
        "Read the grid to see which timeframe and setting worked.",
        "Use a setting with many trades and a steady result.",
    ),
    "/sma200now": (
        "Live SMA200 support / rejection setups found today (no extra data calls).",
        "Check each row on the chart: price touching the 200 SMA.",
        "A bounce from a rising SMA200 in an uptrend with volume is the best; a falling SMA200 is weak.",
    ),
    "/trendnow": (
        "Live trendline breaks / touches today (same lines as the Price Action Toolkit).",
        "Open the chart and see the drawn line; use the entry and stop shown.",
        "A break with volume after a long, clean trendline is the best.",
    ),
    "/best": (
        "A study of which 'leading' clues (volume, volume build-up and more) made SMA200 / trendline setups work.",
        "Read the effects table to see which clues add win rate.",
        "Insist on the clues that gave the biggest improvement.",
    ),
    "/bestnow": (
        "Today's SMA200 / trendline setups ranked by how many leading clues they have.",
        "Start from the top (most clues).",
        "Take only the top-ranked setups; skip those with few clues.",
    ),
    "/swing_combo": (
        "STRONG BUY / COMBO BUY / FIRST VOLUME signals on the 1-hour and daily chart, with fundamentals tags.",
        "Use it for swing buys. Entry = close of the signal candle, SL = bottom of the box (as shown).",
        "STRONG BUY with a 'STRONG' fundamentals grade and the daily trend up is the best. A signal followed by a volume spurt (COMBO) is stronger.",
    ),
    "/fundamentals": (
        "The health check of every NSE stock: 6 sheet checks + 9 ratios = 15 checks, one points total and one grade (VERY STRONG / STRONG / GOOD / WEAK / VERY WEAK / UNKNOWN). The data is read again every Saturday / Sunday.",
        "Type a symbol and press Check now for one stock, or use the Show links (VERY STRONG, STRONG, 12 points or more...) to filter the list. Green = pass, red = fail, amber ~ = flat, grey - = unknown. Click a stock name for its full table. The header row stays on top while you scroll. Download the CSV on the weekend. To fix or fill a missing value (for example promoter pledge %) use the 'type data yourself' link (admin login).",
        "To get the best result: use it as a FILTER on top of a chart signal - buy swing / delivery only stocks graded STRONG or VERY STRONG with enough known checks (the 'known' count is the second number in Points, e.g. 12/14). Fill the blank ratios by hand for the stocks you really want to buy. A stock graded WEAK is for intraday only, if at all. Banks / finance companies miss some ratios; judge them on the known checks.",
    ),
    "/fundamentals/manual": (
        "A page where YOU type the numbers when the automatic data is missing or wrong (three quarters of EPS, debt, reserve, net profit, promoter holding, operating cash flow, and the nine ratios).",
        "Open the stock, type only the boxes you want to change; a blank box keeps the automatic value. Save. The stock is regraded at once and marked with a star in the list.",
        "Take the numbers from Screener.in / the company results. Type pledge 0 as 0 (not blank) when there is no pledge. Re-check after each quarterly result.",
    ),
    "/order_wins": (
        "Companies that received a new order (NSE announcements): who, how big, from whom.",
        "Read the amount and the order size compared with the company's size.",
        "An order that is large compared with yearly sales, from a repeat customer, in a stock with a good chart / fundamentals is the best; tiny orders are noise.",
    ),
    "/daily_scan": (
        "ONE scan after the close on the DAILY candles of every stock: the BUY signals of ALL IN ONE PRO, CONSOL BOX, GAP RETRACE and more.",
        "Open it in the evening, then study each stock and mark levels for tomorrow (/plan).",
        "A stock that appears with MORE THAN ONE signal type, in an uptrend, with good fundamentals, is the one to pick.",
    ),
    "/plan": (
        "The intraday plan page: you tick the stocks, choose BUY / SELL and type entry and stop loss for the NEXT trading day.",
        "Fill it in the evening. Next morning the watcher follows only the planned stocks on closed 5-minute candles and sends the order when the entry is crossed.",
        "Keep the plan short (a few stocks). A stop loss is a must for every line.",
    ),
    "/plan/today": (
        "What is happening today with the planned stocks.",
        "Watch the status of each planned line.",
        "Do not change a plan in a hurry during the day; judge it after the close.",
    ),
    "/swing_signals": (
        "Swing BUY signals on 30-minute and 60-minute candles for the 500 most liquid stocks: A) volume spurt 10x + above the 9, 21 and 60 SMA, B) the other swing setups.",
        "Use it during and after the day; check the daily chart before holding.",
        "Prefer stocks whose daily trend is also up and that have a good /fundamentals grade.",
    ),
    "/invest": (
        "The INVESTING scan after the close: five checks per stock (relative strength, and four more), score 0-5.",
        "Use it for long-term ideas. Sort by score.",
        "Take only the 4-5 score stocks that also have a STRONG fundamentals grade; invest in parts, not at once.",
    ),
    "/sma3_cross": (
        "ALL 3 SMA CROSS (5-minute): a green candle that closes above the 9, 21 and 60 SMA together, after the candle before closed below all three, with volume 2x or more.",
        "Use it as a trend-change watch list; entry = close of the candle, SL = its low.",
        "Best early in the day in a rising market with the volume well above 2x.",
    ),
    "/box_watch": (
        "BOX WATCH: for the stocks that came in an alert today, it records every consolidation box (12 quiet candles) and what price did when it broke out. Record only - no order.",
        "Use it to study: after some weeks compare box up-breaks vs down-breaks.",
        "Use the study to learn which box (size, volume, time of day) gave a clean move before you trade boxes.",
    ),
    "/weekly_csv": (
        "ONE weekly download of every CSV of the scanner. The scanner saves a copy each weekday at 20:30.",
        "Download once on Saturday or Sunday.",
        "Do the download every weekend and keep the files in one folder by date for analysis.",
    ),
    "/combo_early": (
        "EARLY COMBO BUY / CONSOL BOX breakouts of today with CONFIRMED / FADED after the 5-minute candle closes.",
        "Look at CONFIRMED rows. A forming candle can still fade.",
        "Take CONFIRMED rows early in the day, with the volume spurt and above the opening range.",
    ),
    "/combo_carry": (
        "The carried-over list: the STRONG BUYs of the day, saved after the close.",
        "Check the list the next morning for follow-through.",
        "Prefer stocks that hold above the box top at the open.",
    ),
    "/combo_carry_run": (
        "Runs the carried-over scan by hand.",
        "Press it only if the list looks empty after 15:45.",
        "Normally you do not need it; the scanner does it by itself.",
    ),
    "/combo_plan": (
        "The plan prepared from the combo signals.",
        "Check entry and stop of each line.",
        "Keep only the best lines.",
    ),
    "/combo_missed": (
        "Signals the live look missed and the later scan found.",
        "Use it to see what you missed and check the rule.",
        "Do not enter late on a missed signal; use it for learning.",
    ),
    "/early_follow": (
        "Follow-up of the early COMBO / FIRST VOLUME signals.",
        "Check what happened after each signal.",
        "Use it to see which signal type worked.",
    ),
    "/scanner_paper": (
        "PAPER trades of every signal the scanner sends to the bridge (nothing real is sent).",
        "Read win rate and profit per signal type.",
        "Trade for real only the signal types with a positive result over many trades.",
    ),
    "/oizones": (
        "Futures open-interest support / resistance zones near the price (F&O stocks).",
        "Check the stock price against the nearest zone.",
        "Buy near an OI support, sell near an OI resistance; skip the middle.",
    ),
    "/oizones_signals": (
        "Scanner signals compared with the OI zones.",
        "Prefer signals that agree with the zone (buy at support, sell at resistance).",
        "A signal against a nearby opposite zone has little room - skip.",
    ),
    "/orb": (
        "Signals compared with their 15-minute opening range: ALIGNED / AGAINST / INSIDE.",
        "Prefer ALIGNED signals.",
        "BUY above the range high and SELL below the range low is the best combination.",
    ),
    "/orb_watch": (
        "Stocks from the Alerts page checked for a break of their 15-minute opening range (break alerts go to the Alerts page and your phone).",
        "Watch for BREAK UP / BREAK DOWN.",
        "Only a CLOSE beyond the range counts; take the break with volume.",
    ),
    "/deals": (
        "Bulk / block deals page: you upload NSE's daily large-deal files; only one-sided deals are kept.",
        "Upload the BULK and BLOCK CSV from nseindia.com.",
        "A big one-sided buy by a known fund in a stock with a good chart is the best.",
    ),
    "/botlog": (
        "The log of the bot's actions.",
        "Read it to see what was sent and any error.",
        "When something looks wrong, send me a screenshot of the line.",
    ),
    "/botpnl": (
        "The profit and loss of the bot's trades.",
        "Read the totals and the per-trade lines.",
        "Judge by weeks, not by one day.",
    ),
    "/depth": (
        "Bids / Offers (market depth) of a stock.",
        "Open a stock to see buyers and sellers waiting at each price.",
        "A thin or one-sided book near your entry means a wider slippage.",
    ),
}

HELP["/spurt_choch"] = HELP.get("/spurt_choch", ())
if not HELP["/spurt_choch"]:
    del HELP["/spurt_choch"]

_BOX_CSS = ("<style id=pg-help-css>#pg-help{margin:8px 12px;padding:6px 12px;background:#16202e;color:#e6e9ef;border:1px solid #2f3a50;border-radius:8px;"
            "font:13px/1.5 system-ui,Arial,sans-serif;text-align:left}#pg-help summary{cursor:pointer;font-weight:600;color:#8fb4ff}"
            "#pg-help b{color:#ffd479}#pg-help p{margin:6px 0}</style>")


def _box(path):
    r, u, b = HELP[path]
    return (_BOX_CSS + "<details id=pg-help open><summary>How to use this page and how to get the best result</summary>"
            "<p><b>What you get here:</b> " + escape(r) + "</p>"
            "<p><b>How to use it:</b> " + escape(u) + "</p>"
            "<p><b>How to get the best result:</b> " + escape(b) + "</p>"
            "<p style='opacity:.7;font-size:12px'>Always trade with a stop loss and the size your risk limit allows. A signal is a candidate, not a promise.</p></details>")


# ---------------------------------------------------------------- FUNDAMENTALS column on the swing / daily pages (v3)
FUND_PAGES = ("/spurt_study", "/daily_scan", "/swing_signals", "/swing", "/invest", "/daily_strong", "/daily_weak", "/daily_zone", "/plan", "/plan/today",
              "/spurts_retrace_daily", "/spurt_daily", "/combo_carry", "/spurt10_all_in_one_pro_signals_daily", "/daily_rej")
FUND_MORE = ("/spurt_daily_follow", "/spurt_flush", "/spurt_red", "/spurt_buy", "/spurt_sweep", "/spurt_sell", "/spurtpb", "/volspurt", "/spz", "/zone_touch", "/spurt10",
             "/sma3_cross", "/sma200", "/sma200now", "/trendnow", "/combo_early", "/combo_plan", "/combo_missed", "/early_follow", "/scanner", "/gainers", "/best", "/bestnow",
             "/orb", "/orb_watch", "/paper", "/scanner_paper", "/swing_combo", "/order_wins")
FUND_PREFIX = ("/swing_signals/s/", "/spurt10_")


_RC = {"m": None, "d": {}}


def _recs(fundamentals):
    """v3.6: the saved fundamentals records, read again only when the file changed (many pages ask for them)."""
    try:
        m = os.path.getmtime(fundamentals.PATH)
        if _RC["m"] != m:
            _RC["d"] = fundamentals._load()
            _RC["m"] = m
        return _RC["d"]
    except Exception:
        return fundamentals._load()


def _fund_path(path):
    """v3.6: True for a page that should get the Fundamentals column (a page without a stock table is skipped later; history pages are left alone)."""
    if path in FUND_PAGES or path in FUND_MORE:
        return True
    return path.startswith(FUND_PREFIX) and not path.endswith("history")


_COL = {"VERY STRONG": "#18c55a", "STRONG": "#5fd37d", "GOOD": "#d9d44a", "WEAK": "#ffa733", "VERY WEAK": "#ff6b6b"}
_TBL = re.compile(r"<table\b.*?</table>", re.I | re.S)
_ROW = re.compile(r"<tr\b[^>]*>.*?</tr>", re.I | re.S)
_CELL = re.compile(r"<(t[dh])\b([^>]*)>(.*?)</\1>", re.I | re.S)
_TAGS = re.compile(r"<[^>]+>")
_SYM = re.compile(r"^[A-Z0-9][A-Z0-9&\-]{0,19}$")


def _fund_cell(sym, db):
    r = db.get(sym)
    if not r or (r.get("known") or 0) < 1:
        return "<td style='color:#888;white-space:nowrap' title='not read yet - the weekend check reads every stock'>-</td>"
    g = r.get("grade", "-")
    try:
        import fundamentals
        w = fundamentals.warn(r)
    except Exception:
        w = ""
    wl = (" <span style='color:#ff6b6b;font-weight:700' title='%s'>&#9888; pledge %.1f%%</span>" % (escape(w), r.get("pledge"))) if w else ""
    return ("<td style='white-space:nowrap'><a href='/fundamentals?sym=%s' target='_blank' rel='noopener' style='color:%s;text-decoration:none'><b>%s</b> %s/%s</a>%s</td>"
            % (_quote(sym, safe=''), _COL.get(g, "#aaa"), escape("unknown" if g == "UNKNOWN" else g), r.get("points", 0), r.get("known", 0), wl))


def _add_fund_column(html, db):
    from html import unescape

    def table(m):
        t = m.group(0)
        if "colspan" in t.lower():
            return t
        rows = _ROW.findall(t)
        if len(rows) < 2:
            return t
        head = _CELL.findall(rows[0])
        fi = None                                                  # v3.8: a table that ALREADY has its own old Fundamentals column (6-check tag saved with the signal): replace its cells with the live 15-point rating
        for i, (_k, _a, inner) in enumerate(head):
            if _TAGS.sub("", inner).strip().lower() == "fundamentals":
                fi = i
                break
        if fi is not None:
            si = None
            for i, (_k, _a, inner) in enumerate(head):
                if _TAGS.sub("", inner).strip().lower() in ("stock", "symbol", "scrip", "stock symbol", "company"):
                    si = i
                    break
            if si is None:
                return t
            out = t
            for rw in rows[1:]:
                cells = _CELL.findall(rw)
                if len(cells) != len(head):
                    continue
                sym = unescape(_TAGS.sub("", cells[si][2])).strip().split(" ")[0].upper().replace(".NS", "")
                if not _SYM.match(sym) or not (db.get(sym) or {}).get("known"):
                    continue
                full = list(_CELL.finditer(rw))[fi]
                out = out.replace(rw, rw[:full.start()] + _fund_cell(sym, db) + rw[full.end():], 1)
            return out
        if "fundamentals" in t.lower():
            return t
        idx = None
        for i, (_k, _a, inner) in enumerate(head):
            if _TAGS.sub("", inner).strip().lower() in ("stock", "symbol", "scrip", "stock symbol"):
                idx = i
                break
        if idx is None:
            return t
        out = t
        done = 0
        for rw in rows:
            cells = _CELL.findall(rw)
            if len(cells) != len(head):
                continue
            if rw is rows[0]:
                new = re.sub(r"</tr>\s*$", "<th>Fundamentals</th></tr>", rw, flags=re.I)
            else:
                sym = unescape(_TAGS.sub("", cells[idx][2])).strip().split(" ")[0].upper().replace(".NS", "")
                if not _SYM.match(sym):
                    continue
                new = re.sub(r"</tr>\s*$", lambda _m: _fund_cell(sym, db) + "</tr>", rw, flags=re.I)
            out = out.replace(rw, new, 1)
            done += 1
        return out

    return _TBL.sub(table, html)


def install(app):
    from flask import request
    try:                                                    # v3.3: the Spurt study page (spurt_study.py); a failure never stops the help boxes
        import spurt_study
        spurt_study.install(app)
    except Exception:
        pass
    try:                                                    # v3.7: guest alerts (guest_alerts.py)
        import guest_alerts
        guest_alerts.install(app)
    except Exception:
        pass

    @app.after_request
    def _page_help(resp):
        try:
            if request.method != "GET" or resp.status_code != 200 or resp.mimetype != "text/html" or resp.direct_passthrough:
                return resp
            path = request.path.rstrip("/") or "/"
            if path == "/":                                         # v3.4: the Spurt study button on the home page
                h0 = resp.get_data(as_text=True)
                if "href='/spurt_study'" not in h0:
                    m0 = re.search(r"<div class=r><a class=pg href='/spurts_retrace_daily'.*?</div>", h0, re.S)
                    if m0:
                        h0 = h0[:m0.end()] + "<div class=r><a class=pg href='/spurt_study' target=_blank rel=noopener>spurt_study</a><a class=ch href='/spurt_study.csv' target=_blank rel=noopener>csv</a></div>" + h0[m0.end():]
                        resp.set_data(h0)
                return resp
            if path not in HELP and not _fund_path(path):
                return resp
            html = resp.get_data(as_text=True)
            if "</body>" not in html.lower():
                return resp
            if _fund_path(path):                                    # v3: grade column in the stock tables
                try:
                    import fundamentals
                    html = _add_fund_column(html, _recs(fundamentals))
                except Exception:
                    pass
            if path not in HELP or "id=pg-help" in html:
                resp.set_data(html)
                return resp
            box = _box(path)
            m = re.search(r"</h1>", html[:6000], re.I) or re.search(r"</h2>", html[:6000], re.I)
            if m:
                html = html[:m.end()] + box + html[m.end():]
            else:
                b = re.search(r"<body[^>]*>", html, re.I)
                html = (html[:b.end()] + box + html[b.end():]) if b else (box + html)
            resp.set_data(html)
        except Exception:
            pass
        return resp
