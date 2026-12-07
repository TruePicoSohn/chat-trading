//+------------------------------------------------------------------+
//|  FTMO_Nasdaq_Alles_Fluss_EA.mq5 (06.12.2026, r895-r903)            |
//|  = FTMO_Nasdaq_Alles_EA (r860) + ZWEI FILTER (nur Positionsgroesse, |
//|  keine Trades kommen hinzu oder fallen weg):                        |
//|  1 ORB 5 Min x EFF ("Aufwand gegen Ergebnis", Orderflow r901/r902): |
//|    EFF = |Schluss 09:34 - Eroeffnung 09:30| / Tick-Volumen 09:30-   |
//|    09:34. Hoeher als das Mittel der letzten 20 Handelstage = leichte |
//|    Eroeffnung -> Gewicht 1,25, sonst 0,5. NQ 2010-26: ORB +0,53 R    |
//|    statt +0,14 R je Trade, 14 von 17 Jahren, p < 0,0001.            |
//|  2 Kern A x Vor-Eroeffnung (r893/r895): Eroeffnung 09:30 minus      |
//|    Eroeffnung 09:00 in Signalrichtung -> Gewicht 1,25, sonst 0,75.  |
//|    Futures p 0,014, CFD p 0,0006, Permutation p 0,016 / 0,002.      |
//|  ADAPTIV (wie getestet): Gewichte nur, wenn in den letzten 250      |
//|  eigenen Trades des Teils bestaetigte im Mittel besser waren als    |
//|  unbestaetigte (R aus der Konto-Historie, Kennung im Kommentar      |
//|  "ORB5 J/N", "Kern A J/N"). Solange < 250 Trades: Gewichte an      |
//|  (Schalter; der Filter war 2017-2026 fast durchgehend aktiv).       |
//|  FTMO 100K, alle Bots ohne BTC-TREND (r903c, 1.500 Pfade x 4 J.):   |
//|   ohne Filter  7.164 $/Mon, Konto verloren 13 %                     |
//|   mit Filter   8.172 $/Mon, Konto verloren  9 %                     |
//|  NIE Gewicht 1,5: der schlechteste Plan-Tag (06.08.2024) reisst     |
//|  dann die FTMO-Tagesgrenze (Verlustquote 57 %).                     |
//|  EFF getestet mit echtem CME-Volumen; MT5-CFD hat nur Tick-Volumen  |
//|  (MNQ-Ticks: Tick-Zahl stuft zu 95-98 % gleich ein - FTMO-Feed      |
//|  selbst ungeprueft). Kern A mit Range-Stop (V2, wie hier) geprueft  |
//|  (r922): Sharpe 0,076 -> 0,085 bei 1,25/0,75, p 0,012, beide Haelften|
//|  STANDARD (InpOR_FilterArt = 2): Pfad-Effizienz der fuenf M1-Kerzen  |
//|  09:30-09:34 = |Koerper| / Summe der Ein-Minuten-Schritte, OHNE      |
//|  Volumen. NQ-Futures 0,118 -> 0,127 (p 0,0006), NAS100-CFD p 0,020;  |
//|  FTMO-Plan 8.053 $/Mon bei 11 % Verlust (EFF: 8.172 $ / 9 %, aber das |
//|  FTMO-Tick-Volumen ist ungeprueft -> EFF nur als Option 0).          |
//|  Ersatz 2: InpOR_FilterArt = 1 (Koerper >= 0,10 ATR,                |
//|  r912: Sharpe 0,118 -> 0,122; EFF 0,128; beide zusammen schlagen den |
//|  Koerper allein, p 0,013 - das Volumen traegt also zusaetzlich bei). |
//|  3 Kern B (Einstieg ab 09:35) x leichte Eroeffnung (Pfad-Effizienz, |
//|    r925/r925b): Futures p 0,020, CFD p 0,006 -> Gewicht 1,25/0,75.  |
//|  ERST AUF DEMO / IM STRATEGIETESTER. NICHT hier kompiliert.         |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  STAND 06.12.2026 SPAET (r860): ORB 5 Min Mindest-Koerper 0,05 ATR |
//|  statt 0,10 -> 3,6 statt 2,3 Trades/Woche; NQ 2010-26 PF 1,38/1,45,|
//|  Pruefen +634 statt +572 R; FTMO-Plan 24 M Median +62.700 statt    |
//|  +58.400 $, verloren 0,11x statt 0,21x. Risiko bleibt 0,25 % (0,30 |
//|  -> verloren 0,40x).                                               |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  STAND 06.12.2026 (r842/r843): NEU Teil 6 "ORB 5 Min" (Magic       |
//|  20261263): Kerze 09:30-09:35 NY, Koerper > 0,1 ATR -> Einstieg    |
//|  09:35 in Kerzen-Richtung, Stop 0,1 ATR, Ziel 10R, raus 15:55.     |
//|  NQ 2010-26 PF 1,51/1,55, jedes Jahr plus, Ticks 2024-26 PF 1,53,  |
//|  zweite Datenquelle (HistData) 2013-26 PF 1,63/1,51. Treffer ~21 %. |
//|  FTMO-Plan + 0,25 %/Trade: +1.300 $/Monat, 24 M Median +58K statt   |
//|  +40K, verloren 0,21x statt 0,06x. NICHT kompiliert/MT5-getestet.  |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  STAND 05.12.2026 SPAET (r828, 2. MT5-Test des Nutzers):           |
//|  - FTMO zaehlt offene Verluste aus Vortagen gegen die Tagesgrenze   |
//|    (Kontostand 00:00 - 5 %). Rueckkauf 15 % riss sie oft -> der     |
//|    Konto-Schutz schloss 73 Rueckkauf-Positionen (-35.116 EUR).      |
//|  - NEU: Rueckkauf 5 % je Regel (max. 0,3 Lot), Vor-FOMC aus.       |
//|  r828 je 100K/24 M: Median +33.100 $, Konto verloren 0x.          |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  STAND 05.12.2026 (nach MT5-Test des Nutzers Vantage 2026):        |
//|  - FVG-Teil AUS: Kern/V3/Rueckkauf = Python (Korr. 0,96/0,95), FVG  |
//|    verlor (-25.800 EUR). Ursache: Python-Sim nahm bei mehreren      |
//|    wartenden Auftraegen den aelteren (Zukunftsblick). Live-gerecht  |
//|    PF 0,92 -> FVG ist KEINE Strategie. Code bleibt, Schalter aus.   |
//|  - V3/FVG werteten jede M1-Kerze beim 1. Tick aus -> behoben.      |
//|  - Rueckkauf 15 % je Regel (r823 ohne FVG, nur Nasdaq).            |
//|  - NEU Teil 5 Vor-FOMC (r825, Magic 20261262): Kauf 15:58 NY am    |
//|    Tag vor der Fed-Erklaerung, Verkauf 13:55, 30 % Nennwert.       |
//|    r825 je 100K/24 M: Median +42.200 $ (ohne: +41.200), 0,09x.     |
//|  r823 ohne FVG je 100K, 24 M: Median +41.200 $, verloren 0,09x;    |
//|  mit Gold/BTC/USDJPY-EAs (Rueckkauf 10 %): +53.700 $, 0,06x.       |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  FTMO_Nasdaq_Alles_EA.mq5 (05.12.2026) - ALLES IN EINEM BOT fuer   |
//|  FTMO Swing 100K (US100/NAS100, M1-Chart, HEDGING-Konto):           |
//|  STANDARD JETZT 100K (Swing gibt es bei FTMO nur bis 100K). Alle   |
//|  Groessen sind % / je 100K -> Ergebnis = Haelfte der 200K-Zahlen:   |
//|  Median 24 M ~+65.900 $, verloren 0,06x (mit Gold/BTC/USDJPY)      |
//|   1 Kern-Bot V2 (A Eroeffnungsimpuls + B Vortages-Ausbruch)         |
//|     Magic 20261230, Risiko 0,56 % je Trade                          |
//|   2 V3 Rauschband (alle 30 Min, VWAP-Trail, flat 16:00) 20261260    |
//|   3 FVG 10 Min, Ziel MSNR-4h (Limit, max. 3/Tag, raus 15:55) 20261261|
//|   4 9 Rueckkauf-Regeln (15:58 NY, halten ueber Nacht) 20261250-58   |
//|  Groesse nach r822: Nasdaq-Intraday-Teil (1-3) x0,45 gegenueber dem |
//|  alten Plan (V2 1,25 % -> 0,56 %; V3/FVG je 7,9 $/Pkt je 100K).     |
//|  r822 (FTMO 200K, 47 Starts je 24 Mon., 10.000 $ Puffer, Tagesbasis)|
//|   nur Nasdaq V2+R9:      Median +89.341 $, Konto verloren 1,15x     |
//|   dieser Bot (1-4):      Median +103.223 $, Konto verloren 0,09x    |
//|   + Gold/BTC/USDJPY-EAs: Median +131.853 $, Konto verloren 0,06x    |
//|  NEU: Konto-Schutz fuer ALLE Teile: Tagesverlust inkl. offen >=     |
//|  4,5 % vom Startkapital -> alles schliessen, Rest des Tages Pause   |
//|  (nicht getestet, nur Notbremse vor der FTMO-5-%-Grenze).          |
//|  Teile 1 und 4 = FTMO_Index_Plan_R9_EA unveraendert; 2 und 3 =      |
//|  Nasdaq_V3_Rauschband_EA / Nasdaq_FVG10_MSNR4h_EA mit Feiertags-    |
//|  Fruehschluss. ERST AUF DEMO. NICHT hier kompiliert.               |
//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//|  FTMO_Index_Plan_R9_EA.mq5 (30.11.2026) = FTMO_Index_Plan_EA       |
//|  (Nasdaq-V2 Kern-Bot, unveraendert) + NAS100_Rueckkauf_9_EA 1.10    |
//|  (9 Rueckkauf-Regeln D01, D06, D12, D14, D18, D28, D32, D35, D118)  |
//|  in EINER Datei. Beide Teile laufen getrennt mit eigenen Magic      |
//|  Numbers: V2 = InpMagic (20261230), Rueckkauf = InpR9_Magic + 0..8  |
//|  (20261250-58). Der V2-Teil schliesst nur seine eigenen Positionen  |
//|  (15:55 / ausserhalb RTH) - die Rueckkauf-Positionen bleiben ueber  |
//|  Nacht liegen (so getestet). Entscheidung Rueckkauf 15:58 NY.       |
//|  Groesse Rueckkauf: 10 % von 100.000 je Regel (feste Basis), hoech- |
//|  stens 0,6 Lots je Regel (Sicherheitsgrenze nach dem Tester-Fehler). |
//|  HEDGING-KONTO NOETIG (FTMO ist Hedging): auf Netting wuerden sich  |
//|  V2-Shorts und Rueckkauf-Longs verrechnen.                         |
//|  Schalter InpR9_An = false -> exakt der alte Nasdaq-Bot.           |
//|  r794 (FTMO 100K, 2021-01 bis 2026-11, Tagesbewertung 16:00 NY):    |
//|   V2 allein        +3.173 $/Monat, Rueckgang 29.558 $, Tag -2.638 $ |
//|   V2 + 9 je 10 %   +3.641 $/Monat, Rueckgang 28.135 $, Tag -3.992 $ |
//|   V2 + 9 je 5 %    +3.407 $/Monat, Rueckgang 28.846 $, Tag -2.769 $ |
//|   kein Tag unter -5.000 $ (FTMO-Tagesgrenze zaehlt auch OFFENE       |
//|   Verluste waehrend des Tages - die Rechnung bewertet nur 16:00).    |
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
#property version   "1.10"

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
input double  InpRisikoProzent   = 0.56;     // Risiko je Trade in % (r822: 0,45 x 1,25 %) - gilt nur im Risiko-Modus 0 (fest); 0 = feste Lots oben
input double  InpMaxRisikoMinLot = 1.0;     // Mindest-Lot trotzdem handeln, wenn sein Risiko hoechstens x % ist (0 = nie; 1 % verhindert z. B. 1 NQ = ~2 % Risiko)
input double  InpStartKapital    = 100000;     // Startkapital (FTMO Swing 100K; auch Groesse V3/FVG und Konto-Schutz; 0 = Kontostand beim ersten Start)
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
input group "Rueckkauf 9 Regeln (r788, nur long, haelt ueber Nacht, eigene Magic Numbers)"
input bool    InpR9_An        = true;      // Rueckkauf-Teil aktiv (false = nur Nasdaq-V2)
input bool    InpR9_D01       = true;      // D01 IBS < 0,2 (streng bestanden)
input bool    InpR9_D06       = true;      // D06 IBS < 0,25 & RSI21 < 45 (streng bestanden)
input bool    InpR9_D12       = true;      // D12 RSI2 < 25 zwei Tage, > SMA200
input bool    InpR9_D14       = true;      // D14 5-Tage-Tief-Schluss
input bool    InpR9_D18       = true;      // D18 Williams %R(2) < -90
input bool    InpR9_D28       = true;      // D28 Z-Wert(20) < -2
input bool    InpR9_D32       = true;      // D32 Schluss < Vortagestief & IBS < 0,3
input bool    InpR9_D35       = true;      // D35 unteres Bollinger & RSI2 < 10
input bool    InpR9_D118      = true;      // D118 > SMA200 & RSI2 < 5
input double  InpR9_Anteil    = 5.0;       // Nennwert JE REGEL in % (r828: 5 - groesser reisst die FTMO-Tagesgrenze, weil offene Verluste aus Vortagen zaehlen)
input double  InpR9_MaxGesamt = 0.0;       // 0 = aus; sonst hoechstens so viel % Gesamt-Nennwert ueber alle Regeln
input double  InpR9_Basis     = 0;         // feste Basis fuer den Nennwert (0 = aktueller Kontostand)
input double  InpR9_FesteLots = 0.0;       // > 0: feste Lots je Regel statt Anteil
input double  InpR9_MaxLots   = 0.3;       // hoechstens so viele Lots je Regel (5 % von 100K bei Kurs 25.000 = 0,2 Lot); 0 = aus
input double  InpR9_NotStop   = 0.0;       // 0 = kein Stop (getestet); > 0 = Not-Stop in % vom Kurs (NICHT getestet)
input double  InpR9_MaxSpread = 5.0;       // kein Einstieg bei groesserem Spread (Indexpunkte)
input int     InpR9_Entscheid = 1558;      // Entscheidung (HHMM NY), Kassaschluss 16:00
input int     InpR9_EntscheidFr = 1258;    // an US-Feiertagen/Halbtagen
input ulong   InpR9_Magic     = 20261250;  // Magic D01; die anderen = +1 ... +8
input group "V3 Rauschband (Verbund r819/r822: 14 Tage, Band x1, VWAP-Trail, alle 30 Min, kein Stop)"
input bool    InpV3_An        = true;      // V3 aktiv
input double  InpV3_USD100K   = 7.9;       // $ je Punkt je 100.000 Startkapital (r822: 0,45 x 17,5; 100K -> 7,9 $/Pkt)
input int     InpV3_Tage      = 14;        // Rauschband: Tage
input double  InpV3_Mult      = 1.0;       // Band-Multiplikator
input bool    InpV3_VWAP      = true;      // Ausstieg an max(Band, VWAP)
input int     InpV3_Takt      = 30;        // Pruef-Takt (Minuten ab 09:30)
input bool    InpV3_Feiertage = true;      // Feiertage aus dem 3in1-Skript auslassen
input double  InpV3_NotStop   = 0.0;       // Not-Stop in % vom Einstieg (0 = aus, wie getestet)
input ulong   InpV3_Magic     = 20261260;  // Magic V3
input group "FVG 10 Min, Ziel MSNR-4h (Verbund: Puffer 0,1 ATR, 12 Kerzen gueltig, Ziel >= 1R, max. 3/Tag)"
input bool    InpFV_An        = false;     // FVG AUS: live-gerecht gerechnet PF 0,92 (2019-25) / 0,76 (2026), MT5 2026 PF 0,89 - alter Test war Rechenfehler
input double  InpFV_USD100K   = 7.9;       // $ je Punkt je 100.000 Startkapital (r822)
input int     InpFV_TF        = 10;        // FVG-Zeitrahmen (Minuten, an der Uhr)
input double  InpFV_Puffer    = 0.1;       // Stop-Puffer (x ATR der 10-Min-Kerzen)
input int     InpFV_Gueltig   = 12;        // Auftrag gueltig (Anzahl 10-Min-Kerzen)
input double  InpFV_MinRR     = 1.0;       // Ziel mindestens (x Risiko)
input double  InpFV_MaxRR     = 10.0;      // Ziel hoechstens (x Risiko)
input int     InpFV_Von       = 575;       // FVG-Kerzenende ab (Minute NY, 575 = 09:35)
input int     InpFV_Bis       = 900;       // FVG-Kerzenende vor (Minute NY, 900 = 15:00)
input int     InpFV_Exit      = 955;       // Ausstieg / letzte Fuellung (Minute NY, 955 = 15:55)
input int     InpFV_MaxTag    = 3;         // max. Trades je Tag (Risiko 4-150 Pkt wie Kern: InpRMin/InpRMax)
input int     InpFV_MSNRAlter = 120;       // MSNR-Level hoechstens so viele 4h-Kerzen alt
input ulong   InpFV_Magic     = 20261261;  // Magic FVG
input group "Vor-FOMC (r825: Kauf 15:58 NY am Tag vor der Fed-Erklaerung, Verkauf 13:55 am FOMC-Tag, nur long)"
input bool    InpFO_An        = false;     // Vor-FOMC (r828: bringt mit richtiger FTMO-Regel nur +1.700 $ bei mehr Rueckgang -> aus; schwacher Beleg)
input double  InpFO_Anteil    = 30.0;      // Nennwert in % vom Kontostand (r825: 30)
input double  InpFO_MaxLots   = 1.8;       // hoechstens so viele Lots (30 % von 100K bei Kurs 25.000 = 1,2 Lot)
input int     InpFO_Verkauf   = 1355;      // Verkauf am FOMC-Tag (HHMM NY, Erklaerung 14:00)
input string  InpFO_Termine   = "2020.01.29,2020.04.29,2020.06.10,2020.07.29,2020.09.16,2020.11.05,2020.12.16,2021.01.27,2021.03.17,2021.04.28,2021.06.16,2021.07.28,2021.09.22,2021.11.03,2021.12.15,2022.01.26,2022.03.16,2022.05.04,2022.06.15,2022.07.27,2022.09.21,2022.11.02,2022.12.14,2023.02.01,2023.03.22,2023.05.03,2023.06.14,2023.07.26,2023.09.20,2023.11.01,2023.12.13,2024.01.31,2024.03.20,2024.05.01,2024.06.12,2024.07.31,2024.09.18,2024.11.07,2024.12.18,2025.01.29,2025.03.19,2025.05.07,2025.06.18,2025.07.30,2025.09.17,2025.10.29,2025.12.10,2026.01.28,2026.03.18,2026.04.29,2026.06.17,2026.07.29,2026.09.16,2026.10.28,2026.12.09,2027.01.27,2027.03.17,2027.04.28,2027.06.09,2027.07.28,2027.09.15,2027.10.27,2027.11.17,2028.01.26"; // FOMC-Erklaerungstage (JJJJ.MM.TT); 2027 vorlaeufig - jaehrlich ergaenzen (federalreserve.gov)
input ulong   InpFO_Magic     = 20261262;  // Magic Vor-FOMC
input int     InpHistTage     = 45;        // Kalendertage M1-Historie beim Start (V3-Band, MSNR-Level, ATR)
input group "ORB 5 Min (r842/r843: Kerze 09:30-09:35, Koerper > 0,1 ATR -> Einstieg 09:35, Stop 0,1 ATR, Ziel 10R)"
input bool    InpOR_An        = true;      // Teil 6 ORB 5 Min an (r843: FTMO-Plan +1.300 $/Monat bei 0,25 %)
input double  InpOR_Risiko    = 0.25;      // Risiko in % vom Konto bis zum Stop (r843: 0,25 - 0,5 verliert schon 1,1x je 24 M)
input double  InpOR_Koerper   = 0.05;      // Mindest-Koerper der 5-Min-Kerze in x ATR (r860: 0,05 = 3,6 Trades/Woche, Pruefen +634 statt +572 R, FTMO verloren 0,11x statt 0,21x)
input double  InpOR_Stop      = 0.10;      // Stop in x ATR (getestet 0,10)
input double  InpOR_ZielR     = 10.0;      // Ziel in x Risiko (getestet 10; 0 = nur Ausstieg 15:55)
input double  InpOR_MaxLots   = 20.0;      // hoechstens so viele Lots
input ulong   InpOR_Magic     = 20261263;  // Magic ORB 5 Min
input group "Filter NEU (r895-r903): EFF fuer ORB 5 Min, Vor-Eroeffnung fuer Kern A (nur Positionsgroesse)"
input int     InpFI_Modus     = 2;         // 0 = aus (= alter Bot), 1 = fest (Gewichte immer), 2 = adaptiv wie getestet
input int     InpFI_N         = 250;       // adaptiv: Rueckblick in eigenen Trades je Teil (getestet 250)
input bool    InpFI_Start     = true;      // adaptiv, solange < N eigene Trades in der Historie: Gewichte an (false = 1,0)
input double  InpOR_GewJa     = 1.25;      // ORB: Gewicht bei leichter Eroeffnung (EFF bestaetigt) - NIE 1,5 (Tagesgrenze, r903)
input double  InpOR_GewNein   = 0.5;       // ORB: Gewicht sonst
input int     InpOR_EffTage   = 20;        // ORB: EFF-Vergleich mit dem Mittel der letzten x Handelstage (getestet 20)
input int     InpOR_FilterArt = 2;         // ORB-Bestaetigung: 2 = Pfad-Effizienz der 5 M1-Kerzen (STANDARD: ohne Volumen, auf Futures UND CFD bestanden, r924/r924b), 0 = EFF mit Tick-Volumen (Futures-Sharpe 0,128, FTMO-Feed ungeprueft), 1 = Koerper >= 0,10 ATR
input double  InpA_GewJa      = 1.25;      // Kern A: Gewicht wenn 09:00->09:30 in Signalrichtung
input double  InpA_GewNein    = 0.75;      // Kern A: Gewicht sonst
input int     InpA_VorVon     = 900;       // Kern A: Vor-Eroeffnung ab (HHMM NY, getestet 09:00)
input bool    InpB_PfadAn     = false;     // (r928: im FTMO-Konto +11 $/Mon, Verlust 11 -> 13 % -> Standard AUS) Kern B ab 09:35: leichte Eroeffnung (Pfad-Effizienz 09:30-09:34) als Gewicht (r925/r925b: Futures p 0,020, CFD p 0,006)
input double  InpB_GewJa      = 1.25;      // Kern B: Gewicht bei leichter Eroeffnung (getestet adaptiv 1,5/0,5 - hier vorsichtig 1,25)
input double  InpB_GewNein    = 0.75;      // Kern B: Gewicht sonst
input group "Konto-Schutz (ALLE Teile zusammen, nicht getestet)"
input double  InpTagesStopp   = 4.5;       // Tagesverlust inkl. offen >= x % vom Startkapital -> alles schliessen, Tag Pause (0 = aus; FTMO-Grenze 5 %)
input double  InpGesamtStopp  = 9.0;       // Konto inkl. offen unter Startkapital - x % -> alles schliessen, EA handelt NICHT mehr (FTMO-Grenze 10 %; 0 = aus)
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
double   gFaktor = 1.0;                                   // Filter-Gewicht fuer den naechsten Einstieg (Kern A)
string   FI_meldungA = "Filter Kern A: wartet", FI_meldungOR = "Filter ORB: wartet", FI_meldungB = "Filter Kern B: wartet";
double   rO = 0; bool rODa = false;
double   rgH = 0, rgL = 0; bool rgOk = false; int rgTag = -1;   // Vor-Eroeffnungs-Range (Stop A = Range)
bool     beruehrtH = false, beruehrtL = false, gesperrt = false, pruefeSperre = true;
int      nA = 0;
bool     einePos = true;
double   tick = 0, tagGeschl = 0;
ENUM_TIMEFRAMES tf = PERIOD_M1;
int      tfMin = 1, tfSek = 60;
// Konto-Schutz (alle Teile)
int    schutzTag = -1, saldoTag = -1;
double saldo0 = 0;
bool   gesamtAus = false;                                                         // Gesamt-Schutz ausgeloest -> keine Einstiege mehr bis Neustart
int    ServerTag() { return (int)((long)TimeCurrent() / 86400); }                 // FTMO-Tag = Mitternacht Serverzeit
bool   SchutzAktiv() { return gesamtAus || (InpTagesStopp > 0 && schutzTag == ServerTag()); }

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
   double pr = RisikoAktuell() * gFaktor;                          // Filter-Gewicht (1,0 ausser Kern A mit Filter)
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
   x *= gFaktor;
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
   if(SchutzAktiv()) { meldung = km + ": Konto-Schutz aktiv - heute keine Einstiege"; return false; }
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


//+------------------------------------------------------------------+ Filter NEU (r895-r903)
// Eroeffnung der M1-Kerze genau um hhmm NY am heutigen NY-Tag (0 = nicht da)
double FI_OpenNY(datetime server, int hhmm)
{
   datetime start = TagStartServer(server); int mm = HHMM(hhmm), t = NYTag(server);
   MqlRates r[]; int n = CopyRates(_Symbol, PERIOD_M1, start + mm * 60 - 60, start + mm * 60 + 60, r);
   for(int i = 0; i < n; i++) { datetime b = NY(r[i].time); if((int)((long)b / 86400) == t && MinTag(b) == mm) return r[i].open; }
   return 0;
}
// EFF (art 0: |Koerper| / Tick-Volumen) bzw. Pfad-Effizienz (art 2: |Koerper| / Summe der M1-Schritte) heute gegen Mittel der letzten InpOR_EffTage Handelstage
// 1 = leichte Eroeffnung, 0 = nicht, -1 = unbekannt
int FI_EffHeute(int heute, string &info, int art = 0)
{
   MqlRates r[]; datetime bis = TimeCurrent(); int n = CopyRates(_Symbol, PERIOD_M1, bis - 45 * 86400, bis, r);
   if(n <= 0) { info = "keine M1-Historie"; return -1; }
   double effs[]; int z = 0; double effHeute = -1, op = 0, cl = 0, vs = 0, weg = 0, clv = 0; int tg = -1, k = 0;
   for(int i = 0; i <= n; i++)
   {
      int t = -2, m = -1;
      if(i < n) { datetime b = NY(r[i].time); t = (int)((long)b / 86400); m = MinTag(b); }
      if(t != tg)
      {
         double nenner = art == 2 ? weg : vs;
         if(tg >= 0 && k >= 4 && nenner > 0)
         {
            double e = MathAbs(cl - op) / nenner;
            if(tg == heute) effHeute = e; else { ArrayResize(effs, z + 1); effs[z] = e; z++; }
         }
         tg = t; k = 0; vs = 0; op = 0; cl = 0; weg = 0; clv = 0;
      }
      if(i < n && m >= 570 && m <= 574)
      {
         if(k == 0) { op = r[i].open; weg += MathAbs(r[i].close - r[i].open); } else weg += MathAbs(r[i].close - clv);
         cl = r[i].close; clv = r[i].close; vs += (double)r[i].tick_volume; k++;
      }
   }
   if(effHeute < 0) { info = "EFF heute nicht berechenbar"; return -1; }
   int nb = MathMin(z, InpOR_EffTage);
   if(nb < 15) { info = StringFormat("nur %d Vergleichstage", nb); return -1; }
   double s = 0; for(int j = z - nb; j < z; j++) s += effs[j];
   double rel = effHeute / (s / nb);
   info = StringFormat("%s %.4f / Mittel %d Tage = %.2f", art == 2 ? "Pfad-Eff." : "EFF", effHeute, nb, rel);
   return rel > 1.0 ? 1 : 0;
}
// adaptiver Zustand aus der eigenen Konto-Historie: letzte InpFI_N GESCHLOSSENE Positionen (Magic + Kommentar-Anfang, Kennung " J"/" N")
// R = Ergebnis / Anfangsrisiko (Einstieg bis Stop). 1 = aktiv, 0 = nicht aktiv, -1 = zu wenig Historie
int FI_Adaptiv(ulong magic, string prefix, string &info)
{
   if(!HistorySelect(0, TimeCurrent() + 60)) { info = "Historie nicht lesbar"; return -1; }
   int nd = HistoryDealsTotal(), anz = 0;
   long pid[]; int fl[]; double risiko[], erg[]; bool zu[];
   ArrayResize(pid, InpFI_N); ArrayResize(fl, InpFI_N); ArrayResize(risiko, InpFI_N); ArrayResize(erg, InpFI_N); ArrayResize(zu, InpFI_N);
   for(int i = nd - 1; i >= 0 && anz < InpFI_N; i--)                      // Einstiege von neu nach alt
   {
      ulong dk = HistoryDealGetTicket(i); if(dk == 0) continue;
      if(HistoryDealGetString(dk, DEAL_SYMBOL) != _Symbol || (ulong)HistoryDealGetInteger(dk, DEAL_MAGIC) != magic) continue;
      if(HistoryDealGetInteger(dk, DEAL_ENTRY) != DEAL_ENTRY_IN) continue;
      string km = HistoryDealGetString(dk, DEAL_COMMENT);
      if(StringFind(km, prefix) != 0) continue;
      int f = StringFind(km, prefix + " J") == 0 ? 1 : (StringFind(km, prefix + " N") == 0 ? 0 : -1);
      if(f < 0) continue;                                                  // ohne Kennung (alter Bot) -> zaehlt nicht
      double pe = HistoryDealGetDouble(dk, DEAL_PRICE), vol = HistoryDealGetDouble(dk, DEAL_VOLUME), sl = 0, verl = 0;
      ulong ord = (ulong)HistoryDealGetInteger(dk, DEAL_ORDER);
      if(HistoryOrderSelect(ord)) sl = HistoryOrderGetDouble(ord, ORDER_SL);
      bool kauf = HistoryDealGetInteger(dk, DEAL_TYPE) == DEAL_TYPE_BUY;
      if(sl <= 0 || !OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, vol, pe, sl, verl) || MathAbs(verl) <= 0) continue;
      pid[anz] = HistoryDealGetInteger(dk, DEAL_POSITION_ID); fl[anz] = f; risiko[anz] = MathAbs(verl);
      erg[anz] = HistoryDealGetDouble(dk, DEAL_COMMISSION); zu[anz] = false; anz++;
   }
   for(int i = 0; i < nd; i++)                                             // Ausstiege den Positionen zuordnen
   {
      ulong dk = HistoryDealGetTicket(i); if(dk == 0) continue;
      if((ulong)HistoryDealGetInteger(dk, DEAL_MAGIC) != magic) continue;
      long en = HistoryDealGetInteger(dk, DEAL_ENTRY);
      if(en != DEAL_ENTRY_OUT && en != DEAL_ENTRY_OUT_BY && en != DEAL_ENTRY_INOUT) continue;
      long p = HistoryDealGetInteger(dk, DEAL_POSITION_ID);
      for(int j = 0; j < anz; j++) if(pid[j] == p)
      { erg[j] += HistoryDealGetDouble(dk, DEAL_PROFIT) + HistoryDealGetDouble(dk, DEAL_SWAP) + HistoryDealGetDouble(dk, DEAL_COMMISSION); zu[j] = true; break; }
   }
   double sJ = 0, sN = 0; int nJ = 0, nN = 0;
   for(int j = 0; j < anz; j++)
   {
      if(!zu[j]) continue;                                                 // noch offen
      double R = erg[j] / risiko[j];
      if(fl[j] == 1) { sJ += R; nJ++; } else { sN += R; nN++; }
   }
   if(nJ + nN < InpFI_N) { info = StringFormat("Historie %d/%d Trades -> Startzustand", nJ + nN, InpFI_N); return -1; }
   if(nJ == 0 || nN == 0) { info = "nur eine Gruppe in der Historie"; return 0; }
   info = StringFormat("letzte %d: bestaetigt %+.2f R / nicht %+.2f R", nJ + nN, sJ / nJ, sN / nN);
   return sJ / nJ - sN / nN > 0 ? 1 : 0;
}
double FI_Faktor(int aktiv, bool best, double ja, double nein)
{
   if(InpFI_Modus == 0) return 1.0;
   bool an = InpFI_Modus == 1 || aktiv == 1 || (aktiv == -1 && InpFI_Start);
   return an ? (best ? ja : nein) : 1.0;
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
               string kmA = "Kern A"; gFaktor = 1.0;
               if(InpFI_Modus > 0)                                                   // Filter NEU: Vor-Eroeffnung 09:00 -> 09:30 in Signalrichtung?
               {
                  double o9 = FI_OpenNY(k.time, InpA_VorVon); bool best = o9 > 0 && (rO - o9) * d > 0;
                  string inf = "fest"; int ak = InpFI_Modus == 2 ? FI_Adaptiv(InpMagic, "Kern A", inf) : 1;
                  gFaktor = FI_Faktor(ak, best, InpA_GewJa, InpA_GewNein); kmA = best ? "Kern A J" : "Kern A N";
                  FI_meldungA = StringFormat("Filter Kern A %s: 09:00 %s -> 09:30 %s %s -> Gewicht %.2f (%s)", TimeToString(ny, TIME_DATE),
                                             o9 > 0 ? DoubleToString(o9, _Digits) : "fehlt", DoubleToString(rO, _Digits), best ? "bestaetigt" : "nicht bestaetigt", gFaktor, inf);
                  Print(FI_meldungA);
               }
               Einstieg(d, InpA_Lots, sl, tp, kmA); gFaktor = 1.0;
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

// Filter NEU Kern B (r925): Einstieg ab 09:35 -> Gewicht nach Pfad-Effizienz 09:30-09:34; setzt gFaktor, gibt Kommentar zurueck ("Kern B J/N long|short")
string FI_BKommentar(int d, int m)
{
   gFaktor = 1.0; string richt = d > 0 ? "long" : "short";
   if(InpFI_Modus == 0 || !InpB_PfadAn || m < 575) return "Kern B " + richt;
   string inf1 = "", inf2 = "fest"; int e = FI_EffHeute(NYTag(TimeCurrent()), inf1, 2);
   if(e < 0) { FI_meldungB = "Filter Kern B: " + inf1 + " -> Gewicht 1,00"; Print(FI_meldungB); return "Kern B " + richt; }
   int ak = InpFI_Modus == 2 ? FI_Adaptiv(InpMagic, "Kern B", inf2) : 1;
   gFaktor = FI_Faktor(ak, e == 1, InpB_GewJa, InpB_GewNein);
   FI_meldungB = StringFormat("Filter Kern B %s: %s -> %s -> Gewicht %.2f (%s)", richt, inf1, e == 1 ? "leichte Eroeffnung" : "schwere Eroeffnung", gFaktor, inf2);
   Print(FI_meldungB);
   return StringFormat("Kern B %s %s", e == 1 ? "J" : "N", richt);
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
      double e = vH + tick; beruehrtH = true; string kmB = FI_BKommentar(1, m);
      Einstieg(1, InpB_Lots, Runde(e - RB), Runde(e + InpB_Ziel * RB), kmB); gFaktor = 1.0;
   }
   if(!beruehrtL && bid <= vL - tick && Frei(-1))
   {
      double e = vL - tick; beruehrtL = true; string kmB = FI_BKommentar(-1, m);
      Einstieg(-1, InpB_Lots, Runde(e + RB), Runde(e - InpB_Ziel * RB), kmB); gFaktor = 1.0;
   }
}

//+------------------------------------------------------------------+ Rueckkauf 9 Regeln (aus NAS100_Rueckkauf_9_EA 1.10)
CTrade tradeR9;
int    r9Entschieden = -1;
string r9Meldung = "wartet auf 15:58 NY", r9Werte = "";
bool   R9_NETTING = false;
string R9_NAMEN[9] = {"D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"};
int    R9_TagNr(datetime ny) { return (int)((long)ny / 86400); }
datetime R9_NYzuServer(datetime ny)
{
   datetime u = ny + 5 * 3600; if(USSommer(u - 3600)) u = ny + 4 * 3600;
   return u + ServerOffset(u + 2 * 3600) * 3600;
}
//+------------------------------------------------------------------+ Kassa-Tage aus M30 (Vortage) + heute aus M1
int R9_KassaTage(int kalTage, double &H[], double &L[], double &C[], int &T[])
{
   ArrayResize(H, 0); ArrayResize(L, 0); ArrayResize(C, 0); ArrayResize(T, 0);
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M30, TimeCurrent() - (datetime)kalTage * 86400, TimeCurrent(), r);
   if(n <= 0) return 0;
   int heute = R9_TagNr(NY(TimeCurrent())), tAlt = -1; double h = 0, l = 0, c = 0; bool hat = false;
   for(int i = 0; i <= n; i++)
   {
      int tg = -2, mi = 0; datetime ny = 0;
      if(i < n) { ny = NY(r[i].time); tg = R9_TagNr(ny); mi = MinTag(ny); }
      if(i == n || tg != tAlt)
      {
         if(hat && tAlt >= 0 && tAlt != heute)
         { int k = ArraySize(C); ArrayResize(H, k + 1); ArrayResize(L, k + 1); ArrayResize(C, k + 1); ArrayResize(T, k + 1); H[k] = h; L[k] = l; C[k] = c; T[k] = tAlt; }
         if(i == n) break;
         tAlt = tg; hat = false;
      }
      int ende = FruehSchlussTag(ny) ? 13 * 60 : 16 * 60;
      if(mi >= 570 && mi + 30 <= ende)
      {
         if(!hat) { h = r[i].high; l = r[i].low; hat = true; } else { h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); }
         c = r[i].close;
      }
   }
   return ArraySize(C);
}
bool R9_HeuteKassa(double &h, double &l, double &c, int &anzahl)
{
   datetime nyJ = NY(TimeCurrent()); datetime nyStart = (datetime)(R9_TagNr(nyJ) * 86400 + 570 * 60);
   MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(_Symbol, PERIOD_M1, R9_NYzuServer(nyStart), TimeCurrent(), r);
   if(n <= 0) return false;
   h = -DBL_MAX; l = DBL_MAX; anzahl = 0;
   for(int i = 0; i < n; i++)
   {
      datetime ny = NY(r[i].time);
      if(R9_TagNr(ny) != R9_TagNr(nyJ) || MinTag(ny) < 570) continue;
      h = MathMax(h, r[i].high); l = MathMin(l, r[i].low); anzahl++;
   }
   c = SymbolInfoDouble(_Symbol, SYMBOL_BID); h = MathMax(h, c); l = MathMin(l, c);
   return anzahl > 0;
}
//+------------------------------------------------------------------+ Indikatoren (wie pandas im Backtest)
void R9_RSIReihe(const double &x[], int n, int per, double &out[])    // ewm(alpha=1/per, adjust=False)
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
double R9_SMA(const double &x[], int n, int per) { if(n < per) return EMPTY_VALUE; double s = 0; for(int i = n - per; i < n; i++) s += x[i]; return s / per; }
double R9_STD(const double &x[], int n, int per)                       // Stichproben-Std (ddof 1) wie pandas
{
   if(n < per) return EMPTY_VALUE; double m = R9_SMA(x, n, per), s = 0;
   for(int i = n - per; i < n; i++) s += (x[i] - m) * (x[i] - m);
   return MathSqrt(s / (per - 1));
}
//+------------------------------------------------------------------+ Positionen / Groesse
string R9_GVV(int k) { return "R9_" + _Symbol + "_" + (string)(InpR9_Magic + k) + "_vol"; }
double R9_VolGV(int k) { return GlobalVariableCheck(R9_GVV(k)) ? GlobalVariableGet(R9_GVV(k)) : 0.0; }
ulong R9_Pos(int k)
{
   if(R9_NETTING) return R9_VolGV(k) > 0 ? 1 : 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong t = PositionGetTicket(i);
      if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpR9_Magic + k) return t;
   }
   return 0;
}
int    R9_Offene() { int s = 0; for(int k = 0; k < 9; k++) if(R9_Pos(k) != 0) s++; return s; }
string R9_GV(int k) { return "R9_" + _Symbol + "_" + (string)(InpR9_Magic + k) + "_einTag"; }
int R9_EinTag(int k, ulong t)
{
   if(GlobalVariableCheck(R9_GV(k))) return (int)GlobalVariableGet(R9_GV(k));
   if(PositionSelectByTicket(t)) return R9_TagNr(NY((datetime)PositionGetInteger(POSITION_TIME)));
   return R9_TagNr(NY(TimeCurrent()));
}
// Nennwert von 1 Lot in Kontowaehrung: aus Tick-Wert/Tick-Groesse; Gegenprobe mit der Kontraktgroesse, wenn das Symbol in
// Kontowaehrung abrechnet - der GROESSERE Nennwert gewinnt (= weniger Lots, sicherer).
double R9_NennwertJeLot(double preis)
{
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   double n1 = (tv > 0 && ts > 0) ? preis * tv / ts : 0;
   double n2 = (cs > 0 && SymbolInfoString(_Symbol, SYMBOL_CURRENCY_PROFIT) == AccountInfoString(ACCOUNT_CURRENCY)) ? preis * cs : 0;
   return MathMax(n1, n2);
}
double R9_Lots(double preis)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(InpR9_FesteLots > 0) return MathMax(mn, MathMin(mx, MathFloor(InpR9_FesteLots / step) * step));
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tv <= 0 || ts <= 0 || preis <= 0) return 0;
   double basis = InpR9_Basis > 0 ? InpR9_Basis : AccountInfoDouble(ACCOUNT_BALANCE);
   double nennLot = R9_NennwertJeLot(preis);
   if(nennLot <= 0) return 0;
   double lots = MathFloor((InpR9_Anteil / 100.0 * basis / nennLot) / step) * step;
   if(InpR9_MaxLots > 0) lots = MathMin(lots, MathFloor(InpR9_MaxLots / step) * step);
   return lots < mn ? 0 : MathMin(lots, mx);
}
bool R9_Kaufen(int k, string info, int heute)
{
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(SchutzAktiv()) { r9Meldung = R9_NAMEN[k] + ": Konto-Schutz aktiv - kein Kauf"; return true; }
   if(ask - bid > InpR9_MaxSpread) { r9Meldung = R9_NAMEN[k] + ": Spread zu gross, warte"; return false; }
   if(InpR9_MaxGesamt > 0 && (R9_Offene() + 1) * InpR9_Anteil > InpR9_MaxGesamt + 1e-9) { r9Meldung = R9_NAMEN[k] + ": Gesamtgrenze erreicht - ausgelassen"; Print(r9Meldung); return true; }
   double lots = R9_Lots(ask);
   if(lots <= 0) { r9Meldung = R9_NAMEN[k] + ": Lots unter Mindestgroesse"; return true; }
   double sl = (!R9_NETTING && InpR9_NotStop > 0) ? NormalizeDouble(ask * (1 - InpR9_NotStop / 100.0), _Digits) : 0;   // Netting: Stop wuerde die ganze Position treffen -> aus
   tradeR9.SetExpertMagicNumber(InpR9_Magic + k);
   if(tradeR9.Buy(lots, _Symbol, 0, sl, 0, R9_NAMEN[k] + " " + info))
   {
      GlobalVariableSet(R9_GV(k), heute);
      if(R9_NETTING) GlobalVariableSet(R9_GVV(k), lots);
      r9Meldung = R9_NAMEN[k] + " gekauft " + DoubleToString(lots, 2); Print(r9Meldung, " | ", info); return true;
   }
   r9Meldung = R9_NAMEN[k] + ": Kauf fehlgeschlagen " + (string)tradeR9.ResultRetcode(); Print(r9Meldung); return false;
}
void R9_Schliessen(int k, ulong t, string grund)
{
   tradeR9.SetExpertMagicNumber(InpR9_Magic + k);
   if(R9_NETTING)
   {
      double v = R9_VolGV(k), offen = 0;
      if(PositionSelect(_Symbol) && PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) offen = PositionGetDouble(POSITION_VOLUME);
      v = MathMin(v, offen);                                            // nie mehr verkaufen als long offen ist (kein Umdrehen auf short)
      if(v <= 0) { GlobalVariableDel(R9_GVV(k)); GlobalVariableDel(R9_GV(k)); r9Meldung = R9_NAMEN[k] + ": nichts mehr offen -> als flach gebucht"; Print(r9Meldung); return; }
      if(tradeR9.Sell(v, _Symbol, 0, 0, 0, R9_NAMEN[k] + " raus"))
      { GlobalVariableDel(R9_GVV(k)); GlobalVariableDel(R9_GV(k)); r9Meldung = R9_NAMEN[k] + " raus: " + grund + " (" + DoubleToString(v, 2) + " Lots)"; Print(r9Meldung); }
      else { r9Meldung = R9_NAMEN[k] + ": Schliessen fehlgeschlagen " + (string)tradeR9.ResultRetcode(); Print(r9Meldung); }
      return;
   }
   if(tradeR9.PositionClose(t, InpSlippage)) { GlobalVariableDel(R9_GV(k)); r9Meldung = R9_NAMEN[k] + " raus: " + grund; Print(r9Meldung); }
   else { r9Meldung = R9_NAMEN[k] + ": Schliessen fehlgeschlagen " + (string)tradeR9.ResultRetcode(); Print(r9Meldung); }
}
// Netting: ist das Symbol flach (Hand-Schliessung, Stop-out), gelten alle Regeln als flach
void R9_SyncNetting()
{
   if(!R9_NETTING || PositionSelect(_Symbol)) return;
   for(int k = 0; k < 9; k++) if(R9_VolGV(k) > 0) { GlobalVariableDel(R9_GVV(k)); GlobalVariableDel(R9_GV(k)); Print(R9_NAMEN[k], ": Symbol flach -> Regel als flach gebucht"); }
}
//+------------------------------------------------------------------+ Entscheidung
void R9_Entscheiden()
{
   R9_SyncNetting();
   datetime nyJ = NY(TimeCurrent()); int heute = R9_TagNr(nyJ);
   double h0, l0, c0; int anz;
   if(!R9_HeuteKassa(h0, l0, c0, anz)) { r9Meldung = "keine Kassa-Daten heute"; r9Entschieden = heute; return; }
   int soll = (FruehSchlussTag(nyJ) ? HHMM(InpR9_EntscheidFr) : HHMM(InpR9_Entscheid)) - 570;
   if(anz < 0.6 * soll || h0 <= l0) { r9Meldung = "zu wenig Kassa-Kerzen heute - keine Entscheidung"; r9Entschieden = heute; return; }
   double H[], L[], C[]; int T[];
   int n = R9_KassaTage(520, H, L, C, T);
   if(n < 205) { r9Meldung = "zu wenig Tagesverlauf (" + (string)n + " Kassa-Tage, noetig 205) - M30-Verlauf laden"; return; }
   int N = n + 1; ArrayResize(H, N); ArrayResize(L, N); ArrayResize(C, N); H[n] = h0; L[n] = l0; C[n] = c0;   // heute anhaengen
   double r2[], r21[]; R9_RSIReihe(C, N, 2, r2); R9_RSIReihe(C, N, 21, r21);
   double ibs = (c0 - l0) / (h0 - l0), cV = C[n - 1], hV = H[n - 1], lV = L[n - 1];
   double sma200 = R9_SMA(C, N, 200), sma5 = R9_SMA(C, N, 5), sma20 = R9_SMA(C, N, 20), sd20 = R9_STD(C, N, 20);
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
   bool an[9]; an[0] = InpR9_D01; an[1] = InpR9_D06; an[2] = InpR9_D12; an[3] = InpR9_D14; an[4] = InpR9_D18; an[5] = InpR9_D28; an[6] = InpR9_D32; an[7] = InpR9_D35; an[8] = InpR9_D118;
   bool fertig = true;
   for(int k = 0; k < 9; k++)
   {
      if(!an[k]) continue;
      ulong t = R9_Pos(k);
      if(t != 0)
      {
         bool zeit = false;
         if(k == 0) { int seit = 0; int e = R9_EinTag(k, t); for(int i = 0; i < n; i++) if(T[i] > e) seit++; if(heute > e) seit++; zeit = seit >= 5; }
         if(raus[k] || zeit)
         {
            if(rein[k]) { GlobalVariableSet(R9_GV(k), heute); r9Meldung = R9_NAMEN[k] + ": Ausstieg und Einstieg zugleich -> Position bleibt"; }   // = Backtest (raus und sofort wieder rein)
            else R9_Schliessen(k, t, zeit ? "5 Tage" : "Ausstiegsregel");
         }
      }
      else if(rein[k]) fertig = R9_Kaufen(k, StringFormat("IBS %.2f RSI2 %.0f", ibs, rsi2), heute) && fertig;
   }
   if(fertig) r9Entschieden = heute;
   r9Werte = StringFormat("%s NY | IBS %.2f | RSI2 %.1f (Vortag %.1f) | RSI21 %.1f | %%R2 %.0f | Z20 %.2f | SMA200 %s | offen %d/9",
                           TimeToString(nyJ, TIME_DATE | TIME_MINUTES), ibs, rsi2, rsi2v, rsi21, wr, zz, c0 > sma200 ? "darueber" : "darunter", R9_Offene());
}
void R9_Timer()
{
   if(!InpR9_An) return;
   R9_SyncNetting();
   datetime nyJ = NY(TimeCurrent()); int heute = R9_TagNr(nyJ), mi = MinTag(nyJ);
   if(!Werktag(nyJ) || r9Entschieden == heute) return;
   int zeit = FruehSchlussTag(nyJ) ? HHMM(InpR9_EntscheidFr) : HHMM(InpR9_Entscheid);
   if(mi >= zeit && mi <= zeit + 1) R9_Entscheiden();
}
string R9_Status()
{
   if(!InpR9_An) return "Rueckkauf-Teil aus";
   string pos = ""; for(int k = 0; k < 9; k++) pos += R9_NAMEN[k] + (R9_Pos(k) != 0 ? "* " : " ");
   return "Rueckkauf 9 (je " + DoubleToString(InpR9_Anteil, 0) + " %, offen mit *): " + pos + "\n" + r9Werte + "\n" + r9Meldung;
}
void R9_Init()
{
   tradeR9.SetDeviationInPoints(InpSlippage); tradeR9.SetTypeFillingBySymbol(_Symbol);
   R9_NETTING = (ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   double px = SymbolInfoDouble(_Symbol, SYMBOL_BID), basis = InpR9_Basis > 0 ? InpR9_Basis : AccountInfoDouble(ACCOUNT_BALANCE);
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE), cs = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_CONTRACT_SIZE);
   PrintFormat("Rueckkauf 9: Konto %s | %s | Kurs %.2f, Kontraktgroesse %.4f, Tick %.5f = %.5f %s | 1 Lot = %.0f %s Nennwert (Tick-Rechnung %.0f, Kontrakt %.0f) | %.0f %% von %.0f -> %.2f Lots je Regel (Obergrenze %s)",
               R9_NETTING ? "NETTING (V2 und Rueckkauf wuerden sich verrechnen - Hedging-Konto benutzen!)" : "Hedging",
               _Symbol, px, cs, ts, tv, AccountInfoString(ACCOUNT_CURRENCY), R9_NennwertJeLot(px), AccountInfoString(ACCOUNT_CURRENCY),
               (tv > 0 && ts > 0) ? px * tv / ts : 0, px * cs, InpR9_Anteil, basis, px > 0 ? R9_Lots(px) : 0, InpR9_MaxLots > 0 ? DoubleToString(InpR9_MaxLots, 2) : "aus");
}

//+------------------------------------------------------------------+ Gemeinsam fuer V3 und FVG
double LotsJe100K(double usd100K)                     // "$ je Punkt je 100.000 Startkapital" -> Lots (0 = unter Mindest-Lot)
{
   double tv = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE), ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double st = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(tv <= 0 || ts <= 0) return 0;
   if(st <= 0) st = 0.01;
   double v = MathFloor(usd100K * StartKap() / 100000.0 / (tv / ts) / st + 1e-9) * st;
   return v < mn ? 0 : MathMin(mx, v);
}
bool HandelsEnde(datetime ny)                          // Feiertag-Fruehschluss oder Ende der Broker-Handelszeit (wie beim Kern-Teil)
{
   return (FruehSchlussTag(ny) && MinTag(ny) >= HHMM(InpFruehSchluss)) || MinutenBisSchluss() <= InpVorSchluss;
}

//+------------------------------------------------------------------+ Teil 2: V3 Rauschband (aus Nasdaq_V3_Rauschband_EA 1.00)
#define V3_NK 13                                       // Pruefzeiten je Tag (390/30 = 13, genutzt 12)
#define V3_NH 60                                       // Tage im Speicher
CTrade   tradeV3;
double   V3_hist[V3_NH][V3_NK]; bool V3_histOk[V3_NH][V3_NK]; int V3_nHist = 0;
double   V3_heute[V3_NK]; bool V3_heuteOk[V3_NK];
int      V3_tag = -1; bool V3_gueltig = false, V3_rth = false;
double   V3_open = 0, V3_vc = 0, V3_letzter = 0, V3_schluss = 0; bool V3_vcOk = false, V3_letzterOk = false;
double   V3_cpv = 0, V3_cv = 0;
datetime V3_letzteBar = 0, V3_akt = 0;
string   V3_meldung = "V3: wartet auf 10:00 NY";

bool V3_Feiertag(datetime ny)                          // wie skipHol im 3in1-Skript (r585 feiertag)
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
int V3_Position()                                      // +1 long, -1 short, 0 flat
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !PositionSelectByTicket(tk)) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpV3_Magic) continue;
      return PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
   }
   return 0;
}
void V3_Schliessen(string grund)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong tk = PositionGetTicket(i);
      if(tk == 0 || !PositionSelectByTicket(tk)) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol || (ulong)PositionGetInteger(POSITION_MAGIC) != InpV3_Magic) continue;
      if(tradeV3.PositionClose(tk)) { V3_meldung = "V3: raus (" + grund + ")"; Print(V3_meldung); }
   }
}
void V3_Oeffnen(int d, string grund)
{
   if(SchutzAktiv()) { V3_meldung = "V3: Konto-Schutz aktiv - kein Einstieg"; return; }
   double v = LotsJe100K(InpV3_USD100K);
   if(v <= 0) { V3_meldung = "V3: Lots unter Mindestgroesse"; Print(V3_meldung); return; }
   double px = d == 1 ? SymbolInfoDouble(_Symbol, SYMBOL_ASK) : SymbolInfoDouble(_Symbol, SYMBOL_BID), sl = 0;
   if(InpV3_NotStop > 0) sl = Runde(px * (1 - d * InpV3_NotStop / 100.0));
   bool ok = d == 1 ? tradeV3.Buy(v, _Symbol, 0, sl, 0, "V3 long") : tradeV3.Sell(v, _Symbol, 0, sl, 0, "V3 short");
   V3_meldung = StringFormat("V3 %s (%s) %.2f Lot %s", d == 1 ? "KAUF" : "VERKAUF", grund, v, ok ? "ok" : "FEHLER " + tradeV3.ResultRetcodeDescription());
   Print(V3_meldung);
}
void V3_TagAbschliessen()
{
   if(!V3_rth || !V3_gueltig) return;
   if(V3_nHist == V3_NH) { for(int i = 0; i < V3_NH - 1; i++) for(int k = 0; k < V3_NK; k++) { V3_hist[i][k] = V3_hist[i + 1][k]; V3_histOk[i][k] = V3_histOk[i + 1][k]; } V3_nHist--; }
   for(int k = 0; k < V3_NK; k++) { V3_hist[V3_nHist][k] = V3_heute[k]; V3_histOk[V3_nHist][k] = V3_heuteOk[k]; }
   V3_nHist++;
   V3_letzter = V3_schluss; V3_letzterOk = true;                // Vortagesschluss nur aus gueltigen Tagen (wie Python)
}
double V3_Sigma(int k)
{
   double s = 0; int n = 0;
   for(int i = MathMax(0, V3_nHist - InpV3_Tage); i < V3_nHist; i++) if(V3_histOk[i][k]) { s += V3_hist[i][k]; n++; }
   return n >= 5 ? s / n : -1;
}
void V3_Kerze(const MqlRates &r, bool live)
{
   datetime ny = NY(r.time); int t = (int)((long)ny / 86400), mi = MinTag(ny);
   if(t != V3_tag)
   {
      V3_TagAbschliessen();
      V3_tag = t; V3_rth = false; V3_gueltig = false; V3_cpv = 0; V3_cv = 0;
      for(int k = 0; k < V3_NK; k++) { V3_heute[k] = 0; V3_heuteOk[k] = false; }
   }
   if(mi < 570 || mi >= 960) return;
   if(!V3_rth)
   {
      V3_rth = true; V3_gueltig = (mi == 570); V3_open = r.open;
      if(V3_gueltig) { V3_vc = V3_letzter; V3_vcOk = V3_letzterOk; }
   }
   if(!V3_gueltig) return;
   V3_schluss = r.close;
   double hlc3 = (r.high + r.low + r.close) / 3.0, v = r.tick_volume > 0 ? (double)r.tick_volume : 1.0;
   V3_cpv += hlc3 * v; V3_cv += v;
   int me = mi + 1;                                             // Kerzenende
   if(me < 570 + InpV3_Takt || me >= 960 || (me - 570) % InpV3_Takt != 0) return;
   int k = (me - 570) / InpV3_Takt - 1; if(k < 0 || k >= V3_NK) return;
   double sig = V3_Sigma(k);
   V3_heute[k] = MathAbs(r.close / V3_open - 1.0); V3_heuteOk[k] = true;
   if(!live) return;
   MqlDateTime d; TimeToStruct(ny, d);
   bool aktiv = d.day_of_week >= 1 && d.day_of_week <= 5 && !(InpV3_Feiertage && V3_Feiertag(ny));
   if(!aktiv || sig < 0 || !V3_vcOk) return;
   double up = MathMax(V3_open, V3_vc) * (1 + InpV3_Mult * sig), lo = MathMin(V3_open, V3_vc) * (1 - InpV3_Mult * sig), vw = V3_cv > 0 ? V3_cpv / V3_cv : 0;
   double stopL = (InpV3_VWAP && vw > 0) ? MathMax(up, vw) : up, stopS = (InpV3_VWAP && vw > 0) ? MathMin(lo, vw) : lo;
   bool goL = r.close > up, goS = r.close < lo; int pos = V3_Position();
   V3_meldung = StringFormat("V3 %02d:%02d NY | Schluss %.2f | Band %.2f / %.2f | VWAP %.2f | Pos %d", me / 60, me % 60, r.close, lo, up, vw, pos);
   if(pos == 1 && r.close < stopL) { V3_Schliessen("unter Band/VWAP"); if(goS) V3_Oeffnen(-1, "Umkehr"); }
   else if(pos == -1 && r.close > stopS) { V3_Schliessen("ueber Band/VWAP"); if(goL) V3_Oeffnen(1, "Umkehr"); }
   else if(pos == 0) { if(goL) V3_Oeffnen(1, "ueber Band"); else if(goS) V3_Oeffnen(-1, "unter Band"); }
}
void V3_Init()
{
   tradeV3.SetExpertMagicNumber(InpV3_Magic); tradeV3.SetDeviationInPoints(InpSlippage); tradeV3.SetTypeFillingBySymbol(_Symbol);
   if(!InpV3_An) return;
   MqlRates r[]; ArraySetAsSeries(r, false);
   datetime bis = iTime(_Symbol, PERIOD_M1, 1); int n = CopyRates(_Symbol, PERIOD_M1, bis - InpHistTage * 86400, bis, r);
   datetime jetzt0 = iTime(_Symbol, PERIOD_M1, 0); V3_letzteBar = bis;
   for(int i = 0; i < n; i++) if(r[i].time < jetzt0) { V3_Kerze(r[i], false); V3_letzteBar = r[i].time; }   // nur fertige Kerzen
   PrintFormat("V3: Historie %d M1-Kerzen, %d Tage im Rauschband-Speicher | %.2f Lots (%.1f $/Pkt)", n, V3_nHist, LotsJe100K(InpV3_USD100K), InpV3_USD100K * StartKap() / 100000.0);
}
void V3_Tick()
{
   if(!InpV3_An) return;
   datetime t0 = iTime(_Symbol, PERIOD_M1, 0);
   if(t0 != 0 && t0 != V3_akt)
   {
      V3_akt = t0;
      MqlRates r[]; ArraySetAsSeries(r, false);
      // nur FERTIGE Kerzen (r.time < t0): CopyRates lieferte im MT5-Test die laufende Kerze mit -> jede Kerze wurde beim 1. Tick ausgewertet
      int n = CopyRates(_Symbol, PERIOD_M1, V3_letzteBar + 60, t0 - 60, r);        // alle abgeschlossenen Kerzen seit der letzten
      for(int i = 0; i < n; i++) if(r[i].time > V3_letzteBar && r[i].time < t0) { V3_Kerze(r[i], (t0 - r[i].time) <= 120); V3_letzteBar = r[i].time; }   // alte Rueckstaende nie handeln
      if(n <= 0) V3_letzteBar = t0 - 60;
   }
   datetime ny = NY(TimeCurrent()); int mi = MinTag(ny);
   if((mi >= 960 || mi < 570 || HandelsEnde(ny)) && V3_Position() != 0) V3_Schliessen("16:00 NY / Handelsende");
}
string V3_Status() { return InpV3_An ? StringFormat("%s | %.2f Lot | Speicher %d Tage", V3_meldung, LotsJe100K(InpV3_USD100K), V3_nHist) : "V3 aus"; }

//+------------------------------------------------------------------+ Teil 3: FVG 10 Min, Ziel MSNR-4h (aus Nasdaq_FVG10_MSNR4h_EA 1.00)
#define FV_NMAX 400
CTrade tradeFV;
double FV_lv[FV_NMAX]; int FV_ro[FV_NMAX]; bool FV_fr[FV_NMAX]; bool FV_fl[FV_NMAX]; int FV_geb[FV_NMAX]; int FV_nl = 0;
long   FV_k4 = LONG_MIN; double FV_o4 = 0, FV_h4 = 0, FV_l4 = 0, FV_c4 = 0; bool FV_p4ok = false; double FV_po4 = 0, FV_pc4 = 0; int FV_b4 = 0;
long   FV_k10 = LONG_MIN; double FV_o10 = 0, FV_h10 = 0, FV_l10 = 0, FV_c10 = 0; int FV_mi10 = 0, FV_wt10 = 0;
double FV_H10[3], FV_L10[3]; int FV_n10 = 0; double FV_atr = 0, FV_pcl = 0; bool FV_atrOk = false;
double FV_sup = EMPTY_VALUE, FV_res = EMPTY_VALUE;                 // MSNR an der letzten M1-Kerze
struct FV_Setup { ulong ticket; int rest; };
FV_Setup FV_offen[];
int    FV_tag = -1, FV_nTag = 0, FV_ex = 955; bool FV_posVorher = false;
datetime FV_letzteBar = 0, FV_akt = 0; string FV_meldung = "FVG: wartet";

long FloorDiv(long a, long b) { long q = a / b; if((a % b != 0) && ((a < 0) != (b < 0))) q--; return q; }
void FV_Vier()                                                     // 4h-Kerze fertig: erst Flips mit ihrem Schluss, dann neues Level aus (vorige, diese)
{
   FV_b4++; int w = 0;
   for(int q = 0; q < FV_nl; q++)
   {
      if(FV_b4 - FV_geb[q] > InpFV_MSNRAlter) continue;
      if(FV_ro[q] == -1 && FV_c4 > FV_lv[q]) { FV_ro[q] = 1; FV_fr[q] = true; FV_fl[q] = true; }
      else if(FV_ro[q] == 1 && FV_c4 < FV_lv[q]) { FV_ro[q] = -1; FV_fr[q] = true; FV_fl[q] = true; }
      FV_lv[w] = FV_lv[q]; FV_ro[w] = FV_ro[q]; FV_fr[w] = FV_fr[q]; FV_fl[w] = FV_fl[q]; FV_geb[w] = FV_geb[q]; w++;
   }
   FV_nl = w;
   if(FV_p4ok)
   {
      double neu = 0; int r_ = 0;
      if(FV_pc4 > FV_po4 && FV_c4 < FV_o4) { neu = FV_pc4; r_ = -1; }
      else if(FV_pc4 < FV_po4 && FV_c4 > FV_o4) { neu = FV_pc4; r_ = 1; }
      if(r_ != 0)
      {
         if(FV_nl == FV_NMAX) { for(int q = 0; q < FV_NMAX - 1; q++) { FV_lv[q] = FV_lv[q + 1]; FV_ro[q] = FV_ro[q + 1]; FV_fr[q] = FV_fr[q + 1]; FV_fl[q] = FV_fl[q + 1]; FV_geb[q] = FV_geb[q + 1]; } FV_nl--; }
         FV_lv[FV_nl] = neu; FV_ro[FV_nl] = r_; FV_fr[FV_nl] = true; FV_fl[FV_nl] = false; FV_geb[FV_nl] = FV_b4; FV_nl++;
      }
   }
   FV_po4 = FV_o4; FV_pc4 = FV_c4; FV_p4ok = true;
}
void FV_M1(const MqlRates &r)                                      // Docht-Beruehrungen, dann naechste frische Unterst./Widerst. zum Schluss
{
   double bs = EMPTY_VALUE, br = EMPTY_VALUE;
   for(int q = 0; q < FV_nl; q++)
   {
      if(!FV_fr[q]) continue;
      if(FV_ro[q] == -1 && r.high >= FV_lv[q]) FV_fr[q] = false;
      else if(FV_ro[q] == 1 && r.low <= FV_lv[q]) FV_fr[q] = false;
      if(FV_fr[q])
      {
         if(FV_ro[q] == 1 && FV_lv[q] <= r.close && (bs == EMPTY_VALUE || FV_lv[q] > bs)) bs = FV_lv[q];
         if(FV_ro[q] == -1 && FV_lv[q] >= r.close && (br == EMPTY_VALUE || FV_lv[q] < br)) br = FV_lv[q];
      }
   }
   FV_sup = bs; FV_res = br;
}
bool FV_HatPosition()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong tk = PositionGetTicket(i); if(tk == 0 || !PositionSelectByTicket(tk)) continue;
     if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpFV_Magic) return true; }
   return false;
}
void FV_AuftraegeLoeschen()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   { ulong tk = OrderGetTicket(i); if(tk == 0 || !OrderSelect(tk)) continue;
     if(OrderGetString(ORDER_SYMBOL) == _Symbol && (ulong)OrderGetInteger(ORDER_MAGIC) == InpFV_Magic) tradeFV.OrderDelete(tk); }
   ArrayResize(FV_offen, 0);
}
void FV_Schliessen(string grund)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong tk = PositionGetTicket(i); if(tk == 0 || !PositionSelectByTicket(tk)) continue;
     if(PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpFV_Magic && tradeFV.PositionClose(tk)) { FV_meldung = "FVG: raus (" + grund + ")"; Print(FV_meldung); } }
}
void FV_Platzieren(int d, double ent, double sl, double rr)
{
   if(SchutzAktiv()) { FV_meldung = "FVG: Konto-Schutz aktiv - kein Auftrag"; return; }
   ent = Runde(ent); sl = Runde(sl); double R = (ent - sl) * d;
   if(R < InpRMin || R > InpRMax) return;
   double v = LotsJe100K(InpFV_USD100K);
   if(v <= 0) { FV_meldung = "FVG: Lots unter Mindestgroesse"; Print(FV_meldung); return; }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID); bool ok;
   if((d == 1 && ask <= ent) || (d == -1 && bid >= ent))                                 // schon durch das Limit -> sofort wie im Test (Fuellung zur Eroeffnung)
   {
      double e = d == 1 ? ask : bid, R2 = (e - sl) * d; if(R2 <= 0) return;
      double tp = Runde(e + d * rr * R2);
      ok = d == 1 ? tradeFV.Buy(v, _Symbol, 0, sl, tp, "FVG10 long") : tradeFV.Sell(v, _Symbol, 0, sl, tp, "FVG10 short");
      FV_meldung = StringFormat("FVG %s sofort %.2f SL %.2f TP %.2f %s", d == 1 ? "KAUF" : "VERKAUF", e, sl, tp, ok ? "ok" : "FEHLER"); Print(FV_meldung); return;
   }
   double tp = Runde(ent + d * rr * R);
   ok = d == 1 ? tradeFV.BuyLimit(v, ent, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "FVG10 long") : tradeFV.SellLimit(v, ent, _Symbol, sl, tp, ORDER_TIME_GTC, 0, "FVG10 short");
   if(ok) { int n = ArraySize(FV_offen); ArrayResize(FV_offen, n + 1); FV_offen[n].ticket = tradeFV.ResultOrder(); FV_offen[n].rest = InpFV_Gueltig; }
   FV_meldung = StringFormat("FVG %s-Limit %.2f SL %.2f TP %.2f (%.1fR) %s", d == 1 ? "Kauf" : "Verkauf", ent, sl, tp, rr, ok ? "ok" : "FEHLER"); Print(FV_meldung);
}
void FV_Zehn(bool live)                                            // 10-Min-Kerze fertig (MSNR-Stand = letzte M1-Kerze dieser Kerze)
{
   double tr = FV_atrOk ? MathMax(FV_h10 - FV_l10, MathMax(MathAbs(FV_h10 - FV_pcl), MathAbs(FV_l10 - FV_pcl))) : FV_h10 - FV_l10;
   FV_atr = FV_atrOk ? FV_atr + (tr - FV_atr) / 14.0 : tr; FV_atrOk = true; FV_pcl = FV_c10;
   for(int i = ArraySize(FV_offen) - 1; i >= 0; i--)                                  // Ablauf offener Auftraege nach 12 weiteren Kerzen
   {
      FV_offen[i].rest--;
      if(FV_offen[i].rest <= 0) { if(live && OrderSelect(FV_offen[i].ticket)) tradeFV.OrderDelete(FV_offen[i].ticket); for(int j = i; j < ArraySize(FV_offen) - 1; j++) FV_offen[j] = FV_offen[j + 1]; ArrayResize(FV_offen, ArraySize(FV_offen) - 1); }
   }
   double hk2 = FV_n10 >= 2 ? FV_H10[1] : 0, lk2 = FV_n10 >= 2 ? FV_L10[1] : 0;       // FV_H10[0] = k-1, FV_H10[1] = k-2 (vor dem Schieben)
   bool fvgOk = FV_n10 >= 2 && FV_mi10 >= InpFV_Von && FV_mi10 < InpFV_Bis && FV_mi10 + 1 < FV_ex && FV_wt10 >= 1 && FV_wt10 <= 5;
   if(fvgOk && live && FV_nTag < InpFV_MaxTag && !FV_HatPosition())
   {
      if(FV_l10 > hk2 && FV_res != EMPTY_VALUE)                                          // bullisch
      {
         double ent = FV_l10, sl = hk2 - InpFV_Puffer * FV_atr, R = ent - sl, rr = R > 0 ? (FV_res - ent) / R : 0;
         if(R > 0 && rr >= InpFV_MinRR) FV_Platzieren(1, ent, sl, MathMin(rr, InpFV_MaxRR));
      }
      else if(FV_h10 < lk2 && FV_sup != EMPTY_VALUE)                                     // baerisch
      {
         double ent = FV_h10, sl = lk2 + InpFV_Puffer * FV_atr, R = sl - ent, rr = R > 0 ? (ent - FV_sup) / R : 0;
         if(R > 0 && rr >= InpFV_MinRR) FV_Platzieren(-1, ent, sl, MathMin(rr, InpFV_MaxRR));
      }
   }
   FV_H10[1] = FV_H10[0]; FV_L10[1] = FV_L10[0]; FV_H10[0] = FV_h10; FV_L10[0] = FV_l10; if(FV_n10 < 3) FV_n10++;
}
void FV_Kerze(const MqlRates &r, bool live)
{
   datetime ny = NY(r.time); long lm = (long)ny / 60; int mi = MinTag(ny); int t = (int)((long)ny / 86400);
   MqlDateTime d; TimeToStruct(ny, d);
   if(t != FV_tag)
   {
      FV_tag = t; FV_nTag = 0; FV_ex = FruehSchlussTag(ny) ? MathMin(InpFV_Exit, HHMM(InpFruehSchluss)) : InpFV_Exit;   // Feiertag: raus 12:55
      if(live) FV_AuftraegeLoeschen(); else ArrayResize(FV_offen, 0);
   }
   long kk10 = FloorDiv(lm, InpFV_TF), kk4 = FloorDiv(lm - 1080, 240);
   if(FV_k10 != LONG_MIN && kk10 != FV_k10) FV_Zehn(live);                             // zuerst 10-Min (nutzt MSNR der letzten M1-Kerze), dann 4h
   if(FV_k4 != LONG_MIN && kk4 != FV_k4) FV_Vier();
   if(kk4 != FV_k4) { FV_k4 = kk4; FV_o4 = r.open; FV_h4 = r.high; FV_l4 = r.low; } else { FV_h4 = MathMax(FV_h4, r.high); FV_l4 = MathMin(FV_l4, r.low); }
   FV_c4 = r.close;
   if(kk10 != FV_k10) { FV_k10 = kk10; FV_o10 = r.open; FV_h10 = r.high; FV_l10 = r.low; } else { FV_h10 = MathMax(FV_h10, r.high); FV_l10 = MathMin(FV_l10, r.low); }
   FV_c10 = r.close; FV_mi10 = mi; FV_wt10 = d.day_of_week;
   FV_M1(r);
   if(live && mi + 1 >= FV_ex && mi < 960) { FV_AuftraegeLoeschen(); if(FV_HatPosition()) FV_Schliessen("15:55 NY"); }
}
void FV_Init()
{
   tradeFV.SetExpertMagicNumber(InpFV_Magic); tradeFV.SetDeviationInPoints(InpSlippage); tradeFV.SetTypeFillingBySymbol(_Symbol);
   if(!InpFV_An) return;
   MqlRates r[]; ArraySetAsSeries(r, false);
   datetime bis = iTime(_Symbol, PERIOD_M1, 1); int n = CopyRates(_Symbol, PERIOD_M1, bis - InpHistTage * 86400, bis, r);
   datetime jetzt0 = iTime(_Symbol, PERIOD_M1, 0); FV_letzteBar = bis;
   for(int i = 0; i < n; i++) if(r[i].time < jetzt0) { FV_Kerze(r[i], false); FV_letzteBar = r[i].time; }   // nur fertige Kerzen
   PrintFormat("FVG: Historie %d M1-Kerzen, %d MSNR-4h-Level aktiv, ATR10 %.2f | %.2f Lots (%.1f $/Pkt)", n, FV_nl, FV_atr, LotsJe100K(InpFV_USD100K), InpFV_USD100K * StartKap() / 100000.0);
}
void FV_Tick()
{
   if(!InpFV_An) return;
   datetime t0 = iTime(_Symbol, PERIOD_M1, 0);
   if(t0 != 0 && t0 != FV_akt)
   {
      FV_akt = t0;
      MqlRates r[]; ArraySetAsSeries(r, false);
      // nur FERTIGE Kerzen (r.time < t0): CopyRates lieferte im MT5-Test die laufende Kerze mit -> jede Kerze wurde beim 1. Tick ausgewertet
      int n = CopyRates(_Symbol, PERIOD_M1, FV_letzteBar + 60, t0 - 60, r);
      for(int i = 0; i < n; i++) if(r[i].time > FV_letzteBar && r[i].time < t0) { FV_Kerze(r[i], (t0 - r[i].time) <= 120); FV_letzteBar = r[i].time; }   // alte Rueckstaende nie handeln
      if(n <= 0) FV_letzteBar = t0 - 60;
   }
   bool pos = FV_HatPosition();
   if(pos && !FV_posVorher) { FV_nTag++; FV_AuftraegeLoeschen(); Print("FVG: gefuellt - Trade ", FV_nTag, " heute, andere Auftraege geloescht"); }
   FV_posVorher = pos;
   datetime ny = NY(TimeCurrent()); int mi = MinTag(ny);
   if((mi >= FV_ex && mi < 960) || HandelsEnde(ny)) { if(pos) FV_Schliessen("15:55 NY / Handelsende"); if(ArraySize(FV_offen) > 0) FV_AuftraegeLoeschen(); }
}
string FV_Status()
{
   if(!InpFV_An) return "FVG aus";
   return StringFormat("%s | MSNR-4h Unterst. %s / Widerst. %s | Level %d | Trades heute %d | Auftraege %d", FV_meldung,
                       FV_sup == EMPTY_VALUE ? "-" : DoubleToString(FV_sup, _Digits), FV_res == EMPTY_VALUE ? "-" : DoubleToString(FV_res, _Digits), FV_nl, FV_nTag, ArraySize(FV_offen));
}

//+------------------------------------------------------------------+ Teil 5: Vor-FOMC (r825)
CTrade tradeFO;
string FO_meldung = "Vor-FOMC: wartet";
bool   FO_Termin(datetime ny) { return StringFind(InpFO_Termine, TimeToString(ny, TIME_DATE)) >= 0; }
datetime FO_NaechsterWerktag(datetime ny)
{
   datetime d = (datetime)(((long)ny / 86400 + 1) * 86400);
   while(!Werktag(d)) d += 86400;
   return d;
}
ulong FO_Pos()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong t = PositionGetTicket(i); if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpFO_Magic) return t; }
   return 0;
}
void FO_Schliessen(string grund)
{
   ulong t = FO_Pos(); if(t == 0) return;
   if(tradeFO.PositionClose(t, InpSlippage)) { FO_meldung = "Vor-FOMC raus: " + grund; Print(FO_meldung); }
   else { FO_meldung = "Vor-FOMC: Schliessen fehlgeschlagen " + (string)tradeFO.ResultRetcode(); Print(FO_meldung); }
}
void FO_Tick()
{
   if(!InpFO_An) return;
   datetime nyJ = NY(TimeCurrent()); int mi = MinTag(nyJ), heute = R9_TagNr(nyJ);
   ulong t = FO_Pos();
   if(t != 0)
   {
      int ein = PositionSelectByTicket(t) ? R9_TagNr(NY((datetime)PositionGetInteger(POSITION_TIME))) : heute;
      if(FO_Termin(nyJ) && mi >= HHMM(InpFO_Verkauf)) FO_Schliessen("13:55 NY am FOMC-Tag");
      else if(heute > ein && !FO_Termin(nyJ)) FO_Schliessen("kein FOMC-Tag (Sicherheit)");
      return;
   }
   int kauf = FruehSchlussTag(nyJ) ? HHMM(InpR9_EntscheidFr) : HHMM(InpR9_Entscheid);
   if(!Werktag(nyJ) || mi < kauf || mi > kauf + 1 || !FO_Termin(FO_NaechsterWerktag(nyJ))) return;
   if(GlobalVariableCheck("FO_" + _Symbol + "_tag") && (int)GlobalVariableGet("FO_" + _Symbol + "_tag") == heute) return;   // heute schon gekauft
   if(SchutzAktiv()) { FO_meldung = "Vor-FOMC: Konto-Schutz aktiv - kein Kauf"; return; }
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask - bid > InpR9_MaxSpread) { FO_meldung = "Vor-FOMC: Spread zu gross, warte"; return; }
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   double basis = InpR9_Basis > 0 ? InpR9_Basis : AccountInfoDouble(ACCOUNT_BALANCE), nenn = R9_NennwertJeLot(ask);
   double v = nenn > 0 ? MathFloor(InpFO_Anteil / 100.0 * basis / nenn / step) * step : 0;
   if(InpFO_MaxLots > 0) v = MathMin(v, MathFloor(InpFO_MaxLots / step) * step);
   if(v < mn) { FO_meldung = "Vor-FOMC: Lots unter Mindestgroesse"; Print(FO_meldung); GlobalVariableSet("FO_" + _Symbol + "_tag", heute); return; }
   if(tradeFO.Buy(MathMin(v, mx), _Symbol, 0, 0, 0, "FOMC vorher"))
   { GlobalVariableSet("FO_" + _Symbol + "_tag", heute); FO_meldung = StringFormat("Vor-FOMC gekauft %.2f Lot (FOMC %s)", v, TimeToString(FO_NaechsterWerktag(nyJ), TIME_DATE)); Print(FO_meldung); }
   else { FO_meldung = "Vor-FOMC: Kauf fehlgeschlagen " + (string)tradeFO.ResultRetcode(); Print(FO_meldung); }
}
string FO_Status() { return InpFO_An ? FO_meldung + (FO_Pos() != 0 ? " | OFFEN" : "") : "Vor-FOMC aus"; }

//+------------------------------------------------------------------+ Teil 6: ORB 5 Min (r842/r843)
CTrade tradeOR;
string OR_meldung = "ORB 5 Min: wartet";
int    OR_tagErl = -1;                                                    // NY-Tag, an dem schon entschieden wurde
ulong OR_Pos()
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   { ulong t = PositionGetTicket(i); if(t != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (ulong)PositionGetInteger(POSITION_MAGIC) == InpOR_Magic) return t; }
   return 0;
}
void OR_Schliessen(string grund)
{
   ulong t = OR_Pos(); if(t == 0) return;
   if(tradeOR.PositionClose(t, InpSlippage)) { OR_meldung = "ORB 5 Min raus: " + grund; Print(OR_meldung); }
   else { OR_meldung = "ORB 5 Min: Schliessen fehlgeschlagen " + (string)tradeOR.ResultRetcode(); Print(OR_meldung); }
}
void OR_Tick()
{
   if(!InpOR_An) return;
   datetime jetzt = TimeCurrent(), ny = NY(jetzt); int mi = MinTag(ny), heute = NYTag(jetzt);
   if(OR_Pos() != 0)
   {
      bool frueh = FruehSchlussTag(ny) && mi >= HHMM(InpFruehSchluss);
      if(frueh || (mi >= HHMM(InpExitHHMM) && mi < 18 * 60) || mi < 570 || MinutenBisSchluss() <= InpVorSchluss) OR_Schliessen("Zeitausstieg");
      return;
   }
   if(OR_tagErl == heute || !Werktag(ny) || mi < 575 || mi >= 580) return;           // Einstieg nur 09:35-09:39 NY
   if(FruehSchlussTag(ny)) { OR_meldung = "ORB 5 Min: US-Feiertag/Halbtag - kein Trade (wie im Test)"; OR_tagErl = heute; return; }   // MT5-Test 2026: 19.01. (MLK) gehandelt, Boerse zu
   if(SchutzAktiv()) { OR_meldung = "ORB 5 Min: Konto-Schutz aktiv - kein Einstieg"; OR_tagErl = heute; return; }
   MqlRates r[]; int n = CopyRates(_Symbol, PERIOD_M1, 0, 30, r);                      // aelteste zuerst
   double op = 0, cl = 0; bool opDa = false, clDa = false;
   for(int i = 0; i < n; i++)
   {
      datetime b = NY(r[i].time); if((int)((long)b / 86400) != heute) continue;
      int m = MinTag(b);
      if(m == 570) { op = r[i].open; opDa = true; }
      if(m == 574) { cl = r[i].close; clDa = true; }
   }
   if(!opDa || !clDa) { OR_meldung = "ORB 5 Min: Kerzen 09:30/09:34 noch nicht da"; return; }
   if(!TagesWerte() || atrD <= 0) { OR_meldung = "ORB 5 Min: ATR fehlt (zu wenig M1-Verlauf)"; return; }
   OR_tagErl = heute;
   double k = cl - op;
   if(k == 0 || MathAbs(k) <= InpOR_Koerper * atrD)
   { OR_meldung = StringFormat("ORB 5 Min %s: Koerper %.1f <= %.1f (%.2f ATR) - heute kein Trade", TimeToString(ny, TIME_DATE), k, InpOR_Koerper * atrD, InpOR_Koerper); return; }
   bool kauf = k > 0;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   if(ask - bid > InpR9_MaxSpread) { OR_meldung = StringFormat("ORB 5 Min: Spread %.2f zu gross - kein Trade", ask - bid); Print(OR_meldung); return; }
   double preis = kauf ? ask : bid, R = InpOR_Stop * atrD;
   double sl = NormalizeDouble(kauf ? preis - R : preis + R, _Digits);
   double tp = InpOR_ZielR > 0 ? NormalizeDouble(kauf ? preis + InpOR_ZielR * R : preis - InpOR_ZielR * R, _Digits) : 0.0;
   double v1 = 0;
   if(!OrderCalcProfit(kauf ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, preis, sl, v1) || v1 == 0) { OR_meldung = "ORB 5 Min: Verlust je Lot nicht berechenbar"; Print(OR_meldung); return; }
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), mx = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step <= 0) step = 0.01;
   double fak = 1.0; string kom = "ORB5";
   if(InpFI_Modus > 0)                                                                      // Filter NEU: EFF (Aufwand gegen Ergebnis)
   {
      string inf1 = "", inf2 = "fest"; int e = -1;
      if(InpOR_FilterArt == 1) { e = MathAbs(k) >= 0.10 * atrD ? 1 : 0; inf1 = StringFormat("Koerper %.2f ATR", MathAbs(k) / atrD); }
      else e = FI_EffHeute(heute, inf1, InpOR_FilterArt == 2 ? 2 : 0);
      int ak = InpFI_Modus == 2 ? FI_Adaptiv(InpOR_Magic, "ORB5", inf2) : 1;
      if(e >= 0) { fak = FI_Faktor(ak, e == 1, InpOR_GewJa, InpOR_GewNein); kom = e == 1 ? "ORB5 J" : "ORB5 N"; }
      FI_meldungOR = StringFormat("Filter ORB %s: %s -> %s -> Gewicht %.2f (%s)", TimeToString(ny, TIME_DATE), inf1,
                                  e < 0 ? "unbekannt" : (e == 1 ? "leichte Eroeffnung" : "schwere Eroeffnung"), fak, inf2);
      Print(FI_meldungOR);
   }
   double v = MathFloor(AccountInfoDouble(ACCOUNT_EQUITY) * InpOR_Risiko * fak / 100.0 / MathAbs(v1) / step) * step;
   v = MathMin(v, MathMin(mx, InpOR_MaxLots));
   if(v < mn) { OR_meldung = "ORB 5 Min: Lots unter Mindestgroesse"; Print(OR_meldung); return; }
   bool ok = kauf ? tradeOR.Buy(v, _Symbol, 0, sl, tp, kom) : tradeOR.Sell(v, _Symbol, 0, sl, tp, kom);
   OR_meldung = ok ? StringFormat("ORB 5 Min %s %.2f Lot @ %.2f | Stop %.2f (%.1f Pkt) | Ziel %.2f", kauf ? "LONG" : "SHORT", v, preis, sl, R, tp)
                   : "ORB 5 Min: Einstieg fehlgeschlagen " + (string)tradeOR.ResultRetcode();
   Print(OR_meldung);
}
string OR_Status() { return InpOR_An ? OR_meldung + (OR_Pos() != 0 ? " | OFFEN" : "") : "ORB 5 Min aus"; }

//+------------------------------------------------------------------+ Konto-Schutz: Tagesverlust inkl. offen ueber ALLE Teile (FTMO zaehlt das ganze Konto)
datetime schutzVersuch = 0;
int EigenePositionen() { int rr; return Positionen(rr) + (V3_Position() != 0 ? 1 : 0) + (FV_HatPosition() ? 1 : 0) + R9_Offene() + (FO_Pos() != 0 ? 1 : 0) + (OR_Pos() != 0 ? 1 : 0); }
void AllesSchliessen(string grund)
{
   SchliesseAlle(grund); V3_Schliessen(grund); FV_AuftraegeLoeschen(); FV_Schliessen(grund); FO_Schliessen(grund); OR_Schliessen(grund);
   for(int k = 0; k < 9; k++) { ulong t = R9_Pos(k); if(t != 0) R9_Schliessen(k, t, grund); }
}
void KontoSchutz()
{
   double eq = AccountInfoDouble(ACCOUNT_EQUITY), boden = StartKap() * (1.0 - InpGesamtStopp / 100.0);
   if(InpGesamtStopp > 0 && !gesamtAus && eq <= boden)
   {
      gesamtAus = true; gesperrt = true; schutzVersuch = TimeCurrent();
      meldung = StringFormat("GESAMT-SCHUTZ: Konto %.0f unter %.0f (Start - %.1f %%) -> alles geschlossen, EA handelt nicht mehr (zum Fortsetzen neu starten)", eq, boden, InpGesamtStopp);
      Print(meldung); Alert(meldung);
      AllesSchliessen("Gesamt-Schutz");
      return;
   }
   if(gesamtAus)
   {
      if(TimeCurrent() - schutzVersuch >= 60 && EigenePositionen() > 0) { schutzVersuch = TimeCurrent(); AllesSchliessen("Gesamt-Schutz (erneut)"); }
      return;
   }
   if(InpTagesStopp <= 0) return;
   int st = ServerTag();
   if(st != saldoTag) { saldo0 = TagStartSaldo(); saldoTag = st; }                    // Kontostand zu Tagesbeginn (Serverzeit, ohne Ein-/Auszahlungen)
   if(schutzTag == st)
   {
      if(TimeCurrent() - schutzVersuch >= 60 && EigenePositionen() > 0) { schutzVersuch = TimeCurrent(); AllesSchliessen("Konto-Schutz (erneut)"); }
      return;
   }
   double verlust = saldo0 - AccountInfoDouble(ACCOUNT_EQUITY);
   if(verlust < InpTagesStopp / 100.0 * StartKap()) return;
   schutzTag = st; gesperrt = true; schutzVersuch = TimeCurrent();
   meldung = StringFormat("KONTO-SCHUTZ: Tagesverlust %.0f inkl. offen >= %.1f %% von %.0f -> alle Teile geschlossen, Pause bis Mitternacht Serverzeit", verlust, InpTagesStopp, StartKap());
   Print(meldung);
   AllesSchliessen("Konto-Schutz");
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
           tagGeschl, Offen(), SperreUSD(), gesperrt ? "  GESPERRT" : "", meldung) + "\n" + AuszahlungsText() + "\n" + R9_Status()
           + "\n" + V3_Status() + "\n" + FV_Status() + "\n" + FO_Status() + "\n" + OR_Status()
           + "\n" + (InpFI_Modus > 0 ? FI_meldungA + "\n" + FI_meldungOR + "\n" + FI_meldungB : "Filter NEU aus")
           + (InpTagesStopp > 0 ? StringFormat("\nKonto-Schutz: Tagesbeginn %.0f | jetzt %.0f | Grenze %.0f%s", saldo0, AccountInfoDouble(ACCOUNT_EQUITY), saldo0 - InpTagesStopp / 100.0 * StartKap(), SchutzAktiv() ? "  AUSGELOEST - Pause" : "") : "\nKonto-Schutz aus")
           + (gesamtAus ? "\nGESAMT-SCHUTZ AUSGELOEST - EA handelt nicht mehr" : ""));
}

//+------------------------------------------------------------------+
int OnInit()
{
   if((ENUM_ACCOUNT_MARGIN_MODE)AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
   {
      string m = "FTMO_Nasdaq_Alles_EA STARTET NICHT: NETTING-Konto. Der EA braucht ein HEDGING-Konto (FTMO ist Hedging) - auf Netting "
                 "verrechnen sich die 4 Teile, finden ihre Positionen nicht mehr und kaufen/verkaufen immer weiter nach. "
                 "Strategietester: mit einem Hedging-Konto (z. B. FTMO-Demo/Free Trial) eingeloggt testen.";
      Print(m); Alert(m);
      return INIT_FAILED;
   }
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
   R9_Init();
   V3_Init();
   FV_Init();
   tradeFO.SetExpertMagicNumber(InpFO_Magic); tradeFO.SetDeviationInPoints(InpSlippage); tradeFO.SetTypeFillingBySymbol(_Symbol);
   tradeOR.SetExpertMagicNumber(InpOR_Magic); tradeOR.SetDeviationInPoints(InpSlippage); tradeOR.SetTypeFillingBySymbol(_Symbol);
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
void OnTimer() { R9_Timer(); FO_Tick(); OR_Tick(); }

void OnTick()
{
   datetime jetzt = TimeCurrent();
   KontoSchutz();                                                                         // 0) Notbremse ueber alle Teile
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
   R9_Timer();                                                                            // Rueckkauf-Teil (eigene Magic Numbers, laeuft ueber Nacht)
   V3_Tick();                                                                             // V3 Rauschband (eigene Magic)
   FV_Tick();                                                                             // FVG 10 Min / MSNR-4h (eigene Magic)
   FO_Tick();                                                                             // Vor-FOMC (eigene Magic)
   OR_Tick();                                                                             // ORB 5 Min (eigene Magic, r842)
   Anzeige();
}
//+------------------------------------------------------------------+
