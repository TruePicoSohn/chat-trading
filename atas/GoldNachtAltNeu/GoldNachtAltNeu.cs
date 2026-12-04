#nullable enable

// ============================================================================
//  GOLD-NACHT-FORTSETZUNG ALT + NEU (GNF) fuer ATAS (ChartStrategy) - Micro Gold MGC (oder GC), Zeiten in New York
//  Gleiche Regeln wie der MT5-EA Gold_Nacht_GNF_AltNeu_EA.mq5.
//
//  Regel (Backtest r649-r663, Gold-Ticks 2009-2026, korrigierte Zeiten):
//    Nachtbewegung = Schluss der 08:19-Kerze minus Eroeffnung der 20:00-Kerze (Vorabend), q = |Nacht| / ATR20.
//    NEU: q > 0,75 -> Teil NEU.   ALT: q > 0,5 -> Teil ALT (abschaltbar).
//    Tage 0,5-0,75 -> nur ALT; Tage > 0,75 -> ALT + NEU als EINE Position (gleicher Stop, gleicher Ausstieg).
//    Um 08:20 Einstieg in Richtung der Nacht (Markt).
//    Stop 0,5 x ATR20 vom Einstieg, kein Ziel, Ausstieg spaetestens 16:25. Hoechstens 1 Trade je Tag.
//    GROESSE: feste Kontrakte je Teil (Standard 1 + 1 MGC) ODER festes Risiko je Teil in $ (ALT+NEU-Tag = 2 Teile,
//    nur-ALT-Tag = 1 Teil; Kontrakte = Summe Risiko / (Stopweite x Dollar je 1,00 + Gebuehren), abgerundet).
//    ATR20 = Wilder-ATR (20) der Gold-Handelstage 18:00-16:55 bis einschliesslich Vortag.
//
//  EINRICHTEN: Chart MGC (aktueller Kontrakt), 1 Minute, ALLE Sitzungen (Globex), moeglichst viel Verlauf
//  laden (mind. 30 Handelstage; 120+ empfohlen, damit die ATR eingeschwungen ist).
//  "Handel aktiv" steht anfangs AUS -> nur Signale im Log. Erst im SIM-Konto einschalten.
//  Laeuft neben dem Kern-Bot F5 (MNQ) auf demselben Konto (anderes Instrument, eigener Chart).
//  Simuliert (test/): Einzel-Bot gegen eine Python-Referenz auf Gold-1-Minuten-Kerzen 2009-2026 (r659/r663),
//  ALT + NEU gegen den Einzel-Bot bei 0,5 und 0,75 (r696).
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

namespace GoldStrategies
{
    [DisplayName("Gold-Nacht ALT + NEU (GNF) MGC")]
    public class GoldNachtAltNeu : ChartStrategy
    {
        // ------------------------------------------------------------ Einstellungen
        [Display(Name = "Handel aktiv (sonst nur Signale im Log)", GroupName = "0 Allgemein", Order = 1)]
        [OFT.Attributes.Parameter]
        public bool HandelAktiv { get; set; } = false;

        [Display(Name = "NEU aktiv", GroupName = "1 Regel", Order = 10)]
        [OFT.Attributes.Parameter]
        public bool NeuAktiv { get; set; } = true;

        [Display(Name = "NEU: Mindest-Nachtbewegung (x ATR20)", GroupName = "1 Regel", Order = 11)]
        [OFT.Attributes.Parameter]
        public decimal NeuSchwelle { get; set; } = 0.75m;

        [Display(Name = "NEU: Kontrakte (MGC, nur bei festen Kontrakten)", GroupName = "1 Regel", Order = 12)]
        [OFT.Attributes.Parameter]
        public int NeuKontrakte { get; set; } = 1;

        [Display(Name = "ALT aktiv (aus = nur NEU)", GroupName = "1 Regel", Order = 13)]
        [OFT.Attributes.Parameter]
        public bool AltAktiv { get; set; } = true;

        [Display(Name = "ALT: Mindest-Nachtbewegung (x ATR20)", GroupName = "1 Regel", Order = 14)]
        [OFT.Attributes.Parameter]
        public decimal AltSchwelle { get; set; } = 0.5m;

        [Display(Name = "ALT: Kontrakte (MGC, nur bei festen Kontrakten)", GroupName = "1 Regel", Order = 15)]
        [OFT.Attributes.Parameter]
        public int AltKontrakte { get; set; } = 1;

        [Display(Name = "Stop (x ATR20)", GroupName = "1 Regel", Order = 16)]
        [OFT.Attributes.Parameter]
        public decimal StopAtr { get; set; } = 0.5m;

        [Display(Name = "ATR-Laenge (Handelstage, Wilder)", GroupName = "1 Regel", Order = 17)]
        [OFT.Attributes.Parameter]
        public int AtrTage { get; set; } = 20;

        [Display(Name = "Mindestens fertige Handelstage vor dem ersten Trade", GroupName = "1 Regel", Order = 18)]
        [OFT.Attributes.Parameter]
        public int MindestTage { get; set; } = 20;

        [Display(Name = "Nachtbeginn (HH:mm NY, Vorabend)", GroupName = "2 Zeit", Order = 20)]
        [OFT.Attributes.Parameter]
        public string NachtBeginn { get; set; } = "20:00";

        [Display(Name = "Einstieg (HH:mm NY)", GroupName = "2 Zeit", Order = 21)]
        [OFT.Attributes.Parameter]
        public string EinstiegZeit { get; set; } = "08:20";

        [Display(Name = "Zeitausstieg (HH:mm NY)", GroupName = "2 Zeit", Order = 22)]
        [OFT.Attributes.Parameter]
        public string Ausstieg { get; set; } = "16:25";

        [Display(Name = "Handelstag-Ende fuer die ATR (HH:mm NY)", GroupName = "2 Zeit", Order = 23)]
        [OFT.Attributes.Parameter]
        public string TagEnde { get; set; } = "16:55";

        [Display(Name = "Kerzenlaenge (Minuten, 1 empfohlen)", GroupName = "2 Zeit", Order = 24)]
        [OFT.Attributes.Parameter]
        public int KerzenMinuten { get; set; } = 1;

        [Display(Name = "Kerzenzeit ist UTC", GroupName = "2 Zeit", Order = 25)]
        [OFT.Attributes.Parameter]
        public bool KerzenzeitUtc { get; set; } = true;

        [Display(Name = "Replay/Test: Vorgaben je Handelstag (JJJJ-MM-TT=ATR20; ...)", GroupName = "5 Replay / Test", Order = 50)]
        [OFT.Attributes.Parameter]
        public string Vorgaben { get; set; } = "";

        [Display(Name = "Kein Handel an (JJJJ-MM-TT, Komma)", GroupName = "2 Zeit", Order = 26)]
        [OFT.Attributes.Parameter]
        public string Feiertage { get; set; } = "2026-11-26,2026-11-27,2026-12-24,2026-12-25,2027-01-01,2027-01-18,2027-02-15,2027-03-26,2027-05-31,2027-06-18,2027-07-05,2027-09-06,2027-11-25,2027-11-26,2027-12-24";

        [Display(Name = "Dollar je 1,00 Kursbewegung und Kontrakt (MGC = 10, GC = 100)", GroupName = "3 Konto", Order = 30)]
        [OFT.Attributes.Parameter]
        public decimal DollarJePunkt { get; set; } = 10m;

        [Display(Name = "Gebuehr je Kontrakt und Seite ($, Log und festes Risiko)", GroupName = "3 Konto", Order = 31)]
        [OFT.Attributes.Parameter]
        public decimal GebuehrJeSeite { get; set; } = 0.62m;

        [Display(Name = "Tagesgewinn-Deckel ($, Lucid-Eval-Konsistenz 40 % von 3.000 $; Funded: 0 = aus)", GroupName = "3 Konto", Order = 38)]
        [OFT.Attributes.Parameter]
        public decimal TagesDeckel { get; set; } = 1150m;

        [Display(Name = "Deckel zusammen mit dem MNQ-Bot (KernIBS) auf demselben Konto", GroupName = "3 Konto", Order = 39)]
        [OFT.Attributes.Parameter]
        public bool DeckelGemeinsam { get; set; } = true;

        // Lucid: Verlustgrenze 2.000 $ (Tagesschluss). Gold + Kern + IBS koennen am selben Tag zusammen ~3.000 $ verlieren -> gemeinsamer Not-Aus.
        [Display(Name = "Not-Aus gemeinsam ($, Gold + MNQ inkl. offen, Lucid-Grenze 2.000; 0 = aus)", GroupName = "3 Konto", Order = 39)]
        [OFT.Attributes.Parameter]
        public decimal NotAusGemeinsam { get; set; } = 1500m;

        [Display(Name = "Trades im Chart einzeichnen (Einstieg, Stop, Ziel, Ergebnis)", GroupName = "3 Konto", Order = 90)]
        [OFT.Attributes.Parameter]
        public bool Zeichnen { get; set; } = true;

        [Display(Name = "Groesse aus festem Risiko je Teil (sonst feste Kontrakte)", GroupName = "4 Groesse", Order = 40)]
        [OFT.Attributes.Parameter]
        public bool FestesRisiko { get; set; } = false;

        [Display(Name = "Risiko je Teil ($; ALT+NEU-Tag = 2 Teile, nur ALT = 1 Teil)", GroupName = "4 Groesse", Order = 41)]
        [OFT.Attributes.Parameter]
        public decimal RisikoJeTeil { get; set; } = 250m;

        [Display(Name = "Hoechstens Kontrakte je Trade (nur bei festem Risiko)", GroupName = "4 Groesse", Order = 42)]
        [OFT.Attributes.Parameter]
        public int MaxKontrakte { get; set; } = 10;

        // ------------------------------------------------------------ Zustand
        private readonly object _sync = new();
        private readonly TimeZoneInfo _ny = FindeNewYork();
        private int _letzteFertige = -1;
        private int _ersteLive = int.MaxValue;

        private DateTime _tag = DateTime.MinValue;                // Handelstag (Sitzung 18:00 -> Datum des Folgetags)
        private bool _tagDa, _tagKomplett, _nachtDa, _gehandelt;
        private decimal _tH, _tL, _tC, _nachtO;
        private decimal _vC;                                       // Schluss des letzten fertigen Handelstags
        private bool _vCDa;
        private int _nTage;
        private decimal _atr;
        private bool _vorgabeHeute, _liveGemeldet;

        private Order? _einstieg, _einstiegRef, _stopOrder;
        private int _richtung;
        private decimal _einstiegKurs;
        private DateTime _posTag;
        private decimal _buchPos, _buchAvg, _tagRealisiert;
        private bool _deckelErreicht, _notAusGem;
        private int _flatZaehler;
        private Order? _schliessOrder;                                          // laufende Schliess-Order (nie doppelt schliessen)
        private DateTime _dateiZeit = DateTime.MinValue, _fremdZeit = DateTime.MinValue;
        private decimal _dateiWert = decimal.MinValue, _fremdWert;
        private readonly HashSet<Order> _meine = new();

        // ------------------------------------------------------------ ATAS-Einstiegspunkte
        protected override void OnStarted()
        {
            base.OnStarted();
            lock (_sync)
            {
                Log($"Gestartet | Handel {(HandelAktiv ? "AKTIV" : "aus (nur Log)")} | NEU {(NeuAktiv ? $"ab {NeuSchwelle}" : "aus")} / ALT {(AltAktiv ? $"ab {AltSchwelle}" : "aus")} x ATR | " +
                    (FestesRisiko ? $"festes Risiko {RisikoJeTeil} $ je Teil (max. {MaxKontrakte})" : $"Kontrakte NEU {NeuKontrakte} / ALT {AltKontrakte}") +
                    $" | Stop {StopAtr} x ATR | Nacht {NachtBeginn} -> {EinstiegZeit}, Ausstieg {Ausstieg}");
                if (CurrentPosition != 0)
                    Log($"ACHTUNG: auf diesem Instrument liegt schon Position {CurrentPosition}. Der Bot verwaltet nur seine eigenen Trades.");
            }
        }

        protected override void OnStopping()
        {
            lock (_sync)
            {
                if (_buchPos != 0)
                    Log("Strategie gestoppt - offene Position bleibt mit ihrem Stop beim Broker liegen.");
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
                        _ersteLive = bar;
                    if (CanProcess(bar))
                        LiveTick(bar);
                }
                catch (Exception ex)
                {
                    this.LogError("GNF OnCalculate", ex);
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
                bool warLeer = _buchPos == 0;
                Buchen(myTrade.OrderDirection == OrderDirections.Buy ? myTrade.Volume : -myTrade.Volume, myTrade.Price);
                if (myTrade.Order == _einstiegRef && _buchPos != 0)
                {
                    if (warLeer) _einstiegKurs = myTrade.Price;                 // Stop vom ersten Fuellkurs (wie im Backtest vom Einstieg)
                    StopSetzen();
                }
            }
        }

        protected override void OnOrderChanged(Order order)
        {
            base.OnOrderChanged(order);
            lock (_sync)
            {
                try
                {
                    if (order == _einstieg && (order.State == OrderStates.Done || order.State == OrderStates.Failed))
                        _einstieg = null;
                    else if (order == _stopOrder && (order.State == OrderStates.Done || order.State == OrderStates.Failed))
                    {
                        if (order.State == OrderStates.Done && !order.Canceled) Log("Stop gefuellt");
                        _stopOrder = null;
                    }
                }
                catch (Exception ex)
                {
                    this.LogError("GNF OnOrderChanged", ex);
                }
            }
        }

        protected override void OnOrderRegisterFailed(Order order, string message)
        {
            base.OnOrderRegisterFailed(order, message);
            lock (_sync)
            {
                if (order == _einstieg) { _einstieg = null; Log($"Einstieg abgelehnt ({message})"); }
                else if (order == _stopOrder) { _stopOrder = null; Log($"Stop abgelehnt ({message}) - Position ohne Schutz -> schliessen"); Schliessen("Stop abgelehnt"); }
            }
        }

        // ------------------------------------------------------------ fertige Kerze
        private void Fertig(int k, bool letzte)
        {
            _letzteFertige = k;
            var c = GetCandle(k);
            DateTime ny = NachNY(c.Time);
            int m = ny.Hour * 60 + ny.Minute;
            int ende = m + Math.Max(1, KerzenMinuten);
            DateTime handelstag = ny.AddHours(6).Date;                       // 18:00-Sitzung gehoert zum Folgetag
            if (handelstag != _tag)
                NeuerTag(handelstag);
            bool live = letzte && k >= _ersteLive && CanProcess(CurrentBar - 1);
            if (live && !_liveGemeldet) { _liveGemeldet = true; Log($"Erste Live-Kerze {ny:yyyy-MM-dd HH:mm} NY - ab jetzt werden Orders gesendet (Handel {(HandelAktiv ? "AKTIV" : "aus")})"); }
            if (live) Abgleich();
            int nacht = HHMM(NachtBeginn, 1200), ein = HHMM(EinstiegZeit, 500), aus = HHMM(Ausstieg, 985), tagEnde = HHMM(TagEnde, 1015);
            int ts = Ts(m), tsEnde = Ts(tagEnde);

            // Tageskerze fuer die ATR: 18:00 bis vor 16:55
            if (ts < tsEnde)
            {
                if (!_tagDa) { _tH = c.High; _tL = c.Low; _tagDa = true; }
                else { _tH = Math.Max(_tH, c.High); _tL = Math.Min(_tL, c.Low); }
                _tC = c.Close;
            }
            else if (_tagDa)
                _tagKomplett = true;                                           // Kerze ab 16:55 vorhanden -> Tag zaehlt fuer die ATR

            // Nachtbeginn: Eroeffnung der ersten Kerze ab 20:00
            if (!_nachtDa && ts >= Ts(nacht) && ts < Ts(ein))
            {
                _nachtO = c.Open;
                _nachtDa = true;
            }

            // Signal: Kerze, in deren Schluss die Einstiegszeit liegt -> Einstieg zur naechsten Eroeffnung
            if (!_gehandelt && _nachtDa && m < ein && ende >= ein && Ts(m) > Ts(nacht))
            {
                _gehandelt = true;
                bool werktag = handelstag.DayOfWeek != DayOfWeek.Saturday && handelstag.DayOfWeek != DayOfWeek.Sunday;
                bool feiertag = !string.IsNullOrWhiteSpace(Feiertage) && Feiertage.Contains(handelstag.ToString("yyyy-MM-dd"));
                decimal r = c.Close - _nachtO;
                if ((_nTage >= Math.Max(2, MindestTage) || _vorgabeHeute) && werktag && _atr > 0)
                {
                    decimal q = Math.Abs(r) / _atr;
                    bool neu = NeuAktiv && q > NeuSchwelle, alt = AltAktiv && q > AltSchwelle;
                    if (neu || alt)
                    {
                        int d = r > 0 ? 1 : -1;
                        int menge = Menge(neu, alt);
                        string teile = neu && alt ? "ALT+NEU" : neu ? "NEU" : "ALT";
                        Log($"SIGNAL {teile} {(d > 0 ? "LONG" : "SHORT")} {handelstag:yyyy-MM-dd}: Nacht {r:F2} = {q:F2} x ATR (ATR {_atr:F2}), {menge} Kontrakte, " +
                            $"Stop {StopAtr * _atr:F2} vom Einstieg" + (feiertag ? " - Feiertag, kein Handel" : ""));
                        if (live && _deckelErreicht) Log("Konsistenz-Deckel oder Not-Aus heute schon erreicht - kein Einstieg");
                        else if (live && !feiertag && menge > 0) Einstieg(d, menge);
                        else if (!live) Log("Signal auf einer Verlaufs-Kerze (nicht live) - nicht gehandelt");
                    }
                    else
                        Log($"Kein Signal {handelstag:yyyy-MM-dd}: Nacht {r:F2} = {q:F2} x ATR (NEU ab {NeuSchwelle}{(AltAktiv ? $", ALT ab {AltSchwelle}" : ", ALT aus")})");
                }
            }

            // Zeitausstieg: Kerze, in deren Schluss 16:25 liegt -> raus zur naechsten Eroeffnung
            if (live && m < aus && ende >= aus)
                Schliessen("Zeitausstieg");
        }

        // laufende Kerze: nie ueber die Ausstiegszeit oder in die naechste Sitzung halten (verkuerzte Sitzung, Datenluecke)
        private void LiveTick(int bar)
        {
            var c = GetCandle(bar);
            DateTime ny = NachNY(c.Time);
            DeckelPruefen(c.Close, ny.AddHours(6).Date);
            BildMit();
            if (_buchPos == 0 && _einstieg == null) return;
            int ts = Ts(ny.Hour * 60 + ny.Minute);
            if (ny.AddHours(6).Date != _posTag) Schliessen("Sitzungswechsel");
            else if (ts >= Ts(HHMM(Ausstieg, 985))) Schliessen("nach Ausstiegszeit");
        }

        private void NeuerTag(DateTime handelstag)
        {
            if (_tagDa && _tagKomplett)                                        // Vortag in die ATR (Wilder, wie im Backtest)
            {
                decimal tr = _vCDa ? Math.Max(_tH - _tL, Math.Max(Math.Abs(_tH - _vC), Math.Abs(_tL - _vC))) : _tH - _tL;
                _atr = _nTage == 0 ? tr : _atr + (tr - _atr) / Math.Max(2, AtrTage);
                _nTage++;
                _vC = _tC;
                _vCDa = true;
            }
            _tag = handelstag;
            _tagDa = _tagKomplett = _nachtDa = _gehandelt = false;
            _tagRealisiert = 0m;
            _deckelErreicht = _notAusGem = false;
            _vorgabeHeute = Vorgabe(handelstag, out decimal vAtr);
            if (_vorgabeHeute)                                                 // Replay/Test: zu wenig Verlauf -> ATR20 vorgeben
            {
                _atr = vAtr;
                Log($"Vorgabe {handelstag:yyyy-MM-dd} (Replay/Test): ATR20 {_atr:F2}");
            }
            if (_nTage >= Math.Max(2, MindestTage) || _vorgabeHeute)
                Log($"Neuer Handelstag {handelstag:yyyy-MM-dd}: ATR20 {_atr:F2}, NEU ab {NeuSchwelle * _atr:F2}, ALT ab {AltSchwelle * _atr:F2}, Stop {StopAtr * _atr:F2}");
            else if (handelstag.DayOfWeek != DayOfWeek.Saturday && handelstag.DayOfWeek != DayOfWeek.Sunday)
                Log($"Neuer Handelstag {handelstag:yyyy-MM-dd}: ATR20 noch nicht bereit ({_nTage} von {Math.Max(2, MindestTage)} Tagen Verlauf) -> heute kein Handel. " +
                    "Mehr Verlauf laden oder im Replay 'Vorgaben' eintragen.");
        }

        // Vorgaben-Text: "2026-10-22=79.51; 2026-10-23=..." (Dezimalpunkt oder -komma)
        private bool Vorgabe(DateTime tag, out decimal atr)
        {
            atr = 0m;
            if (string.IsNullOrWhiteSpace(Vorgaben)) return false;
            foreach (var teil in Vorgaben.Split(';'))
            {
                var kv = teil.Split('=');
                if (kv.Length != 2 || kv[0].Trim() != tag.ToString("yyyy-MM-dd")) continue;
                if (decimal.TryParse(kv[1].Trim().Replace(',', '.'), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out atr) && atr > 0) return true;
                Log($"Vorgabe {kv[0].Trim()} nicht lesbar"); return false;
            }
            return false;
        }

        // ------------------------------------------------------------ Auftraege
        // Kontrakte: feste je Teil, oder aus festem Risiko je Teil (Stopweite 0,5 x ATR20, inkl. Gebuehren), Summe abgerundet
        private int Menge(bool neu, bool alt)
        {
            if (!FestesRisiko) return (neu ? Math.Max(0, NeuKontrakte) : 0) + (alt ? Math.Max(0, AltKontrakte) : 0);
            decimal risiko = ((neu ? 1 : 0) + (alt ? 1 : 0)) * RisikoJeTeil;
            decimal jeKontrakt = StopAtr * _atr * DollarJePunkt + 2m * GebuehrJeSeite;
            if (jeKontrakt <= 0 || risiko <= 0) return 0;
            int n = Math.Min((int)Math.Floor(risiko / jeKontrakt), Math.Max(1, MaxKontrakte));
            if (n < 1) Log($"Festes Risiko {risiko} $ < 1 Kontrakt ({jeKontrakt:F0} $ je Kontrakt) -> kein Trade");
            return n;
        }

        private void Einstieg(int d, int menge)
        {
            if (!HandelAktiv) { Log("Handel aus - nur Signal."); return; }
            if (menge <= 0 || _buchPos != 0 || _einstieg != null) { Log("Einstieg ausgelassen (Position/Order offen)."); return; }
            _richtung = d;
            _posTag = _tag;
            var o = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell,
                Type = OrderTypes.Market,
                QuantityToFill = menge,
                Comment = "GNF Einstieg"
            };
            _einstieg = o;
            _einstiegRef = o;
            _meine.Add(o);
            OpenOrder(o);
        }

        private void StopSetzen()
        {
            decimal menge = Math.Abs(_buchPos);
            if (_stopOrder != null && (_stopOrder.State == OrderStates.Active || _stopOrder.State == OrderStates.None))
            {
                if (_stopOrder.QuantityToFill == menge) return;
                CancelOrder(_stopOrder);                                       // Teilfuellung -> Stop auf neue Menge
            }
            decimal sl = Runden(_einstiegKurs - _richtung * StopAtr * _atr);
            decimal kurs = GetCandle(CurrentBar - 1).Close;
            if (_richtung > 0 ? kurs <= sl : kurs >= sl)
            {
                _stopOrder = null;
                Markt(-_richtung, menge, "GNF Stop (Luecke)");
                return;
            }
            var stop = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = _richtung > 0 ? OrderDirections.Sell : OrderDirections.Buy,
                Type = OrderTypes.Stop,
                TriggerPrice = sl,
                QuantityToFill = menge,
                Comment = "GNF Stop"
            };
            _stopOrder = stop;
            _meine.Add(stop);
            Log($"Einstieg {(_richtung > 0 ? "LONG" : "SHORT")} {menge} @ {_einstiegKurs}, Stop {sl}");
            if (_bilder.Count == 0) BildNeu("Gold", _richtung, menge, _einstiegKurs, sl, 0m, false);   // Teilfuellung: nicht doppelt zeichnen
            OpenOrder(stop);
        }

        private Order? Markt(int d, decimal menge, string kommentar)
        {
            if (menge <= 0) return null;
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
            OpenOrder(o);
            return o;
        }

        private void Schliessen(string grund)
        {
            if (_stopOrder != null && (_stopOrder.State == OrderStates.Active || _stopOrder.State == OrderStates.None)) CancelOrder(_stopOrder);
            _stopOrder = null;
            if (_einstieg != null && (_einstieg.State == OrderStates.Active || _einstieg.State == OrderStates.None)) CancelOrder(_einstieg);
            if (_buchPos == 0) return;
            if (_schliessOrder != null && (_schliessOrder.State == OrderStates.Active || _schliessOrder.State == OrderStates.None))
                return;                                                        // Schliess-Order laeuft schon (sonst Doppel-Order je Tick)
            decimal ist = CurrentPosition;
            if (ist == 0 || Math.Sign(ist) != Math.Sign(_buchPos))
            {
                Log($"{grund}: Konto zeigt Position {ist}, Bot rechnete mit {_buchPos} -> NICHTS gesendet (sonst entstuende eine neue Gegenposition)");
                return;
            }
            decimal q = Math.Min(Math.Abs(_buchPos), Math.Abs(ist));
            Log($"{grund}: schliesse {Math.Sign(_buchPos) * q}" + (q < Math.Abs(_buchPos) ? $" (Bot rechnete mit {_buchPos})" : ""));
            _schliessOrder = Markt(-Math.Sign(_buchPos), q, "GNF " + grund);
        }

        // Position ausserhalb des Bots geschlossen (z. B. ATAS-SL/TP-Vorlage, Hand)? -> eigenen Stop streichen, Buchfuehrung auf 0
        private void Abgleich()
        {
            bool marktOffen = false;
            foreach (var o in _meine)
                if (o.Type == OrderTypes.Market && (o.State == OrderStates.Active || o.State == OrderStates.None)) { marktOffen = true; break; }
            _flatZaehler = _buchPos != 0 && CurrentPosition == 0 && !marktOffen ? _flatZaehler + 1 : 0;
            if (_flatZaehler < 2) return;
            Log($"ACHTUNG: Konto ist flat, der Bot rechnete mit {_buchPos} -> Position wurde ausserhalb des Bots geschlossen " +
                "(ATAS-SL/TP-Vorlage im Chart Trader/DOM ausschalten!). Eigener Stop wird gestrichen.");
            if (_stopOrder != null && (_stopOrder.State == OrderStates.Active || _stopOrder.State == OrderStates.None)) CancelOrder(_stopOrder);
            _stopOrder = null;
            _buchPos = 0m; _buchAvg = 0m; _flatZaehler = 0;
        }

        // ------------------------------------------------------------ Lucid-Eval: Konsistenz-Deckel (gemeinsam mit dem MNQ-Bot)
        private void DeckelPruefen(decimal kurs, DateTime handelstag)
        {
            decimal eigen = _tagRealisiert + (_buchPos != 0 ? (kurs - _buchAvg) * _buchPos * DollarJePunkt : 0m);   // Datei immer schreiben (MNQ-Bot braucht sie auch bei Deckel 0)
            string tag = handelstag.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            if (Math.Abs(eigen - _dateiWert) >= 5m || (DateTime.UtcNow - _dateiZeit).TotalSeconds >= 5)
            {
                try
                {
                    string p = TagDatei("GNF");
                    Directory.CreateDirectory(Path.GetDirectoryName(p)!);
                    File.WriteAllText(p, tag + ";" + eigen.ToString(CultureInfo.InvariantCulture));
                    _dateiWert = eigen; _dateiZeit = DateTime.UtcNow;
                }
                catch { }
            }
            decimal fremd = 0m;
            if (DeckelGemeinsam || NotAusGemeinsam > 0)
            {
                if ((DateTime.UtcNow - _fremdZeit).TotalSeconds >= 2)
                {
                    _fremdZeit = DateTime.UtcNow; _fremdWert = 0m;
                    try
                    {
                        string p = TagDatei("KernIBS");
                        if (File.Exists(p))
                        {
                            var t = File.ReadAllText(p).Split(';');
                            if (t.Length == 2 && t[0] == tag) _fremdWert = decimal.Parse(t[1], CultureInfo.InvariantCulture);
                        }
                    }
                    catch { }
                }
                fremd = _fremdWert;
            }
            if (NotAusGemeinsam > 0 && !_notAusGem && eigen + fremd <= -NotAusGemeinsam)
            {
                _notAusGem = _deckelErreicht = true;
                Log($"Not-Aus gemeinsam: Tagesergebnis {eigen + fremd:F0} $ (Gold {eigen:F0} + MNQ {fremd:F0}) <= -{NotAusGemeinsam:F0} $ -> Gold schliessen, heute kein Gold-Trade mehr");
                Schliessen("Not-Aus gemeinsam");
                return;
            }
            if (!DeckelGemeinsam) fremd = 0m;
            if (TagesDeckel <= 0 || _deckelErreicht || eigen + fremd < TagesDeckel) return;
            _deckelErreicht = true;
            Log($"Konsistenz-Deckel: Tagesgewinn {eigen + fremd:F0} $ (Gold {eigen:F0} + MNQ {fremd:F0}) >= {TagesDeckel:F0} $ -> Gold schliessen, heute kein Gold-Trade mehr");
            Schliessen("Konsistenz-Deckel");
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

        private void Buchen(decimal q, decimal px)
        {
            if (q == 0) return;
            if (_buchPos == 0 || Math.Sign(_buchPos) == Math.Sign(q))
            {
                _buchAvg = (_buchAvg * Math.Abs(_buchPos) + px * Math.Abs(q)) / (Math.Abs(_buchPos) + Math.Abs(q));
                _buchPos += q;
                return;
            }
            decimal zu = Math.Min(Math.Abs(q), Math.Abs(_buchPos));
            decimal pnl = (px - _buchAvg) * Math.Sign(_buchPos) * zu * DollarJePunkt - 2m * GebuehrJeSeite * zu;
            _tagRealisiert += pnl;
            _buchPos += q;
            if (Math.Abs(q) > zu) _buchAvg = px;
            else if (_buchPos == 0) _buchAvg = 0m;
            _bildPnl += pnl;
            if (_buchPos == 0 || Math.Abs(q) > zu) { BildEnde(false, _bildPnl, px); _bildPnl = 0m; }
            Log($"Geschlossen {zu} @ {px}: {pnl:F0} $ | Tag {_tagRealisiert:F0} $");
        }


        // ------------------------------------------------------------ Chart: Trade mit Einstieg (grau), Stop (rot), Ziel (gruen) und Ergebnis einzeichnen
        // Nur Anzeige: jeder Fehler beim Zeichnen wird geschluckt und darf den Handel nie stoeren.
        private sealed class Bild { public TrendLine? E, S, Z; public bool Ibs; }
        private readonly List<Bild> _bilder = new();
        private readonly Queue<(TrendLine? L, string? T)> _gezeichnet = new();
        private decimal _bildPnl, _bildPnlIbs;

        private void BildNeu(string name, int d, decimal menge, decimal ein, decimal sl, decimal tp, bool ibs)
        {
            if (!Zeichnen) return;
            try
            {
                int b = CurrentBar - 1;
                var x = new Bild { Ibs = ibs };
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

        private void BildEnde(bool ibs, decimal pnl, decimal px)
        {
            try
            {
                BildMit();
                bool offen = false;
                foreach (var x in _bilder) if (x.Ibs == ibs) offen = true;
                if (!offen) return;
                _bilder.RemoveAll(x => x.Ibs == ibs);
                Schrift($"Erg_{CurrentBar}_{(ibs ? "I" : "K")}", $"{(pnl >= 0 ? "+" : "")}{pnl:F0} $", pnl < 0, CurrentBar - 1, px,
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

        // ------------------------------------------------------------ Hilfen
        private static int Ts(int minuteNy) => ((minuteNy - 18 * 60) % 1440 + 1440) % 1440;   // Minuten seit 18:00 (Sitzungsbeginn)
        private decimal Tick() => InstrumentInfo != null && InstrumentInfo.TickSize > 0 ? InstrumentInfo.TickSize : 0.1m;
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

        private void Log(string text) => this.LogInfo("GNF " + text);
    }
}
