#nullable enable
// Deterministische Simulation des Kern-Bots F5 gegen einen Platzhalter-Broker (nur Test, nicht fuer ATAS).
//   dotnet run -c Release -- <minuten.csv> <fills.csv> [einePosition 1/0] [gebuehrJeSeite] [Einstellung=Wert ...]
// Minuten-CSV: t (Unix-Sekunden UTC, Kerzenbeginn), o, h, l, c[, v].  Pfad je Kerze: Eroeffnung -> naeheres Extrem ->
// anderes Extrem -> Schluss, Tick fuer Tick (0,25, Extrem immer dabei). Ruhende Orders, die zur Eroeffnung schon ueberschritten sind,
// werden zur Eroeffnung gefuellt (Luecke), sonst genau am Ausloeser. Markt-Orders zum aktuellen Kurs, ohne Schlupf.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using ATAS.DataFeedsCore;
using ATAS.Indicators;
using MNQStrategies;
using Utils.Common.Logging;

internal static class Program
{
    private static int Main(string[] a)
    {
        if (a.Length < 2) { Console.WriteLine("<minuten.csv> <fills.csv> [einePosition 1/0] [gebuehrJeSeite]"); return 2; }
        bool eine = a.Length < 3 || a[2] == "1";
        decimal geb = a.Length > 3 ? decimal.Parse(a[3], CultureInfo.InvariantCulture) : 0.62m;
        var sim = new Sim(a[0], a[1], eine, geb);
        Setze(sim.Strategie, a.Skip(4));
        return sim.Run();
    }

    internal static void Setze(object ziel, IEnumerable<string> paare)          // Einstellungen aus der Kommandozeile: Name=Wert
    {
        foreach (var kv in paare)
        {
            int i = kv.IndexOf('=');
            if (i <= 0) continue;
            var pr = ziel.GetType().GetProperty(kv.Substring(0, i)) ?? throw new ArgumentException("unbekannte Einstellung " + kv);
            string w = kv.Substring(i + 1);
            object v = pr.PropertyType == typeof(bool) ? bool.Parse(w) : pr.PropertyType == typeof(int) ? int.Parse(w, CultureInfo.InvariantCulture)
                     : pr.PropertyType == typeof(decimal) ? decimal.Parse(w, CultureInfo.InvariantCulture) : (object)w;
            pr.SetValue(ziel, v);
            Console.WriteLine($"Einstellung {pr.Name} = {v}");
        }
    }
}

internal sealed class Sim
{
    private const decimal Tick = 0.25m;
    private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    private readonly KernBotIBS _s = new();
    public KernBotIBS Strategie => _s;
    private readonly List<Order> _active = new();
    private readonly string _csv;
    private readonly StreamWriter _out, _log;
    private decimal _price, _pos, _avg;
    private DateTime _now;
    private int _rejects, _fills;

    public Sim(string csv, string outCsv, bool eine, decimal geb)
    {
        _csv = csv;
        _out = new StreamWriter(outCsv);
        _out.WriteLine("t_utc,kommentar,richtung,menge,preis,pos_nach");
        _log = new StreamWriter(Path.ChangeExtension(outCsv, ".log"));
        _s.HandelAktiv = true;
        _s.EinePosition = eine;
        _s.GebuehrJeSeite = geb;
        _s.Feiertage = "";
        _s.KerzenzeitUtc = true;
    }

    public int Run()
    {
        LogExtensions.Sink = m => _log.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss} {m}");
        _s.SimOnOpen = OnOpen;
        _s.SimOnCancel = OnCancel;
        _s.SimOnModify = (o, n) => throw new InvalidOperationException("ModifyOrder wird nicht erwartet");
        _s.SimStart();
        var kerzen = _s.SimCandles;
        foreach (var line in File.ReadLines(_csv).Skip(1))
        {
            var p = line.Split(',');
            var t = DateTimeOffset.FromUnixTimeSeconds(long.Parse(p[0])).UtcDateTime;
            decimal o = decimal.Parse(p[1], Inv), h = decimal.Parse(p[2], Inv), l = decimal.Parse(p[3], Inv), c = decimal.Parse(p[4], Inv);
            decimal v = p.Length > 5 ? decimal.Parse(p[5], Inv) : 0m;                    // Volumen (optional, fuer ORB-EFF)
            _now = t;
            _price = o;
            var k = new IndicatorCandle { Open = o, High = o, Low = o, Close = o, Time = t };
            kerzen.Add(k);
            Pruefe(o, true);                                   // ruhende Orders: Luecke zur Eroeffnung
            _s.SimCalculate(kerzen.Count - 1);                 // Strategie wertet die gerade fertige Kerze aus (erster Tick der neuen)
            var pts = new List<decimal> { o };
            if (Math.Abs(o - h) <= Math.Abs(o - l)) { pts.Add(h); pts.Add(l); } else { pts.Add(l); pts.Add(h); }
            pts.Add(c);
            for (int i = 1; i < pts.Count && _active.Count > 0; i++)
            {
                decimal von = pts[i - 1], bis = pts[i];
                if (von == bis) continue;
                decimal step = bis > von ? Tick : -Tick;
                var xs = new List<decimal>();                                       // Ticks bis zum Zielpunkt, Zielpunkt selbst IMMER dabei
                for (decimal x = von + step; step > 0 ? x < bis : x > bis; x += step) xs.Add(x);
                xs.Add(bis);
                foreach (var x in xs)
                {
                    _now = t.AddSeconds(30);
                    _price = x;
                    k.High = Math.Max(k.High, x);
                    k.Low = Math.Min(k.Low, x);
                    k.Close = x;
                    Pruefe(x, false);
                    if (_active.Count == 0) break;
                }
            }
            k.High = h; k.Low = l; k.Close = c; k.Volume = v; _price = c;
        }
        _s.SimStop();
        _out.Flush();
        _log.Flush();
        Console.WriteLine($"fertig: {kerzen.Count} Kerzen, {_fills} Fuellungen, {_rejects} Ablehnungen, Position am Ende {_pos}, ruhende Orders {_active.Count}");
        return 0;
    }

    private void Pruefe(decimal x, bool eroeffnung)                           // Luecke zur Eroeffnung: Fuellung zum Eroeffnungskurs, sonst genau am Ausloeser
    {
        foreach (var o in _active.ToList())
        {
            if (o.State != OrderStates.Active) continue;
            bool kauf = o.Direction == OrderDirections.Buy;
            bool hit = o.Type == OrderTypes.Stop ? (kauf ? x >= o.TriggerPrice : x <= o.TriggerPrice)
                     : o.Type == OrderTypes.Limit && (kauf ? x <= o.Price : x >= o.Price);
            if (!hit) continue;
            _active.Remove(o);
            Fill(o, eroeffnung ? x : (o.Type == OrderTypes.Stop ? o.TriggerPrice : o.Price));
        }
    }

    private void Fill(Order o, decimal px)
    {
        _fills++;
        o.State = OrderStates.Done;
        o.Unfilled = 0;
        decimal q = o.Direction == OrderDirections.Buy ? o.QuantityToFill : -o.QuantityToFill;
        if (_pos == 0 || Math.Sign(_pos) == Math.Sign(q)) { _avg = (_avg * Math.Abs(_pos) + px * Math.Abs(q)) / (Math.Abs(_pos) + Math.Abs(q)); _pos += q; }
        else { _pos += q; if (_pos == 0) _avg = 0; else if (Math.Sign(_pos) == Math.Sign(q)) _avg = px; }
        _out.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss},{o.Comment},{(q > 0 ? "Kauf" : "Verkauf")},{Math.Abs(q).ToString(Inv)},{px.ToString(Inv)},{_pos.ToString(Inv)}");
        _s.SimTrade(new MyTrade { OrderDirection = o.Direction, Price = px, Volume = o.QuantityToFill, Time = _now, Order = o });
        _s.SimSetPosition(_pos, _avg);
        _s.SimOrderChanged(o);
    }

    private void OnOpen(Order o)
    {
        o.Unfilled = o.QuantityToFill;
        if (o.Type == OrderTypes.Market) { Fill(o, _price); return; }
        bool kauf = o.Direction == OrderDirections.Buy;
        if (o.Type == OrderTypes.Stop && (kauf ? o.TriggerPrice <= _price : o.TriggerPrice >= _price))
        {
            _rejects++;
            o.State = OrderStates.Failed;
            _log.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss} BROKER Ablehnung {o.Comment} trig {o.TriggerPrice} Kurs {_price}");
            _s.SimRegisterFailed(o, "Stop auf falscher Marktseite");
            return;
        }
        if (o.Type == OrderTypes.Limit && (kauf ? o.Price >= _price : o.Price <= _price)) { Fill(o, _price); return; }
        o.State = OrderStates.Active;
        _active.Add(o);
        _s.SimOrderChanged(o);
    }

    private void OnCancel(Order o)
    {
        if (o.State != OrderStates.Active) return;
        o.State = OrderStates.Done;
        o.SimMarkCanceled();
        _active.Remove(o);
        _s.SimOrderChanged(o);
    }
}
