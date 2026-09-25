//+------------------------------------------------------------------+
//|  ZeitBots_EA.mq5                                                  |
//|  Zeit-Bots wie in den Pine-Skripten "... Zeit-Bots 1m":           |
//|  mehrere Bots je Markt, jeder in seinem Zeitfenster (Asien 18-02, |
//|  London 02-08, New York 08-16:10 NY). Je Symbol immer nur EIN     |
//|  Trade; ein Signal waehrend eines offenen Trades wird ausgelassen.|
//|  Jeder Bot: nur der erste Ausbruch des Tages zaehlt, Einstieg zum |
//|  Start der naechsten M1-Kerze. Tagesschluss 16:10 NY.             |
//|                                                                  |
//|  Einmal je Chart starten, "Markt" passend waehlen:                |
//|   Gold (XAUUSD/MGC): Asien 20:00, Asien 18:00, London 03:00,      |
//|        Crabel, COMEX 08:20, Initial Balance (Vormonats-VA)        |
//|   MES (US500/ES):    NYSE 5 min (+ Break-even ab 1R), NYSE 15 min |
//|   MNQ (NAS100/NQ):   London 03:00 30 min, Gap-Fill, Initial       |
//|        Balance (Vorwochen-VA)                                     |
//|   Oel (WTI/MCL):     Asien 18:00, NYSE 5 min, NYSE 15 min,        |
//|        Stretch 09:00 (Crabel alt: Standard aus)                   |
//|  Trend = 5 Signale auf H1 (wie Pine), mind. +3 bzw. -3.           |
//|                                                                  |
//|  Risiko: fest, dynamisch (Abstand von Hand) oder dynamisch        |
//|  automatisch (Abstand zur EOD-Verlustgrenze aus dem Konto).       |
//|  Dynamisch: Eval 15 % (100-400 $), Funded 8 % (100-300 $).        |
//|  Zuerst im Demokonto pruefen. Backtest-Zahlen stammen aus         |
//|  Futures-Daten; CFDs (Spread, Tick-Volumen) weichen ab.           |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

enum MARKT { M_GOLD = 0, M_MES = 1, M_MNQ = 2, M_OEL = 3 };
enum RMODUS { R_FEST = 0, R_DYN_HAND = 1, R_DYN_AUTO = 2 };

input group "Markt"
input MARKT  InpMarkt      = M_GOLD;   // Markt dieses Charts
input double InpTick       = 0;        // Tick (0 = Standard: Gold 0.1, MES/MNQ 0.25, Oel 0.01)
input double InpMinStop    = 0;        // Min. Stop-Abstand (0 = Standard: Gold 1.0, MES 2.25, MNQ 3.5, Oel 0.10)

input group "Risiko"
input RMODUS InpRModus     = R_DYN_AUTO; // Risiko-Modus
input bool   InpFunded     = false;    // Phase Funded (false = Eval)
input double InpAbstand    = 2000;     // Abstand zur Verlustgrenze $ (nur Modus "von Hand")
input double InpStartKap   = 50000;    // Startkapital des Kontos (Modus automatisch)
input double InpMaxVerlust = 2000;     // Max. Verlust EOD nachlaufend (Modus automatisch)
input double InpPctEval    = 15;       // Eval: % vom Abstand
input double InpPctFund    = 8;        // Funded: % vom Abstand
input double InpRMin       = 100;      // Risiko mind. $
input double InpRMaxEval   = 400;      // Eval: Risiko max. $
input double InpRMaxFund   = 300;      // Funded: Risiko max. $
input double InpFestR      = 150;      // Fester Betrag je Trade $
input double InpMaxLots    = 1.0;      // Hoechstens so viele Lots
input bool   InpMinLot     = true;     // Mindestlot handeln, wenn Risiko kleiner (false = auslassen)

input group "Bots (Reihenfolge = Vorrang)"
input bool   InpBot1       = true;     // Bot 1 (Gold: Asien 20:00 | MES: NYSE 5 | MNQ: London 03:00 | Oel: Asien 18:00)
input bool   InpBot2       = true;     // Bot 2 (Gold: Asien 18:00 | MES: NYSE 15 | MNQ: Gap-Fill | Oel: NYSE 5)
input bool   InpBot3       = true;     // Bot 3 (Gold: London 03:00 | Oel: NYSE 15)
input bool   InpBot4       = true;     // Bot 4 (Gold: Crabel | Oel: Stretch)
input bool   InpBot5       = true;     // Bot 5 (Gold: COMEX 08:20)
input bool   InpBot6       = false;    // Bot 6 (Oel: Crabel alt)
input bool   InpIB         = true;     // Initial Balance (Gold, MNQ)
input bool   InpBE5        = true;     // MES NYSE 5: Break-even ab 1R

input group "Zeit (New York wird aus der Serverzeit berechnet)"
input int    InpZeitModus  = 1;        // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int    InpGMTOffset  = 2;        // fester Offset der Serverzeit zu GMT (nur Modus 2)
input int    InpFlatNY     = 1610;     // Tagesschluss (HHMM New York)
input int    InpVorSchluss = 5;        // Minuten vor Ende der Broker-Handelszeit flat (falls vor 16:10 NY)

input group "Sonstiges"
input ulong  InpMagic      = 20260926; // Magic Number (je Chart verschieden, falls mehrere EAs auf einem Symbol)
input int    InpSlippage   = 50;       // Max. Abweichung (Punkte)
input bool   InpZeichnen   = true;     // Spannen und IB-Limit einzeichnen

//+------------------------------------------------------------------+ Bots
enum BTYP { B_ORB = 0, B_CRABEL = 1, B_GAP = 2, B_STRETCH = 3, B_CRABEL_OEL = 4 };
enum BFILT { F_ALLE = 0, F_RUHIG = 1, F_UNTER = 2 };
struct Bot
{
   string name; int typ; int start; int len; int fenster; int tmin; int filt; double crv; int zeit; bool be; bool an;
};
Bot    BOTS[];
double TICK = 0.1, MINSTOP = 1.0, VABIN = 1.0;
bool   HAT_IB = false, IB_MONAT = true;

void NeuBot(string nm, int typ, int start, int len, int fen, int tmin, int filt, double crv, int zeit, bool be, bool an)
{
   int n = ArraySize(BOTS); ArrayResize(BOTS, n + 1);
   BOTS[n].name = nm; BOTS[n].typ = typ; BOTS[n].start = start; BOTS[n].len = len; BOTS[n].fenster = fen; BOTS[n].tmin = tmin;
   BOTS[n].filt = filt; BOTS[n].crv = crv; BOTS[n].zeit = zeit; BOTS[n].be = be; BOTS[n].an = an;
}
void BotsAnlegen()
{
   ArrayResize(BOTS, 0);
   if(InpMarkt == M_GOLD)
   {
      TICK = 0.1; MINSTOP = 1.0; VABIN = 1.0; HAT_IB = true; IB_MONAT = true;
      NeuBot("Asien20", B_ORB, 1200, 30, 60, 3, F_RUHIG, 3.0, -1, false, InpBot1);
      NeuBot("Asien18", B_ORB, 1080, 60, 60, 3, F_UNTER, 3.0, -1, false, InpBot2);
      NeuBot("London",  B_ORB,  180, 15, 60, 3, F_RUHIG, 3.0, -1, false, InpBot3);
      NeuBot("Crabel",  B_CRABEL, 0, 0, 0,   3, F_RUHIG, 2.0, -1, false, InpBot4);
      NeuBot("COMEX",   B_ORB,  500, 15, 60, 3, F_RUHIG, 3.0, -1, false, InpBot5);
   }
   else if(InpMarkt == M_MES)
   {
      TICK = 0.25; MINSTOP = 2.25; HAT_IB = false;
      NeuBot("NYSE5",  B_ORB, 570,  5, 60, 3, F_ALLE,  3.0, -1, InpBE5, InpBot1);
      NeuBot("NYSE15", B_ORB, 570, 15, 60, 3, F_UNTER, 3.0, -1, false,  InpBot2);
   }
   else if(InpMarkt == M_MNQ)
   {
      TICK = 0.25; MINSTOP = 3.5; VABIN = 5.0; HAT_IB = true; IB_MONAT = false;
      NeuBot("London",  B_ORB, 180, 30, 60, 3, F_UNTER, 3.0, -1,  false, InpBot1);
      NeuBot("GapFill", B_GAP, 570,  0,  0, 0, F_RUHIG, 0.0, 720, false, InpBot2);
   }
   else
   {
      TICK = 0.01; MINSTOP = 0.10; HAT_IB = false;
      NeuBot("Asien18", B_ORB, 1080, 60, 60, 3, F_ALLE,  2.0, -1,  false, InpBot1);
      NeuBot("NYSE5",   B_ORB,  570,  5, 60, 3, F_RUHIG, 3.0, -1,  false, InpBot2);
      NeuBot("NYSE15",  B_ORB,  570, 15, 60, 3, F_RUHIG, 2.0, -1,  false, InpBot3);
      NeuBot("Stretch", B_STRETCH, 540, 0, 0, 3, F_RUHIG, 0.0, 870, false, InpBot4);
      NeuBot("CrabelOel", B_CRABEL_OEL, 480, 0, 0, 3, F_RUHIG, 2.0, -1, false, InpBot6);
   }
   if(InpTick > 0) TICK = InpTick;
   if(InpMinStop > 0) MINSTOP = InpMinStop;
}

//+------------------------------------------------------------------+ Zustand
CTrade   trade;
datetime m1Zeit = 0;
double   gG = 0, gZ = 0, gK50 = 0, gMs = 0, gE4 = 0, trend = 0;
datetime h1Zeit = 0;
// Vortag (aus M5)
bool     ruhig = false, unterSchnitt = false;
double   atr14 = 0, vH = 0, vL = 0, vSchluss = 0, stretch = 0;
int      statTag = -1;
// Position
string   botAkt = "";
double   aktAbs = 0;
int      zeitEnde = -1;
bool     beNutzen = false, beAn = false;
// Initial Balance
int      pDir = 0; double pX = 0, pAb = 0, pZi = 0; int pTag = -1; ulong pTicket = 0;
double   vaVah = 0, vaVal = 0; long vaKey = -1;
string   letzteMeldung = "gestartet";

//+------------------------------------------------------------------+ Zeit (wie Gold_Kern_Fib_Korb_EA)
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
   datetime a = NterSonntag(d.year, 3, 2) + 7 * 3600;
   datetime e = NterSonntag(d.year, 11, 1) + 6 * 3600;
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
long MonatKey(int tag) { MqlDateTime d; TimeToStruct((datetime)((long)tag * 86400), d); return (long)d.year * 12 + d.mon; }
long WochenKey(int tag) { return (long)MathFloor((tag - 2) / 7.0); }                       // Wochen Sa-Fr (Handelstage Mo-Fr)

// Minuten bis zum Ende der aktuellen Handelssitzung des Brokers (9999 = laeuft ueber Mitternacht weiter / unbekannt)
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
      if(t >= 86400)                                   // Sitzung bis Mitternacht: geht sie am Folgetag ab 00:00 weiter?
      {
         datetime v2, b2;
         if(SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)((d.day_of_week + 1) % 7), 0, v2, b2) && (int)v2 == 0) return 9999;
      }
      return (t - sek) / 60;
   }
   return 9999;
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
double TrendH4(datetime t)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_H4, 0, 400, r);
   if(n < 60) return 0;
   int k = -1;
   for(int i = n - 1; i >= 0; i--) if(r[i].time + 4 * 3600 <= t) { k = i; break; }
   if(k < 50) return 0;
   double c[]; ArrayResize(c, n); for(int i = 0; i < n; i++) c[i] = r[i].close;
   return Sgn(c[k] - SMA(c, k, 50));
}

//+------------------------------------------------------------------+ Trend 60m (5 Signale)
void BerechneTrend()
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_H1, 0, 1500, r);
   if(n < 260) return;
   int k = n - 2;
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
   double t4 = TrendH4(r[k].time + 3600);
   gE4   = (e == t4) ? e : 0;
   trend = gG + gZ + gK50 + gMs + gE4;
}

//+------------------------------------------------------------------+ Vortag aus M5: ruhig (NR7/Innenstab), unter Schnitt, ATR14, Schluss 16:00, Stretch
void BerechneVortag(int heute)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M5, 0, 8000, r);
   if(n < 500) return;
   int    tagA[]; double hA[], lA[], sA[], stA[]; int nt = 0;
   int    cur = -1; double H = 0, L = 0, S = 0, rO = 0, rH = 0, rL = 0; bool hatHL = false, hatO = false; double stTag = EMPTY_VALUE;
   for(int i = 0; i < n; i++)
   {
      int t = TagId(r[i].time), mm = NyMin(r[i].time);
      if(t != cur)
      {
         if(cur >= 0 && hatHL)
         {
            ArrayResize(tagA, nt + 1); ArrayResize(hA, nt + 1); ArrayResize(lA, nt + 1); ArrayResize(sA, nt + 1); ArrayResize(stA, nt + 1);
            tagA[nt] = cur; hA[nt] = H; lA[nt] = L; sA[nt] = S; stA[nt] = stTag; nt++;
         }
         cur = t; hatHL = false; hatO = false; S = 0; stTag = EMPTY_VALUE;
      }
      if(mm < 16 * 60 + 10)
      {
         if(!hatHL) { H = r[i].high; L = r[i].low; hatHL = true; }
         else { H = MathMax(H, r[i].high); L = MathMin(L, r[i].low); }
      }
      if(mm == 15 * 60 + 55) S = r[i].close;
      if(mm == 540) { rO = r[i].open; rH = r[i].high; rL = r[i].low; hatO = true; }
      else if(mm > 540 && mm < 870 && hatO) { rH = MathMax(rH, r[i].high); rL = MathMin(rL, r[i].low); }
      if(mm == 865 && hatO) stTag = MathMin(rH - rO, rO - rL);    // letzte 5-min-Kerze vor 14:30
   }
   // abgeschlossene Tage vor "heute"
   int last = -1;
   for(int i = nt - 1; i >= 0; i--) if(tagA[i] < heute) { last = i; break; }
   if(last < 1) return;
   vH = hA[last]; vL = lA[last]; vSchluss = sA[last];
   double rng = hA[last] - lA[last];
   bool innen = hA[last] < hA[last - 1] && lA[last] > lA[last - 1];
   bool nr7 = false;
   if(last >= 6) { nr7 = true; for(int q = last - 6; q < last; q++) if(hA[q] - lA[q] < rng) nr7 = false; }
   ruhig = nr7 || innen;
   unterSchnitt = innen;
   if(last >= 9) { double m = 0; for(int q = last - 9; q <= last; q++) m += hA[q] - lA[q]; unterSchnitt = unterSchnitt || rng < m / 10.0; }
   atr14 = 0;
   if(last >= 13) { double m = 0; for(int q = last - 13; q <= last; q++) m += hA[q] - lA[q]; atr14 = m / 14.0; }
   stretch = 0; int ns = 0; double ss = 0;
   for(int q = last; q >= 0 && ns < 10; q--) if(stA[q] != EMPTY_VALUE) { ss += stA[q]; ns++; }
   if(ns == 10) stretch = ss / 10.0;
   statTag = heute;
}

//+------------------------------------------------------------------+ Volumenprofil der Vorperiode (Gold: Vormonat aus M15, MNQ: Vorwoche aus M1)
void BerechneVA(int heute)
{
   long key = IB_MONAT ? MonatKey(heute) : WochenKey(heute);
   if(key == vaKey) return;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, IB_MONAT ? PERIOD_M15 : PERIOD_M1, 0, IB_MONAT ? 6000 : 12000, r);
   if(n < 100) return;
   long vor = key - 1;
   double lo = 1e12, hi = -1e12;
   for(int i = 0; i < n; i++)
   {
      int t = TagId(r[i].time); long k2 = IB_MONAT ? MonatKey(t) : WochenKey(t);
      if(k2 != vor) continue;
      double tp = (r[i].high + r[i].low + r[i].close) / 3.0;
      lo = MathMin(lo, tp); hi = MathMax(hi, tp);
   }
   if(hi < lo) return;
   int i0 = (int)MathRound(lo / VABIN), nb = (int)MathRound(hi / VABIN) - i0 + 1;
   double v[]; ArrayResize(v, nb); ArrayInitialize(v, 0);
   double tot = 0;
   for(int i = 0; i < n; i++)
   {
      int t = TagId(r[i].time); long k2 = IB_MONAT ? MonatKey(t) : WochenKey(t);
      if(k2 != vor) continue;
      int b = (int)MathRound((r[i].high + r[i].low + r[i].close) / 3.0 / VABIN) - i0;
      v[b] += (double)r[i].tick_volume; tot += (double)r[i].tick_volume;
   }
   int iP = 0; for(int b = 1; b < nb; b++) if(v[b] > v[iP]) iP = b;
   int a = iP, z = iP; double acc = v[iP];
   while(acc < 0.7 * tot && (a > 0 || z < nb - 1))
   {
      double va = a > 0 ? v[a - 1] : -1, vb = z < nb - 1 ? v[z + 1] : -1;
      if(va >= vb) { a--; acc += va; } else { z++; acc += vb; }
   }
   vaVah = (z + i0) * VABIN; vaVal = (a + i0) * VABIN; vaKey = key;
   if(InpZeichnen)
   {
      ObjectDelete(0, "VAH"); ObjectDelete(0, "VAL");
      ObjectCreate(0, "VAH", OBJ_HLINE, 0, 0, vaVah); ObjectSetInteger(0, "VAH", OBJPROP_COLOR, clrMediumPurple); ObjectSetInteger(0, "VAH", OBJPROP_STYLE, STYLE_DOT);
      ObjectCreate(0, "VAL", OBJ_HLINE, 0, 0, vaVal); ObjectSetInteger(0, "VAL", OBJPROP_COLOR, clrMediumPurple); ObjectSetInteger(0, "VAL", OBJPROP_STYLE, STYLE_DOT);
   }
}

//+------------------------------------------------------------------+ Risiko und Lots
double RisikoUSD()
{
   if(InpRModus == R_FEST) return InpFestR;
   double abst = InpAbstand;
   if(InpRModus == R_DYN_AUTO)
   {
      string g = "ZB_HOCH_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
      double hoch = GlobalVariableCheck(g) ? GlobalVariableGet(g) : InpStartKap;
      double grenze = MathMin(hoch - InpMaxVerlust, InpStartKap);
      abst = AccountInfoDouble(ACCOUNT_EQUITY) - grenze;
   }
   double pct = InpFunded ? InpPctFund : InpPctEval, mx = InpFunded ? InpRMaxFund : InpRMaxEval;
   return MathMax(InpRMin, MathMin(mx, pct / 100.0 * abst));
}
void MerkeTageshoch()      // EOD-Stand (16:10 NY) fuer die nachlaufende Verlustgrenze
{
   string g = "ZB_HOCH_" + IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   if(!GlobalVariableCheck(g) || bal > GlobalVariableGet(g)) GlobalVariableSet(g, MathMax(bal, InpStartKap));
}
double Lots(double abst, bool kauf, double preis)
{
   double stopPreis = kauf ? preis - abst : preis + abst, v = 0;
   if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, stopPreis, v) || v >= 0) return 0;
   double proLot = -v;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double lots = MathFloor(RisikoUSD() / proLot / step) * step;
   if(lots < mn) lots = InpMinLot ? mn : 0;
   return MathMin(lots, InpMaxLots);
}

//+------------------------------------------------------------------+ Positionen
bool MeinePosition(ulong &ticket, int &richt, double &offen, double &sl, double &tp)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      ticket = tk; richt = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      offen = PositionGetDouble(POSITION_PRICE_OPEN); sl = PositionGetDouble(POSITION_SL); tp = PositionGetDouble(POSITION_TP);
      return true;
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
   letzteMeldung = "geschlossen: " + grund;
}
void LoescheLimit()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i);
      if(tk == 0) continue;
      if(OrderGetString(ORDER_SYMBOL) != _Symbol || (ulong)OrderGetInteger(ORDER_MAGIC) != InpMagic) continue;
      trade.OrderDelete(tk);
   }
   pTicket = 0;
}
bool LimitOffen()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong tk = OrderGetTicket(i);
      if(tk == 0) continue;
      if(OrderGetString(ORDER_SYMBOL) == _Symbol && (ulong)OrderGetInteger(ORDER_MAGIC) == InpMagic) return true;
   }
   return false;
}
bool Eroeffne(const Bot &b, int richt, double abst, double zielAbst)
{
   bool kauf = richt > 0;
   double preis = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lots = Lots(abst, kauf, preis);
   if(lots <= 0) { letzteMeldung = b.name + ": Risiko fuer Mindestlot zu gross, ausgelassen"; return false; }
   double sl = NormalizeDouble(preis - richt * abst, _Digits);
   double tp = zielAbst > 0 ? NormalizeDouble(preis + richt * zielAbst, _Digits) : 0.0;
   bool ok = kauf ? trade.Buy(lots, _Symbol, 0.0, sl, tp, b.name) : trade.Sell(lots, _Symbol, 0.0, sl, tp, b.name);
   if(!ok) { Print(b.name, " Einstieg fehlgeschlagen: ", trade.ResultRetcodeDescription()); return false; }
   botAkt = b.name; aktAbs = abst; zeitEnde = b.zeit; beNutzen = b.be; beAn = false;
   letzteMeldung = StringFormat("%s %s %.2f Lot, SL %.2f%s", b.name, kauf ? "Long" : "Short", lots, sl, tp > 0 ? StringFormat(", TP %.2f", tp) : "");
   return true;
}

//+------------------------------------------------------------------+ Signale auf der gerade fertigen M1-Kerze
bool FilterOk(int filt) { return filt == F_ALLE || (filt == F_RUHIG && ruhig) || (filt == F_UNTER && unterSchnitt); }

// Eroeffnungsspanne [start, start+len), erster Schluss ausserhalb im Fenster; nur wenn das die Kerze k ist
bool OrbSignal(const MqlRates &r[], int von, int k, const Bot &b, int &d, double &ds, double &H, double &L)
{
   H = -1; L = 1e12; int cnt = 0;
   for(int t = von; t <= k; t++) { int mm = NyMin(r[t].time); if(mm >= b.start && mm < b.start + b.len) { H = MathMax(H, r[t].high); L = MathMin(L, r[t].low); cnt++; } }
   if(cnt < b.len - 1) return false;
   int e0 = b.start + b.len, e1 = e0 + b.fenster, km = NyMin(r[k].time);
   if(km < e0 || km >= e1) return false;
   for(int t = von; t <= k; t++)
   {
      int mm = NyMin(r[t].time);
      if(mm >= e0 && mm < e1 && (r[t].close > H || r[t].close < L))
      {
         if(t != k) return false;                      // erster Ausbruch war frueher
         d = r[k].close > H ? 1 : -1;
         ds = d > 0 ? r[k].close - L + 2 * TICK : H - r[k].close + 2 * TICK;
         return true;
      }
   }
   return false;
}
// erster Schluss ausserhalb [lo, hi] zwischen Minute a und b (heute); nur wenn das Kerze k ist
bool ErsterAusbruch(const MqlRates &r[], int von, int k, int a, int b, double hi, double lo, int &d)
{
   for(int t = von; t <= k; t++)
   {
      int mm = NyMin(r[t].time);
      if(mm >= a && mm < b && (r[t].close > hi || r[t].close < lo))
      {
         if(t != k) return false;
         d = r[k].close > hi ? 1 : -1;
         return true;
      }
   }
   return false;
}

// Rueckgabe: Index des Bots mit Signal (Vorrang = Reihenfolge), -1 = keins
int BotSignal(const MqlRates &r[], int von, int k, int &richt, double &abst, double &ziel)
{
   int km = NyMin(r[k].time);
   for(int i = 0; i < ArraySize(BOTS); i++)
   {
      if(!BOTS[i].an) continue;
      int d = 0; double ds = 0, zi = 0, H = 0, L = 0;
      bool sig = false;
      if(BOTS[i].typ == B_ORB)
      {
         if(OrbSignal(r, von, k, BOTS[i], d, ds, H, L)) { sig = true; zi = BOTS[i].crv * ds; }
         if(InpZeichnen && H > 0 && km >= BOTS[i].start && km < BOTS[i].start + BOTS[i].len + BOTS[i].fenster)
         {
            string nm = "Sp_" + BOTS[i].name + "_" + IntegerToString(TagId(r[k].time));
            datetime t0 = r[k].time - (datetime)((km - BOTS[i].start) * 60);
            if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_RECTANGLE, 0, t0, H, t0 + (BOTS[i].len + BOTS[i].fenster) * 60, L);
            ObjectSetDouble(0, nm, OBJPROP_PRICE, 0, H); ObjectSetDouble(0, nm, OBJPROP_PRICE, 1, L);
            ObjectSetInteger(0, nm, OBJPROP_COLOR, clrOrange); ObjectSetInteger(0, nm, OBJPROP_FILL, true); ObjectSetInteger(0, nm, OBJPROP_BACK, true);
         }
      }
      else if(BOTS[i].typ == B_CRABEL && vH > 0)
      {
         if(ErsterAusbruch(r, von, k, 0, 14 * 60, vH, vL, d)) { sig = true; ds = d > 0 ? r[k].close - vL + 2 * TICK : vH - r[k].close + 2 * TICK; zi = BOTS[i].crv * ds; }
      }
      else if(BOTS[i].typ == B_CRABEL_OEL && vH > 0)
      {
         if(ErsterAusbruch(r, von, k, 480, 720, vH, vL, d)) { sig = true; ds = MathAbs(r[k].close - (vH + vL) / 2) + 2 * TICK; zi = BOTS[i].crv * ds; }
      }
      else if(BOTS[i].typ == B_GAP && km == 570 && vSchluss > 0 && atr14 > 0)
      {
         double gap = r[k].open - vSchluss, rel = MathAbs(gap) / atr14;
         if(rel >= 0.1 && rel <= 0.6) { sig = true; d = gap > 0 ? -1 : 1; ds = 0.5 * MathAbs(gap) + 2 * TICK; zi = MathAbs(gap); }
      }
      else if(BOTS[i].typ == B_STRETCH && stretch > 0)
      {
         double o = 0; bool da = false;
         for(int t = von; t <= k; t++) if(NyMin(r[t].time) == 540) { o = r[t].open; da = true; break; }
         if(da && ErsterAusbruch(r, von, k, 540, 810, o + stretch, o - stretch, d)) { sig = true; ds = MathAbs(r[k].close - o) + 2 * TICK; zi = 0; }
      }
      if(!sig) continue;
      if(BOTS[i].typ != B_GAP && d * trend < BOTS[i].tmin) continue;
      if((BOTS[i].typ == B_ORB || BOTS[i].typ == B_CRABEL || BOTS[i].typ == B_CRABEL_OEL) && ds < MINSTOP) continue;
      if(!FilterOk(BOTS[i].filt)) continue;
      richt = d; abst = ds; ziel = zi;
      return i;
   }
   return -1;
}

// Initial Balance 09:30-10:30: erster Schluss ausserhalb bis 15:00, IB 0,3-1,5 % vom Kurs -> Limit 25 % zurueck, Stop 60 %, Ziel 75 %
void IBSignal(const MqlRates &r[], int von, int k)
{
   if(!HAT_IB || !InpIB) return;
   int heute = TagId(r[k].time);
   if(pTag == heute) return;                                         // heute schon erledigt
   double H = -1, L = 1e12; int cnt = 0;
   for(int t = von; t <= k; t++) { int mm = NyMin(r[t].time); if(mm >= 570 && mm < 630) { H = MathMax(H, r[t].high); L = MathMin(L, r[t].low); cnt++; } }
   if(cnt < 55) return;
   int d = 0;
   if(!ErsterAusbruch(r, von, k, 630, 900, H, L, d)) return;
   pTag = heute;
   double w = H - L, rel = w / r[k].close * 100;
   if(rel < 0.3 || rel > 1.5) return;
   pDir = d; pX = NormalizeDouble(d > 0 ? H - 0.25 * w : L + 0.25 * w, _Digits); pAb = 0.6 * w; pZi = 0.75 * w;
   letzteMeldung = StringFormat("IB-Limit %s @ %.2f wartet", d > 0 ? "Long" : "Short", pX);
}
void IBLimitPflegen(double letzterSchluss)
{
   if(pDir == 0) { if(LimitOffen()) LoescheLimit(); return; }
   bool vaOk = vaVah > 0 && (pDir > 0 ? letzterSchluss > vaVah : letzterSchluss < vaVal);
   if(!vaOk) { if(LimitOffen()) LoescheLimit(); return; }
   if(LimitOffen()) return;
   double lots = Lots(pAb, pDir > 0, pX);
   if(lots <= 0) return;
   double sl = NormalizeDouble(pX - pDir * pAb, _Digits), tp = NormalizeDouble(pX + pDir * pZi, _Digits);
   bool ok = pDir > 0 ? trade.BuyLimit(lots, pX, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "IB") : trade.SellLimit(lots, pX, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "IB");
   if(!ok) Print("IB-Limit fehlgeschlagen: ", trade.ResultRetcodeDescription());
}

//+------------------------------------------------------------------+
int OnInit()
{
   BotsAnlegen();
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   ulong tk; int d; double o, sl, tp;
   if(MeinePosition(tk, d, o, sl, tp))                 // Neustart mit offener Position: Bot aus dem Kommentar
   {
      botAkt = PositionGetString(POSITION_COMMENT); aktAbs = MathAbs(o - sl);
      beNutzen = false; zeitEnde = -1;
      for(int i = 0; i < ArraySize(BOTS); i++) if(StringFind(botAkt, BOTS[i].name) >= 0) { zeitEnde = BOTS[i].zeit; beNutzen = BOTS[i].be; }
   }
   if(InpZeitModus == 0 && MQLInfoInteger(MQL_TESTER))
      Print("Hinweis: Zeitmodus 0 funktioniert im Tester nicht - Modus 1 oder 2 waehlen.");
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   datetime jetzt = TimeCurrent();
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, 0, 1600, r);
   if(n < 100) return;
   int k = n - 2;                                                    // gerade fertig gewordene M1-Kerze
   ulong tk; int richt; double offen, sl, tp;
   bool hatPos = MeinePosition(tk, richt, offen, sl, tp);
   int nm  = NyMin(jetzt);
   int cut = (InpFlatNY / 100) * 60 + InpFlatNY % 100;
   // gesperrt ab Tagesschluss 16:10 NY - oder schon vorher, wenn die Handelszeit des Brokers frueher endet (sonst kaeme kein Tick mehr)
   bool gesperrt = (nm >= cut && nm < 18 * 60) || MinutenBisSchluss() <= InpVorSchluss;
   // ---- Absicherung: Position vom vorigen Handelstag (Tagesschluss verpasst, z. B. keine Ticks nach 16:10) sofort schliessen
   if(hatPos && PositionSelectByTicket(tk) && TagId((datetime)PositionGetInteger(POSITION_TIME)) != TagId(jetzt))
   {
      SchliesseAlle("vom Vortag"); hatPos = false;
   }
   // ---- Tagesschluss
   if(gesperrt)
   {
      if(hatPos) SchliesseAlle("Tagesschluss");
      if(LimitOffen()) LoescheLimit();
      pDir = 0;
      if(nm >= cut + 1) MerkeTageshoch();
   }
   // ---- Zeit-Ausstieg des Bots
   if(hatPos && zeitEnde >= 0 && nm >= zeitEnde && nm < 18 * 60) { SchliesseAlle(botAkt + " Zeit"); hatPos = false; }
   if(r[k].time == m1Zeit) return;                                   // Rest nur einmal je neuer Kerze
   m1Zeit = r[k].time;
   BerechneTrend();
   int heute = TagId(r[k].time);
   if(heute != statTag || NyMin(r[k].time) % 5 == 0) BerechneVortag(heute);
   if(HAT_IB) BerechneVA(heute);
   if(heute != pTag && pTag >= 0 && pDir != 0) { pDir = 0; if(LimitOffen()) LoescheLimit(); }
   int von = k; while(von > 0 && TagId(r[von - 1].time) == heute) von--;
   // ---- Break-even (nur Bots mit BE): ab 1R im Plus Stop auf Einstieg + 1 Tick
   if(hatPos && beNutzen && !beAn && aktAbs > 0)
   {
      double best = richt > 0 ? r[k].high - offen : offen - r[k].low;
      if(best >= aktAbs)
      {
         double neu = NormalizeDouble(offen + richt * TICK, _Digits);
         if(trade.PositionModify(tk, neu, tp)) { beAn = true; letzteMeldung = botAkt + ": Break-even"; }
      }
   }
   // ---- Position gerade aus dem IB-Limit entstanden?
   if(hatPos && pDir != 0 && PositionSelectByTicket(tk) && PositionGetString(POSITION_COMMENT) == "IB")
   {
      botAkt = "IB"; aktAbs = pAb; zeitEnde = -1; beNutzen = false; pDir = 0;
   }
   if(gesperrt) { Anzeige(); return; }
   IBSignal(r, von, k);
   int d = 0; double ds = 0, zi = 0;
   int b = BotSignal(r, von, k, d, ds, zi);
   if(b >= 0 && !hatPos)
   {
      if(LimitOffen()) LoescheLimit();
      Eroeffne(BOTS[b], d, ds, zi);
   }
   else if(!hatPos) IBLimitPflegen(r[k].close);
   else if(LimitOffen()) LoescheLimit();
   Anzeige();
}

void Anzeige()
{
   string s = StringFormat("ZEIT-BOTS %s   NY %s\n", EnumToString(InpMarkt), TimeToString(NY(TimeCurrent()), TIME_DATE | TIME_MINUTES));
   s += StringFormat("Trend 60m: %+.0f / 5   (GC %+.0f  MA %+.0f  Donch %+.0f  MACD %+.0f  Abst %+.0f)\n", trend, gG, gZ, gK50, gMs, gE4);
   s += StringFormat("Vortag ruhig: %s   unter Schnitt: %s   ATR14: %.2f\n", ruhig ? "JA" : "nein", unterSchnitt ? "JA" : "nein", atr14);
   s += StringFormat("Risiko je Trade: %.0f $  (%s, %s)\n", RisikoUSD(), EnumToString(InpRModus), InpFunded ? "Funded" : "Eval");
   if(HAT_IB) s += StringFormat("IB: %s   VA Vorperiode: %.2f - %.2f\n", pDir == 0 ? "kein Limit" : StringFormat("%s @ %.2f", pDir > 0 ? "Long" : "Short", pX), vaVal, vaVah);
   s += "Bots: ";
   for(int i = 0; i < ArraySize(BOTS); i++) s += BOTS[i].name + (BOTS[i].an ? "" : "(aus)") + "  ";
   s += "\nLetzte Meldung: " + letzteMeldung;
   Comment(s);
}
//+------------------------------------------------------------------+
