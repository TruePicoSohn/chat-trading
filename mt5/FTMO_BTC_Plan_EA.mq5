//+------------------------------------------------------------------+
//|  NEU 06.12.2026 (r856): Teil TREND - auf Nutzerwunsch jetzt AN:    |
//|  BTC long, solange der Tagesschluss (17:00 NY) ueber SMA50 liegt;  |
//|  Einstieg/Ausstieg zur naechsten Tageseroeffnung, Groesse = Anteil |
//|  vom Konto als Nennwert (Standard 20 %). Test mit FTMO-Kosten +    |
//|  0,05 %/Nacht: PF 4,93 (2019-22) / 3,40 (2023-26), 74 Trades,     |
//|  gegen Zufall mit gleicher Haltedauer Rang-p 0,009 - aber der vorab |
//|  festgelegte t-Test verfehlt (p 0,059) -> Kandidat. Aus: InpTR_An. |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  STAND 06.12.2026 (r855, FTMO-Kosten 0,09 %/Runde): NEU Teil-1-    |
//|  LONGS bleiben bis 20:00 NY offen (statt 16:00), Shorts + Teil 2   |
//|  weiter 16:00. Test: Lernen 2019-22 PF 1,52 -> 1,71, Pruefen       |
//|  2023-26 PF 1,22 -> 1,32, Summe +16,4 -> +25,8 R (vorab festgelegt).|
//|  Ausschalten: InpLong20 = false. Kapitulations-Kauf mit FTMO-Kosten |
//|  durchgefallen (PF 1,28/1,05) - nicht eingebaut. NICHT kompiliert. |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  FTMO_BTC_Plan_EA   - FTMO 100K PLAN (29.11.2026, Investor-PDF r750)  |
//|  Gleiche Regeln wie BTC_US_Vormittag_V2_EA         ; nur die Standardwerte sind fuer FTMO   |
//|  100K eingestellt: Risiko Teil 1 = 0,625 % (Teil 2 gleiche Lots), Magic 20261232. |
//|  FTMO-MT5-Konten sind Hedging-Konten (beide Teile moeglich).         |
//|  Rechnung r748b/r750: Index 1,25 % + Gold 1,25/0,625 % + BTC 0,625 %|
//|  = Median ~2.750 $/Monat je 100K (FTMO-Regeln, 24 Monate).         |
//|  Empfohlen: FTMO 2-Step SWING (keine News-/Pausen-Regel). Margin    |
//|  fuer BTC im Swing-Konto vorher pruefen. NICHT hier kompiliert.     |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  BTC_US_Vormittag_V2_EA.mq5 - BTC Fortsetzung US-Vormittag (V2)   |
//|  V2 (29.11.26): Regel unveraendert. Neu: Lot-Rechnung mit Ersatz  |
//|  ueber Tick-Wert, Mindest-Lot-Regel wie Nasdaq/Gold, und bei      |
//|  0 Lots stehen Konto, Verlust je Lot und Mindest-Lot im Journal.  |
//|  Warnt, wenn im Tester 'Gewinn in Pips' an ist (Lots dann falsch). |
//|  Ersetzt BTC_US_Vormittag_EA (gleiche Magic) - nicht beide laufen.|
//|  Regel (r671/r674/r740/r741):                                      |
//|   Bewegung = Schluss der letzten M1-Kerze vor 11:00 NY minus       |
//|   Eroeffnung der ersten M1-Kerze ab 08:30 NY (gleicher Handelstag, |
//|   Mo-Fr). Schwelle = k x ATR20 x Wurzel(2,5/23); ATR20 = Wilder-ATR |
//|   der BTC-Handelstage 18:00-17:00 NY (alle Tage, bis gestern).      |
//|   Um 11:00 NY Einstieg in Richtung der Bewegung, Ausstieg 16:00 NY.|
//|    Teil 1: |Bewegung| > 1,0 x Schwelle, Stop 0,5 x ATR20           |
//|    Teil 2: |Bewegung| > 1,5 x Schwelle, KEIN Stop (gleiche Lots)    |
//|   -> starke Tage 2 Positionen, mittlere Tage 1 Position.           |
//|  Test BTC 2018-2026, Kosten 8 Bp, je Teil gleiche Groesse:         |
//|   beide zusammen PF 1,50, je Jahr 2023 1,31 | 2024 1,51 | 2025 1,46 |
//|   | 2026 1,55; groesster Rueckgang 31 % (ohne Hebel, je Teil 1x).   |
//|   Teil 1 allein PF 1,36, Teil 2 allein PF 1,81. Auf ETH NICHT       |
//|   bestaetigt (PF 1,11) -> nur BTCUSD.                              |
//|  Braucht ein HEDGING-Konto (zwei Positionen, Teil 1 mit Stop).     |
//|  Auf Netting-Konten handelt der EA nur Teil 2.                     |
//|  Chart: BTCUSD, Zeitrahmen egal. "Max. Balken im Chart" >= 100000. |
//|  NICHT kompiliert - in MetaEditor kompilieren. ERST AUF DEMO.      |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "2.00"
#property strict
#include <Trade/Trade.mqh>

input group "Regel (getestet)"
input int    InpSignalVon   = 830;     // Signal ab (HHMM NY)
input int    InpEinstieg    = 1100;    // Einstieg / Signal-Ende (HHMM NY)
input int    InpAusstieg    = 1600;    // Ausstieg (HHMM NY)
input bool   InpLong20      = true;    // r855: Teil-1-LONGS bis InpLongAus offen lassen (Shorts/Teil 2 bleiben bei InpAusstieg)
input int    InpLongAus     = 2000;    // Ausstieg Teil-1-Longs (HHMM NY, nach dem 18:00-Tageswechsel)
input double InpK1          = 1.0;     // Teil 1: Schwelle (x ATR x Wurzel(Fensteranteil))
input double InpStop1ATR    = 0.5;     // Teil 1: Stop (x ATR20)
input double InpK2          = 1.5;     // Teil 2: Schwelle
input bool   InpTeil1       = true;    // Teil 1 handeln
input bool   InpTeil2       = true;    // Teil 2 handeln
input int    InpATRTage     = 20;      // ATR-Laenge (Handelstage, Wilder)
input int    InpTagEnde     = 1700;    // Handelstag-Ende fuer die ATR (HHMM NY)
input int    InpFenster     = 5;       // Minuten nach 11:00, in denen noch eingestiegen werden darf

input group "Risiko"
input double InpRisikoProzent = 0.625;   // Teil 1: Risiko in % vom Konto bis zum Stop; Teil 2 bekommt dieselben Lots
input double InpTeil2Faktor   = 1.0;   // Teil 2: Lots = Faktor x Lots Teil 1 (getestet: 1)
input double InpMaxSpreadProz = 0.10;  // kein Einstieg, wenn Spread > x % vom Kurs
input double InpMaxRisikoMinLot = 25.0; // Mindest-Lot trotzdem handeln, wenn sein Risiko hoechstens x % ist (0 = nie)

input group "Zeit (Serverzeit -> UTC)"
input int    InpZeitModus   = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int    InpGMTOffset   = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "TREND - BTC Tages-Trend long (r856, Kandidat, auf Nutzerwunsch AN)"
input bool   InpTR_An      = false;     // Teil TREND an (long solange Tagesschluss > SMA50) - r868c: 20 % TREND = 60 % Kontoverlust nach Wochenend-Korrektur -> Standard AUS (Plan ohne TREND gerechnet)
input double InpTR_Anteil  = 20.0;      // Nennwert in % vom Konto (20 % -> -15 % BTC-Tag = -3 % Konto)
input int    InpTR_SMA     = 50;        // SMA-Laenge (getestet 50)
input ulong  InpTR_Magic   = 20261265;  // Magic Teil TREND

input group "Sonstiges"
input ulong  InpMagic       = 20261232; // Magic Number
input int    InpSlippage    = 100;      // Max. Abweichung (Punkte)

CTrade   trade;
int      entschiedenTag = -1;
string   meldung = "gestartet";
double   lATR = 0, lBew = 0, lSchw = 0;
bool     hedging = true;
string   lotInfo = "";

//+------------------------------------------------------------------+ Zeit (wie Gold-EA)
datetime NterSonntag(int jahr, int monat, int n)
{
   MqlDateTime s; s.year = jahr; s.mon = monat; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   datetime t = StructToTime(s); MqlDateTime d; TimeToStruct(t, d);
   s.day = 1 + (7 - d.day_of_week) % 7 + 7 * (n - 1); return StructToTime(s);
}
bool USSommer(datetime utc)
{
   MqlDateTime d; TimeToStruct(utc, d);
   return utc >= NterSonntag(d.year, 3, 2) + 7 * 3600 && utc < NterSonntag(d.year, 11, 1) + 6 * 3600;
}
int ServerOffset(datetime server)
{
   if(InpZeitModus == 0) return (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
   if(InpZeitModus == 2) return InpGMTOffset;
   return USSommer(server - 2 * 3600) ? 3 : 2;
}
datetime UTC(datetime server) { return server - ServerOffset(server) * 3600; }
datetime NY(datetime server)  { datetime u = UTC(server); return u - (USSommer(u) ? 4 : 5) * 3600; }
int MinTag(datetime t)        { return (int)(((long)t % 86400) / 60); }
int HHMM(int x)               { return (x / 100) * 60 + x % 100; }
int TsMin(int m)              { return ((m - 1080) % 1440 + 1440) % 1440; }      // Minuten seit 18:00 NY
int TagId(datetime server)    { return (int)(((long)NY(server) + 6 * 3600) / 86400); }

//+------------------------------------------------------------------+ ATR20 der Handelstage 18:00-17:00 NY (M5, alle Tage)
void TagAbschliessen(bool da, bool komplett, double h, double l, double c, double &vC, bool &vCDa, double &atr, int &nTage)
{
   if(!da || !komplett) return;
   double tr = vCDa ? MathMax(h - l, MathMax(MathAbs(h - vC), MathAbs(l - vC))) : h - l;
   atr = (nTage == 0) ? tr : atr + (tr - atr) / InpATRTage;
   nTage++; vC = c; vCDa = true;
}
bool BerechneATR(datetime jetzt, int tagHeute, double &atr, int &nTage)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M5, jetzt - 200 * 86400, jetzt, r);
   atr = 0; nTage = 0;
   if(n <= 0) { Print("BTC-VM: keine M5-Kerzen (", GetLastError(), ")"); return false; }
   int tsEnde = TsMin(HHMM(InpTagEnde)), akt = -1; bool da = false, komplett = false, vCDa = false; double h = 0, l = 0, c = 0, vC = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time); int td = (int)(((long)ny + 6 * 3600) / 86400);
      if(td >= tagHeute) break;
      if(td != akt) { TagAbschliessen(da, komplett, h, l, c, vC, vCDa, atr, nTage); akt = td; da = false; komplett = false; }
      if(TsMin(MinTag(ny)) < tsEnde)
      {
         if(!da) { h = r[i].high; l = r[i].low; da = true; } else { h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); }
         c = r[i].close;
      }
      else if(da) komplett = true;
   }
   TagAbschliessen(da, komplett, h, l, c, vC, vCDa, atr, nTage);
   return nTage >= InpATRTage;
}
//+------------------------------------------------------------------+ Bewegung 08:30 -> letzte Kerze vor 11:00 (M1, heutiger Handelstag)
bool Bewegung(datetime jetzt, int tagHeute, double &bew)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, jetzt - 20 * 3600, jetzt, r);
   int tsV = TsMin(HHMM(InpSignalVon)), tsE = TsMin(HHMM(InpEinstieg)); bool hatO = false, hatC = false; double o = 0, c = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time);
      if((int)(((long)ny + 6 * 3600) / 86400) != tagHeute) continue;
      int ts = TsMin(MinTag(ny));
      if(!hatO && ts >= tsV && ts < tsE) { o = r[i].open; hatO = true; }
      if(ts < tsE && ts >= tsV) { c = r[i].close; hatC = true; }             // letzte Kerze vor 11:00 gewinnt
   }
   bew = c - o; return hatO && hatC;
}
int MeinePositionen(ulong &tks[])
{
   ArrayResize(tks, 0);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic) { int k = ArraySize(tks); ArrayResize(tks, k + 1); tks[k] = t; }
   }
   return ArraySize(tks);
}
double JeLot(int d, double preis, double stopAbst)               // Verlust von 1 Lot bis zum Stop in Kontowaehrung
{
   double sl = preis - d * stopAbst, v = 0;
   if(OrderCalcProfit(d > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, v) && MathAbs(v) > 0) return MathAbs(v);
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), tsz = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0) tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   return (tv > 0 && tsz > 0) ? stopAbst / tsz * tv : 0;               // Ersatz, falls OrderCalcProfit nichts liefert
}
double LotsTeil1(int d, double preis, double stopAbst)
{
   double jeLot = JeLot(d, preis, stopAbst), eq = AccountInfoDouble(ACCOUNT_EQUITY);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   if(step <= 0) step = 0.01;
   lotInfo = StringFormat("Konto %.0f %s | Risiko %.2f %% = %.0f | Verlust je 1 Lot bis Stop %.0f (Stop %.0f x Kontraktgroesse %.4g = %.0f) | Mindest-Lot %.2f, Schritt %.2f",
                          eq, AccountInfoString(ACCOUNT_CURRENCY), InpRisikoProzent, eq * InpRisikoProzent / 100.0, jeLot, stopAbst, cs, stopAbst * cs, mn, step);
   if(jeLot <= 0 || eq <= 0) { lotInfo += " | Verlust je Lot nicht berechenbar"; return 0; }
   if(cs > 0 && jeLot > 20.0 * stopAbst * cs)
      lotInfo += StringFormat(" | WARNUNG: Verlust je Lot %.0fx hoeher als Stop x Kontraktgroesse - im Tester Haken 'Gewinn in Pips' raus (bei Cent-/JPY-Konto normal)", jeLot / (stopAbst * cs));
   double v = MathFloor(eq * InpRisikoProzent / 100.0 / jeLot / step + 1e-9) * step;
   if(v < mn && InpMaxRisikoMinLot > 0 && jeLot * mn / eq * 100.0 <= InpMaxRisikoMinLot)
   { v = mn; lotInfo += StringFormat(" | Mindest-Lot gehandelt (Risiko %.2f %%)", jeLot * mn / eq * 100.0); }
   return v;
}
double Norm(double v)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   v = MathFloor(v / step + 1e-9) * step;
   if(v < mn) return 0;
   return NormalizeDouble(MathMin(v, mx), 2);
}
//+------------------------------------------------------------------+
void Entscheiden(datetime jetzt, int tagHeute)
{
   MqlDateTime d; TimeToStruct((datetime)((long)tagHeute * 86400), d);
   if(d.day_of_week == 0 || d.day_of_week == 6) { meldung = "Wochenende - kein Handel (Regel nur Mo-Fr)"; return; }
   double atr; int nT;
   if(!BerechneATR(jetzt, tagHeute, atr, nT) || atr <= 0) { meldung = StringFormat("zu wenig Verlauf fuer ATR (%d Tage) - Max. Balken erhoehen", nT); Print("BTC-VM: ", meldung); return; }
   double bew;
   if(!Bewegung(jetzt, tagHeute, bew)) { meldung = "M1-Kerzen 08:30-11:00 fehlen - kein Trade"; Print("BTC-VM: ", meldung); return; }
   double anteil = (double)(TsMin(HHMM(InpEinstieg)) - TsMin(HHMM(InpSignalVon))) / 1380.0;      // 23 Std. = 1380 Min
   double schw = atr * MathSqrt(anteil); lATR = atr; lBew = bew; lSchw = schw;
   bool t1 = InpTeil1 && hedging && MathAbs(bew) > InpK1 * schw, t2 = InpTeil2 && MathAbs(bew) > InpK2 * schw;
   if(!t1 && !t2) { meldung = StringFormat("kein Trade: Bewegung %+.0f, Schwelle Teil 1 %.0f / Teil 2 %.0f", bew, InpK1 * schw, InpK2 * schw); Print("BTC-VM: ", meldung); return; }
   int dir = bew > 0 ? 1 : -1;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), preis = dir > 0 ? ask : bid;
   if(bid > 0 && (ask - bid) / bid * 100.0 > InpMaxSpreadProz) { meldung = StringFormat("Spread %.3f %% zu gross - kein Trade", (ask - bid) / bid * 100.0); Print("BTC-VM: ", meldung); return; }
   double stopAbst = InpStop1ATR * atr, l1 = LotsTeil1(dir, preis, stopAbst);
   string txt = "";
   if(t1)
   {
      double v = Norm(l1); double sl = NormalizeDouble(preis - dir * stopAbst, _Digits);
      if(v > 0 && (dir > 0 ? trade.Buy(v, _Symbol, 0.0, sl, 0.0, "BTC-VM Teil1") : trade.Sell(v, _Symbol, 0.0, sl, 0.0, "BTC-VM Teil1")))
      {
         txt += StringFormat("Teil 1 %.2f Lot, Stop %.0f | ", v, sl);
         // Stop vom echten Einstieg aus (wie im Test)
         ulong tks[]; int n = MeinePositionen(tks);
         for(int i = 0; i < n; i++) if(PositionSelectByTicket(tks[i]) && StringFind(PositionGetString(POSITION_COMMENT), "Teil1") >= 0)
         { double ein = PositionGetDouble(POSITION_PRICE_OPEN), sl2 = NormalizeDouble(ein - dir * stopAbst, _Digits); if(MathAbs(sl2 - PositionGetDouble(POSITION_SL)) >= _Point / 2) trade.PositionModify(tks[i], sl2, 0.0); }
      }
      else txt += (v <= 0 ? "Teil 1: 0 Lots (siehe Lots-Zeile) | " : "Teil 1 fehlgeschlagen: " + trade.ResultRetcodeDescription() + " | ");
   }
   if(t2)
   {
      double v = Norm(l1 * InpTeil2Faktor);
      if(v > 0 && (dir > 0 ? trade.Buy(v, _Symbol, 0.0, 0.0, 0.0, "BTC-VM Teil2") : trade.Sell(v, _Symbol, 0.0, 0.0, 0.0, "BTC-VM Teil2"))) txt += StringFormat("Teil 2 %.2f Lot ohne Stop", v);
      else txt += (v <= 0 ? "Teil 2: 0 Lots (siehe Lots-Zeile)" : "Teil 2 fehlgeschlagen: " + trade.ResultRetcodeDescription());
   }
   meldung = StringFormat("%s %s @ %.0f | Bewegung %+.0f (Schwelle %.0f) | %s", TimeToString((datetime)((long)tagHeute * 86400), TIME_DATE), dir > 0 ? "LONG" : "SHORT", preis, bew, schw, txt);
   Print("BTC-VM: ", meldung);
   Print("BTC-VM Lots: ", lotInfo);
}
CTrade   tradeTR;
datetime TR_bar = 0;
string   TR_meldung = "Trend: wartet auf Tageskerze";
ulong TR_Pos()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong t = PositionGetTicket(i); if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpTR_Magic) return t; }
   return 0;
}
void TR_Tick()
{
   if(!InpTR_An) return;
   datetime b0 = iTime(_Symbol, PERIOD_D1, 0);
   if(b0 == 0 || b0 == TR_bar) return;                                    // einmal je neuer Tageskerze (= Eroeffnung, wie im Test)
   MqlRates r[]; int n = CopyRates(_Symbol, PERIOD_D1, 1, InpTR_SMA + 5, r); // fertige Tageskerzen, aelteste zuerst
   if(n < InpTR_SMA) { TR_meldung = "Trend: zu wenig Tageskerzen"; return; }
   TR_bar = b0;
   double sma = 0; for(int k = n - InpTR_SMA; k < n; k++) sma += r[k].close; sma /= InpTR_SMA;
   double C = r[n - 1].close; ulong t = TR_Pos();
   if(t != 0 && C < sma)
   { if(tradeTR.PositionClose(t, InpSlippage)) TR_meldung = StringFormat("Trend: geschlossen (Schluss %.0f < SMA%d %.0f)", C, InpTR_SMA, sma); else TR_meldung = "Trend: Schliessen fehlgeschlagen " + (string)tradeTR.ResultRetcode(); Print(TR_meldung); }
   else if(t == 0 && C > sma)
   {
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
      double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
      if(step <= 0) step = 0.01; if(cs <= 0) cs = 1;
      double v = MathMin(MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * InpTR_Anteil / 100.0 / (ask * cs) / step) * step, mx);
      if(v < mn) TR_meldung = "Trend: Lots unter Mindestgroesse";
      else if(tradeTR.Buy(v, _Symbol, 0, 0, 0, "BTC-TREND")) TR_meldung = StringFormat("Trend: LONG %.2f Lot @ %.0f (Schluss %.0f > SMA%d %.0f)", v, ask, C, InpTR_SMA, sma);
      else TR_meldung = "Trend: Kauf fehlgeschlagen " + (string)tradeTR.ResultRetcode();
      Print(TR_meldung);
   }
   else TR_meldung = StringFormat("Trend: %s | Schluss %.0f, SMA%d %.0f", t != 0 ? "LONG offen" : "flat", C, InpTR_SMA, sma);
}

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(InpSlippage); trade.SetTypeFillingBySymbol(_Symbol);
   tradeTR.SetExpertMagicNumber(InpTR_Magic); tradeTR.SetDeviationInPoints(InpSlippage); tradeTR.SetTypeFillingBySymbol(_Symbol);
   hedging = AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   if(!hedging) Print("BTC-VM: Netting-Konto - zwei getrennte Positionen nicht moeglich -> nur Teil 2 (ohne Stop) wird gehandelt.");
   PrintFormat("BTC-VM Symbol %s: Kontraktgroesse %.4g | Mindest-Lot %.2f | Schritt %.2f | Tick-Groesse %g | Tick-Wert %g | Konto %.0f %s",
               _Symbol, SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP),
               SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), AccountInfoDouble(ACCOUNT_EQUITY), AccountInfoString(ACCOUNT_CURRENCY));
   if(HHMM(InpEinstieg) <= HHMM(InpSignalVon) || HHMM(InpAusstieg) <= HHMM(InpEinstieg)) return INIT_PARAMETERS_INCORRECT;
   PrintFormat("BTC US-Vormittag gestartet: %s | Signal %04d-%04d NY, Ausstieg %04d | Teil 1 k%.1f Stop %.1f ATR %s | Teil 2 k%.1f ohne Stop %s | Risiko %.2f %%",
               _Symbol, InpSignalVon, InpEinstieg, InpAusstieg, InpK1, InpStop1ATR, InpTeil1 ? "an" : "aus", InpK2, InpTeil2 ? "an" : "aus", InpRisikoProzent);
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   TR_Tick();                                                              // Teil TREND (eigene Magic, Standard aus)
   datetime jetzt = TimeCurrent(), ny = NY(jetzt);
   int tagHeute = TagId(jetzt), ts = TsMin(MinTag(ny));
   // 1) Ausstieg 16:00 NY (und Sicherheitsnetz: Positionen vom Vortag sofort schliessen)
   ulong tks[]; int n = MeinePositionen(tks);
   for(int i = 0; i < n; i++)
   {
      if(!PositionSelectByTicket(tks[i])) continue;
      int posTag = TagId((datetime)PositionGetInteger(POSITION_TIME));
      bool lang20 = InpLong20 && (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY && StringFind(PositionGetString(POSITION_COMMENT), "Teil1") >= 0;
      if(lang20)                                                          // r855: Long Teil 1 bis 20:00 NY (ueber den 18:00-Tageswechsel)
      {
         if(posTag != tagHeute && !(tagHeute == posTag + 1 && ts < TsMin(HHMM(InpLongAus))))
         { if(trade.PositionClose(tks[i])) meldung = "Ausstieg 20:00 (Long Teil 1)"; else Print("BTC-VM: Schliessen fehlgeschlagen - ", trade.ResultRetcodeDescription()); }
         continue;
      }
      if(posTag != tagHeute || ts >= TsMin(HHMM(InpAusstieg)))
      { if(trade.PositionClose(tks[i])) meldung = posTag != tagHeute ? "Sitzungswechsel - geschlossen" : "Ausstieg 16:00"; else Print("BTC-VM: Schliessen fehlgeschlagen - ", trade.ResultRetcodeDescription()); }
   }
   // 2) Entscheidung einmal je Handelstag im Fenster 11:00 bis 11:00 + InpFenster
   int tsE = TsMin(HHMM(InpEinstieg));
   if(entschiedenTag != tagHeute && ts >= tsE && ts < tsE + InpFenster && MeinePositionen(tks) == 0)
   { entschiedenTag = tagHeute; Entscheiden(jetzt, tagHeute); }
   Comment(StringFormat("BTC US-Vormittag %s | NY %s | ATR20 %.0f | Bewegung %+.0f | Schwelle %.0f (T1 > %.0f, T2 > %.0f)\n%s",
           _Symbol, TimeToString(ny, TIME_DATE | TIME_MINUTES), lATR, lBew, lSchw, InpK1 * lSchw, InpK2 * lSchw, meldung) + (InpTR_An ? "\n" + TR_meldung : ""));
}
//+------------------------------------------------------------------+
