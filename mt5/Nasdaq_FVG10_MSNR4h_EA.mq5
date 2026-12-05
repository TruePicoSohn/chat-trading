//+------------------------------------------------------------------+
//|  Nasdaq_FVG10_MSNR4h_EA.mq5  (05.12.2026)                          |
//|  Baustein "FVG-Kante 10 Min, Ziel naechstes MSNR-4h-Level" des     |
//|  Nasdaq-Verbunds (r578/r589/r819/r821).                            |
//|  Getestet: 16 Jahre NQ/MNQ (Sharpe 0,79 / 1,15), 625 echte Tick-   |
//|  Tage 2024-26: Minute PF 1,26 / Tick PF 1,25 (1.034 Trades, r821b). |
//|  ~2 Trades je Tag.                                                  |
//|                                                                    |
//|  REGEL (Zeiten New York):                                          |
//|  - 10-Min-Kerzen (an der Uhr: 09:30, 09:40 ...). ATR = Wilder 14.   |
//|  - Bullische FVG: Tief(k) > Hoch(k-2). Einstieg = Kaufauftrag (Limit)|
//|    an der OBEREN Kante = Tief(k); Stop = Hoch(k-2) - 0,1 x ATR.     |
//|    Baerisch gespiegelt (Verkauf-Limit an Hoch(k), Stop Tief(k-2) +  |
//|    0,1 ATR).                                                        |
//|  - Ziel = naechstes frisches MSNR-4h-Level in Trade-Richtung        |
//|    (Widerstand ueber / Unterstuetzung unter dem Schluss der FVG-    |
//|    Kerze), nur wenn >= 1R entfernt (max. 10R). Sonst kein Trade.    |
//|  - Nur FVG-Kerzen mit Ende 09:35-14:59, Mo-Fr. Auftrag 12 Kerzen    |
//|    (120 Min) gueltig, Fuellung nur bis 15:55, nur am selben Tag.    |
//|  - Risiko 4-150 Punkte, max. 3 Trades je Tag, eine Position. Wird   |
//|    eine FVG waehrend einer offenen Position fertig -> verworfen.    |
//|  - Ausstieg: Stop / Ziel beim Broker, spaetestens 15:55 NY.         |
//|                                                                    |
//|  MSNR-4h (Malaysian SnR): 4h-Kerzen ab 18:00 NY (18,22,02,06,10,14).|
//|  Zwei 4h-Kerzen mit Farbwechsel: gruen->rot = Widerstand am Schluss |
//|  der gruenen, rot->gruen = Unterstuetzung am Schluss der roten.     |
//|  "Frisch" bis zur ersten Docht-Beruehrung; schliesst eine 4h-Kerze  |
//|  mit dem Koerper durch das Level, dreht es die Rolle und ist wieder |
//|  frisch. Level aelter als 120 4h-Kerzen fallen weg.                 |
//|                                                                    |
//|  Unterschied zum Backtest: liegen zwei Auftraege gleichzeitig,      |
//|  gewinnt hier der, der ZUERST gefuellt wird (live-richtig).         |
//|  Groesse: "$ je Punkt" (2 = wie 1 MNQ). Chart: M1. Tester: echte   |
//|  Ticks. Hedging-Konto (laeuft neben Kern-Bot und V3).               |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "FVG (getestet: 10 Min, Kante, Puffer 0,1 ATR, 12 Kerzen gueltig, Ziel MSNR-4h >= 1R)"
input int     InpTF         = 10;      // FVG-Zeitrahmen (Minuten, an der Uhr)
input double  InpPuffer     = 0.1;     // Stop-Puffer (x ATR der 10-Min-Kerzen)
input int     InpGueltig    = 12;      // Auftrag gueltig (Anzahl 10-Min-Kerzen)
input double  InpMinRR      = 1.0;     // Ziel mindestens (x Risiko)
input double  InpMaxRR      = 10.0;    // Ziel hoechstens (x Risiko)
input int     InpVon        = 575;     // FVG-Kerzenende ab (Minute NY, 575 = 09:35)
input int     InpBis        = 900;     // FVG-Kerzenende vor (Minute NY, 900 = 15:00)
input int     InpExit       = 955;     // Ausstieg / letzte Fuellung (Minute NY, 955 = 15:55)
input double  InpRMin       = 4.0;     // Risiko mindestens (Punkte)
input double  InpRMax       = 150.0;   // Risiko hoechstens (Punkte)
input int     InpMaxTag     = 3;       // max. Trades je Tag
input int     InpMSNRAlter  = 120;     // MSNR-Level hoechstens so viele 4h-Kerzen alt

input group "Groesse"
input double  InpUSDjePunkt = 2.0;     // $ je Punkt (2 = 1 MNQ; 0 = feste Lots)
input double  InpLots       = 1;       // feste Lots (nur wenn $ je Punkt = 0)

input group "Zeit (Serverzeit -> New York)"
input int     InpZeitModus  = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit (FTMO), 2 = fester Offset
input int     InpGMTOffset  = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "Sonstiges"
input ulong   InpMagic      = 20261212; // Magic Number
input int     InpSlippage   = 50;       // max. Abweichung (Punkte)
input int     InpHistTage   = 45;       // Kalendertage M1-Historie beim Start (MSNR-Level, ATR)

//+------------------------------------------------------------------+
CTrade trade;
#define NMAX 400
double lv[NMAX]; int ro[NMAX]; bool fr[NMAX]; bool fl[NMAX]; int geb[NMAX]; int nl = 0;
// 4h-Kerzen
long   k4 = LONG_MIN; double o4 = 0, h4 = 0, l4 = 0, c4 = 0; bool p4ok = false; double po4 = 0, pc4 = 0; int b4 = 0;
// 10-Min-Kerzen
long   k10 = LONG_MIN; double o10 = 0, h10 = 0, l10 = 0, c10 = 0; int mi10 = 0, wt10 = 0;
double H10[3], L10[3]; int n10 = 0; double atr10 = 0, pcl10 = 0; bool atrOk = false;
double supLetzt = EMPTY_VALUE, resLetzt = EMPTY_VALUE;             // MSNR an der letzten M1-Kerze
// Auftraege
struct Setup { ulong ticket; int rest; };
Setup  offen[]; int tagNY = -1, nTag = 0; bool posVorher = false;
datetime letzteBar = 0, akt = 0; string meldung = "gestartet";

//+------------------------------------------------------------------+ Zeit
datetime NterSonntag(int jahr, int monat, int n)
{
   MqlDateTime s; s.year = jahr; s.mon = monat; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   datetime t = StructToTime(s); MqlDateTime d; TimeToStruct(t, d);
   s.day = 1 + (7 - d.day_of_week) % 7 + 7 * (n - 1); return StructToTime(s);
}
bool USSommer(datetime utc) { MqlDateTime d; TimeToStruct(utc, d); return utc >= NterSonntag(d.year, 3, 2) + 7 * 3600 && utc < NterSonntag(d.year, 11, 1) + 6 * 3600; }
int ServerOffset(datetime server)
{
   if(InpZeitModus == 0) return (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
   if(InpZeitModus == 2) return InpGMTOffset;
   return USSommer(server - 2 * 3600) ? 3 : 2;
}
datetime NY(datetime server) { datetime u = server - ServerOffset(server) * 3600; return u - (USSommer(u) ? 4 : 5) * 3600; }
int MinTag(datetime t) { return (int)(((long)t % 86400) / 60); }
long FloorDiv(long a, long b) { long q = a / b; if((a % b != 0) && ((a < 0) != (b < 0))) q--; return q; }

//+------------------------------------------------------------------+ MSNR-4h (wie ict_lib.msnr)
void Vier_Abschluss()                                              // 4h-Kerze (o4..c4) fertig: erst Flips mit ihrem Schluss, dann neues Level aus (vorige, diese)
{
   b4++; int w = 0;
   for(int q = 0; q < nl; q++)
   {
      if(b4 - geb[q] > InpMSNRAlter) continue;
      if(ro[q] == -1 && c4 > lv[q]) { ro[q] = 1; fr[q] = true; fl[q] = true; }
      else if(ro[q] == 1 && c4 < lv[q]) { ro[q] = -1; fr[q] = true; fl[q] = true; }
      lv[w] = lv[q]; ro[w] = ro[q]; fr[w] = fr[q]; fl[w] = fl[q]; geb[w] = geb[q]; w++;
   }
   nl = w;
   if(p4ok)
   {
      double neu = 0; int r_ = 0;
      if(pc4 > po4 && c4 < o4) { neu = pc4; r_ = -1; }
      else if(pc4 < po4 && c4 > o4) { neu = pc4; r_ = 1; }
      if(r_ != 0)
      {
         if(nl == NMAX) { for(int q = 0; q < NMAX - 1; q++) { lv[q] = lv[q + 1]; ro[q] = ro[q + 1]; fr[q] = fr[q + 1]; fl[q] = fl[q + 1]; geb[q] = geb[q + 1]; } nl--; }
         lv[nl] = neu; ro[nl] = r_; fr[nl] = true; fl[nl] = false; geb[nl] = b4; nl++;
      }
   }
   po4 = o4; pc4 = c4; p4ok = true;
}
void MSNR_M1(const MqlRates &r)                                    // Docht-Beruehrungen, dann naechste frische Unterst./Widerst. zum Schluss
{
   double bs = EMPTY_VALUE, br = EMPTY_VALUE;
   for(int q = 0; q < nl; q++)
   {
      if(!fr[q]) continue;
      if(ro[q] == -1 && r.high >= lv[q]) fr[q] = false;
      else if(ro[q] == 1 && r.low <= lv[q]) fr[q] = false;
      if(fr[q])
      {
         if(ro[q] == 1 && lv[q] <= r.close && (bs == EMPTY_VALUE || lv[q] > bs)) bs = lv[q];
         if(ro[q] == -1 && lv[q] >= r.close && (br == EMPTY_VALUE || lv[q] < br)) br = lv[q];
      }
   }
   supLetzt = bs; resLetzt = br;
}

//+------------------------------------------------------------------+ Handel
double Tick() { double t = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); return t > 0 ? t : _Point; }
double Runde(double p) { double t = Tick(); return NormalizeDouble(MathRound(p / t) * t, _Digits); }
double Lots()
{
   double x = InpLots;
   if(InpUSDjePunkt > 0) { double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); if(tv > 0 && ts > 0) x = InpUSDjePunkt / (tv / ts); }
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(st <= 0) st = 1;
   return MathMax(mn, MathMin(mx, MathFloor(x / st + 1e-9) * st));
}
bool HatPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong tk = PositionGetTicket(i); if(tk == 0 || !PositionSelectByTicket(tk)) continue;
     if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic) return true; }
   return false;
}
void AlleAuftraegeLoeschen()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   { ulong tk = OrderGetTicket(i); if(tk == 0 || !OrderSelect(tk)) continue;
     if(OrderGetString(ORDER_SYMBOL) == _Symbol && (ulong)OrderGetInteger(ORDER_MAGIC) == InpMagic) trade.OrderDelete(tk); }
   ArrayResize(offen, 0);
}
void PositionSchliessen(string grund)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong tk = PositionGetTicket(i); if(tk == 0 || !PositionSelectByTicket(tk)) continue;
     if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagic && trade.PositionClose(tk)) Print("FVG: raus (", grund, ")"); }
}
void Platzieren(int d, double ent, double sl, double rr)
{
   ent = Runde(ent); sl = Runde(sl); double R = (ent - sl) * d;
   if(R < InpRMin || R > InpRMax) return;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID); bool ok;
   if((d == 1 && ask <= ent) || (d == -1 && bid >= ent))                                 // schon durch das Limit -> sofort wie im Test (Fuellung zur Eroeffnung)
   {
      double e = d == 1 ? ask : bid, R2 = (e - sl) * d; if(R2 <= 0) return;
      double tp = Runde(e + d * rr * R2);
      ok = d == 1 ? trade.Buy(Lots(), _Symbol, 0, sl, tp, "FVG10 long") : trade.Sell(Lots(), _Symbol, 0, sl, tp, "FVG10 short");
      meldung = StringFormat("FVG %s sofort %.2f SL %.2f TP %.2f %s", d == 1 ? "KAUF" : "VERKAUF", e, sl, tp, ok ? "ok" : "FEHLER"); Print(meldung); return;
   }
   double tp = Runde(ent + d * rr * R);
   ok = d == 1 ? trade.BuyLimit(Lots(), ent, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "FVG10 long") : trade.SellLimit(Lots(), ent, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "FVG10 short");
   if(ok) { int n = ArraySize(offen); ArrayResize(offen, n + 1); offen[n].ticket = trade.ResultOrder(); offen[n].rest = InpGueltig; }
   meldung = StringFormat("FVG %s-Limit %.2f SL %.2f TP %.2f (%.1fR) %s", d == 1 ? "Kauf" : "Verkauf", ent, sl, tp, rr, ok ? "ok" : "FEHLER"); Print(meldung);
}
void Zehn_Abschluss(bool live)                                     // 10-Min-Kerze fertig (MSNR-Stand = letzte M1-Kerze dieser Kerze)
{
   double tr = atrOk ? MathMax(h10 - l10, MathMax(MathAbs(h10 - pcl10), MathAbs(l10 - pcl10))) : h10 - l10;
   atr10 = atrOk ? atr10 + (tr - atr10) / 14.0 : tr; atrOk = true; pcl10 = c10;
   // Ablauf offener Auftraege: nach 12 weiteren Kerzen loeschen
   for(int i = ArraySize(offen) - 1; i >= 0; i--)
   {
      offen[i].rest--;
      if(offen[i].rest <= 0) { if(live && OrderSelect(offen[i].ticket)) trade.OrderDelete(offen[i].ticket); for(int j = i; j < ArraySize(offen) - 1; j++) offen[j] = offen[j + 1]; ArrayResize(offen, ArraySize(offen) - 1); }
   }
   double hk2 = n10 >= 2 ? H10[1] : 0, lk2 = n10 >= 2 ? L10[1] : 0;                    // H10[0] = k-1, H10[1] = k-2 (vor dem Schieben)
   bool fvgOk = n10 >= 2 && mi10 >= InpVon && mi10 < InpBis && wt10 >= 1 && wt10 <= 5;
   if(fvgOk && live && nTag < InpMaxTag && !HatPosition())
   {
      if(l10 > hk2 && resLetzt != EMPTY_VALUE)                                            // bullisch
      {
         double ent = l10, sl = hk2 - InpPuffer * atr10, R = ent - sl, rr = R > 0 ? (resLetzt - ent) / R : 0;
         if(R > 0 && rr >= InpMinRR) Platzieren(1, ent, sl, MathMin(rr, InpMaxRR));
      }
      else if(h10 < lk2 && supLetzt != EMPTY_VALUE)                                       // baerisch
      {
         double ent = h10, sl = lk2 + InpPuffer * atr10, R = sl - ent, rr = R > 0 ? (ent - supLetzt) / R : 0;
         if(R > 0 && rr >= InpMinRR) Platzieren(-1, ent, sl, MathMin(rr, InpMaxRR));
      }
   }
   H10[1] = H10[0]; L10[1] = L10[0]; H10[0] = h10; L10[0] = l10; if(n10 < 3) n10++;
}
void Kerze(const MqlRates &r, bool live)
{
   datetime ny = NY(r.time); long lm = (long)ny / 60; int mi = MinTag(ny); int t = (int)((long)ny / 86400);
   MqlDateTime d; TimeToStruct(ny, d);
   if(t != tagNY) { tagNY = t; nTag = 0; if(live) AlleAuftraegeLoeschen(); else ArrayResize(offen, 0); }
   long kk10 = FloorDiv(lm, InpTF), kk4 = FloorDiv(lm - 1080, 240);
   if(k10 != LONG_MIN && kk10 != k10) Zehn_Abschluss(live);                           // zuerst 10-Min (nutzt MSNR der letzten M1-Kerze), dann 4h
   if(k4 != LONG_MIN && kk4 != k4) Vier_Abschluss();
   if(kk4 != k4) { k4 = kk4; o4 = r.open; h4 = r.high; l4 = r.low; } else { h4 = MathMax(h4, r.high); l4 = MathMin(l4, r.low); }
   c4 = r.close;
   if(kk10 != k10) { k10 = kk10; o10 = r.open; h10 = r.high; l10 = r.low; } else { h10 = MathMax(h10, r.high); l10 = MathMin(l10, r.low); }
   c10 = r.close; mi10 = mi; wt10 = d.day_of_week;
   MSNR_M1(r);
   if(live && mi + 1 >= InpExit && mi < 960) { AlleAuftraegeLoeschen(); if(HatPosition()) PositionSchliessen("15:55 NY"); }
}

//+------------------------------------------------------------------+
int OnInit()
{
   if((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   { string m = "EA STARTET NICHT: NETTING-Konto - Hedging-Konto noetig (laeuft neben anderen Nasdaq-EAs, sonst verrechnen sich die Positionen)."; Print(m); Alert(m); return INIT_FAILED; }
   trade.SetExpertMagicNumber(InpMagic); trade.SetDeviationInPoints(InpSlippage);
   MqlRates r[]; ArraySetAsSeries(r, false);
   datetime bis = iTime(_Symbol, PERIOD_M1, 1); int n = CopyRates(_Symbol, PERIOD_M1, bis - InpHistTage * 86400, bis, r);
   datetime jetzt0 = iTime(_Symbol, PERIOD_M1, 0); letzteBar = 0;
   for(int i = 0; i < n; i++) if(r[i].time < jetzt0) { Kerze(r[i], false); letzteBar = r[i].time; }   // nur fertige Kerzen
   PrintFormat("FVG: Historie %d M1-Kerzen, %d MSNR-4h-Level aktiv, ATR10 %.2f", n, nl, atr10);
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime t0 = iTime(_Symbol, PERIOD_M1, 0);
   if(t0 != 0 && t0 != akt)
   {
      akt = t0;
      MqlRates r[]; ArraySetAsSeries(r, false);
      // nur FERTIGE Kerzen (r.time < t0): CopyRates lieferte im MT5-Test die laufende Kerze mit -> jede Kerze wurde beim 1. Tick ausgewertet
      int n = CopyRates(_Symbol, PERIOD_M1, letzteBar + 60, t0 - 60, r);
      for(int i = 0; i < n; i++) if(r[i].time > letzteBar && r[i].time < t0) { Kerze(r[i], true); letzteBar = r[i].time; }
      if(n <= 0) letzteBar = t0 - 60;
   }
   bool pos = HatPosition();
   if(pos && !posVorher) { nTag++; AlleAuftraegeLoeschen(); Print("FVG: gefuellt - Trade ", nTag, " heute, andere Auftraege geloescht"); }
   posVorher = pos;
   int mi = MinTag(NY(TimeCurrent()));
   if(mi >= InpExit && mi < 960) { if(pos) PositionSchliessen("15:55 NY"); if(ArraySize(offen) > 0) AlleAuftraegeLoeschen(); }
   Comment(meldung, "\nMSNR-4h: Unterst. ", supLetzt == EMPTY_VALUE ? "-" : DoubleToString(supLetzt, _Digits), " | Widerst. ", resLetzt == EMPTY_VALUE ? "-" : DoubleToString(resLetzt, _Digits),
           " | Level ", nl, " | Trades heute ", nTag, " | Auftraege ", ArraySize(offen));
}
void OnDeinit(const int reason) { Comment(""); }
