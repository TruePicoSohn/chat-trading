//+------------------------------------------------------------------+
//|  ETH_Kapitulation_x2_EA.mq5 = doppelte Groesse (r744): Positions-  |
//|  wert 40 % vom Konto je Trade (statt 20 %). Schlechtester Trade   |
//|  ~ -16 % -> ~ -6,4 % vom Konto. Ersetzt ETH_Kapitulation_EA       |
//|  (gleiche Magic) - nicht beide gleichzeitig laufen.              |
//|  Grundlage: ETH_Kapitulation_EA.mq5 (29.11.2026) = Krypto_Kapit.  |
//|  den Einstellungen des 4-Bot-Pakets (r742/r743): ETHUSD, OHNE      |
//|  Notfall-Stop, Positionswert 20 % vom Konto je Trade.              |
//|  Test ETH 2017-2026 (8 Bp): PF 1,31; je Jahr 2023 1,21 | 2024 1,52 |
//|  | 2025 1,04 | 2026 1,38. Schlechtester Trade ohne Stop ~ -16 %     |
//|  (bei 20 % Positionswert ~ -3 % vom Konto).                        |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Krypto_Kapitulation_EA.mq5 - Kapitulations-Kauf (29.11.2026)     |
//|  Regel (r627/r629/r730, Python-Nachbau r739 = 1.011/1.012 Trades): |
//|   - z = Log-Rendite der letzten 60 Minuten / (Wurzel(60) x Std.-   |
//|     Abw. der letzten 43.200 gueltigen 1-Min-Log-Renditen = 30 Tage)|
//|   - z <= -4 (Absturz) -> KAUF zur naechsten Minute, 60 Min halten, |
//|     eine Position, kein Ziel. Notfall-Stop in % (Standard 5 %).    |
//|  Test 2017-2026 (Binance-Kurse, Kosten 8 Bp je Runde):             |
//|   ETH: ohne Stop PF 1,31 (2023-26: 1,29), mit 5 % Stop 1,15 (1,26) |
//|   BTC: ohne Stop PF 1,29 (2023-26: 1,07), mit 5 % Stop 1,06 (0,97) |
//|   -> EMPFOHLEN: ETHUSD. BTCUSD ist zuletzt nur knapp / mit Stop    |
//|      unter 1 - nur beobachten oder sehr klein.                     |
//|  ~100 Trades je Jahr und Symbol, Haltedauer 1 Stunde.              |
//|  Chart: ETHUSD (oder BTCUSD), Zeitrahmen egal. Im Terminal         |
//|  "Max. Balken im Chart" >= 100000 (M1-Verlauf fuer 30 Tage).       |
//|  NICHT kompiliert - in MetaEditor kompilieren. ERST AUF DEMO.      |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "Regel (getestet)"
input double InpZSchwelle      = -4.0;    // Absturz-Schwelle (z der 60-Min-Rendite)
input int    InpFensterMin     = 60;      // Fenster der Rendite (Minuten)
input int    InpHaltenMin      = 60;      // Haltedauer (Minuten)
input int    InpSigmaMin       = 43200;   // Std.-Abw. ueber so viele 1-Min-Renditen (30 Tage)
input int    InpSigmaMinWerte  = 30000;   // mindestens so viele Renditen vor dem ersten Trade

input group "Risiko"
input double InpNotStopProzent = 0.0;     // Notfall-Stop in % unter Einstieg (0 = keiner; Paket: keiner)
input double InpRisikoProzent  = 0.5;     // Risiko je Trade in % vom Konto bis zum Notfall-Stop
input double InpNotionalProzent= 40.0;    // (x2) nur ohne Stop: Positionswert in % vom Konto
input double InpMaxSpreadProz  = 0.15;    // kein Einstieg, wenn Spread > x % vom Kurs

input group "Sonstiges"
input ulong  InpMagic          = 20261293; // Magic Number (ETH-Paket)
input int    InpSlippage       = 100;      // Max. Abweichung (Punkte)

CTrade   trade;
double   buf[];                 // Ringpuffer der 1-Min-Log-Renditen
int      bPos = 0, bCnt = 0;
double   s1 = 0, s2 = 0;
datetime letzteKerze = 0;       // zuletzt verarbeitete (geschlossene) M1-Kerze
datetime sperreBis = 0;         // nach Ausstieg: kein Einstieg in derselben Minute
int      seitNeuberechnung = 0;
string   meldung = "gestartet";
double   letztesZ = 0;

//+------------------------------------------------------------------+
void PufferNeu(double r)
{
   if(bCnt == InpSigmaMin) { double alt = buf[bPos]; s1 -= alt; s2 -= alt * alt; }
   else bCnt++;
   buf[bPos] = r; s1 += r; s2 += r * r; bPos = (bPos + 1) % InpSigmaMin;
   if(++seitNeuberechnung >= 20000)                                  // Rundungsfehler der laufenden Summen begrenzen
   {
      seitNeuberechnung = 0; s1 = 0; s2 = 0;
      for(int i = 0; i < bCnt; i++) { int k = (bPos - 1 - i + InpSigmaMin) % InpSigmaMin; s1 += buf[k]; s2 += buf[k] * buf[k]; }
   }
}
double StdAbw()
{
   if(bCnt < MathMax(InpSigmaMinWerte, 2)) return 0;
   double v = (s2 - s1 * s1 / bCnt) / (bCnt - 1);
   return v > 0 ? MathSqrt(v) : 0;
}
bool MeinePosition(ulong &tk)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic) { tk = t; return true; }
   }
   return false;
}
// z der geschlossenen Kerze mit Zeit t und Schluss c (Std. VOR Aufnahme dieser Minute, wie im Test)
double ZWert(datetime t, double c)
{
   double sd = StdAbw();
   if(sd <= 0) return 0;
   int sh = iBarShift(_Symbol, PERIOD_M1, t - InpFensterMin * 60, true);
   if(sh < 0) return 0;                                              // Kerze 60 Min vorher fehlt -> kein Signal
   double c0 = iClose(_Symbol, PERIOD_M1, sh);
   if(c0 <= 0 || c <= 0) return 0;
   return (MathLog(c) - MathLog(c0)) / (MathSqrt((double)InpFensterMin) * sd);
}
double Lots(double preis)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   double eq = AccountInfoDouble(ACCOUNT_EQUITY), v = 0;
   if(InpNotStopProzent > 0)
   {
      double sl = preis * (1 - InpNotStopProzent / 100.0), jeLot = 0;
      if(!OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 1.0, preis, sl, jeLot) || MathAbs(jeLot) <= 0) return 0;
      v = eq * InpRisikoProzent / 100.0 / MathAbs(jeLot);
   }
   else
   {
      double cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
      if(cs <= 0) return 0;
      v = eq * InpNotionalProzent / 100.0 / (preis * cs);
   }
   v = MathFloor(v / step + 1e-9) * step;
   if(v < mn) { meldung = StringFormat("Konto zu klein fuer Mindest-Lot %.2f - kein Trade", mn); return 0; }
   return NormalizeDouble(MathMin(v, mx), 2);
}
//+------------------------------------------------------------------+
int OnInit()
{
   if(InpSigmaMin < 1000 || InpFensterMin < 1 || InpHaltenMin < 1) return INIT_PARAMETERS_INCORRECT;
   ArrayResize(buf, InpSigmaMin); ArrayInitialize(buf, 0);
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(InpSlippage); trade.SetTypeFillingBySymbol(_Symbol);
   // Verlauf: geschlossene M1-Kerzen laden und Puffer fuellen
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, 1, InpSigmaMin + 500, r);
   if(n < InpSigmaMinWerte) PrintFormat("Krypto-Kapitulation: nur %d M1-Kerzen geladen (noetig >= %d) - 'Max. Balken im Chart' erhoehen; Signale erst spaeter", n, InpSigmaMinWerte);
   for(int i = 1; i < n; i++)
      if(r[i].time - r[i - 1].time == 60 && r[i].close > 0 && r[i - 1].close > 0) PufferNeu(MathLog(r[i].close) - MathLog(r[i - 1].close));
   if(n > 0) letzteKerze = r[n - 1].time;
   PrintFormat("Krypto-Kapitulation gestartet: %s | %d Renditen im Puffer | Schwelle z <= %.1f | halten %d Min | Notfall-Stop %.1f %% | Risiko %.2f %%",
               _Symbol, bCnt, InpZSchwelle, InpHaltenMin, InpNotStopProzent, InpRisikoProzent);
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   ulong tk;
   // 1) Ausstieg nach der Haltedauer
   if(MeinePosition(tk) && PositionSelectByTicket(tk))
   {
      datetime ein = (datetime)PositionGetInteger(POSITION_TIME);
      if(TimeCurrent() - ein >= InpHaltenMin * 60)
      {
         if(trade.PositionClose(tk)) { meldung = "Ausstieg nach " + IntegerToString(InpHaltenMin) + " Min"; sperreBis = iTime(_Symbol, PERIOD_M1, 0); }
         else Print("Krypto-Kapitulation: Schliessen fehlgeschlagen - ", trade.ResultRetcodeDescription());
      }
   }
   // 2) neue geschlossene M1-Kerzen verarbeiten (Reihenfolge wie im Test: z mit altem Puffer, dann Rendite aufnehmen)
   datetime t1 = iTime(_Symbol, PERIOD_M1, 1);
   if(t1 <= 0 || t1 == letzteKerze) { Anzeige(); return; }
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, letzteKerze, t1, r);
   for(int i = 0; i < n; i++)
   {
      if(r[i].time <= letzteKerze) continue;                         // bereits verarbeitete Kerze
      bool frisch = (r[i].time == t1);
      double z = ZWert(r[i].time, r[i].close); letztesZ = z;
      // Rendite zur Vorkerze aufnehmen
      int shPrev = iBarShift(_Symbol, PERIOD_M1, r[i].time - 60, true);
      if(shPrev >= 0) { double cp = iClose(_Symbol, PERIOD_M1, shPrev); if(cp > 0 && r[i].close > 0) PufferNeu(MathLog(r[i].close) - MathLog(cp)); }
      // Einstieg nur auf die frischeste Kerze
      if(frisch && z != 0 && z <= InpZSchwelle && !MeinePosition(tk) && iTime(_Symbol, PERIOD_M1, 0) > sperreBis)
      {
         double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
         if(bid > 0 && (ask - bid) / bid * 100.0 > InpMaxSpreadProz) { meldung = StringFormat("Signal z %.2f, aber Spread %.3f %% zu gross", z, (ask - bid) / bid * 100.0); Print(meldung); continue; }
         double lots = Lots(ask);
         if(lots <= 0) { Print("Krypto-Kapitulation: ", meldung); continue; }
         double sl = InpNotStopProzent > 0 ? NormalizeDouble(ask * (1 - InpNotStopProzent / 100.0), _Digits) : 0.0;
         if(trade.Buy(lots, _Symbol, 0.0, sl, 0.0, StringFormat("Kapitulation z%.1f", z)))
            meldung = StringFormat("KAUF %.2f Lot @ %.2f (z %.2f), Stop %.2f, raus in %d Min", lots, ask, z, sl, InpHaltenMin);
         else meldung = "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription();
         Print("Krypto-Kapitulation: ", meldung);
      }
   }
   letzteKerze = t1;
   Anzeige();
}
void Anzeige()
{
   Comment(StringFormat("Krypto-Kapitulation %s | Puffer %d/%d | Std 1-Min %.5f | letztes z %.2f (Schwelle %.1f)\n%s",
           _Symbol, bCnt, InpSigmaMin, StdAbw(), letztesZ, InpZSchwelle, meldung));
}
//+------------------------------------------------------------------+
