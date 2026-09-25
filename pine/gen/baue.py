# Erzeugt die 4 Zeit-Bot-Skripte (Gold, MES, MNQ, Oel) aus einer gemeinsamen Vorlage.
import textwrap, os
HIER = os.path.dirname(os.path.abspath(__file__))

KOPF = '''//@version=6
// ============================================================================
//  {titel}  -  ZEIT-BOTS (1-Minuten-Chart {chart}, Sitzung ETH)
//
//  Mehrere Bots in einem Skript, jeder in seinem Zeitfenster (Asien 18-02, London 02-08, New York 08-16:10 NY).
//  Auf einem Symbol laeuft immer nur EIN Trade (der Broker verrechnet je Symbol); ein Signal waehrend eines offenen
//  Trades wird ausgelassen. Jeder Bot: nur der erste Ausbruch des Tages zaehlt, Einstieg zum naechsten Kerzenstart.
//  Tagesschluss 16:10 NY, bis 18:00 kein Einstieg.
//
{bots_text}
//
//  RISIKO (dynamisch, Standard): Risiko je Trade = 15 % (Eval) bzw. 8 % (Funded) vom "Abstand zur Verlustgrenze",
//  Grenzen 100-400 $ (Eval) bzw. 100-300 $ (Funded). Den Abstand (Kontostand minus Verlustgrenze) jeden Morgen aus
//  Tradovate eintragen - in ALLEN vier Skripten gleich. Alternativ fester Betrag.
//  Backtest-Paket (Gold + MES + MNQ + Oel, 20 Bots, dyn. Risiko 15 %/8 %), 2025-09/2026: ~34 Trades/Monat, Lucid 50K: 1 Eval,
//  26 Auszahlungen (Ø 1.295 $), 1. Auszahlung im 2. Monat, 19 von 20 Monaten mit Auszahlung. 5 Jahre (15 Bots): ~22 Trades/Monat,
//  100 % bestanden, 0 % geplatzt. Aus vielen Tests ausgewaehlt, echt vermutlich schlechter.
//
//  WEBHOOK (TradersPost): Alarm "Order fills only", Nachricht {{{{strategy.order.alert_message}}}}
//    Einstieg mit Stop-Loss und Take-Profit (liegen beim Broker); Zeit-Ausstiege und Tagesschluss senden "exit".
//    Zuerst im Paper-Konto pruefen. Symbol: {chart} (Micro).
// ============================================================================
strategy("{kurz}", overlay = true,
     initial_capital = 50000, currency = currency.USD,
     margin_long = 0, margin_short = 0,
     default_qty_type = strategy.fixed, default_qty_value = 1,
     commission_type = strategy.commission.cash_per_contract, commission_value = 0.62,
     slippage = 1, pyramiding = 0,
     process_orders_on_close = false,
     max_boxes_count = 500, max_labels_count = 500)

// ============================================================ Risiko
grpR = "Risiko"
modus    = input.string("Dynamisch", "Risiko-Modus", options = ["Dynamisch", "Fest"], group = grpR)
phase    = input.string("Eval", "Phase", options = ["Eval", "Funded"], group = grpR)
abstand  = input.float(2000, "Abstand zur Verlustgrenze ($) - taeglich eintragen", minval = 0, step = 50, group = grpR,
     tooltip = "Kontostand minus aktuelle Verlustgrenze (EOD-Drawdown) laut Tradovate. Start 50K-Konto: 2000.")
pctEval  = input.float(15, "Eval: % vom Abstand", minval = 1, step = 1, group = grpR)
pctFund  = input.float(8, "Funded: % vom Abstand", minval = 1, step = 1, group = grpR)
rMin     = input.float(100, "Risiko mind. ($)", minval = 10, group = grpR)
rMaxEval = input.float(400, "Eval: Risiko max. ($)", minval = 10, group = grpR)
rMaxFund = input.float(300, "Funded: Risiko max. ($)", minval = 10, group = grpR)
festR    = input.float(150, "Fester Betrag je Trade ($)", minval = 10, group = grpR)
maxKt    = input.int(10, "Max. Kontrakte", minval = 1, group = grpR)
risiko   = modus == "Fest" ? festR : math.max(rMin, math.min(phase == "Eval" ? rMaxEval : rMaxFund, (phase == "Eval" ? pctEval : pctFund) / 100 * abstand))

grpB = "Bots"
{bot_inputs}

grpT = "Tagesschluss (sonst schliesst der Broker)"
flatHHMM = input.int(1610, "Spaetestens flat um (HHMM, New York)", minval = 0, maxval = 2359, group = grpT)
grpA = "Anzeige"
zeichne = input.bool(true, "TP, SL und Spannen einzeichnen", group = grpA)
grpW = "Automatisierung (TradersPost)"
whTicker = input.string("", "Symbol fuer den Broker (leer = aktueller Kontrakt, z. B. {bsp})", group = grpW)

tick    = syminfo.mintick
MINSTOP = {minstop}

// ============================================================ 60m-Trend (letzte fertige Kerze)
donch(int T, float vorher) =>
    hi = ta.highest(close, T)[1]
    lo = ta.lowest(close, T)[1]
    close <= lo ? -1.0 : close >= hi ? 1.0 : vorher

signale60() =>
    s50 = ta.sma(close, 50)
    g   = math.sign(s50 - ta.sma(close, 200))
    z   = math.sign(ta.sma(close, 10) - s50)
    var float k50 = 0.0
    k50 := donch(50, k50)
    var float k20 = 0.0
    k20 := donch(20, k20)
    mL  = ta.ema(close, 12) - ta.ema(close, 26)
    ms  = math.sign(mL - ta.ema(mL, 9))
    st  = math.sign(close - s50) + ms + k20 + math.sign(close / close[16] - 1) + math.sign(ta.ema(close, 5) - ta.ema(close, 13))
    e   = st >= 4 ? 1.0 : st <= -4 ? -1.0 : 0.0
    [nz(g[1]), nz(z[1]), nz(k50[1]), nz(ms[1]), nz(e[1])]

[golden, zweiMA, kanal50, macdSg, ens] = request.security(syminfo.tickerid, "60", signale60(), lookahead = barmerge.lookahead_on)
trend4h = request.security(syminfo.tickerid, "240", math.sign(close - ta.sma(close, 50))[1], lookahead = barmerge.lookahead_on)
ema60   = request.security(syminfo.tickerid, "60", math.sign(close - ta.ema(close, 20))[1], lookahead = barmerge.lookahead_on)   // 60m-EMA20-Richtung
ens4h   = ens == trend4h ? ens : 0.0
trend   = golden + zweiMA + kanal50 + macdSg + ens4h

// ============================================================ Zeit
hhmm(int x) => math.floor(x / 100) * 60 + x % 100
nyMin    = hour(time, "America/New_York") * 60 + minute(time, "America/New_York")
schlussM = hour(time_close, "America/New_York") * 60 + minute(time_close, "America/New_York")
tfMin    = timeframe.in_seconds() / 60
cutMin   = hhmm(flatHHMM)
letzteVorCut = schlussM <= cutMin and schlussM + tfMin > cutMin
nachCut      = schlussM > cutMin and schlussM < 18 * 60
gesperrt     = letzteVorCut or nachCut
nurEinMin    = timeframe.in_seconds() <= 60
neuerTag     = timeframe.change("1D")

// ============================================================ Vortag (berechnet auf 5-min-Daten: laengere Historie als 1 min)
// Spanne 00:00-16:10 NY, "ruhig" (NR7/Innenstab), "unter Schnitt" (< 10-Tage-Mittel), ATR 14 Tage, Schluss 16:00, Stretch (Eroeffnung s0 bis s1)
tagesDaten(int s0, int s1) =>
    nm5 = hour(time, "America/New_York") * 60 + minute(time, "America/New_York")
    var float dH = na
    var float dL = na
    var float vH = na
    var float vL = na
    var bool  ruhig = false
    var bool  unterSchnitt = false
    var float atr14 = na
    var float schluss16 = na
    var float vSchluss = na
    var array<float> spannen = array.new_float()
    var float rO = na
    var float rH = na
    var float rL = na
    var array<float> stretchA = array.new_float()
    var float stretch = na
    if timeframe.change("1D")
        vSchluss := schluss16
        if not na(dH)
            r = dH - dL
            array.push(spannen, r)
            if array.size(spannen) > 14
                array.shift(spannen)
            nS    = array.size(spannen)
            innen = not na(vH) and dH < vH and dL > vL
            nr7   = nS >= 7 and r <= array.min(array.slice(spannen, nS - 7, nS))
            ruhig := nr7 or innen
            unterSchnitt := (nS >= 10 and r < array.avg(array.slice(spannen, nS - 10, nS))) or innen
            atr14 := nS >= 14 ? array.avg(spannen) : na
            vH := dH
            vL := dL
        dH := na
        dL := na
    if nm5 < 16 * 60 + 10
        dH := na(dH) ? high : math.max(dH, high)
        dL := na(dL) ? low : math.min(dL, low)
    if nm5 == 15 * 60 + 55
        schluss16 := close
    // Stretch: Eroeffnung s0, Hoch/Tief bis s1; Tageswert min(H-O, O-L) wird um s1 gespeichert
    if nm5 == s0
        rO := open
        rH := high
        rL := low
    else if nm5 > s0 and nm5 < s1 and not na(rO)
        rH := math.max(rH, high)
        rL := math.min(rL, low)
    if nm5 == s1 and not na(rO)
        array.push(stretchA, math.min(rH - rO, rO - rL))
        if array.size(stretchA) > 10
            array.shift(stretchA)
        stretch := array.size(stretchA) == 10 ? array.avg(stretchA) : na
        rO := na
    [ruhig[1], unterSchnitt[1], atr14[1], vH[1], vL[1], vSchluss[1], stretch[1]]

[ruhig, unterSchnitt, atr14, vH, vL, vSchluss, stretch] = request.security(syminfo.tickerid, "5", tagesDaten({str0}, {str1}), lookahead = barmerge.lookahead_on)

// ============================================================ Bausteine
// Eroeffnungsspanne: Spanne [start, start+len), erster 1m-Schluss ausserhalb im Fenster danach; Stop andere Seite + 2 Ticks
orb(int start, int len, int fenster) =>
    var float h = na
    var float l = na
    var int   n = 0
    var bool  erl = false
    if neuerTag
        h := na
        l := na
        n := 0
        erl := false
    if nyMin >= start and nyMin < start + len
        h := na(h) ? high : math.max(h, high)
        l := na(l) ? low : math.min(l, low)
        n += 1
    d  = 0
    ds = 0.0
    if nyMin >= start + len and nyMin < start + len + fenster and n >= len - 1 and not na(h) and not erl and (close > h or close < l)
        erl := true
        d  := close > h ? 1 : -1
        ds := d > 0 ? close - l + 2 * tick : h - close + 2 * tick
    [d, ds, h, l]

// Volumenprofil der VORPERIODE (Woche "1W" / Monat "1M"): POC, VAH, VAL (70 %)
vaVor(string tf, float stufeB) =>
    var map<float, float> vp = map.new<float, float>()
    var float poc = na
    var float vah = na
    var float val = na
    if timeframe.change(tf) and map.size(vp) > 0
        ks = map.keys(vp)
        array.sort(ks)
        n  = array.size(ks)
        vs = array.new_float(n)
        tot = 0.0
        iP  = 0
        for i = 0 to n - 1
            v = map.get(vp, array.get(ks, i))
            array.set(vs, i, v)
            tot += v
            if v > array.get(vs, iP)
                iP := i
        lo  = iP
        hi  = iP
        acc = array.get(vs, iP)
        while acc < 0.7 * tot and (lo > 0 or hi < n - 1)
            a = lo > 0 ? array.get(vs, lo - 1) : -1.0
            b = hi < n - 1 ? array.get(vs, hi + 1) : -1.0
            if a >= b
                lo -= 1
                acc += a
            else
                hi += 1
                acc += b
        poc := array.get(ks, iP)
        vah := array.get(ks, hi)
        val := array.get(ks, lo)
        map.clear(vp)
    st = math.round((high + low + close) / 3 / stufeB) * stufeB
    map.put(vp, st, nz(map.get(vp, st)) + nz(volume))
    [poc[1], vah[1], val[1]]

ok(int d, float ds, int tmin) => d != 0 and nurEinMin and d * trend >= tmin and ds >= MINSTOP

// ============================================================ Webhook
kRoh = na(syminfo.current_contract) ? syminfo.root : syminfo.current_contract
kTl  = str.split(kRoh, ":")
symB = whTicker != "" ? whTicker : array.get(kTl, array.size(kTl) - 1)
px(float x) => str.tostring(math.round_to_mintick(x))
jsonEin(bool lang, float sl, float tp, int q) =>
    '{{"ticker":"' + symB + '","action":"' + (lang ? "buy" : "sell") + '","quantity":' + str.tostring(q) +
      ',"orderType":"market","sentiment":"' + (lang ? "bullish" : "bearish") + '","stopLoss":{{"type":"stop","stopPrice":' + px(sl) + '}}' +
      (na(tp) ? '' : ',"takeProfit":{{"limitPrice":' + px(tp) + '}}') + '}}'
jsonAus() => '{{"ticker":"' + symB + '","action":"exit"}}'
richtigesSymbol = syminfo.root == "{root}"
menge(float abstandP) =>
    richtigesSymbol ? int(math.max(1, math.min(maxKt, math.floor(risiko / (abstandP * syminfo.pointvalue))))) : 0

// ============================================================ Signale der Bots
{signale}

// ============================================================ Auftraege (1 Trade je Symbol)
pos  = strategy.position_size
flat = pos == 0
var string botAkt  = ""
var float  planAbs = na
var float  planZiel = na
var int    zeitEnde = -1
var bool   beNutzen = false
planAbsAlt  = planAbs
planZielAlt = planZiel
sDir  = 0
sAbs  = 0.0
sZiel = 0.0      // Ziel als Vielfaches des Stops (0 = kein Ziel)
sName = ""
sZeit = -1       // Zeit-Ausstieg (NY-Minute), -1 = keiner
sBE   = false
{auswahl}
if gesperrt
    if not flat
        strategy.close_all(comment = "Tagesschluss", alert_message = jsonAus())
{abbruch_limits}
else
    if flat and sDir != 0 and menge(sAbs) > 0
        q = menge(sAbs)
        nm = sName + (sDir > 0 ? " L" : " S")
        botAkt   := sName
        planAbs  := sAbs
        planZiel := sZiel * sAbs
        zeitEnde := sZeit
        beNutzen := sBE
        tpPreis = sZiel > 0 ? close + sDir * sZiel * sAbs : na
        strategy.entry(nm, sDir > 0 ? strategy.long : strategy.short, qty = q, alert_message = jsonEin(sDir > 0, close - sDir * sAbs, tpPreis, q))
        if sZiel > 0
            strategy.exit("x" + nm, from_entry = nm, loss = sAbs / tick, profit = sZiel * sAbs / tick, alert_message = jsonAus())
        else
            strategy.exit("x" + nm, from_entry = nm, loss = sAbs / tick, alert_message = jsonAus())
{limits}
    // Zeit-Ausstieg (Ausfuehrung zum Start der Kerze, die um zeitEnde beginnt)
    if not flat and zeitEnde >= 0 and schlussM >= zeitEnde and schlussM < 18 * 60
        strategy.close_all(comment = botAkt + " Zeit", alert_message = jsonAus())

// ============================================================ Verwaltung und Zeichnen
nOffen     = strategy.opentrades
neuerTrade = nOffen > 0 and strategy.opentrades.entry_bar_index(nOffen - 1) == bar_index
var float aktEin = na
var float aktSL  = na
var float aktTP  = na
var float aktAbs = na
var float mfe    = 0.0
var bool  beAn   = false
var string idAkt = ""
if neuerTrade
    idAkt := strategy.opentrades.entry_id(nOffen - 1)
    ein = strategy.opentrades.entry_price(nOffen - 1)
    dr  = pos > 0 ? 1 : -1
{neu_trade_plan}
    aktEin := ein
    aktSL  := ein - dr * aktAbs
    aktTP  := na(zl) or zl <= 0 ? na : ein + dr * zl
    mfe    := 0.0
    beAn   := false
    if zeichne
        q   = int(math.abs(pos))
        txt = idAkt + " " + str.tostring(q) + " Kt\\nSL " + px(aktSL) + "  -" + str.tostring(aktAbs * syminfo.pointvalue * q, "#,##0") + " $" +
             (na(aktTP) ? "\\nZeit-Ausstieg" : "\\nTP " + px(aktTP) + "  +" + str.tostring(zl * syminfo.pointvalue * q, "#,##0") + " $")
        label.new(bar_index, ein, txt, style = dr > 0 ? label.style_label_up : label.style_label_down,
             color = color.new(dr > 0 ? color.teal : color.maroon, 20), textcolor = color.white, size = size.small)
// Break-even ab 1R (nur Bots mit BE), gilt ab der naechsten Kerze
if not flat and not na(aktEin) and not gesperrt and beNutzen and not beAn
    dr = pos > 0 ? 1 : -1
    mfe := math.max(mfe, dr > 0 ? high - aktEin : aktEin - low)
    if mfe >= aktAbs
        beAn  := true
        aktSL := aktEin + dr * tick
        strategy.exit("x" + idAkt, from_entry = idAkt, stop = aktSL, limit = aktTP, alert_message = jsonAus())
if flat and not neuerTrade
    aktEin := na
    aktSL  := na
    aktTP  := na

plEin = plot(zeichne ? aktEin : na, "Einstieg", color = color.new(color.gray, 20), style = plot.style_linebr, linewidth = 1)
plSL  = plot(zeichne ? aktSL : na, "SL", color = color.new(color.red, 0), style = plot.style_linebr, linewidth = 2)
plTP  = plot(zeichne ? aktTP : na, "TP", color = color.new(color.green, 0), style = plot.style_linebr, linewidth = 2)
fill(plEin, plSL, color = color.new(color.red, 85), title = "Risiko")
fill(plEin, plTP, color = color.new(color.green, 85), title = "Ziel")
{plots}
bgcolor(gesperrt ? color.new(color.gray, 90) : na, title = "Tagesschluss")

f(x) => (x > 0 ? "▲" : x < 0 ? "▼" : "–")
var table t = table.new(position.bottom_right, 2, 7, bgcolor = color.new(color.black, 78), border_width = 1, border_color = color.new(color.gray, 60))
if barstate.islastconfirmedhistory or barstate.isrealtime
    table.cell(t, 0, 0, "{kurz_gross}", text_color = color.yellow, text_size = size.small)
    table.cell(t, 1, 0, "Trend " + str.tostring(trend, "#") + " / 5", text_color = color.yellow, text_size = size.small)
    table.cell(t, 0, 1, "Trend 60m (GC, MA, Donch, MACD, Abst.)", text_color = color.white, text_size = size.small)
    table.cell(t, 1, 1, f(golden) + " " + f(zweiMA) + " " + f(kanal50) + " " + f(macdSg) + " " + f(ens4h), text_color = color.white, text_size = size.small)
    table.cell(t, 0, 2, "Vortag ruhig / unter Schnitt", text_color = color.white, text_size = size.small)
    table.cell(t, 1, 2, (ruhig ? "JA" : "nein") + " / " + (unterSchnitt ? "JA" : "nein"), text_color = color.white, text_size = size.small)
    table.cell(t, 0, 3, "Risiko je Trade", text_color = color.white, text_size = size.small)
    table.cell(t, 1, 3, str.tostring(risiko, "#,##0") + " $  (" + modus + ", " + phase + ")", text_color = color.white, text_size = size.small)
    table.cell(t, 0, 4, "Aktueller Trade / Kontrakte", text_color = color.white, text_size = size.small)
    table.cell(t, 1, 4, (nOffen > 0 ? strategy.opentrades.entry_id(nOffen - 1) : "keiner") + " / " + str.tostring(pos), text_color = color.white, text_size = size.small)
    table.cell(t, 0, 5, "{zeile5_titel}", text_color = color.white, text_size = size.small)
    table.cell(t, 1, 5, {zeile5_wert}, text_color = color.white, text_size = size.small)
    okS = nurEinMin and richtigesSymbol
    table.cell(t, 0, 6, okS ? "Webhook-Symbol" : "ACHTUNG", text_color = okS ? color.white : color.red, text_size = size.small)
    table.cell(t, 1, 6, not richtigesSymbol ? "Symbol {chart} nutzen" : not nurEinMin ? "nur 1-Minuten-Chart" : symB, text_color = okS ? color.white : color.red, text_size = size.small)
'''

def orb_bot(var, start, ln, fen, tmin, filt, crv, name, be=False, zeit=-1):
    fcond = {"ruhig": " and ruhig", "unter": " and unterSchnitt", "alle": ""}[filt]
    return dict(var=var, name=name, crv=crv, be=be, zeit=zeit,
                sig=f"[{var}D, {var}S, {var}H, {var}L] = orb({start}, {ln}, {fen})\n{var}Ok = {var}An and ok({var}D, {var}S, {tmin}){fcond}")

IB_BLOCK = '''// Initial Balance 09:30-10:30: erster Schluss ausserhalb bis 15:00, IB 0,3-1,5 % vom Kurs, Limit 25 % zurueck, Stop 60 %, Ziel 75 % der IB.
// Limit nur aktiv, solange der letzte Schluss ausserhalb der Value Area der {va_name} liegt (in Richtung).
{va_zeile}
var float ibH = na
var float ibL = na
var int   ibN = 0
var bool  ibErl = false
if neuerTag
    ibH := na
    ibL := na
    ibN := 0
    ibErl := false
if nyMin >= 570 and nyMin < 630
    ibH := na(ibH) ? high : math.max(ibH, high)
    ibL := na(ibL) ? low : math.min(ibL, low)
    ibN += 1
ibW = ibH - ibL
var int   pDir = 0
var float pX   = na
var float pAb  = na
var float pZi  = na
if neuerTag
    pDir := 0
if ibAn and nyMin >= 630 and nyMin < 900 and ibN >= 55 and not na(ibH) and not ibErl and (close > ibH or close < ibL)
    ibErl := true
    d   = close > ibH ? 1 : -1
    rel = ibW / close * 100
    if nurEinMin and rel >= 0.3 and rel <= 1.5
        pDir := d
        pX   := math.round_to_mintick(d > 0 ? ibH - 0.25 * ibW : ibL + 0.25 * ibW)
        pAb  := 0.6 * ibW
        pZi  := 0.75 * ibW
nZu0 = strategy.closedtrades
if nZu0 > nz(nZu0[1]) and strategy.position_size == 0 and str.startswith(strategy.closedtrades.entry_id(nZu0 - 1), "IB")
    pDir := 0
vaOk = pDir > 0 ? close > vaVah : close < vaVal'''

LIMITS = '''    // IB-Limit: nur wenn flat, kein anderer Einstieg in dieser Kerze und Kurs ausserhalb der Vorperioden-Value-Area
    if pDir != 0 and flat and sDir == 0 and not na(vaVah) and vaOk and menge(pAb) > 0
        nmI = pDir > 0 ? "IB L" : "IB S"
        strategy.cancel(pDir > 0 ? "IB S" : "IB L")
        strategy.entry(nmI, pDir > 0 ? strategy.long : strategy.short, qty = menge(pAb), limit = pX,
             alert_message = jsonEin(pDir > 0, pX - pDir * pAb, pX + pDir * pZi, menge(pAb)))
        strategy.exit("xIB", from_entry = nmI, loss = pAb / tick, profit = pZi / tick, alert_message = jsonAus())
    else
        strategy.cancel("IB L")
        strategy.cancel("IB S")'''
ABBRUCH = '''    strategy.cancel("IB L")
    strategy.cancel("IB S")
    pDir := 0'''
NEU_PLAN_IB = '''    istIB = str.startswith(idAkt, "IB")
    aktAbs := istIB ? pAb : planAbsAlt
    zl = istIB ? pZi : planZielAlt
    if istIB
        beNutzen := false
        zeitEnde := -1
        pDir := 0'''
NEU_PLAN = '''    aktAbs := planAbsAlt
    zl = planZielAlt'''

def baue(dat, titel, kurz, chart, root, bsp, minstop, bots, extra_inputs, extra_sig, ib=None, plots="", zeile5=("", '""'), bots_text="", stretch=(540, 870)):
    inputs = "\n".join(f'{b["var"]}An = input.bool({str(b.get("an", True)).lower()}, "{b["name"]}", group = grpB)' for b in bots) + ("\n" + extra_inputs if extra_inputs else "")
    sig = "\n".join(b["sig"] for b in bots) + ("\n" + extra_sig if extra_sig else "")
    if ib:
        sig += "\n" + IB_BLOCK.format(**ib)
    # Auswahl nach Prioritaet (Reihenfolge)
    zeilen = []
    for i, b in enumerate(bots):
        kw = "if" if i == 0 else "else if"
        dvar = b.get("dvar", b["var"] + "D"); svar = b.get("svar", b["var"] + "S")
        zeilen.append(f'{kw} {b["var"]}Ok\n    sDir  := {dvar}\n    sAbs  := {svar}\n    sZiel := {b["crv"]}\n    sName := "{b["kurzname"]}"\n    sZeit := {b["zeit"]}\n    sBE   := {str(b["be"]).lower() if isinstance(b["be"], bool) else b["be"]}')
    auswahl = "\n".join(zeilen)
    txt = KOPF.format(titel=titel, kurz=kurz, kurz_gross=kurz.upper(), chart=chart, root=root, bsp=bsp, minstop=minstop, bot_inputs=inputs, signale=sig,
                      auswahl=auswahl, limits=LIMITS if ib else "", abbruch_limits=ABBRUCH if ib else "",
                      neu_trade_plan=NEU_PLAN_IB if ib else NEU_PLAN, plots=plots, str0=stretch[0], str1=stretch[1], zeile5_titel=zeile5[0], zeile5_wert=zeile5[1], bots_text=bots_text)
    open(os.path.join(HIER, "..", dat), "w").write(txt)

# ---------------- GOLD
g = [orb_bot("as", 1200, 30, 60, 3, "ruhig", 3.0, "Asien 20:00 (30 min, Ziel 3R, ruhiger Vortag)"),
     orb_bot("a18", 1080, 60, 60, 3, "unter", 3.0, "Asien 18:00 (60 min, Ziel 3R, Vortag unter Schnitt)"),
     orb_bot("lo", 180, 15, 60, 3, "ruhig", 3.0, "London 03:00 (15 min, Ziel 3R, ruhiger Vortag)"),
     dict(var="cr", name="Crabel (Vortagesspanne, Ziel 2R, ruhiger Vortag)", crv=2.0, be=False, zeit=-1,
          sig='''// Crabel: erster Schluss ueber Vortageshoch / unter Vortagestief bis 14:00, Stop andere Seite + 2 Ticks
var bool crErl = false
if neuerTag
    crErl := false
crD = 0
crS = 0.0
if nyMin < 14 * 60 and not crErl and not na(vH) and (close > vH or close < vL)
    crErl := true
    crD := close > vH ? 1 : -1
    crS := crD > 0 ? close - vL + 2 * tick : vH - close + 2 * tick
crOk = crAn and crD != 0 and crD * trend >= 3 and crS >= MINSTOP and ruhig'''),
     orb_bot("cx", 500, 15, 60, 3, "ruhig", 3.0, "COMEX 08:20 (15 min, Ziel 3R, ruhiger Vortag)")]
for b, k in zip(g, ["Asien20", "Asien18", "London", "Crabel", "COMEX"]): b["kurzname"] = k
# ---------------- GOLD: 4 neue Bots aus dem 26er-Paket (Runde 67d)
TAGESTYP = """// ---- ICT-Tagesablauf: Asien-Spanne 18:00-02:00, London 02:00-05:00 -> Tagestyp ab 05:00
var float aO = na
var float aC = na
var float aH = na
var float aL = na
var float lH = na
var float lL = na
var float lC = na
var string klasse = "sonst"
var bool klFertig = false
if neuerTag
    aO := open
    aH := high
    aL := low
    aC := close
    lH := na
    lL := na
    lC := na
    klasse := "sonst"
    klFertig := false
else if nyMin >= 1080 or nyMin < 120
    aH := na(aH) ? high : math.max(aH, high)
    aL := na(aL) ? low : math.min(aL, low)
    aC := close
if nyMin >= 120 and nyMin < 300
    lH := na(lH) ? high : math.max(lH, high)
    lL := na(lL) ? low : math.min(lL, low)
    lC := close
if nyMin >= 300 and nyMin < 1080 and not klFertig and not na(aH) and not na(lH) and not na(atr14)
    klFertig := true
    ar = aH - aL
    lr = lH - lL
    oben = lH > aH
    unten = lL < aL
    expA = ar >= 0.4 * atr14 and math.abs(aC - aO) >= 0.6 * ar
    if expA and lr <= 0.6 * ar
        klasse := "Asien-Expansion"
    if not expA and oben != unten
        klasse := "London-Manipulation"
        if (oben ? lC - aH : aL - lC) >= 0.2 * atr14
            klasse := "London-Expansion"
    if oben and unten
        klasse := "Search & Destroy"
ictSperre = nyMin >= 480 and nyMin < 1080 and (klasse == "London-Expansion" or klasse == "Search & Destroy")
"""
IFVG15 = """// ---- NEU IFVG 15m: 15-min-Kerzen aus dem 1m-Chart, FVG aus genau 3 Kerzen, Inversion spaetestens nach 3 Kerzen mit CISD (Schluss ueber/unter
// der Eroeffnung der ersten Kerze des Gegenschubs). Einstieg zur naechsten Minute, Stop hinter dem Extrem des Musters, Ziel 2R.
// Filter: Trend >= 2, nur in Richtung Vortagesschluss, keine NY-Einstiege an ICT-Tagen London-Expansion / Search & Destroy.
type Fvg15
    int   dir
    float top
    float ref
    int   sIdx
    int   cIdx
    float bRand
var array<float> q_o = array.new_float()
var array<float> q_h = array.new_float()
var array<float> q_l = array.new_float()
var array<float> q_c = array.new_float()
var int   n15 = 0
var array<Fvg15> fv15 = array.new<Fvg15>()
var float b_o = na
var float b_h = na
var float b_l = na
blk15 = math.floor(time / 900000)
if blk15 != blk15[1] or na(b_o)
    b_o := open
    b_h := high
    b_l := low
else
    b_h := math.max(b_h, high)
    b_l := math.min(b_l, low)
ifvD = 0
ifvS = 0.0
if time_close % 900000 == 0
    array.push(q_o, b_o)
    array.push(q_h, b_h)
    array.push(q_l, b_l)
    array.push(q_c, close)
    n15 += 1
    if array.size(q_o) > 80
        array.shift(q_o)
        array.shift(q_h)
        array.shift(q_l)
        array.shift(q_c)
    base = n15 - array.size(q_o)
    i = n15 - 1
    ci = close
    oi = b_o
    // 1) offene FVGs: Inversion in dieser 15m-Kerze?
    if array.size(fv15) > 0
        for x = array.size(fv15) - 1 to 0
            f = array.get(fv15, x)
            alt = i - f.cIdx
            weg = false
            if alt == 1 and ((f.dir == 1 and b_h < f.bRand) or (f.dir == -1 and b_l > f.bRand))
                weg := true
            else if (f.dir == 1 and ci > f.top) or (f.dir == -1 and ci < f.top)
                weg := true
                okC = f.dir == 1 ? (ci > oi and ci > f.ref) : (ci < oi and ci < f.ref)
                if okC and ifvD == 0 and f.sIdx >= base
                    ext = f.dir == 1 ? b_l : b_h
                    for q = f.sIdx - base to i - base
                        ext := f.dir == 1 ? math.min(ext, array.get(q_l, q)) : math.max(ext, array.get(q_h, q))
                    ifvD := f.dir
                    ifvS := math.abs(ci - ext) + tick
            else if alt >= 3
                weg := true
            if weg
                array.remove(fv15, x)
    // 2) neue FVG mit Kerze 3 = diese Kerze
    if array.size(q_o) >= 4
        k = array.size(q_o) - 1
        hA = array.get(q_h, k - 2)
        lA = array.get(q_l, k - 2)
        oB = array.get(q_o, k - 1)
        cB = array.get(q_c, k - 1)
        hB = array.get(q_h, k - 1)
        lB = array.get(q_l, k - 1)
        if b_h < lA and cB < oB and not (hB < array.get(q_l, k - 3))
            sp = k - 1
            while sp - 1 >= 0 and array.get(q_c, sp - 1) < array.get(q_o, sp - 1) and (k - 1) - sp < 20
                sp -= 1
            array.push(fv15, Fvg15.new(1, lA, array.get(q_o, sp), sp + base, i, lB))
        if b_l > hA and cB > oB and not (lB > array.get(q_h, k - 3))
            sp = k - 1
            while sp - 1 >= 0 and array.get(q_c, sp - 1) > array.get(q_o, sp - 1) and (k - 1) - sp < 20
                sp -= 1
            array.push(fv15, Fvg15.new(-1, hA, array.get(q_o, sp), sp + base, i, hB))
ifvOk = ifvAn and ok(ifvD, ifvS, 2) and ifvD * (close - vSchluss) > 0 and not (ictSperre and schlussM >= 480 and schlussM < 1080)
"""
ICTUMK = """// ---- NEU ICT-Umkehr: London (02-05) nimmt genau eine Seite der Asien-Spanne (Tagestyp London-Manipulation). 09:30-11:30: erster 1m-Schluss ueber
// (bzw. unter) der London-Mitte -> in die Gegenrichtung der genommenen Seite. Stop hinter dem London-Extrem + 2 Ticks, Ziel 1R, spaetestens nach 90 min raus.
var bool ictErl = false
if neuerTag
    ictErl := false
ictD = 0
ictS = 0.0
if klasse == "London-Manipulation" and nyMin >= 570 and nyMin < 690 and not ictErl and not na(lH)
    dRev = lL < aL ? 1 : -1
    lMid = (lH + lL) / 2
    if (dRev == 1 and close > lMid) or (dRev == -1 and close < lMid)
        ictErl := true
        ictD := dRev
        ictS := math.abs(close - (dRev == 1 ? lL : lH)) + 2 * tick
ictOk = ictAn and ok(ictD, ictS, 2)
ictZeit = schlussM + 90
"""
g += [dict(var="ifv", an=False, name="NEU: IFVG 15m (Trend >= 2, Vortagesschluss, ICT-Filter, Ziel 2R)", crv=2.0, be=False, zeit=-1, kurzname="IFVG15", sig=TAGESTYP + IFVG15),
      dict(var="a18b", an=False, name="NEU: Asien 18:00 Var. 2 (Trend >= 2, unter Schnitt, 60m-EMA20, Ziel 3R)", crv=3.0, be=False, zeit=-1, kurzname="Asien18b", dvar="a18D", svar="a18S",
           sig="a18bOk = a18bAn and ok(a18D, a18S, 2) and unterSchnitt and ema60 == a18D"),
      dict(var="ict", an=False, name="NEU: ICT-Umkehr nach London-Manipulation (09:30-11:30, Ziel 1R, max 90 min)", crv=1.0, be=False, zeit="ictZeit", kurzname="ICT", sig=ICTUMK),
      dict(var="lo2", an=False, name="NEU: London 03:00 Var. 2 (Trend >= 2, ruhig, 60m-EMA20, Ziel 3R)", crv=3.0, be=False, zeit=-1, kurzname="London2", dvar="loD", svar="loS",
           sig="lo2Ok = lo2An and ok(loD, loS, 2) and ruhig and ema60 == loD")]

baue("gold-zeitbots-1m.pine", "GOLD", "Gold Zeit-Bots 1m", "MGC1!", "MGC", "MGCZ2026", "1.0", g,
     'ibAn = input.bool(true, "Initial Balance NY (Limit, Vormonats-Value-Area)", group = grpB)', "",
     ib=dict(va_name="Vormonats", va_zeile='''// Vormonats-Profil aus 15-min-Daten (naeher am Backtest); falls TradingView dafuer zu wenig Historie liefert, aus 60-min-Daten
[va15P, va15H, va15L] = request.security(syminfo.tickerid, "15", vaVor("1M", 1.0), lookahead = barmerge.lookahead_on)
[va60P, va60H, va60L] = request.security(syminfo.tickerid, "60", vaVor("1M", 1.0), lookahead = barmerge.lookahead_on)
vaQuelle = na(va15H) ? "60m" : "15m"
vaPoc = na(va15H) ? va60P : va15P
vaVah = na(va15H) ? va60H : va15H
vaVal = na(va15H) ? va60L : va15L'''),
     plots='plot(zeichne and pDir != 0 and flat ? pX : na, "IB-Limit wartet", color = color.new(color.blue, 0), style = plot.style_linebr, linewidth = 2)\nplot(zeichne ? vaVah : na, "Vormonat VAH", color = color.new(color.purple, 40), style = plot.style_linebr)\nplot(zeichne ? vaVal : na, "Vormonat VAL", color = color.new(color.purple, 40), style = plot.style_linebr)',
     zeile5=("IB-Limit / Vormonat VAL-VAH", '(pDir == 0 ? "kein Limit" : (pDir > 0 ? "Long @ " : "Short @ ") + px(pX)) + " / " + (na(vaVah) ? "–" : px(vaVal) + "-" + px(vaVah) + " (" + vaQuelle + ")")'),
     bots_text='''//  Bots (Backtest je Bot, PF 5 Jahre | 2021-23 | 2024-26):
//   Asien 20:00  Spanne 20:00-20:30, Ausbruch bis 21:30, Ziel 3R, Trend >= 3, ruhiger Vortag      PF 2,58 | 2,20 | 2,98
//   Asien 18:00  Spanne 18:00-19:00, Ausbruch bis 20:00, Ziel 3R, Trend >= 3, Vortag unter Schnitt PF 1,77 | 8,92 | 1,31
//   London 03:00 Spanne 03:00-03:15, Ausbruch bis 04:15, Ziel 3R, Trend >= 3, ruhiger Vortag      PF 1,68 | 1,60 | 1,74
//   Crabel       Ausbruch Vortagesspanne bis 14:00, Ziel 2R, Trend >= 3, ruhiger Vortag           PF 2,50 | 2,82 | 2,34
//   COMEX 08:20  Spanne 08:20-08:35, Ausbruch bis 09:35, Ziel 3R, Trend >= 3, ruhiger Vortag      PF 2,02 | 2,26 | 1,89
//   Initial Balance 09:30-10:30, Limit 25 % zurueck, Stop 60 %, Ziel 75 % der IB, Vormonats-VA   PF 1,48 | 1,55 | 1,43
//  NEU (26er-Paket) - STANDARD AUS: im Walk-Forward-Test (Runde 80) nicht bestaetigt, nur zum Beobachten:
//   IFVG 15m     FVG 3 Kerzen + Inversion <= 3 Kerzen + CISD, Trend >= 2, Richtung Vortagesschluss, ICT-Filter, 2R   PF 1,31 (312 Tr.)
//   Asien 18 V2  wie Asien 18:00, aber Trend >= 2 + 60m-EMA20 in Richtung, Vortag unter Schnitt, 3R        PF 1,60 (107 Tr.)
//   ICT-Umkehr   London nimmt eine Seite der Asien-Spanne, 09:30-11:30 zurueck ueber/unter London-Mitte, 1R, max 90 min  PF 1,50 (115 Tr.)
//   London 03 V2 wie London 03:00, aber Trend >= 2 + 60m-EMA20 in Richtung, ruhiger Vortag, 3R             PF 1,69 (80 Tr.)''')

# ---------------- MES
m = [orb_bot("n5", 570, 5, 60, 3, "alle", 3.0, "NYSE 09:30 (5 min, Ziel 3R, Break-even ab 1R)", be="beAn5"),
     orb_bot("n15", 570, 15, 60, 3, "unter", 3.0, "NYSE 09:30 (15 min, Ziel 3R, Vortag unter Schnitt)"),
     dict(var="stc", name="NEU: Stretch 09:30 (Ziel 2R, bis 16:00, ruhiger Vortag)", crv=2.0, be=False, zeit=960, kurzname="Stretch",
          sig='''// NEU - Crabel "Stretch": Eroeffnung 09:30, Stretch = 10-Tage-Mittel von min(Hoch - Eroeffnung, Eroeffnung - Tief) (09:30-16:00).
// Erster Schluss ueber Eroeffnung + Stretch / unter Eroeffnung - Stretch bis 15:00, Stop an der Eroeffnung + 2 Ticks, Ziel 2R, sonst raus 16:00.
var float rO = na
var bool  stErl = false
if nyMin == 570
    rO := open
    stErl := false
stcD = 0
stcS = 0.0
if nyMin >= 570 and nyMin < 900 and not stErl and not na(stretch) and not na(rO) and (close > rO + stretch or close < rO - stretch)
    stErl := true
    stcD := close > rO ? 1 : -1
    stcS := math.abs(close - rO) + 2 * tick
stcOk = stcAn and stcD != 0 and nurEinMin and ruhig''')]
m[0]["kurzname"] = "NYSE5"; m[1]["kurzname"] = "NYSE15"
baue("mes-zeitbots-1m.pine", "MES", "MES Zeit-Bots 1m", "MES1!", "MES", "MESZ2026", "2.25", m,
     'beAn5 = input.bool(true, "   NYSE 5 min: Break-even ab 1R", group = grpB)', "",
     zeile5=("Spanne 5 / 15 min / Stretch", '(na(n5H) ? "–" : px(n5L) + "-" + px(n5H)) + " / " + (na(n15H) ? "–" : px(n15L) + "-" + px(n15H)) + " / " + (na(stretch) ? "–" : px(stretch))'), stretch=(570, 960),
     bots_text='''//  Bots (Backtest je Bot, PF 5 Jahre | 2021-23 | 2024-26):
//   NYSE 5 min   Spanne 09:30-09:35, Ausbruch bis 10:35, Ziel 3R, Trend >= 3 (+ Break-even ab 1R)  PF 1,63 | 1,54 | 1,71
//   NYSE 15 min  Spanne 09:30-09:45, Ausbruch bis 10:45, Ziel 3R, Trend >= 3, Vortag unter Schnitt  PF 1,69 | 1,79 | 1,63
//   NEU Stretch  Eroeffnung 09:30 +/- Stretch bis 15:00, Stop Eroeffnung, Ziel 2R, bis 16:00, ruhiger Vortag
//                PF 2021-24 1,20 | 2025 1,55 | 2026 1,50
//   Gleiche Startzeit: Vorrang in dieser Reihenfolge (1 Trade je Symbol).''')

# ---------------- MNQ
q = [orb_bot("lo", 180, 30, 60, 3, "unter", 3.0, "London 03:00 (30 min, Ziel 3R, Vortag unter Schnitt)"),
     dict(var="gf", name="Gap-Fill 09:30 (bis Vortagesschluss, ruhiger Vortag, bis 12:00)", crv=2.0, be=False, zeit=720, kurzname="GapFill",
          sig='''// Gap-Fill: Eroeffnungsluecke 09:30 zum Schluss 16:00 des Vortags, 0,1-0,6 Tages-ATR, gegen die Luecke,
// Stop 0,5 x Luecke + 2 Ticks, Ziel = Luecke (Vortagesschluss), spaetestens 12:00 raus. Nur nach ruhigem Vortag.
gfD = 0
gfS = 0.0
gfLuecke = 0.0
if nyMin == 570 and not na(vSchluss) and not na(atr14)
    gap = open - vSchluss
    rel = math.abs(gap) / atr14
    if rel >= 0.1 and rel <= 0.6
        gfD := gap > 0 ? -1 : 1
        gfLuecke := math.abs(gap)
        gfS := 0.5 * gfLuecke + 2 * tick
gfOk = gfAn and gfD != 0 and nurEinMin and ruhig''')]
q += [orb_bot("n15", 570, 15, 60, 3, "alle", 3.0, "NEU: NYSE 09:30 (15 min, Ziel 3R)"),
      orb_bot("us", 600, 15, 60, 3, "unter", 3.0, "NEU: US 10:00 (15 min, Ziel 3R, Vortag unter Schnitt)")]
q[2]["kurzname"] = "NYSE15"; q[3]["kurzname"] = "US10"
q[2]["an"] = False   # Runde 61/80: NYSE 15 verschlechtert das Paket ueber 5 Jahre -> Standard aus
q[0]["kurzname"] = "London"
# Gap-Fill-Ziel ist die Luecke (in Stop-Vielfachen: Luecke / Stop)
q[1]["crv"] = "gfLuecke / gfS"
baue("mnq-zeitbots-1m.pine", "MNQ", "MNQ Zeit-Bots 1m", "MNQ1!", "MNQ", "MNQZ2026", "3.5", q,
     'ibAn = input.bool(true, "Initial Balance NY (Limit, Vorwochen-Value-Area)", group = grpB)', "",
     ib=dict(va_name="Vorwoche", va_zeile='[vaPoc, vaVah, vaVal] = vaVor("1W", 5.0)   // 1-min-Daten des Charts (eine volle Vorwoche ist auch bei Essential vorhanden)'),
     plots='plot(zeichne and pDir != 0 and flat ? pX : na, "IB-Limit wartet", color = color.new(color.blue, 0), style = plot.style_linebr, linewidth = 2)\nplot(zeichne ? vaVah : na, "Vorwoche VAH", color = color.new(color.purple, 40), style = plot.style_linebr)\nplot(zeichne ? vaVal : na, "Vorwoche VAL", color = color.new(color.purple, 40), style = plot.style_linebr)',
     zeile5=("IB-Limit / Vorwoche VAL-VAH", '(pDir == 0 ? "kein Limit" : (pDir > 0 ? "Long @ " : "Short @ ") + px(pX)) + " / " + (na(vaVah) ? "–" : px(vaVal) + "-" + px(vaVah))'),
     bots_text='''//  Bots (Backtest je Bot, PF 5 Jahre | 2021-23 | 2024-26):
//   London 03:00 Spanne 03:00-03:30, Ausbruch bis 04:30, Ziel 3R, Trend >= 3, Vortag unter Schnitt   PF 1,64 | 1,54 | 1,70
//   Gap-Fill     Luecke 09:30 zum Vortagesschluss (0,1-0,6 ATR), gegen die Luecke, ruhiger Vortag    PF 1,53 | 1,29 | 1,76
//   Initial Balance 09:30-10:30, Limit 25 % zurueck, Stop 60 %, Ziel 75 %, Vorwochen-Value-Area       PF 1,53 | 1,34 | 1,71
//   NEU NYSE 15  Spanne 09:30-09:45, Ausbruch bis 10:45, Ziel 3R, Trend >= 3                  PF 2021-24 1,19 | 2025 1,82 | 2026 2,50
//   NEU US 10:00 Spanne 10:00-10:15, Ausbruch bis 11:15, Ziel 3R, Trend >= 3, unter Schnitt   PF 2021-24 1,27 | 2025 1,76 | 2026 1,61''')

# ---------------- OEL
o = [orb_bot("as", 1080, 60, 60, 3, "alle", 2.0, "Asien 18:00 (60 min, Ziel 2R)"),
     orb_bot("n5", 570, 5, 60, 3, "ruhig", 3.0, "NYSE 09:30 (5 min, Ziel 3R, ruhiger Vortag)"),
     orb_bot("n15", 570, 15, 60, 3, "ruhig", 2.0, "NYSE 09:30 (15 min, Ziel 2R, ruhiger Vortag)"),
     dict(var="stc", name="Stretch 09:00 (bis 14:30, ruhiger Vortag)", crv=0.0, be=False, zeit=870, kurzname="Stretch",
          sig='''// Crabel "Stretch": Eroeffnung 09:00, Stretch = 10-Tage-Mittel von min(Hoch - Eroeffnung, Eroeffnung - Tief) (09:00-14:30).
// Erster Schluss ueber Eroeffnung + Stretch / unter Eroeffnung - Stretch bis 13:30, Stop an der Eroeffnung, Ausstieg 14:30.
var float rO = na
var bool  stErl = false
if nyMin == 540
    rO := open
    stErl := false
stcD = 0
stcS = 0.0
if nyMin >= 540 and nyMin < 810 and not stErl and not na(stretch) and not na(rO) and (close > rO + stretch or close < rO - stretch)
    stErl := true
    stcD := close > rO ? 1 : -1
    stcS := math.abs(close - rO) + 2 * tick
stcOk = stcAn and stcD != 0 and nurEinMin and stcD * trend >= 3 and ruhig'''),
     dict(var="cr", name="Crabel 08:00-12:00 (Stop Mitte, Ziel 2R)", crv=2.0, be=False, zeit=-1, kurzname="Crabel", an=False,
          sig='''// Crabel (alt, Standard aus): erster Schluss ausserhalb der Vortagesspanne 08:00-12:00, Stop Mitte der Spanne + 2 Ticks
var bool crErl = false
if neuerTag
    crErl := false
crD = 0
crS = 0.0
if nyMin >= 480 and nyMin < 720 and not crErl and not na(vH) and (close > vH or close < vL)
    crErl := true
    crD := close > vH ? 1 : -1
    crS := math.abs(close - (vH + vL) / 2) + 2 * tick
crOk = crAn and crD != 0 and crD * trend >= 3 and crS >= MINSTOP and ruhig''')]
o[4:4] = [orb_bot("lo", 180, 15, 60, 3, "alle", 2.0, "NEU: London 03:00 (15 min, Ziel 2R)"),
          orb_bot("us", 600, 15, 60, 2, "ruhig", 3.0, "NEU: US 10:00 (15 min, Ziel 3R, Trend >= 2, ruhiger Vortag)")]
o[4]["kurzname"] = "London"; o[5]["kurzname"] = "US10"
for b, k in zip(o[:3], ["Asien18", "NYSE5", "NYSE15"]): b["kurzname"] = k
baue("oel-zeitbots-1m.pine", "ROHOEL", "Oel Zeit-Bots 1m", "MCL1!", "MCL", "MCLZ2026", "0.10", o, "", "",
     zeile5=("Stretch / Eroeffnung 09:00", '(na(stretch) ? "–" : px(stretch)) + " / " + (na(rO) ? "–" : px(rO))'),
     bots_text='''//  Bots (Backtest je Bot, PF 5 Jahre | 2021-23 | 2024-26):
//   Asien 18:00  Spanne 18:00-19:00, Ausbruch bis 20:00, Ziel 2R, Trend >= 3                        PF 1,42 | 1,52 | 1,32
//   NYSE 5 min   Spanne 09:30-09:35, Ausbruch bis 10:35, Ziel 3R, Trend >= 3, ruhiger Vortag         PF 2,26 | 3,23 | 1,47
//   NYSE 15 min  Spanne 09:30-09:45, Ausbruch bis 10:45, Ziel 2R, Trend >= 3, ruhiger Vortag         PF 1,93 | 2,65 | 1,34
//   Stretch      Eroeffnung 09:00 +/- Stretch, Stop Eroeffnung, Ausstieg 14:30, Trend >= 3, ruhig    PF 1,89 | 2,09 | 1,61
//   NEU London   Spanne 03:00-03:15, Ausbruch bis 04:15, Ziel 2R, Trend >= 3               PF 2021-24 1,11 | 2025 1,53 | 2026 1,40
//   NEU US 10:00 Spanne 10:00-10:15, Ausbruch bis 11:15, Ziel 3R, Trend >= 2, ruhig        PF 2021-24 1,29 | 2025 1,56 | 2026 1,48
//   Crabel (Standard aus) Vortagesspanne 08:00-12:00, Stop Mitte, Ziel 2R                          PF 1,23 | 1,16 | 1,30''')
print("fertig")
