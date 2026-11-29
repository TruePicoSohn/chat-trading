//+------------------------------------------------------------------+
//| USDJPY_Tokio_Fixing_EA.mq5                                       |
//| Regel (getestet in r762, HistData-Ticks 2013-2026):              |
//|  Am letzten Handelstag des Monats zum Tokio-Fixing               |
//|  (09:55 Tokio = 00:55 UTC) USDJPY VERKAUFEN, 2 Stunden halten    |
//|  (Ausstieg 02:55 UTC). Not-Stop 0,70 % vom Kurs.                 |
//|                                                                  |
//|  Hintergrund (Gotobi): japanische Firmen kaufen zum Fixing       |
//|  Dollar; danach faellt USDJPY im Schnitt wieder.                 |
//|                                                                  |
//|  Backtest (1,0 Pip Kosten je Runde, Monatsletzter, 120 Min):     |
//|   Lernen 2013-19: 84 Trades, PF 1,87, +0,027 % je Trade          |
//|   Pruefen 2020-10/26: 82 Trades, PF 3,03, +0,060 % je Trade      |
//|   (p 0,001 gegen zufaellige Uhrzeiten, 7 von 7 Jahren > 1)       |
//|   Schlimmster Trade -0,55 % (31.07.2023), groesste Gegenbewegung |
//|   im Fenster 0,66 % -> Not-Stop 0,70 % wurde nie erreicht.       |
//|  Nur EINE Datenquelle (HistData) und klein (12 Trades/Jahr):     |
//|  erst auf Demo/Papier laufen lassen.                             |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property description "USDJPY FTMO-Max-Plan (r768): nur Monatsletzter (1 Trade im Monat, hoechster PF), Risiko 3 % (r769) bis Not-Stop 0,70 %. Laeuft zusammen mit Index 1,25 % / Gold 0,625 % je Teil / BTC 0,625 %."

#include <Trade/Trade.mqh>

input group "Regel (getestet r762)"
input int    InpFixUTC        = 55;       // Tokio-Fixing: Minuten nach 00:00 UTC (09:55 Tokio = 00:55 UTC, Japan ohne Sommerzeit)
input int    InpHaltMin       = 120;      // Haltedauer ab dem Fixing in Minuten (getestet: 120 -> Ausstieg 02:55 UTC)
input int    InpFenster       = 10;       // so viele Minuten nach dem Fixing darf noch eingestiegen werden
input int    InpTage          = 0;        // 0 = nur Monatsletzter (getestet, vorab gewaehlt), 1 = Gotobi-Tage + Monatsletzter (Nachbar, ~76 Trades/Jahr)
input string InpOhne          = "";       // keine Trades an diesen Tagen (JJJJ.MM.TT, Komma), z. B. BoJ-Termine

input group "Risiko"
input double InpRisikoProzent = 3.0;      // Risiko in % vom Konto bis zum Not-Stop
input double InpStopProzent   = 0.70;     // Not-Stop in % vom Kurs (groesste Gegenbewegung 2013-2026: 0,66 %)
input double InpFesteLots     = 0.0;      // > 0: feste Lots statt Risiko-%
input double InpMaxSpreadPips = 3.0;      // kein Einstieg, wenn der Spread groesser ist (Pips)

input group "Zeit (Serverzeit -> UTC)"
input int    InpZeitModus     = 1;        // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit (FTMO, Vantage), 2 = fester Offset
input int    InpGMTOffset     = 2;        // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "Sonstiges"
input ulong  InpMagic         = 20261233; // Magic Number
input int    InpSlippage      = 30;       // Max. Abweichung (Punkte)

CTrade   trade;
long     entschiedenTag = -1;
string   meldung = "gestartet";
string   lotInfo = "";

//+------------------------------------------------------------------+ Zeit (wie die anderen EAs)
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

//+------------------------------------------------------------------+ Handelstage
bool Monatsletzter(datetime utcTag)
{
   MqlDateTime d; TimeToStruct(utcTag, d);
   if(d.day_of_week == 0 || d.day_of_week == 6) return false;
   datetime naechster = utcTag + (d.day_of_week == 5 ? 3 : 1) * 86400;   // naechster Werktag
   MqlDateTime n; TimeToStruct(naechster, n);
   return n.mon != d.mon;
}
bool GotobiZahl(int tag) { return tag == 5 || tag == 10 || tag == 15 || tag == 20 || tag == 25 || tag == 30; }
bool Gotobi(datetime utcTag)
{
   MqlDateTime d; TimeToStruct(utcTag, d);
   if(d.day_of_week == 0 || d.day_of_week == 6) return false;
   if(GotobiZahl(d.day)) return true;
   if(d.day_of_week == 5)                                                // faellt der Gotobi-Tag aufs Wochenende -> Freitag davor
   {
      MqlDateTime a, b; TimeToStruct(utcTag + 86400, a); TimeToStruct(utcTag + 2 * 86400, b);
      if(GotobiZahl(a.day) || GotobiZahl(b.day)) return true;
   }
   return Monatsletzter(utcTag);
}
bool Ausgeschlossen(datetime utcTag)
{
   if(StringLen(InpOhne) == 0) return false;
   return StringFind(InpOhne, TimeToString(utcTag, TIME_DATE)) >= 0;     // Format JJJJ.MM.TT
}
bool Handelstag(datetime utcTag)
{
   if(Ausgeschlossen(utcTag)) return false;
   return InpTage == 1 ? Gotobi(utcTag) : Monatsletzter(utcTag);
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

//+------------------------------------------------------------------+ Positionen / Lots
double Pip() { return (_Digits == 3 || _Digits == 5) ? _Point * 10.0 : _Point; }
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
bool BereitsGehandelt(datetime utcTag)
{
   datetime von = utcTag + ServerOffset(TimeCurrent()) * 3600 - 3600;    // Tagesbeginn in Serverzeit (1 Std. Reserve)
   if(!HistorySelect(von, TimeCurrent() + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong t = HistoryDealGetTicket(i);
      if(t == 0) continue;
      if(HistoryDealGetString(t, DEAL_SYMBOL) == _Symbol && (ulong)HistoryDealGetInteger(t, DEAL_MAGIC) == InpMagic &&
         HistoryDealGetInteger(t, DEAL_ENTRY) == DEAL_ENTRY_IN && UTC((datetime)HistoryDealGetInteger(t, DEAL_TIME)) >= utcTag) return true;
   }
   return false;
}
double JeLot(double preis, double stopAbst)                           // Verlust von 1 Lot (Short) bis zum Stop in Kontowaehrung
{
   double sl = preis + stopAbst, v = 0;
   if(OrderCalcProfit(ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, v) && MathAbs(v) > 0) return MathAbs(v);
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), tsz = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0) tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   return (tv > 0 && tsz > 0) ? stopAbst / tsz * tv : 0;               // Ersatz, falls OrderCalcProfit nichts liefert
}
double Norm(double v)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   v = MathFloor(v / step + 1e-9) * step;
   if(v < mn) return 0;
   return NormalizeDouble(MathMin(v, mx), 2);
}
double LotsRisiko(double preis, double stopAbst)
{
   double jeLot = JeLot(preis, stopAbst), eq = AccountInfoDouble(ACCOUNT_EQUITY);
   lotInfo = StringFormat("Konto %.0f %s | Risiko %.2f %% = %.0f | Not-Stop %.3f (%.2f %%) | Verlust je 1 Lot bis Stop %.0f",
                          eq, AccountInfoString(ACCOUNT_CURRENCY), InpRisikoProzent, eq * InpRisikoProzent / 100.0, stopAbst, InpStopProzent, jeLot);
   if(jeLot <= 0 || eq <= 0) { lotInfo += " | Verlust je Lot nicht berechenbar"; return 0; }
   return eq * InpRisikoProzent / 100.0 / jeLot;
}

//+------------------------------------------------------------------+ Handel
void Einsteigen(datetime u)
{
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(bid <= 0 || ask <= 0) { meldung = "keine Kurse - kein Trade"; Print("USDJPY-Fix: ", meldung); return; }
   double spr = (ask - bid) / Pip();
   if(spr > InpMaxSpreadPips) { meldung = StringFormat("Spread %.1f Pips zu gross - kein Trade", spr); Print("USDJPY-Fix: ", meldung); return; }
   double stopAbst = bid * InpStopProzent / 100.0;
   double v = InpFesteLots > 0 ? Norm(InpFesteLots) : Norm(LotsRisiko(bid, stopAbst));
   if(InpFesteLots > 0) lotInfo = StringFormat("feste Lots %.2f | Verlust bis Not-Stop ca. %.0f %s", v, JeLot(bid, stopAbst) * v, AccountInfoString(ACCOUNT_CURRENCY));
   if(v <= 0) { meldung = "0 Lots - siehe Lots-Zeile im Journal"; Print("USDJPY-Fix: ", meldung); Print("USDJPY-Fix Lots: ", lotInfo); return; }
   double sl = NormalizeDouble(bid + stopAbst, _Digits);
   int ausMin = InpFixUTC + InpHaltMin;
   if(trade.Sell(v, _Symbol, 0.0, sl, 0.0, "USDJPY-Fix short"))
   {
      ulong tks[]; int n = MeinePositionen(tks);                        // Stop vom echten Einstieg aus (wie im Test)
      for(int i = 0; i < n; i++)
         if(PositionSelectByTicket(tks[i]))
         {
            double ein = PositionGetDouble(POSITION_PRICE_OPEN), sl2 = NormalizeDouble(ein + stopAbst, _Digits);
            if(MathAbs(sl2 - PositionGetDouble(POSITION_SL)) >= _Point / 2) trade.PositionModify(tks[i], sl2, 0.0);
         }
      meldung = StringFormat("%s SHORT %.2f Lot @ %.3f | Not-Stop %.3f (%.2f %%) | Ausstieg %02d:%02d UTC",
                             TimeToString(u, TIME_DATE), v, bid, sl, InpStopProzent, ausMin / 60, ausMin % 60);
   }
   else meldung = "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription();
   Print("USDJPY-Fix: ", meldung);
   Print("USDJPY-Fix Lots: ", lotInfo);
}

void Logik()
{
   datetime jetzt = TimeCurrent(), u = UTC(jetzt);
   long tagU = (long)u / 86400; int miU = (int)(((long)u % 86400) / 60);
   // 1) Ausstieg: Fixing + Haltedauer (00:55 + 120 Min = 02:55 UTC) am Tag des Einstiegs; Sicherheitsnetz fuer aeltere Positionen
   ulong tks[]; int n = MeinePositionen(tks);
   for(int i = 0; i < n; i++)
   {
      if(!PositionSelectByTicket(tks[i])) continue;
      long tagOffen = (long)UTC((datetime)PositionGetInteger(POSITION_TIME)) / 86400;
      datetime ausU = (datetime)(tagOffen * 86400 + (long)(InpFixUTC + InpHaltMin) * 60);
      if(u >= ausU)
      {
         if(trade.PositionClose(tks[i])) { meldung = StringFormat("Ausstieg %s UTC", TimeToString(u, TIME_DATE | TIME_MINUTES)); Print("USDJPY-Fix: ", meldung); }
         else Print("USDJPY-Fix: Schliessen fehlgeschlagen - ", trade.ResultRetcodeDescription());
      }
   }
   // 2) Einstieg einmal je Tag im Fenster 00:55 bis 00:55 + InpFenster UTC
   if(entschiedenTag != tagU && miU >= InpFixUTC && miU < InpFixUTC + InpFenster)
   {
      entschiedenTag = tagU;
      datetime tag0 = (datetime)(tagU * 86400);
      if(!Handelstag(tag0)) meldung = StringFormat("%s: kein Handelstag (%s)", TimeToString(tag0, TIME_DATE), InpTage == 1 ? "kein Gotobi-Tag" : "nicht Monatsletzter");
      else if(MeinePositionen(tks) > 0 || BereitsGehandelt(tag0)) meldung = "heute schon gehandelt";
      else Einsteigen(u);
   }
   datetime nt = NaechsterTermin(tagU, miU);
   Comment(StringFormat("USDJPY Tokio-Fixing EA (%s)\nServerzeit = UTC %+d Std. | jetzt %s UTC\nNaechster Termin: %s 00:%02d UTC (Tokio 09:%02d), Ausstieg nach %d Min\nRisiko %.2f %% bis Not-Stop %.2f %%%s\nLetzte Meldung: %s",
                        InpTage == 1 ? "Gotobi + Monatsletzter" : "nur Monatsletzter", ServerOffset(jetzt), TimeToString(u, TIME_DATE | TIME_MINUTES),
                        nt > 0 ? TimeToString(nt, TIME_DATE) : "-", InpFixUTC, InpFixUTC, InpHaltMin,
                        InpRisikoProzent, InpStopProzent, InpFesteLots > 0 ? StringFormat(" (feste Lots %.2f)", InpFesteLots) : "", meldung));
}

int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(InpSlippage); trade.SetTypeFillingBySymbol(_Symbol);
   if(StringFind(_Symbol, "USD") < 0 || StringFind(_Symbol, "JPY") < 0)
      PrintFormat("USDJPY-Fix: WARNUNG - Chart-Symbol %s ist nicht USDJPY. Der EA ist nur fuer USDJPY getestet.", _Symbol);
   if(InpFixUTC < 0 || InpHaltMin <= 0 || InpFixUTC + InpHaltMin >= 1440 || InpFenster <= 0 || InpStopProzent <= 0) return INIT_PARAMETERS_INCORRECT;
   PrintFormat("USDJPY-Fix Symbol %s: Kontraktgroesse %.4g | Mindest-Lot %.2f | Schritt %.2f | Digits %d | Konto %.0f %s",
               _Symbol, SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP),
               _Digits, AccountInfoDouble(ACCOUNT_EQUITY), AccountInfoString(ACCOUNT_CURRENCY));
   PrintFormat("USDJPY Tokio-Fixing gestartet: %s | Short ab 00:%02d UTC fuer %d Min | Tage: %s | Risiko %.2f %% bis Not-Stop %.2f %% | Server -> UTC %+d Std.",
               _Symbol, InpFixUTC, InpHaltMin, InpTage == 1 ? "Gotobi + Monatsletzter" : "nur Monatsletzter", InpRisikoProzent, InpStopProzent, ServerOffset(TimeCurrent()));
   EventSetTimer(20);                                                    // auch ohne Ticks puenktlich pruefen
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTick()  { Logik(); }
void OnTimer() { Logik(); }
//+------------------------------------------------------------------+
