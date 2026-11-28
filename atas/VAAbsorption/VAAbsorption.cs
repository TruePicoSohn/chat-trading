#nullable enable

// ============================================================================
//  VALUE-AREA + ABSORPTION (r699) fuer ATAS (ChartStrategy) - MNQ/NQ, nur RTH 09:30-16:00 New York
//
//  REGEL (Standard = "Nutzer-Variante" aus dem Test r699):
//   Profil: 09:30-10:00 Value Area (70 %) des VORTAGS (RTH), ab 10:00 das LAUFENDE Tagesprofil (RTH).
//   SHORT am VAH: Signalkerze beruehrt mit dem Docht den VAH (Hoch >= VAH - Toleranz) und schliesst darunter,
//     ein KAEUFER-Big-Trade (eine aggressive Order, Summe >= 168 Kontrakte) liegt komplett im oberen Docht
//     und (Kerzen-POC ueber dem Koerper ODER "Unfinished Business" am Hoch = Bid und Ask an der Hochstufe).
//   LONG am VAL spiegelbildlich (Verkaeufer-Big-Trade im unteren Docht).
//   Einstieg Markt nach Kerzenschluss. Stop 3 Ticks hinter dem Big Trade bzw. hinter dem Kerzen-POC, falls der weiter aussen liegt.
//   Ziele (laufendes Profil inkl. Signalkerze): Haelfte am POC, Rest mit Stop auf Einstand bis zur Gegenkante (VAL bzw. VAH).
//   Signale nur bis 15:30, Zwangsausstieg 15:58, eine Position gleichzeitig.
//
//  TESTERGEBNIS (r699, 2 Jahre echte MNQ-Ticks, Kosten 0,62 Pkt + 1 Tick Schlupf): KEINE KANTE.
//   Nutzer-Variante (1 Min, Haelfte POC + Runner): Jahr 1 PF 1,13 (R -0,01), Jahr 2 PF 0,85 (R -0,05), nicht besser als Zufallsrichtung.
//   Beste Variante aus Jahr 1 (Vortag, nur Big Trade, 15-min-Extrem, 2 Min, 3R): PF 3,72 -> im Jahr 2 nur 0,67.
//   -> NUR im SIM-Konto / Papierhandel. "Handel aktiv" steht anfangs AUS (nur Signale im Log).
//
//  Big Trades kommen aus ATAS "CumulativeTrade" (eine aggressive Order). Der Test hat Trades mit gleichem Zeitstempel und
//  gleicher Seite zusammengefasst - ATAS fasst sehr aehnlich zusammen, kleine Abweichungen sind moeglich.
//  Big Trades werden nur LIVE erkannt (ab Start der Strategie bzw. im Market Replay) - Signale auf Verlaufskerzen gibt es nicht.
//
//  EINRICHTEN: Chart MNQ (oder NQ), 1 Minute (Standard), alle Sitzungen, mind. 2 Tage Verlauf (Vortagsprofil).
//  v2: Zeitversatz der Cumulative Trades wird automatisch erkannt (ganze Stunden gegen die laufende Kerze); Diagnose im Log (Standard an).
//  Replay mit nur 1 Tag Verlauf: Feld "Vorgaben" mit POC/VAH/VAL des Vortags fuellen.
// ============================================================================

using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Linq;
using ATAS.DataFeedsCore;
using ATAS.Indicators;
using ATAS.Strategies.Chart;
using Utils.Common.Logging;

namespace MNQStrategies
{
    [DisplayName("Value Area + Absorption (r699, nur Papierhandel)")]
    public class VAAbsorption : ChartStrategy
    {
        public enum ProfilArt { Vortag_bis_1000_dann_laufend, Nur_Vortag, Nur_laufend_ab_1000 }
        public enum BedingungArt { BigTrade_und_POC_aussen_oder_UB, BigTrade_POC_aussen_und_UB, Nur_BigTrade }
        public enum AusstiegArt { Haelfte_POC_Rest_Gegenkante_Einstand, Alles_am_POC, Alles_an_Gegenkante, Festes_Vielfaches_R }

        // ------------------------------------------------------------ Einstellungen
        [Display(Name = "Handel aktiv (sonst nur Signale im Log)", GroupName = "0 Allgemein", Order = 1)]
        [OFT.Attributes.Parameter]
        public bool HandelAktiv { get; set; } = false;

        [Display(Name = "Kontrakte (Haelfte/Rest braucht mind. 2)", GroupName = "0 Allgemein", Order = 2)]
        [OFT.Attributes.Parameter]
        public int Kontrakte { get; set; } = 2;

        [Display(Name = "Profil", GroupName = "1 Value Area", Order = 10)]
        [OFT.Attributes.Parameter]
        public ProfilArt Profil { get; set; } = ProfilArt.Vortag_bis_1000_dann_laufend;

        [Display(Name = "Value Area (Anteil, 0,70 = 70 %)", GroupName = "1 Value Area", Order = 11)]
        [OFT.Attributes.Parameter]
        public decimal VaAnteil { get; set; } = 0.70m;

        [Display(Name = "Toleranz an der Kante (Ticks)", GroupName = "1 Value Area", Order = 12)]
        [OFT.Attributes.Parameter]
        public int ToleranzTicks { get; set; } = 0;

        [Display(Name = "Bedingung", GroupName = "2 Absorption", Order = 20)]
        [OFT.Attributes.Parameter]
        public BedingungArt Bedingung { get; set; } = BedingungArt.BigTrade_und_POC_aussen_oder_UB;

        [Display(Name = "Big Trade mindestens (Kontrakte)", GroupName = "2 Absorption", Order = 21)]
        [OFT.Attributes.Parameter]
        public decimal BigTradeMin { get; set; } = 168m;

        [Display(Name = "Docht muss neues 15-Minuten-Hoch/-Tief sein", GroupName = "2 Absorption", Order = 22)]
        [OFT.Attributes.Parameter]
        public bool Nur15MinExtrem { get; set; } = false;

        [Display(Name = "Stop hinter Big Trade / POC (Ticks)", GroupName = "3 Ausstieg", Order = 30)]
        [OFT.Attributes.Parameter]
        public int StopTicks { get; set; } = 3;

        [Display(Name = "Ausstieg", GroupName = "3 Ausstieg", Order = 31)]
        [OFT.Attributes.Parameter]
        public AusstiegArt Ausstieg { get; set; } = AusstiegArt.Haelfte_POC_Rest_Gegenkante_Einstand;

        [Display(Name = "Festes Ziel (x Risiko, nur bei 'Festes Vielfaches R')", GroupName = "3 Ausstieg", Order = 32)]
        [OFT.Attributes.Parameter]
        public decimal FestesR { get; set; } = 3m;

        [Display(Name = "Tagesverlust-Sperre ($, 0 = aus)", GroupName = "3 Ausstieg", Order = 33)]
        [OFT.Attributes.Parameter]
        public decimal TagesSperre { get; set; } = 0m;

        [Display(Name = "Dollar je Punkt und Kontrakt (MNQ = 2, NQ = 20)", GroupName = "3 Ausstieg", Order = 34)]
        [OFT.Attributes.Parameter]
        public decimal DollarJePunkt { get; set; } = 2m;

        [Display(Name = "Gebuehr je Kontrakt und Seite ($)", GroupName = "3 Ausstieg", Order = 35)]
        [OFT.Attributes.Parameter]
        public decimal GebuehrJeSeite { get; set; } = 0.62m;

        [Display(Name = "Letzte Signalkerze endet spaetestens (HH:mm NY)", GroupName = "4 Zeit", Order = 40)]
        [OFT.Attributes.Parameter]
        public string SignalBis { get; set; } = "15:30";

        [Display(Name = "Zwangsausstieg (HH:mm NY)", GroupName = "4 Zeit", Order = 41)]
        [OFT.Attributes.Parameter]
        public string Zwangsausstieg { get; set; } = "15:58";

        [Display(Name = "Kerzenlaenge (Minuten, = Chart)", GroupName = "4 Zeit", Order = 42)]
        [OFT.Attributes.Parameter]
        public int KerzenMinuten { get; set; } = 1;

        [Display(Name = "Kerzenzeit ist UTC", GroupName = "4 Zeit", Order = 43)]
        [OFT.Attributes.Parameter]
        public bool KerzenzeitUtc { get; set; } = true;

        [Display(Name = "Kein Handel an (JJJJ-MM-TT, Komma)", GroupName = "4 Zeit", Order = 44)]
        [OFT.Attributes.Parameter]
        public string Feiertage { get; set; } = "2026-11-26,2026-11-27,2026-12-24,2026-12-25,2027-01-01,2027-01-18,2027-02-15,2027-03-26,2027-05-31,2027-06-18,2027-07-05,2027-09-06,2027-11-25,2027-11-26,2027-12-24";

        [Display(Name = "Diagnose ins Log (Big Trades, Value Area, Gruende ohne Signal)", GroupName = "5 Replay / Test", Order = 51)]
        [OFT.Attributes.Parameter]
        public bool Diagnose { get; set; } = true;

        [Display(Name = "Replay/Test: Vortagsprofil je Tag (JJJJ-MM-TT=POC/VAH/VAL; ...)", GroupName = "5 Replay / Test", Order = 50)]
        [OFT.Attributes.Parameter]
        public string Vorgaben { get; set; } = "";

        // ------------------------------------------------------------ Zustand
        private sealed class Bein
        {
            public decimal Menge, Ziel;
            public Order? StopOrder, ZielOrder;
            public Bein? EinstandBei;       // dieses Bein bekommt Stop auf Einstand, sobald das Ziel von 'EinstandBei' gefuellt ist
            public bool Fertig;
        }

        private sealed class Plan
        {
            public int Richtung;
            public decimal Stop;
            public readonly List<Bein> Beine = new();
        }

        private sealed class BT { public DateTime Zeit; public bool Kauf; public decimal Volumen, PMin, PMax; }

        private readonly object _sync = new();
        private readonly TimeZoneInfo _ny = FindeNewYork();
        private int _letzteFertige = -1, _ersteLive = int.MaxValue, _ausRthBar = -1;
        private bool _liveGemeldet;

        private DateTime _tag = DateTime.MinValue;
        private readonly Dictionary<long, decimal> _profilHeute = new();
        private decimal _volHeute;
        private (decimal poc, decimal vah, decimal val)? _vortag;
        private readonly List<(DateTime t, decimal h, decimal l)> _letzte = new();   // Kerzen der letzten ~20 Min (15-min-Extrem)
        private readonly List<(CumulativeTrade ct, int versatz)> _cts = new();        // live empfangene aggressive Orders + erkannter Zeitversatz (Stunden)
        private int _versatz, _diagN;
        private decimal _tagRealisiert;
        private bool _gesperrt;

        private readonly Dictionary<Order, Plan> _einstiege = new();
        private readonly Dictionary<Order, (Plan p, Bein b)> _ausstiege = new();
        private readonly HashSet<Order> _meine = new();
        private decimal _buchPos, _buchAvg;

        // ------------------------------------------------------------ ATAS-Einstiegspunkte
        protected override void OnStarted()
        {
            base.OnStarted();
            lock (_sync)
            {
                Log($"Gestartet | Handel {(HandelAktiv ? "AKTIV" : "aus (nur Log)")} | Profil {Profil} | {Bedingung} | Big Trade >= {BigTradeMin} | Toleranz {ToleranzTicks} Ticks | " +
                    $"15-min-Extrem {(Nur15MinExtrem ? "ja" : "egal")} | {Ausstieg} | {Kontrakte} Kontrakte. HINWEIS: im Test (r699) keine Kante - nur Papierhandel.");
                if (Ausstieg == AusstiegArt.Haelfte_POC_Rest_Gegenkante_Einstand && Kontrakte < 2)
                    Log("Haelfte/Rest braucht mind. 2 Kontrakte -> mit 1 Kontrakt wird alles am POC geschlossen.");
            }
        }

        protected override void OnStopping()
        {
            lock (_sync)
                if (_buchPos != 0) Log("Strategie gestoppt - offene Position bleibt mit Stop/Ziel beim Broker liegen.");
            base.OnStopping();
        }

        // Zeit der aggressiven Order kann in einer anderen Zeitzone kommen als die Kerzenzeit -> Versatz in ganzen Stunden gegen die laufende Kerze bestimmen
        private int Versatz(DateTime t)
        {
            if (CurrentBar <= 0) return _versatz;
            double h = (t - GetCandle(CurrentBar - 1).Time).TotalHours; int r = (int)Math.Round(h);
            if (Math.Abs(h - r) < 0.1) _versatz = r;
            return _versatz;
        }

        protected override void OnCumulativeTrade(CumulativeTrade trade)
        {
            lock (_sync)
            {
                _cts.Add((trade, Versatz(trade.Time)));
                if (_cts.Count > 20000) _cts.RemoveRange(0, 10000);
                _diagN++;
            }
        }

        protected override void OnUpdateCumulativeTrade(CumulativeTrade trade)
        {
            lock (_sync)
                if (!_cts.Any(x => ReferenceEquals(x.ct, trade))) _cts.Add((trade, Versatz(trade.Time)));   // gleiche Instanz wird von ATAS fortgeschrieben
        }

        protected override void OnCalculate(int bar, decimal value)
        {
            lock (_sync)
            {
                try
                {
                    bool letzte = bar == CurrentBar - 1;
                    for (int k = _letzteFertige + 1; k < bar; k++)
                        Fertig(k, letzte);
                    if (!letzte) return;
                    if (_ersteLive == int.MaxValue) _ersteLive = bar;
                    if (CanProcess(bar)) LiveTick(bar);
                }
                catch (Exception ex) { this.LogError("VAAbs OnCalculate", ex); }
            }
        }

        protected override void OnNewMyTrade(MyTrade myTrade)
        {
            base.OnNewMyTrade(myTrade);
            lock (_sync)
            {
                if (myTrade.Order == null || !_meine.Contains(myTrade.Order)) return;
                Buchen(myTrade.OrderDirection == OrderDirections.Buy ? myTrade.Volume : -myTrade.Volume, myTrade.Price);
            }
        }

        protected override void OnOrderChanged(Order order)
        {
            base.OnOrderChanged(order);
            lock (_sync)
            {
                try { BeiOrderAenderung(order); }
                catch (Exception ex) { this.LogError("VAAbs OnOrderChanged", ex); }
            }
        }

        protected override void OnOrderRegisterFailed(Order order, string message)
        {
            base.OnOrderRegisterFailed(order, message);
            lock (_sync)
            {
                if (_einstiege.Remove(order)) Log($"{order.Comment}: abgelehnt ({message})");
                else if (_ausstiege.Remove(order)) { Log($"{order.Comment}: abgelehnt ({message}) - schliesse Position"); AllesSchliessen("Schutz-Order abgelehnt"); }
            }
        }

        // ------------------------------------------------------------ fertige Kerze
        private void Fertig(int k, bool letzte)
        {
            _letzteFertige = k;
            var c = GetCandle(k);
            DateTime ny = NachNY(c.Time);
            int m = ny.Hour * 60 + ny.Minute, n = Math.Max(1, KerzenMinuten);
            if (ny.Date != _tag) NeuerTag(ny.Date);
            bool live = letzte && k >= _ersteLive && CanProcess(CurrentBar - 1);
            if (live && !_liveGemeldet) { _liveGemeldet = true; Log($"Erste Live-Kerze {ny:yyyy-MM-dd HH:mm} NY - ab jetzt Signale/Orders (Handel {(HandelAktiv ? "AKTIV" : "aus")})"); }

            int sm = m - 570, em = sm + n;
            bool rth = sm >= 0 && m < 960;
            (decimal poc, decimal vah, decimal val)? lage = null, ziel = null;
            if (rth)
            {
                // Lage-Profil = bis zum BEGINN der Kerze, Ziel-Profil = inkl. Kerze (wie r699)
                bool vortagJetzt = Profil == ProfilArt.Nur_Vortag || (Profil == ProfilArt.Vortag_bis_1000_dann_laufend && sm < 30);
                if (vortagJetzt) lage = _vortag;
                else if (sm >= 30) lage = VA(_profilHeute);
                foreach (var lv in c.GetAllPriceLevels())
                {
                    long key = (long)Math.Round(lv.Price / Tick());
                    _profilHeute.TryGetValue(key, out decimal v0);
                    _profilHeute[key] = v0 + lv.Volume;
                    _volHeute += lv.Volume;
                }
                if (vortagJetzt) ziel = _vortag;
                else if (sm >= 30) ziel = VA(_profilHeute);
            }

            bool werktag = ny.DayOfWeek != DayOfWeek.Saturday && ny.DayOfWeek != DayOfWeek.Sunday;
            bool feiertag = !string.IsNullOrWhiteSpace(Feiertage) && Feiertage.Contains(ny.Date.ToString("yyyy-MM-dd"));
            if (rth && werktag && em <= HHMM(SignalBis, 930) - 570 && lage != null && ziel != null && live)
                Pruefe(k, c, ny, lage.Value, ziel.Value, feiertag);

            // 15-min-Fenster fortschreiben (nach der Pruefung: Fenster = Kerzen VOR der Signalkerze)
            _letzte.Add((c.Time, c.High, c.Low));
            while (_letzte.Count > 0 && (c.Time - _letzte[0].t).TotalMinutes > 20) _letzte.RemoveAt(0);

            if (Diagnose && live && rth && (m + n) % 30 == 0)
            {
                var va = VA(_profilHeute);
                Log($"Diagnose {ny:HH:mm}: aggressive Orders empfangen seit letzter Meldung {_diagN} (gesamt gespeichert {_cts.Count}), Zeitversatz {_versatz} h | " +
                    $"Profil heute {_profilHeute.Count} Stufen, VA {(va == null ? "-" : $"{va.Value.val}-{va.Value.vah} POC {va.Value.poc}")} | Vortag {(_vortag == null ? "-" : $"{_vortag.Value.val}-{_vortag.Value.vah}")}");
                if (_diagN == 0) Log("Diagnose: KEINE aggressiven Orders (Cumulative Trades) empfangen - ohne sie gibt es keine Big Trades und keine Signale.");
                _diagN = 0;
            }
            int aus = HHMM(Zwangsausstieg, 958);
            if (live && m < aus && m + n >= aus) AllesSchliessen("Zwangsausstieg");
        }

        private void Pruefe(int k, IndicatorCandle c, DateTime ny, (decimal poc, decimal vah, decimal val) L, (decimal poc, decimal vah, decimal val) Z, bool feiertag)
        {
            decimal tick = Tick(), ko = Math.Max(c.Open, c.Close), ku = Math.Min(c.Open, c.Close), tol = ToleranzTicks * tick;
            DateTime t0 = c.Time, t1 = k + 1 < CurrentBar ? GetCandle(k + 1).Time : c.Time.AddMinutes(Math.Max(1, KerzenMinuten));
            decimal? kPoc = c.MaxVolumePriceInfo?.Price;
            var bts = BigTrades(t0, t1);
            foreach (int d in new[] { -1, 1 })                                      // erst Short, dann Long (wie r699)
            {
                bool docht = d < 0 ? c.High > ko : c.Low < ku;
                if (!docht) continue;
                bool anKante = d < 0 ? (c.High >= L.vah - tol && c.Close < L.vah) : (c.Low <= L.val + tol && c.Close > L.val);
                if (!anKante) continue;
                string kante = $"{(d < 0 ? "SHORT am VAH" : "LONG am VAL")} {ny:HH:mm} (VA {L.val}-{L.vah}, Kerze H {c.High} L {c.Low} S {c.Close})";
                if (Nur15MinExtrem)
                {
                    var w = _letzte.Where(x => x.t >= t0.AddMinutes(-15) && x.t < t0).ToList();
                    bool ext = w.Count > 0 && (d < 0 ? c.High > w.Max(x => x.h) : c.Low < w.Min(x => x.l));
                    if (!ext) { Diag($"Kante beruehrt {kante}, aber kein 15-min-Extrem"); continue; }
                }
                var q = bts.Where(b => b.Kauf == (d < 0) && b.Volumen >= BigTradeMin && (d < 0 ? b.PMin > ko : b.PMax < ku)).ToList();
                if (q.Count == 0)
                {
                    var imDocht = bts.Where(b => b.Kauf == (d < 0) && (d < 0 ? b.PMin > ko : b.PMax < ku)).Select(b => b.Volumen).DefaultIfEmpty(0m).Max();
                    var inKerze = bts.Select(b => b.Volumen).DefaultIfEmpty(0m).Max();
                    Diag($"Kante beruehrt {kante}, aber kein Big Trade >= {BigTradeMin} im Docht (groesster passender im Docht {imDocht}, groesster in der Kerze {inKerze}, {bts.Count} aggressive Orders in der Kerze)");
                    continue;
                }
                bool pocA = kPoc.HasValue && (d < 0 ? kPoc.Value > ko : kPoc.Value < ku);
                bool ub = UB(c, d < 0 ? c.High : c.Low);
                bool ok = Bedingung switch
                {
                    BedingungArt.BigTrade_und_POC_aussen_oder_UB => pocA || ub,
                    BedingungArt.BigTrade_POC_aussen_und_UB => pocA && ub,
                    _ => true
                };
                if (!ok) { Diag($"Kante beruehrt {kante}, Big Trade {q.Max(b => b.Volumen)} ok, aber Bedingung {Bedingung} nicht erfuellt (POC aussen {pocA}, UB {ub})"); continue; }
                decimal refP = d < 0 ? q.Max(b => b.PMax) : q.Min(b => b.PMin);
                if (kPoc.HasValue && (d < 0 ? kPoc.Value > refP : kPoc.Value < refP)) refP = kPoc.Value;
                decimal stop = Runden(refP - d * StopTicks * tick);
                decimal e = c.Close + d * tick;                                   // erwarteter Einstieg (Markt + 1 Tick)
                decimal R = d * (e - stop), zPoc = Z.poc, zGk = d < 0 ? Z.val : Z.vah, z1 = d * (zPoc - e), z2 = d * (zGk - e);
                string info = $"{(d < 0 ? "SHORT am VAH" : "LONG am VAL")} {ny:yyyy-MM-dd HH:mm} | VA {L.val}-{L.vah} | Big Trade {q.Max(b => b.Volumen)} @ {refP} | " +
                              $"POC aussen {pocA}, UB {ub} | Stop {stop} ({R:F2} Pkt) | Ziel POC {zPoc}, Gegenkante {zGk}";
                if (R <= 0 || z1 <= 0 || z2 <= z1) { Log("Signal verworfen (Ziel liegt nicht in Trade-Richtung): " + info); continue; }
                if (_gesperrt) { Log("Signal, aber Tagessperre: " + info); return; }
                if (_buchPos != 0 || _einstiege.Count > 0) { Log("Signal, aber schon eine Position: " + info); return; }
                Log("SIGNAL " + info);
                if (feiertag) { Log("Feiertag - nicht gehandelt"); return; }
                Einstieg(d, stop, zPoc, zGk, R);
                return;
            }
        }

        private List<BT> BigTrades(DateTime t0, DateTime t1)
        {
            var r = new List<BT>();
            foreach (var (ct, vs) in _cts)
            {
                var zt = ct.Time.AddHours(-vs);
                if (zt < t0 || zt >= t1) continue;
                decimal pmin = Math.Min(ct.FirstPrice, ct.Lastprice), pmax = Math.Max(ct.FirstPrice, ct.Lastprice);
                if (ct.Ticks != null && ct.Ticks.Count > 0) { pmin = ct.Ticks.Min(x => x.Price); pmax = ct.Ticks.Max(x => x.Price); }
                if (ct.Direction == ATAS.Indicators.TradeDirection.Between) continue;
                r.Add(new BT { Zeit = zt, Kauf = ct.Direction == ATAS.Indicators.TradeDirection.Buy, Volumen = ct.Volume, PMin = pmin, PMax = pmax });
            }
            return r;
        }

        private static bool UB(IndicatorCandle c, decimal preis)
        {
            var pv = c.GetPriceVolumeInfo(preis);
            return pv != null && pv.Ask > 0 && pv.Bid > 0;
        }

        // Value Area wie r699: vom POC aus Stufe fuer Stufe zur volumenstaerkeren Nachbarseite (bei Gleichstand nach oben), bis Anteil erreicht
        private (decimal poc, decimal vah, decimal val)? VA(Dictionary<long, decimal> h)
        {
            if (h.Count == 0) return null;
            long a = h.Keys.Min(), b = h.Keys.Max(); int n = (int)(b - a + 1);
            var x = new decimal[n]; decimal sum = 0m;
            foreach (var kv in h) { x[kv.Key - a] = kv.Value; sum += kv.Value; }
            if (sum <= 0) return null;
            int i = 0; for (int j = 1; j < n; j++) if (x[j] > x[i]) i = j;
            int lo = i, hi = i; decimal acc = x[i], ziel = VaAnteil * sum;
            while (acc < ziel)
            {
                decimal up = hi + 1 < n ? x[hi + 1] : -1m, dn = lo > 0 ? x[lo - 1] : -1m;
                if (up < 0 && dn < 0) break;
                if (up >= dn) { hi++; acc += up; } else { lo--; acc += dn; }
            }
            decimal t = Tick();
            return ((a + i) * t, (a + hi) * t, (a + lo) * t);
        }

        private void NeuerTag(DateTime datum)
        {
            if (_volHeute > 0)
            {
                var v = VA(_profilHeute);
                if (v != null) _vortag = v;
            }
            _profilHeute.Clear(); _volHeute = 0m; _tag = datum; _tagRealisiert = 0m; _gesperrt = false;
            if (Vorgabe(datum, out var vg)) { _vortag = vg; Log($"Vorgabe {datum:yyyy-MM-dd}: Vortag POC {vg.poc} VAH {vg.vah} VAL {vg.val}"); }
            if (_vortag != null) Log($"Neuer Tag {datum:yyyy-MM-dd}: Vortag POC {_vortag.Value.poc}, VAH {_vortag.Value.vah}, VAL {_vortag.Value.val}");
            else if (datum.DayOfWeek != DayOfWeek.Saturday && datum.DayOfWeek != DayOfWeek.Sunday)
                Log($"Neuer Tag {datum:yyyy-MM-dd}: kein Vortagsprofil (mehr Verlauf laden oder 'Vorgaben' fuellen) - bis 10:00 kein Signal");
        }

        private bool Vorgabe(DateTime datum, out (decimal poc, decimal vah, decimal val) v)
        {
            v = default;
            if (string.IsNullOrWhiteSpace(Vorgaben)) return false;
            var ci = System.Globalization.CultureInfo.InvariantCulture; var st = System.Globalization.NumberStyles.Float;
            foreach (var teil in Vorgaben.Split(';'))
            {
                var kv = teil.Split('=');
                if (kv.Length != 2 || kv[0].Trim() != datum.ToString("yyyy-MM-dd")) continue;
                var w = kv[1].Split('/');
                if (w.Length == 3 && decimal.TryParse(w[0].Trim().Replace(',', '.'), st, ci, out var p) && decimal.TryParse(w[1].Trim().Replace(',', '.'), st, ci, out var h)
                    && decimal.TryParse(w[2].Trim().Replace(',', '.'), st, ci, out var l) && h > l) { v = (p, h, l); return true; }
                Log($"Vorgabe {kv[0].Trim()} nicht lesbar (Format POC/VAH/VAL)"); return false;
            }
            return false;
        }

        private void LiveTick(int bar)
        {
            var c = GetCandle(bar);
            DateTime ny = NachNY(c.Time);
            int m = ny.Hour * 60 + ny.Minute;
            if ((m >= 960 || m < 570) && bar != _ausRthBar && (_buchPos != 0 || _ausstiege.Count > 0))
            {
                _ausRthBar = bar;
                AllesSchliessen("ausserhalb RTH");
            }
        }

        // ------------------------------------------------------------ Auftraege
        private void Einstieg(int d, decimal stop, decimal zPoc, decimal zGk, decimal R)
        {
            if (!HandelAktiv) { Log("Handel aus - nur Signal."); return; }
            int menge = Math.Max(1, Kontrakte);
            var plan = new Plan { Richtung = d, Stop = stop };
            switch (Ausstieg)
            {
                case AusstiegArt.Haelfte_POC_Rest_Gegenkante_Einstand when menge >= 2:
                    var b1 = new Bein { Menge = menge / 2, Ziel = Runden(zPoc) };
                    var b2 = new Bein { Menge = menge - menge / 2, Ziel = Runden(zGk), EinstandBei = b1 };
                    plan.Beine.Add(b1); plan.Beine.Add(b2); break;
                case AusstiegArt.Alles_an_Gegenkante:
                    plan.Beine.Add(new Bein { Menge = menge, Ziel = Runden(zGk) }); break;
                case AusstiegArt.Festes_Vielfaches_R:
                    plan.Beine.Add(new Bein { Menge = menge, Ziel = Runden(GetCandle(CurrentBar - 1).Close + d * FestesR * R) }); break;
                default:
                    plan.Beine.Add(new Bein { Menge = menge, Ziel = Runden(zPoc) }); break;
            }
            var o = new Order { Portfolio = Portfolio, Security = Security, Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell, Type = OrderTypes.Market, QuantityToFill = menge, Comment = "VAAbs Einstieg" };
            _einstiege[o] = plan; _meine.Add(o); OpenOrder(o);
        }

        private void BeiOrderAenderung(Order order)
        {
            if (_einstiege.TryGetValue(order, out var plan))
            {
                if (order.State == OrderStates.Done && !order.Canceled) { _einstiege.Remove(order); NachEinstieg(plan); }
                else if (order.State == OrderStates.Done || order.State == OrderStates.Failed) _einstiege.Remove(order);
                return;
            }
            if (!_ausstiege.TryGetValue(order, out var pb)) return;
            if (order.State == OrderStates.Done && !order.Canceled)
            {
                _ausstiege.Remove(order);
                var b = pb.b; bool zielGefuellt = order == b.ZielOrder;
                var partner = zielGefuellt ? b.StopOrder : b.ZielOrder;
                if (partner != null && _ausstiege.Remove(partner) && Aktiv(partner)) CancelOrder(partner);
                b.Fertig = true;
                Log($"{order.Comment} gefuellt");
                if (zielGefuellt)
                    foreach (var r in pb.p.Beine)
                        if (r.EinstandBei == b && !r.Fertig) StopAufEinstand(pb.p, r);
            }
            else if (order.State == OrderStates.Done || order.State == OrderStates.Failed) _ausstiege.Remove(order);
        }

        private void NachEinstieg(Plan p)
        {
            decimal kurs = GetCandle(CurrentBar - 1).Close;
            foreach (var b in p.Beine)
            {
                bool stopDurch = p.Richtung > 0 ? kurs <= p.Stop : kurs >= p.Stop;
                bool zielDurch = p.Richtung > 0 ? kurs >= b.Ziel : kurs <= b.Ziel;
                if (stopDurch || zielDurch) { Markt(-p.Richtung, b.Menge, "VAAbs " + (stopDurch ? "Stop" : "Ziel") + " (Luecke)"); b.Fertig = true; continue; }
                b.StopOrder = NeueOrder(p.Richtung > 0 ? OrderDirections.Sell : OrderDirections.Buy, OrderTypes.Stop, p.Stop, b.Menge, "VAAbs Stop");
                _ausstiege[b.StopOrder] = (p, b); OpenOrder(b.StopOrder);
                b.ZielOrder = NeueOrder(p.Richtung > 0 ? OrderDirections.Sell : OrderDirections.Buy, OrderTypes.Limit, b.Ziel, b.Menge, b.EinstandBei == null ? "VAAbs Ziel POC/1" : "VAAbs Ziel Gegenkante");
                _ausstiege[b.ZielOrder] = (p, b); OpenOrder(b.ZielOrder);
            }
        }

        private void StopAufEinstand(Plan p, Bein r)
        {
            if (r.StopOrder != null && _ausstiege.Remove(r.StopOrder) && Aktiv(r.StopOrder)) CancelOrder(r.StopOrder);
            decimal be = Runden(_buchAvg != 0 ? _buchAvg : p.Stop);
            r.StopOrder = NeueOrder(p.Richtung > 0 ? OrderDirections.Sell : OrderDirections.Buy, OrderTypes.Stop, be, r.Menge, "VAAbs Stop Einstand");
            _ausstiege[r.StopOrder] = (p, r); OpenOrder(r.StopOrder);
            Log($"Erstes Ziel erreicht - Stop des Rests auf Einstand {be}");
        }

        private Order NeueOrder(OrderDirections dir, OrderTypes typ, decimal preis, decimal menge, string kommentar)
        {
            var o = new Order { Portfolio = Portfolio, Security = Security, Direction = dir, Type = typ, QuantityToFill = menge, Comment = kommentar };
            if (typ == OrderTypes.Stop) o.TriggerPrice = preis; else o.Price = preis;
            _meine.Add(o); return o;
        }

        private void Markt(int d, decimal menge, string kommentar)
        {
            if (menge <= 0) return;
            var o = NeueOrder(d > 0 ? OrderDirections.Buy : OrderDirections.Sell, OrderTypes.Market, 0m, menge, kommentar);
            OpenOrder(o);
        }

        private static bool Aktiv(Order? o) => o != null && (o.State == OrderStates.Active || o.State == OrderStates.None);

        private void AllesSchliessen(string grund)
        {
            foreach (var o in new List<Order>(_ausstiege.Keys)) if (Aktiv(o)) CancelOrder(o);
            _ausstiege.Clear();
            if (_buchPos != 0) { Log($"{grund}: schliesse {_buchPos}"); Markt(-Math.Sign(_buchPos), Math.Abs(_buchPos), "VAAbs " + grund); }
        }

        private void Buchen(decimal q, decimal px)
        {
            if (q == 0) return;
            if (_buchPos == 0 || Math.Sign(_buchPos) == Math.Sign(q))
            {
                _buchAvg = (_buchAvg * Math.Abs(_buchPos) + px * Math.Abs(q)) / (Math.Abs(_buchPos) + Math.Abs(q));
                _buchPos += q; return;
            }
            decimal zu = Math.Min(Math.Abs(q), Math.Abs(_buchPos));
            decimal pnl = ((px - _buchAvg) * Math.Sign(_buchPos) * DollarJePunkt - 2m * GebuehrJeSeite) * zu;
            _tagRealisiert += pnl; _buchPos += q;
            if (Math.Abs(q) > zu) _buchAvg = px; else if (_buchPos == 0) _buchAvg = 0m;
            Log($"Geschlossen {zu} @ {px}: {pnl:F0} $ | Tag {_tagRealisiert:F0} $");
            if (TagesSperre > 0 && !_gesperrt && _tagRealisiert <= -TagesSperre) { _gesperrt = true; Log($"Tagessperre: {_tagRealisiert:F0} $ -> heute keine neuen Einstiege"); }
        }

        // ------------------------------------------------------------ Hilfen
        private decimal Tick() => InstrumentInfo != null && InstrumentInfo.TickSize > 0 ? InstrumentInfo.TickSize : 0.25m;
        private decimal Runden(decimal p) { decimal t = Tick(); return Math.Round(p / t) * t; }
        private static int HHMM(string s, int standard)
        {
            var t = (s ?? "").Split(':');
            return t.Length == 2 && int.TryParse(t[0], out int h) && int.TryParse(t[1], out int mm) ? h * 60 + mm : standard;
        }
        private DateTime NachNY(DateTime t) => !KerzenzeitUtc ? t : TimeZoneInfo.ConvertTimeFromUtc(DateTime.SpecifyKind(t, DateTimeKind.Utc), _ny);
        private static TimeZoneInfo FindeNewYork()
        {
            try { return TimeZoneInfo.FindSystemTimeZoneById("America/New_York"); }
            catch { return TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time"); }
        }
        private void Log(string text) => this.LogInfo("VAAbs " + text);
        private void Diag(string text) { if (Diagnose) Log("Diagnose: " + text); }
    }
}
