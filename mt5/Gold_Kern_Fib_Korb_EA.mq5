//+------------------------------------------------------------------+
//|                                     Gold_Kern_Fib_Korb_EA.mq5    |
//|  Umsetzung von pine/gold-kern-fib-korb-1m.pine fuer MetaTrader 5 |
//|                                                                  |
//|  Immer nur EIN Trade, danach wird das naechste Signal gesucht.   |
//|  Hoehere Prioritaet schliesst einen laufenden Trade niedrigerer: |
//|   1) COMEX-Ausbruch   Spanne 08:20-08:50 New York, erster M1-    |
//|      Schluss ausserhalb bis 10:50, Trend 5/5, Stop andere Seite, |
//|      Ziel 3R.                                                    |
//|   2) News 10:00       Tick-Volumen der 10:00-Kerze > 4x Median   |
//|      der 5 Minuten davor, Richtung 10:00-10:05, Trend >= 3.      |
//|      Stop Reaktionsspanne, halten bis Tagesschluss.              |
//|   3) FOMC 14:00       Termine unten, Richtung 14:00-14:15, nicht |
//|      gegen den Trend, Stop Reaktionsspanne, halten.              |
//|   4) Fibonacci 30m    Impuls >= 2 ATR (gleicher Tag, Signal       |
//|      08-12 Uhr NY), Einstieg bei 61,8 % in Richtung 4h-Trend,    |
//|      Stop-Abstand bis 100 % (+3 Ticks), Ziel 2R.                 |
//|   5) Trendkorb        Netto-Signal 60m >= 5 -> Long, Stop 3 ATR,  |
//|      raus wenn Signal < 5. Nach Stop erst wieder bei neuem Signal.|
//|  Tagesschluss 16:10 New York, bis 18:00 kein neuer Einstieg.     |
//|                                                                  |
//|  Backtest (MGC-Future, 2021-2026): PF 1,24, +150 R, max. DD 21,7 R|
//|  Auf XAUUSD (CFD) weichen Spread, Tick-Volumen und Swap ab.      |
//|  Symbol XAUUSD, beliebiger Chart-Zeitrahmen (EA nutzt M1/M30/H1/H4)|
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property description "Gold: COMEX-Ausbruch, News 10:00, FOMC, Fibonacci 30m, Trendkorb - immer 1 Trade. Nur fuer Demo/Test."

#include <Trade/Trade.mqh>

input group "Risiko"
input double InpRiskUSD   = 100;   // Risiko je Trade in $
input double InpMaxLots   = 0.5;   // Hoechstens so viele Lots (0.1 Lot = 1 MGC)
input bool   InpMinLot    = true;  // Wenn Risiko < 1 Mindestlot: trotzdem Mindestlot handeln (false = auslassen)
input double InpMinStop   = 1.0;   // Min. Stop-Abstand (Preis, z. B. 1.0 $)
input double InpTick      = 0.1;   // "Tick" wie beim MGC-Future (Puffer 2-3 Ticks)

input group "Strategien"
input bool   InpComex     = true;  // 1) COMEX-Ausbruch
input bool   InpNews      = true;  // 2) News 10:00
input bool   InpFomc      = true;  // 3) FOMC 14:00
input bool   InpFib       = true;  // 4) Fibonacci 30m
input bool   InpKorb      = true;  // 5) Trendkorb-Trades
input string InpFomcTage  = "2026-10-28,2026-12-09,2027-01-27,2027-03-17,2027-04-28,2027-06-09,2027-07-28,2027-09-15,2027-10-27,2027-12-08"; // FOMC-Tage (JJJJ-MM-TT)

input group "Zeit (New York wird aus der Serverzeit berechnet)"
input int    InpZeitModus = 1;     // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int    InpGMTOffset = 2;     // fester Offset der Serverzeit zu GMT (nur Modus 2)
input int    InpFlatNY    = 1610;  // Tagesschluss (HHMM New York)

input group "Sonstiges"
input ulong  InpMagic     = 20260925; // Magic Number
input int    InpSlippage  = 50;       // Max. Abweichung (Punkte)
input bool   InpZeichnen  = true;     // Spanne und Fibonacci-Limit einzeichnen

// ------------------------------------------------------------------ Konstanten wie im Backtest
#define ORB_START 500     // 08:20
#define ORB_LEN   30
#define ORB_FENST 120
#define ORB_CRV   3.0
#define ORB_TREND 5
#define NEWS_TREND 3
#define KORB_AB   5
#define KORB_ATR  3.0
#define FIB_TIEFE 0.618
#define FIB_CRV   2.0

enum TYP { T_KEIN = 0, T_COMEX = 1, T_NEWS = 2, T_FOMC = 3, T_FIB = 4, T_KORB = 5 };
string TYPNAME[6] = {"keiner", "COMEX", "News", "FOMC", "Fib", "Korb"};

CTrade   trade;
int      aktTyp   = T_KEIN;
bool     selbstZu = false;
// Trend-Cache (letzte fertige H1-Kerze)
datetime h1Zeit = 0;
double   gG = 0, gZ = 0, gK50 = 0, gMs = 0, gE4 = 0, atr60 = 0, trend = 0, netto = 0;
// Korb-Sperre nach Stop
bool     sperrAn = false;
double   sperrWert = 0;
// Fibonacci-Setup
datetime m30Zeit = 0;
int      pDir = 0;
double   pX = 0, pAbs = 0;
// Anzeige
datetime m1Zeit = 0;
double   orH = 0, orL = 0;
bool     newsHeute = false, fomcHeute = false;
string   letzteMeldung = "gestartet";

//+------------------------------------------------------------------+ Zeit
datetime NterSonntag(int jahr, int monat, int n)
{
   MqlDateTime s; s.year = jahr; s.mon = monat; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   datetime t = StructToTime(s);
   MqlDateTime d; TimeToStruct(t, d);
   int ersterSo = 1 + (7 - d.day_of_week) % 7;
   s.day = ersterSo + 7 * (n - 1);
   return StructToTime(s);
}
bool USSommer(datetime utc)
{
   MqlDateTime d; TimeToStruct(utc, d);
   datetime a = NterSonntag(d.year, 3, 2) + 7 * 3600;   // 2. So im Maerz, 02:00 NY = 07:00 UTC
   datetime e = NterSonntag(d.year, 11, 1) + 6 * 3600;  // 1. So im Nov, 02:00 NY = 06:00 UTC
   return utc >= a && utc < e;
}
int ServerOffset(datetime server)
{
   if(InpZeitModus == 0) return (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
   if(InpZeitModus == 2) return InpGMTOffset;
   return USSommer(server - 2 * 3600) ? 3 : 2;
}
datetime NY(datetime server)
{
   datetime utc = server - ServerOffset(server) * 3600;
   return utc - (USSommer(utc) ? 4 : 5) * 3600;
}
int NyMin(datetime server) { long n = (long)NY(server); return (int)((n % 86400) / 60); }
int TagId(datetime server) { return (int)(((long)NY(server) + 6 * 3600) / 86400); }   // Handelstag beginnt 18:00 NY
string NyDatum(datetime server)
{
   string d = StringSubstr(TimeToString(NY(server), TIME_DATE), 0, 10);   // JJJJ.MM.TT
   StringReplace(d, ".", "-");
   return d;
}

//+------------------------------------------------------------------+ Hilfen
double Sgn(double x) { return x > 0 ? 1.0 : (x < 0 ? -1.0 : 0.0); }
void EMA(const double &src[], int n, double &out[])
{
   int N = ArraySize(src); ArrayResize(out, N);
   if(N == 0) return;
   double a = 2.0 / (n + 1.0); out[0] = src[0];
   for(int i = 1; i < N; i++) out[i] = a * src[i] + (1 - a) * out[i - 1];
}
double SMA(const double &x[], int i, int n)
{
   if(i - n + 1 < 0) return EMPTY_VALUE;
   double s = 0; for(int k = i - n + 1; k <= i; k++) s += x[k];
   return s / n;
}
double TR(const MqlRates &r[], int i)
{
   if(i == 0) return r[i].high - r[i].low;
   return MathMax(r[i].high - r[i].low, MathMax(MathAbs(r[i].high - r[i - 1].close), MathAbs(r[i].low - r[i - 1].close)));
}
// Trend auf H4 an Zeitpunkt t (letzte fertige H4-Kerze): modus 0 = Schluss vs SMA50, 1 = Schluss vs EMA50 (+1/-1)
double TrendH4(datetime t, int modus)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_H4, 0, 400, r);
   if(n < 60) return 0;
   int k = -1;
   for(int i = n - 1; i >= 0; i--) if(r[i].time + 4 * 3600 <= t) { k = i; break; }
   if(k < 50) return 0;
   double c[]; ArrayResize(c, n); for(int i = 0; i < n; i++) c[i] = r[i].close;
   if(modus == 0) return Sgn(c[k] - SMA(c, k, 50));
   double e[]; EMA(c, 50, e);
   return c[k] > e[k] ? 1.0 : -1.0;
}

//+------------------------------------------------------------------+ Trend 60m + Korb
void BerechneTrend()
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_H1, 0, 1500, r);
   if(n < 260) return;
   int k = n - 2;                                   // letzte fertige H1-Kerze
   if(r[k].time == h1Zeit) return;
   h1Zeit = r[k].time;
   double c[]; ArrayResize(c, n); for(int i = 0; i < n; i++) c[i] = r[i].close;
   double e5[], e13[], e12[], e26[], m[], sg[];
   EMA(c, 5, e5); EMA(c, 13, e13); EMA(c, 12, e12); EMA(c, 26, e26);
   ArrayResize(m, n); for(int i = 0; i < n; i++) m[i] = e12[i] - e26[i];
   EMA(m, 9, sg);
   double k50 = 0, k20 = 0;
   for(int t = 1; t <= k; t++)
   {
      if(t >= 50)
      {
         double hi = c[t - 1], lo = c[t - 1];
         for(int q = t - 50; q < t; q++) { hi = MathMax(hi, c[q]); lo = MathMin(lo, c[q]); }
         k50 = c[t] <= lo ? -1 : (c[t] >= hi ? 1 : k50);
      }
      if(t >= 20)
      {
         double hi = c[t - 1], lo = c[t - 1];
         for(int q = t - 20; q < t; q++) { hi = MathMax(hi, c[q]); lo = MathMin(lo, c[q]); }
         k20 = c[t] <= lo ? -1 : (c[t] >= hi ? 1 : k20);
      }
   }
   double s50 = SMA(c, k, 50);
   gG   = Sgn(s50 - SMA(c, k, 200));
   gZ   = Sgn(SMA(c, k, 10) - s50);
   gK50 = k50;
   gMs  = Sgn(m[k] - sg[k]);
   double st = Sgn(c[k] - s50) + gMs + k20 + Sgn(c[k] / c[k - 16] - 1) + Sgn(e5[k] - e13[k]);
   double e  = st >= 4 ? 1 : (st <= -4 ? -1 : 0);
   double t4 = TrendH4(r[k].time + 3600, 0);
   gE4  = (e == t4) ? e : 0;
   double s[5];
   s[0] = gG; s[1] = gZ; s[2] = gK50; s[3] = gMs; s[4] = gE4;
   trend = 0; netto = 0;
   for(int i = 0; i < 5; i++) { trend += s[i]; netto += s[i] + MathMax(s[i], 0.0); }
   double a = 0; for(int i = k - 13; i <= k; i++) a += TR(r, i);
   atr60 = a / 14.0;
}

//+------------------------------------------------------------------+ Fibonacci 30m
void BerechneFib()
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M30, 0, 600, r);
   if(n < 60) return;
   int i = n - 2;                                   // letzte fertige M30-Kerze
   if(r[i].time == m30Zeit) return;
   m30Zeit = r[i].time;
   int letztL = -1, letztH = -1, sigDir = 0;
   double sX = 0, sAbs = 0;
   for(int t = 6; t <= i; t++)
   {
      int j = t - 3;
      bool ph = true, pl = true;
      for(int q = j - 3; q <= j + 3; q++) { if(r[q].high > r[j].high) ph = false; if(r[q].low < r[j].low) pl = false; }
      if(pl) letztL = j;
      if(ph) letztH = j;
      if(t != i) continue;
      int nym = NyMin(r[i].time);
      if(nym < 8 * 60 || nym >= 12 * 60) continue;
      double a = 0; for(int q = i - 13; q <= i; q++) a += TR(r, q); a /= 14.0;
      double puf = 3 * InpTick;
      if(ph && letztL >= 0 && letztL < j && TagId(r[letztL].time) == TagId(r[i].time))
      {
         double lo = r[letztL].low, hi = r[j].high, rng = hi - lo;
         if(rng >= 2 * a) { sigDir = 1; sX = hi - FIB_TIEFE * rng; sAbs = sX - (lo - puf); }
      }
      if(pl && letztH >= 0 && letztH < j && TagId(r[letztH].time) == TagId(r[i].time))
      {
         double lo = r[j].low, hi = r[letztH].high, rng = hi - lo;
         if(rng >= 2 * a) { sigDir = -1; sX = lo + FIB_TIEFE * rng; sAbs = (hi + puf) - sX; }  // Short hat Vorrang (wie im Backtest)
      }
   }
   if(sigDir == 0 || !InpFib || aktTyp == T_FIB) return;
   if(TrendH4(r[i].time + 1800, 1) != sigDir) return;
   if(sAbs < InpMinStop) return;
   pDir = sigDir; pX = sX; pAbs = sAbs;
   letzteMeldung = StringFormat("Fibonacci-Setup %s @ %.2f", pDir > 0 ? "Long" : "Short", pX);
   if(InpZeichnen)
   {
      ObjectDelete(0, "FibLimit");
      ObjectCreate(0, "FibLimit", OBJ_HLINE, 0, 0, pX);
      ObjectSetInteger(0, "FibLimit", OBJPROP_COLOR, clrDodgerBlue);
      ObjectSetInteger(0, "FibLimit", OBJPROP_STYLE, STYLE_DASH);
   }
}

//+------------------------------------------------------------------+ M1-Signale (COMEX, News, FOMC)
// Rueckgabe: Prioritaet 1-3 mit Richtung und Stop-Abstand, 9 = nichts
int MarktSignal(int &richt, double &abst)
{
   richt = 0; abst = 0;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, 0, 1600, r);
   if(n < 100) return 9;
   int k = n - 2;                                   // gerade fertig gewordene M1-Kerze
   int heute = TagId(r[k].time), km = NyMin(r[k].time);
   // Kerzen des heutigen Handelstags
   int von = k; while(von > 0 && TagId(r[von - 1].time) == heute) von--;
   // ---- COMEX-Spanne
   double H = -1, L = 1e12; int cnt = 0;
   for(int t = von; t <= k; t++) { int mm = NyMin(r[t].time); if(mm >= ORB_START && mm < ORB_START + ORB_LEN) { H = MathMax(H, r[t].high); L = MathMin(L, r[t].low); cnt++; } }
   orH = cnt > 0 ? H : 0; orL = cnt > 0 ? L : 0;
   int prio = 9;
   if(InpComex && cnt >= ORB_LEN - 1 && km >= ORB_START + ORB_LEN && km < ORB_START + ORB_LEN + ORB_FENST)
   {
      int erster = -1;
      for(int t = von; t <= k; t++) { int mm = NyMin(r[t].time); if(mm >= ORB_START + ORB_LEN && mm < ORB_START + ORB_LEN + ORB_FENST && (r[t].close > H || r[t].close < L)) { erster = t; break; } }
      if(erster == k)
      {
         int d = r[k].close > H ? 1 : -1;
         double ds = d > 0 ? r[k].close - L + 2 * InpTick : H - r[k].close + 2 * InpTick;
         if(d * trend >= ORB_TREND && ds >= InpMinStop) { richt = d; abst = ds; prio = 1; }
      }
   }
   // ---- News 10:00
   newsHeute = false;
   double v[]; int nv = 0; double v10 = -1, vor = 0, nH = -1, nL = 1e12; bool vorDa = false;
   for(int t = von; t <= k; t++)
   {
      int mm = NyMin(r[t].time);
      if(mm >= 595 && mm < 600) { ArrayResize(v, nv + 1); v[nv++] = (double)r[t].tick_volume; }
      if(mm == 599) { vor = r[t].close; vorDa = true; }
      if(mm == 600) v10 = (double)r[t].tick_volume;
      if(mm >= 600 && mm < 605) { nH = MathMax(nH, r[t].high); nL = MathMin(nL, r[t].low); }
   }
   if(nv > 0 && v10 >= 0)
   {
      ArraySort(v); double med = nv % 2 == 1 ? v[nv / 2] : 0.5 * (v[nv / 2 - 1] + v[nv / 2]);
      newsHeute = v10 > 4 * MathMax(med, 1.0);
   }
   if(prio == 9 && InpNews && newsHeute && km == 604 && vorDa)
   {
      int d = (int)Sgn(r[k].close - vor);
      double ds = d > 0 ? r[k].close - nL + 2 * InpTick : nH - r[k].close + 2 * InpTick;
      if(d != 0 && d * trend >= NEWS_TREND && ds >= InpMinStop) { richt = d; abst = ds; prio = 2; }
   }
   // ---- FOMC 14:00
   fomcHeute = StringFind(InpFomcTage, NyDatum(r[k].time)) >= 0;
   if(prio == 9 && InpFomc && fomcHeute && km == 854)
   {
      double fv = 0, fH = -1, fL = 1e12; bool da = false;
      for(int t = von; t <= k; t++)
      {
         int mm = NyMin(r[t].time);
         if(mm == 839) { fv = r[t].close; da = true; }
         if(mm >= 840 && mm < 855) { fH = MathMax(fH, r[t].high); fL = MathMin(fL, r[t].low); }
      }
      int d = (int)Sgn(r[k].close - fv);
      double ds = d > 0 ? r[k].close - fL + 2 * InpTick : fH - r[k].close + 2 * InpTick;
      if(da && d != 0 && d * trend >= 0 && ds >= InpMinStop) { richt = d; abst = ds; prio = 3; }
   }
   // Spanne zeichnen
   if(InpZeichnen && cnt > 0 && km >= ORB_START)
   {
      datetime t0 = r[k].time - (datetime)((km - ORB_START) * 60);
      string nm = "Spanne_" + IntegerToString(heute);
      if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_RECTANGLE, 0, t0, H, t0 + (ORB_LEN + ORB_FENST) * 60, L);
      ObjectSetDouble(0, nm, OBJPROP_PRICE, 0, H); ObjectSetDouble(0, nm, OBJPROP_PRICE, 1, L);
      ObjectSetInteger(0, nm, OBJPROP_COLOR, clrOrange); ObjectSetInteger(0, nm, OBJPROP_FILL, true); ObjectSetInteger(0, nm, OBJPROP_BACK, true);
   }
   return prio;
}

//+------------------------------------------------------------------+ Positionen
bool MeinePosition(ulong &ticket, int &richt)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      ticket = tk;
      richt = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      return true;
   }
   return false;
}
void SchliesseAlle(string grund)
{
   selbstZu = true;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(!trade.PositionClose(tk)) Print("Schliessen fehlgeschlagen: ", trade.ResultRetcodeDescription());
   }
   aktTyp = T_KEIN;
   letzteMeldung = "geschlossen: " + grund;
}
double Lots(double abst, bool kauf)
{
   double preis = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double stopPreis = kauf ? preis - abst : preis + abst, v = 0;
   if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, stopPreis, v) || v >= 0) return 0;
   double proLot = -v;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double lots = MathFloor(InpRiskUSD / proLot / step) * step;
   if(lots < mn) lots = InpMinLot ? mn : 0;
   return MathMin(lots, InpMaxLots);
}
bool Eroeffne(int typ, int richt, double abst, double zielR)
{
   bool kauf = richt > 0;
   double lots = Lots(abst, kauf);
   if(lots <= 0) { letzteMeldung = TYPNAME[typ] + ": Risiko fuer Mindestlot zu gross, ausgelassen"; return false; }
   double preis = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sl = NormalizeDouble(preis - richt * abst, _Digits);
   double tp = zielR > 0 ? NormalizeDouble(preis + richt * zielR * abst, _Digits) : 0.0;
   bool ok = kauf ? trade.Buy(lots, _Symbol, 0.0, sl, tp, TYPNAME[typ]) : trade.Sell(lots, _Symbol, 0.0, sl, tp, TYPNAME[typ]);
   if(!ok) { Print(TYPNAME[typ], " Einstieg fehlgeschlagen: ", trade.ResultRetcodeDescription()); return false; }
   aktTyp = typ; selbstZu = false;
   letzteMeldung = StringFormat("%s %s %.2f Lot, SL %.2f%s", TYPNAME[typ], kauf ? "Long" : "Short", lots, sl, tp > 0 ? StringFormat(", TP %.2f", tp) : "");
   return true;
}

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   ulong tk; int d;
   if(MeinePosition(tk, d))                        // Neustart mit offener Position: Typ aus dem Kommentar
   {
      string c = PositionGetString(POSITION_COMMENT);
      for(int i = 1; i <= 5; i++) if(StringFind(c, TYPNAME[i]) >= 0) aktTyp = i;
      if(aktTyp == T_KEIN) aktTyp = T_KORB;
   }
   if(InpZeitModus == 0 && MQLInfoInteger(MQL_TESTER))
      Print("ACHTUNG: Zeitmodus 0 funktioniert im Strategietester nicht (GMT = Serverzeit). Modus 1 oder 2 verwenden.");
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); ObjectDelete(0, "FibLimit"); }

//+------------------------------------------------------------------+
void OnTick()
{
   datetime jetzt = TimeCurrent();
   ulong tk; int richt = 0;
   bool offen = MeinePosition(tk, richt);
   // Position durch SL/TP beendet?
   if(!offen && aktTyp != T_KEIN)
   {
      if(aktTyp == T_KORB && !selbstZu) { sperrAn = true; sperrWert = netto; }
      letzteMeldung = TYPNAME[aktTyp] + " beendet (SL/TP)";
      aktTyp = T_KEIN;
   }
   if(offen && aktTyp == T_KEIN) aktTyp = T_KORB;

   // Tagesschluss
   int nm = NyMin(jetzt);
   int cut = (InpFlatNY / 100) * 60 + InpFlatNY % 100;
   if(nm >= cut && nm < 18 * 60)
   {
      if(offen) SchliesseAlle("Tagesschluss");
      pDir = 0; ObjectDelete(0, "FibLimit");
      Anzeige(); return;
   }

   // Neue Minute: Trend, Fibonacci, Markt-Signale, Korb
   datetime m1 = iTime(_Symbol, PERIOD_M1, 0);
   if(m1 != m1Zeit)
   {
      m1Zeit = m1;
      BerechneTrend();
      BerechneFib();
      if(sperrAn && netto != sperrWert) sperrAn = false;
      int mDir; double mAbs;
      int mPrio = MarktSignal(mDir, mAbs);
      int cur = offen ? aktTyp : 9;
      if(mPrio < cur)
      {
         if(offen) SchliesseAlle("Vorrang " + TYPNAME[mPrio]);
         Eroeffne(mPrio, mDir, mAbs, mPrio == T_COMEX ? ORB_CRV : 0.0);
      }
      else
      {
         int wunsch = (InpKorb && atr60 > 0 && netto >= KORB_AB) ? 1 : 0;
         if(offen && aktTyp == T_KORB && wunsch != richt) { SchliesseAlle("Korb-Signal weg"); offen = false; }
         if(!offen && aktTyp == T_KEIN && wunsch != 0 && !sperrAn) Eroeffne(T_KORB, 1, KORB_ATR * atr60, 0.0);
      }
      offen = MeinePosition(tk, richt);
   }

   // Fibonacci: Limit-Preis erreicht?
   if(pDir != 0)
   {
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      bool erreicht = pDir > 0 ? ask <= pX : bid >= pX;
      if(erreicht)
      {
         int dirF = pDir; pDir = 0; ObjectDelete(0, "FibLimit");
         if(!offen || aktTyp == T_KORB)
         {
            if(offen) SchliesseAlle("Fibonacci uebernimmt");
            Eroeffne(T_FIB, dirF, pAbs, FIB_CRV);
         }
         // sonst: blockiert durch hoehere Prioritaet -> Setup verfaellt (wie im Backtest)
      }
   }
   Anzeige();
}

//+------------------------------------------------------------------+
void Anzeige()
{
   string pf = pDir == 0 ? "nein" : StringFormat("%s @ %.2f", pDir > 0 ? "Long" : "Short", pX);
   double lotWert = 0;
   if(atr60 <= 0 || !OrderCalcProfit(ORDER_TYPE_BUY, _Symbol, 0.1, 1000.0, 1000.0 - KORB_ATR * atr60, lotWert))
      lotWert = 0;
   Comment(StringFormat(
      "GOLD KERN+FIB+KORB   (New York %s)\n"
      "Netto %.0f/10 | Trend %.0f/5   [GC %.0f  MA %.0f  Donch %.0f  MACD %.0f  Abst.4h %.0f]\n"
      "COMEX-Spanne heute: %s\n"
      "News 10:00 heute: %s   FOMC heute: %s\n"
      "Fibonacci-Limit wartet: %s\n"
      "Aktueller Trade: %s   Korb-Stop je 0.1 Lot: %.0f $%s\n"
      "Letzte Meldung: %s",
      TimeToString(NY(TimeCurrent()), TIME_DATE | TIME_MINUTES),
      netto, trend, gG, gZ, gK50, gMs, gE4,
      orH > 0 ? StringFormat("%.2f - %.2f", orL, orH) : "-",
      newsHeute ? "ja" : "nein", fomcHeute ? "ja" : "nein",
      pf, TYPNAME[aktTyp], -lotWert, sperrAn ? " (Korb gesperrt bis neues Signal)" : "",
      letzteMeldung));
}
//+------------------------------------------------------------------+
