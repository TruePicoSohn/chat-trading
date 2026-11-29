//+------------------------------------------------------------------+
//|  NAS100_IBS_Rueckkauf_EA.mq5 (29.11.2026) - Nasdaq-Rueckkauf nach  |
//|  schwachem Tagesschluss, zwei Regeln aus r788 (200 Internet-        |
//|  Strategien, Quelle Quantified Strategies), streng geprueft r788b:   |
//|                                                                    |
//|  D01: IBS < 0,2 -> kaufen. Raus, wenn IBS > 0,8 oder nach 5 Tagen.   |
//|  D06: IBS < 0,25 UND RSI(21) < 45 -> kaufen. Raus beim ersten        |
//|       Schluss ueber dem Vortagesschluss.                            |
//|  IBS = (Schluss - Tief) / (Hoch - Tief) der KASSA-Sitzung           |
//|  09:30-16:00 New York (nicht die Broker-Tageskerze!).               |
//|  Entscheidung kurz vor dem Kassaschluss (Standard 15:58 NY, an       |
//|  US-Feiertagen/Halbtagen 12:58 NY), Ausfuehrung sofort.             |
//|  Groesse: je Regel 25 % des Kontos als Nennwert (100K -> 25.000 $   |
//|  Positionswert, bei Nasdaq 25.000 Pkt = 1 $ je Punkt). KEIN Stop    |
//|  (so getestet). Positionen laufen ueber Nacht (1-5 Tage).           |
//|  Test NQ 2010-2026 mit CFD-Kosten (1,5 Pkt + 0,02 %/Tag):           |
//|   D01 476 Trades PF 1,54 (2010-17 1,37 / 2018-26 1,60), 67 % Treffer |
//|   D06 181 Trades PF 2,13 (1,92 / 2,18), 72 % Treffer                |
//|   beide besser als Zufallskauftage gleicher Haltedauer (p < 0,05).   |
//|  Mit Nasdaq-V2 auf FTMO 100K 2021-26: +233 $/Monat, 0 Tage unter    |
//|  -5.000 $ (r789). ERST AUF DEMO laufen lassen. NICHT hier kompiliert.|
//|  Zeitrahmen des Charts egal (der EA liest M1/M5 selbst).            |
//+------------------------------------------------------------------+
#property copyright "chat-trading r788/r789"
#property version   "1.00"

#include <Trade/Trade.mqh>

input group "Regeln"
input bool   InpD01           = true;     // D01: IBS < 0,2 -> raus IBS > 0,8 / 5 Tage
input bool   InpD06           = true;     // D06: IBS < 0,25 & RSI21 < 45 -> raus Schluss > Vortag
input int    InpEntscheid     = 1558;     // Entscheidungszeit New York (HHMM), Kassaschluss 16:00
input int    InpEntscheidFrueh= 1258;     // an US-Feiertagen/Halbtagen (Schluss ~13:00 NY)
input string InpExtraTage     = "";       // weitere Fruehschluss-Tage (JJJJ.MM.TT, Komma)

input group "Groesse"
input double InpAnteil        = 25.0;     // Nennwert je Regel in % des Kontos (getestet/empfohlen: 25)
input double InpStartKapital  = 0.0;      // 0 = aktueller Kontostand, sonst feste Basis (z. B. 100000)
input double InpFesteLots     = 0.0;      // > 0: feste Lots statt Anteil
input double InpNotStopProzent= 0.0;      // 0 = kein Stop (getestet). > 0: Not-Stop in % vom Kurs (NICHT getestet)
input double InpMaxSpread     = 5.0;      // kein Einstieg, wenn der Spread groesser ist (Indexpunkte)

input group "Zeit (Serverzeit -> UTC)"
input int    InpZeitModus     = 1;        // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit (FTMO, Vantage), 2 = fester Offset
input int    InpGMTOffset     = 2;        // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "Sonstiges"
input ulong  InpMagic         = 20261240; // Magic D01 (D06 = Magic + 1)
input int    InpSlippage      = 50;       // Max. Abweichung (Punkte)

CTrade trade;
int    entschiedenTag = -1;
string meldung = "gestartet";
string FRUEH = "2024.01.15,2024.02.19,2024.03.29,2024.05.27,2024.06.19,2024.07.03,2024.07.04,2024.09.02,2024.11.28,2024.11.29,2024.12.24,2025.01.20,2025.02.17,2025.04.18,2025.05.26,2025.06.19,2025.07.03,2025.07.04,2025.09.01,2025.11.27,2025.11.28,2025.12.24,2026.01.19,2026.02.16,2026.04.03,2026.05.25,2026.06.19,2026.07.03,2026.09.07,2026.11.26,2026.11.27,2026.12.24,2027.01.18,2027.02.15,2027.03.26,2027.05.31,2027.06.18,2027.07.05,2027.09.06,2027.11.25,2027.11.26,2027.12.24";

//+------------------------------------------------------------------+ Zeit (wie die anderen EAs)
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
datetime NYzuServer(datetime ny)                                          // New-York-Zeit -> Serverzeit
{
   datetime u = ny + 5 * 3600; if(USSommer(u - 3600)) u = ny + 4 * 3600;
   return u + ServerOffset(u + 2 * 3600) * 3600;
}
int  HHMM(int x) { return (x / 100) * 60 + x % 100; }
int  NYTagNr(datetime ny) { return (int)((long)ny / 86400); }
int  NYMin(datetime ny) { return (int)(((long)ny % 86400) / 60); }
bool Werktag(datetime ny) { MqlDateTime d; TimeToStruct(ny, d); return d.day_of_week >= 1 && d.day_of_week <= 5; }
bool FruehTag(datetime ny)
{
   string s = TimeToString(ny, TIME_DATE);
   return StringFind(FRUEH, s) >= 0 || (StringLen(InpExtraTage) >= 10 && StringFind(InpExtraTage, s) >= 0);
}

//+------------------------------------------------------------------+ Kassa-Tagesdaten aus M5
// Liefert fuer die letzten 'tage' NY-Tage den Kassa-Schluss (letzte M5-Kerze vor 16:00 bzw. 13:00 NY) und Datum.
int KassaSchluesse(int tage, double &schluss[], int &tagnr[])
{
   ArrayResize(schluss, 0); ArrayResize(tagnr, 0);
   MqlRates r[]; ArraySetAsSeries(r, false);
   datetime bis = TimeCurrent(), von = bis - (datetime)(tage * 86400 * 1.5);
   int n = CopyRates(_Symbol, PERIOD_M5, von, bis, r);
   if(n <= 0) return 0;
   int tagAlt = -1; double cLetzt = 0; bool hat = false;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time); int tg = NYTagNr(ny), mi = NYMin(ny);
      int ende = FruehTag(ny) ? 13 * 60 : 16 * 60;
      if(tg != tagAlt)
      {
         if(hat && tagAlt >= 0) { int k = ArraySize(schluss); ArrayResize(schluss, k + 1); ArrayResize(tagnr, k + 1); schluss[k] = cLetzt; tagnr[k] = tagAlt; }
         tagAlt = tg; hat = false;
      }
      if(mi >= 570 && mi + 5 <= ende) { cLetzt = r[i].close; hat = true; }
   }
   int heute = NYTagNr(NY(TimeCurrent()));
   if(hat && tagAlt >= 0 && tagAlt != heute) { int k = ArraySize(schluss); ArrayResize(schluss, k + 1); ArrayResize(tagnr, k + 1); schluss[k] = cLetzt; tagnr[k] = tagAlt; }
   return ArraySize(schluss);
}
bool HeuteKassa(double &o, double &h, double &l, double &c, int &anzahl)  // 09:30 NY bis jetzt aus M1
{
   datetime nyJetzt = NY(TimeCurrent()); datetime nyStart = (datetime)(NYTagNr(nyJetzt) * 86400 + 570 * 60);
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, NYzuServer(nyStart), TimeCurrent(), r);
   if(n <= 0) return false;
   o = 0; h = -DBL_MAX; l = DBL_MAX; anzahl = 0;
   for(int i = 0; i < n; i++)
   {
      int mi = NYMin(NY(r[i].time)); if(NYTagNr(NY(r[i].time)) != NYTagNr(nyJetzt) || mi < 570) continue;
      if(anzahl == 0) o = r[i].open;
      h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); anzahl++;
   }
   c = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   h = MathMax(h, c); l = MathMin(l, c);
   return anzahl > 0;
}
double RSIWilder(const double &x[], int n, int per)                       // wie pandas ewm(alpha=1/per, adjust=False)
{
   if(n < per + 2) return EMPTY_VALUE;
   double g = 0, v = 0; bool start = true;
   for(int i = 1; i < n; i++)
   {
      double d = x[i] - x[i - 1], up = d > 0 ? d : 0, dn = d < 0 ? -d : 0;
      if(start) { g = up; v = dn; start = false; } else { g = g + (up - g) / per; v = v + (dn - v) / per; }
   }
   if(v == 0) return 100.0;
   return 100.0 - 100.0 / (1.0 + g / v);
}

//+------------------------------------------------------------------+ Positionen
ulong Position(ulong magic)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == magic) return t;
   }
   return 0;
}
string GVName(ulong magic) { return "IBS_" + _Symbol + "_" + (string)magic + "_einTag"; }
int EinstiegsTag(ulong magic, ulong ticket)
{
   if(GlobalVariableCheck(GVName(magic))) return (int)GlobalVariableGet(GVName(magic));
   if(PositionSelectByTicket(ticket)) return NYTagNr(NY((datetime)PositionGetInteger(POSITION_TIME)));
   return NYTagNr(NY(TimeCurrent()));
}
int TageSeit(int einTag, const int &tagnr[], int n, int heute)            // Kassaschluesse nach dem Einstiegstag (inkl. heute)
{
   int k = 0; for(int i = 0; i < n; i++) if(tagnr[i] > einTag) k++;
   if(heute > einTag) k++;
   return k;
}
double Lots(double preis)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(InpFesteLots > 0) return MathMax(mn, MathMin(mx, MathFloor(InpFesteLots / step) * step));
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || preis <= 0) return 0;
   double basis = InpStartKapital > 0 ? InpStartKapital : AccountInfoDouble(ACCOUNT_BALANCE);
   double nennJeLot = preis * tv / ts;                                     // Positionswert von 1 Lot in Kontowaehrung
   double lots = MathFloor((InpAnteil / 100.0 * basis / nennJeLot) / step) * step;
   if(lots < mn) return 0;
   return MathMin(lots, mx);
}
bool Kaufen(ulong magic, string name, int heute)
{
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask - bid > InpMaxSpread) { meldung = name + ": Spread zu gross (" + DoubleToString(ask - bid, 2) + "), warte"; return false; }
   double lots = Lots(ask);
   if(lots <= 0) { meldung = name + ": Lots unter Mindestgroesse - kein Trade"; return true; }
   double sl = InpNotStopProzent > 0 ? NormalizeDouble(ask * (1 - InpNotStopProzent / 100.0), _Digits) : 0;
   trade.SetExpertMagicNumber(magic);
   if(trade.Buy(lots, _Symbol, 0, sl, 0, name))
   {
      GlobalVariableSet(GVName(magic), heute);
      meldung = name + ": gekauft " + DoubleToString(lots, 2) + " Lots @ " + DoubleToString(ask, _Digits); Print(meldung); return true;
   }
   meldung = name + ": Kauf fehlgeschlagen " + (string)trade.ResultRetcode(); Print(meldung); return false;
}
bool Schliessen(ulong ticket, ulong magic, string grund)
{
   trade.SetExpertMagicNumber(magic);
   if(trade.PositionClose(ticket, InpSlippage)) { GlobalVariableDel(GVName(magic)); meldung = grund; Print(grund); return true; }
   meldung = grund + " - Schliessen fehlgeschlagen " + (string)trade.ResultRetcode(); Print(meldung); return false;
}

//+------------------------------------------------------------------+ Hauptlogik
void Entscheiden()
{
   datetime nyJ = NY(TimeCurrent()); int heute = NYTagNr(nyJ);
   double o, h, l, c; int anz;
   if(!HeuteKassa(o, h, l, c, anz)) { meldung = "keine Kassa-Daten heute"; entschiedenTag = heute; return; }
   int soll = (FruehTag(nyJ) ? HHMM(InpEntscheidFrueh) : HHMM(InpEntscheid)) - 570;
   if(anz < 0.6 * soll) { meldung = "zu wenig M1-Kerzen heute (" + (string)anz + ") - keine Entscheidung"; entschiedenTag = heute; return; }
   if(h <= l) { meldung = "Hoch = Tief - keine Entscheidung"; entschiedenTag = heute; return; }
   double ibs = (c - l) / (h - l);
   double sc[]; int tn[]; int n = KassaSchluesse(220, sc, tn);
   if(n < 60) { meldung = "zu wenig Tageshistorie (" + (string)n + " Tage) - M5-Verlauf laden"; return; }
   double cVor = sc[n - 1];
   double serie[]; ArrayResize(serie, n + 1); for(int i = 0; i < n; i++) serie[i] = sc[i]; serie[n] = c;
   double rsi21 = RSIWilder(serie, n + 1, 21);
   bool fertig = true;
   // ---------- D01
   if(InpD01)
   {
      ulong m = InpMagic, t = Position(m); bool rein = ibs < 0.2;
      if(t != 0)
      {
         int seit = TageSeit(EinstiegsTag(m, t), tn, n, heute);
         if(ibs > 0.8) Schliessen(t, m, StringFormat("D01 raus: IBS %.2f > 0,8", ibs));
         else if(seit >= 5)
         {
            if(rein) { GlobalVariableSet(GVName(m), heute); meldung = "D01: 5 Tage um, aber IBS < 0,2 -> Position bleibt (neu gezaehlt)"; }
            else Schliessen(t, m, StringFormat("D01 raus: %d Tage gehalten", seit));
         }
      }
      else if(rein) fertig = Kaufen(m, StringFormat("D01 IBS %.2f", ibs), heute) && fertig;
   }
   // ---------- D06
   if(InpD06)
   {
      ulong m = InpMagic + 1, t = Position(m); bool rein = ibs < 0.25 && rsi21 != EMPTY_VALUE && rsi21 < 45;
      if(t != 0)
      {
         if(c > cVor)
         {
            if(rein) meldung = "D06: Schluss > Vortag, aber Einstieg wieder erfuellt -> Position bleibt";
            else Schliessen(t, m, StringFormat("D06 raus: Schluss %.2f > Vortag %.2f", c, cVor));
         }
      }
      else if(rein) fertig = Kaufen(m, StringFormat("D06 IBS %.2f RSI21 %.1f", ibs, rsi21), heute) && fertig;
   }
   if(fertig) entschiedenTag = heute;                                       // bei zu grossem Spread im Fenster erneut versuchen
   Comment(StringFormat("NAS100 IBS-Rueckkauf | %s NY | IBS %.2f | RSI21 %.1f | Vortag %.2f | %s", TimeToString(nyJ, TIME_DATE | TIME_MINUTES), ibs, rsi21, cVor, meldung));
}
int OnInit()
{
   trade.SetDeviationInPoints(InpSlippage); EventSetTimer(10);
   PrintFormat("NAS100_IBS_Rueckkauf_EA: %s, D01 %s, D06 %s, Anteil %.0f %%, Entscheidung %04d NY (Fruehschluss %04d), Serveroffset %d",
               _Symbol, InpD01 ? "an" : "aus", InpD06 ? "an" : "aus", InpAnteil, InpEntscheid, InpEntscheidFrueh, ServerOffset(TimeCurrent()));
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { EventKillTimer(); Comment(""); }
void OnTimer()
{
   datetime nyJ = NY(TimeCurrent()); int heute = NYTagNr(nyJ), mi = NYMin(nyJ);
   if(!Werktag(nyJ) || entschiedenTag == heute) return;
   int zeit = FruehTag(nyJ) ? HHMM(InpEntscheidFrueh) : HHMM(InpEntscheid);
   if(mi >= zeit && mi <= zeit + 1) Entscheiden();                          // 2-Minuten-Fenster
}
void OnTick() { OnTimer(); }                                               // Strategietester: Timer laeuft dort nur grob
