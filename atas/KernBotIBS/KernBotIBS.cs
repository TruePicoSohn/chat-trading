#nullable enable

// ============================================================================
//  PAKET v6 (07.12.2026, r973 W4): Kern 2 MNQ (A und B), A 3 MNQ wenn die Vor-Eroeffnung (Eroeffnung 09:00 -> 09:30) in
//  Signalrichtung lief, sonst 1 MNQ. NEU: ORB-5-Min-Teil mit 1 MNQ nur an "leichten" Tagen (EFF):
//    Koerper 09:30-09:34 (Schluss 09:34 - Eroeffnung 09:30) > 0,05 x ATR UND EFF = |Koerper| / Volumen 09:30-09:34 groesser als
//    das Mittel der letzten 20 Tage -> 09:35 Markt in Koerperrichtung, Stop 0,1 x ATR, Ziel 10R, raus 15:55. Eigene Buchfuehrung
//    (Orders "ORB ..."), zaehlt nicht zur Kern-Tagessperre, aber zum Konsistenz-Deckel und zum gemeinsamen Not-Aus.
//    Kern- und ORB-Teil koennen gegenlaeufig offen sein (Netting: das Konto zeigt die Summe, jeder Teil hat eigene Stop/Ziel-Orders).
//  r973 (Lucid-Simulation MNQ 2019-26): Eval bestanden 46 -> 58 %, Konto weg im finanzierten Jahr 62 -> 44 %; 2023-26 Jahresgewinn
//  kleiner als mit Kern 3 MNQ (Vorab-Kriterium knapp verfehlt).
//  ----------------------------------------------------------------------------------------------
//  KERN-BOT MNQ V2 + IBS-FOLGETAG fuer ATAS (ChartStrategy) - Lucid 50K Flex (30.11.2026, r792)
//  = Kern-Bot Fassung 6 (unten beschrieben, hier mit Stop A = Range (V2) als Standard) PLUS IBS-Folgetag:
//  IBS-FOLGETAG (r788 D06, Tagesvariante): Kassa-Schluss im unteren Viertel der Spanne 09:30-16:00 (IBS < 0,25) UND
//    RSI(21) der Kassa-Schluesse < 45 -> naechster Handelstag 09:30 long (Markt zur Eroeffnung), Not-Stop 1,5 % vom
//    Schluss der 09:29-Kerze, raus 15:55 mit dem Kern-Bot. Eigene Buchfuehrung (Orders "IBS ...").
//  VORRANG: solange IBS long ist, keine Kern-Shorts (auch keine B-Short-Order); Kern-Longs duerfen dazu (bis 4 MNQ).
//    r792 (MNQ 2021-26): diese Kern-Shorts brachten -2.725 $; Kern allein +1.349 $/Monat, Kern + IBS +1.545 $/Monat.
//  TAGESSPERRE zaehlt nur Kern-Trades. RSI braucht Verlauf: Chart mit mind. 120 Tagen laden.
//  ----------------------------------------------------------------------------------------------
//  (urspruenglich) KERN-BOT MNQ FASSUNG 6 fuer ATAS (ChartStrategy) - Regeln wie Fassung 5 (Pine-Skript
//  pine/kern-bot-mnq-eroeffnung-vortag.pine) und der MT5-EA Kern_Bot_MNQ_F6_EA.mq5 (Zeiten in New York):
//
//  A EROEFFNUNGSIMPULS: Laeuft der Kurs von der 09:30-Eroeffnung bis zum Schluss der 09:44-Kerze
//    mehr als 0,15 x ATR -> um 09:45 Einstieg in diese Richtung (Markt). Stop 0,25 x ATR und
//    Ziel 2R ab dem Schluss der 09:44-Kerze. Stop > 150 Punkte -> kein Trade. Max. 1 je Tag.
//    Schalter "Stop A an der Range" (V2, nur Papierhandel): Stop an der Gegenseite der Spanne 09:15-09:29
//    (Long: Tief, Short: Hoch), Ziel 2R; weniger als 5 Kerzen in der Spanne -> heute kein A.
//  B VORTAGES-AUSBRUCH: ruhende Stop-Order 1 Tick hinter dem Vortages-RTH-Hoch bzw. -Tief,
//    09:30-12:00. Stop 0,3 x ATR (max. 150), Ziel 2R ab dem Order-Kurs. Schon um 09:29 ueberschritten
//    oder beruehrt ohne Ausbruch -> heute keine B-Order auf dieser Seite.
//  ATR = Mittel der RTH-Spannen (09:30-16:00, Hoch - Tief) der letzten 14 Tage.
//  Ausstieg spaetestens 15:55 NY. Tagessperre: GESCHLOSSENE Verluste des Tages >= 100 Punkte je Kontrakt
//  (= 600 $ bei 3 MNQ, 1.400 $ bei 7 MNQ - wie getestet, unabhaengig von der Groesse) -> keine neuen
//  Einstiege (offene laufen mit ihrem Stop weiter).
//  GROESSE: feste Kontrakte (Standard) ODER festes Risiko je Trade in $ (Kontrakte = Risiko / (Stopweite x
//  Dollar je Punkt + Gebuehren), abgerundet; passt nicht mal 1 Kontrakt -> kein Trade).
//  "Nur eine Position" (Standard, fuer Prop-Konten empfohlen): ist ein Trade offen, wird das andere
//  Signal ausgelassen und ruhende B-Orders werden gestrichen.
//
//  EINRICHTEN: Chart MNQ, 1 Minute, alle Sitzungen, mind. 25 Tage Verlauf laden (fuer die ATR).
//  "Handel aktiv" steht anfangs AUS -> nur Signale im Log. Erst im SIM-Konto einschalten.
//  Nicht gleichzeitig mit dem TradingView-Bot auf demselben Konto laufen lassen.
//  Simuliert (test/): Fassung 5 gegen den Python-Backtest auf MNQ-Minuten 2021-2026 (r613),
//  Fassung 6 (ATR- und Range-Stop, feste Kontrakte und festes Risiko) gegen Fassung 5 und Python (r696).
// ============================================================================

using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.IO;
using ATAS.DataFeedsCore;
using ATAS.Indicators;
using ATAS.Indicators.Drawing;
using ATAS.Strategies.Chart;
using Utils.Common.Logging;

namespace MNQStrategies
{
    [DisplayName("Kern-Bot MNQ V2 + IBS + ORB (Lucid 50K, v6)")]
    public class KernBotIBS : ChartStrategy
    {
        // ------------------------------------------------------------ Einstellungen
        [Display(Name = "Handel aktiv (sonst nur Signale im Log)", GroupName = "0 Allgemein", Order = 1)]
        [OFT.Attributes.Parameter]
        public bool HandelAktiv { get; set; } = false;

        [Display(Name = "A aktiv", GroupName = "1 A - Eroeffnungsimpuls", Order = 10)]
        [OFT.Attributes.Parameter]
        public bool AAktiv { get; set; } = true;

        [Display(Name = "Messfenster ab 09:30 (Minuten)", GroupName = "1 A - Eroeffnungsimpuls", Order = 11)]
        [OFT.Attributes.Parameter]
        public int AMinuten { get; set; } = 15;

        [Display(Name = "Mindestbewegung (x ATR)", GroupName = "1 A - Eroeffnungsimpuls", Order = 12)]
        [OFT.Attributes.Parameter]
        public decimal ASchwelle { get; set; } = 0.15m;

        [Display(Name = "Stop (x ATR)", GroupName = "1 A - Eroeffnungsimpuls", Order = 13)]
        [OFT.Attributes.Parameter]
        public decimal AStop { get; set; } = 0.25m;

        [Display(Name = "Stop A an der Range-Gegenseite (V2, statt ATR)", GroupName = "1 A - Eroeffnungsimpuls", Order = 16)]
        [OFT.Attributes.Parameter]
        public bool AStopRange { get; set; } = true;

        [Display(Name = "Range von (HH:mm NY, nur V2)", GroupName = "1 A - Eroeffnungsimpuls", Order = 17)]
        [OFT.Attributes.Parameter]
        public string RangeVon { get; set; } = "09:15";

        [Display(Name = "Range bis ausschliesslich (HH:mm NY, nur V2)", GroupName = "1 A - Eroeffnungsimpuls", Order = 18)]
        [OFT.Attributes.Parameter]
        public string RangeBis { get; set; } = "09:30";

        [Display(Name = "Ziel (x Risiko, 0 = nur Zeitausstieg)", GroupName = "1 A - Eroeffnungsimpuls", Order = 14)]
        [OFT.Attributes.Parameter]
        public decimal AZiel { get; set; } = 2m;

        [Display(Name = "Kontrakte A (ohne Vor-Eroeffnungs-Filter)", GroupName = "1 A - Eroeffnungsimpuls", Order = 15)]
        [OFT.Attributes.Parameter]
        public int AKontrakte { get; set; } = 2;

        // r973 W3/W4 (Kern A): lief der Kurs von der 09:00- zur 09:30-Eroeffnung in Signalrichtung -> mehr Kontrakte. Nur bei festen Kontrakten.
        [Display(Name = "A: Groesse nach Vor-Eroeffnung (09:00 -> 09:30 in Signalrichtung)", GroupName = "1 A - Eroeffnungsimpuls", Order = 19)]
        [OFT.Attributes.Parameter]
        public bool AVorFilter { get; set; } = true;

        [Display(Name = "A: Kontrakte, wenn Vor-Eroeffnung in Signalrichtung", GroupName = "1 A - Eroeffnungsimpuls", Order = 191)]
        [OFT.Attributes.Parameter]
        public int AKontrakteJa { get; set; } = 3;

        [Display(Name = "A: Kontrakte sonst", GroupName = "1 A - Eroeffnungsimpuls", Order = 192)]
        [OFT.Attributes.Parameter]
        public int AKontrakteNein { get; set; } = 1;

        [Display(Name = "A: Vor-Eroeffnung ab (HH:mm NY)", GroupName = "1 A - Eroeffnungsimpuls", Order = 193)]
        [OFT.Attributes.Parameter]
        public string AVorVon { get; set; } = "09:00";

        [Display(Name = "B aktiv", GroupName = "2 B - Vortages-Ausbruch", Order = 20)]
        [OFT.Attributes.Parameter]
        public bool BAktiv { get; set; } = true;

        [Display(Name = "Stop (x ATR)", GroupName = "2 B - Vortages-Ausbruch", Order = 21)]
        [OFT.Attributes.Parameter]
        public decimal BStop { get; set; } = 0.3m;

        [Display(Name = "Ziel (x Risiko)", GroupName = "2 B - Vortages-Ausbruch", Order = 22)]
        [OFT.Attributes.Parameter]
        public decimal BZiel { get; set; } = 2m;

        [Display(Name = "Kontrakte B", GroupName = "2 B - Vortages-Ausbruch", Order = 23)]
        [OFT.Attributes.Parameter]
        public int BKontrakte { get; set; } = 2;

        [Display(Name = "B: nur Beruehrungen bis (HH:mm NY)", GroupName = "2 B - Vortages-Ausbruch", Order = 24)]
        [OFT.Attributes.Parameter]
        public string BBis { get; set; } = "12:00";

        // r804 H1: Levels nahe am Vortagesschluss brechen oft falsch (MNQ 2019-26 PF 0,89 nah vs. 1,50 fern). Nur Beobachtungs-Kandidat -> Standard aus.
        [Display(Name = "B: Mindestabstand Level zum Vortagesschluss (x ATR, 0 = aus, Test: 0,25)", GroupName = "2 B - Vortages-Ausbruch", Order = 25)]
        [OFT.Attributes.Parameter]
        public decimal BAbstand { get; set; } = 0m;

        [Display(Name = "ATR = Mittel der RTH-Spannen (Tage)", GroupName = "3 Risiko", Order = 30)]
        [OFT.Attributes.Parameter]
        public int AtrTage { get; set; } = 14;

        [Display(Name = "Stop mindestens (Punkte)", GroupName = "3 Risiko", Order = 31)]
        [OFT.Attributes.Parameter]
        public decimal StopMin { get; set; } = 4m;

        [Display(Name = "Stop hoechstens (Punkte)", GroupName = "3 Risiko", Order = 32)]
        [OFT.Attributes.Parameter]
        public decimal StopMax { get; set; } = 150m;

        [Display(Name = "Tagessperre: geschlossener Verlust in Punkten je Kontrakt (100 = 600 $ bei 3 MNQ, 0 = aus)", GroupName = "3 Risiko", Order = 33)]
        [OFT.Attributes.Parameter]
        public decimal TagessperrePunkte { get; set; } = 100m;

        [Display(Name = "Not-Aus: Tagesverlust inkl. offen ($, 0 = aus)", GroupName = "3 Risiko", Order = 34)]
        [OFT.Attributes.Parameter]
        public decimal NotAus { get; set; } = 0m;

        [Display(Name = "Tagesgewinn-Deckel ($, Lucid-Eval-Konsistenz 40 % von 3.000 $; Funded: 0 = aus)", GroupName = "3 Risiko", Order = 38)]
        [OFT.Attributes.Parameter]
        public decimal TagesDeckel { get; set; } = 1150m;

        [Display(Name = "Deckel zusammen mit dem Gold-Bot auf demselben Konto", GroupName = "3 Risiko", Order = 39)]
        [OFT.Attributes.Parameter]
        public bool DeckelGemeinsam { get; set; } = true;

        // Lucid: Verlustgrenze 2.000 $ (Tagesschluss). Kern + IBS + Gold koennen am selben Tag zusammen ~3.000 $ verlieren -> gemeinsamer Not-Aus.
        [Display(Name = "Not-Aus gemeinsam ($, MNQ + Gold inkl. offen, Lucid-Grenze 2.000; 0 = aus)", GroupName = "3 Risiko", Order = 40)]
        [OFT.Attributes.Parameter]
        public decimal NotAusGemeinsam { get; set; } = 1500m;

        [Display(Name = "Trades im Chart einzeichnen (Einstieg, Stop, Ziel, Ergebnis)", GroupName = "3 Risiko", Order = 90)]
        [OFT.Attributes.Parameter]
        public bool Zeichnen { get; set; } = true;

        [Display(Name = "Nur eine Position gleichzeitig", GroupName = "3 Risiko", Order = 35)]
        [OFT.Attributes.Parameter]
        public bool EinePosition { get; set; } = true;

        [Display(Name = "Dollar je Punkt und Kontrakt (MNQ = 2)", GroupName = "3 Risiko", Order = 36)]
        [OFT.Attributes.Parameter]
        public decimal DollarJePunkt { get; set; } = 2m;

        [Display(Name = "Gebuehr je Kontrakt und Seite ($)", GroupName = "3 Risiko", Order = 37)]
        [OFT.Attributes.Parameter]
        public decimal GebuehrJeSeite { get; set; } = 0.62m;

        [Display(Name = "Groesse aus festem Risiko je Trade (sonst feste Kontrakte A / B)", GroupName = "5 Groesse", Order = 50)]
        [OFT.Attributes.Parameter]
        public bool FestesRisiko { get; set; } = false;

        [Display(Name = "Risiko je Trade ($, nur bei festem Risiko)", GroupName = "5 Groesse", Order = 51)]
        [OFT.Attributes.Parameter]
        public decimal RisikoJeTrade { get; set; } = 500m;

        [Display(Name = "Hoechstens Kontrakte je Trade (nur bei festem Risiko)", GroupName = "5 Groesse", Order = 52)]
        [OFT.Attributes.Parameter]
        public int MaxKontrakte { get; set; } = 20;

        [Display(Name = "Zeitausstieg (HH:mm NY)", GroupName = "4 Zeit", Order = 40)]
        [OFT.Attributes.Parameter]
        public string Ausstieg { get; set; } = "15:55";

        [Display(Name = "Kerzenlaenge (Minuten, 1 empfohlen)", GroupName = "4 Zeit", Order = 41)]
        [OFT.Attributes.Parameter]
        public int KerzenMinuten { get; set; } = 1;

        [Display(Name = "Kerzenzeit ist UTC", GroupName = "4 Zeit", Order = 42)]
        [OFT.Attributes.Parameter]
        public bool KerzenzeitUtc { get; set; } = true;

        [Display(Name = "Replay/Test: Vorgaben je Tag (JJJJ-MM-TT=ATR/VortagHoch/VortagTief; ...)", GroupName = "6 Replay / Test", Order = 60)]
        [OFT.Attributes.Parameter]
        public string Vorgaben { get; set; } = "";

        [Display(Name = "Kein Handel an (JJJJ-MM-TT, Komma)", GroupName = "4 Zeit", Order = 43)]
        [OFT.Attributes.Parameter]
        public string Feiertage { get; set; } = "2026-11-26,2026-11-27,2026-12-24,2026-12-25,2027-01-01,2027-01-18,2027-02-15,2027-03-26,2027-05-31,2027-06-18,2027-07-05,2027-09-06,2027-11-25,2027-11-26,2027-12-24";

        [Display(Name = "IBS-Folgetag aktiv", GroupName = "7 IBS-Folgetag (Vorrang vor Kern-Shorts)", Order = 70)]
        [OFT.Attributes.Parameter]
        public bool IbsAktiv { get; set; } = true;

        [Display(Name = "IBS: Kontrakte", GroupName = "7 IBS-Folgetag (Vorrang vor Kern-Shorts)", Order = 71)]
        [OFT.Attributes.Parameter]
        public int IbsKontrakte { get; set; } = 1;

        [Display(Name = "IBS-Grenze (Schluss im unteren Teil der Kassa-Spanne)", GroupName = "7 IBS-Folgetag (Vorrang vor Kern-Shorts)", Order = 72)]
        [OFT.Attributes.Parameter]
        public decimal IbsGrenze { get; set; } = 0.25m;

        [Display(Name = "RSI-Laenge (Kassa-Schluesse)", GroupName = "7 IBS-Folgetag (Vorrang vor Kern-Shorts)", Order = 73)]
        [OFT.Attributes.Parameter]
        public int RsiLaenge { get; set; } = 21;

        [Display(Name = "RSI-Grenze", GroupName = "7 IBS-Folgetag (Vorrang vor Kern-Shorts)", Order = 74)]
        [OFT.Attributes.Parameter]
        public decimal RsiGrenze { get; set; } = 45m;

        [Display(Name = "IBS Not-Stop (% vom Einstieg)", GroupName = "7 IBS-Folgetag (Vorrang vor Kern-Shorts)", Order = 75)]
        [OFT.Attributes.Parameter]
        public decimal IbsStopProzent { get; set; } = 1.5m;

        [Display(Name = "RSI von Hand (0 = aus; nur wenn zu wenig Verlauf)", GroupName = "7 IBS-Folgetag (Vorrang vor Kern-Shorts)", Order = 76)]
        [OFT.Attributes.Parameter]
        public decimal RsiHand { get; set; } = 0m;

        [Display(Name = "Replay/Test: RSI je Tag (JJJJ-MM-TT=RSI am Kassaschluss; ...)", GroupName = "6 Replay / Test", Order = 61)]
        [OFT.Attributes.Parameter]
        public string IbsVorgaben { get; set; } = "";

        [Display(Name = "ORB aktiv", GroupName = "8 ORB 5 Min (nur leichte Tage, EFF)", Order = 80)]
        [OFT.Attributes.Parameter]
        public bool OrbAktiv { get; set; } = true;

        [Display(Name = "ORB: Kontrakte", GroupName = "8 ORB 5 Min (nur leichte Tage, EFF)", Order = 81)]
        [OFT.Attributes.Parameter]
        public int OrbKontrakte { get; set; } = 1;

        [Display(Name = "ORB: Mindest-Koerper 09:30-09:34 (x ATR)", GroupName = "8 ORB 5 Min (nur leichte Tage, EFF)", Order = 82)]
        [OFT.Attributes.Parameter]
        public decimal OrbKoerper { get; set; } = 0.05m;

        [Display(Name = "ORB: Stop (x ATR)", GroupName = "8 ORB 5 Min (nur leichte Tage, EFF)", Order = 83)]
        [OFT.Attributes.Parameter]
        public decimal OrbStop { get; set; } = 0.1m;

        [Display(Name = "ORB: Ziel (x Risiko)", GroupName = "8 ORB 5 Min (nur leichte Tage, EFF)", Order = 84)]
        [OFT.Attributes.Parameter]
        public decimal OrbZiel { get; set; } = 10m;

        [Display(Name = "ORB: nur wenn EFF (|Koerper| / Volumen) ueber dem Mittel der letzten Tage", GroupName = "8 ORB 5 Min (nur leichte Tage, EFF)", Order = 85)]
        [OFT.Attributes.Parameter]
        public bool OrbNurEff { get; set; } = true;

        [Display(Name = "ORB: EFF-Mittel ueber (Tage)", GroupName = "8 ORB 5 Min (nur leichte Tage, EFF)", Order = 86)]
        [OFT.Attributes.Parameter]
        public int OrbEffTage { get; set; } = 20;

        // ------------------------------------------------------------ Zustand
        private sealed class Klammer
        {
            public string Name = "";
            public int Richtung;
            public decimal Stop, Ziel;
            public Order? StopOrder, ZielOrder;
        }

        private readonly object _sync = new();
        private readonly TimeZoneInfo _ny = FindeNewYork();
        private int _letzteFertige = -1;
        private int _ersteLive = int.MaxValue;
        private int _ausRthBar = -1;

        private DateTime _tag = DateTime.MinValue;
        private bool _rthHeute;
        private decimal _hHeute, _lHeute;
        private readonly Queue<decimal> _spannen = new();
        private bool _werteOk;
        private decimal _atr, _vH, _vL, _vC;
        private bool _vCOk;

        private decimal _rO;
        private bool _rODa, _beruehrtH, _beruehrtL, _gesperrt;
        private int _nA;
        private decimal _tagRealisiert, _tagPunkte;
        private decimal _tagIbsRealisiert;                                      // fuer den Konsistenz-Deckel (IBS zaehlt mit)
        private bool _deckelErreicht, _notAusGem;
        private readonly HashSet<Order> _selbstGestrichen = new();             // vom Bot selbst gestrichene Orders
        private bool _bLongHand, _bShortHand;                                  // B-Order von Hand geloescht -> heute nicht neu setzen
        private int _flatZaehler;
        private DateTime _dateiZeit = DateTime.MinValue, _fremdZeit = DateTime.MinValue;
        private decimal _dateiWert = decimal.MinValue, _fremdWert;
        private decimal _rgH, _rgL;
        private int _rgN;
        private decimal _tradeMenge;
        private bool _liveGemeldet;
        // IBS-Folgetag
        private decimal _cHeute;
        private decimal? _ibsV;
        private decimal _rsG, _rsV;
        private decimal? _rsLetzt;
        private int _rsN;
        private decimal? _rsiVorgabe;
        private decimal _ibsPos, _ibsAvg;
        private readonly HashSet<Order> _ibsOrders = new();
        // Vor-Eroeffnung (Kern A) und ORB 5 Min
        private decimal _o900;
        private bool _o900Da, _orbErste;
        private decimal _orbO, _orbC, _orbV;
        private int _orbN;
        private readonly Queue<decimal> _effHist = new();
        private int _rthN;                                                     // RTH-Kerzen heute (ORB-ATR nur aus vollen Tagen, wie r972)
        private readonly Queue<decimal> _spannenVoll = new();
        private decimal _atrVoll;
        private bool _atrVollOk;
        private decimal _orbPos, _orbAvg, _tagOrbRealisiert;
        private readonly HashSet<Order> _orbOrders = new();

        private readonly Dictionary<Order, Klammer> _einstiege = new();   // Einstieg -> Klammer (Stop/Ziel erst nach Fuellung)
        private readonly Dictionary<Order, Klammer> _ausstiege = new();   // Stop-/Ziel-Order -> Klammer
        private readonly HashSet<Order> _meine = new();
        private Order? _bLong, _bShort;
        private decimal _buchPos, _buchAvg;

        // ------------------------------------------------------------ ATAS-Einstiegspunkte
        protected override void OnStarted()
        {
            base.OnStarted();
            lock (_sync)
            {
                Log($"Gestartet | Handel {(HandelAktiv ? "AKTIV" : "aus (nur Log)")} | Stop A {(AStopRange ? $"Range {RangeVon}-{RangeBis} (V2)" : $"{AStop} x ATR (Fassung 5)")} | " +
                    (FestesRisiko ? $"festes Risiko {RisikoJeTrade} $ je Trade (max. {MaxKontrakte})" : $"A {(AVorFilter ? $"{AKontrakteJa}/{AKontrakteNein} nach Vor-Eroeffnung ab {AVorVon}" : AKontrakte.ToString())} / B {BKontrakte} Kontrakte") +
                    $" | ORB {(OrbAktiv ? $"an ({OrbKontrakte} Kontrakt(e), Koerper > {OrbKoerper} ATR, Stop {OrbStop} ATR, Ziel {OrbZiel}R{(OrbNurEff ? $", nur EFF > Mittel {OrbEffTage} Tage" : "")})" : "aus")}" +
                    $" | Tagessperre {TagessperrePunkte} Pkt je Kontrakt | {(EinePosition ? "nur eine Position" : "gleiche Richtung erlaubt")}" +
                    $" | IBS {(IbsAktiv ? $"an ({IbsKontrakte} Kontrakt(e), IBS < {IbsGrenze}, RSI{RsiLaenge} < {RsiGrenze}, Stop {IbsStopProzent} %)" : "aus")}");
                if (CurrentPosition != 0)
                    Log($"ACHTUNG: Konto hat schon Position {CurrentPosition}. Der Bot verwaltet nur seine eigenen Trades.");
            }
        }

        protected override void OnStopping()
        {
            lock (_sync)
            {
                StreicheB(0);
                if (_buchPos != 0 || _ibsPos != 0 || _orbPos != 0)
                    Log("Strategie gestoppt - offene Position bleibt mit Stop/Ziel beim Broker liegen.");
            }
            base.OnStopping();
        }

        protected override void OnCalculate(int bar, decimal value)
        {
            lock (_sync)
            {
                try
                {
                    bool letzte = bar == CurrentBar - 1;
                    for (int k = _letzteFertige + 1; k < bar; k++)            // jede fertige Kerze genau einmal
                        Fertig(k, letzte);
                    if (!letzte)
                        return;
                    if (_ersteLive == int.MaxValue)
                        _ersteLive = bar;                                     // Kerzen, die ab jetzt schliessen, sind live
                    if (CanProcess(bar))
                        LiveTick(bar);
                }
                catch (Exception ex)
                {
                    this.LogError("KernIBS OnCalculate", ex);
                }
            }
        }

        protected override void OnNewMyTrade(MyTrade myTrade)
        {
            base.OnNewMyTrade(myTrade);
            lock (_sync)
            {
                if (myTrade.Order == null || !_meine.Contains(myTrade.Order))
                    return;
                decimal q = myTrade.OrderDirection == OrderDirections.Buy ? myTrade.Volume : -myTrade.Volume;
                if (_ibsOrders.Contains(myTrade.Order)) BuchenTeil("IBS", q, myTrade.Price, ref _ibsPos, ref _ibsAvg, ref _tagIbsRealisiert, ref _bildPnlIbs);
                else if (_orbOrders.Contains(myTrade.Order)) BuchenTeil("ORB", q, myTrade.Price, ref _orbPos, ref _orbAvg, ref _tagOrbRealisiert, ref _bildPnlOrb);
                else Buchen(q, myTrade.Price);
            }
        }

        protected override void OnOrderChanged(Order order)
        {
            base.OnOrderChanged(order);
            lock (_sync)
            {
                try
                {
                    BeiOrderAenderung(order);
                }
                catch (Exception ex)
                {
                    this.LogError("KernIBS OnOrderChanged", ex);
                }
            }
        }

        protected override void OnOrderRegisterFailed(Order order, string message)
        {
            base.OnOrderRegisterFailed(order, message);
            lock (_sync)
            {
                if (_einstiege.Remove(order))
                {
                    Log($"{order.Comment}: abgelehnt ({message})");
                    if (order == _bLong) _bLong = null;
                    if (order == _bShort) _bShort = null;
                }
                else if (_ausstiege.Remove(order))
                {
                    Log($"{order.Comment}: abgelehnt ({message}) - Position ohne Schutz -> schliessen");
                    AllesSchliessen("Schutz-Order abgelehnt");
                }
            }
        }

        // ------------------------------------------------------------ fertige Kerze (wie Pine auf 1-Min-Chart)
        private void Fertig(int k, bool letzte)
        {
            _letzteFertige = k;
            var c = GetCandle(k);
            DateTime ny = NachNY(c.Time);
            int m = ny.Hour * 60 + ny.Minute;
            int ende = m + Math.Max(1, KerzenMinuten);
            if (ny.Date != _tag)
                NeuerTag(ny.Date);
            bool live = letzte && k >= _ersteLive && CanProcess(CurrentBar - 1);
            if (live && !_liveGemeldet) { _liveGemeldet = true; Log($"Erste Live-Kerze {ny:yyyy-MM-dd HH:mm} NY - ab jetzt werden Orders gesendet (Handel {(HandelAktiv ? "AKTIV" : "aus")})"); }
            if (live) Abgleich();
            bool werktag = ny.DayOfWeek != DayOfWeek.Saturday && ny.DayOfWeek != DayOfWeek.Sunday;
            bool feiertag = !string.IsNullOrWhiteSpace(Feiertage) && Feiertage.Contains(ny.Date.ToString("yyyy-MM-dd"));
            int bBis = HHMM(BBis, 720), aus = HHMM(Ausstieg, 955);

            bool rth = m >= 570 && m < 960;
            if (rth)
            {
                if (!_rthHeute) { _hHeute = c.High; _lHeute = c.Low; _rthHeute = true; }
                else { _hHeute = Math.Max(_hHeute, c.High); _lHeute = Math.Min(_lHeute, c.Low); }
                if (!_rODa) { _rO = c.Open; _rODa = true; }
                _cHeute = c.Close;
                _rthN++;
            }
            if (m >= HHMM(RangeVon, 555) && m < HHMM(RangeBis, 570))           // Vor-Eroeffnungs-Range (nur fuer Stop A = Range)
            {
                if (_rgN == 0) { _rgH = c.High; _rgL = c.Low; }
                else { _rgH = Math.Max(_rgH, c.High); _rgL = Math.Min(_rgL, c.Low); }
                _rgN++;
            }
            if (!_o900Da && m >= HHMM(AVorVon, 540) && m < 570) { _o900 = c.Open; _o900Da = true; }   // Vor-Eroeffnung fuer Kern A
            if (m >= 570 && m < 575)                                           // ORB-Fenster 09:30-09:34 (Koerper und Volumen)
            {
                if (_orbN == 0) { _orbO = c.Open; _orbErste = m == 570; _orbV = 0m; }
                _orbC = c.Close; _orbV += c.Volume; _orbN++;
            }
            if (m < 575 && ende >= 575)
                OrbPruefen(c, ny, live, werktag, feiertag);

            // A: Kerze, in deren Schluss 09:30 + Messfenster liegt -> Einstieg zur naechsten Eroeffnung
            if (AAktiv && werktag && _werteOk && _rODa && !_gesperrt && _nA < 1 && m < 570 + AMinuten && ende >= 570 + AMinuten)
            {
                decimal mv = c.Close - _rO;
                if (Math.Abs(mv) > ASchwelle * _atr)
                {
                    int d = mv > 0 ? 1 : -1;
                    decimal R = AStop * _atr;
                    bool rOk = true;
                    if (AStopRange)
                    {
                        rOk = _rgN >= Math.Max(1, 5 / Math.Max(1, KerzenMinuten));
                        if (rOk) R = d > 0 ? c.Close - _rgL : _rgH - c.Close;     // Stop = Gegenseite der Range
                        else Log($"A {ny:yyyy-MM-dd}: zu wenige Kerzen in der Range {RangeVon}-{RangeBis} -> heute kein A");
                    }
                    if (rOk && R >= StopMin && R <= StopMax && Frei(d))
                    {
                        _nA++;
                        decimal sl = Runden(c.Close - d * R), tp = AZiel > 0 ? Runden(c.Close + d * AZiel * R) : 0m;
                        int festA = AKontrakte; string vorTxt = "";
                        if (AVorFilter)                                       // r973: Vor-Eroeffnung in Signalrichtung -> 3, sonst 1
                        {
                            bool best = _o900Da && Math.Sign(_rO - _o900) == d;
                            festA = best ? AKontrakteJa : AKontrakteNein;
                            vorTxt = _o900Da ? $" | Vor-Eroeffnung {_o900} -> {_rO} {(best ? "in" : "gegen/ohne")} Signalrichtung" : " | Vor-Eroeffnung fehlt";
                        }
                        int menge = Menge(festA, Math.Abs(c.Close - sl));            // Risiko aus der gerundeten Stopweite
                        Log($"A-Signal {(d > 0 ? "LONG" : "SHORT")} {ny:yyyy-MM-dd HH:mm} Bewegung {mv} > {ASchwelle * _atr:F1}, Stop {sl} ({Math.Abs(c.Close - sl):F2} Pkt), Ziel {tp}, {menge} Kontrakte{vorTxt}");
                        if (live && !feiertag)
                            Einstieg("KernA", d, menge, sl, tp);
                        else if (!live)
                            Log("A-Signal auf einer Verlaufs-Kerze (nicht live) - nicht gehandelt");
                        else
                            Log("A-Signal an einem Feiertag/Halbtag - nicht gehandelt");
                    }
                    else if (rOk)
                        Log($"A {ny:yyyy-MM-dd}: Bewegung {mv} > Schwelle {ASchwelle * _atr:F1}, aber " +
                            (R < StopMin || R > StopMax ? $"Stop {R:F1} Pkt ausserhalb {StopMin}-{StopMax} -> heute kein A"
                                                        : "eigene Position/Order offen (oder IBS long bei Short) -> kein A"));
                }
                else
                    Log($"A {ny:yyyy-MM-dd}: Bewegung 09:30-09:{30 + AMinuten:00} = {mv} Pkt, Schwelle {ASchwelle * _atr:F1} -> heute kein A");
            }
            else if (AAktiv && werktag && !_werteOk && m < 570 + AMinuten && ende >= 570 + AMinuten)
                Log($"A {ny:yyyy-MM-dd}: ATR/Vortag fehlen (zu wenig Verlauf) -> kein A");

            // IBS-Folgetag: Kerze, in deren Schluss 09:30 liegt (09:29) -> Kauf zur 09:30-Eroeffnung (vor den B-Orders, damit
            // an einem IBS-Tag keine B-Short-Order entsteht)
            if (IbsAktiv && werktag && m < 570 && ende >= 570)
            {
                decimal? rsi = RsiJetzt(out string quelle);
                bool ok = !feiertag && _ibsV.HasValue && _ibsV.Value < IbsGrenze && rsi.HasValue && rsi.Value < RsiGrenze
                          && _ibsPos == 0 && !IbsWartet() && _buchPos == 0 && !_deckelErreicht;
                decimal slI = Runden(c.Close * (1m - IbsStopProzent / 100m));
                Log($"IBS {ny:yyyy-MM-dd}: IBS Vortag {(_ibsV.HasValue ? _ibsV.Value.ToString("F2") : "fehlt")} | RSI{RsiLaenge} " +
                    $"{(rsi.HasValue ? rsi.Value.ToString("F1") + " (" + quelle + ")" : "fehlt (mehr Verlauf laden oder 'RSI von Hand')")}" +
                    $"{(feiertag ? " | heute kein Handel" : "")} -> {(ok ? $"KAUF {IbsKontrakte} Kontrakt(e), Not-Stop {slI} - keine Kern-Shorts, solange IBS offen" : "kein IBS-Trade")}");
                if (ok)
                {
                    if (live) EinstiegTeil("IBS", 1, IbsKontrakte, slI, 0m);
                    else Log("IBS-Signal auf einer Verlaufs-Kerze (nicht live) - nicht gehandelt");
                }
                _ibsV = null;
            }

            // B: Vor-Pruefung 09:29, Beruehrungen im Fenster (Ausbruch in DERSELBEN Kerze oder gar nicht), Orders fuer die naechste Kerze
            if (_werteOk)
            {
                if (m < 570 && ende >= 570) { if (c.Close >= _vH) _beruehrtH = true; if (c.Close <= _vL) _beruehrtL = true; }
                if (m >= 570 && m < bBis) { if (c.High >= _vH) _beruehrtH = true; if (c.Low <= _vL) _beruehrtL = true; }
            }
            bool fernH = BAbstand <= 0 || !_vCOk || _vH - _vC >= BAbstand * _atr, fernL = BAbstand <= 0 || !_vCOk || _vC - _vL >= BAbstand * _atr;   // r804 H1
            if (BAktiv && werktag && m < 570 && ende >= 570)                    // Tagesstatus B (warum Orders liegen oder nicht)
                Log($"B {ny:yyyy-MM-dd}: " + (!_werteOk ? "ATR/Vortag fehlen (zu wenig Verlauf) -> kein B" : feiertag ? "Feiertag/Halbtag -> kein B" : _gesperrt ? "Tagessperre -> kein B" :
                    $"Vortageshoch {_vH}" + (_beruehrtH ? " schon vor 09:30 erreicht -> heute kein B long" : !fernH ? $" nur {_vH - _vC:F1} ueber Vortagesschluss (< {BAbstand * _atr:F1}, Abstand-Filter) -> heute kein B long" : $" -> Kauf-Stop {_vH + Tick()} bis {BBis}") +
                    $" | Vortagestief {_vL}" + (_beruehrtL ? " schon vor 09:30 erreicht -> heute kein B short" : !fernL ? $" nur {_vC - _vL:F1} unter Vortagesschluss (< {BAbstand * _atr:F1}, Abstand-Filter) -> heute kein B short" : $" -> Verkaufs-Stop {_vL - Tick()} bis {BBis}") +
                    (HandelAktiv ? "" : " | Handel AUS -> keine Orders")));
            if (BAktiv && werktag && _werteOk && !feiertag && m < bBis && ende >= bBis)
                Log($"B {ny:yyyy-MM-dd}: Fenster zu ({BBis}) - Vortageshoch {(_beruehrtH ? "erreicht" : "nicht erreicht")}, Vortagestief {(_beruehrtL ? "erreicht" : "nicht erreicht")}");
            bool scharf = BAktiv && werktag && !feiertag && _werteOk && !_gesperrt && ende >= 570 && ende < bBis;
            if (live)
            {
                BOrder(1, scharf && fernH && !_beruehrtH && Frei(1));
                BOrder(-1, scharf && fernL && !_beruehrtL && Frei(-1));
            }

            // Zeitausstieg: Kerze, in der 15:55 liegt -> raus zur naechsten Eroeffnung
            if (live && m < aus && ende >= aus)
                AllesSchliessen("Zeitausstieg");
        }

        private void NeuerTag(DateTime datum)
        {
            if (_rthHeute)                                                     // Vortag abschliessen
            {
                _spannen.Enqueue(_hHeute - _lHeute);
                while (_spannen.Count > Math.Max(2, AtrTage)) _spannen.Dequeue();
                if (_rthN >= 300 / Math.Max(1, KerzenMinuten))                 // Halbtage (z. B. 24.12.) zaehlen fuer die ORB-ATR nicht
                {
                    _spannenVoll.Enqueue(_hHeute - _lHeute);
                    while (_spannenVoll.Count > Math.Max(2, AtrTage)) _spannenVoll.Dequeue();
                    _atrVollOk = _spannenVoll.Count == Math.Max(2, AtrTage);
                    if (_atrVollOk) { decimal sv = 0m; foreach (var x in _spannenVoll) sv += x; _atrVoll = sv / _spannenVoll.Count; }
                }
                _vH = _hHeute;
                _vL = _lHeute;
                _vC = _cHeute; _vCOk = true;
                _ibsV = _hHeute > _lHeute ? (_cHeute - _lHeute) / (_hHeute - _lHeute) : (decimal?)null;   // IBS des Kassa-Tages
                if (_rsLetzt.HasValue)                                         // RSI (Wilder) der Kassa-Schluesse, fortlaufend
                {
                    decimal dd = _cHeute - _rsLetzt.Value, up = dd > 0 ? dd : 0m, dn = dd < 0 ? -dd : 0m;
                    if (_rsN == 0) { _rsG = up; _rsV = dn; }
                    else { _rsG += (up - _rsG) / Math.Max(2, RsiLaenge); _rsV += (dn - _rsV) / Math.Max(2, RsiLaenge); }
                    _rsN++;
                }
                _rsLetzt = _cHeute;
                _rsiVorgabe = RsiVorgabe(_tag);
                _werteOk = _spannen.Count == Math.Max(2, AtrTage);
                if (_werteOk)
                {
                    decimal s = 0m;
                    foreach (var x in _spannen) s += x;
                    _atr = s / _spannen.Count;
                }
            }
            _tag = datum;
            _rthHeute = _rODa = _beruehrtH = _beruehrtL = _gesperrt = false;
            _nA = 0;
            _rgN = 0;
            _tagRealisiert = _tagPunkte = 0m;
            _tagIbsRealisiert = _tagOrbRealisiert = 0m;
            _o900Da = false; _orbN = 0; _rthN = 0;
            _deckelErreicht = _notAusGem = false;
            _bLongHand = _bShortHand = false;
            if (Vorgabe(datum, out decimal vAtr, out decimal vH, out decimal vL))   // Replay/Test: zu wenig Verlauf -> Werte vorgeben
            {
                _atr = vAtr; _vH = vH; _vL = vL; _werteOk = true; _vCOk = false;   // Vorgabe ohne Schlusskurs -> Abstand-Filter aus
                _atrVoll = vAtr; _atrVollOk = true;
                Log($"Vorgabe {datum:yyyy-MM-dd} (Replay/Test): ATR {_atr:F1}, Vortag Hoch {_vH} / Tief {_vL}");
            }
            if (_werteOk)
                Log($"Neuer Tag {datum:yyyy-MM-dd}: ATR {_atr:F1}, Vortag Hoch {_vH} / Tief {_vL}, A-Schwelle {ASchwelle * _atr:F1}, B-Stop {Math.Min(Math.Max(BStop * _atr, StopMin), StopMax):F1}");
            else if (datum.DayOfWeek != DayOfWeek.Saturday && datum.DayOfWeek != DayOfWeek.Sunday)
                Log($"Neuer Tag {datum:yyyy-MM-dd}: ATR noch nicht bereit ({_spannen.Count} von {Math.Max(2, AtrTage)} Tagen Verlauf) -> heute kein Handel. " +
                    "Mehr Verlauf laden oder im Replay 'Vorgaben' eintragen.");
        }

        // Vorgaben-Text: "2026-10-19=611.3/29350.25/29010.5; 2026-10-20=..." (Dezimalpunkt oder -komma)
        private bool Vorgabe(DateTime datum, out decimal atr, out decimal h, out decimal l)
        {
            atr = h = l = 0m;
            if (string.IsNullOrWhiteSpace(Vorgaben)) return false;
            foreach (var teil in Vorgaben.Split(';'))
            {
                var kv = teil.Split('=');
                if (kv.Length != 2 || kv[0].Trim() != datum.ToString("yyyy-MM-dd")) continue;
                var w = kv[1].Split('/');
                if (w.Length != 3) { Log($"Vorgabe {kv[0].Trim()} nicht lesbar (Format ATR/Hoch/Tief)"); return false; }
                var ci = System.Globalization.CultureInfo.InvariantCulture; var st = System.Globalization.NumberStyles.Float;
                if (decimal.TryParse(w[0].Trim().Replace(',', '.'), st, ci, out atr) && decimal.TryParse(w[1].Trim().Replace(',', '.'), st, ci, out h)
                    && decimal.TryParse(w[2].Trim().Replace(',', '.'), st, ci, out l) && atr > 0 && h > l) return true;
                Log($"Vorgabe {kv[0].Trim()} nicht lesbar (Zahlen pruefen)"); return false;
            }
            return false;
        }

        private void LiveTick(int bar)
        {
            var c = GetCandle(bar);
            DateTime ny = NachNY(c.Time);
            int m = ny.Hour * 60 + ny.Minute;
            DeckelPruefen(c.Close, ny);
            BildMit();
            if ((m >= 960 || m < 570) && bar != _ausRthBar && (_buchPos != 0 || _ibsPos != 0 || _orbPos != 0 || _ausstiege.Count > 0 || BAktivOrder()))
            {
                _ausRthBar = bar;                                              // z. B. verkuerzter Handelstag: nie ueber Nacht halten
                AllesSchliessen("ausserhalb RTH");
            }
            if (NotAus > 0 && _buchPos != 0)
            {
                decimal offen = (c.Close - _buchAvg) * _buchPos * DollarJePunkt;
                if (_tagRealisiert + offen <= -NotAus)
                {
                    _gesperrt = true;
                    AllesSchliessen("Not-Aus");
                }
            }
        }

        // ------------------------------------------------------------ Auftraege
        private bool Frei(int d)
        {
            if (d < 0 && IbsBlock()) return false;                            // IBS hat Vorrang: keine Kern-Shorts, solange IBS long ist
            bool wartend = false;
            foreach (var kv in _einstiege)
                if (kv.Key.Type == OrderTypes.Market && Satz(kv.Value.Name) == null) wartend = true;   // Kern-Markt-Einstieg noch nicht gefuellt
            if (_buchPos == 0 && !wartend) return true;
            if (EinePosition) return false;
            return _buchPos == 0 || Math.Sign(_buchPos) == d;
        }

        private static bool Aktiv(Order? o) => o != null && (o.State == OrderStates.Active || o.State == OrderStates.None);
        private bool BAktivOrder() => Aktiv(_bLong) || Aktiv(_bShort);

        private void StreicheB(int richtungNeu)                                // 0 = beide; sonst: eine Position -> beide, sonst Gegenrichtung
        {
            if (Aktiv(_bLong) && (richtungNeu == 0 || EinePosition || richtungNeu < 0)) Streiche(_bLong!);
            if (Aktiv(_bShort) && (richtungNeu == 0 || EinePosition || richtungNeu > 0)) Streiche(_bShort!);
        }

        private void Streiche(Order o)
        {
            _selbstGestrichen.Add(o);
            CancelOrder(o);
        }

        private void BOrder(int d, bool soll)
        {
            var akt = d > 0 ? _bLong : _bShort;
            if (!soll)
            {
                if (Aktiv(akt)) Streiche(akt!);
                return;
            }
            if (Aktiv(akt) || !HandelAktiv || (d > 0 ? _bLongHand : _bShortHand))
                return;
            decimal tick = Tick();
            decimal trig = d > 0 ? _vH + tick : _vL - tick;
            decimal RB = Math.Min(Math.Max(BStop * _atr, StopMin), StopMax);
            decimal sl = Runden(trig - d * RB), tp = Runden(trig + d * BZiel * RB);
            int menge = Menge(BKontrakte, Math.Abs(trig - sl));
            if (menge <= 0) return;
            decimal kurs = GetCandle(CurrentBar - 1).Close;
            if (d > 0 ? kurs >= trig : kurs <= trig)                           // Kurs schon jenseits (Luecke) -> wie Stop-Order: sofort Markt
            {
                if (d > 0) _beruehrtH = true; else _beruehrtL = true;
                Log($"B {(d > 0 ? "LONG" : "SHORT")}: Kurs {kurs} schon jenseits {trig} -> Markt");
                Einstieg("KernB", d, menge, sl, tp);
                return;
            }
            var o = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell,
                Type = OrderTypes.Stop,
                TriggerPrice = trig,
                QuantityToFill = menge,
                Comment = "KernB Einstieg"
            };
            _einstiege[o] = new Klammer { Name = "KernB", Richtung = d, Stop = sl, Ziel = tp };
            _meine.Add(o);
            if (d > 0) _bLong = o; else _bShort = o;
            Log($"B {(d > 0 ? "LONG" : "SHORT")}-Stop-Order {trig} (Stop {sl}, Ziel {tp}, {menge} Kontrakte)");
            OpenOrder(o);
        }

        private void Einstieg(string name, int d, int menge, decimal sl, decimal tp)
        {
            if (!HandelAktiv) { Log($"{name}: Handel aus - nur Signal."); return; }
            if (menge <= 0) return;
            StreicheB(d);
            var o = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell,
                Type = OrderTypes.Market,
                QuantityToFill = menge,
                Comment = name + " Einstieg"
            };
            _einstiege[o] = new Klammer { Name = name, Richtung = d, Stop = sl, Ziel = tp };
            _meine.Add(o);
            OpenOrder(o);
        }

        private void BeiOrderAenderung(Order order)
        {
            if (_einstiege.TryGetValue(order, out var kl))
            {
                if (order.State == OrderStates.Done && !order.Canceled) { _einstiege.Remove(order); NachEinstieg(kl, order); }
                else if (order.State == OrderStates.Done || order.State == OrderStates.Failed)
                {
                    _einstiege.Remove(order);
                    if (order.Canceled && !_selbstGestrichen.Contains(order) && kl.Name == "KernB")
                    {
                        if (kl.Richtung > 0) _bLongHand = true; else _bShortHand = true;
                        Log($"B-{(kl.Richtung > 0 ? "Long" : "Short")}-Order von Hand geloescht -> heute auf dieser Seite keine neue B-Order");
                    }
                }
                return;
            }
            if (_ausstiege.TryGetValue(order, out var k2))
            {
                if (order.State == OrderStates.Done && !order.Canceled)          // Stop oder Ziel gefuellt -> Partner streichen
                {
                    _ausstiege.Remove(order);
                    var partner = order == k2.StopOrder ? k2.ZielOrder : k2.StopOrder;
                    if (partner != null && _ausstiege.Remove(partner) && Aktiv(partner)) Streiche(partner);
                    Log($"{order.Comment} gefuellt");
                }
                else if (order.State == OrderStates.Done || order.State == OrderStates.Failed)
                {
                    _ausstiege.Remove(order);
                    if (order.Canceled && !_selbstGestrichen.Contains(order))
                        Log($"ACHTUNG: {order.Comment} von Hand geloescht - die Position hat jetzt keinen Schutz durch den Bot (Zeitausstieg 15:55 bleibt)");
                }
            }
        }

        private void NachEinstieg(Klammer kl, Order einstieg)
        {
            var satz = Satz(kl.Name);                                          // null = Kern, sonst eigener Teil (IBS/ORB)
            string teil = satz == null ? "Kern" : kl.Name;
            if (satz == null) StreicheB(kl.Richtung);
            if (kl.Name == "KernB") { if (kl.Richtung > 0) _beruehrtH = true; else _beruehrtL = true; }
            decimal menge = einstieg.QuantityToFill;
            decimal kurs = GetCandle(CurrentBar - 1).Close;
            decimal einPx = teil == "IBS" ? _ibsAvg : teil == "ORB" ? _orbAvg : _buchAvg;
            BildNeu(kl.Name, kl.Richtung, menge, einPx > 0 ? einPx : kurs, kl.Stop, kl.Ziel, teil);
            bool stopDurch = kl.Richtung > 0 ? kurs <= kl.Stop : kurs >= kl.Stop;
            bool zielDurch = kl.Ziel > 0 && (kl.Richtung > 0 ? kurs >= kl.Ziel : kurs <= kl.Ziel);
            if (stopDurch || zielDurch)
            {
                Markt(-kl.Richtung, menge, kl.Name + (stopDurch ? " Stop" : " Ziel") + " (Luecke)", teil);
                return;
            }
            var stop = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = kl.Richtung > 0 ? OrderDirections.Sell : OrderDirections.Buy,
                Type = OrderTypes.Stop,
                TriggerPrice = kl.Stop,
                QuantityToFill = menge,
                Comment = kl.Name + " Stop"
            };
            kl.StopOrder = stop;
            _ausstiege[stop] = kl;
            _meine.Add(stop);
            satz?.Add(stop);
            OpenOrder(stop);
            if (kl.Ziel > 0 && _ausstiege.ContainsKey(stop))
            {
                var ziel = new Order
                {
                    Portfolio = Portfolio,
                    Security = Security,
                    Direction = kl.Richtung > 0 ? OrderDirections.Sell : OrderDirections.Buy,
                    Type = OrderTypes.Limit,
                    Price = kl.Ziel,
                    QuantityToFill = menge,
                    Comment = kl.Name + " Ziel"
                };
                kl.ZielOrder = ziel;
                _ausstiege[ziel] = kl;
                _meine.Add(ziel);
                satz?.Add(ziel);
                OpenOrder(ziel);
            }
        }

        private HashSet<Order>? Satz(string teil) => teil == "IBS" ? _ibsOrders : teil == "ORB" ? _orbOrders : null;

        private void Markt(int d, decimal menge, string kommentar, string teil = "Kern")
        {
            if (menge <= 0) return;
            var o = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell,
                Type = OrderTypes.Market,
                QuantityToFill = menge,
                Comment = kommentar
            };
            _meine.Add(o);
            Satz(teil)?.Add(o);
            OpenOrder(o);
        }

        private void AllesSchliessen(string grund)
        {
            foreach (var o in new List<Order>(_ausstiege.Keys))
                if (Aktiv(o)) Streiche(o);
            _ausstiege.Clear();
            StreicheB(0);
            decimal soll = _buchPos + _ibsPos + _orbPos, ist = CurrentPosition;
            if (soll != 0 && (ist == 0 || Math.Sign(ist) != Math.Sign(soll)))    // Konto passt nicht zur eigenen Buchfuehrung
            {
                Log($"{grund}: Konto zeigt Position {ist}, Bot rechnete mit {soll} -> NICHTS gesendet (sonst entstuende eine neue Gegenposition)");
                return;
            }
            // Konto == Summe der Teile -> jeden Teil ganz schliessen (auch gegenlaeufige Teile, z. B. ORB long + Kern short);
            // sonst nie mehr schliessen, als im Konto liegt
            bool passt = ist == soll;
            decimal rest = Math.Abs(ist);
            SchliesseTeil(grund, "", _buchPos, ref rest, passt, "Kern");
            SchliesseTeil(grund, " (IBS)", _ibsPos, ref rest, passt, "IBS");
            SchliesseTeil(grund, " (ORB)", _orbPos, ref rest, passt, "ORB");
        }

        private void SchliesseTeil(string grund, string zusatz, decimal pos, ref decimal rest, bool passt, string teil)
        {
            if (pos == 0) return;
            decimal q = passt ? Math.Abs(pos) : Math.Min(Math.Abs(pos), rest);
            rest = Math.Max(0m, rest - q);
            Log($"{grund}: schliesse{zusatz} {Math.Sign(pos) * q}" + (q < Math.Abs(pos) ? $" (Bot rechnete mit {pos})" : ""));
            Markt(-Math.Sign(pos), q, grund + zusatz, teil);
        }

        // Position ausserhalb des Bots geschlossen (z. B. ATAS-SL/TP-Vorlage, Hand)? -> eigene Stop/Ziel-Orders streichen
        private void Abgleich()
        {
            decimal soll = _buchPos + _ibsPos + _orbPos;
            bool marktOffen = false;
            foreach (var o in _meine)
                if (o.Type == OrderTypes.Market && Aktiv(o)) { marktOffen = true; break; }
            _flatZaehler = soll != 0 && CurrentPosition == 0 && !marktOffen ? _flatZaehler + 1 : 0;
            if (_flatZaehler < 2) return;                                      // 2 fertige Kerzen in Folge flat -> keine Verzoegerung
            Log($"ACHTUNG: Konto ist flat, der Bot rechnete mit {soll} -> Position wurde ausserhalb des Bots geschlossen " +
                "(ATAS-SL/TP-Vorlage im Chart Trader/DOM ausschalten!). Eigene Stop/Ziel-Orders werden gestrichen.");
            foreach (var o in new List<Order>(_ausstiege.Keys))
                if (Aktiv(o)) Streiche(o);
            _ausstiege.Clear();
            _buchPos = 0m; _buchAvg = 0m; _tradeMenge = 0m; _ibsPos = 0m; _ibsAvg = 0m; _orbPos = 0m; _orbAvg = 0m;
            _flatZaehler = 0;
        }

        // ------------------------------------------------------------ Lucid-Eval: Konsistenz-Deckel (gemeinsam mit dem Gold-Bot)
        private void DeckelPruefen(decimal kurs, DateTime ny)
        {
            decimal offen = (_buchPos != 0 ? (kurs - _buchAvg) * _buchPos * DollarJePunkt : 0m) + (_ibsPos != 0 ? (kurs - _ibsAvg) * _ibsPos * DollarJePunkt : 0m)
                          + (_orbPos != 0 ? (kurs - _orbAvg) * _orbPos * DollarJePunkt : 0m);
            decimal eigen = _tagRealisiert + _tagIbsRealisiert + _tagOrbRealisiert + offen;
            string tag = ny.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            TagDateiSchreiben(tag, eigen);                                     // immer schreiben: der Gold-Bot braucht den Wert auch bei Deckel 0 (Not-Aus)
            decimal fremd = (DeckelGemeinsam || NotAusGemeinsam > 0) ? TagDateiLesen("GNF", tag) : 0m;
            if (NotAusGemeinsam > 0 && !_notAusGem && eigen + fremd <= -NotAusGemeinsam)
            {
                _notAusGem = _gesperrt = _deckelErreicht = true;               // _deckelErreicht sperrt auch das IBS-Modul
                Log($"Not-Aus gemeinsam: Tagesergebnis {eigen + fremd:F0} $ (MNQ {eigen:F0} + Gold {fremd:F0}) <= -{NotAusGemeinsam:F0} $ -> alles schliessen, heute keine neuen Trades");
                AllesSchliessen("Not-Aus gemeinsam");
                return;
            }
            if (!DeckelGemeinsam) fremd = 0m;
            if (TagesDeckel <= 0 || _deckelErreicht || eigen + fremd < TagesDeckel) return;
            _deckelErreicht = true;
            _gesperrt = true;
            Log($"Konsistenz-Deckel: Tagesgewinn {eigen + fremd:F0} $ (MNQ {eigen:F0} + Gold {fremd:F0}) >= {TagesDeckel:F0} $ -> alles schliessen, heute keine neuen Trades");
            AllesSchliessen("Konsistenz-Deckel");
        }

        private string TagDatei(string bot)
        {
            string konto = Portfolio?.AccountID ?? "ohne";
            var sb = new System.Text.StringBuilder();
            foreach (char ch in konto) sb.Append(char.IsLetterOrDigit(ch) || ch == '-' ? ch : '_');
            string docs = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
            if (string.IsNullOrEmpty(docs)) docs = Path.GetTempPath();
            return Path.Combine(docs, "ATAS", $"Tagesgewinn_{bot}_{sb}.txt");
        }

        private void TagDateiSchreiben(string tag, decimal wert)
        {
            if (Math.Abs(wert - _dateiWert) < 5m && (DateTime.UtcNow - _dateiZeit).TotalSeconds < 5) return;
            try
            {
                string p = TagDatei("KernIBS");
                Directory.CreateDirectory(Path.GetDirectoryName(p)!);
                File.WriteAllText(p, tag + ";" + wert.ToString(CultureInfo.InvariantCulture));
                _dateiWert = wert; _dateiZeit = DateTime.UtcNow;
            }
            catch { }
        }

        private decimal TagDateiLesen(string bot, string tag)
        {
            if ((DateTime.UtcNow - _fremdZeit).TotalSeconds < 2) return _fremdWert;
            _fremdZeit = DateTime.UtcNow; _fremdWert = 0m;
            try
            {
                string p = TagDatei(bot);
                if (File.Exists(p))
                {
                    var t = File.ReadAllText(p).Split(';');
                    if (t.Length == 2 && t[0] == tag) _fremdWert = decimal.Parse(t[1], CultureInfo.InvariantCulture);
                }
            }
            catch { }
            return _fremdWert;
        }

        // ------------------------------------------------------------ IBS-Folgetag
        private bool IbsWartet() => Wartet("IBS");

        private bool Wartet(string name)
        {
            foreach (var kv in _einstiege)
                if (kv.Value.Name == name) return true;
            return false;
        }

        private bool IbsBlock() => _ibsPos != 0 || IbsWartet();

        private decimal? RsiJetzt(out string quelle)
        {
            quelle = "";
            if (_rsiVorgabe.HasValue) { quelle = "Vorgabe"; return _rsiVorgabe; }
            if (_rsN >= Math.Max(2, RsiLaenge)) { quelle = "Chart"; return _rsV == 0 ? 100m : 100m - 100m / (1m + _rsG / _rsV); }
            if (RsiHand > 0) { quelle = "von Hand"; return RsiHand; }
            return null;
        }

        private decimal? RsiVorgabe(DateTime datum)                         // "2026-11-27=38.5; 2026-11-30=41,2"
        {
            if (string.IsNullOrWhiteSpace(IbsVorgaben)) return null;
            foreach (var teil in IbsVorgaben.Split(';'))
            {
                var kv = teil.Split('=');
                if (kv.Length != 2 || kv[0].Trim() != datum.ToString("yyyy-MM-dd")) continue;
                if (decimal.TryParse(kv[1].Trim().Replace(',', '.'), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out decimal r) && r >= 0 && r <= 100)
                    return r;
                Log($"IBS-Vorgabe {kv[0].Trim()} nicht lesbar (Zahl 0-100)");
            }
            return null;
        }

        // Einstieg fuer einen eigenen Teil (IBS oder ORB) mit eigener Buchfuehrung; Stop/Ziel folgen nach der Fuellung
        private void EinstiegTeil(string name, int d, int menge, decimal sl, decimal tp)
        {
            if (!HandelAktiv) { Log($"{name}: Handel aus - nur Signal."); return; }
            if (menge <= 0) return;
            if (name == "IBS" && Aktiv(_bShort)) Streiche(_bShort!);       // Vorrang: keine Kern-Short-Order neben IBS
            var o = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell,
                Type = OrderTypes.Market,
                QuantityToFill = menge,
                Comment = name + " Einstieg"
            };
            _einstiege[o] = new Klammer { Name = name, Richtung = d, Stop = sl, Ziel = tp };
            _meine.Add(o);
            Satz(name)!.Add(o);
            OpenOrder(o);
        }

        // ------------------------------------------------------------ ORB 5 Min (r972/r973): Kerze, in deren Schluss 09:35 liegt
        private void OrbPruefen(IndicatorCandle c, DateTime ny, bool live, bool werktag, bool feiertag)
        {
            bool daten = _orbErste && _orbN >= Math.Max(1, 4 / Math.Max(1, KerzenMinuten));
            decimal body = _orbC - _orbO;
            decimal? effRel = null;
            if (daten && _orbV > 0)                                            // EFF = |Koerper| / Volumen, relativ zum Mittel der Vortage
            {
                decimal eff = Math.Abs(body) / _orbV;
                int n = Math.Max(2, OrbEffTage);
                if (_effHist.Count >= Math.Max(1, n * 3 / 4))
                {
                    decimal s = 0m;
                    foreach (var x in _effHist) s += x;
                    decimal mittel = s / _effHist.Count;
                    if (mittel > 0) effRel = eff / mittel;
                }
                _effHist.Enqueue(eff);
                while (_effHist.Count > n) _effHist.Dequeue();
            }
            if (!OrbAktiv || !werktag) return;
            if (!_atrVollOk || !daten) { Log($"ORB {ny:yyyy-MM-dd}: {(!_atrVollOk ? "ATR fehlt (zu wenig volle Tage Verlauf)" : "Kerzen 09:30-09:34 fehlen")} -> kein ORB"); return; }
            string effTxt = effRel.HasValue ? $"EFF {effRel.Value:F2} x Mittel" : "EFF fehlt (zu wenig Verlauf/Volumen)";
            if (Math.Abs(body) <= OrbKoerper * _atrVoll) { Log($"ORB {ny:yyyy-MM-dd}: Koerper {body} <= {OrbKoerper * _atrVoll:F1} ({effTxt}) -> kein ORB"); return; }
            if (OrbNurEff && !(effRel.HasValue && effRel.Value > 1m)) { Log($"ORB {ny:yyyy-MM-dd}: Koerper {body}, {effTxt} -> kein leichter Tag, kein ORB"); return; }
            int d = body > 0 ? 1 : -1;
            decimal R = OrbStop * _atrVoll;
            decimal sl = Runden(c.Close - d * R), tp = OrbZiel > 0 ? Runden(c.Close + d * OrbZiel * R) : 0m;
            bool frei = _orbPos == 0 && !Wartet("ORB") && !_deckelErreicht;
            Log($"ORB-Signal {(d > 0 ? "LONG" : "SHORT")} {ny:yyyy-MM-dd HH:mm}: Koerper {body} > {OrbKoerper * _atrVoll:F1}, {effTxt}, Stop {sl}, Ziel {tp}, {OrbKontrakte} Kontrakt(e)" +
                (feiertag ? " | Feiertag/Halbtag -> nicht gehandelt" : !frei ? " | ORB offen oder Deckel/Not-Aus -> nicht gehandelt" : !live ? " | Verlaufs-Kerze (nicht live) -> nicht gehandelt" : ""));
            if (live && frei && !feiertag && R > 0)
                EinstiegTeil("ORB", d, OrbKontrakte, sl, tp);
        }


        // ------------------------------------------------------------ Chart: Trade mit Einstieg (grau), Stop (rot), Ziel (gruen) und Ergebnis einzeichnen
        // Nur Anzeige: jeder Fehler beim Zeichnen wird geschluckt und darf den Handel nie stoeren.
        private sealed class Bild { public TrendLine? E, S, Z; public string Teil = ""; }
        private readonly List<Bild> _bilder = new();
        private readonly Queue<(TrendLine? L, string? T)> _gezeichnet = new();
        private decimal _bildPnl, _bildPnlIbs, _bildPnlOrb;

        private void BildNeu(string name, int d, decimal menge, decimal ein, decimal sl, decimal tp, string teil)
        {
            if (!Zeichnen) return;
            try
            {
                int b = CurrentBar - 1;
                var x = new Bild { Teil = teil };
                x.E = Linie(b, ein, System.Drawing.Color.Silver, System.Drawing.Drawing2D.DashStyle.Dash);
                if (sl > 0) x.S = Linie(b, sl, System.Drawing.Color.Red, System.Drawing.Drawing2D.DashStyle.Solid);
                if (tp > 0) x.Z = Linie(b, tp, System.Drawing.Color.LimeGreen, System.Drawing.Drawing2D.DashStyle.Solid);
                Schrift($"{name}_{b}", $"{name} {(d > 0 ? "LONG" : "SHORT")} {menge} @ {ein}" + (sl > 0 ? $" | SL {sl}" : "") + (tp > 0 ? $" | TP {tp}" : ""),
                        d < 0, b, ein, System.Drawing.Color.White);
                _bilder.Add(x);
            }
            catch { }
        }

        private void BildMit()                                                // offene Trades: Linien bis zur aktuellen Kerze verlaengern
        {
            if (_bilder.Count == 0) return;
            try { foreach (var x in _bilder) foreach (var l in new[] { x.E, x.S, x.Z }) if (l != null) l.SecondBar = CurrentBar - 1; }
            catch { }
        }

        private void BildEnde(string teil, decimal pnl, decimal px)
        {
            try
            {
                BildMit();
                bool offen = false;
                foreach (var x in _bilder) if (x.Teil == teil) offen = true;
                if (!offen) return;
                _bilder.RemoveAll(x => x.Teil == teil);
                Schrift($"Erg_{CurrentBar}_{teil}",$"{(pnl >= 0 ? "+" : "")}{pnl:F0} $", pnl < 0, CurrentBar - 1, px,
                        pnl >= 0 ? System.Drawing.Color.LimeGreen : System.Drawing.Color.Red);
            }
            catch { }
        }

        private TrendLine Linie(int bar, decimal preis, System.Drawing.Color farbe, System.Drawing.Drawing2D.DashStyle stil)
        {
            var l = new TrendLine(bar, preis, bar + 1, preis, new System.Drawing.Pen(farbe, 2f) { DashStyle = stil });
            TrendLines.Add(l);
            Merken(l, null);
            return l;
        }

        private void Schrift(string tag, string text, bool oben, int bar, decimal preis, System.Drawing.Color farbe)
        {
            AddText(tag, text, oben, bar, preis, farbe, System.Drawing.Color.Transparent, System.Drawing.Color.Transparent, 9f, DrawingText.TextAlign.Left, false);
            Merken(null, tag);
        }

        private void Merken(TrendLine? l, string? t)                         // hoechstens ~80 Trades im Chart, aelteste zuerst weg
        {
            _gezeichnet.Enqueue((l, t));
            while (_gezeichnet.Count > 400)
            {
                var (al, at) = _gezeichnet.Dequeue();
                if (al != null) TrendLines.Remove(al);
                if (at != null) Labels.Remove(at);
            }
        }

        // IBS- und ORB-Position getrennt vom Kern-Bot (zaehlen nicht zur Tagessperre, aber zu Deckel und Not-Aus gemeinsam)
        private void BuchenTeil(string teil, decimal q, decimal px, ref decimal pos, ref decimal avg, ref decimal real, ref decimal bild)
        {
            if (q == 0) return;
            if (pos == 0 || Math.Sign(pos) == Math.Sign(q))
            {
                avg = (avg * Math.Abs(pos) + px * Math.Abs(q)) / (Math.Abs(pos) + Math.Abs(q));
                pos += q;
                return;
            }
            decimal zu = Math.Min(Math.Abs(q), Math.Abs(pos));
            decimal pnl = ((px - avg) * Math.Sign(pos) * DollarJePunkt - 2m * GebuehrJeSeite) * zu;
            pos += q;
            if (pos == 0) avg = 0m;
            real += pnl;
            bild += pnl;
            if (pos == 0) { BildEnde(teil, bild, px); bild = 0m; }
            Log($"{teil} geschlossen {zu} @ {px}: {pnl:F0} $ (zaehlt nicht zur Kern-Tagessperre)");
        }

        // eigene Position und Tagesergebnis (nur Fuellungen eigener Orders)
        private void Buchen(decimal q, decimal px)
        {
            if (q == 0) return;
            if (_buchPos == 0 || Math.Sign(_buchPos) == Math.Sign(q))
            {
                _buchAvg = (_buchAvg * Math.Abs(_buchPos) + px * Math.Abs(q)) / (Math.Abs(_buchPos) + Math.Abs(q));
                _buchPos += q;
                _tradeMenge = Math.Max(_tradeMenge, Math.Abs(_buchPos));
                return;
            }
            decimal zu = Math.Min(Math.Abs(q), Math.Abs(_buchPos));
            decimal pktJeKontrakt = (px - _buchAvg) * Math.Sign(_buchPos) - (DollarJePunkt > 0 ? 2m * GebuehrJeSeite / DollarJePunkt : 0m);
            decimal pnl = pktJeKontrakt * zu * DollarJePunkt;
            _tagRealisiert += pnl;
            _tagPunkte += _tradeMenge > 0 ? pktJeKontrakt * zu / _tradeMenge : pktJeKontrakt;   // je Kontrakt: unabhaengig von der Groesse
            _buchPos += q;
            if (Math.Abs(q) > zu) { _buchAvg = px; _tradeMenge = Math.Abs(_buchPos); }
            else if (_buchPos == 0) { _buchAvg = 0m; _tradeMenge = 0m; }
            _bildPnl += pnl;
            if (_buchPos == 0 || Math.Abs(q) > zu) { BildEnde("Kern", _bildPnl, px); _bildPnl = 0m; }
            Log($"Geschlossen {zu} @ {px}: {pnl:F0} $ | Tag {_tagRealisiert:F0} $ = {_tagPunkte:F2} Pkt je Kontrakt");
            if (TagessperrePunkte > 0 && !_gesperrt && _tagPunkte <= -TagessperrePunkte)
            {
                _gesperrt = true;
                StreicheB(0);
                Log($"Tagessperre: {_tagPunkte:F1} Pkt je Kontrakt ({_tagRealisiert:F0} $) geschlossen -> heute keine neuen Einstiege");
            }
        }

        // Kontrakte: fest, oder aus festem Risiko (Stopweite R in Punkten, inkl. Gebuehren hin und zurueck), abgerundet
        private int Menge(int fest, decimal R)
        {
            if (!FestesRisiko) return fest;
            decimal jeKontrakt = R * DollarJePunkt + 2m * GebuehrJeSeite;
            if (jeKontrakt <= 0 || RisikoJeTrade <= 0) return 0;
            int n = (int)Math.Floor(RisikoJeTrade / jeKontrakt);
            n = Math.Min(n, Math.Max(1, MaxKontrakte));
            if (n < 1) Log($"Festes Risiko {RisikoJeTrade} $ < 1 Kontrakt ({jeKontrakt:F0} $ bei {R:F2} Pkt Stop) -> kein Trade");
            return n;
        }

        // ------------------------------------------------------------ Hilfen
        private decimal Tick() => InstrumentInfo != null && InstrumentInfo.TickSize > 0 ? InstrumentInfo.TickSize : 0.25m;
        private decimal Runden(decimal p) { decimal t = Tick(); return Math.Round(p / t) * t; }

        private static int HHMM(string s, int standard)
        {
            var t = (s ?? "").Split(':');
            if (t.Length == 2 && int.TryParse(t[0], out int h) && int.TryParse(t[1], out int mm)) return h * 60 + mm;
            return standard;
        }

        private DateTime NachNY(DateTime t)
        {
            if (!KerzenzeitUtc) return t;
            return TimeZoneInfo.ConvertTimeFromUtc(DateTime.SpecifyKind(t, DateTimeKind.Utc), _ny);
        }

        private static TimeZoneInfo FindeNewYork()
        {
            try { return TimeZoneInfo.FindSystemTimeZoneById("America/New_York"); }
            catch { return TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time"); }
        }

        private void Log(string text) => this.LogInfo("KernIBS " + text);
    }
}
