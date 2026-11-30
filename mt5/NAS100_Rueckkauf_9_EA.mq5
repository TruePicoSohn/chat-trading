//+------------------------------------------------------------------+
//|  NAS100_Rueckkauf_9_EA.mq5 (30.11.2026) - die 9 in r788 bestandenen|
//|  Nasdaq-Rueckkauf-Regeln in EINEM EA (nur long, Tagesbasis Kassa).  |
//|  Jede Regel = eigene Position, eigene Magic (InpMagic + 0..8).      |
//|   D01 IBS < 0,2 -> raus IBS > 0,8 oder nach 5 Tagen                 |
//|   D06 IBS < 0,25 & RSI21 < 45 -> raus Schluss > Vortagesschluss     |
//|   D12 RSI2 < 25 zwei Tage & > SMA200 -> raus RSI2 > 70              |
//|   D14 Schluss = 5-Tage-Tief (Schluesse) -> raus Schluss > Vortageshoch|
//|   D18 Williams %R(2) < -90 -> raus %R > -30                         |
//|   D28 Z-Wert(20) < -2 -> raus Z > 0                                 |
//|   D32 Schluss < Vortagestief & IBS < 0,3 -> raus Schluss > Vortageshoch|
//|   D35 Schluss < unteres Bollinger(20,2) & RSI2 < 10 -> raus RSI2 > 50|
//|   D118 > SMA200 & RSI2 < 5 -> raus Schluss > SMA5                   |
//|  Kassa = 09:30-16:00 New York (Hoch/Tief/Schluss selbst aus M1/M30, |
//|  nicht die Broker-Tageskerze). Entscheidung 15:58 NY (Halbtage      |
//|  12:58), Ausfuehrung sofort. Kein Stop (so getestet).               |
//|  STANDARD 10 % des Kontos als Nennwert JE REGEL (bis zu 9 Regeln    |
//|  gleichzeitig offen = 90 %). Test NQ, CFD-Kosten, FTMO 100K:        |
//|   alle 9 je 10 %: 2010-26 +325 $/Monat, 2021-26 +478 $/Monat,       |
//|   74 % Monate plus, Rueckgang 9.813 $, schlechtester Tag -3.992 $.  |
//|   je 25 %: schlechtester Tag -9.980 $ (6 Tage unter -5.000 $) -> NEIN.|
//|  Streng gegen Zufallskauftage bestanden nur D01 und D06 (r788b) -   |
//|  die anderen 7 nur in einem der beiden Zeitraeume. ERST AUF DEMO.   |
//|  NICHT hier kompiliert.                                             |
//|  1.10 (30.11.2026): Nutzer-Test zeigte viel zu grosse Positionen.  |
//|   - NETTING-Konto (z. B. im Tester): dort gibt es nur EINE Position |
//|     je Symbol, die anderen Regeln sahen "keine Position" und kauften|
//|     jeden Tag nach. Jetzt Buchfuehrung je Regel (GlobalVariables). |
//|   - Lots: Gegenprobe mit der Kontraktgroesse (kleinere Lotzahl     |
//|     gewinnt) + Obergrenze InpMaxLots; Rechnung steht im Journal.   |
//+------------------------------------------------------------------+
#property copyright "chat-trading r788/r788b"
#property version   "1.10"
#include <Trade/Trade.mqh>

input group "Regeln an/aus"
input bool   InpD01 = true;      // D01 IBS < 0,2 (streng bestanden)
input bool   InpD06 = true;      // D06 IBS < 0,25 & RSI21 < 45 (streng bestanden)
input bool   InpD12 = true;      // D12 RSI2 < 25 zwei Tage, > SMA200
input bool   InpD14 = true;      // D14 5-Tage-Tief-Schluss
input bool   InpD18 = true;      // D18 Williams %R(2) < -90
input bool   InpD28 = true;      // D28 Z-Wert(20) < -2
input bool   InpD32 = true;      // D32 Schluss < Vortagestief & IBS < 0,3
input bool   InpD35 = true;      // D35 unteres Bollinger & RSI2 < 10
input bool   InpD118 = true;     // D118 > SMA200 & RSI2 < 5

input group "Groesse"
input double InpAnteil        = 10.0;    // Nennwert JE REGEL in % des Kontos (empfohlen 10; 25 nur mit weniger Regeln)
input double InpMaxGesamt     = 0.0;     // 0 = aus; sonst hoechstens so viel % Gesamt-Nennwert ueber alle Regeln (neue Einstiege werden ausgelassen)
input double InpStartKapital  = 0.0;     // 0 = aktueller Kontostand, sonst feste Basis
input double InpFesteLots     = 0.0;     // > 0: feste Lots je Regel statt Anteil
input double InpMaxLots       = 0.0;     // > 0: hoechstens so viele Lots je Regel (Sicherheitsgrenze)
input double InpNotStopProzent= 0.0;     // 0 = kein Stop (getestet); > 0 = Not-Stop in % vom Kurs (NICHT getestet)
input double InpMaxSpread     = 5.0;     // kein Einstieg bei groesserem Spread (Indexpunkte)

input group "Zeit"
input int    InpEntscheid      = 1558;   // Entscheidung (HHMM NY), Kassaschluss 16:00
input int    InpEntscheidFrueh = 1258;   // an US-Feiertagen/Halbtagen
input string InpExtraTage      = "";     // weitere Fruehschluss-Tage (JJJJ.MM.TT, Komma)
input int    InpZeitModus      = 1;      // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit (FTMO, Vantage), 2 = fester Offset
input int    InpGMTOffset      = 2;      // nur Modus 2

input group "Sonstiges"
input ulong  InpMagic    = 20261250;     // Magic D01; die anderen = +1 ... +8
input int    InpSlippage = 50;

CTrade trade;
int    entschiedenTag = -1;
string meldung = "gestartet", werteTxt = "";
bool   NETTING = false;                  // Netting-Konto: nur eine Position je Symbol -> Buchfuehrung je Regel ueber GlobalVariables
string NAMEN[9] = {"D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"};
string FRUEH = "2024.01.15,2024.02.19,2024.03.29,2024.05.27,2024.06.19,2024.07.03,2024.07.04,2024.09.02,2024.11.28,2024.11.29,2024.12.24,2025.01.20,2025.02.17,2025.04.18,2025.05.26,2025.06.19,2025.07.03,2025.07.04,2025.09.01,2025.11.27,2025.11.28,2025.12.24,2026.01.19,2026.02.16,2026.04.03,2026.05.25,2026.06.19,2026.07.03,2026.09.07,2026.11.26,2026.11.27,2026.12.24,2027.01.18,2027.02.15,2027.03.26,2027.05.31,2027.06.18,2027.07.05,2027.09.06,2027.11.25,2027.11.26,2027.12.24";

//+------------------------------------------------------------------+ Zeit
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
datetime NYzuServer(datetime ny)
{
   datetime u = ny + 5 * 3600; if(USSommer(u - 3600)) u = ny + 4 * 3600;
   return u + ServerOffset(u + 2 * 3600) * 3600;
}
int  HHMM(int x) { return (x / 100) * 60 + x % 100; }
int  TagNr(datetime ny) { return (int)((long)ny / 86400); }
int  MinTag(datetime ny) { return (int)(((long)ny % 86400) / 60); }
bool Werktag(datetime ny) { MqlDateTime d; TimeToStruct(ny, d); return d.day_of_week >= 1 && d.day_of_week <= 5; }
bool FruehTag(datetime ny)
{
   string s = TimeToString(ny, TIME_DATE);
   return StringFind(FRUEH, s) >= 0 || (StringLen(InpExtraTage) >= 10 && StringFind(InpExtraTage, s) >= 0);
}

//+------------------------------------------------------------------+ Kassa-Tage aus M30 (Vortage) + heute aus M1
int KassaTage(int kalTage, double &H[], double &L[], double &C[], int &T[])
{
   ArrayResize(H, 0); ArrayResize(L, 0); ArrayResize(C, 0); ArrayResize(T, 0);
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M30, TimeCurrent() - (datetime)kalTage * 86400, TimeCurrent(), r);
   if(n <= 0) return 0;
   int heute = TagNr(NY(TimeCurrent())), tAlt = -1; double h = 0, l = 0, c = 0; bool hat = false;
   for(int i = 0; i <= n; i++)
   {
      int tg = -2, mi = 0; datetime ny = 0;
      if(i < n) { ny = NY(r[i].time); tg = TagNr(ny); mi = MinTag(ny); }
      if(i == n || tg != tAlt)
      {
         if(hat && tAlt >= 0 && tAlt != heute)
         { int k = ArraySize(C); ArrayResize(H, k + 1); ArrayResize(L, k + 1); ArrayResize(C, k + 1); ArrayResize(T, k + 1); H[k] = h; L[k] = l; C[k] = c; T[k] = tAlt; }
         if(i == n) break;
         tAlt = tg; hat = false;
      }
      int ende = FruehTag(ny) ? 13 * 60 : 16 * 60;
      if(mi >= 570 && mi + 30 <= ende)
      {
         if(!hat) { h = r[i].high; l = r[i].low; hat = true; } else { h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); }
         c = r[i].close;
      }
   }
   return ArraySize(C);
}
bool HeuteKassa(double &h, double &l, double &c, int &anzahl)
{
   datetime nyJ = NY(TimeCurrent()); datetime nyStart = (datetime)(TagNr(nyJ) * 86400 + 570 * 60);
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, NYzuServer(nyStart), TimeCurrent(), r);
   if(n <= 0) return false;
   h = -DBL_MAX; l = DBL_MAX; anzahl = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time);
      if(TagNr(ny) != TagNr(nyJ) || MinTag(ny) < 570) continue;
      h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); anzahl++;
   }
   c = SymbolInfoDouble(_Symbol, SYMBOL_BID); h = MathMax(h, c); l = MathMin(l, c);
   return anzahl > 0;
}
//+------------------------------------------------------------------+ Indikatoren (wie pandas im Backtest)
void RSIReihe(const double &x[], int n, int per, double &out[])    // ewm(alpha=1/per, adjust=False)
{
   ArrayResize(out, n); double g = 0, v = 0;
   for(int i = 0; i < n; i++)
   {
      if(i == 0) { out[i] = EMPTY_VALUE; continue; }
      double d = x[i] - x[i - 1], up = d > 0 ? d : 0, dn = d < 0 ? -d : 0;
      if(i == 1) { g = up; v = dn; } else { g = g + (up - g) / per; v = v + (dn - v) / per; }
      out[i] = (i < per) ? EMPTY_VALUE : (v == 0 ? 100.0 : 100.0 - 100.0 / (1.0 + g / v));
   }
}
double SMA(const double &x[], int n, int per) { if(n < per) return EMPTY_VALUE; double s = 0; for(int i = n - per; i < n; i++) s += x[i]; return s / per; }
double STD(const double &x[], int n, int per)                       // Stichproben-Std (ddof 1) wie pandas
{
   if(n < per) return EMPTY_VALUE; double m = SMA(x, n, per), s = 0;
   for(int i = n - per; i < n; i++) s += (x[i] - m) * (x[i] - m);
   return MathSqrt(s / (per - 1));
}
//+------------------------------------------------------------------+ Positionen / Groesse
string GVV(int k) { return "R9_" + _Symbol + "_" + (string)(InpMagic + k) + "_vol"; }
double VolGV(int k) { return GlobalVariableCheck(GVV(k)) ? GlobalVariableGet(GVV(k)) : 0.0; }
ulong Pos(int k)
{
   if(NETTING) return VolGV(k) > 0 ? 1 : 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic + k) return t;
   }
   return 0;
}
int    Offene() { int s = 0; for(int k = 0; k < 9; k++) if(Pos(k) != 0) s++; return s; }
string GV(int k) { return "R9_" + _Symbol + "_" + (string)(InpMagic + k) + "_einTag"; }
int EinTag(int k, ulong t)
{
   if(GlobalVariableCheck(GV(k))) return (int)GlobalVariableGet(GV(k));
   if(PositionSelectByTicket(t)) return TagNr(NY((datetime)PositionGetInteger(POSITION_TIME)));
   return TagNr(NY(TimeCurrent()));
}
// Nennwert von 1 Lot in Kontowaehrung: aus Tick-Wert/Tick-Groesse; Gegenprobe mit der Kontraktgroesse, wenn das Symbol in
// Kontowaehrung abrechnet - der GROESSERE Nennwert gewinnt (= weniger Lots, sicherer).
double NennwertJeLot(double preis)
{
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   double n1 = (tv > 0 && ts > 0) ? preis * tv / ts : 0;
   double n2 = (cs > 0 && SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT) == AccountInfoString(ACCOUNT_CURRENCY)) ? preis * cs : 0;
   return MathMax(n1, n2);
}
double Lots(double preis)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(InpFesteLots > 0) return MathMax(mn, MathMin(mx, MathFloor(InpFesteLots / step) * step));
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || preis <= 0) return 0;
   double basis = InpStartKapital > 0 ? InpStartKapital : AccountInfoDouble(ACCOUNT_BALANCE);
   double nennLot = NennwertJeLot(preis);
   if(nennLot <= 0) return 0;
   double lots = MathFloor((InpAnteil / 100.0 * basis / nennLot) / step) * step;
   if(InpMaxLots > 0) lots = MathMin(lots, MathFloor(InpMaxLots / step) * step);
   return lots < mn ? 0 : MathMin(lots, mx);
}
bool Kaufen(int k, string info, int heute)
{
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask - bid > InpMaxSpread) { meldung = NAMEN[k] + ": Spread zu gross, warte"; return false; }
   if(InpMaxGesamt > 0 && (Offene() + 1) * InpAnteil > InpMaxGesamt + 1e-9) { meldung = NAMEN[k] + ": Gesamtgrenze erreicht - ausgelassen"; Print(meldung); return true; }
   double lots = Lots(ask);
   if(lots <= 0) { meldung = NAMEN[k] + ": Lots unter Mindestgroesse"; return true; }
   double sl = (!NETTING && InpNotStopProzent > 0) ? NormalizeDouble(ask * (1 - InpNotStopProzent / 100.0), _Digits) : 0;   // Netting: Stop wuerde die ganze Position treffen -> aus
   trade.SetExpertMagicNumber(InpMagic + k);
   if(trade.Buy(lots, _Symbol, 0, sl, 0, NAMEN[k] + " " + info))
   {
      GlobalVariableSet(GV(k), heute);
      if(NETTING) GlobalVariableSet(GVV(k), lots);
      meldung = NAMEN[k] + " gekauft " + DoubleToString(lots, 2); Print(meldung, " | ", info); return true;
   }
   meldung = NAMEN[k] + ": Kauf fehlgeschlagen " + (string)trade.ResultRetcode(); Print(meldung); return false;
}
void Schliessen(int k, ulong t, string grund)
{
   trade.SetExpertMagicNumber(InpMagic + k);
   if(NETTING)
   {
      double v = VolGV(k), offen = 0;
      if(PositionSelect(_Symbol) && PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) offen = PositionGetDouble(POSITION_VOLUME);
      v = MathMin(v, offen);                                            // nie mehr verkaufen als long offen ist (kein Umdrehen auf short)
      if(v <= 0) { GlobalVariableDel(GVV(k)); GlobalVariableDel(GV(k)); meldung = NAMEN[k] + ": nichts mehr offen -> als flach gebucht"; Print(meldung); return; }
      if(trade.Sell(v, _Symbol, 0, 0, 0, NAMEN[k] + " raus"))
      { GlobalVariableDel(GVV(k)); GlobalVariableDel(GV(k)); meldung = NAMEN[k] + " raus: " + grund + " (" + DoubleToString(v, 2) + " Lots)"; Print(meldung); }
      else { meldung = NAMEN[k] + ": Schliessen fehlgeschlagen " + (string)trade.ResultRetcode(); Print(meldung); }
      return;
   }
   if(trade.PositionClose(t, InpSlippage)) { GlobalVariableDel(GV(k)); meldung = NAMEN[k] + " raus: " + grund; Print(meldung); }
   else { meldung = NAMEN[k] + ": Schliessen fehlgeschlagen " + (string)trade.ResultRetcode(); Print(meldung); }
}
// Netting: ist das Symbol flach (Hand-Schliessung, Stop-out), gelten alle Regeln als flach
void SyncNetting()
{
   if(!NETTING || PositionSelect(_Symbol)) return;
   for(int k = 0; k < 9; k++) if(VolGV(k) > 0) { GlobalVariableDel(GVV(k)); GlobalVariableDel(GV(k)); Print(NAMEN[k], ": Symbol flach -> Regel als flach gebucht"); }
}
//+------------------------------------------------------------------+ Entscheidung
void Entscheiden()
{
   SyncNetting();
   datetime nyJ = NY(TimeCurrent()); int heute = TagNr(nyJ);
   double h0, l0, c0; int anz;
   if(!HeuteKassa(h0, l0, c0, anz)) { meldung = "keine Kassa-Daten heute"; entschiedenTag = heute; return; }
   int soll = (FruehTag(nyJ) ? HHMM(InpEntscheidFrueh) : HHMM(InpEntscheid)) - 570;
   if(anz < 0.6 * soll || h0 <= l0) { meldung = "zu wenig Kassa-Kerzen heute - keine Entscheidung"; entschiedenTag = heute; return; }
   double H[], L[], C[]; int T[];
   int n = KassaTage(520, H, L, C, T);
   if(n < 205) { meldung = "zu wenig Tagesverlauf (" + (string)n + " Kassa-Tage, noetig 205) - M30-Verlauf laden"; return; }
   int N = n + 1; ArrayResize(H, N); ArrayResize(L, N); ArrayResize(C, N); H[n] = h0; L[n] = l0; C[n] = c0;   // heute anhaengen
   double r2[], r21[]; RSIReihe(C, N, 2, r2); RSIReihe(C, N, 21, r21);
   double ibs = (c0 - l0) / (h0 - l0), cV = C[n - 1], hV = H[n - 1], lV = L[n - 1];
   double sma200 = SMA(C, N, 200), sma5 = SMA(C, N, 5), sma20 = SMA(C, N, 20), sd20 = STD(C, N, 20);
   double zz = sd20 > 0 ? (c0 - sma20) / sd20 : 0, bbU = sma20 - 2 * sd20;
   double hh2 = MathMax(h0, hV), ll2 = MathMin(l0, lV), wr = hh2 > ll2 ? -100.0 * (hh2 - c0) / (hh2 - ll2) : -50;
   double lo5 = C[N - 1]; for(int i = N - 5; i < N; i++) lo5 = MathMin(lo5, C[i]);
   double rsi2 = r2[N - 1], rsi2v = r2[N - 2], rsi21 = r21[N - 1];
   bool rein[9], raus[9];
   rein[0] = ibs < 0.2;                                 raus[0] = ibs > 0.8;
   rein[1] = ibs < 0.25 && rsi21 < 45;                 raus[1] = c0 > cV;
   rein[2] = rsi2 < 25 && rsi2v < 25 && c0 > sma200;  raus[2] = rsi2 > 70;
   rein[3] = c0 <= lo5;                                raus[3] = c0 > hV;
   rein[4] = wr < -90;                                 raus[4] = wr > -30;
   rein[5] = zz < -2;                                  raus[5] = zz > 0;
   rein[6] = c0 < lV && ibs < 0.3;                     raus[6] = c0 > hV;
   rein[7] = c0 < bbU && rsi2 < 10;                    raus[7] = rsi2 > 50;
   rein[8] = c0 > sma200 && rsi2 < 5;                  raus[8] = c0 > sma5;
   bool an[9]; an[0] = InpD01; an[1] = InpD06; an[2] = InpD12; an[3] = InpD14; an[4] = InpD18; an[5] = InpD28; an[6] = InpD32; an[7] = InpD35; an[8] = InpD118;
   bool fertig = true;
   for(int k = 0; k < 9; k++)
   {
      if(!an[k]) continue;
      ulong t = Pos(k);
      if(t != 0)
      {
         bool zeit = false;
         if(k == 0) { int seit = 0; int e = EinTag(k, t); for(int i = 0; i < n; i++) if(T[i] > e) seit++; if(heute > e) seit++; zeit = seit >= 5; }
         if(raus[k] || zeit)
         {
            if(rein[k]) { GlobalVariableSet(GV(k), heute); meldung = NAMEN[k] + ": Ausstieg und Einstieg zugleich -> Position bleibt"; }   // = Backtest (raus und sofort wieder rein)
            else Schliessen(k, t, zeit ? "5 Tage" : "Ausstiegsregel");
         }
      }
      else if(rein[k]) fertig = Kaufen(k, StringFormat("IBS %.2f RSI2 %.0f", ibs, rsi2), heute) && fertig;
   }
   if(fertig) entschiedenTag = heute;
   werteTxt = StringFormat("%s NY | IBS %.2f | RSI2 %.1f (Vortag %.1f) | RSI21 %.1f | %%R2 %.0f | Z20 %.2f | SMA200 %s | offen %d/9",
                           TimeToString(nyJ, TIME_DATE | TIME_MINUTES), ibs, rsi2, rsi2v, rsi21, wr, zz, c0 > sma200 ? "darueber" : "darunter", Offene());
}
int OnInit()
{
   trade.SetDeviationInPoints(InpSlippage); trade.SetTypeFillingBySymbol(_Symbol); EventSetTimer(10);
   NETTING = (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   {
      double px = SymbolInfoDouble(_Symbol, SYMBOL_BID), basis = InpStartKapital > 0 ? InpStartKapital : AccountInfoDouble(ACCOUNT_BALANCE);
      double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
      PrintFormat("Konto %s | %s | Kurs %.2f, Kontraktgroesse %.4f, Tick %.5f = %.5f %s | 1 Lot = %.0f %s Nennwert (Tick-Rechnung %.0f, Kontrakt %.0f) | %.0f %% von %.0f -> %.2f Lots je Regel",
                  NETTING ? "NETTING (nur 1 Position je Symbol - Buchfuehrung je Regel ueber GlobalVariables)" : "Hedging",
                  _Symbol, px, cs, ts, tv, AccountInfoString(ACCOUNT_CURRENCY), NennwertJeLot(px), AccountInfoString(ACCOUNT_CURRENCY),
                  (tv > 0 && ts > 0) ? px * tv / ts : 0, px * cs, InpAnteil, basis, px > 0 ? Lots(px) : 0);
   }
   PrintFormat("NAS100_Rueckkauf_9_EA: %s | je Regel %.0f %% Nennwert | Gesamtgrenze %s | Entscheidung %04d NY | Serveroffset %d",
               _Symbol, InpAnteil, InpMaxGesamt > 0 ? DoubleToString(InpMaxGesamt, 0) + " %" : "aus", InpEntscheid, ServerOffset(TimeCurrent()));
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTimer()
{
   SyncNetting();
   datetime nyJ = NY(TimeCurrent()); int heute = TagNr(nyJ), mi = MinTag(nyJ);
   if(Werktag(nyJ) && entschiedenTag != heute)
   {
      int zeit = FruehTag(nyJ) ? HHMM(InpEntscheidFrueh) : HHMM(InpEntscheid);
      if(mi >= zeit && mi <= zeit + 1) Entscheiden();
   }
   string pos = ""; for(int k = 0; k < 9; k++) pos += NAMEN[k] + (Pos(k) != 0 ? "* " : " ");
   Comment("NAS100 Rueckkauf (9 Regeln, je " + DoubleToString(InpAnteil, 0) + " %)  offen mit *: " + pos + "\n" + werteTxt + "\n" + meldung);
}
void OnTick() { OnTimer(); }
