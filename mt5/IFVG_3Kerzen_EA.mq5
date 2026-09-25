//+------------------------------------------------------------------+
//|  IFVG_3Kerzen_EA.mq5                                              |
//|  Gleiche Regeln wie das Pine-Skript "IFVG 3 Kerzen + CISD":       |
//|  Long:  1) baerische FVG aus genau 3 Kerzen (Hoch K3 < Tief K1,   |
//|            K2 baerisch), keine gestapelte 4-Kerzen-Luecke         |
//|         2) erste Kerze, die UEBER die Luecke schliesst, spaetestens|
//|            die 3. Kerze nach der FVG (IFVG)                        |
//|         3) CISD: diese Kerze bullisch, Schluss ueber Eroeffnung    |
//|            (bzw. Hoch) der ersten baerischen Kerze des Schubs      |
//|         4) diese Kerze mind. 1,5 x ATR(14) gross                    |
//|         Einstieg zum Kerzenschluss, Stop unter dem Tief des        |
//|         Musters, Ziel 1:1 (einstellbar). Short gespiegelt.         |
//|  Zeitfenster (deutsche Zeit, je An/Aus): 07-08, 10-11, 16-17 Uhr.  |
//|  Immer nur 1 Trade; Tagesschluss 16:10 NY (bzw. vor Ende der       |
//|  Broker-Handelszeit).                                              |
//|  ACHTUNG: im 5-Jahres-Backtest (Futures) PF 0,65-0,95 = Verlust.   |
//|  Nur zum Testen im Demokonto.                                      |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

enum ANAUS { AN = 0, AUS = 1 };
enum CISDART { CISD_EROEFFNUNG = 0, CISD_HOCHTIEF = 1 };
enum GROESSE { G_SPANNE = 0, G_KOERPER = 1 };

input group "Risiko"
input double  InpRiskUSD    = 150;     // Risiko je Trade in $
input double  InpMaxLots    = 1.0;     // Hoechstens so viele Lots
input bool    InpMinLot     = true;    // Mindestlot handeln, wenn Risiko kleiner (false = auslassen)
input int     InpMinStopPkt = 40;      // Min. Stop-Abstand in Punkten (_Point)

input group "Strategie"
input double  InpCRV        = 1.0;     // Ziel (x Stop-Abstand)
input int     InpMaxK       = 3;       // Inversion spaetestens nach ... Kerzen (1-3)
input CISDART InpCisd       = CISD_EROEFFNUNG; // CISD ueber/unter
input double  InpAtrMult    = 1.5;     // Inversionskerze mind. x ATR(14) (0 = aus)
input GROESSE InpAtrArt     = G_SPANNE; // Groesse gemessen als
input bool    InpLong       = true;    // Long
input bool    InpShort      = true;    // Short
input bool    InpNurNY      = false;   // Nur 08:00-12:00 New York (zusaetzlich zu den Zeitfenstern)

input group "Zeitfenster (deutsche Zeit)"
input ANAUS   InpZeitFilter = AN;      // Zeitfilter (An = nur in den Fenstern, Aus = ganzer Tag)
input ANAUS   InpFen1       = AN;      // 07:00 - 08:00
input ANAUS   InpFen2       = AN;      // 10:00 - 11:00
input ANAUS   InpFen3       = AN;      // 16:00 - 17:00

input group "Zeit (Serverzeit -> UTC)"
input int     InpZeitModus  = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int     InpGMTOffset  = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)
input int     InpFlatNY     = 1610;    // Tagesschluss (HHMM New York)
input int     InpVorSchluss = 5;       // Minuten vor Ende der Broker-Handelszeit flat

input group "Sonstiges"
input ulong   InpMagic      = 20260927; // Magic Number
input int     InpSlippage   = 50;       // Max. Abweichung (Punkte)
input bool    InpZeichnen   = true;     // FVGs einzeichnen

//+------------------------------------------------------------------+
struct Fvg { int dir; double top; double ref; datetime sZeit; datetime cZeit; double bRand; };
Fvg      offen[];
CTrade   trade;
datetime letzteKerze = 0;
string   meldung = "gestartet";

//+------------------------------------------------------------------+ Zeit
datetime NterSonntag(int jahr, int monat, int n)
{
   MqlDateTime s; s.year = jahr; s.mon = monat; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   datetime t = StructToTime(s);
   MqlDateTime d; TimeToStruct(t, d);
   s.day = 1 + (7 - d.day_of_week) % 7 + 7 * (n - 1);
   return StructToTime(s);
}
datetime LetzterSonntag(int jahr, int monat)
{
   MqlDateTime s; s.year = jahr; s.mon = monat + 1; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   if(monat == 12) { s.year = jahr + 1; s.mon = 1; }
   datetime t = StructToTime(s) - 86400;                // letzter Tag des Monats
   MqlDateTime d; TimeToStruct(t, d);
   return t - d.day_of_week * 86400;
}
bool USSommer(datetime utc)
{
   MqlDateTime d; TimeToStruct(utc, d);
   return utc >= NterSonntag(d.year, 3, 2) + 7 * 3600 && utc < NterSonntag(d.year, 11, 1) + 6 * 3600;
}
bool EUSommer(datetime utc)
{
   MqlDateTime d; TimeToStruct(utc, d);
   return utc >= LetzterSonntag(d.year, 3) + 3600 && utc < LetzterSonntag(d.year, 10) + 3600;
}
int ServerOffset(datetime server)
{
   if(InpZeitModus == 0) return (int)MathRound((double)(TimeTradeServer() - TimeGMT()) / 3600.0);
   if(InpZeitModus == 2) return InpGMTOffset;
   return USSommer(server - 2 * 3600) ? 3 : 2;
}
datetime UTC(datetime server) { return server - ServerOffset(server) * 3600; }
datetime NY(datetime server)  { datetime u = UTC(server); return u - (USSommer(u) ? 4 : 5) * 3600; }
datetime DE(datetime server)  { datetime u = UTC(server); return u + (EUSommer(u) ? 2 : 1) * 3600; }
int MinTag(datetime t) { return (int)(((long)t % 86400) / 60); }
int TagId(datetime server) { return (int)(((long)NY(server) + 6 * 3600) / 86400); }   // Handelstag beginnt 18:00 NY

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
      if(t >= 86400)
      {
         datetime v2, b2;
         if(SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)((d.day_of_week + 1) % 7), 0, v2, b2) && (int)v2 == 0) return 9999;
      }
      return (t - sek) / 60;
   }
   return 9999;
}
bool ImFenster(datetime server)
{
   if(InpNurNY) { int ny = MinTag(NY(server)); if(ny < 480 || ny >= 720) return false; }
   if(InpZeitFilter == AUS) return true;
   int m = MinTag(DE(server));
   return (InpFen1 == AN && m >= 420 && m < 480) || (InpFen2 == AN && m >= 600 && m < 660) || (InpFen3 == AN && m >= 960 && m < 1020);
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
void SchliesseAlle(string grund)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      if(!trade.PositionClose(tk)) Print("Schliessen fehlgeschlagen: ", trade.ResultRetcodeDescription());
   }
   meldung = "geschlossen: " + grund;
}
double Lots(double abst, bool kauf)
{
   double preis = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double v = 0;
   if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, kauf ? preis - abst : preis + abst, v) || v >= 0) return 0;
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double lots = MathFloor(InpRiskUSD / (-v) / step) * step;
   if(lots < mn) lots = InpMinLot ? mn : 0;
   return MathMin(lots, InpMaxLots);
}

//+------------------------------------------------------------------+ Kerzen-Logik
int IndexVon(const MqlRates &r[], int n, datetime t)
{
   for(int i = n - 1; i >= 0; i--) if(r[i].time == t) return i;
   return -1;
}
void ZeichneFvg(const Fvg &f, datetime t0, double a, double b)
{
   if(!InpZeichnen) return;
   string nm = "IFVG_" + IntegerToString((long)f.cZeit) + (f.dir > 0 ? "L" : "S");
   ObjectCreate(0, nm, OBJ_RECTANGLE, 0, t0, a, f.cZeit + PeriodSeconds() * (InpMaxK + 1), b);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, f.dir > 0 ? clrIndianRed : clrMediumSeaGreen);
   ObjectSetInteger(0, nm, OBJPROP_FILL, true); ObjectSetInteger(0, nm, OBJPROP_BACK, true);
}
// neue FVG mit Kerze 3 = k; danach Inversion auf Kerze k pruefen. Rueckgabe Richtung (0 = kein Signal), Stop-Abstand
int NeueKerze(const MqlRates &r[], int n, int k, double &abst)
{
   abst = 0;
   // ATR(14) als RMA bis zur Vorkerze
   double atr = 0; bool start = true;
   for(int i = 1; i < k; i++)
   {
      double tr = MathMax(r[i].high - r[i].low, MathMax(MathAbs(r[i].high - r[i - 1].close), MathAbs(r[i].low - r[i - 1].close)));
      atr = start ? tr : atr + (tr - atr) / 14.0; start = false;
   }
   // ---- 1) Inversion auf Kerze k fuer vorhandene FVGs
   int sig = 0;
   for(int q = ArraySize(offen) - 1; q >= 0; q--)
   {
      int c = IndexVon(r, n, offen[q].cZeit);
      bool weg = false;
      if(c < 0 || c >= k) { if(c < 0) weg = true; }
      else
      {
         int alt = k - c;
         if(alt == 1 && ((offen[q].dir == 1 && r[k].high < offen[q].bRand) || (offen[q].dir == -1 && r[k].low > offen[q].bRand))) weg = true;
         else if((offen[q].dir == 1 && r[k].close > offen[q].top) || (offen[q].dir == -1 && r[k].close < offen[q].top))
         {
            weg = true;
            bool richtig = offen[q].dir == 1 ? (r[k].close > r[k].open && r[k].close > offen[q].ref) : (r[k].close < r[k].open && r[k].close < offen[q].ref);
            double gr = InpAtrArt == G_SPANNE ? r[k].high - r[k].low : MathAbs(r[k].close - r[k].open);
            bool grOk = InpAtrMult <= 0 || gr >= InpAtrMult * atr;
            if(richtig && grOk && sig == 0)
            {
               int s = IndexVon(r, n, offen[q].sZeit); if(s < 0) s = c - 2;
               double ext = offen[q].dir == 1 ? r[k].low : r[k].high;
               for(int j = s; j <= k; j++) ext = offen[q].dir == 1 ? MathMin(ext, r[j].low) : MathMax(ext, r[j].high);
               double tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
               double ds = offen[q].dir == 1 ? r[k].close - ext + tick : ext - r[k].close + tick;
               if(ds >= InpMinStopPkt * _Point) { sig = offen[q].dir; abst = ds; }
            }
         }
         else if(alt >= InpMaxK) weg = true;
      }
      if(weg) { for(int j = q; j < ArraySize(offen) - 1; j++) offen[j] = offen[j + 1]; ArrayResize(offen, ArraySize(offen) - 1); }
   }
   // ---- 2) neue FVG mit Kerze 3 = k
   if(k >= 4)
   {
      if(InpLong && r[k].high < r[k - 2].low && r[k - 1].close < r[k - 1].open && !(r[k - 1].high < r[k - 3].low))
      {
         int s = k - 1; while(s - 1 >= 0 && r[s - 1].close < r[s - 1].open && (k - 1) - s < 19) s--;
         Fvg f; f.dir = 1; f.top = r[k - 2].low; f.ref = InpCisd == CISD_EROEFFNUNG ? r[s].open : r[s].high;
         f.sZeit = r[s].time; f.cZeit = r[k].time; f.bRand = r[k - 1].low;
         int m = ArraySize(offen); ArrayResize(offen, m + 1); offen[m] = f;
         ZeichneFvg(f, r[k - 2].time, r[k - 2].low, r[k].high);
      }
      if(InpShort && r[k].low > r[k - 2].high && r[k - 1].close > r[k - 1].open && !(r[k - 1].low > r[k - 3].high))
      {
         int s = k - 1; while(s - 1 >= 0 && r[s - 1].close > r[s - 1].open && (k - 1) - s < 19) s--;
         Fvg f; f.dir = -1; f.top = r[k - 2].high; f.ref = InpCisd == CISD_EROEFFNUNG ? r[s].open : r[s].low;
         f.sZeit = r[s].time; f.cZeit = r[k].time; f.bRand = r[k - 1].high;
         int m = ArraySize(offen); ArrayResize(offen, m + 1); offen[m] = f;
         ZeichneFvg(f, r[k - 2].time, r[k].low, r[k - 2].high);
      }
   }
   return sig;
}

//+------------------------------------------------------------------+
int OnInit()
{
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   if(InpMaxK < 1 || InpMaxK > 3) { Print("InpMaxK muss 1-3 sein"); return INIT_PARAMETERS_INCORRECT; }
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   datetime jetzt = TimeCurrent();
   ulong tk; bool hatPos = MeinePosition(tk);
   int nyMin = MinTag(NY(jetzt)), cut = (InpFlatNY / 100) * 60 + InpFlatNY % 100;
   bool gesperrt = (nyMin >= cut && nyMin < 18 * 60) || MinutenBisSchluss() <= InpVorSchluss;
   // Tagesschluss und Absicherung (Position vom Vortag)
   if(hatPos && (gesperrt || (PositionSelectByTicket(tk) && TagId((datetime)PositionGetInteger(POSITION_TIME)) != TagId(jetzt))))
   {
      SchliesseAlle(gesperrt ? "Tagesschluss" : "vom Vortag"); hatPos = false;
   }
   // nur einmal je neuer Kerze
   datetime t0 = iTime(_Symbol, _Period, 0);
   if(t0 == letzteKerze) return;
   letzteKerze = t0;
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, _Period, 0, 300, r);
   if(n < 50) return;
   int k = n - 2;                                                   // gerade fertig gewordene Kerze
   double abst = 0;
   int sig = NeueKerze(r, n, k, abst);
   string zeit = TimeToString(DE(r[k].time), TIME_MINUTES);
   if(sig != 0 && !hatPos && !gesperrt && ImFenster(r[k].time))
   {
      bool kauf = sig > 0;
      double lots = Lots(abst, kauf);
      double preis = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double sl = NormalizeDouble(preis - sig * abst, _Digits), tp = NormalizeDouble(preis + sig * InpCRV * abst, _Digits);
      if(lots > 0)
      {
         bool ok = kauf ? trade.Buy(lots, _Symbol, 0.0, sl, tp, "IFVG") : trade.Sell(lots, _Symbol, 0.0, sl, tp, "IFVG");
         meldung = ok ? StringFormat("IFVG %s %.2f Lot, SL %.2f, TP %.2f (Signal %s DE)", kauf ? "Long" : "Short", lots, sl, tp, zeit)
                      : "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription();
      }
      else meldung = "Risiko fuer Mindestlot zu gross, ausgelassen";
   }
   else if(sig != 0) meldung = StringFormat("Signal %s DE ausgelassen (%s)", zeit, hatPos ? "Position offen" : gesperrt ? "Tagesschluss" : "ausserhalb Zeitfenster");
   Comment(StringFormat("IFVG 3 Kerzen + CISD   Zeit DE %s   NY %s\nNur 08-12 NY: %s   Zeitfilter: %s  (07-08 %s | 10-11 %s | 16-17 %s)  jetzt %s\nOffene FVGs: %d\n%s",
           TimeToString(DE(jetzt), TIME_MINUTES), TimeToString(NY(jetzt), TIME_MINUTES), InpNurNY ? "an" : "aus", InpZeitFilter == AN ? "An" : "Aus",
           InpFen1 == AN ? "an" : "aus", InpFen2 == AN ? "an" : "aus", InpFen3 == AN ? "an" : "aus",
           ImFenster(jetzt) ? "IM FENSTER" : "ausserhalb", ArraySize(offen), meldung));
}
//+------------------------------------------------------------------+
