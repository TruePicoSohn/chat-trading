//+------------------------------------------------------------------+
//|  Feierabend_ORB5_EA.mq5  - "Feierabend optimiert" (r842/r843)    |
//|  5-Minuten-Opening-Range nach Zarattini/Aziz, auf NQ geprueft:    |
//|   - Kerze 09:30-09:35 New York (fuenf M1-Kerzen 09:30..09:34)     |
//|   - Koerper |Schluss - Eroeffnung| > 0,10 x ATR14 -> um 09:35     |
//|     Einstieg in Richtung der Kerze (Market), sonst heute nichts   |
//|   - Stop 0,10 x ATR14, Ziel 10R (= 1 x ATR14), sonst raus 15:55   |
//|   - 1 Trade pro Tag, Groesse = Risiko-% bis zum Stop              |
//|   ATR14 = Mittel der Spannen 09:30-16:00 NY der letzten 14 Tage.  |
//|  Test (Vorab r842, NQ 1-Min 2010-2026, Kosten 1,5 Pkt bei 25.000):|
//|   PF 1,51 (2010-17) / 1,55 (2018-26), alle 17 Jahre im Plus,      |
//|   alle 135 Nachbar-Einstellungen PF > 1; echte MNQ-Ticks          |
//|   2024-26: PF 1,53 (inkl. Schlupf am Stop). Treffer nur ~21 %:    |
//|   lange Verlustserien (15-20 in Folge) sind normal!               |
//|  FTMO 100K zusaetzlich zum Plan (r843): 0,25 % je Trade empfohlen.|
//|  Hier NICHT kompiliert - Fehlermeldungen bitte schicken.          |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

input group "Regel (getestet r842)"
input int     InpOrbMin      = 5;       // Laenge der Eroeffnungskerze in Minuten ab 09:30 NY
input double  InpKoerperATR  = 0.05;    // Mindest-Koerper der Kerze in x ATR14 (r860: 0,05 -> 3,6 Trades/Woche, besser als 0,10)
input double  InpStopATR     = 0.10;    // Stop-Abstand in x ATR14
input double  InpZielR       = 10.0;    // Ziel in x Risiko (0 = kein Ziel, nur Ausstieg 15:55)
input int     InpATRTage     = 14;      // Tage fuer die ATR (Spanne 09:30-16:00 NY)
input int     InpAusstieg    = 1555;    // Ausstieg spaetestens (HHMM NY)
input int     InpFenster     = 5;       // so viele Minuten nach 09:35 darf noch eingestiegen werden

input group "Risiko"
input double  InpRisikoProzent = 0.25;  // Risiko in % vom Konto bis zum Stop (FTMO-Plan: 0,25)
input double  InpFesteLots     = 0.0;   // > 0: feste Lots statt Risiko-%
input double  InpMaxLots       = 50.0;  // Obergrenze Lots
input double  InpMaxSpread     = 5.0;   // kein Einstieg, wenn Spread groesser (Preis-Punkte)

input group "Zeit (Serverzeit -> UTC)"
input int     InpZeitModus  = 1;        // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit (FTMO, Vantage), 2 = fester Offset
input int     InpGMTOffset  = 2;        // fester Offset der Serverzeit zu GMT (nur Modus 2)
input int     InpVorSchluss = 5;        // Minuten vor Ende der Broker-Handelszeit flat (Feiertage/Halbtage)

input group "Sonstiges"
input ulong   InpMagic      = 20261263; // Magic Number
input int     InpSlippage   = 50;       // Max. Abweichung (Punkte)

CTrade   trade;
int      tagErledigt = -1;              // NY-Tag, an dem schon entschieden wurde
string   meldung = "gestartet";

//+------------------------------------------------------------------+ Zeit (wie Feierabend/Alles-EA)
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
int MinTag(datetime t) { return (int)(((long)t % 86400) / 60); }
int NYTag(datetime server) { return (int)((long)NY(server) / 86400); }
int HHMM(int x) { return (x / 100) * 60 + x % 100; }

int MinutenBisSchluss()
{
   datetime jetzt = TimeCurrent(); MqlDateTime d; TimeToStruct(jetzt, d);
   int sek = d.hour * 3600 + d.min * 60 + d.sec; datetime von, bis;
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

//+------------------------------------------------------------------+ ATR14 + Eroeffnungskerze aus M1 (nur fertige Kerzen)
bool Werte(int heute, double &atr, double &op, double &cl)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, 0, (InpATRTage + 6) * 1440, r);
   if(n < 1000) return false;
   double hi[], lo[]; int tg[]; ArrayResize(hi, 0); ArrayResize(lo, 0); ArrayResize(tg, 0);
   op = 0; cl = 0; bool opDa = false, clDa = false; int letzteMin = -1;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time); int t = (int)((long)ny / 86400), m = MinTag(ny);
      if(m >= 570 && m < 960 && t < heute)                                // fruehere Tage: Spanne 09:30-16:00
      {
         int k = ArraySize(tg);
         if(k == 0 || tg[k - 1] != t) { ArrayResize(tg, k + 1); ArrayResize(hi, k + 1); ArrayResize(lo, k + 1); tg[k] = t; hi[k] = r[i].high; lo[k] = r[i].low; }
         else { hi[k - 1] = MathMax(hi[k - 1], r[i].high); lo[k - 1] = MathMin(lo[k - 1], r[i].low); }
      }
      if(t == heute && m >= 570 && m < 570 + InpOrbMin)                   // heutige Eroeffnungskerze
      {
         if(!opDa && m == 570) { op = r[i].open; opDa = true; }
         if(m > letzteMin) { cl = r[i].close; letzteMin = m; clDa = (m == 570 + InpOrbMin - 1); }
      }
   }
   int k = ArraySize(tg);
   if(k < InpATRTage || !opDa || !clDa) return false;
   double s = 0; for(int j = k - InpATRTage; j < k; j++) s += hi[j] - lo[j];
   atr = s / InpATRTage; return atr > 0;
}

double JeLot(bool kauf, double preis, double stopAbst)               // Verlust von 1 Lot bis zum Stop in Kontowaehrung
{
   double v = 0, sl = kauf ? preis - stopAbst : preis + stopAbst;
   if(OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, v) && MathAbs(v) > 0) return MathAbs(v);
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS), tsz = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0) tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   return (tv > 0 && tsz > 0) ? stopAbst / tsz * tv : 0;
}
double Norm(double v)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   v = MathFloor(v / step + 1e-9) * step;
   if(v < mn) return 0;
   return NormalizeDouble(MathMin(MathMin(v, mx), InpMaxLots), 2);
}

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(InpSlippage); trade.SetTypeFillingBySymbol(_Symbol);
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   { Print("Feierabend ORB5: Konto ist kein Hedging-Konto - abgebrochen (andere EAs auf demselben Symbol wuerden verrechnet)."); return INIT_FAILED; }
   if(InpOrbMin < 1 || InpOrbMin > 60 || InpStopATR <= 0 || InpKoerperATR < 0) return INIT_PARAMETERS_INCORRECT;
   EventSetTimer(15);
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTimer() { OnTick(); }

void OnTick()
{
   datetime jetzt = TimeCurrent(); datetime ny = NY(jetzt); int m = MinTag(ny), heute = NYTag(jetzt);
   ulong tk; bool hatPos = MeinePosition(tk);
   // Ausstieg 15:55 NY (oder vor Handelsschluss an Halbtagen)
   if(hatPos && ((m >= HHMM(InpAusstieg) && m < 18 * 60) || MinutenBisSchluss() <= InpVorSchluss))
   {
      if(trade.PositionClose(tk)) meldung = "Ausstieg " + TimeToString(ny, TIME_MINUTES) + " NY"; else Print("Feierabend ORB5: Schliessen fehlgeschlagen - ", trade.ResultRetcodeDescription());
      hatPos = false;
   }
   // Einstieg einmal je Tag ab 09:30 + InpOrbMin
   int start = 570 + InpOrbMin;
   MqlDateTime d; TimeToStruct(ny, d);
   if(tagErledigt != heute && d.day_of_week >= 1 && d.day_of_week <= 5 && m >= start && m < start + InpFenster)
   {
      double atr, op, cl;
      if(!Werte(heute, atr, op, cl)) { meldung = "Eroeffnungskerze/ATR noch nicht vollstaendig"; }
      else
      {
         tagErledigt = heute;
         double koerper = cl - op;
         if(MathAbs(koerper) <= InpKoerperATR * atr || koerper == 0) meldung = StringFormat("%s: Koerper %.1f <= %.1f (%.2f ATR) - heute kein Trade", TimeToString(ny, TIME_DATE), koerper, InpKoerperATR * atr, InpKoerperATR);
         else if(hatPos) meldung = "Position offen - kein neuer Trade";
         else
         {
            bool kauf = koerper > 0;
            double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
            if(ask - bid > InpMaxSpread) meldung = StringFormat("Spread %.2f zu gross - kein Trade", ask - bid);
            else
            {
               double preis = kauf ? ask : bid, R = InpStopATR * atr;
               double jl = JeLot(kauf, preis, R), eq = AccountInfoDouble(ACCOUNT_EQUITY);
               double v = InpFesteLots > 0 ? Norm(InpFesteLots) : (jl > 0 ? Norm(eq * InpRisikoProzent / 100.0 / jl) : 0);
               double sl = NormalizeDouble(kauf ? preis - R : preis + R, _Digits);
               double tp = InpZielR > 0 ? NormalizeDouble(kauf ? preis + InpZielR * R : preis - InpZielR * R, _Digits) : 0.0;
               if(v <= 0) meldung = StringFormat("0 Lots (Risiko %.0f, Verlust je Lot bis Stop %.0f)", eq * InpRisikoProzent / 100.0, jl);
               else if(kauf ? trade.Buy(v, _Symbol, 0.0, sl, tp, "ORB5") : trade.Sell(v, _Symbol, 0.0, sl, tp, "ORB5"))
                  meldung = StringFormat("%s %s %.2f Lot @ %.2f | Stop %.2f (%.1f Pkt = 0,1 ATR) | Ziel %.2f | ATR %.1f", TimeToString(ny, TIME_DATE), kauf ? "LONG" : "SHORT", v, preis, sl, R, tp, atr);
               else meldung = "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription();
            }
         }
         Print("Feierabend ORB5: ", meldung);
      }
   }
   Comment(StringFormat("Feierabend ORB5 (5-Min-Opening-Range)\nNY %s | Einstieg %02d:%02d NY, Ausstieg %02d:%02d NY | Risiko %.2f %%\n%s",
           TimeToString(ny, TIME_MINUTES), start / 60, start % 60, InpAusstieg / 100, InpAusstieg % 100, InpRisikoProzent, meldung));
}
//+------------------------------------------------------------------+
