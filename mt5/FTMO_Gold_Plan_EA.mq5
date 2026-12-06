//+------------------------------------------------------------------+
//|  STAND 06.12.2026 (Nutzerwunsch, r851): NEU Teil "TREND" - Gold-   |
//|  Trendfolger auf TAGESKERZEN im selben EA (eigene Magic 20261264). |
//|  Standard Modus 2: Schluss > 55-Tage-Hoch UND > SMA200 -> long zur |
//|  naechsten Tageseroeffnung, Stop 2 x ATR20, raus bei Schluss unter |
//|  20-Tage-Tief. Haelt Tage bis Wochen (FTMO Swing erlaubt).         |
//|  ACHTUNG Test r851 (2009-2026, Kosten + Swap): 2009-17 PF 0,87     |
//|  (VERLUST im Gold-Baerenmarkt 2013-15), 2018-26 PF 3,44 - nur im   |
//|  Aufwaertstrend profitabel, nur ~2 Trades/Jahr. Vorab-Kriterium    |
//|  NICHT bestanden -> klein: 0,5 % Risiko. NICHT kompiliert.         |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  FTMO_Gold_Plan_EA  - FTMO 100K PLAN (29.11.2026, Investor-PDF r750)  |
//|  Gleiche Regeln wie Gold_Nacht_AltNeu_Vantage_Asien_EA ; nur die Standardwerte sind fuer FTMO   |
//|  100K eingestellt: NEU 0,625 % + ALT 0,625 % (zusammen 1,25 %), Longs bis 02:00   |
//|  (taegliche Pause < 2 Std., Mo-Do, nie ueber das Wochenende - bei     |
//|  FTMO erlaubt), Startkapital 100.000, Konto-Stopp aus, Magic 20261231.|
//|  Rechnung r748b/r750: Index 1,25 % + Gold 1,25/0,625 % + BTC 0,625 %|
//|  = Median ~2.750 $/Monat je 100K (FTMO-Regeln, 24 Monate).         |
//|  Empfohlen: FTMO 2-Step SWING (keine News-/Pausen-Regel). Margin    |
//|  fuer BTC im Swing-Konto vorher pruefen. NICHT hier kompiliert.     |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Gold_Nacht_AltNeu_Vantage_Asien_EA.mq5 (28.11.2026)              |
//|  = Gold_Nacht_AltNeu_Vantage_Feiertag_EA + LONG UEBER NACHT (r724   |
//|  G2, nur Live-/MT5-Konto, NICHT fuer Prop-Firmen): Ist um 16:25 NY  |
//|  eine LONG-Position offen, bleibt sie bis 02:00 NY des naechsten   |
//|  Handelstages offen (Gold steigt nachts in Asien), Stop bleibt.     |
//|  Nur Mo-Do, nicht vor Feiertagen; Shorts weiter um 16:25 raus.      |
//|  Python 2009-2026: +4.504 statt +2.859 $/oz je Einheit, PF 1,85    |
//|  statt 1,55, Rueckgang 272 statt 330; besser in 4 von 5 Bloecken    |
//|  (2021-23 schwaecher), auch mit doppelten Uebernacht-Kosten.        |
//|  Swap (Mittwoch dreifach) zahlt der Broker-Kurs - im Test geschaetzt|
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Gold_Nacht_AltNeu_Vantage_Feiertag_EA.mq5 (28.11.2026)           |
//|  = Gold_Nacht_AltNeu_Vantage_EA mit Feiertagsliste 2021-2027 statt |
//|  erst ab 26.11.2026: US-Feiertage, Halbtage, Karfreitag (Handel    |
//|  endet dort ~13:30 NY, der 16:25-Ausstieg kaeme nie). Live war die |
//|  alte Fassung schon geschuetzt (Liste ab heute + Schliessen beim   |
//|  Sitzungswechsel); die laengere Liste macht MT5-Backtests 2021-26  |
//|  gleich. Sonst unveraendert.                                       |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Gold_Nacht_AltNeu_Vantage_EA.mq5 - Live-Konto Vantage (28.11.2026)|
//|  = Gold_Nacht_AltNeu_FTMO_EA (gleiche Regeln ALT + NEU) mit        |
//|  ZINSESZINS ueber Risiko in % vom aktuellen Konto je Teil-Bot      |
//|  (Standard NEU 1 % + ALT 1 %, entspricht dem FTMO-Test x1,25).     |
//|  KLEINES KONTO: Mindest-Lot XAUUSD (meist 0,01 = 1 $/Pkt) wird     |
//|  trotzdem gehandelt, solange sein Risiko hoechstens "Mindest-Lot   |
//|  bis %" ist (Standard 25 %); waeren ALT+NEU zusammen mehr, nur NEU. |
//|  Bei 200 $ und ~42 $ Stop (0,5 x ATR): 0,01 Lot = ~21 % je Trade -  |
//|  ~20x so viel wie getestet. Konto-Stopp unter 40 % vom Start.      |
//|  FTMO-Schutz und FTMO-Felder entfallen. ERST AUF DEMO TESTEN.      |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Gold_Nacht_AltNeu_FTMO_EA.mq5 - FTMO-Fassung (28.11.2026)        |
//|  = Gold_Nacht_GNF_AltNeu_EA mit 0,20 + 0,20 Lot x Einsatz 1,25     |
//|  (= 0,25 + 0,25 Lot), FTMO-Schutz (Trade auslassen, wenn der volle  |
//|  Stop die Tages- oder Gesamtgrenze reissen koennte, inkl. offener   |
//|  Positionen anderer EAs), Zinseszins-Schalter (Standard AUS) und    |
//|  Anzeige des auszahlbaren Betrags ueber Start + 10.000 $ Puffer.    |
//|  Urspruenglicher Kopf:                                             |
//|  Gold_Nacht_GNF_AltNeu_EA.mq5 - Gold-Nacht-Fortsetzung ALT + NEU  |
//|  Zwei Regeln in einem EA, jede einzeln abschaltbar:               |
//|   NEU: Nachtbewegung > 0,75 x ATR20 (empfohlen, PF 2,07 2009-26)  |
//|   ALT: Nachtbewegung > 0,50 x ATR20 (PF 1,38; Tage 0,5-0,75 allein |
//|        nur PF 1,06 - zum Abschalten: InpAltAktiv = false)          |
//|  Nachtbewegung = Schluss der M1-Kerze 08:19 NY minus Eroeffnung    |
//|  der ersten M1-Kerze ab 20:00 NY (Vorabend). Um 08:20 NY Einstieg  |
//|  in diese Richtung (Market), Stop 0,5 x ATR20 vom Einstieg, KEIN   |
//|  Ziel, Ausstieg spaetestens 16:25 NY, max. 1 Einstieg je Tag.      |
//|  Beide aktiv: Tage 0,5-0,75 -> nur ALT-Lots, Tage > 0,75 ->        |
//|  ALT-Lots + NEU-Lots als EINE Position (gleicher Stop/Ausstieg;    |
//|  geht auf Netting- und Hedging-Konten).                            |
//|  ATR20 = Wilder-ATR(20) der Gold-Handelstage 18:00-16:55 NY (M5).  |
//|  Nie ueber Nacht: Position vom Vortag wird sofort geschlossen.     |
//|  Backtest je 0,10 Lot (korrigierte Zeiten, r664): ALT+NEU 1x/2x    |
//|  PF 1,55, Rueckgang 3.297 $; NEU allein 2x: PF 2,07, Rueckgang     |
//|  2.196 $ bei fast gleichem Gewinn -> NEU allein ist besser.        |
//|  Deutsche Zeit meist: Einstieg 14:20, Ausstieg 22:25.             |
//|  Chart: XAUUSD, beliebiger Zeitrahmen. Max. Balken >= 100000.      |
//|  Regel rueckblickend gefunden -> zuerst 4-6 Wochen DEMO.           |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>

input group "Bot NEU (empfohlen)"
input bool    InpNeuAktiv   = true;    // NEU aktiv
input double  InpNeuSchwelle= 0.75;    // NEU: Mindest-Nachtbewegung (x ATR20)
input double  InpNeuLots    = 0.20;    // NEU: Basis-Lots (XAUUSD 1 Lot = 100 oz; x Einsatzfaktor)
input double  InpNeuRisiko  = 0.625;    // NEU: Risiko je Trade in % (nur Lot-Modus 1)

input group "Bot ALT (abschaltbar)"
input bool    InpAltAktiv   = true;    // ALT aktiv (false = nur NEU handeln)
input double  InpAltSchwelle= 0.5;     // ALT: Mindest-Nachtbewegung (x ATR20)
input double  InpAltLots    = 0.20;    // ALT: Basis-Lots (x Einsatzfaktor)
input double  InpAltRisiko  = 0.625;    // ALT: Risiko je Trade in % (nur Lot-Modus 1)

input group "Regel (gemeinsam, getestet)"
input double  InpStopATR    = 0.5;     // Stop (x ATR20) vom Einstieg
input int     InpATRTage    = 20;      // ATR-Laenge (Handelstage, Wilder)
input int     InpMinTage    = 20;      // mind. fertige Handelstage vor dem ersten Trade

input group "Zeiten (New York, HHMM)"
input int     InpNacht      = 2000;    // Nachtbeginn (Vorabend)
input int     InpEinstieg   = 820;     // Einstieg
input int     InpAusstieg   = 1625;    // Zeitausstieg (spaetestens)
input int     InpTagEnde    = 1655;    // Handelstag-Ende fuer die ATR
input int     InpFenster    = 5;       // Minuten nach 08:20, in denen noch eingestiegen werden darf
input bool    InpLongNacht  = true;    // Long-Positionen ueber Nacht halten (nur Live/MT5, nicht Prop; Mo-Do, nicht vor Feiertagen)
input int     InpNachtAus   = 200;     // Ausstieg der gehaltenen Longs (HHMM NY, naechster Handelstag)

input group "Positionsgroesse"
input int     InpLotModus   = 1;       // 1 = Risiko in % vom Konto je Teil-Bot (Zinseszins, Standard), 0 = feste Lots

input group "Filter"
input double  InpMaxSpread  = 1.50;    // Max. Spread ($) um 08:20, sonst kein Trade
input string  InpFeiertage  = "";      // weitere Tage ohne Handel (JJJJ-MM-TT, mit Komma); 2021-2027 sind fest eingebaut

input group "Zeit (Serverzeit -> UTC)"
input int     InpZeitModus  = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int     InpGMTOffset  = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)

input group "Sonstiges"
input ulong   InpMagic      = 20261231; // Magic Number (Vantage-Fassung; Kern Vantage: 20261210)
input int     InpSlippage   = 50;       // Max. Abweichung (Punkte)

input group "TREND - Gold-Trendfolger Tageskerzen (r851, Vorab NICHT bestanden: nur Aufwaertstrend)"
input bool    InpTR_An      = false;    // Trendfolger an (Nutzerwunsch; 2009-17 PF 0,87, nicht im FTMO-Plan gerechnet -> Standard AUS)
input int     InpTR_Modus   = 2;        // 1 = Donchian 55/20 long+short, 2 = Donchian long nur ueber SMA200 (Standard), 3 = SMA20/100 long+short, 4 = SMA20/100 nur long
input double  InpTR_Risiko  = 0.5;      // Risiko in % vom Konto bis zum Stop
input double  InpTR_MaxLots = 5.0;      // hoechstens so viele Lots
input ulong   InpTR_Magic   = 20261264; // Magic Trendfolger (Nacht-Teil hat 20261231)

input group "Live-Konto Vantage (Zinseszins: Risiko in % vom aktuellen Konto, siehe NEU/ALT Risiko)"
input double  InpMaxRisikoMinLot = 25.0;    // Mindest-Lot trotzdem handeln, wenn sein Risiko hoechstens x % ist (0 = nie)
input double  InpStartKapital    = 100000;    // Startkapital (fuer Konto-Stopp und Anzeige)
input double  InpKontoStopp      = 0;       // keine neuen Trades unter x % vom Startkapital (0 = aus)
const double  InpEinsatz      = 1.0;        // (FTMO-Felder fest aus)
const bool    InpZinseszins   = false;
const double  InpZinsMin      = 1.0;
const double  InpZinsMax      = 1.0;
const bool    InpFTMOSchutz   = false;
const double  InpTagesgrenze  = 1e9;
const double  InpGesamtgrenze = 1e9;
const double  InpSicherheit   = 0;
const double  InpPuffer       = 0;

//+------------------------------------------------------------------+
CTrade   trade;
string   meldung = "gestartet";
int      entschiedenTag = -1;
double   letzteATR = 0, letzteNacht = 0;
int      letzteTage = 0;

//+------------------------------------------------------------------+ Zeit
datetime NterSonntag(int jahr, int monat, int n)
{
   MqlDateTime s; s.year = jahr; s.mon = monat; s.day = 1; s.hour = 0; s.min = 0; s.sec = 0;
   datetime t = StructToTime(s);
   MqlDateTime d; TimeToStruct(t, d);
   s.day = 1 + (7 - d.day_of_week) % 7 + 7 * (n - 1);
   return StructToTime(s);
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
int MinTag(datetime t)        { return (int)(((long)t % 86400) / 60); }
int HHMM(int x)               { return (x / 100) * 60 + x % 100; }
int TsMin(int m)              { return ((m - 1080) % 1440 + 1440) % 1440; }                     // Minuten seit 18:00 NY
// US-Feiertage, Halbtage, Karfreitag 2021-2027: kein Gold-Trade (Handel endet ~13:30 NY; im Python-Test fehlen diese Tage ebenfalls)
string FEIERTAGE_FEST = "2021-01-01,2021-01-18,2021-02-15,2021-04-02,2021-05-31,2021-07-05,2021-09-06,2021-11-25,2021-11-26,2021-12-24,2022-01-17,2022-02-21,2022-04-15,2022-05-30,2022-06-20,2022-07-04,2022-09-05,2022-11-24,2022-11-25,2022-12-26,2023-01-02,2023-01-16,2023-02-20,2023-04-07,2023-05-29,2023-06-19,2023-07-03,2023-07-04,2023-09-04,2023-11-23,2023-11-24,2023-12-25,2024-01-01,2024-01-15,2024-02-19,2024-03-29,2024-05-27,2024-06-19,2024-07-03,2024-07-04,2024-09-02,2024-11-28,2024-11-29,2024-12-24,2024-12-25,2025-01-01,2025-01-09,2025-01-20,2025-02-17,2025-04-18,2025-05-26,2025-06-19,2025-07-03,2025-07-04,2025-09-01,2025-11-27,2025-11-28,2025-12-24,2025-12-25,2026-01-01,2026-01-19,2026-02-16,2026-04-03,2026-05-25,2026-06-19,2026-07-03,2026-09-07,2026-11-26,2026-11-27,2026-12-24,2026-12-25,2027-01-01,2027-01-18,2027-02-15,2027-03-26,2027-05-31,2027-06-18,2027-07-05,2027-09-06,2027-11-25,2027-11-26,2027-12-24";
int TagId(datetime server)    { return (int)(((long)NY(server) + 6 * 3600) / 86400); }          // Handelstag: Sitzung ab 18:00 gehoert zum Folgetag

string TagText(int tagId)
{
   string s = TimeToString((datetime)((long)tagId * 86400), TIME_DATE);                            // JJJJ.MM.TT
   StringReplace(s, ".", "-");
   return s;
}

//+------------------------------------------------------------------+ Positionen
bool NachtErlaubt(int posTag)                              // Long ueber Nacht nur Mo-Do und wenn der naechste Handelstag kein Feiertag ist
{
   MqlDateTime d; TimeToStruct((datetime)((long)posTag * 86400), d);
   if(d.day_of_week < 1 || d.day_of_week > 4) return false;
   string n = TagText(posTag + 1);
   return StringFind(FEIERTAGE_FEST, n) < 0 && !(StringLen(InpFeiertage) >= 10 && StringFind(InpFeiertage, n) >= 0);
}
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
void Schliessen(ulong tk, string grund)
{
   if(trade.PositionClose(tk)) { meldung = "geschlossen: " + grund; Print("GNF ", meldung); }
   else Print("GNF Schliessen fehlgeschlagen (", grund, "): ", trade.ResultRetcodeDescription(), " - BITTE PRUEFEN!");
}
bool HeuteSchonGehandelt(int tagHeute)                      // Schutz nach Neustart: heute schon ein GNF-Einstieg?
{
   datetime jetzt = TimeCurrent();
   if(!HistorySelect(jetzt - 2 * 86400, jetzt + 60)) return false;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong d = HistoryDealGetTicket(i);
      if(d == 0) continue;
      if(HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol || (ulong)HistoryDealGetInteger(d, DEAL_MAGIC) != InpMagic) continue;
      if(HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_IN) continue;
      if(TagId((datetime)HistoryDealGetInteger(d, DEAL_TIME)) == tagHeute) return true;
   }
   return false;
}

//+------------------------------------------------------------------+ ATR20 der Handelstage (M5, 18:00-16:55 NY)
void TagAbschliessen(bool da, bool komplett, double h, double l, double c, double &vC, bool &vCDa, double &atr, int &nTage)
{
   if(!da || !komplett) return;
   double tr = vCDa ? MathMax(h - l, MathMax(MathAbs(h - vC), MathAbs(l - vC))) : h - l;
   atr = (nTage == 0) ? tr : atr + (tr - atr) / InpATRTage;
   nTage++; vC = c; vCDa = true;
}
bool BerechneATR(datetime jetzt, int tagHeute, double &atr, int &nTage)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M5, jetzt - 230 * 86400, jetzt, r);
   atr = 0; nTage = 0;
   if(n <= 0) { Print("GNF: keine M5-Kerzen (", GetLastError(), ")"); return false; }
   int tsEnde = TsMin(HHMM(InpTagEnde)), akt = -1;
   bool da = false, komplett = false, vCDa = false;
   double h = 0, l = 0, c = 0, vC = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time);
      int td = (int)(((long)ny + 6 * 3600) / 86400);
      if(td >= tagHeute) break;
      if(td != akt) { TagAbschliessen(da, komplett, h, l, c, vC, vCDa, atr, nTage); akt = td; da = false; komplett = false; }
      if(TsMin(MinTag(ny)) < tsEnde)
      {
         if(!da) { h = r[i].high; l = r[i].low; da = true; }
         else    { h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); }
         c = r[i].close;
      }
      else if(da) komplett = true;                          // Kerze ab 16:55 vorhanden -> Tag zaehlt
   }
   TagAbschliessen(da, komplett, h, l, c, vC, vCDa, atr, nTage);
   return nTage > 0;
}

//+------------------------------------------------------------------+ Nachtbewegung (M1)
bool NachtBewegung(datetime jetzt, int tagHeute, double &o20, double &c819)
{
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, jetzt - 18 * 3600, jetzt, r);
   bool hatO = false, hatC = false;
   int tsN = TsMin(HHMM(InpNacht)), tsE = TsMin(HHMM(InpEinstieg)), mSig = HHMM(InpEinstieg) - 1;
   for(int i = 0; i < n; i++)
   {
      if(r[i].time + 60 > jetzt) continue;                  // laufende Kerze nicht verwenden
      datetime ny = NY(r[i].time);
      if((int)(((long)ny + 6 * 3600) / 86400) != tagHeute) continue;
      int m = MinTag(ny), ts = TsMin(m);
      if(!hatO && ts >= tsN && ts < tsE) { o20 = r[i].open; hatO = true; }
      if(m == mSig) { c819 = r[i].close; hatC = true; }
   }
   return hatO && hatC;
}

//+------------------------------------------------------------------+ FTMO-Schutz, Zinseszins, Auszahlungs-Hinweis (gleich in beiden FTMO-EAs)
double ZinsFaktor()                                   // Zinseszins: Groesse ~ Kontostand / Startkapital, begrenzt
{
   if(!InpZinseszins || InpStartKapital <= 0) return 1.0;
   double f = AccountInfoDouble(ACCOUNT_BALANCE) / InpStartKapital;
   return MathMax(InpZinsMin, MathMin(InpZinsMax, f));
}
double TagStartSaldo()                                // Kontostand zu Beginn des Server-Tages (FTMO: Mitternacht Serverzeit)
{
   datetime jetzt = TimeCurrent(); datetime t0 = (datetime)((long)jetzt - (long)jetzt % 86400);
   double s = 0;
   if(HistorySelect(t0, jetzt + 60))
      for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
      {
         ulong tk = HistoryDealGetTicket(i);
         if(tk == 0) continue;
         long typ = HistoryDealGetInteger(tk, DEAL_TYPE);
         if(typ != DEAL_TYPE_BUY && typ != DEAL_TYPE_SELL) continue;      // Ein-/Auszahlungen nicht mitzaehlen
         s += HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION) + HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
      }
   return AccountInfoDouble(ACCOUNT_BALANCE) - s;
}
double RisikoOffen()                                  // Verlust ALLER offenen Positionen des Kontos, falls ihr Stop greift (ab aktuellem Kurs)
{
   double s = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !PositionSelectByTicket(tk)) continue;
      string sym = PositionGetString(POSITION_SYMBOL); double sl = PositionGetDouble(POSITION_SL), vol = PositionGetDouble(POSITION_VOLUME);
      double akt = PositionGetDouble(POSITION_PRICE_CURRENT); bool kauf = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY;
      double p = 0;
      if(sl <= 0) { s += MathAbs(PositionGetDouble(POSITION_PROFIT)) + 0.02 * vol * akt; continue; }          // ohne Stop: grob schaetzen
      if(OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, sym, vol, akt, sl, p) && p < 0) s += -p;
   }
   return s;
}
bool FTMOFrei(bool kauf, double vol, double preis, double sl, string km)   // vor jedem Einstieg: reisst der volle Stop eine Grenze?
{
   if(!InpFTMOSchutz) return true;
   double neu = 0;
   if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, vol, preis, sl, neu)) { Print(km, ": FTMO-Schutz - Risiko nicht berechenbar, kein Trade"); return false; }
   neu = MathAbs(neu);
   double eq = AccountInfoDouble(ACCOUNT_EQUITY), tag0 = TagStartSaldo(), offen = RisikoOffen();
   double tagVerlustSchlimmst = (tag0 - eq) + offen + neu;                        // schlimmster Tagesverlust, wenn alle Stops greifen
   double rest = eq - offen - neu - (InpStartKapital - InpGesamtgrenze);          // Abstand zur festen Gesamtgrenze
   if(tagVerlustSchlimmst > InpTagesgrenze - InpSicherheit || rest < InpSicherheit)
   {
      meldung = StringFormat("%s ausgelassen (FTMO-Schutz): schlimmster Tagesverlust %.0f von %.0f, Abstand Gesamtgrenze %.0f", km, tagVerlustSchlimmst, InpTagesgrenze, rest + InpSicherheit);
      Print(meldung);
      return false;
   }
   return true;
}
string AuszahlungsText()
{
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   return StringFormat("Konto %.2f | Start %.0f (%+.1f %%) | Risiko NEU %.1f %% + ALT %.1f %% | Mindest-Lot bis %.0f %% | Konto-Stopp unter %.0f",
                       bal, InpStartKapital, InpStartKapital > 0 ? 100.0 * (bal / InpStartKapital - 1.0) : 0.0, InpNeuRisiko, InpAltRisiko, InpMaxRisikoMinLot, InpKontoStopp / 100.0 * InpStartKapital);
}

//+------------------------------------------------------------------+ Lots
double Lots(bool kauf, double preis, double sl, double festLots, double risiko)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   double lots;
   if(InpLotModus == 0) lots = MathFloor(festLots * InpEinsatz * ZinsFaktor() / step + 1e-9) * step;
   else
   {
      double jeLot = 0;
      if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, jeLot) || MathAbs(jeLot) <= 0)
      { Print("GNF: OrderCalcProfit fehlgeschlagen - kein Trade"); return 0; }
      lots = MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * risiko / 100.0 / MathAbs(jeLot) / step) * step;
      if(lots < mn)
      {
         double rMin = MathAbs(jeLot) * mn / AccountInfoDouble(ACCOUNT_EQUITY) * 100.0;
         if(InpMaxRisikoMinLot > 0 && rMin <= InpMaxRisikoMinLot)
         { lots = mn; Print(StringFormat("GNF: Mindest-Lot %.2f = Risiko %.1f %% (Ziel %.1f %%, erlaubt bis %.1f %%)", mn, rMin, risiko, InpMaxRisikoMinLot)); }
         else
         { Print(StringFormat("GNF: Mindest-Lot %.2f waere %.1f %% Risiko (erlaubt %.1f %%) - Konto zu klein, kein Trade", mn, rMin, InpMaxRisikoMinLot)); return 0; }
      }
   }
   lots = MathMin(MathMax(lots, mn), mx);
   return NormalizeDouble(lots, 2);
}

//+------------------------------------------------------------------+ Entscheidung 08:20
void Entscheiden(datetime jetzt, int tagHeute)
{
   ulong tk;
   MqlDateTime d; TimeToStruct((datetime)((long)tagHeute * 86400), d);
   if(d.day_of_week == 0 || d.day_of_week == 6) { meldung = "Wochenende"; return; }
   if(StringFind(FEIERTAGE_FEST, TagText(tagHeute)) >= 0 || (StringLen(InpFeiertage) >= 10 && StringFind(InpFeiertage, TagText(tagHeute)) >= 0)) { meldung = TagText(tagHeute) + ": Feiertag - kein Trade"; Print("GNF ", meldung); return; }
   if(MeinePosition(tk) || HeuteSchonGehandelt(tagHeute)) { meldung = "heute schon gehandelt / Position offen"; return; }
   double atr; int nTage;
   if(!BerechneATR(jetzt, tagHeute, atr, nTage) || nTage < InpMinTage || atr <= 0)
   { meldung = StringFormat("zu wenig Verlauf (%d fertige Tage, noetig %d) - Max. Balken im Chart erhoehen", nTage, InpMinTage); Print("GNF ", meldung); return; }
   double o20, c819;
   if(!NachtBewegung(jetzt, tagHeute, o20, c819)) { meldung = "Kerze 20:00 oder 08:19 fehlt - kein Trade"; Print("GNF ", meldung); return; }
   double r = c819 - o20, stopAbst = InpStopATR * atr, q = MathAbs(r) / atr;
   letzteATR = atr; letzteNacht = r; letzteTage = nTage;
   bool neu = InpNeuAktiv && q > InpNeuSchwelle, alt = InpAltAktiv && q > InpAltSchwelle;
   if(!neu && !alt)
   { meldung = StringFormat("%s: kein Trade - Nacht %+.2f = %.2f x ATR (ATR %.2f; NEU ab %.2f%s)", TagText(tagHeute), r, q, atr, InpNeuSchwelle,
                            InpAltAktiv ? StringFormat(", ALT ab %.2f", InpAltSchwelle) : ", ALT aus"); Print("GNF ", meldung); return; }
   string teile = (alt && neu) ? "ALT+NEU" : (neu ? "NEU" : "ALT");
   int sig = r > 0 ? 1 : -1; bool kauf = sig > 0;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask - bid > InpMaxSpread) { meldung = StringFormat("Spread %.2f > %.2f - kein Trade", ask - bid, InpMaxSpread); Print("GNF ", meldung); return; }
   double preis = kauf ? ask : bid;
   double sl = NormalizeDouble(preis - sig * stopAbst, _Digits);
   double lots = 0;
   if(alt) lots += Lots(kauf, preis, sl, InpAltLots, InpAltRisiko);
   if(neu) lots += Lots(kauf, preis, sl, InpNeuLots, InpNeuRisiko);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP); if(step <= 0) step = 0.01;
   lots = MathMin(NormalizeDouble(MathFloor(lots / step + 1e-9) * step, 2), SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX));
   if(lots <= 0) { meldung = "Lot-Berechnung: kein Trade"; return; }
   double eqK = AccountInfoDouble(ACCOUNT_EQUITY), jeLot1 = 0;
   if(InpKontoStopp > 0 && eqK < InpKontoStopp / 100.0 * InpStartKapital)
   { meldung = StringFormat("Konto-Stopp: Konto %.2f unter %.0f %% vom Start - keine neuen Trades", eqK, InpKontoStopp); Print("GNF ", meldung); return; }
   if(InpLotModus == 1 && OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, jeLot1) && MathAbs(jeLot1) > 0 && eqK > 0)
   {
      double grenze = MathMax(InpMaxRisikoMinLot, (alt ? InpAltRisiko : 0.0) + (neu ? InpNeuRisiko : 0.0));
      if(alt && neu && MathAbs(jeLot1) * lots / eqK * 100.0 > grenze + 1e-9)
      { lots = Lots(kauf, preis, sl, InpNeuLots, InpNeuRisiko); teile = "NEU (ALT weggelassen: zusammen zu viel Risiko fuer das Konto)"; }
      if(lots <= 0 || MathAbs(jeLot1) * lots / eqK * 100.0 > grenze + 1e-9)
      { meldung = StringFormat("Risiko %.1f %% > %.1f %% - kein Trade (Konto zu klein)", MathAbs(jeLot1) * lots / eqK * 100.0, grenze); Print("GNF ", meldung); return; }
   }
   if(!FTMOFrei(kauf, lots, preis, sl, "GNF " + teile)) return;
   bool ok = kauf ? trade.Buy(lots, _Symbol, 0.0, sl, 0.0, "GNF " + teile) : trade.Sell(lots, _Symbol, 0.0, sl, 0.0, "GNF " + teile);
   if(!ok) { meldung = "Einstieg fehlgeschlagen: " + trade.ResultRetcodeDescription(); Print("GNF ", meldung); return; }
   if(MeinePosition(tk) && PositionSelectByTicket(tk))                         // Stop vom echten Einstieg (wie im Backtest)
   {
      double ein = PositionGetDouble(POSITION_PRICE_OPEN), sl2 = NormalizeDouble(ein - sig * stopAbst, _Digits);
      if(MathAbs(sl2 - PositionGetDouble(POSITION_SL)) >= _Point / 2 && trade.PositionModify(tk, sl2, 0.0)) sl = sl2;
      preis = ein;
   }
   meldung = StringFormat("%s: EINSTIEG %s %s %.2f Lot @ %.2f, Stop %.2f | Nacht %+.2f = %.2f x ATR (ATR %.2f)", TagText(tagHeute), teile, kauf ? "LONG" : "SHORT", lots, preis, sl, r, q, atr);
   Print("GNF ", meldung);
}

//+------------------------------------------------------------------+
//+------------------------------------------------------------------+ Teil TREND (Tageskerzen, r851)
CTrade   tradeTR;
datetime TR_letzteBar = 0;
int      TR_sperre = 0, TR_letzteRichtung = 0;
string   TR_meldung = "Trend: wartet auf neue Tageskerze";
ulong TR_Pos(int &richtung)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpTR_Magic)
      { richtung = (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; return t; }
   }
   richtung = 0; return 0;
}
void TR_Tick()
{
   if(!InpTR_An) return;
   datetime b0 = iTime(_Symbol, PERIOD_D1, 0);
   if(b0 == 0 || b0 == TR_letzteBar) return;                              // nur einmal je neuer Tageskerze (= Eroeffnung, wie im Test)
   MqlRates r[]; int n = CopyRates(_Symbol, PERIOD_D1, 1, 260, r);        // fertige Tageskerzen, aelteste zuerst, r[n-1] = gestern
   if(n < 205)                                                             // braucht 200 Tage fuer SMA200 - im Tester Start frueher waehlen (z. B. 1 Jahr vorher)
   { TR_letzteBar = b0; TR_meldung = "Trend: zu wenig Tageskerzen (" + IntegerToString(n) + " von 205) - kein Handel; im Tester Startdatum ~1 Jahr frueher waehlen"; Print(TR_meldung); return; }
   TR_letzteBar = b0;
   int L = n - 1; double C = r[L].close;
   double hi55 = r[L - 55].high, lo55 = r[L - 55].low, hi20 = r[L - 20].high, lo20 = r[L - 20].low, sma200 = 0, s20 = 0, s100 = 0, atr = 0;
   for(int k = L - 55; k < L; k++) { hi55 = MathMax(hi55, r[k].high); lo55 = MathMin(lo55, r[k].low); }
   for(int k = L - 20; k < L; k++) { hi20 = MathMax(hi20, r[k].high); lo20 = MathMin(lo20, r[k].low); }
   for(int k = L - 199; k <= L; k++) sma200 += r[k].close; sma200 /= 200.0;
   for(int k = L - 19; k <= L; k++) s20 += r[k].close; s20 /= 20.0;
   for(int k = L - 99; k <= L; k++) s100 += r[k].close; s100 /= 100.0;
   for(int k = L - 19; k <= L; k++) atr += MathMax(r[k].high - r[k].low, MathMax(MathAbs(r[k].high - r[k - 1].close), MathAbs(r[k].low - r[k - 1].close))); atr /= 20.0;
   int pos; ulong t = TR_Pos(pos);
   if(pos == 0 && TR_letzteRichtung != 0) TR_sperre = TR_letzteRichtung;     // Position ist weg ohne unser Schliessen -> Stop getroffen
   int soll = pos;                                                         // Zielrichtung nach der Regel
   if(InpTR_Modus <= 2)
   {
      if(pos == 1 && C < lo20) soll = 0;
      else if(pos == -1 && C > hi20) soll = 0;
      else if(pos == 0 && C > hi55 && (InpTR_Modus == 1 || C > sma200)) soll = 1;
      else if(pos == 0 && InpTR_Modus == 1 && C < lo55) soll = -1;
      TR_sperre = 0;
   }
   else
   {
      int want = s20 > s100 ? 1 : (InpTR_Modus == 3 ? -1 : 0);
      if(want != TR_sperre) TR_sperre = 0;
      soll = (TR_sperre != 0 && want == TR_sperre && pos == 0) ? 0 : want;
   }
   if(pos != 0 && soll != pos)
   {
      if(tradeTR.PositionClose(t, InpSlippage)) { TR_meldung = "Trend: geschlossen (Regel)"; Print(TR_meldung); pos = 0; }
      else { TR_meldung = "Trend: Schliessen fehlgeschlagen " + (string)tradeTR.ResultRetcode(); Print(TR_meldung); }
   }
   if(pos == 0 && soll != 0)
   {
      bool kauf = soll > 0; double preis = kauf ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double R = (InpTR_Modus <= 2 ? 2.0 : 3.0) * atr, sl = NormalizeDouble(kauf ? preis - R : preis + R, _Digits), v1 = 0;
      if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, v1) || v1 == 0) { TR_meldung = "Trend: Verlust je Lot nicht berechenbar"; Print(TR_meldung); }
      else
      {
         double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
         if(step <= 0) step = 0.01;
         double v = MathMin(MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * InpTR_Risiko / 100.0 / MathAbs(v1) / step) * step, MathMin(mx, InpTR_MaxLots));
         if(v < mn) { TR_meldung = "Trend: Lots unter Mindestgroesse"; Print(TR_meldung); }
         else if(kauf ? tradeTR.Buy(v, _Symbol, 0, sl, 0, "TREND") : tradeTR.Sell(v, _Symbol, 0, sl, 0, "TREND"))
         { TR_meldung = StringFormat("Trend: %s %.2f Lot @ %.2f, Stop %.2f (%.1f ATR)", kauf ? "LONG" : "SHORT", v, preis, sl, InpTR_Modus <= 2 ? 2.0 : 3.0); Print(TR_meldung); pos = soll; }
         else { TR_meldung = "Trend: Einstieg fehlgeschlagen " + (string)tradeTR.ResultRetcode(); Print(TR_meldung); }
      }
   }
   else if(pos == 0) TR_meldung = StringFormat("Trend (Modus %d): kein Signal | Schluss %.2f, 55T-Hoch %.2f, SMA200 %.2f", InpTR_Modus, C, hi55, sma200);
   TR_letzteRichtung = pos;
}
string TR_Status() { int p; TR_Pos(p); return InpTR_An ? TR_meldung + (p != 0 ? (p > 0 ? " | LONG offen" : " | SHORT offen") : "") : "Trend aus"; }

int OnInit()
{
   {
      double tv0 = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts0 = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), mn0 = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
      if(ts0 > 0) Print(StringFormat("GNF Vantage: Mindest-Lot %.2f = %.2f $ je 1 $ Goldpreis (bei 42 $ Stop %.2f $) | Konto %.2f | Risiko NEU %.1f %% + ALT %.1f %%, Mindest-Lot erlaubt bis %.0f %%",
                                    mn0, mn0 * tv0 / ts0, 42.0 * mn0 * tv0 / ts0, AccountInfoDouble(ACCOUNT_BALANCE), InpNeuRisiko, InpAltRisiko, InpMaxRisikoMinLot));
   }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   tradeTR.SetExpertMagicNumber(InpTR_Magic); tradeTR.SetDeviationInPoints(InpSlippage); tradeTR.SetTypeFillingBySymbol(_Symbol);
   { int p0; TR_Pos(p0); TR_letzteRichtung = p0; }
   if(!InpNeuAktiv && !InpAltAktiv) { Print("GNF: weder NEU noch ALT aktiv"); return INIT_PARAMETERS_INCORRECT; }
   if(InpNeuSchwelle <= 0 || InpAltSchwelle <= 0 || InpStopATR <= 0 || InpATRTage < 2 || InpNeuLots <= 0 || InpAltLots <= 0 ||
      InpNeuRisiko <= 0 || InpNeuRisiko > 5 || InpAltRisiko <= 0 || InpAltRisiko > 5)
   { Print("GNF: Eingaben unplausibel"); return INIT_PARAMETERS_INCORRECT; }
   PrintFormat("GNF ALT+NEU gestartet: %s | NEU %s (ab %.2f ATR, %s) | ALT %s (ab %.2f ATR, %s) | Einstieg %04d NY, Ausstieg %04d NY, Zeitmodus %d", _Symbol,
               InpNeuAktiv ? "an" : "aus", InpNeuSchwelle, InpLotModus == 0 ? StringFormat("%.2f Lot", InpNeuLots) : StringFormat("%.1f %%", InpNeuRisiko),
               InpAltAktiv ? "an" : "aus", InpAltSchwelle, InpLotModus == 0 ? StringFormat("%.2f Lot", InpAltLots) : StringFormat("%.1f %%", InpAltRisiko),
               InpEinstieg, InpAusstieg, InpZeitModus);
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason) { Comment(""); }

void OnTick()
{
   TR_Tick();                                                              // Teil TREND (Tageskerzen, eigene Magic)
   datetime jetzt = TimeCurrent();
   datetime ny = NY(jetzt);
   int tagHeute = TagId(jetzt), ts = TsMin(MinTag(ny));
   ulong tk;
   // 1) Shorts nie ueber 16:25; Longs (Schalter an, Mo-Do, kein Feiertag danach) bis 02:00 NY des naechsten Handelstages
   if(MeinePosition(tk) && PositionSelectByTicket(tk))
   {
      int posTag = TagId((datetime)PositionGetInteger(POSITION_TIME));
      bool halten = InpLongNacht && (ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY && NachtErlaubt(posTag);
      if(posTag != tagHeute)
      {
         if(!(halten && tagHeute == posTag + 1 && ts < TsMin(HHMM(InpNachtAus)))) Schliessen(tk, halten ? "Ausstieg 02:00 (Asien-Nacht)" : "Sitzungswechsel");
      }
      else if(ts >= TsMin(HHMM(InpAusstieg)) && !halten) Schliessen(tk, "Zeitausstieg 16:25");
   }
   // 2) einmal je Handelstag im Fenster 08:20 bis 08:20 + InpFenster entscheiden
   int tsE = TsMin(HHMM(InpEinstieg));
   if(entschiedenTag != tagHeute && ts >= tsE && ts < tsE + InpFenster)
   {
      entschiedenTag = tagHeute;
      Entscheiden(jetzt, tagHeute);
   }
   Comment(StringFormat("Gold-Nacht-Fortsetzung ALT + NEU   NY %s   Handelstag %s\nATR20 %.2f (%d Tage)  NEU %s ab %.2f  |  ALT %s ab %.2f  |  letzte Nacht %+.2f\n%s",
           TimeToString(ny, TIME_DATE | TIME_MINUTES), TagText(tagHeute), letzteATR, letzteTage, InpNeuAktiv ? "an" : "aus", InpNeuSchwelle * letzteATR,
           InpAltAktiv ? "an" : "aus", InpAltSchwelle * letzteATR, letzteNacht, meldung) + "\n" + AuszahlungsText() + "\n" + TR_Status());
}
//+------------------------------------------------------------------+
