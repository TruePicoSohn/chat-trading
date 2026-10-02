// ============================================================================
//  MNQ PLAN-BOT fuer ATAS / ATAS X  -  Bausteine P und W aus dem "MNQ Sitzungsplan 50K"
//
//  P  ORB Pro (2 Kontrakte): Box 09:15-09:30 New York (15:15-15:30 DE). Erster 5-Min-Schluss ausserhalb (09:35 ... 15:55)
//     -> Markt-Einstieg in Ausbruchsrichtung, Stop 30 Punkte vom Signal-Schluss, kein Ziel.
//  W  3-Soldaten-Fade Vorboerse (1 Kontrakt): 1-Min "Three White Soldiers" / "Three Black Crows" mit Schluss 08:00-09:29 NY,
//     nur wenn der letzte 15-Min-Schluss auf derselben Seite der 15-Min-EMA20 liegt -> GEGEN das Muster handeln.
//     Stop = Abstand Schluss bis Musterende + 1 Tick, kein Ziel. Nur das erste Muster je Tag.
//  Gleiche Richtung = aufstocken, Gegenposition offen = neues Signal auslassen. Alles flat 16:00 NY (22:00 DE). Feiertage gesperrt.
//
//  Backtest (1m-Kerzen, auf echten Ticks bestaetigt, Runde 293): P und W zusammen sind der robusteste Teil des Plans.
//  Die uebrigen Bausteine (L, B, C, N, I) brauchen den 60-Min-Trend-Score bzw. komplexe Zonen und laufen weiter in TradingView.
//
//  WICHTIG:
//   - Chart: MNQ, 1 Minute, alle Sitzungen (ETH). Nur fertige Kerzen werden ausgewertet.
//   - "Handel aktiv" steht standardmaessig AUS: dann zeichnet der Bot nur Signale ins Log. Erst im SIM-Konto einschalten.
//   - NICHT gleichzeitig mit dem TradingView-Bot auf demselben Konto laufen lassen (doppelte Trades).
//   - Nicht in ATAS kompiliert getestet. Fehlermeldungen bitte schicken.
// ============================================================================
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using ATAS.DataFeedsCore;
using ATAS.Indicators;
using ATAS.Strategies.Chart;
using Utils.Common.Logging;

[DisplayName("MNQ Plan-Bot (P + W)")]
public class MnqPlanBot : ChartStrategy
{
    // ---------------- Einstellungen
    [Display(Name = "Handel aktiv (sonst nur Signale im Log)", GroupName = "Allgemein", Order = 1)]
    public bool HandelAktiv { get; set; } = false;

    [Display(Name = "P: Kontrakte (0 = aus)", GroupName = "Bausteine", Order = 10)]
    public int KontraktP { get; set; } = 2;

    [Display(Name = "W: Kontrakte (0 = aus)", GroupName = "Bausteine", Order = 11)]
    public int KontraktW { get; set; } = 1;

    [Display(Name = "P: Stop (Punkte)", GroupName = "Regeln (getestet - nicht aendern)", Order = 20)]
    public decimal StopP { get; set; } = 30m;

    [Display(Name = "Kerzenzeit ist UTC", GroupName = "Zeit", Order = 30)]
    public bool KerzenzeitUtc { get; set; } = true;

    [Display(Name = "Feiertage JJJJ-MM-TT (Komma)", GroupName = "Zeit", Order = 31)]
    public string Feiertage { get; set; } = "2026-11-26,2026-11-27,2026-12-24,2026-12-25,2027-01-01,2027-01-18,2027-02-15,2027-03-26,2027-05-31,2027-06-18,2027-07-05,2027-09-06,2027-11-25,2027-11-26,2027-12-24";

    // ---------------- Zustand
    private static readonly TimeZoneInfo NewYork = FindeNewYork();
    private int _verarbeitet = -1;
    private DateTime _sitzung = DateTime.MinValue;
    private decimal _bh, _bl;
    private bool _boxDa, _pFertig, _wFertig, _flatErledigt;
    private decimal _ema15 = 0m;
    private bool _emaDa;
    private int _seite15;
    private readonly List<Order> _stops = new();
    private readonly Dictionary<Order, Order> _wartendeStops = new();   // Einstieg -> Stop (Stop erst nach Fuellung)

    protected override void OnCalculate(int bar, decimal value)
    {
        int k = bar - 1;                                   // zuletzt FERTIGE Kerze
        if (k < 2 || k <= _verarbeitet)
            return;
        _verarbeitet = k;
        bool live = k >= CurrentBar - 2;                   // nur auf frischen Kerzen handeln, nicht in der Historie

        var c = GetCandle(k);
        DateTime ny = NachNewYork(c.Time);
        int start = ny.Hour * 60 + ny.Minute;              // Startminute der 1m-Kerze
        int schluss = start + 1;                           // Schlussminute
        DateTime sitzung = start >= 18 * 60 ? ny.Date.AddDays(1) : ny.Date;
        if (sitzung != _sitzung)
        {
            _sitzung = sitzung;
            _boxDa = _pFertig = _wFertig = _flatErledigt = false;
        }
        bool feiertag = Feiertage.Contains(sitzung.ToString("yyyy-MM-dd"));

        // 15-Min-EMA20 auf 15-Min-Schlusskursen (Schluss bei :00, :15, :30, :45)
        if (schluss % 15 == 0)
        {
            _ema15 = _emaDa ? _ema15 + 2m / 21m * (c.Close - _ema15) : c.Close;
            _emaDa = true;
            _seite15 = Math.Sign(c.Close - _ema15);
        }

        // 16:00 NY: alles schliessen, Stops loeschen
        if (schluss >= 960 && start < 18 * 60 && !_flatErledigt)
        {
            _flatErledigt = true;
            if (live) AllesSchliessen("16:00 Schluss");
            return;
        }
        if (start >= 960 && start < 18 * 60)
            return;

        // Box 09:15-09:29 (Startminuten)
        if (start >= 555 && start < 570)
        {
            if (!_boxDa) { _bh = c.High; _bl = c.Low; _boxDa = true; }
            else { _bh = Math.Max(_bh, c.High); _bl = Math.Min(_bl, c.Low); }
        }

        // ---------- W: 3 Soldaten / 3 Kraehen, Schluss 08:00-09:29
        if (KontraktW > 0 && !_wFertig && schluss >= 480 && schluss < 570)
        {
            var (m, dist) = Soldaten(GetCandle(k), GetCandle(k - 1), GetCandle(k - 2));
            if (m != 0 && _seite15 == m)
            {
                _wFertig = true;
                int d = -m;
                Log($"W-Signal {(d > 0 ? "LONG" : "SHORT")} {ny:yyyy-MM-dd HH:mm} Schluss {c.Close} Stop-Abstand {dist}");
                if (live && !feiertag) Einstieg(d, KontraktW, c.Close - d * dist, "W");
            }
        }

        // ---------- P: erster 5-Min-Schluss ausserhalb der Box, 09:35-15:55
        if (KontraktP > 0 && _boxDa && !_pFertig && schluss % 5 == 0 && schluss >= 575 && schluss <= 955)
        {
            int d = c.Close > _bh ? 1 : c.Close < _bl ? -1 : 0;
            if (d != 0)
            {
                _pFertig = true;
                Log($"P-Signal {(d > 0 ? "LONG" : "SHORT")} {ny:yyyy-MM-dd HH:mm} Schluss {c.Close} Box {_bl}-{_bh}");
                if (live && !feiertag) Einstieg(d, KontraktP, c.Close - d * StopP, "P");
            }
        }
    }

    // ---------------- Auftraege
    private void Einstieg(int d, int menge, decimal stopKurs, string name)
    {
        if (!HandelAktiv) { Log($"{name}: Handel aus - nur Signal."); return; }
        if (CurrentPosition != 0 && Math.Sign(CurrentPosition) != d) { Log($"{name}: Gegenposition offen - ausgelassen."); return; }

        var einstieg = new Order
        {
            Portfolio = Portfolio,
            Security = Security,
            Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell,
            Type = OrderTypes.Market,
            QuantityToFill = menge,
            Comment = name + " Einstieg"
        };
        var stop = new Order
        {
            Portfolio = Portfolio,
            Security = Security,
            Direction = d > 0 ? OrderDirections.Sell : OrderDirections.Buy,
            Type = OrderTypes.Stop,
            TriggerPrice = Runden(stopKurs),
            QuantityToFill = menge,
            Comment = name + " Stop"
        };
        _wartendeStops[einstieg] = stop;
        OpenOrder(einstieg);
    }

    // Stop erst setzen, wenn der Einstieg gefuellt ist (sonst koennte ein Stop ohne Position eine Gegenposition eroeffnen)
    protected override void OnOrderChanged(Order order)
    {
        if (!_wartendeStops.TryGetValue(order, out var stop)) return;
        if (order.State == OrderStates.Done)
        {
            _wartendeStops.Remove(order);
            OpenOrder(stop);
            _stops.Add(stop);
        }
        else if (order.State == OrderStates.Failed)
        {
            _wartendeStops.Remove(order);
            Log($"{order.Comment}: Order abgelehnt - kein Stop gesetzt.");
        }
    }

    private void AllesSchliessen(string grund)
    {
        foreach (var s in _stops)
            if (s.State == OrderStates.Active) CancelOrder(s);
        _stops.Clear();
        if (!HandelAktiv || CurrentPosition == 0) return;
        OpenOrder(new Order
        {
            Portfolio = Portfolio,
            Security = Security,
            Direction = CurrentPosition > 0 ? OrderDirections.Sell : OrderDirections.Buy,
            Type = OrderTypes.Market,
            QuantityToFill = Math.Abs(CurrentPosition),
            Comment = grund
        });
    }

    private decimal Runden(decimal preis)
    {
        decimal tick = InstrumentInfo.TickSize > 0 ? InstrumentInfo.TickSize : 0.25m;
        return Math.Round(preis / tick) * tick;
    }

    // ---------------- Muster (gleich wie Pine: c0 = aktuell, c1, c2 = aelter)
    private (int, decimal) Soldaten(IndicatorCandle c0, IndicatorCandle c1, IndicatorCandle c2)
    {
        decimal tick = InstrumentInfo.TickSize > 0 ? InstrumentInfo.TickSize : 0.25m;
        decimal r0 = Math.Max(c0.High - c0.Low, tick), r1 = Math.Max(c1.High - c1.Low, tick), r2 = Math.Max(c2.High - c2.Low, tick);
        bool gross = Math.Abs(c0.Close - c0.Open) >= 0.5m * r0 && Math.Abs(c1.Close - c1.Open) >= 0.5m * r1 && Math.Abs(c2.Close - c2.Open) >= 0.5m * r2;
        bool g3 = gross && c0.Close > c0.Open && c1.Close > c1.Open && c2.Close > c2.Open && c0.Close > c1.Close && c1.Close > c2.Close && c0.Open >= c1.Open && c0.Open <= c1.Close;
        bool r3 = gross && c0.Close < c0.Open && c1.Close < c1.Open && c2.Close < c2.Open && c0.Close < c1.Close && c1.Close < c2.Close && c0.Open <= c1.Open && c0.Open >= c1.Close;
        if (g3) return (1, c0.Close - Math.Min(c0.Low, Math.Min(c1.Low, c2.Low)) + tick);
        if (r3) return (-1, Math.Max(c0.High, Math.Max(c1.High, c2.High)) - c0.Close + tick);
        return (0, 0m);
    }

    // ---------------- Zeit
    private DateTime NachNewYork(DateTime t)
    {
        if (!KerzenzeitUtc) return t;
        return TimeZoneInfo.ConvertTimeFromUtc(DateTime.SpecifyKind(t, DateTimeKind.Utc), NewYork);
    }

    private static TimeZoneInfo FindeNewYork()
    {
        try { return TimeZoneInfo.FindSystemTimeZoneById("America/New_York"); }     // macOS
        catch { return TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time"); } // Windows
    }

    private void Log(string text) => this.LogInfo(text);
}
