//+------------------------------------------------------------------+
//|  Gold_Nacht_GNF_EA.mq5   -  Gold-Nacht-Fortsetzung (GNF), XAUUSD  |
//|  Regel (Backtest r649-r660, Gold-Ticks 03/2009-11/2026):          |
//|   - Nachtbewegung = Schluss der M1-Kerze 08:19 NY minus Eroeffnung |
//|     der ersten M1-Kerze ab 20:00 NY (Vorabend)                    |
//|   - ist sie groesser als 0,75 x ATR20 -> um 08:20 NY Einstieg in   |
//|     diese Richtung (Market), Stop 0,5 x ATR20 vom Einstieg,        |
//|     KEIN Ziel, Ausstieg spaetestens 16:25 NY, max. 1 Trade je Tag  |
//|   - ATR20 = Wilder-ATR(20) der Gold-Handelstage 18:00-16:55 NY     |
//|     (aus M5-Kerzen, nur fertige Tage vor heute)                   |
//|   - nie ueber Nacht: Position vom Vortag wird sofort geschlossen   |
//|  Deutsche Zeit meist: Einstieg 14:20, Ausstieg 22:25.             |
//|  Chart: XAUUSD, beliebiger Zeitrahmen (der EA liest M1 und M5).    |
//|  MT5: Extras -> Optionen -> Charts -> Max. Balken >= 100000.       |
//|  v1.10 (27.11.2026, korrigierte Zeiten r661-r663): Schwelle 0,75.  |
//|  2009-2026 je 0,10 Lot: ~15 Trades/Jahr, PF 2,07, alle 5 Zeitbloecke|
//|  positiv, groesster Rueckgang 1.098 $; Vantage-Test 2024-26: PF 2,68.|
//|  Monte-Carlo 12 Mon. (heute): Median +1.400 $, 95-%-Rueckg. ~2.500 $.|
//|  Regel wurde                                                       |
//|  rueckblickend gefunden -> zuerst 4-6 Wochen DEMO.                 |
//|  Strategietester: "Jeder Tick basierend auf echten Ticks" oder     |
//|  "1 Minute OHLC"; Testbeginn mind. 8 Monate nach Datenbeginn.     |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.10"
#property strict

#include <Trade/Trade.mqh>

input group "Regel (getestet)"
input double  InpSchwelle   = 0.75;    // Mindest-Nachtbewegung (x ATR20) - v1.10: 0,75 statt 0,5 (r662/r663)
input double  InpStopATR    = 0.5;     // Stop (x ATR20) vom Einstieg
input int     InpATRTage    = 20;      // ATR-Laenge (Handelstage, Wilder)
input int     InpMinTage    = 20;      // mind. fertige Handelstage vor dem ersten Trade

input group "Zeiten (New York, HHMM)"
input int     InpNacht      = 2000;    // Nachtbeginn (Vorabend)
input int     InpEinstieg   = 820;     // Einstieg
input int     InpAusstieg   = 1625;    // Zeitausstieg (spaetestens)
input int     InpTagEnde    = 1655;    // Handelstag-Ende fuer die ATR
input int     InpFenster    = 5;       // Minuten nach 08:20, in denen noch eingestiegen werden darf

input group "Positionsgroesse"
input int     InpLotModus   = 0;       // 0 = feste Lots, 1 = Risiko in % vom Konto
input double  InpLots       = 0.10;    // Feste Lots (XAUUSD 1 Lot = 100 oz: 0,10 = 10 oz = 1 MGC)
input double  InpRisiko     = 1.0;     // Risiko je Trade in % (nur Modus 1)

input group "Filter"
input double  InpMaxSpread  = 1.50;    // Max. Spread ($) um 08:20, sonst kein Trade
input string  InpFeiertage  = "2026-11-26,2026-11-27,2026-12-24,2026-12-25,2027-01-01,2027-01-18,2027-02-15,2027-03-26,2027-05-31,2027-06-18,2027-07-05,2027-09-06,2027-11-25,2027-11-26,2027-12-24"; // Kein Handel an (JJJJ-MM-TT)

input group "Zeit (Serverzeit -> UTC)"
input int     InpZeitModus  = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int     InpGMTOffset  = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "Sonstiges"
input ulong   InpMagic      = 20261127; // Magic Number
input int     InpSlippage   = 50;       // Max. Abweichung (Punkte)

//+------------------------------------------------------------------+
CTrade   trade;
string   meldung = "gestartet";
int      entschiedenTag = -1;
double   letzteATR = 0, letzteNacht = 0;
int      letzteTage = 0;

//+------------------------------------------------------------------+ Zeit
datetime NterSonntag(int jahr, int monat, int n)
{
   MqlDateTime s; s.year = jahr; s.mon = monat; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   datetime t = StructToTime(s);
   MqlDateTime d; TimeToStruct(t, d);
   s.day = 1 + (7 - d.day_of_week) % 7 + 7 * (n - 1);
   return StructToTime(s);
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
int TsMin(int m)              { return ((m - 1080) % 1440 + 1440) % 1440; }                     // Minuten seit 18:00 NY
int TagId(datetime server)    { return (int)(((long)NY(server) + 6 * 3600) / 86400); }          // Handelstag: Sitzung ab 18:00 gehoert zum Folgetag

string TagText(int tagId)
{
   string s = TimeToString((datetime)((long)tagId * 86400), TIME_DATE);                            // JJJJ.MM.TT
   StringReplace(s, ".", "-");
   return s;
}

//+------------------------------------------------------------------+ Positionen
bool MeinePosition(ulong &ticket)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic) { ticket = tk; return true; }
   }
   return false;
}
void Schliessen(ulong tk, string grund)
{
   if(trade.PositionClose(tk)) { meldung = "geschlossen: " + grund; Print("GNF ", meldung); }
   else Print("GNF Schliessen fehlgeschlagen (", grund, "): ", trade.ResultRetcodeDescription(), " - BITTE PRUEFEN!");
}
bool HeuteSchonGehandelt(int tagHeute)                      // Schutz nach Neustart: heute schon ein GNF-Einstieg?
{
   datetime jetzt = TimeCurrent();
   if(!HistorySelect(jetzt - 2 * 86400, jetzt + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong d = HistoryDealGetTicket(i);
      if(d == 0) continue;
      if(HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol || (ulong)HistoryDealGetInteger(d, DEAL_MAGIC) != InpMagic) continue;
      if(HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN) continue;
      if(TagId((datetime)HistoryDealGetInteger(d, DEAL_TIME)) == tagHeute) return true;
   }
   return false;
}

//+------------------------------------------------------------------+ ATR20 der Handelstage (M5, 18:00-16:55 NY)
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
   int n = CopyRates(_Symbol, PERIOD_M5, jetzt - 230 * 86400, jetzt, r);
   atr = 0; nTage = 0;
   if(n <= 0) { Print("GNF: keine M5-Kerzen (", GetLastError(), ")"); return false; }
   int tsEnde = TsMin(HHMM(InpTagEnde)), akt = -1;
   bool da = false, komplett = false, vCDa = false;
   double h = 0, l = 0, c = 0, vC = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time);
      int td = (int)(((long)ny + 6 * 3600) / 86400);
      if(td >= tagHeute) break;
      if(td != akt) { TagAbschliessen(da, komplett, h, l, c, vC, vCDa, atr, nTage); akt = td; da = false; komplett = false; }
      if(TsMin(MinTag(ny)) < tsEnde)
      {
         if(!da) { h = r[i].high; l = r[i].low; da = true; }
         else    { h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); }
         c = r[i].close;
      }
      else if(da) komplett = true;                          // Kerze ab 16:55 vorhanden -> Tag zaehlt
   }
   TagAbschliessen(da, komplett, h, l, c, vC, vCDa, atr, nTage);
   return nTage > 0;
}

//+------------------------------------------------------------------+ Nachtbewegung (M1)
bool NachtBewegung(datetime jetzt, int tagHeute, double &o20, double &c819)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, jetzt - 18 * 3600, jetzt, r);
   bool hatO = false, hatC = false;
   int tsN = TsMin(HHMM(InpNacht)), tsE = TsMin(HHMM(InpEinstieg)), mSig = HHMM(InpEinstieg) - 1;
   for(int i = 0; i < n; i++)
   {
      if(r[i].time + 60 > jetzt) continue;                  // laufende Kerze nicht verwenden
      datetime ny = NY(r[i].time);
      if((int)(((long)ny + 6 * 3600) / 86400) != tagHeute) continue;
      int m = MinTag(ny), ts = TsMin(m);
      if(!hatO && ts >= tsN && ts < tsE) { o20 = r[i].open; hatO = true; }
      if(m == mSig) { c819 = r[i].close; hatC = true; }
   }
   return hatO && hatC;
}

//+------------------------------------------------------------------+ Lots
double Lots(bool kauf, double preis, double sl)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   double lots;
   if(InpLotModus == 0) lots = MathFloor(InpLots / step + 1e-9) * step;
   else
   {
      double jeLot = 0;
      if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, jeLot) || MathAbs(jeLot) <= 0)
      { Print("GNF: OrderCalcProfit fehlgeschlagen - kein Trade"); return 0; }
      lots = MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * InpRisiko / 100.0 / MathAbs(jeLot) / step) * step;
      if(lots < mn) { Print("GNF: Risiko-Lots ", DoubleToString(lots, 2), " unter Minimum ", DoubleToString(mn, 2), " - Konto zu klein, kein Trade"); return 0; }
   }
   lots = MathMin(MathMax(lots, mn), mx);
   return NormalizeDouble(lots, 2);
}

//+------------------------------------------------------------------+ Entscheidung 08:20
void Entscheiden(datetime jetzt, int tagHeute)
{
   ulong tk;
   MqlDateTime d; TimeToStruct((datetime)((long)tagHeute * 86400), d);
   if(d.day_of_week == 0 || d.day_of_week == 6) { meldung = "Wochenende"; return; }
   if(StringFind(InpFeiertage, TagText(tagHeute)) >= 0) { meldung = TagText(tagHeute) + ": Feiertag - kein Trade"; Print("GNF ", meldung); return; }
   if(MeinePosition(tk) || HeuteSchonGehandelt(tagHeute)) { meldung = "heute schon gehandelt / Position offen"; return; }
   double atr; int nTage;
   if(!BerechneATR(jetzt, tagHeute, atr, nTage) || nTage < InpMinTage || atr <= 0)
   { meldung = StringFormat("zu wenig Verlauf (%d fertige Tage, noetig %d) - Max. Balken im Chart erhoehen", nTage, InpMinTage); Print("GNF ", meldung); return; }
   double o20, c819;
   if(!NachtBewegung(jetzt, tagHeute, o20, c819)) { meldung = "Kerze 20:00 oder 08:19 fehlt - kein Trade"; Print("GNF ", meldung); return; }
   double r = c819 - o20, schwelle = InpSchwelle * atr, stopAbst = InpStopATR * atr;
   letzteATR = atr; letzteNacht = r; letzteTage = nTage;
   if(MathAbs(r) <= schwelle)
   { meldung = StringFormat("%s: kein Trade - Nacht %+.2f nicht groesser als %.2f (ATR %.2f)", TagText(tagHeute), r, schwelle, atr); Print("GNF ", meldung); return; }
   int sig = r > 0 ? 1 : -1; bool kauf = sig > 0;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask - bid > InpMaxSpread) { meldung = StringFormat("Spread %.2f > %.2f - kein Trade", ask - bid, InpMaxSpread); Print("GNF ", meldung); return; }
   double preis = kauf ? ask : bid;
   double sl = NormalizeDouble(preis - sig * stopAbst, _Digits);
   double lots = Lots(kauf, preis, sl);
   if(lots <= 0) { meldung = "Lot-Berechnung: kein Trade"; return; }
   bool ok = kauf ? trade.Buy(lots, _Symbol, 0.0, sl, 0.0, "GNF") : trade.Sell(lots, _Symbol, 0.0, sl, 0.0, "GNF");
   if(!ok) { meldung = "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription(); Print("GNF ", meldung); return; }
   if(MeinePosition(tk) && PositionSelectByTicket(tk))                         // Stop vom echten Einstieg (wie im Backtest)
   {
      double ein = PositionGetDouble(POSITION_PRICE_OPEN), sl2 = NormalizeDouble(ein - sig * stopAbst, _Digits);
      if(MathAbs(sl2 - PositionGetDouble(POSITION_SL)) >= _Point / 2 && trade.PositionModify(tk, sl2, 0.0)) sl = sl2;
      preis = ein;
   }
   meldung = StringFormat("%s: EINSTIEG %s %.2f Lot @ %.2f, Stop %.2f | Nacht %+.2f > %.2f (ATR %.2f)", TagText(tagHeute), kauf ? "LONG" : "SHORT", lots, preis, sl, r, schwelle, atr);
   Print("GNF ", meldung);
}

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   if(InpSchwelle <= 0 || InpStopATR <= 0 || InpATRTage < 2 || InpLots <= 0 || InpRisiko <= 0 || InpRisiko > 5)
   { Print("GNF: Eingaben unplausibel"); return INIT_PARAMETERS_INCORRECT; }
   PrintFormat("GNF gestartet: %s, %s, Einstieg %04d NY, Ausstieg %04d NY, Zeitmodus %d", _Symbol,
               InpLotModus == 0 ? StringFormat("%.2f Lot fest", InpLots) : StringFormat("%.1f %% Risiko", InpRisiko), InpEinstieg, InpAusstieg, InpZeitModus);
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   datetime jetzt = TimeCurrent();
   datetime ny = NY(jetzt);
   int tagHeute = TagId(jetzt), ts = TsMin(MinTag(ny));
   ulong tk;
   // 1) nie ueber 16:25 hinaus und nie in die naechste Sitzung halten
   if(MeinePosition(tk) && PositionSelectByTicket(tk))
   {
      int posTag = TagId((datetime)PositionGetInteger(POSITION_TIME));
      if(posTag != tagHeute) Schliessen(tk, "Sitzungswechsel");
      else if(ts >= TsMin(HHMM(InpAusstieg))) Schliessen(tk, "Zeitausstieg 16:25");
   }
   // 2) einmal je Handelstag im Fenster 08:20 bis 08:20 + InpFenster entscheiden
   int tsE = TsMin(HHMM(InpEinstieg));
   if(entschiedenTag != tagHeute && ts >= tsE && ts < tsE + InpFenster)
   {
      entschiedenTag = tagHeute;
      Entscheiden(jetzt, tagHeute);
   }
   Comment(StringFormat("Gold-Nacht-Fortsetzung (GNF)   NY %s   Handelstag %s\nATR20 %.2f (%d Tage)  Schwelle %.2f  letzte Nacht %+.2f\n%s",
           TimeToString(ny, TIME_DATE | TIME_MINUTES), TagText(tagHeute), letzteATR, letzteTage, InpSchwelle * letzteATR, letzteNacht, meldung));
}
//+------------------------------------------------------------------+
