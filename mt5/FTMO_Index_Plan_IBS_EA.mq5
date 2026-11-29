//+------------------------------------------------------------------+
//|  FTMO_Index_Plan_IBS_EA.mq5 (29.11.2026) = FTMO_Index_Plan_EA      |
//|  (Nasdaq-V2, unveraendert) + NAS100_IBS_Rueckkauf_EA (D01 + D06)   |
//|  in EINER Datei. Beide Teile laufen getrennt mit eigenen Magic      |
//|  Numbers: V2 = InpMagic (20261230), IBS D01 = InpIBS_Magic          |
//|  (20261240), IBS D06 = InpIBS_Magic + 1. Der V2-Teil schliesst nur  |
//|  seine eigenen Positionen (15:55 / ausserhalb RTH) - die IBS-       |
//|  Positionen bleiben ueber Nacht liegen (so getestet).               |
//|  IBS: Kassa-IBS < 0,2 -> kaufen, raus IBS > 0,8 / 5 Tage (D01);     |
//|       IBS < 0,25 & RSI21 < 45 -> kaufen, raus Schluss > Vortag (D06);|
//|       Entscheidung 15:58 NY (Halbtage 12:58), je 25 % des Kontos     |
//|       als Nennwert, kein Stop. Zusammen 2021-26 auf FTMO 100K:        |
//|       V2 allein +3.173 $/Monat -> V2 + IBS +3.406 $/Monat, 76 %      |
//|       Monate plus, schlechtester Tag -3.082 $ (r789).                |
//|  Schalter InpIBS_An = false -> exakt der alte Nasdaq-Bot.           |
//|  ERST AUF DEMO. NICHT hier kompiliert.                              |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  FTMO_Index_Plan_EA - FTMO 100K PLAN (29.11.2026, Investor-PDF r750)  |
//|  Gleiche Regeln wie Kern_Bot_NAS100_V2_Vantage_Stufen_EA; nur die Standardwerte sind fuer FTMO   |
//|  100K eingestellt: festes Risiko 1,25 % je Trade (Modus 0), Konto-Stopp aus, Magic 20261230.   |
//|  Rechnung r748b/r750: Index 1,25 % + Gold 1,25/0,625 % + BTC 0,625 %|
//|  = Median ~2.750 $/Monat je 100K (FTMO-Regeln, 24 Monate).         |
//|  Empfohlen: FTMO 2-Step SWING (keine News-/Pausen-Regel). Margin    |
//|  fuer BTC im Swing-Konto vorher pruefen. NICHT hier kompiliert.     |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Kern_Bot_NAS100_V2_Vantage_Stufen_EA.mq5 (28.11.2026)            |
//|  = Kern_Bot_NAS100_V2_Vantage_Feiertag_EA + RISIKO-MODUS (r723):   |
//|   1 = STUFEN (Standard, Idee des Nutzers): 1 % am Start, je +25 %  |
//|       Konto ueber Start +0,25 %, hoechstens 2 % (ab Konto x2);     |
//|       unter 90 % vom Start 0,75 %, unter 80 % 0,5 %.               |
//|   2 = BREMSE: 2 %, ab 10 % unter dem Hoechststand 1 %, ab 20 %     |
//|       darunter 0,5 %.   0 = FEST (Feld "Risiko je Trade").         |
//|  Startkapital 0 = Kontostand beim ersten Start (wird im Terminal   |
//|  gespeichert, ebenso der Hoechststand). Tagessperre = 1 Trade-     |
//|  Risiko zum aktuellen %. Test 2024-26 (Python, gleiche Trades):    |
//|  fest 2 % +395 % / Rueckgang 36 %; Stufen +212 % / 18 %;           |
//|  fest 1 % +132 % / 20 %. Sonst alles wie die Feiertag-Fassung.     |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Kern_Bot_NAS100_V2_Vantage_Feiertag_EA.mq5 (28.11.2026)          |
//|  = Kern_Bot_NAS100_V2_Vantage_EA + FRUEHSCHLUSS an US-Feiertagen   |
//|  und Halbtagen: Der MT5-Test des Nutzers (2024-2026) zeigte 4      |
//|  Trades, die ueber Nacht liefen (27.05.24, 02.09.24, 19.06.25,     |
//|  24.12.25 bis 26.12. = 32 Std.), weil die Boerse um 13:00 NY       |
//|  schloss und der 15:55-Ausstieg nie kam. Jetzt an diesen Tagen     |
//|  Zeitausstieg 12:55 NY (Feld "Feiertag: Zeitausstieg"). Liste      |
//|  2024-2027 eingebaut, weitere Tage im Feld "weitere Tage".         |
//|  Python-Test (r667/r722) schliesst an diesen Tagen ebenfalls mit   |
//|  der letzten Kerze vor Boersenschluss. Sonst alles unveraendert.   |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Kern_Bot_NAS100_V2_Vantage_EA.mq5 - Live-Konto Vantage (28.11.2026)|
//|  = Kern_Bot_MNQ_V2_FTMO_EA (gleiche Regeln: V2, A + B, 15:55) mit  |
//|  ZINSESZINS ueber Risiko in % vom aktuellen Konto: Lots = Konto x  |
//|  Risiko % / Verlust je Lot bis zum Stop -> waechst und schrumpft  |
//|  mit dem Kapital. Standard 2 % (FTMO-Test x1,25 entsprach ~1,9 %). |
//|  KLEINES KONTO: Ist das Mindest-Lot (NAS100 meist 0,01) schon      |
//|  groesser als 2 %, handelt der EA es trotzdem, solange sein Risiko |
//|  hoechstens "Mindest-Lot bis %" ist (Standard 25 %), sonst Auslassen|
//|  Bei 200 $ und ~110 Punkten Stop: 0,01 Lot (0,20 $/Pkt) = ~22 $ =   |
//|  ~11 % je Trade - 5x so viel wie getestet. Konto-Stopp: unter 40 % |
//|  vom Startkapital keine neuen Trades. Tagessperre = 1 Trade-Risiko. |
//|  FTMO-Schutz und FTMO-Felder entfallen. ERST AUF DEMO TESTEN.      |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  Kern_Bot_MNQ_V2_FTMO_EA.mq5 - FTMO-Fassung (28.11.2026)           |
//|  = Kern_Bot_MNQ_F6_EA mit: V2 (Stop A an der Range 09:15-09:29)    |
//|  als Standard, NAS100/US100-CFD mit 17,5 $ je Punkt (= 7 MNQ x     |
//|  1,25), Tagessperre in Punkten (100 Pkt = 1.750 $ bei 17,5 $/Pkt), |
//|  FTMO-Schutz (Trade auslassen, wenn sein voller Stop die Tages- oder|
//|  Gesamtgrenze reissen koennte - wie die strenge Rechnung r683-r709),|
//|  Zinseszins-Schalter (Standard AUS) und Anzeige des auszahlbaren    |
//|  Betrags ueber Startkapital + 10.000 $ Puffer.                      |
//|  Getestet (Monte-Carlo 24 Monate, FTMO 100K, streng): V2 x1,25 mit  |
//|  10.000 $ Puffer ~2.800 $/Monat (r693), 2021-26 Grundlage.          |
//|  Urspruenglicher Kopf (Kern_Bot_MNQ_F6_EA.mq5):                    |
//|  Kern-Bot MNQ = Fassung 5 + Schalter "Stop A" (ATR = F5, Standard |
//|  / Range = V2, nur Papierhandel). Zeiten in New York:             |
//|                                                                    |
//|  A EROEFFNUNGSIMPULS: Laeuft der Kurs von der 09:30-Eroeffnung    |
//|    bis zum Schluss der 09:44-Kerze mehr als 0,15 x ATR -> um 09:45 |
//|    Einstieg in diese Richtung (Markt). Ziel 2R ab dem Schluss der  |
//|    09:44-Kerze. STOP A (Schalter):                                 |
//|    - ATR (Fassung 5, STANDARD): Stop 0,25 x ATR, > 150 Pkt -> kein  |
//|      Trade.                                                        |
//|    - Range (V2, nur Papierhandel): Gegenseite der Spanne           |
//|      09:15-09:29 (Kauf: Tief, Verkauf: Hoch); R = Schluss 09:44 -> |
//|      Gegenseite; R < 4 oder > 150 Pkt oder < 5 M1-Kerzen -> kein A.|
//|      Ticks 2024-26 besser (Sharpe 2,78 statt 2,57), aber 2010-2024 |
//|      auf heutigem Kursniveau NICHT besser (r670b: 0,24 statt 0,36  |
//|      mit 150-Pkt-Grenze, ohne Grenze gleich) -> kein Standard.     |
//|  B VORTAGES-AUSBRUCH: erste Beruehrung des Vortages-RTH-Hochs bzw. |
//|    -Tiefs zwischen 09:30 und 12:00. Geht der Kurs 1 Tick darueber  |
//|    bzw. darunter -> Einstieg (Stop 0,3 x ATR, max. 150, Ziel 2R).  |
//|    Schon um 09:29 ueberschritten oder beruehrt ohne Ausbruch ->    |
//|    heute keine B-Order auf dieser Seite.                           |
//|  ATR = Mittel der RTH-Spannen (09:30-16:00) der letzten 14 Tage.   |
//|  Ausstieg spaetestens 15:55 NY. Tagessperre: GESCHLOSSENE Verluste |
//|  des Tages >= 600 -> keine neuen Einstiege (offene laufen weiter). |
//|                                                                    |
//|  Signal-Kerzen = Zeitrahmen des Charts (oder fest, z. B. M1) - wie  |
//|  das Pine-Skript. GETESTET IST NUR M1 (1 Minute); groessere Kerzen  |
//|  rechnen A bis zum Schluss der Kerze, in der 09:45 liegt (M2: 09:46)|
//|  und pruefen B groeber. ATR und Vortages-Hoch/-Tief immer aus M1.   |
//|  'Nur zum Kerzenschluss' (Schalter): B steigt nur ein, wenn eine     |
//|  Signal-Kerze JENSEITS des Levels schliesst, Zeitausstieg zum        |
//|  Schluss der Kerze mit 15:55 - nicht getestet. Stop/Ziel liegen     |
//|  immer als SL/TP beim Broker (greifen sofort).                     |
//|  Prop-Konto: "Nur eine Position" = true (empfohlen, r610).         |
//|  Netting-Konto (z. B. Futures): immer nur eine Position.           |
//|  MNQ-Future: Lots 3 = 3 Kontrakte (2 $ je Punkt und Kontrakt).     |
//|  CFD (NAS100/US100): "$ je Punkt" = 6 setzen -> Lots automatisch   |
//|  wie 3 MNQ. Kurs-Signal = Chartpreis (Bid), wie in TradingView.    |
//|  Strategietester: "Jeder Tick basierend auf echten Ticks".         |
//|  ERST AUF DEMO laufen lassen und mit TradingView vergleichen.      |
//+------------------------------------------------------------------+
#property copyright "chat-trading"
#property version   "1.00"

#include <Trade/Trade.mqh>

enum ENUM_STOP_A
{
   STOP_A_ATR   = 0,   // ATR: 0,25 x ATR (Fassung 5, Standard)
   STOP_A_RANGE = 1    // Range 09:15-09:29 Gegenseite (V2, nur Papierhandel)
};

input group "A - Eroeffnungsimpuls (getestet: 15 Min, 0,15 ATR, 2R; Stop siehe Schalter)"
input bool    InpA_An       = true;    // A aktiv
input ENUM_STOP_A InpA_StopArt = STOP_A_RANGE; // Stop A: Range (V2, Standard dieser FTMO-Fassung) oder ATR (Fassung 5)
input int     InpR_Von      = 915;     // Range-Beginn (HHMM NY, nur Stop Range)
input int     InpR_Bis      = 930;     // Range-Ende (HHMM NY, ausschliesslich)
input int     InpA_Min      = 15;      // Messfenster ab 09:30 (Minuten)
input double  InpA_K        = 0.15;    // Mindestbewegung (x ATR)
input double  InpA_Stop     = 0.25;    // Stop (x ATR) - nur bei Stop A = ATR
input double  InpA_Ziel     = 2.0;     // Ziel (x Risiko, 0 = nur Zeitausstieg)
input double  InpA_Lots     = 0.01;    // Lots A fest - nur wenn Risiko % = 0

input group "B - Vortages-Ausbruch (Fassung 5: 09:30-12:00, Stop 0,3 ATR, 2R)"
input bool    InpB_An       = true;    // B aktiv
input double  InpB_Stop     = 0.3;     // Stop (x ATR)
input double  InpB_Ziel     = 2.0;     // Ziel (x Risiko)
input double  InpB_Lots     = 0.01;    // Lots B fest - nur wenn Risiko % = 0
input int     InpB_Bis      = 1200;    // B: nur Beruehrungen bis (HHMM NY)

input group "Risiko"
input int     InpATRTage    = 14;      // ATR = Mittel der RTH-Spannen (Tage)
input double  InpRMin       = 4.0;     // Stop mindestens (Preis-Punkte)
input double  InpRMax       = 150.0;   // Stop hoechstens (Preis-Punkte)
input double  InpTagLimit   = 0;       // Tagessperre fest in $ (0 = aus -> Punkte unten gelten)
input double  InpSperrePkt  = 100;     // Tagessperre in Punkten je 1 $/Pkt-Einheit: 100 Pkt x $/Pkt (17,5) = 1.750 $ (wie getestet)
input double  InpNotAus     = 0;       // Not-Aus: Tagesverlust inkl. offen (0 = aus, nicht getestet)
input bool    InpEinePos    = true;    // Nur eine Position gleichzeitig (Prop-Konto: true)
input double  InpUSDjePunkt = 0;       // $ je Punkt fest (nur wenn Risiko % = 0; 0 = Lots oben)
input int     InpExitHHMM   = 1555;    // Zeitausstieg (HHMM NY)

input group "Kerzen"
input ENUM_TIMEFRAMES InpZeitrahmen = PERIOD_CURRENT; // Signal-Kerzen (Aktueller = Chart-Zeitrahmen; M1 = getestet)
input bool    InpKerzenschluss = false;   // Nur zum Kerzenschluss handeln (B-Einstieg + Zeitausstieg; aus = Stop-Order wie getestet)

input group "Zeit (Serverzeit -> New York)"
input int     InpZeitModus  = 1;       // 0 = automatisch (nur live), 1 = Broker GMT+2/+3 mit US-Sommerzeit, 2 = fester Offset
input int     InpGMTOffset  = 2;       // fester Offset der Serverzeit zu GMT (nur Modus 2)
input int     InpVorSchluss = 5;       // Minuten vor Ende der Broker-Handelszeit flat (z. B. Halbtage)
input int     InpFruehSchluss = 1255;  // Feiertag: Zeitausstieg an US-Feiertagen/Halbtagen (HHMM NY, Boerse schliesst ~13:00)
input string  InpExtraTage    = "";    // weitere Fruehschluss-Tage (JJJJ.MM.TT, mit Komma getrennt)

input group "Sonstiges"
input ulong   InpMagic      = 20261230; // Magic Number (Vantage-Fassung; Gold Vantage: 20261211)
input int     InpSlippage   = 50;       // Max. Abweichung (Punkte)
input bool    InpZeichnen   = true;     // Vortages-Hoch/-Tief einzeichnen

input group "Live-Konto Vantage (Zinseszins: Groesse = Risiko in % vom aktuellen Konto)"
input double  InpRisikoProzent   = 1.25;     // Risiko je Trade in % - gilt nur im Risiko-Modus 0 (fest); 0 = feste Lots oben (schaltet Modus 1/2 ab)
input double  InpMaxRisikoMinLot = 25.0;    // Mindest-Lot trotzdem handeln, wenn sein Risiko hoechstens x % ist (0 = nie)
input double  InpStartKapital    = 100000;     // Startkapital (Stufen, Konto-Stopp, Anzeige; 0 = Kontostand beim ersten Start)
input double  InpKontoStopp      = 0;       // keine neuen Trades unter x % vom Startkapital (0 = aus)
input double  InpSperreR         = 1.0;     // Tagessperre: geschlossener Tagesverlust >= x Trade-Risiken (getestet: ~1)
input group "Risiko-Modus (r723)"
input int     InpRisikoModus  = 0;       // 0 = fest (Risiko je Trade oben), 1 = Stufen (Standard), 2 = Bremse
input double  InpStufeStart   = 1.0;     // Stufen: Risiko am Start (%) - Bremse: Risiko ab 10 % unter Hoechststand
input double  InpStufeSchritt = 0.25;    // Stufen: + so viel % je Stufe
input double  InpStufeAbstand = 25.0;    // Stufen: eine Stufe je + x % Konto ueber dem Start
input double  InpStufeMax     = 2.0;     // Stufen: hoechstens (%) - Bremse: Risiko nahe am Hoechststand
input double  InpUnter90      = 0.75;    // Stufen: Risiko unter 90 % vom Start (%)
input double  InpUnter80      = 0.5;     // Stufen: unter 80 % vom Start - Bremse: ab 20 % unter Hoechststand (%)
input group "IBS-Rueckkauf D01/D06 (r788/r789, haelt ueber Nacht)"
input bool    InpIBS_An          = true;     // IBS-Teil aktiv (false = nur Nasdaq-V2)
input bool    InpIBS_D01         = true;     // D01: IBS < 0,2 -> raus IBS > 0,8 / 5 Tage
input bool    InpIBS_D06         = true;     // D06: IBS < 0,25 & RSI21 < 45 -> raus Schluss > Vortag
input double  InpIBS_Anteil      = 25.0;     // Nennwert je Regel in % des Kontos (getestet/empfohlen: 25)
input double  InpIBS_Basis       = 0.0;      // 0 = aktueller Kontostand, sonst feste Basis (z. B. 100000)
input double  InpIBS_FesteLots   = 0.0;      // > 0: feste Lots statt Anteil
input int     InpIBS_Entscheid   = 1558;     // Entscheidung (HHMM NY), Kassaschluss 16:00
input int     InpIBS_EntscheidFr = 1258;     // an US-Feiertagen/Halbtagen
input double  InpIBS_NotStop     = 0.0;      // 0 = kein Stop (getestet); > 0 = Not-Stop in % vom Kurs (NICHT getestet)
input double  InpIBS_MaxSpread   = 5.0;      // kein IBS-Einstieg bei groesserem Spread (Indexpunkte)
input ulong   InpIBS_Magic       = 20261240; // Magic D01 (D06 = +1)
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
datetime aktBar = 0, letzteBar = 0;     // laufende bzw. zuletzt verarbeitete M1-Kerze (Startzeit)
int      tagNY = -1;
bool     werteOk = false;
double   atrD = 0, vH = 0, vL = 0;
double   rO = 0; bool rODa = false;
double   rgH = 0, rgL = 0; bool rgOk = false; int rgTag = -1;   // Vor-Eroeffnungs-Range (Stop A = Range)
bool     beruehrtH = false, beruehrtL = false, gesperrt = false, pruefeSperre = true;
int      nA = 0;
bool     einePos = true;
double   tick = 0, tagGeschl = 0;
ENUM_TIMEFRAMES tf = PERIOD_M1;
int      tfMin = 1, tfSek = 60;

//+------------------------------------------------------------------+ Zeit (wie MNQ_NY_ORB_Trail_EA)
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
int MinTag(datetime t) { return (int)(((long)t % 86400) / 60); }
int NYTag(datetime server) { return (int)((long)NY(server) / 86400); }     // neuer Tag um Mitternacht NY
int HHMM(int x) { return (x / 100) * 60 + x % 100; }
bool Werktag(datetime ny) { MqlDateTime d; TimeToStruct(ny, d); return d.day_of_week >= 1 && d.day_of_week <= 5; }
// US-Boersen-Feiertage mit verkuerztem Index-Futures-Handel (Schluss ~13:00 NY) und Halbtage (Juli, Black Friday, Heiligabend), Karfreitag
// Startkapital und Hoechststand im Terminal speichern (ueberlebt Neustarts; im Tester je Lauf neu)
string GVName(string s) { return StringFormat("KernV2_%s_%I64u_%I64d", s, InpMagic, AccountInfoInteger(ACCOUNT_LOGIN)); }
double StartKap()
{
   if(InpStartKapital > 0) return InpStartKapital;
   string n = GVName("Start");
   if(!GlobalVariableCheck(n)) GlobalVariableSet(n, AccountInfoDouble(ACCOUNT_BALANCE));
   return GlobalVariableGet(n);
}
double KontoHoch()                                        // hoechster Kontostand seit Start (fuer Bremse)
{
   string n = GVName("Hoch"); double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   double h = GlobalVariableCheck(n) ? GlobalVariableGet(n) : MathMax(bal, StartKap());
   if(bal > h || !GlobalVariableCheck(n)) { h = MathMax(h, bal); GlobalVariableSet(n, h); }
   return h;
}
double RisikoAktuell()                                    // Risiko je Trade in % nach Risiko-Modus
{
   if(InpRisikoModus == 0 || InpRisikoProzent <= 0) return InpRisikoProzent;
   double bal = AccountInfoDouble(ACCOUNT_BALANCE), st = StartKap(), x = st > 0 ? bal / st : 1.0;
   if(InpRisikoModus == 1)
   {
      if(x < 0.8) return InpUnter80;
      if(x < 0.9) return InpUnter90;
      if(x < 1.0 || InpStufeAbstand <= 0) return InpStufeStart;
      double stufen = MathFloor((x - 1.0) / (InpStufeAbstand / 100.0) + 1e-9);
      return MathMin(InpStufeMax, InpStufeStart + InpStufeSchritt * stufen);
   }
   double hoch = MathMax(KontoHoch(), bal), dd = hoch > 0 ? 1.0 - bal / hoch : 0.0;
   if(dd >= 0.20) return InpUnter80;
   if(dd >= 0.10) return InpStufeStart;
   return InpStufeMax;
}
string FRUEH = "2024.01.15,2024.02.19,2024.03.29,2024.05.27,2024.06.19,2024.07.03,2024.07.04,2024.09.02,2024.11.28,2024.11.29,2024.12.24,2025.01.20,2025.02.17,2025.04.18,2025.05.26,2025.06.19,2025.07.03,2025.07.04,2025.09.01,2025.11.27,2025.11.28,2025.12.24,2026.01.19,2026.02.16,2026.04.03,2026.05.25,2026.06.19,2026.07.03,2026.09.07,2026.11.26,2026.11.27,2026.12.24,2027.01.18,2027.02.15,2027.03.26,2027.05.31,2027.06.18,2027.07.05,2027.09.06,2027.11.25,2027.11.26,2027.12.24";
bool FruehSchlussTag(datetime ny)
{
   string s = TimeToString(ny, TIME_DATE);                                   // "JJJJ.MM.TT" (New-York-Datum)
   return StringFind(FRUEH, s) >= 0 || (StringLen(InpExtraTage) >= 10 && StringFind(InpExtraTage, s) >= 0);
}
datetime TagStartServer(datetime server) { return server - (int)((long)NY(server) % 86400); }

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
   return StringFormat("Konto %.2f | Start %.0f (%+.1f %%) | Risiko je Trade %.1f %% | Mindest-Lot bis %.0f %% | Konto-Stopp unter %.0f",
                       bal, StartKap(), StartKap() > 0 ? 100.0 * (bal / StartKap() - 1.0) : 0.0, RisikoAktuell(), InpMaxRisikoMinLot, InpKontoStopp / 100.0 * StartKap());
}

//+------------------------------------------------------------------+ Hilfen
double Runde(double p) { return NormalizeDouble(MathRound(p / tick) * tick, _Digits); }
double SperreUSD() { if(InpTagLimit > 0) return InpTagLimit; if(InpRisikoProzent > 0) return InpSperreR * RisikoAktuell() / 100.0 * TagStartSaldo(); return InpUSDjePunkt > 0 ? InpSperrePkt * InpUSDjePunkt * InpEinsatz * ZinsFaktor() : InpSperrePkt * 2.0 * InpA_Lots; }

double LotsRisiko(bool kauf, double preis, double sl, string km)     // Zinseszins: Risiko in % vom aktuellen Konto
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY);
   if(InpKontoStopp > 0 && eq < InpKontoStopp / 100.0 * StartKap())
   { meldung = StringFormat("%s ausgelassen: Konto-Stopp (Konto %.2f unter %.0f %% vom Start)", km, eq, InpKontoStopp); Print(meldung); return 0; }
   double jeLot = 0;
   if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, jeLot) || MathAbs(jeLot) <= 0 || eq <= 0)
   { meldung = km + ": Risiko nicht berechenbar - kein Trade"; Print(meldung); return 0; }
   jeLot = MathAbs(jeLot);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   double pr = RisikoAktuell();
   double v = MathFloor(eq * pr / 100.0 / jeLot / step + 1e-9) * step;
   if(v < mn)
   {
      double rMin = jeLot * mn / eq * 100.0;
      if(InpMaxRisikoMinLot > 0 && rMin <= InpMaxRisikoMinLot)
      { v = mn; Print(StringFormat("%s: Mindest-Lot %.2f = Risiko %.1f %% (Ziel %.1f %%, erlaubt bis %.1f %%)", km, mn, rMin, pr, InpMaxRisikoMinLot)); }
      else
      { meldung = StringFormat("%s ausgelassen: Mindest-Lot %.2f waere %.1f %% Risiko (erlaubt %.1f %%) - Konto zu klein", km, mn, rMin, InpMaxRisikoMinLot); Print(meldung); return 0; }
   }
   return NormalizeDouble(MathMin(v, mx), 2);
}

double Lots(double eingabe)
{
   double x = eingabe;
   if(InpUSDjePunkt > 0)
   {
      double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
      if(tv > 0 && ts > 0) x = InpUSDjePunkt * InpEinsatz * ZinsFaktor() / (tv / ts);
   }
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 1;
   double v = MathFloor(x / step + 1e-9) * step;
   return MathMax(mn, MathMin(mx, v));
}

int Positionen(int &richtung)                 // Anzahl eigener Positionen; richtung +1/-1, 2 = gemischt
{
   int n = 0; richtung = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      int r = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      richtung = (n == 0) ? r : (richtung == r ? r : 2);
      n++;
   }
   return n;
}
bool Frei(int d)                               // wie frei() im Pine
{
   int r; int n = Positionen(r);
   if(n == 0) return true;
   if(einePos) return false;
   return r == d;
}
double Offen()
{
   double s = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic) continue;
      s += PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
   }
   return s;
}
double TagGeschlossen()                        // Ergebnis der heute (NY-Tag) gebuchten Deals dieses EAs inkl. Kommission
{
   datetime jetzt = TimeCurrent();
   if(!HistorySelect(TagStartServer(jetzt), jetzt + 86400)) return tagGeschl;
   double s = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
   {
      ulong tk = HistoryDealGetTicket(i);
      if(tk == 0) continue;
      if(HistoryDealGetString(tk, DEAL_SYMBOL) != _Symbol || (ulong)HistoryDealGetInteger(tk, DEAL_MAGIC) != InpMagic) continue;
      s += HistoryDealGetDouble(tk, DEAL_PROFIT) + HistoryDealGetDouble(tk, DEAL_COMMISSION) + HistoryDealGetDouble(tk, DEAL_SWAP) + HistoryDealGetDouble(tk, DEAL_FEE);
   }
   return s;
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
   Print(meldung);
}
bool Einstieg(int d, double lots, double sl, double tp, string km)
{
   double preis = d > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double minAbst = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   bool slFalsch = d > 0 ? sl >= preis - minAbst : sl <= preis + minAbst;
   bool tpFalsch = tp > 0 && (d > 0 ? tp <= preis + minAbst : tp >= preis - minAbst);
   if(slFalsch || tpFalsch)
   {
      meldung = km + ": Kurs schon jenseits von Stop/Ziel - ausgelassen";
      Print(meldung);
      return false;
   }
   double v = InpRisikoProzent > 0 ? LotsRisiko(d > 0, preis, sl, km) : Lots(lots);
   if(v <= 0) return false;
   if(!FTMOFrei(d > 0, v, preis, sl, km)) return false;
   bool gesendet = d > 0 ? trade.Buy(v, _Symbol, 0.0, sl, tp, km) : trade.Sell(v, _Symbol, 0.0, sl, tp, km);
   uint rc = trade.ResultRetcode();
   bool ok = gesendet && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL || rc == TRADE_RETCODE_PLACED);
   if(ok) meldung = StringFormat("%s %s %s Lot, SL %s, TP %s", km, d > 0 ? "Kauf" : "Verkauf", DoubleToString(v, 2), DoubleToString(sl, _Digits), tp > 0 ? DoubleToString(tp, _Digits) : "-");
   else   meldung = km + ": fehlgeschlagen - " + trade.ResultRetcodeDescription();
   Print(meldung);
   return ok;
}
void Linie(string nm, double p, color c)
{
   if(!InpZeichnen) return;
   if(ObjectFind(0, nm) < 0) ObjectCreate(0, nm, OBJ_HLINE, 0, 0, p);
   ObjectSetDouble(0, nm, OBJPROP_PRICE, p);
   ObjectSetInteger(0, nm, OBJPROP_COLOR, c);
   ObjectSetInteger(0, nm, OBJPROP_STYLE, STYLE_DASH);
}

//+------------------------------------------------------------------+ Tageswerte (nur abgeschlossene RTH-Tage)
bool TagesWerte()
{
   MqlRates r[];
   datetime bis = TimeCurrent();
   int n = CopyRates(_Symbol, PERIOD_M1, bis - (InpATRTage * 2 + 10) * 86400, bis, r);   // aufsteigend (alt -> neu)
   if(n <= 0) return false;
   int heute = NYTag(bis);
   int tage[]; double hoch[], tief[]; int anz = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time); int m = MinTag(ny); int t = (int)((long)ny / 86400);
      if(m < 570 || m >= 960 || t >= heute) continue;                                      // nur RTH 09:30-16:00, nur Vortage
      if(anz == 0 || tage[anz - 1] != t)
      {
         anz++; ArrayResize(tage, anz, 64); ArrayResize(hoch, anz, 64); ArrayResize(tief, anz, 64);
         tage[anz - 1] = t; hoch[anz - 1] = r[i].high; tief[anz - 1] = r[i].low;
      }
      else { hoch[anz - 1] = MathMax(hoch[anz - 1], r[i].high); tief[anz - 1] = MathMin(tief[anz - 1], r[i].low); }
   }
   if(anz < InpATRTage) return false;
   double s = 0;
   for(int j = anz - InpATRTage; j < anz; j++) s += hoch[j] - tief[j];
   atrD = s / InpATRTage; vH = hoch[anz - 1]; vL = tief[anz - 1];
   Linie("Kern_Vortageshoch", vH, clrRed); Linie("Kern_Vortagestief", vL, clrLime);
   return true;
}

//+------------------------------------------------------------------+ Vor-Eroeffnungs-Range 09:15-09:29 aus M1 (wie der Backtest, unabhaengig vom Chart-Zeitrahmen)
bool HoleRange(datetime server)
{
   int t = NYTag(server);
   if(rgTag == t) return rgOk;
   datetime start = TagStartServer(server);
   MqlRates r[];
   int n = CopyRates(_Symbol, PERIOD_M1, start + HHMM(InpR_Von) * 60 - 60, start + HHMM(InpR_Bis) * 60 + 60, r);
   int anz = 0; double h = 0, l = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time); int m = MinTag(ny);
      if((int)((long)ny / 86400) != t || m < HHMM(InpR_Von) || m >= HHMM(InpR_Bis)) continue;
      if(anz == 0) { h = r[i].high; l = r[i].low; } else { h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); }
      anz++;
   }
   if(anz < 5 && MinTag(NY(TimeCurrent())) < HHMM(InpR_Bis) + 2 && NYTag(TimeCurrent()) == t) return false;   // Daten evtl. noch nicht da -> spaeter erneut
   rgTag = t; rgOk = anz >= 5; rgH = h; rgL = l;
   if(rgOk) { Linie("Kern_RangeHoch", rgH, clrOrange); Linie("Kern_RangeTief", rgL, clrOrange); }
   return rgOk;
}

void NeuerTag(int t)
{
   tagNY = t; rODa = false; beruehrtH = false; beruehrtL = false; gesperrt = false; nA = 0; pruefeSperre = true; tagGeschl = 0;
   werteOk = TagesWerte();
}

//+------------------------------------------------------------------+ eine fertige M1-Kerze auswerten (wie Pine auf 1-Min-Chart)
void VerarbeiteKerze(const MqlRates &k, bool handeln)
{
   datetime ny = NY(k.time); int m = MinTag(ny); int t = (int)((long)ny / 86400);
   if(t != tagNY) NeuerTag(t);
   if(!werteOk) werteOk = TagesWerte();
   bool werktag = Werktag(ny);

   if(m >= 570 && m < 960 && !rODa) { rO = k.open; rODa = true; }                         // heutige RTH-Eroeffnung

   // A: Kerze, in der 09:30 + Messfenster liegt (M1: die 09:44-Kerze, M2: 09:44-09:46) -> Einstieg zur naechsten Eroeffnung
   if(InpA_An && werktag && werteOk && rODa && !gesperrt && nA < 1 && m < 570 + InpA_Min && m + tfMin >= 570 + InpA_Min)
   {
      double mv = k.close - rO;
      if(MathAbs(mv) > InpA_K * atrD)
      {
         int d = mv > 0 ? 1 : -1; double R = InpA_Stop * atrD; bool rOk = true;
         if(InpA_StopArt == STOP_A_RANGE)
         {
            rOk = HoleRange(k.time);
            if(rOk) R = d > 0 ? k.close - rgL : rgH - k.close;           // Stop = Gegenseite der Range
            else meldung = "Kern A: zu wenige M1-Kerzen 09:15-09:29 -> heute kein A";
         }
         if(rOk && R >= InpRMin && R <= InpRMax && Frei(d))
         {
            nA++;
            if(handeln)
            {
               double sl = Runde(k.close - d * R), tp = InpA_Ziel > 0 ? Runde(k.close + d * InpA_Ziel * R) : 0;
               Einstieg(d, InpA_Lots, sl, tp, "Kern A");
            }
         }
      }
   }
   // B: Vor-Pruefung (Kerze vor 09:30) und Beruehrungen im Fenster (Ausbruch passiert in DERSELBEN Kerze oder gar nicht)
   if(werteOk)
   {
      if(m < 570 && m + tfMin >= 570) { if(k.close >= vH) beruehrtH = true; if(k.close <= vL) beruehrtL = true; }
      if(m >= 570 && m < HHMM(InpB_Bis))
      {
         if(InpKerzenschluss && InpB_An && werktag && !gesperrt && handeln)                 // Kerzenschluss-Modus: Schluss jenseits des Levels
         {
            double RB = MathMin(MathMax(InpB_Stop * atrD, InpRMin), InpRMax);
            if(!beruehrtH && k.high >= vH && k.close >= vH + tick && Frei(1))
               Einstieg(1, InpB_Lots, Runde(k.close - RB), Runde(k.close + InpB_Ziel * RB), "Kern B long");
            else if(!beruehrtL && k.low <= vL && k.close <= vL - tick && Frei(-1))
               Einstieg(-1, InpB_Lots, Runde(k.close + RB), Runde(k.close - InpB_Ziel * RB), "Kern B short");
         }
         if(k.high >= vH) beruehrtH = true;
         if(k.low <= vL) beruehrtL = true;
      }
   }
   // Kerzenschluss-Modus: Zeitausstieg zum Schluss der Kerze, in der die Ausstiegszeit liegt
   if(InpKerzenschluss && handeln && m < HHMM(InpExitHHMM) && m + tfMin >= HHMM(InpExitHHMM))
   {
      int rr;
      if(Positionen(rr) > 0) SchliesseAlle("Zeitausstieg (Kerzenschluss)");
   }
}

//+------------------------------------------------------------------+ B-Ausloeser je Tick (Stop-Order 1 Tick hinter dem Level, Chartpreis)
void PruefeB()
{
   if(!InpB_An || !werteOk || gesperrt) return;
   datetime jetzt = TimeCurrent(); datetime ny = NY(jetzt); int m = MinTag(ny);
   if(!Werktag(ny) || m < 570 || m >= HHMM(InpB_Bis) || NYTag(jetzt) != tagNY) return;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double RB = MathMin(MathMax(InpB_Stop * atrD, InpRMin), InpRMax);
   if(!beruehrtH && bid >= vH + tick && Frei(1))
   {
      double e = vH + tick; beruehrtH = true;
      Einstieg(1, InpB_Lots, Runde(e - RB), Runde(e + InpB_Ziel * RB), "Kern B long");
   }
   if(!beruehrtL && bid <= vL - tick && Frei(-1))
   {
      double e = vL - tick; beruehrtL = true;
      Einstieg(-1, InpB_Lots, Runde(e + RB), Runde(e - InpB_Ziel * RB), "Kern B short");
   }
}

//+------------------------------------------------------------------+ IBS-Rueckkauf (aus NAS100_IBS_Rueckkauf_EA)
CTrade   tradeIBS;
int      ibsEntschieden = -1;
string   ibsMeldung = "wartet auf 15:58 NY";
datetime IBS_NYzuServer(datetime ny)
{
   datetime u = ny + 5 * 3600; if(USSommer(u - 3600)) u = ny + 4 * 3600;
   return u + ServerOffset(u + 2 * 3600) * 3600;
}
int IBS_TagNr(datetime ny) { return (int)((long)ny / 86400); }
int IBS_KassaSchluesse(int tage, double &schluss[], int &tagnr[])
{
   ArrayResize(schluss, 0); ArrayResize(tagnr, 0);
   MqlRates r[]; ArraySetAsSeries(r, false);
   datetime bis = TimeCurrent(), von = bis - (datetime)(tage * 86400 * 1.5);
   int n = CopyRates(_Symbol, PERIOD_M5, von, bis, r);
   if(n <= 0) return 0;
   int tagAlt = -1; double cLetzt = 0; bool hat = false;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time); int tg = IBS_TagNr(ny), mi = MinTag(ny);
      int ende = FruehSchlussTag(ny) ? 13 * 60 : 16 * 60;
      if(tg != tagAlt)
      {
         if(hat && tagAlt >= 0) { int k = ArraySize(schluss); ArrayResize(schluss, k + 1); ArrayResize(tagnr, k + 1); schluss[k] = cLetzt; tagnr[k] = tagAlt; }
         tagAlt = tg; hat = false;
      }
      if(mi >= 570 && mi + 5 <= ende) { cLetzt = r[i].close; hat = true; }
   }
   int heute = IBS_TagNr(NY(TimeCurrent()));
   if(hat && tagAlt >= 0 && tagAlt != heute) { int k = ArraySize(schluss); ArrayResize(schluss, k + 1); ArrayResize(tagnr, k + 1); schluss[k] = cLetzt; tagnr[k] = tagAlt; }
   return ArraySize(schluss);
}
bool IBS_HeuteKassa(double &h, double &l, double &c, int &anzahl)
{
   datetime nyJetzt = NY(TimeCurrent()); datetime nyStart = (datetime)(IBS_TagNr(nyJetzt) * 86400 + 570 * 60);
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, IBS_NYzuServer(nyStart), TimeCurrent(), r);
   if(n <= 0) return false;
   h = -DBL_MAX; l = DBL_MAX; anzahl = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time);
      if(IBS_TagNr(ny) != IBS_TagNr(nyJetzt) || MinTag(ny) < 570) continue;
      h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); anzahl++;
   }
   c = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   h = MathMax(h, c); l = MathMin(l, c);
   return anzahl > 0;
}
double IBS_RSI(const double &x[], int n, int per)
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
ulong IBS_Position(ulong magic)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == magic) return t;
   }
   return 0;
}
string IBS_GV(ulong magic) { return "IBS_" + _Symbol + "_" + (string)magic + "_einTag"; }
int IBS_EinTag(ulong magic, ulong ticket)
{
   if(GlobalVariableCheck(IBS_GV(magic))) return (int)GlobalVariableGet(IBS_GV(magic));
   if(PositionSelectByTicket(ticket)) return IBS_TagNr(NY((datetime)PositionGetInteger(POSITION_TIME)));
   return IBS_TagNr(NY(TimeCurrent()));
}
int IBS_TageSeit(int einTag, const int &tagnr[], int n, int heute)
{
   int k = 0; for(int i = 0; i < n; i++) if(tagnr[i] > einTag) k++;
   if(heute > einTag) k++;
   return k;
}
double IBS_Lots(double preis)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(InpIBS_FesteLots > 0) return MathMax(mn, MathMin(mx, MathFloor(InpIBS_FesteLots / step) * step));
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || preis <= 0) return 0;
   double basis = InpIBS_Basis > 0 ? InpIBS_Basis : AccountInfoDouble(ACCOUNT_BALANCE);
   double lots = MathFloor((InpIBS_Anteil / 100.0 * basis / (preis * tv / ts)) / step) * step;
   if(lots < mn) return 0;
   return MathMin(lots, mx);
}
bool IBS_Kaufen(ulong magic, string name, int heute)
{
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask - bid > InpIBS_MaxSpread) { ibsMeldung = name + ": Spread zu gross (" + DoubleToString(ask - bid, 2) + "), warte"; return false; }
   double lots = IBS_Lots(ask);
   if(lots <= 0) { ibsMeldung = name + ": Lots unter Mindestgroesse - kein Trade"; return true; }
   double sl = InpIBS_NotStop > 0 ? NormalizeDouble(ask * (1 - InpIBS_NotStop / 100.0), _Digits) : 0;
   tradeIBS.SetExpertMagicNumber(magic);
   if(tradeIBS.Buy(lots, _Symbol, 0, sl, 0, name))
   {
      GlobalVariableSet(IBS_GV(magic), heute);
      ibsMeldung = name + ": gekauft " + DoubleToString(lots, 2) + " Lots @ " + DoubleToString(ask, _Digits); Print(ibsMeldung); return true;
   }
   ibsMeldung = name + ": Kauf fehlgeschlagen " + (string)tradeIBS.ResultRetcode(); Print(ibsMeldung); return false;
}
bool IBS_Schliessen(ulong ticket, ulong magic, string grund)
{
   tradeIBS.SetExpertMagicNumber(magic);
   if(tradeIBS.PositionClose(ticket, InpSlippage)) { GlobalVariableDel(IBS_GV(magic)); ibsMeldung = grund; Print(grund); return true; }
   ibsMeldung = grund + " - Schliessen fehlgeschlagen " + (string)tradeIBS.ResultRetcode(); Print(ibsMeldung); return false;
}
void IBS_Entscheiden()
{
   datetime nyJ = NY(TimeCurrent()); int heute = IBS_TagNr(nyJ);
   double h, l, c; int anz;
   if(!IBS_HeuteKassa(h, l, c, anz)) { ibsMeldung = "keine Kassa-Daten heute"; ibsEntschieden = heute; return; }
   int soll = (FruehSchlussTag(nyJ) ? HHMM(InpIBS_EntscheidFr) : HHMM(InpIBS_Entscheid)) - 570;
   if(anz < 0.6 * soll) { ibsMeldung = "zu wenig M1-Kerzen heute (" + (string)anz + ")"; ibsEntschieden = heute; return; }
   if(h <= l) { ibsMeldung = "Hoch = Tief"; ibsEntschieden = heute; return; }
   double ibs = (c - l) / (h - l);
   double sc[]; int tn[]; int n = IBS_KassaSchluesse(220, sc, tn);
   if(n < 60) { ibsMeldung = "zu wenig Tageshistorie (" + (string)n + " Tage) - M5-Verlauf laden"; return; }
   double cVor = sc[n - 1];
   double serie[]; ArrayResize(serie, n + 1); for(int i = 0; i < n; i++) serie[i] = sc[i]; serie[n] = c;
   double rsi21 = IBS_RSI(serie, n + 1, 21);
   bool fertig = true; string info = StringFormat("IBS %.2f RSI21 %.1f Vortag %s", ibs, rsi21, DoubleToString(cVor, _Digits));
   if(InpIBS_D01)
   {
      ulong m = InpIBS_Magic, t = IBS_Position(m); bool rein = ibs < 0.2;
      if(t != 0)
      {
         int seit = IBS_TageSeit(IBS_EinTag(m, t), tn, n, heute);
         if(ibs > 0.8) IBS_Schliessen(t, m, StringFormat("D01 raus: IBS %.2f > 0,8", ibs));
         else if(seit >= 5)
         {
            if(rein) { GlobalVariableSet(IBS_GV(m), heute); ibsMeldung = "D01: 5 Tage um, IBS < 0,2 -> bleibt (neu gezaehlt)"; }
            else IBS_Schliessen(t, m, StringFormat("D01 raus: %d Tage gehalten", seit));
         }
      }
      else if(rein) fertig = IBS_Kaufen(m, StringFormat("D01 IBS %.2f", ibs), heute) && fertig;
   }
   if(InpIBS_D06)
   {
      ulong m = InpIBS_Magic + 1, t = IBS_Position(m); bool rein = ibs < 0.25 && rsi21 != EMPTY_VALUE && rsi21 < 45;
      if(t != 0)
      {
         if(c > cVor)
         {
            if(rein) ibsMeldung = "D06: Schluss > Vortag, Einstieg wieder erfuellt -> bleibt";
            else IBS_Schliessen(t, m, StringFormat("D06 raus: Schluss %.2f > Vortag %.2f", c, cVor));
         }
      }
      else if(rein) fertig = IBS_Kaufen(m, StringFormat("D06 IBS %.2f RSI21 %.1f", ibs, rsi21), heute) && fertig;
   }
   if(fertig) ibsEntschieden = heute;
   ibsMeldung = TimeToString(nyJ, TIME_DATE | TIME_MINUTES) + " NY: " + info + " | " + ibsMeldung;
}
void IBS_Timer()
{
   if(!InpIBS_An) return;
   datetime nyJ = NY(TimeCurrent()); int heute = IBS_TagNr(nyJ), mi = MinTag(nyJ);
   if(!Werktag(nyJ) || ibsEntschieden == heute) return;
   int zeit = FruehSchlussTag(nyJ) ? HHMM(InpIBS_EntscheidFr) : HHMM(InpIBS_Entscheid);
   if(mi >= zeit && mi <= zeit + 1) IBS_Entscheiden();
}
string IBS_Status()
{
   if(!InpIBS_An) return "IBS-Teil aus";
   string s = "IBS (je " + DoubleToString(InpIBS_Anteil, 0) + " %): D01 " + (IBS_Position(InpIBS_Magic) != 0 ? "OFFEN" : "-") + " | D06 " + (IBS_Position(InpIBS_Magic + 1) != 0 ? "OFFEN" : "-");
   return s + " | " + ibsMeldung;
}

void Anzeige()
{
   datetime jetzt = TimeCurrent();
   double RB = MathMin(MathMax(InpB_Stop * atrD, InpRMin), InpRMax);
   string stopA = InpA_StopArt == STOP_A_RANGE ? (rgTag == NYTag(jetzt) && rgOk ? StringFormat("Range %s-%s", DoubleToString(rgL, _Digits), DoubleToString(rgH, _Digits)) : "Range 09:15-09:29 (ab 09:30)")
                                               : StringFormat("%.1f", InpA_Stop * atrD);
   string werte = werteOk ? StringFormat("ATR(%d RTH-Tage) %.1f | A Schwelle %.1f / Stop %s | B Stop %.1f\nVortag Hoch %s / Tief %s | B long %s, short %s",
                                         InpATRTage, atrD, InpA_K * atrD, stopA, RB, DoubleToString(vH, _Digits), DoubleToString(vL, _Digits),
                                         beruehrtH ? "erledigt" : "offen", beruehrtL ? "erledigt" : "offen")
                          : "Tageswerte: sammle Daten (mind. " + IntegerToString(InpATRTage) + " RTH-Tage M1-Verlauf noetig)";
   Comment(StringFormat("Kern-Bot MNQ %s   NY %s   %s   Signal-Kerzen %s%s\n%s\nTag geschlossen %.0f | offen %.0f | Sperre %.0f%s\n%s",
           InpA_StopArt == STOP_A_RANGE ? "V2 FTMO (Stop A Range)" : "Fassung 5 (Stop A ATR)", TimeToString(NY(jetzt), TIME_DATE | TIME_MINUTES), einePos ? "nur eine Position" : "gleiche Richtung erlaubt",
           StringSubstr(EnumToString(tf), 7), (tfMin > 1 || InpKerzenschluss) ? (InpKerzenschluss ? ", nur Kerzenschluss (nicht getestet)" : " (nicht getestet)") : "", werte,
           tagGeschl, Offen(), SperreUSD(), gesperrt ? "  GESPERRT" : "", meldung) + "\n" + AuszahlungsText() + "\n" + IBS_Status());
}


//+------------------------------------------------------------------+
int OnInit()
{
   {
      double tv0 = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts0 = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), mn0 = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
      if(ts0 > 0) Print(StringFormat("Kern V2 Vantage: Mindest-Lot %.2f = %.2f $ je Punkt (bei 110 Pkt Stop %.2f $) | Konto %.2f | Risiko %.1f %% je Trade, Mindest-Lot erlaubt bis %.0f %%",
                                    mn0, mn0 * tv0 / ts0, 110.0 * mn0 * tv0 / ts0, AccountInfoDouble(ACCOUNT_BALANCE), RisikoAktuell(), InpMaxRisikoMinLot));
      PrintFormat("Risiko-Modus %d (%s) | Startkapital %.2f | Hoechststand %.2f | Risiko jetzt %.2f %%", InpRisikoModus,
                  InpRisikoModus == 1 ? "Stufen" : (InpRisikoModus == 2 ? "Bremse" : "fest"), StartKap(), KontoHoch(), RisikoAktuell());
   }
   trade.SetExpertMagicNumber(InpMagic);
   trade.SetDeviationInPoints(InpSlippage);
   trade.SetTypeFillingBySymbol(_Symbol);
   tick = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tick <= 0) tick = _Point;
   einePos = InpEinePos;
   if(!einePos && AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   {
      einePos = true;
      Print("Netting-Konto: getrennte Stop/Ziel je Einstieg nicht moeglich -> nur eine Position gleichzeitig.");
   }
   if(InpATRTage < 2 || InpA_Min < 1 || HHMM(InpB_Bis) <= 570 || HHMM(InpR_Bis) <= HHMM(InpR_Von) || HHMM(InpR_Bis) > 570) return INIT_PARAMETERS_INCORRECT;
   tf = (InpZeitrahmen == PERIOD_CURRENT) ? (ENUM_TIMEFRAMES)_Period : InpZeitrahmen;
   tfSek = PeriodSeconds(tf); tfMin = MathMax(1, tfSek / 60);
   if(tfMin > 1) Print("Signal-Kerzen ", EnumToString(tf), ": nicht getestet (getestet ist nur M1). A misst bis zum Schluss der Kerze, in der 09:45 liegt.");
   if(tfMin > 30) Print("ACHTUNG: Kerzen ueber 30 Minuten passen nicht zu den Regeln (09:30/09:45/12:00) - Ergebnis kaum sinnvoll.");
   // heutigen Zustand aus den schon fertigen Signal-Kerzen nachholen (OHNE zu handeln) - z. B. nach Neustart
   datetime jetzt = TimeCurrent();
   aktBar = iTime(_Symbol, tf, 0);
   MqlRates r[];
   int n = (aktBar > 0) ? CopyRates(_Symbol, tf, TagStartServer(jetzt) - tfSek, aktBar - 1, r) : 0;
   for(int i = 0; i < n; i++)
      if(r[i].time < aktBar) { VerarbeiteKerze(r[i], false); letzteBar = r[i].time; }
   if(letzteBar == 0) letzteBar = aktBar - tfSek;
   pruefeSperre = true;
   tradeIBS.SetDeviationInPoints(InpSlippage); tradeIBS.SetTypeFillingBySymbol(_Symbol);
   EventSetTimer(10);
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason)
{
   EventKillTimer();
   Comment("");
   ObjectDelete(0, "Kern_Vortageshoch"); ObjectDelete(0, "Kern_Vortagestief"); ObjectDelete(0, "Kern_RangeHoch"); ObjectDelete(0, "Kern_RangeTief");
}
void OnTrade() { pruefeSperre = true; KontoHoch(); }
void OnTimer() { IBS_Timer(); }

void OnTick()
{
   datetime jetzt = TimeCurrent();
   // 1) neue fertige Signal-Kerzen auswerten (aeltere Rueckstaende nur fuer den Zustand, nie fuer Einstiege)
   datetime t0 = iTime(_Symbol, tf, 0);
   if(t0 > 0 && t0 != aktBar)
   {
      aktBar = t0;
      datetime start = TagStartServer(jetzt) - tfSek;                                     // nie weiter zurueck als bis Tagesbeginn (NY)
      if(letzteBar < start) letzteBar = start;
      MqlRates r[];
      int n = CopyRates(_Symbol, tf, letzteBar + tfSek, t0 - 1, r);
      for(int i = 0; i < n; i++)
      {
         if(r[i].time <= letzteBar || r[i].time >= t0) continue;
         VerarbeiteKerze(r[i], (t0 - r[i].time) <= 2 * tfSek);
         letzteBar = r[i].time;
      }
      pruefeSperre = true;
   }
   // 2) Tagessperre (geschlossene Verluste) und Not-Aus (inkl. offen)
   if(pruefeSperre)
   {
      pruefeSperre = false; tagGeschl = TagGeschlossen();
      double lim = SperreUSD();
      if(lim > 0 && !gesperrt && tagGeschl <= -lim) { gesperrt = true; meldung = StringFormat("Tagessperre: %.0f geschlossen -> heute keine neuen Einstiege", tagGeschl); Print(meldung); }
   }
   int rr; int nPos = Positionen(rr);
   if(InpNotAus > 0 && nPos > 0 && tagGeschl + Offen() <= -InpNotAus) { gesperrt = true; SchliesseAlle("Not-Aus"); nPos = 0; }
   // 3) Zeitausstieg 15:55 NY, ausserhalb RTH und vor Ende der Broker-Handelszeit (Halbtage)
   int nyMin = MinTag(NY(jetzt));
   bool frueh = FruehSchlussTag(NY(jetzt)) && nyMin >= HHMM(InpFruehSchluss);              // US-Feiertag/Halbtag: Boerse schliesst ~13:00
   bool zeit = frueh || (InpKerzenschluss ? nyMin >= 960 : nyMin >= HHMM(InpExitHHMM));                // Kerzenschluss-Modus: Zeitausstieg ueber die Kerze, hier nur Sicherheitsnetz 16:00
   bool ende = zeit || nyMin < 570 || MinutenBisSchluss() <= InpVorSchluss;
   if(ende && nPos > 0) SchliesseAlle(frueh ? "Zeitausstieg Feiertag (Fruehschluss)" : (zeit ? "Zeitausstieg" : "ausserhalb RTH / Handelsende"));
   // 4) B-Ausloeser
   if(!ende && !InpKerzenschluss) PruefeB();                                              // Stop-Order-Modus (getestet)
   IBS_Timer();                                                                           // IBS-Teil (eigene Magic Numbers, laeuft ueber Nacht)
   Anzeige();
}
//+------------------------------------------------------------------+
