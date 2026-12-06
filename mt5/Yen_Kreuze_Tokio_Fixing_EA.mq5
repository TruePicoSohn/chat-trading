//+------------------------------------------------------------------+
//| Yen_Kreuze_Tokio_Fixing_EA.mq5                                   |
//| EIN EA fuer EURJPY + CHFJPY + CADJPY gleichzeitig (ein Chart).   |
//| Regel (vorab r833_vorab.json, getestet r833, HistData 2013-2026):|
//|  Am letzten Handelstag des Monats zum Tokio-Fixing               |
//|  (09:55 Tokio = 00:55 UTC) jedes Paar VERKAUFEN, 2 Std. halten   |
//|  (Ausstieg 02:55 UTC). Not-Stop 0,70 % vom Kurs. Wie USDJPY-EA.  |
//|                                                                  |
//|  Backtest netto (Kosten 1,5 / 2,5 / 2,0 Pips je Runde):          |
//|   EURJPY Lernen 2013-19 PF 1,38 | Pruefen 2020-26 PF 3,99        |
//|   CHFJPY Lernen 2013-19 PF 1,56 | Pruefen 2020-26 PF 4,01        |
//|   CADJPY Lernen 2013-19 PF 1,37 | Pruefen 2020-26 PF 1,62        |
//|  ACHTUNG: Korrelation mit dem USDJPY-Bot 0,77-0,82 = derselbe    |
//|  Yen-Fluss. Deshalb nur 0,5 % je Paar (r834): mit USDJPY 3 %     |
//|  schlimmster Yen-Tag 2021-26 -3.513 $ je 100K (31.07.2023).      |
//|  1,0 % je Paar verdoppelt im FTMO-Plan die verlorenen Konten.    |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property description "Tokio-Fixing Monatsletzter auf EURJPY/CHFJPY/CADJPY in EINEM EA (r833/r834). Je Paar 0,5 % Risiko bis Not-Stop 0,70 %. Laeuft zusaetzlich zum USDJPY-EA (eigene Magic)."

#include <Trade/Trade.mqh>

input group "Paare (alle gleichzeitig, Chart egal)"
input string InpSymbole       = "EURJPY,CHFJPY,CADJPY"; // Paare, Komma-getrennt (getestet: diese drei)
input string InpSuffix        = "";       // Broker-Endung, z. B. ".r" (leer = wie das Chart-Symbol bzw. ohne)

input group "Regel (getestet r833)"
input int    InpFixUTC        = 55;       // Tokio-Fixing: Minuten nach 00:00 UTC (09:55 Tokio = 00:55 UTC, Japan ohne Sommerzeit)
input int    InpHaltMin       = 120;      // Haltedauer ab dem Fixing in Minuten (getestet: 120 -> Ausstieg 02:55 UTC)
input int    InpFenster       = 10;       // so viele Minuten nach dem Fixing darf noch eingestiegen werden
input string InpOhne          = "";       // keine Trades an diesen Tagen (JJJJ.MM.TT, Komma), z. B. BoJ-Termine

input group "Risiko (je Paar)"
input double InpRisikoProzent = 0.5;      // Risiko in % vom Konto bis zum Not-Stop JE PAAR (r834: 0,5 %; 3 Paare = 1,5 % gesamt)
input double InpStopProzent   = 0.70;     // Not-Stop in % vom Kurs (groesste Gegenbewegung USDJPY 2013-2026: 0,66 %)
input double InpFesteLots     = 0.0;      // > 0: feste Lots je Paar statt Risiko-%
input double InpMaxSpreadPips = 4.0;      // kein Einstieg in ein Paar, wenn sein Spread groesser ist (Pips)

input group "Zeit (Serverzeit -> UTC)"
input int    InpZeitModus     = 1;        // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit (FTMO, Vantage), 2 = fester Offset
input int    InpGMTOffset     = 2;        // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "Sonstiges"
input ulong  InpMagic         = 20261234; // Magic Number (USDJPY-EA hat 20261233)
input int    InpSlippage      = 30;       // Max. Abweichung (Punkte)

CTrade   trade;
string   sym[];                           // aufgeloeste Symbolnamen
long     entschieden[];                   // je Paar: UTC-Tag, an dem schon entschieden wurde
string   meldung[];

//+------------------------------------------------------------------+ Zeit (wie USDJPY-EA)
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

//+------------------------------------------------------------------+ Handelstage (wie USDJPY-EA, nur Monatsletzter)
bool Monatsletzter(datetime utcTag)
{
   MqlDateTime d; TimeToStruct(utcTag, d);
   if(d.day_of_week == 0 || d.day_of_week == 6) return false;
   datetime naechster = utcTag + (d.day_of_week == 5 ? 3 : 1) * 86400;   // naechster Werktag
   MqlDateTime n; TimeToStruct(naechster, n);
   return n.mon != d.mon;
}
bool Handelstag(datetime utcTag)
{
   if(StringLen(InpOhne) > 0 && StringFind(InpOhne, TimeToString(utcTag, TIME_DATE)) >= 0) return false;
   return Monatsletzter(utcTag);
}
datetime NaechsterTermin(long tagU, int miU)
{
   for(int k = 0; k <= 45; k++)
   {
      datetime t = (datetime)((tagU + k) * 86400);
      if(k == 0 && miU >= InpFixUTC + InpFenster) continue;
      if(Handelstag(t)) return t;
   }
   return 0;
}

//+------------------------------------------------------------------+ Positionen / Lots je Symbol
double Pip(string s)
{
   int dg = (int)SymbolInfoInteger(s, SYMBOL_DIGITS); double pt = SymbolInfoDouble(s, SYMBOL_POINT);
   return (dg == 3 || dg == 5) ? pt * 10.0 : pt;
}
int MeinePositionen(string s, ulong &tks[])
{
   ArrayResize(tks, 0);
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == s && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic) { int k = ArraySize(tks); ArrayResize(tks, k + 1); tks[k] = t; }
   }
   return ArraySize(tks);
}
bool BereitsGehandelt(string s, datetime utcTag)
{
   datetime von = utcTag + ServerOffset(TimeCurrent()) * 3600 - 3600;    // Tagesbeginn in Serverzeit (1 Std. Reserve)
   if(!HistorySelect(von, TimeCurrent() + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong t = HistoryDealGetTicket(i);
      if(t == 0) continue;
      if(HistoryDealGetString(t, DEAL_SYMBOL) == s && (ulong)HistoryDealGetInteger(t, DEAL_MAGIC) == InpMagic &&
         HistoryDealGetInteger(t, DEAL_ENTRY) == DEAL_ENTRY_IN && UTC((datetime)HistoryDealGetInteger(t, DEAL_TIME)) >= utcTag) return true;
   }
   return false;
}
double JeLot(string s, double preis, double stopAbst)                 // Verlust von 1 Lot (Short) bis zum Stop in Kontowaehrung
{
   double v = 0;
   if(OrderCalcProfit(ORDER_TYPE_SELL, s, 1.0, preis, preis + stopAbst, v) && MathAbs(v) > 0) return MathAbs(v);
   double tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE_LOSS), tsz = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0) tv = SymbolInfoDouble(s, SYMBOL_TRADE_TICK_VALUE);
   return (tv > 0 && tsz > 0) ? stopAbst / tsz * tv : 0;               // Ersatz, falls OrderCalcProfit nichts liefert
}
double Norm(string s, double v)
{
   double step = SymbolInfoDouble(s, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(s, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(s, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   v = MathFloor(v / step + 1e-9) * step;
   if(v < mn) return 0;
   return NormalizeDouble(MathMin(v, mx), 2);
}

//+------------------------------------------------------------------+ Handel
void Einsteigen(int k, datetime u)
{
   string s = sym[k];
   double bid = SymbolInfoDouble(s, SYMBOL_BID), ask = SymbolInfoDouble(s, SYMBOL_ASK);
   if(bid <= 0 || ask <= 0) { meldung[k] = "keine Kurse - kein Trade"; Print(s, " Fix: ", meldung[k]); return; }
   double spr = (ask - bid) / Pip(s);
   if(spr > InpMaxSpreadPips) { meldung[k] = StringFormat("Spread %.1f Pips zu gross - kein Trade", spr); Print(s, " Fix: ", meldung[k]); return; }
   double stopAbst = bid * InpStopProzent / 100.0, eq = AccountInfoDouble(ACCOUNT_EQUITY), jeLot = JeLot(s, bid, stopAbst);
   double v = InpFesteLots > 0 ? Norm(s, InpFesteLots) : (jeLot > 0 ? Norm(s, eq * InpRisikoProzent / 100.0 / jeLot) : 0);
   string lotInfo = StringFormat("Konto %.0f | Risiko %.2f %% = %.0f | Verlust je 1 Lot bis Stop %.0f | Lots %.2f", eq, InpRisikoProzent, eq * InpRisikoProzent / 100.0, jeLot, v);
   if(v <= 0) { meldung[k] = "0 Lots (" + lotInfo + ")"; Print(s, " Fix: ", meldung[k]); return; }
   int dg = (int)SymbolInfoInteger(s, SYMBOL_DIGITS);
   int ausMin = InpFixUTC + InpHaltMin;
   trade.SetTypeFillingBySymbol(s);
   if(trade.Sell(v, s, 0.0, NormalizeDouble(bid + stopAbst, dg), 0.0, s + "-Fix short"))
   {
      ulong tks[]; int n = MeinePositionen(s, tks);                     // Stop vom echten Einstieg aus (wie im Test)
      for(int i = 0; i < n; i++)
         if(PositionSelectByTicket(tks[i]))
         {
            double sl2 = NormalizeDouble(PositionGetDouble(POSITION_PRICE_OPEN) + stopAbst, dg);
            if(MathAbs(sl2 - PositionGetDouble(POSITION_SL)) >= SymbolInfoDouble(s, SYMBOL_POINT) / 2) trade.PositionModify(tks[i], sl2, 0.0);
         }
      meldung[k] = StringFormat("%s SHORT %.2f Lot @ %.3f | Ausstieg %02d:%02d UTC", TimeToString(u, TIME_DATE), v, bid, ausMin / 60, ausMin % 60);
   }
   else meldung[k] = "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription();
   Print(s, " Fix: ", meldung[k], " | ", lotInfo);
}

void Logik()
{
   datetime jetzt = TimeCurrent(), u = UTC(jetzt);
   long tagU = (long)u / 86400; int miU = (int)(((long)u % 86400) / 60);
   string txt = "";
   for(int k = 0; k < ArraySize(sym); k++)
   {
      string s = sym[k];
      // 1) Ausstieg: Fixing + Haltedauer am Tag des Einstiegs (auch Sicherheitsnetz fuer aeltere Positionen)
      ulong tks[]; int n = MeinePositionen(s, tks);
      for(int i = 0; i < n; i++)
      {
         if(!PositionSelectByTicket(tks[i])) continue;
         long tagOffen = (long)UTC((datetime)PositionGetInteger(POSITION_TIME)) / 86400;
         if(u >= (datetime)(tagOffen * 86400 + (long)(InpFixUTC + InpHaltMin) * 60))
         {
            if(trade.PositionClose(tks[i])) { meldung[k] = StringFormat("Ausstieg %s UTC", TimeToString(u, TIME_DATE | TIME_MINUTES)); Print(s, " Fix: ", meldung[k]); }
            else Print(s, " Fix: Schliessen fehlgeschlagen - ", trade.ResultRetcodeDescription());
         }
      }
      // 2) Einstieg einmal je Tag und Paar im Fenster 00:55 bis 00:55 + InpFenster UTC
      if(entschieden[k] != tagU && miU >= InpFixUTC && miU < InpFixUTC + InpFenster)
      {
         entschieden[k] = tagU;
         datetime tag0 = (datetime)(tagU * 86400);
         if(!Handelstag(tag0)) meldung[k] = TimeToString(tag0, TIME_DATE) + ": nicht Monatsletzter";
         else if(MeinePositionen(s, tks) > 0 || BereitsGehandelt(s, tag0)) meldung[k] = "heute schon gehandelt";
         else Einsteigen(k, u);
      }
      txt += StringFormat("\n%-8s %s", s, meldung[k]);
   }
   datetime nt = NaechsterTermin(tagU, miU);
   Comment(StringFormat("Yen-Kreuze Tokio-Fixing EA (nur Monatsletzter)\nServerzeit = UTC %+d Std. | jetzt %s UTC\nNaechster Termin: %s 00:%02d UTC (Tokio 09:%02d), Ausstieg nach %d Min\nRisiko je Paar %.2f %% bis Not-Stop %.2f %%%s%s",
                        ServerOffset(jetzt), TimeToString(u, TIME_DATE | TIME_MINUTES), nt > 0 ? TimeToString(nt, TIME_DATE) : "-", InpFixUTC, InpFixUTC, InpHaltMin,
                        InpRisikoProzent, InpStopProzent, InpFesteLots > 0 ? StringFormat(" (feste Lots %.2f)", InpFesteLots) : "", txt));
}

int OnInit()
{
   if(InpFixUTC < 0 || InpHaltMin <= 0 || InpFixUTC + InpHaltMin >= 1440 || InpFenster <= 0 || InpStopProzent <= 0 || InpRisikoProzent < 0) return INIT_PARAMETERS_INCORRECT;
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(InpSlippage);
   string chartEnd = StringLen(_Symbol) > 6 ? StringSubstr(_Symbol, 6) : "";   // z. B. "EURJPY.r" -> ".r"
   string teile[]; int m = StringSplit(InpSymbole, ',', teile);
   ArrayResize(sym, 0);
   for(int i = 0; i < m; i++)
   {
      string b = teile[i]; StringTrimLeft(b); StringTrimRight(b);
      if(StringLen(b) == 0) continue;
      string kand[3], gef = ""; kand[0] = b + InpSuffix; kand[1] = b + chartEnd; kand[2] = b;
      for(int j = 0; j < 3 && gef == ""; j++) if(SymbolSelect(kand[j], true)) gef = kand[j];
      if(gef == "") { PrintFormat("Yen-Fix: Symbol %s beim Broker nicht gefunden (Endung pruefen: InpSuffix) - ausgelassen", b); continue; }
      if(StringFind(gef, "JPY") < 0) PrintFormat("Yen-Fix: WARNUNG - %s ist kein Yen-Paar, nicht getestet.", gef);
      int k = ArraySize(sym); ArrayResize(sym, k + 1); sym[k] = gef;
      PrintFormat("Yen-Fix %s: Kontraktgroesse %.4g | Mindest-Lot %.2f | Schritt %.2f | Digits %d", gef, SymbolInfoDouble(gef, SYMBOL_TRADE_CONTRACT_SIZE),
                  SymbolInfoDouble(gef, SYMBOL_VOLUME_MIN), SymbolInfoDouble(gef, SYMBOL_VOLUME_STEP), (int)SymbolInfoInteger(gef, SYMBOL_DIGITS));
   }
   if(ArraySize(sym) == 0) { Print("Yen-Fix: kein handelbares Symbol - Abbruch"); return INIT_FAILED; }
   ArrayResize(entschieden, ArraySize(sym)); ArrayInitialize(entschieden, -1);
   ArrayResize(meldung, ArraySize(sym));
   for(int k = 0; k < ArraySize(meldung); k++) meldung[k] = "gestartet";
   PrintFormat("Yen-Kreuze Tokio-Fixing gestartet: %d Paare | Short ab 00:%02d UTC fuer %d Min am Monatsletzten | Risiko je Paar %.2f %% bis Not-Stop %.2f %% | Konto %.0f %s | Server -> UTC %+d Std.",
               ArraySize(sym), InpFixUTC, InpHaltMin, InpRisikoProzent, InpStopProzent, AccountInfoDouble(ACCOUNT_EQUITY), AccountInfoString(ACCOUNT_CURRENCY), ServerOffset(TimeCurrent()));
   EventSetTimer(20);                                                    // auch ohne Ticks puenktlich pruefen (alle Paare)
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTick()  { Logik(); }
void OnTimer() { Logik(); }
//+------------------------------------------------------------------+
