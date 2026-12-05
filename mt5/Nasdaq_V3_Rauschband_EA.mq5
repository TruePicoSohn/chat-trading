//+------------------------------------------------------------------+
//|  Nasdaq_V3_Rauschband_EA.mq5  (05.12.2026)                         |
//|  Baustein "V3 Rauschband" des Nasdaq-Verbunds (r819/r821).         |
//|  Paper Zarattini/Aziz/Barbon "Beat the Market" (Intraday-Momentum).|
//|  Getestet: 16 Jahre NQ/MNQ (r587 robust, 54/54 Nachbarn PF>=1,05), |
//|  625 echte Tick-Tage 2024-26: Minute PF 1,30 = Tick PF 1,30 (r821b).|
//|                                                                    |
//|  REGEL (Zeiten New York, nur RTH 09:30-16:00):                     |
//|  - Tag zaehlt nur, wenn die erste RTH-Kerze um 09:30 beginnt.      |
//|  - Rauschband je Pruefzeit: sigma = Mittel der letzten 14 Tage von |
//|    |Schluss(Pruefzeit)/Eroeffnung(09:30) - 1| (mind. 5 Werte).      |
//|  - Oben = max(Eroeffnung, Vortagesschluss) x (1 + sigma),          |
//|    Unten = min(Eroeffnung, Vortagesschluss) x (1 - sigma).         |
//|  - Pruefung alle 30 Min (10:00, 10:30 ... 15:30) mit dem Schluss   |
//|    der letzten 1-Min-Kerze davor:                                  |
//|      flat:  Schluss > Oben -> KAUF, Schluss < Unten -> VERKAUF      |
//|      long:  Schluss < max(Oben, VWAP) -> raus (bei Schluss < Unten  |
//|             sofort umdrehen auf short)                             |
//|      short: Schluss > min(Unten, VWAP) -> raus (bei > Oben long)    |
//|  - Alles flat um 16:00. KEIN fester Stop im Test (Not-Stop optional)|
//|  - Feiertage wie im Pine-Skript 3in1 (Schalter).                   |
//|                                                                    |
//|  Groesse: "$ je Punkt" (2 = wie 1 MNQ; CFD US100/NAS100: Lots       |
//|  werden aus Tick-Wert berechnet). 0 = feste Lots.                  |
//|  Chart: M1 (beliebig, gerechnet wird immer auf M1).                 |
//|  Strategietester: "Jeder Tick basierend auf echten Ticks".          |
//|  Laeuft parallel zu Kern_Bot_..._V2 und Nasdaq_FVG10_MSNR4h_EA      |
//|  (eigene Magic Numbers; Hedging-Konto noetig, z. B. FTMO MT5).      |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict
#include <Trade/Trade.mqh>

input group "V3 Rauschband (getestet: 14 Tage, Band x1,0, VWAP-Trail an, alle 30 Min)"
input int     InpTage       = 14;      // Rauschband: Tage
input double  InpMult       = 1.0;     // Band-Multiplikator
input bool    InpVWAPTrail  = true;    // Ausstieg an max(Band, VWAP) (getestet: an)
input int     InpTakt       = 30;      // Pruef-Takt (Minuten ab 09:30)
input bool    InpFeiertage  = true;    // Feiertage aus dem 3in1-Skript auslassen

input group "Groesse / Risiko"
input double  InpUSDjePunkt = 2.0;     // $ je Punkt (2 = 1 MNQ; 0 = feste Lots)
input double  InpLots       = 1;       // feste Lots (nur wenn $ je Punkt = 0)
input double  InpNotStopPro = 0.0;     // Not-Stop in % vom Einstieg (0 = aus, wie getestet; z. B. 1.5 fuer Prop-Konten)

input group "Zeit (Serverzeit -> New York)"
input int     InpZeitModus  = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit (FTMO), 2 = fester Offset
input int     InpGMTOffset  = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "Sonstiges"
input ulong   InpMagic      = 20261211; // Magic Number
input int     InpSlippage   = 50;       // max. Abweichung (Punkte)
input int     InpHistTage   = 40;       // Kalendertage M1-Historie beim Start (fuer das Rauschband)

//+------------------------------------------------------------------+
CTrade trade;
#define NK 13                                  // Pruefzeiten je Tag (390/30 = 13, genutzt 12)
#define NH 60                                  // Tage im Speicher
double   hist[NH][NK]; bool histOk[NH][NK]; int nHist = 0;
double   heute[NK]; bool heuteOk[NK];
int      tagNY = -1; bool tagGueltig = false, tagRTH = false;
double   dOpen = 0, vc = 0, letzterRTH = 0, schlussHeute = 0; bool vcOk = false, letzterOk = false;
double   cpv = 0, cv = 0;
datetime letzteBar = 0, akt = 0;
string   meldung = "gestartet";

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

bool Feiertag(datetime ny)                     // wie skipHol im 3in1-Skript (r585 feiertag)
{
   MqlDateTime d; TimeToStruct(ny, d); int mo = d.mon, dom = d.day, dow = (d.day_of_week + 6) % 7; int occ = (dom - 1) / 7 + 1;   // dow: Mo=0 .. So=6
   if(mo == 1 && dow == 0 && occ == 3) return true;
   if(mo == 2 && dow == 0 && occ == 3) return true;
   if(mo == 5 && dow == 0 && dom > 24) return true;
   if(mo == 6 && (dom == 19 || (dom == 18 && dow == 4) || (dom == 20 && dow == 0))) return true;
   if(mo == 7 && (dom == 3 || dom == 4 || (dom == 5 && dow == 0))) return true;
   if(mo == 9 && dow == 0 && occ == 1) return true;
   if(mo == 11 && dow == 3 && occ == 4) return true;
   if(mo == 11 && dow == 4 && dom >= 23 && dom <= 29) return true;
   if(mo == 12 && dom == 24) return true;
   string s = StringFormat("%04d-%02d-%02d", d.year, mo, dom);
   return s == "2024-03-29" || s == "2025-04-18" || s == "2026-04-03";
}

//+------------------------------------------------------------------+ Handel
double Lots()
{
   double x = InpLots;
   if(InpUSDjePunkt > 0)
   {
      double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
      if(tv > 0 && ts > 0) x = InpUSDjePunkt / (tv / ts);
   }
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(st <= 0) st = 1;
   return MathMax(mn, MathMin(mx, MathFloor(x / st + 1e-9) * st));
}
int Position()                                 // +1 long, -1 short, 0 flat (nur eigene Magic)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !PositionSelectByTicket(tk)) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      return PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
   }
   return 0;
}
void Schliessen(string grund)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !PositionSelectByTicket(tk)) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(trade.PositionClose(tk)) Print("V3: raus (", grund, ")");
   }
}
void Oeffnen(int d, string grund)
{
   double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); if(tick <= 0) tick = _Point;
   double px = d == 1 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID), sl = 0;
   if(InpNotStopPro > 0) sl = NormalizeDouble(MathRound((px * (1 - d * InpNotStopPro / 100.0)) / tick) * tick, _Digits);
   bool ok = d == 1 ? trade.Buy(Lots(), _Symbol, 0, sl, 0, "V3 long") : trade.Sell(Lots(), _Symbol, 0, sl, 0, "V3 short");
   meldung = StringFormat("V3 %s (%s) %s", d == 1 ? "KAUF" : "VERKAUF", grund, ok ? "ok" : "FEHLER");
   Print(meldung);
}

//+------------------------------------------------------------------+ Logik je abgeschlossener M1-Kerze
void TagAbschliessen()
{
   if(!tagRTH || !tagGueltig) return;
   if(nHist == NH) { for(int i = 0; i < NH - 1; i++) for(int k = 0; k < NK; k++) { hist[i][k] = hist[i + 1][k]; histOk[i][k] = histOk[i + 1][k]; } nHist--; }
   for(int k = 0; k < NK; k++) { hist[nHist][k] = heute[k]; histOk[nHist][k] = heuteOk[k]; }
   nHist++;
   letzterRTH = schlussHeute; letzterOk = true;                // Vortagesschluss nur aus gueltigen Tagen (wie Python)
}
double Sigma(int k)
{
   double s = 0; int n = 0;
   for(int i = MathMax(0, nHist - InpTage); i < nHist; i++) if(histOk[i][k]) { s += hist[i][k]; n++; }
   return n >= 5 ? s / n : -1;
}
void Kerze(const MqlRates &r, bool live)
{
   datetime ny = NY(r.time); int t = (int)((long)ny / 86400), mi = MinTag(ny);
   if(t != tagNY)
   {
      TagAbschliessen();
      tagNY = t; tagRTH = false; tagGueltig = false; cpv = 0; cv = 0;
      for(int k = 0; k < NK; k++) { heute[k] = 0; heuteOk[k] = false; }
   }
   if(mi < 570 || mi >= 960) return;
   if(!tagRTH)
   {
      tagRTH = true; tagGueltig = (mi == 570); dOpen = r.open;
      if(tagGueltig) { vc = letzterRTH; vcOk = letzterOk; }
   }
   if(!tagGueltig) return;
   schlussHeute = r.close;
   double hlc3 = (r.high + r.low + r.close) / 3.0, v = r.tick_volume > 0 ? (double)r.tick_volume : 1.0;
   cpv += hlc3 * v; cv += v;
   int me = mi + 1;                                             // Kerzenende
   if(me < 570 + InpTakt || me >= 960 || (me - 570) % InpTakt != 0) return;
   int k = (me - 570) / InpTakt - 1; if(k < 0 || k >= NK) return;
   double sig = Sigma(k);
   heute[k] = MathAbs(r.close / dOpen - 1.0); heuteOk[k] = true;
   if(!live) return;
   MqlDateTime d; TimeToStruct(ny, d);
   bool aktiv = d.day_of_week >= 1 && d.day_of_week <= 5 && !(InpFeiertage && Feiertag(ny));
   if(!aktiv || sig < 0 || !vcOk) return;
   double up = MathMax(dOpen, vc) * (1 + InpMult * sig), lo = MathMin(dOpen, vc) * (1 - InpMult * sig), vw = cv > 0 ? cpv / cv : 0;
   double stopL = (InpVWAPTrail && vw > 0) ? MathMax(up, vw) : up, stopS = (InpVWAPTrail && vw > 0) ? MathMin(lo, vw) : lo;
   bool goL = r.close > up, goS = r.close < lo; int pos = Position();
   meldung = StringFormat("V3 %02d:%02d NY | Schluss %.2f | Band %.2f / %.2f | VWAP %.2f | Pos %d", me / 60, me % 60, r.close, lo, up, vw, pos);
   if(pos == 1 && r.close < stopL) { Schliessen("unter Band/VWAP"); if(goS) Oeffnen(-1, "Umkehr"); }
   else if(pos == -1 && r.close > stopS) { Schliessen("ueber Band/VWAP"); if(goL) Oeffnen(1, "Umkehr"); }
   else if(pos == 0) { if(goL) Oeffnen(1, "ueber Band"); else if(goS) Oeffnen(-1, "unter Band"); }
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
   PrintFormat("V3: Historie %d M1-Kerzen, %d Tage im Rauschband-Speicher", n, nHist);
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
      int n = CopyRates(_Symbol, PERIOD_M1, letzteBar + 60, t0 - 60, r);        // alle abgeschlossenen Kerzen seit der letzten
      for(int i = 0; i < n; i++) if(r[i].time > letzteBar && r[i].time < t0) { Kerze(r[i], true); letzteBar = r[i].time; }
      if(n <= 0) letzteBar = t0 - 60;
   }
   int mi = MinTag(NY(TimeCurrent()));
   if((mi >= 960 || mi < 570) && Position() != 0) Schliessen("16:00 NY");
   Comment(meldung);
}
void OnDeinit(const int reason) { Comment(""); }
