//+------------------------------------------------------------------+
//|  Feierabend_rekonstruiert.mq5                                     |
//|  REKONSTRUKTION von Feierabend.ex5 (kompiliert 26.09.2026 10:01). |
//|  Der Original-Quelltext war nicht mehr auffindbar. Grundlage:     |
//|  MNQ_NY_ORB_Trail_EA.mq5 - Eingaben, Standardwerte und Magic      |
//|  Number stimmen mit den MT5-Tester-Profilen von Feierabend ueberein|
//|  (ORB 09:30-09:45, kein 'Handel ab', Lots 8, SL/TP 20, Trailing   |
//|  1,5/1,0, Magic 20260930). Einzige bekannte Aenderung der letzten |
//|  Fassung: Risiko-Gruppe auf "$ Goldpreis" umbenannt (Gold-Einsatz).|
//|  Neuer Dateiname, damit Feierabend.ex5 nicht ueberschrieben wird.  |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  MNQ_NY_ORB_Trail_EA.mq5                                          |
//|  Gleiche Regeln wie das Pine-Skript "MNQ 15m NY Open ORB"         |
//|  (Code von ChatGPT, Logik 1:1):                                   |
//|   - ORB = Hoch/Tief 09:30-09:45 New York (einstellbar)            |
//|   - Handel 09:45-16:00 NY: Kerzenschluss (Chart-Zeitrahmen) ueber |
//|     ORB-Hoch -> Kauf, unter ORB-Tief -> Verkauf, Market           |
//|   - feste Lots, Stop-Loss 20 und Take-Profit 20 Preis-Punkte,     |
//|     Trailing ab 1,5 Punkten Gewinn mit 1 Punkt Abstand            |
//|   - mehrere Trades je Tag (einstellbar), immer nur 1 Position     |
//|   - Schluss aller Positionen um 16:00 NY                          |
//|  TIPP: Im MT5-Strategietester "Jeder Tick basierend auf echten    |
//|  Ticks" waehlen. Dann wird das enge Trailing mit echten Ticks      |
//|  gerechnet - genau das kann TradingView auf 1m-Kerzen nicht.      |
//|  ACHTUNG: In TradingView/1m-Kerzen kommt der Gewinn fast nur aus  |
//|  dem Trailing; ohne Trailing PF 0,80. Nur im Demokonto testen.     |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

input group "Zeiten (New York)"
input int     InpOrbVon     = 930;     // ORB von (HHMM NY)
input int     InpOrbBis     = 945;     // ORB bis (HHMM NY) = Handelsbeginn
input int     InpHandelBis  = 1600;    // Handel bis / Schluss aller Positionen (HHMM NY)

input group "Strategie"
input bool    InpSchluss    = true;    // Ausbruch nur per Kerzenschluss (false = Docht reicht)
input bool    InpEinProTag  = false;   // Max. 1 Trade pro Tag
input bool    InpLong       = true;    // Long erlauben
input bool    InpShort      = true;    // Short erlauben
input double  InpLots       = 8;       // Feste Lots (MNQ-Future: 8 Kontrakte; bei CFD an Kontraktgroesse anpassen!)

input group "Risiko (in $ Goldpreis, z. B. 3.0 = 3 $ je Unze)"
input double  InpTP         = 20.0;    // Take Profit
input double  InpSL         = 20.0;    // Stop Loss
input double  InpTrailStart = 1.5;     // Gewinn bis Trailing startet (0 = Trailing aus)
input double  InpTrailAbst  = 1.0;     // Trailing-Abstand

input group "Zeit (Serverzeit -> UTC)"
input int     InpZeitModus  = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int     InpGMTOffset  = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)
input int     InpVorSchluss = 5;       // Minuten vor Ende der Broker-Handelszeit flat

input group "Sonstiges"
input ulong   InpMagic      = 20260930; // Magic Number
input int     InpSlippage   = 50;       // Max. Abweichung (Punkte)
input bool    InpZeichnen   = true;     // ORB einzeichnen

//+------------------------------------------------------------------+
CTrade   trade;
datetime letzteKerze = 0;
string   meldung = "gestartet";
int      tagNY = -1;
double   orbH = 0, orbL = 0;
bool     orbDa = false, orbFertig = false, heuteGehandelt = false;
double   bester = 0;          // bester Kurs seit Einstieg (fuer Trailing)
ulong    trailTicket = 0;

//+------------------------------------------------------------------+ Zeit
datetime NterSonntag(int jahr, int monat, int n)
{
   MqlDateTime s; s.year = jahr; s.mon = monat; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   datetime t = StructToTime(s);
   MqlDateTime d; TimeToStruct(t, d);
   s.day = 1 + (7 - d.day_of_week) % 7 + 7 * (n - 1);
   return StructToTime(s);
}
datetime LetzterSonntag(int jahr, int monat)
{
   MqlDateTime s; s.year = jahr; s.mon = monat + 1; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   if(monat == 12) { s.year = jahr + 1; s.mon = 1; }
   datetime t = StructToTime(s) - 86400;                // letzter Tag des Monats
   MqlDateTime d; TimeToStruct(t, d);
   return t - d.day_of_week * 86400;
}
bool USSommer(datetime utc)
{
   MqlDateTime d; TimeToStruct(utc, d);
   return utc >= NterSonntag(d.year, 3, 2) + 7 * 3600 && utc < NterSonntag(d.year, 11, 1) + 6 * 3600;
}
bool EUSommer(datetime utc)
{
   MqlDateTime d; TimeToStruct(utc, d);
   return utc >= LetzterSonntag(d.year, 3) + 3600 && utc < LetzterSonntag(d.year, 10) + 3600;
}
int ServerOffset(datetime server)
{
   if(InpZeitModus == 0) return (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
   if(InpZeitModus == 2) return InpGMTOffset;
   return USSommer(server - 2 * 3600) ? 3 : 2;
}
datetime UTC(datetime server) { return server - ServerOffset(server) * 3600; }
datetime NY(datetime server)  { datetime u = UTC(server); return u - (USSommer(u) ? 4 : 5) * 3600; }
datetime DE(datetime server)  { datetime u = UTC(server); return u + (EUSommer(u) ? 2 : 1) * 3600; }
int MinTag(datetime t) { return (int)(((long)t % 86400) / 60); }
int TagId(datetime server) { return (int)(((long)NY(server) + 6 * 3600) / 86400); }   // Handelstag beginnt 18:00 NY

int MinutenBisSchluss()
{
   datetime jetzt = TimeCurrent();
   MqlDateTime d; TimeToStruct(jetzt, d);
   int sek = d.hour * 3600 + d.min * 60 + d.sec;
   datetime von, bis;
   for(int i = 0; SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)d.day_of_week, i, von, bis); i++)
   {
      int f = (int)von, t = (int)bis;
      if(sek < f || sek >= t) continue;
      if(t >= 86400)
      {
         datetime v2, b2;
         if(SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)((d.day_of_week + 1) % 7), 0, v2, b2) && (int)v2 == 0) return 9999;
      }
      return (t - sek) / 60;
   }
   return 9999;
}
int HHMM(int x) { return (x / 100) * 60 + x % 100; }
int NYTag(datetime server) { return (int)((long)NY(server) / 86400); }   // neuer Tag um Mitternacht NY (wie im Pine)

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
void SchliesseAlle(string grund)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(!trade.PositionClose(tk)) Print("Schliessen fehlgeschlagen: ", trade.ResultRetcodeDescription());
   }
   meldung = "geschlossen: " + grund;
}
//+------------------------------------------------------------------+ Trailing (jeder Tick)
void Trailing(ulong tk)
{
   if(InpTrailStart <= 0 || !PositionSelectByTicket(tk)) return;
   bool kauf = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
   double ein = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
   double kurs = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(tk != trailTicket) { trailTicket = tk; bester = ein; }
   bester = kauf ? MathMax(bester, kurs) : MathMin(bester, kurs);
   if((kauf ? bester - ein : ein - bester) < InpTrailStart) return;
   double neu = NormalizeDouble(kauf ? bester - InpTrailAbst : bester + InpTrailAbst, _Digits);
   double minAbst = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(kauf && neu > sl + _Point / 2 && kurs - neu >= minAbst) { if(!trade.PositionModify(tk, neu, tp)) Print("Trailing fehlgeschlagen: ", trade.ResultRetcodeDescription()); }
   if(!kauf && (sl == 0 || neu < sl - _Point / 2) && neu - kurs >= minAbst) { if(!trade.PositionModify(tk, neu, tp)) Print("Trailing fehlgeschlagen: ", trade.ResultRetcodeDescription()); }
}

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   if(HHMM(InpOrbBis) <= HHMM(InpOrbVon)) { Print("ORB bis muss nach ORB von liegen"); return INIT_PARAMETERS_INCORRECT; }
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   datetime jetzt = TimeCurrent();
   ulong tk; bool hatPos = MeinePosition(tk);
   int nyMin = MinTag(NY(jetzt));
   bool schluss = (nyMin >= HHMM(InpHandelBis) && nyMin < 18 * 60) || MinutenBisSchluss() <= InpVorSchluss;
   if(hatPos && schluss) { SchliesseAlle("Session-Ende"); hatPos = false; }
   if(hatPos) Trailing(tk);

   // nur einmal je neuer Kerze: die gerade fertig gewordene Kerze auswerten (wie barstate.isconfirmed im Pine)
   datetime t0 = iTime(_Symbol, _Period, 0);
   if(t0 == letzteKerze) return;
   letzteKerze = t0;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, _Period, 0, 3, r);
   if(n < 3) return;
   MqlRates k = r[n - 2];
   int tag = NYTag(k.time), m = MinTag(NY(k.time));
   if(tag != tagNY) { tagNY = tag; orbDa = false; orbFertig = false; heuteGehandelt = false; }
   bool inOrb = m >= HHMM(InpOrbVon) && m < HHMM(InpOrbBis);
   bool inHandel = m >= HHMM(InpOrbBis) && m < HHMM(InpHandelBis);
   if(inOrb) { orbH = orbDa ? MathMax(orbH, k.high) : k.high; orbL = orbDa ? MathMin(orbL, k.low) : k.low; orbDa = true; }
   else if(orbDa && !orbFertig && m >= HHMM(InpOrbBis))
   {
      orbFertig = true;
      if(InpZeichnen)
      {
         string nm = "ORB_" + IntegerToString(tag);
         ObjectCreate(0, nm, OBJ_RECTANGLE, 0, k.time - (HHMM(InpOrbBis) - HHMM(InpOrbVon)) * 60, orbH, k.time + (HHMM(InpHandelBis) - HHMM(InpOrbBis)) * 60, orbL);
         ObjectSetInteger(0, nm, OBJPROP_COLOR, clrGold); ObjectSetInteger(0, nm, OBJPROP_FILL, false);
      }
   }
   hatPos = MeinePosition(tk);
   if(orbFertig && inHandel && !hatPos && !schluss && !(InpEinProTag && heuteGehandelt))
   {
      bool lang = InpSchluss ? k.close > orbH : k.high > orbH;
      bool kurz = InpSchluss ? k.close < orbL : k.low < orbL;
      int sig = (InpLong && lang) ? 1 : (InpShort && kurz) ? -1 : 0;
      if(sig != 0)
      {
         bool kauf = sig > 0;
         double preis = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
         double sl = NormalizeDouble(preis - sig * InpSL, _Digits), tp = NormalizeDouble(preis + sig * InpTP, _Digits);
         bool ok = kauf ? trade.Buy(InpLots, _Symbol, 0.0, sl, tp, "ORB") : trade.Sell(InpLots, _Symbol, 0.0, sl, tp, "ORB");
         if(ok) { heuteGehandelt = true; trailTicket = 0; }
         meldung = ok ? StringFormat("ORB %s %.2f Lot, SL %.2f, TP %.2f", kauf ? "Long" : "Short", InpLots, sl, tp)
                      : "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription();
      }
   }
   Comment(StringFormat("MNQ NY ORB + Trailing   NY %s\nORB %s: Hoch %.2f  Tief %.2f\n%s",
           TimeToString(NY(jetzt), TIME_MINUTES), orbFertig ? "fertig" : (orbDa ? "laeuft" : "noch nicht"), orbH, orbL, meldung));
}
//+------------------------------------------------------------------+
