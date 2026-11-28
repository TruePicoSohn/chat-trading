#nullable enable
// Tick-Simulation des ATAS-Bots VAAbsorption (nur Test, nicht fuer ATAS).
//   dotnet run -c Release -- <fills.csv> <ticks_tag1.csv> [ticks_tag2.csv ...]
// Tick-CSV ohne Kopf: t (ns UTC), Preis, Menge, Seite (1 = Kaeufer-Aggressor, -1 = Verkaeufer, 0 = unbekannt).
// 1-Min-Kerzen mit Footprint (Volumen/Ask/Bid je Preis) und CumulativeTrades (gleicher Zeitstempel + Seite) werden daraus gebaut.
// Broker wie der Python-Test r699: Markt = aktueller Tick + 1 Tick Schlupf; Stop = Beruehrung, Fuellung 1 Tick schlechter;
// Limit-Ziel erst, wenn der Kurs 1 Tick durchlaeuft, Fuellung am Limit. Stops vor Zielen im selben Tick.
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
        if (a.Length < 2) { Console.WriteLine("<fills.csv> <ticks...>"); return 2; }
        var sim = new Sim(a[0]);
        var dateien = a.Skip(1).Where(x => !x.Contains('=')).ToList();
        foreach (var kv in a.Skip(1).Where(x => x.Contains('=')))
        {
            int i = kv.IndexOf('='); var pr = typeof(VAAbsorption).GetProperty(kv[..i]) ?? throw new ArgumentException(kv); string w = kv[(i + 1)..];
            object v = pr.PropertyType == typeof(bool) ? bool.Parse(w) : pr.PropertyType == typeof(int) ? int.Parse(w) : pr.PropertyType == typeof(decimal) ? decimal.Parse(w, CultureInfo.InvariantCulture)
                     : pr.PropertyType.IsEnum ? Enum.Parse(pr.PropertyType, w) : (object)w;
            pr.SetValue(sim.S, v); Console.WriteLine($"Einstellung {pr.Name} = {v}");
        }
        return sim.Run(dateien);
    }
}

internal sealed class Sim
{
    private const decimal Tick = 0.25m;
    private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    public readonly VAAbsorption S = new();
    private readonly List<Order> _active = new();
    private readonly StreamWriter _out, _log;
    private decimal _price, _pos, _avg;
    private DateTime _now;
    private int _fills, _rejects;

    public Sim(string outCsv)
    {
        _out = new StreamWriter(outCsv); _out.WriteLine("t_utc,kommentar,richtung,menge,preis,pos_nach");
        _log = new StreamWriter(Path.ChangeExtension(outCsv, ".log"));
        S.HandelAktiv = true; S.Feiertage = ""; S.KerzenzeitUtc = true;
    }

    public int Run(List<string> dateien)
    {
        LogExtensions.Sink = m => _log.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss.fff} {m}");
        S.SimOnOpen = OnOpen; S.SimOnCancel = OnCancel; S.SimOnModify = (o, n) => throw new InvalidOperationException("ModifyOrder nicht erwartet");
        S.SimStart();
        var kerzen = S.SimCandles; IndicatorCandle? k = null; long kMin = long.MinValue;
        long tGrp = long.MinValue; var grp = new List<(decimal p, decimal s, int sd)>();
        void Flush()
        {
            if (grp.Count == 0) return;
            foreach (int sd in new[] { 1, -1 })
            {
                var g = grp.Where(x => x.sd == sd).ToList(); if (g.Count == 0) continue;
                var dt = DateTime.UnixEpoch.AddTicks(tGrp / 100);
                var ct = new CumulativeTrade { Time = dt, Direction = sd > 0 ? TradeDirection.Buy : TradeDirection.Sell, FirstPrice = g[0].p, Lastprice = g[^1].p, Volume = g.Sum(x => x.s) };
                foreach (var x in g) ct.Ticks.Add(new MarketDataArg { Price = x.p, Volume = x.s, Time = dt, Direction = ct.Direction });
                S.SimCumulativeTrade(ct);
            }
            grp.Clear();
        }
        foreach (var f in dateien)
            foreach (var line in File.ReadLines(f))
            {
                var p = line.Split(',');
                long t = long.Parse(p[0]); decimal px = decimal.Parse(p[1], Inv), sz = decimal.Parse(p[2], Inv); int sd = int.Parse(p[3]);
                if (t != tGrp) { Flush(); tGrp = t; }
                long mi = t / 60_000_000_000L;
                _now = DateTime.UnixEpoch.AddTicks(t / 100); _price = px;
                if (mi != kMin)                                                  // neue Minute: vorige Kerze ist fertig
                {
                    k = new IndicatorCandle { Open = px, High = px, Low = px, Close = px, Time = DateTime.UnixEpoch.AddMinutes(mi) };
                    kerzen.Add(k); kMin = mi;
                    S.SimCalculate(kerzen.Count - 1);
                }
                k!.High = Math.Max(k.High, px); k.Low = Math.Min(k.Low, px); k.Close = px; k.Volume += sz;
                if (!k.SimLevels.TryGetValue(px, out var lv)) { lv = new PriceVolumeInfo { Price = px }; k.SimLevels[px] = lv; }
                lv.Volume += sz; if (sd > 0) lv.Ask += sz; else if (sd < 0) lv.Bid += sz;
                grp.Add((px, sz, sd));
                Pruefe(px);
            }
        Flush(); S.SimStop(); _out.Flush(); _log.Flush();
        Console.WriteLine($"fertig: {kerzen.Count} Kerzen, {_fills} Fuellungen, {_rejects} Ablehnungen, Position am Ende {_pos}");
        return 0;
    }

    private void Pruefe(decimal x)
    {
        foreach (var o in _active.Where(o => o.Type == OrderTypes.Stop).Concat(_active.Where(o => o.Type == OrderTypes.Limit)).ToList())
        {
            if (o.State != OrderStates.Active) continue;
            bool kauf = o.Direction == OrderDirections.Buy;
            if (o.Type == OrderTypes.Stop && (kauf ? x >= o.TriggerPrice : x <= o.TriggerPrice)) { _active.Remove(o); Fill(o, o.TriggerPrice + (kauf ? Tick : -Tick)); }
            else if (o.Type == OrderTypes.Limit && (kauf ? x <= o.Price - Tick : x >= o.Price + Tick)) { _active.Remove(o); Fill(o, o.Price); }
        }
    }

    private void Fill(Order o, decimal px)
    {
        _fills++; o.State = OrderStates.Done; o.Unfilled = 0;
        decimal q = o.Direction == OrderDirections.Buy ? o.QuantityToFill : -o.QuantityToFill;
        if (_pos == 0 || Math.Sign(_pos) == Math.Sign(q)) { _avg = (_avg * Math.Abs(_pos) + px * Math.Abs(q)) / (Math.Abs(_pos) + Math.Abs(q)); _pos += q; }
        else { _pos += q; if (_pos == 0) _avg = 0; else if (Math.Sign(_pos) == Math.Sign(q)) _avg = px; }
        _out.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss.fff},{o.Comment},{(q > 0 ? "Kauf" : "Verkauf")},{Math.Abs(q).ToString(Inv)},{px.ToString(Inv)},{_pos.ToString(Inv)}");
        S.SimTrade(new MyTrade { OrderDirection = o.Direction, Price = px, Volume = o.QuantityToFill, Time = _now, Order = o });
        S.SimSetPosition(_pos, _avg); S.SimOrderChanged(o);
    }

    private void OnOpen(Order o)
    {
        o.Unfilled = o.QuantityToFill; bool kauf = o.Direction == OrderDirections.Buy;
        if (o.Type == OrderTypes.Market) { Fill(o, _price + (kauf ? Tick : -Tick)); return; }
        if (o.Type == OrderTypes.Stop && (kauf ? o.TriggerPrice <= _price : o.TriggerPrice >= _price))
        { _rejects++; o.State = OrderStates.Failed; _log.WriteLine($"{_now:HH:mm:ss} BROKER Ablehnung {o.Comment} trig {o.TriggerPrice} Kurs {_price}"); S.SimRegisterFailed(o, "Stop auf falscher Seite"); return; }
        o.State = OrderStates.Active; _active.Add(o); S.SimOrderChanged(o);
    }

    private void OnCancel(Order o)
    {
        if (o.State != OrderStates.Active) return;
        o.State = OrderStates.Done; o.SimMarkCanceled(); _active.Remove(o); S.SimOrderChanged(o);
    }
}
