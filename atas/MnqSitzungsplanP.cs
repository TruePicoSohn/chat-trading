// ============================================================================
//  MNQ SITZUNGSPLAN - Baustein P (ORB Pro 09:15-09:30) als ATAS-INDIKATOR
//
//  Zeigt in ATAS genau das, was der Pine-Bot in TradingView handelt:
//   - Box 09:15-09:30 New York (Hoch/Tief der 1-Minuten-Kerzen 09:15 bis 09:29)
//   - erster 5-Minuten-Schluss ausserhalb der Box (09:35 ... 15:55) = Signal (Pfeil)
//   - Stop-Linie 30 Punkte vom Signal-Schluss, kein Ziel, alles flat 16:00
//   - optional Alarm bei Signal
//  Er handelt NICHT selbst. Der echte Handel laeuft weiter ueber TradingView -> TradersPost.
//
//  Chart: MNQ, 1 Minute. Nur fertige Kerzen werden ausgewertet (kein Blick in die Zukunft).
//  Zeitzone: ATAS liefert Kerzenzeiten normalerweise in UTC. Falls die Box falsch sitzt
//  (sie muss 15:15-15:30 deutscher Zeit bzw. 09:15-09:30 New York abdecken), Einstellung "Kerzenzeit ist UTC" umschalten.
//  Nicht in ATAS kompiliert getestet - bei Fehlermeldung bitte den Text schicken.
// ============================================================================
using System;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using ATAS.Indicators;

[DisplayName("MNQ Sitzungsplan P-Box 09:15")]
public class MnqSitzungsplanP : Indicator
{
    private readonly ValueDataSeries _boxHoch = new("Box-Hoch") { VisualType = VisualMode.Line };
    private readonly ValueDataSeries _boxTief = new("Box-Tief") { VisualType = VisualMode.Line };
    private readonly ValueDataSeries _stop = new("Stop 30 Pkt") { VisualType = VisualMode.Dots };
    private readonly ValueDataSeries _long = new("Signal Long") { VisualType = VisualMode.UpArrow };
    private readonly ValueDataSeries _short = new("Signal Short") { VisualType = VisualMode.DownArrow };

    private static readonly TimeZoneInfo NewYork = FindeNewYork();
    private bool _utc = true;
    private decimal _stopPkt = 30m;
    private bool _alarm = true;

    private int _verarbeitet = -1;
    private DateTime _tag = DateTime.MinValue;
    private decimal _bh, _bl;
    private bool _boxDa, _fertig;
    private decimal _stopKurs;
    private int _richtung;

    [Display(Name = "Kerzenzeit ist UTC", GroupName = "Zeit", Order = 10)]
    public bool KerzenzeitUtc { get => _utc; set { _utc = value; RecalculateValues(); } }

    [Display(Name = "Stop (Punkte)", GroupName = "Regeln (getestet - nicht aendern)", Order = 20)]
    public decimal StopPunkte { get => _stopPkt; set { _stopPkt = value; RecalculateValues(); } }

    [Display(Name = "Alarm bei Signal", GroupName = "Alarm", Order = 30)]
    public bool Alarm { get => _alarm; set => _alarm = value; }

    public MnqSitzungsplanP() : base(true)
    {
        DataSeries[0] = _boxHoch;
        DataSeries.Add(_boxTief);
        DataSeries.Add(_stop);
        DataSeries.Add(_long);
        DataSeries.Add(_short);
    }

    protected override void OnRecalculate()
    {
        _verarbeitet = -1;
        _tag = DateTime.MinValue;
        _boxDa = false;
        _fertig = false;
        _richtung = 0;
    }

    protected override void OnCalculate(int bar, decimal value)
    {
        // Nur die zuletzt FERTIGE Kerze (bar - 1) auswerten, jede genau einmal.
        int k = bar - 1;
        if (k < 0 || k <= _verarbeitet)
            return;
        _verarbeitet = k;

        var c = GetCandle(k);
        DateTime ny = NachNewYork(c.Time);
        int min = ny.Hour * 60 + ny.Minute;           // Startminute der 1m-Kerze
        // Sitzungstag wechselt um 18:00 New York
        DateTime sitzung = (min >= 18 * 60 ? ny.Date.AddDays(1) : ny.Date);

        if (sitzung != _tag)
        {
            _tag = sitzung;
            _boxDa = false;
            _fertig = false;
            _richtung = 0;
        }

        // Box 09:15-09:29 (Startminuten 555 ... 569)
        if (min >= 555 && min < 570)
        {
            if (!_boxDa) { _bh = c.High; _bl = c.Low; _boxDa = true; }
            else { _bh = Math.Max(_bh, c.High); _bl = Math.Min(_bl, c.Low); }
        }

        if (_boxDa && min >= 570 && min < 960)
        {
            _boxHoch[k] = _bh;
            _boxTief[k] = _bl;
        }

        // 5m-Schluss = 1m-Kerze mit Startminute ...4 oder ...9 (schliesst 09:35, 09:40, ...), 09:35 bis 15:55
        bool fuenfSchluss = (min + 1) % 5 == 0;
        if (_boxDa && !_fertig && fuenfSchluss && min + 1 >= 575 && min + 1 <= 955)
        {
            int d = c.Close > _bh ? 1 : c.Close < _bl ? -1 : 0;
            if (d != 0)
            {
                _fertig = true;
                _richtung = d;
                _stopKurs = c.Close - d * _stopPkt;
                if (d > 0) _long[k] = c.Low; else _short[k] = c.High;

                if (_alarm && k >= CurrentBar - 3)
                    AddAlert("Alert1", $"MNQ P-Signal {(d > 0 ? "LONG" : "SHORT")} | Schluss {c.Close} | Stop {_stopKurs} | Box {_bl}-{_bh}");
            }
        }

        // Stop-Linie bis 16:00 zeigen (ob der Stop schon getroffen wurde, wird nicht geprueft)
        if (_richtung != 0 && min < 960)
            _stop[k] = _stopKurs;
    }

    private DateTime NachNewYork(DateTime t)
    {
        if (!_utc)
            return t;
        var utc = DateTime.SpecifyKind(t, DateTimeKind.Utc);
        return TimeZoneInfo.ConvertTimeFromUtc(utc, NewYork);
    }

    private static TimeZoneInfo FindeNewYork()
    {
        try { return TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time"); }      // Windows
        catch { return TimeZoneInfo.FindSystemTimeZoneById("America/New_York"); }         // macOS/Linux
    }
}
