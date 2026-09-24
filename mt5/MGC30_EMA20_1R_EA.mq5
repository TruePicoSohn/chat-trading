//+------------------------------------------------------------------+
//|                                          MGC30_EMA20_1R_EA.mq5   |
//|  Gold 30m: Grosse Kerze am EMA20, Ziel 1 R - Umsetzung von        |
//|  pine/alter-chat/MGC_30m_EMA20_1R_MFFU.pine fuer MetaTrader 5.   |
//|                                                                  |
//|  Positionsgroesse aus festem Dollar-Risiko je Trade (Standard     |
//|  900 $), Tagesschluss vor Handelsende. MFFU-Tabelle, News-Schutz  |
//|  und Webhook sind hier NICHT enthalten.                           |
//|                                                                  |
//|  Gedacht fuer Demo-Konto und Strategietester:                     |
//|    Symbol XAUUSD (Gold), Zeitrahmen M30.                          |
//|  Hinweis: XAUUSD ist ein CFD, nicht der MGC-Future. Spread und    |
//|  Swap (Uebernachtgebuehr) lassen die Ergebnisse abweichen.        |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property description "Gold 30m, grosse Kerze am EMA20, Ziel 1 R, mit Tagesschluss. Nur fuer Demo/Test."

#include <Trade/Trade.mqh>

input group "Strategie (wie in TradingView getestet)"
input double InpMinATR   = 1.8;   // Mindestgroesse der Kerze (x ATR)
input double InpStopATR  = 3.0;   // Stop (x ATR)
input double InpCRV      = 1.0;   // Ziel (x Risiko)
input int    InpMaxBars  = 60;    // Max. Haltedauer (Kerzen)
input bool   InpLong     = true;  // Long erlauben
input bool   InpShort    = true;  // Short erlauben
input bool   InpLaufen   = false; // Gewinner nach Zeitlimit weiterlaufen lassen (bis TP/SL)
input double InpMinR     = 1.0;   // ... wenn im Gewinn von mind. x Risiko
input bool   InpBE       = false; // Stop auf Einstieg ziehen (Break-even)
input double InpBEAnteil = 0.5;   // ... wenn dieser Anteil des Weges zum Ziel erreicht ist (0.5 = Mitte)

input group "Positionsgroesse"
input double InpRiskUSD     = 900;  // Risiko je Trade in $ (Lots daraus berechnet, 0 = feste Lots)
input double InpMaxLots     = 3.0;  // Hoechstens so viele Lots (3 Lot Gold = 30 MGC)
input double InpLots        = 0.10; // Feste Lotgroesse, wenn Risiko in $ = 0 (0.10 Lot = 1 MGC)
input double InpRiskPercent = 0.0;  // Risiko je Trade in % vom Konto (0 = feste Lots)
input double InpMaxRiskUSD  = 0.0;  // Max. Risiko je Trade in $ - groessere Stops auslassen (0 = aus)

input group "Tagesschluss (sonst schliesst der Broker)"
input bool   InpFlatAn    = true;    // Jeden Tag vor Handelsende flat
input string InpFlatZeit  = "23:10"; // Spaetestens flat um (SERVERZEIT des Brokers)
input string InpNeuStart  = "01:00"; // Neue Einstiege erst wieder ab (SERVERZEIT)

input group "Sonstiges"
input ulong  InpMagic    = 202609; // Magic Number (Kennung der EA-Trades)
input int    InpSlippage = 30;     // Max. Abweichung beim Einstieg (Punkte)

CTrade   trade;
int      hE9  = INVALID_HANDLE;
int      hE20 = INVALID_HANDLE;
int      hE50 = INVALID_HANDLE;
int      atrLen  = 12;
datetime lastBar = 0;
string   letzteMeldung = "noch kein Signal";

//+------------------------------------------------------------------+
int OnInit()
{
   // ATR-Laenge wie im Pine-Code: ein Tag an Kerzen, mindestens 10 (H2 -> 12)
   int minuten = PeriodSeconds(PERIOD_CURRENT) / 60;
   atrLen = (int)MathMax(10.0, MathRound(1440.0 / minuten));

   hE9  = iMA(_Symbol, PERIOD_CURRENT, 9,  0, MODE_EMA, PRICE_CLOSE);
   hE20 = iMA(_Symbol, PERIOD_CURRENT, 20, 0, MODE_EMA, PRICE_CLOSE);
   hE50 = iMA(_Symbol, PERIOD_CURRENT, 50, 0, MODE_EMA, PRICE_CLOSE);
   if(hE9 == INVALID_HANDLE || hE20 == INVALID_HANDLE || hE50 == INVALID_HANDLE)
   {
      Print("EMA-Indikatoren konnten nicht erstellt werden.");
      return INIT_FAILED;
   }

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);

   if(_Period != PERIOD_M30)
      Print("Hinweis: Diese Einstellungen sind fuer M30 getestet. Aktueller Zeitrahmen: ", EnumToString(_Period));

   Anzeige();
   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   IndicatorRelease(hE9);
   IndicatorRelease(hE20);
   IndicatorRelease(hE50);
   Comment("");
}

//+------------------------------------------------------------------+
//| Wert eines Indikators auf der zuletzt geschlossenen Kerze         |
//+------------------------------------------------------------------+
bool Wert(const int handle, double &wert)
{
   double buf[];
   if(CopyBuffer(handle, 0, 1, 1, buf) != 1)
      return false;
   wert = buf[0];
   return true;
}

//+------------------------------------------------------------------+
//| ATR wie im Pine-Code: einfacher Durchschnitt der True Range       |
//| (ta.sma(ta.tr(true), atrLen)) bis einschliesslich Kerze 1         |
//+------------------------------------------------------------------+
double BerechneATR()
{
   MqlRates r[];
   ArraySetAsSeries(r, true);
   int noetig = atrLen + 1;
   if(CopyRates(_Symbol, PERIOD_CURRENT, 1, noetig, r) != noetig)
      return 0.0;

   double summe = 0.0;
   for(int i = 0; i < atrLen; i++)
   {
      double vorClose = r[i + 1].close;
      double tr = MathMax(r[i].high - r[i].low,
                  MathMax(MathAbs(r[i].high - vorClose), MathAbs(r[i].low - vorClose)));
      summe += tr;
   }
   return summe / atrLen;
}

//+------------------------------------------------------------------+
//| Offene Position dieses EAs auf diesem Symbol suchen               |
//+------------------------------------------------------------------+
bool FindePosition(ulong &ticket, datetime &eroeffnet, bool &istLong, double &einstieg, double &stop, double &ziel)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      ticket    = t;
      eroeffnet = (datetime)PositionGetInteger(POSITION_TIME);
      istLong   = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
      einstieg  = PositionGetDouble(POSITION_PRICE_OPEN);
      stop      = PositionGetDouble(POSITION_SL);
      ziel      = PositionGetDouble(POSITION_TP);
      return true;
   }
   return false;
}

//+------------------------------------------------------------------+
//| Break-even: Stop auf den Einstieg ziehen, sobald der Kurs den     |
//| eingestellten Anteil des Weges zum Ziel erreicht hat.             |
//| Wird bei jedem Tick geprueft, nicht nur zum Kerzenschluss.        |
//+------------------------------------------------------------------+
void PruefeBreakeven(const ulong ticket, const bool istLong, const double einstieg,
                     const double stop, const double ziel)
{
   if(ziel <= 0.0)
      return;
   // Stop steht schon auf dem Einstieg oder besser
   if(istLong ? stop >= einstieg : (stop > 0.0 && stop <= einstieg))
      return;

   double ausloeser = einstieg + (ziel - einstieg) * InpBEAnteil;
   double kurs      = istLong ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(istLong ? kurs < ausloeser : kurs > ausloeser)
      return;

   double neu = NormalizeDouble(einstieg, _Digits);
   double mindestAbstand = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   if(MathAbs(kurs - neu) <= mindestAbstand)
      return;

   if(trade.PositionModify(ticket, neu, ziel) && trade.ResultRetcode() == TRADE_RETCODE_DONE)
   {
      letzteMeldung = "Stop auf Einstieg gezogen (Break-even) @ " + DoubleToString(neu, _Digits);
      Print(letzteMeldung);
      Anzeige();
   }
   else
      Print("Break-even fehlgeschlagen: ", trade.ResultRetcodeDescription());
}

//+------------------------------------------------------------------+
//| Lotgroesse: fest oder nach Risiko in % vom Konto                   |
//+------------------------------------------------------------------+
double BerechneLots(const double stopAbstand, const ENUM_ORDER_TYPE typ, const double preis)
{
   double lots = InpLots;

   if(InpRiskUSD > 0.0)
   {
      double stopPreis = (typ == ORDER_TYPE_BUY) ? preis - stopAbstand : preis + stopAbstand;
      double verlust1  = 0.0;
      if(!OrderCalcProfit(typ, _Symbol, 1.0, preis, stopPreis, verlust1) || verlust1 >= 0.0)
      {
         Print("Lotgroesse konnte nicht berechnet werden.");
         return 0.0;
      }
      lots = MathMin(InpRiskUSD / -verlust1, InpMaxLots);
   }
   else if(InpRiskPercent > 0.0)
   {
      double risikoGeld = AccountInfoDouble(ACCOUNT_EQUITY) * InpRiskPercent / 100.0;
      double stopPreis  = (typ == ORDER_TYPE_BUY) ? preis - stopAbstand : preis + stopAbstand;
      double verlust1   = 0.0;
      if(!OrderCalcProfit(typ, _Symbol, 1.0, preis, stopPreis, verlust1) || verlust1 >= 0.0)
      {
         Print("Lotgroesse konnte nicht berechnet werden.");
         return 0.0;
      }
      lots = risikoGeld / -verlust1;
   }

   double schritt = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double vMin    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double vMax    = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);

   lots = MathFloor(lots / schritt + 1e-9) * schritt;
   if(lots < vMin)
   {
      if(InpRiskPercent > 0.0 || InpRiskUSD > 0.0)
      {
         Print("Trade ausgelassen: Risiko zu klein fuer die Mindest-Lotgroesse ", vMin);
         return 0.0;
      }
      lots = vMin;
   }
   lots = MathMin(lots, vMax);

   int stellen = (int)MathMax(0.0, MathCeil(-MathLog10(schritt)));
   lots = NormalizeDouble(lots, stellen);

   // Wie "Max. Risiko je Trade in $" im Pine-Code: zu grosse Stops auslassen
   if(InpMaxRiskUSD > 0.0)
   {
      double stopPreis = (typ == ORDER_TYPE_BUY) ? preis - stopAbstand : preis + stopAbstand;
      double verlust   = 0.0;
      if(!OrderCalcProfit(typ, _Symbol, lots, preis, stopPreis, verlust))
      {
         Print("Risiko konnte nicht berechnet werden.");
         return 0.0;
      }
      if(-verlust > InpMaxRiskUSD)
      {
         letzteMeldung = StringFormat("Signal ausgelassen: Risiko %.0f $ > Grenze %.0f $", -verlust, InpMaxRiskUSD);
         Print(letzteMeldung);
         return 0.0;
      }
   }
   return lots;
}

//+------------------------------------------------------------------+
//| Minuten seit Mitternacht aus "HH:MM"                               |
//+------------------------------------------------------------------+
int Minuten(const string hhmm)
{
   string teile[];
   if(StringSplit(hhmm, ':', teile) != 2)
      return -1;
   return (int)StringToInteger(teile[0]) * 60 + (int)StringToInteger(teile[1]);
}

//+------------------------------------------------------------------+
//| Liegt die Serverzeit zwischen Tagesschluss und Neustart?           |
//+------------------------------------------------------------------+
bool ImTagesschluss(const datetime zeit)
{
   if(!InpFlatAn)
      return false;
   int f = Minuten(InpFlatZeit), s = Minuten(InpNeuStart);
   if(f < 0 || s < 0)
      return false;
   MqlDateTime dt;
   TimeToStruct(zeit, dt);
   int m = dt.hour * 60 + dt.min;
   if(f < s)
      return m >= f && m < s;
   return m >= f || m < s;
}

//+------------------------------------------------------------------+
void Anzeige()
{
   Comment("EMA20-Kerze EA  |  ", _Symbol, "  ", EnumToString(_Period),
           "  |  ATR-Laenge ", atrLen,
           "\nLetzte Meldung: ", letzteMeldung);
}

//+------------------------------------------------------------------+
//| Gerechnet wird nur einmal pro Kerze, direkt nach deren Schluss    |
//| (wie process_orders_on_close im Pine-Code).                       |
//+------------------------------------------------------------------+
void OnTick()
{
   ulong    ticket;
   datetime eroeffnet;
   bool     istLong;
   double   einstieg, stop, ziel;
   bool     hatPosition = FindePosition(ticket, eroeffnet, istLong, einstieg, stop, ziel);

   // Tagesschluss bei jedem Tick pruefen
   if(hatPosition && ImTagesschluss(TimeCurrent()))
   {
      if(trade.PositionClose(ticket) && trade.ResultRetcode() == TRADE_RETCODE_DONE)
      {
         letzteMeldung = "Tagesschluss: Position geschlossen";
         Print(letzteMeldung);
         Anzeige();
      }
      else
         Print("Tagesschluss fehlgeschlagen: ", trade.ResultRetcodeDescription(), " - neuer Versuch beim naechsten Tick");
      return;
   }

   if(hatPosition && InpBE)
      PruefeBreakeven(ticket, istLong, einstieg, stop, ziel);

   datetime kerze = iTime(_Symbol, PERIOD_CURRENT, 0);
   if(kerze == 0 || kerze == lastBar)
      return;

   // ------------------------------------------------ offene Position
   if(hatPosition)
   {
      // Kerzen seit dem Signal. Der Einstieg liegt in der Kerze nach dem Signal,
      // daher ergibt iBarShift genau die Zahl der Kerzen wie bar_index-Differenz in Pine.
      int gehalten = iBarShift(_Symbol, PERIOD_CURRENT, eroeffnet, false);

      // Gewinn in Vielfachen des Risikos, gemessen am Schluss der letzten Kerze.
      // Das Risiko wird aus dem Ziel zurueckgerechnet, weil der Stop nach
      // Break-even auf dem Einstieg steht.
      double risiko   = ziel > 0.0 ? MathAbs(ziel - einstieg) / InpCRV : MathAbs(einstieg - stop);
      double kurs     = iClose(_Symbol, PERIOD_CURRENT, 1);
      double gewinnR  = risiko > 0.0 ? (istLong ? kurs - einstieg : einstieg - kurs) / risiko : 0.0;
      bool   weiter   = InpLaufen && gewinnR >= InpMinR;

      if(gehalten >= InpMaxBars && weiter)
         letzteMeldung = StringFormat("Zeitlimit erreicht, im Gewinn (%.2f R) -> laeuft weiter bis TP/SL", gewinnR);
      else if(gehalten >= InpMaxBars)
      {
         if(!trade.PositionClose(ticket) || trade.ResultRetcode() != TRADE_RETCODE_DONE)
         {
            Print("Zeit-Ausstieg fehlgeschlagen: ", trade.ResultRetcodeDescription(), " - neuer Versuch beim naechsten Tick");
            return;
         }
         letzteMeldung = "Zeit-Ausstieg nach " + IntegerToString(gehalten) + " Kerzen";
         Print(letzteMeldung);
      }
      lastBar = kerze;   // in derselben Kerze kein neuer Einstieg (wie in Pine)
      Anzeige();
      return;
   }

   // ------------------------------------------------ Daten der geschlossenen Kerze
   double e9, e20, e50;
   if(!Wert(hE9, e9) || !Wert(hE20, e20) || !Wert(hE50, e50))
      return;   // Daten noch nicht bereit -> naechster Tick
   double atr = BerechneATR();
   if(atr <= 0.0)
      return;
   MqlRates b[];
   ArraySetAsSeries(b, true);
   if(CopyRates(_Symbol, PERIOD_CURRENT, 1, 1, b) != 1)
      return;
   lastBar = kerze;

   // Nach dem Tagesschluss bis zum neuen Handelstag nicht einsteigen
   if(ImTagesschluss(TimeCurrent()))
      return;

   // ------------------------------------------------ Signale
   bool gross    = (b[0].high - b[0].low) >= InpMinATR * atr;
   bool beruehrt = b[0].low <= e20 && b[0].high >= e20;
   bool longSig  = InpLong  && gross && beruehrt && b[0].close > b[0].open && e9 > e20 && e20 > e50;
   bool shortSig = InpShort && gross && beruehrt && b[0].close < b[0].open && e9 < e20 && e20 < e50;
   if(!longSig && !shortSig)
      return;

   double stopAbstand = InpStopATR * atr;
   double zielAbstand = InpCRV * stopAbstand;

   if(longSig)
   {
      double ask  = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      double sl   = NormalizeDouble(ask - stopAbstand, _Digits);
      double tp   = NormalizeDouble(ask + zielAbstand, _Digits);
      double lots = BerechneLots(stopAbstand, ORDER_TYPE_BUY, ask);
      if(lots <= 0.0)
         return;
      if(trade.Buy(lots, _Symbol, 0.0, sl, tp, "EMA20 Long") && trade.ResultRetcode() == TRADE_RETCODE_DONE)
         letzteMeldung = StringFormat("LONG %.2f Lot @ %s  SL %s  TP %s", lots,
                         DoubleToString(ask, _Digits), DoubleToString(sl, _Digits), DoubleToString(tp, _Digits));
      else
         letzteMeldung = "Long-Order abgelehnt: " + trade.ResultRetcodeDescription();
   }
   else
   {
      double bid  = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double sl   = NormalizeDouble(bid + stopAbstand, _Digits);
      double tp   = NormalizeDouble(bid - zielAbstand, _Digits);
      double lots = BerechneLots(stopAbstand, ORDER_TYPE_SELL, bid);
      if(lots <= 0.0)
         return;
      if(trade.Sell(lots, _Symbol, 0.0, sl, tp, "EMA20 Short") && trade.ResultRetcode() == TRADE_RETCODE_DONE)
         letzteMeldung = StringFormat("SHORT %.2f Lot @ %s  SL %s  TP %s", lots,
                         DoubleToString(bid, _Digits), DoubleToString(sl, _Digits), DoubleToString(tp, _Digits));
      else
         letzteMeldung = "Short-Order abgelehnt: " + trade.ResultRetcodeDescription();
   }
   Print(letzteMeldung);
   Anzeige();
}
//+------------------------------------------------------------------+
