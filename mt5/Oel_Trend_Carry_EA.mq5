//+------------------------------------------------------------------+
//|  Oel_Trend_Carry_EA.mq5 - Rohoel Trend 60 + Terminkurve (29.11.26) |
//|  Regel (r712, 18 Jahre echter Aussertest):                         |
//|   - Trend = Vorzeichen(Schluss gestern - Schluss vor 60 Handels-   |
//|     tagen), Carry = Vorzeichen(Kontrakt 1 - Kontrakt 2)            |
//|     (Backwardation = +1, Contango = -1)                            |
//|   - Position = Trend, wenn Trend und Carry gleich sind, sonst flat |
//|   - Entscheidung 1x taeglich nach Tagesschluss, kein Ziel/Stop,   |
//|     Haltedauer Median 4 Tage, ~10 Trades je Jahr, haelt UEBER NACHT|
//|     (nur Live-/CFD-Konto, nicht Futures-Prop mit Tagesschluss).    |
//|  Groesse: Risiko je Tag = x % vom Konto bei einer typischen        |
//|  Tagesbewegung (Std.-Abw. der Tagesaenderungen, 60 Tage) - wie im  |
//|  Test (risikonormiert).                                            |
//|  Test NYMEX-Crude gerollt, 1 MCL fest: 1986-2005 PF 1,56,          |
//|  2006-2024 PF 1,81 (+19.200 $), aber 2018-24 nur PF 1,13;          |
//|  Sharpe Test 0,55. Vol-Steuerung (Schalter) im Test 2006-24 PF 1,99|
//|  - auf anderen Energie-Maerkten NICHT bestaetigt (Standard aus).   |
//|  CARRY: Fuer Kontrakt 1 und 2 die Symbole der Oel-Futures-CFDs     |
//|  deines Brokers eintragen (bei Verfall MONATLICH anpassen). Ohne   |
//|  Kontrakt 2 -> nur Trend (Schalter) oder Carry von Hand.          |
//|  Chart: das Oel-Symbol, mit dem gehandelt wird (z. B. USOUSD).     |
//|  NICHT kompiliert und NICHT auf Broker-Daten getestet. ERST DEMO.  |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "Regel (getestet)"
input int    InpTrendTage    = 60;      // Trend: Vergleich mit dem Schluss vor so vielen Handelstagen
input string InpSymK1        = "";      // Carry: Symbol Kontrakt 1 (Front-Monat), leer = Chart-Symbol
input string InpSymK2        = "";      // Carry: Symbol Kontrakt 2 (naechster Monat), leer = siehe Carry-Modus
input int    InpCarryModus   = 0;       // ohne Kontrakt 2: 0 = nur Trend handeln, 1 = Carry von Hand (Feld unten)
input int    InpCarryHand    = 0;       // Carry von Hand: +1 = Backwardation, -1 = Contango, 0 = kein Handel

input group "Risiko"
input double InpRisikoProzent= 0.5;     // Risiko je Tag in % vom Konto bei 1 typischen Tagesbewegung (60 T)
input bool   InpVolSteuerung = false;   // Groesse zusaetzlich x Std(60)/Std(20), begrenzt 0,5-2 (nicht bestaetigt)
input double InpNotStopStd   = 0;       // Notfall-Stop in typischen Tagesbewegungen (0 = keiner, wie getestet)

input group "Sonstiges"
input ulong  InpMagic        = 20261291; // Magic Number
input int    InpSlippage     = 50;       // Max. Abweichung (Punkte)

CTrade   trade;
datetime letzterTag = 0;
string   meldung = "gestartet";
int      lTrend = 0, lCarry = 0, lZiel = 0;
double   lStd = 0;

bool MeinePosition(ulong &tk, int &richt)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic)
      { tk = t; richt = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; return true; }
   }
   richt = 0; return false;
}
double StdAenderung(int tage)                                   // Std.-Abw. der Tagesaenderungen (D1-Schluss) ueber 'tage' Tage, bis gestern
{
   double c[]; ArraySetAsSeries(c, true);
   if(CopyClose(_Symbol, PERIOD_D1, 1, tage + 1, c) < tage + 1) return 0;
   double s = 0, s2 = 0;
   for(int i = 0; i < tage; i++) { double d = c[i] - c[i + 1]; s += d; s2 += d * d; }
   double v = (s2 - s * s / tage) / (tage - 1); return v > 0 ? MathSqrt(v) : 0;
}
int Trend()
{
   double c[]; ArraySetAsSeries(c, true);
   if(CopyClose(_Symbol, PERIOD_D1, 1, InpTrendTage + 1, c) < InpTrendTage + 1) return 0;
   return c[0] > c[InpTrendTage] ? 1 : (c[0] < c[InpTrendTage] ? -1 : 0);
}
int Carry(bool &verfuegbar)
{
   verfuegbar = true;
   string k1 = InpSymK1 == "" ? _Symbol : InpSymK1;
   if(InpSymK2 != "")
   {
      double a[], b[]; ArraySetAsSeries(a, true); ArraySetAsSeries(b, true);
      if(!SymbolSelect(k1, true) || !SymbolSelect(InpSymK2, true) || CopyClose(k1, PERIOD_D1, 1, 1, a) < 1 || CopyClose(InpSymK2, PERIOD_D1, 1, 1, b) < 1)
      { meldung = "Carry: Kurse von Kontrakt 1/2 fehlen (" + k1 + " / " + InpSymK2 + ")"; verfuegbar = false; return 0; }
      return a[0] > b[0] ? 1 : (a[0] < b[0] ? -1 : 0);
   }
   if(InpCarryModus == 1) return InpCarryHand;
   verfuegbar = false; return 0;
}
double Lots(int richt, double preis)
{
   double sd = StdAenderung(60); lStd = sd;
   if(sd <= 0) return 0;
   double jeLot = 0;
   if(!OrderCalcProfit(richt > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, preis - richt * sd, jeLot) || MathAbs(jeLot) <= 0) return 0;
   double f = 1.0;
   if(InpVolSteuerung) { double s20 = StdAenderung(20); if(s20 > 0) f = MathMax(0.5, MathMin(2.0, sd / s20)); }
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   double v = MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * InpRisikoProzent / 100.0 * f / MathAbs(jeLot) / step + 1e-9) * step;
   if(v < mn) { meldung = StringFormat("Konto zu klein fuer Mindest-Lot %.2f", mn); return 0; }
   return NormalizeDouble(MathMin(v, mx), 2);
}
int OnInit()
{
   if(InpTrendTage < 5) return INIT_PARAMETERS_INCORRECT;
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(InpSlippage); trade.SetTypeFillingBySymbol(_Symbol);
   PrintFormat("Oel Trend+Carry gestartet: %s | Trend %d Tage | Carry %s | Risiko %.2f %% je Tagesbewegung | Vol-Steuerung %s",
               _Symbol, InpTrendTage, InpSymK2 != "" ? (InpSymK1 == "" ? _Symbol : InpSymK1) + " - " + InpSymK2 : (InpCarryModus == 1 ? "von Hand" : "AUS (nur Trend)"),
               InpRisikoProzent, InpVolSteuerung ? "an" : "aus");
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   datetime tag = iTime(_Symbol, PERIOD_D1, 0);
   if(tag > 0 && tag != letzterTag)                              // einmal je neuem Handelstag, mit den Schlusskursen von gestern
   {
      letzterTag = tag;
      int tr = Trend(); bool cv; int ca = Carry(cv);
      int ziel = cv ? (tr == ca ? tr : 0) : (InpCarryModus == 0 && InpSymK2 == "" ? tr : 0);
      lTrend = tr; lCarry = ca; lZiel = ziel;
      ulong tk; int ist;
      bool hat = MeinePosition(tk, ist);
      if(hat && ist != ziel)
      {
         if(trade.PositionClose(tk)) { meldung = StringFormat("geschlossen (Ziel %d)", ziel); hat = false; }
         else { meldung = "Schliessen fehlgeschlagen: " + trade.ResultRetcodeDescription(); Print("Oel: ", meldung); }
      }
      if(!hat && ziel != 0)
      {
         double preis = ziel > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
         double lots = Lots(ziel, preis);
         if(lots > 0)
         {
            double sl = InpNotStopStd > 0 && lStd > 0 ? NormalizeDouble(preis - ziel * InpNotStopStd * lStd, _Digits) : 0.0;
            bool ok = ziel > 0 ? trade.Buy(lots, _Symbol, 0.0, sl, 0.0, "Oel Trend+Carry") : trade.Sell(lots, _Symbol, 0.0, sl, 0.0, "Oel Trend+Carry");
            meldung = ok ? StringFormat("%s %.2f Lot @ %.2f (Trend %d, Carry %d)", ziel > 0 ? "LONG" : "SHORT", lots, preis, tr, ca)
                         : "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription();
         }
         Print("Oel: ", meldung);
      }
      else if(!hat) meldung = StringFormat("flat (Trend %d, Carry %d)", tr, ca);
   }
   Comment(StringFormat("Oel Trend 60 + Carry %s | Trend %d | Carry %d | Ziel %d | Std(60) %.2f\n%s", _Symbol, lTrend, lCarry, lZiel, lStd, meldung));
}
//+------------------------------------------------------------------+
