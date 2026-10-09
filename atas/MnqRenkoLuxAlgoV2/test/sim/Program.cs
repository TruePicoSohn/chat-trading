#nullable enable
// Simulation des V2-Bots gegen einen Platzhalter-Broker (nur Test, nicht fuer ATAS).
//   sim <minuten.csv> <boxTicks> <ausgabeordner> [seed] [ignoreWicks]
//   smc <bricks.csv> <events.csv> <internal> <swing>
// Minuten-CSV: t (Unix-Sekunden UTC), o, h, l, c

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
    private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

    private static int Main(string[] args)
    {
        if (args.Length >= 4 && args[0] == "smc")
            return RunSmc(args[1], args[2], int.Parse(args[3]), int.Parse(args[4]));

        if (args.Length >= 4 && args[0] == "sim")
        {
            var seed = args.Length > 4 ? int.Parse(args[4]) : 1;
            var ignoreWicks = args.Length > 5 && args[5] == "1";
            return new Simulation(args[1], int.Parse(args[2]), args[3], seed, ignoreWicks).Run();
        }

        Console.WriteLine("sim <csv> <boxTicks> <outdir> [seed] [ignoreWicks] | smc <bricks.csv> <events.csv> <internal> <swing>");
        return 2;
    }

    private static int RunSmc(string bricksCsv, string outCsv, int internalLen, int swingLen)
    {
        var bars = new List<SmcBar>();
        foreach (var line in File.ReadLines(bricksCsv).Skip(1))
        {
            var p = line.Split(',');
            bars.Add(new SmcBar(decimal.Parse(p[2], Inv), decimal.Parse(p[3], Inv), decimal.Parse(p[4], Inv), decimal.Parse(p[5], Inv)));
        }

        var smc = new LuxAlgoStructure(internalLen, swingLen);
        var ev = new List<SmcEvent>();
        using var w = new StreamWriter(outCsv);
        w.WriteLine("bar,internal,bullish,kind,level,pivot");
        for (var i = 0; i < bars.Count; i++)
        {
            smc.Process(i, k => bars[k], ev);
            foreach (var e in ev)
                w.WriteLine($"{e.BreakBar},{(e.IsInternal ? 1 : 0)},{(e.Bullish ? 1 : 0)},{e.Kind},{e.Level.ToString(Inv)},{e.PivotBar}");
        }

        return 0;
    }
}

internal sealed class SimTradingManager : ITradingManager
{
    public List<Order> AllOrders { get; } = new();
    public IEnumerable<Order> Orders => AllOrders;
    public Position? Position { get; } = new();
}

internal sealed class Simulation
{
    private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
    private const decimal Tick = 0.25m;

    private readonly string _csv;
    private readonly decimal _box;
    private readonly string _outDir;
    private readonly Random _rnd;
    private readonly bool _ignoreWicks;
    private readonly MnqRenkoLuxAlgoChochBosV2 _s = new();
    private readonly SimTradingManager _tm = new();
    private readonly List<(long Due, Action Act)> _queue = new();
    private readonly List<Order> _active = new();
    private readonly TimeZoneInfo _ny = TimeZoneInfo.FindSystemTimeZoneById("America/New_York");

    private DateTime _now;
    private long _tickNo;
    private decimal _price;
    private decimal _pos;
    private decimal _avg;
    private decimal _realized;
    private bool _syncDelivery;

    // Renko
    private decimal _top;
    private decimal _bottom;
    private bool _haveBrick;

    // Pruefungen
    private readonly StreamWriter _log;
    private readonly List<string> _violations = new();
    private double _unprotectedSec;
    private DateTime _unprotectedSince = DateTime.MinValue;
    private int _unprotectedEpisodes;
    private int _entries, _adds, _exits, _stopFills, _rejects, _unexpected;
    private readonly Dictionary<DateTime, decimal> _dayPnl = new();
    private decimal _lastStopLong = decimal.MinValue, _lastStopShort = decimal.MaxValue;
    private int _monotonicViolations;
    private DateTime _flatViolationDay = DateTime.MinValue;

    public Simulation(string csv, int boxTicks, string outDir, int seed, bool ignoreWicks)
    {
        _csv = csv;
        _box = boxTicks * Tick;
        _outDir = outDir;
        _rnd = new Random(seed);
        _ignoreWicks = ignoreWicks;
        Directory.CreateDirectory(outDir);
        _log = new StreamWriter(Path.Combine(outDir, "log.txt"));
    }

    public int Run()
    {
        MnqRenkoLuxAlgoChochBosV2.UtcClock = () => _now;
        LogExtensions.Sink = m => _log.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss.fff} {m}");
        _s.TradingManager = _tm;
        _s.MaxDrawings = 1_000_000;
        _s.IgnoreRenkoWicks = _ignoreWicks;
        _s.SimOnNotify = m =>
        {
            _log.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss.fff} NOTIFY {m}");
            if (m.StartsWith("Unerwartete", StringComparison.Ordinal))
                _unexpected++;
        };
        _s.SimOnOpen = OnOpen;
        _s.SimOnModify = OnModify;
        _s.SimOnCancel = OnCancel;

        var minutes = File.ReadLines(_csv).Skip(1).Select(l => l.Split(',')).Select(p => (
            T: DateTimeOffset.FromUnixTimeSeconds(long.Parse(p[0])).UtcDateTime,
            O: decimal.Parse(p[1], Inv), H: decimal.Parse(p[2], Inv), L: decimal.Parse(p[3], Inv), C: decimal.Parse(p[4], Inv))).ToList();

        var startDay = minutes[0].T.Date.AddDays(5);
        var recalcDay = minutes[0].T.Date.AddDays(40);
        var restartDay = minutes[0].T.Date.AddDays(60);
        var started = false;
        var recalcDone = false;
        var restartDone = false;
        decimal prev = minutes[0].O;

        foreach (var m in minutes)
        {
            var pts = new List<decimal> { m.O };
            if (Math.Abs(m.O - m.H) <= Math.Abs(m.O - m.L)) { pts.Add(m.H); pts.Add(m.L); }
            else { pts.Add(m.L); pts.Add(m.H); }
            pts.Add(m.C);

            var path = new List<decimal>();
            var from = prev;
            foreach (var to in pts)
            {
                var step = to > from ? Tick : -Tick;
                for (var p = from; p != to; p += step)
                    path.Add(p + step);
                from = to;
            }

            if (path.Count == 0)
                path.Add(m.C);

            for (var i = 0; i < path.Count; i++)
            {
                _now = m.T.AddSeconds(59.0 * (i + 1) / path.Count);

                if (!started && _now >= startDay)
                {
                    started = true;
                    _s.SimStart();
                }

                if (started && !recalcDone && _now >= recalcDay && NyTime(_now).TimeOfDay > new TimeSpan(11, 0, 0))
                {
                    recalcDone = true;
                    _log.WriteLine($"{_now:O} SIM Neuberechnung, Position {_pos}");
                    for (var b = 0; b < _s.CurrentBar; b++)
                        _s.SimCalculate(b);
                }

                if (started && !restartDone && _now >= restartDay && NyTime(_now).TimeOfDay > new TimeSpan(12, 0, 0) && _pos == 0)
                {
                    restartDone = true;
                    _log.WriteLine($"{_now:O} SIM Stop/Start");
                    _s.SimStop();
                    _s.SimStart();
                }

                OnTick(path[i]);
            }

            prev = m.C;
        }

        _s.SimStop();
        Drain(long.MaxValue);
        Report();
        _log.Flush();
        return 0;
    }

    private DateTime NyTime(DateTime utc) => TimeZoneInfo.ConvertTimeFromUtc(utc, _ny);

    private void OnTick(decimal price)
    {
        _tickNo++;
        _price = price;
        _syncDelivery = _rnd.NextDouble() < 0.3;

        Drain(_tickNo);
        CheckStops();
        UpdateRenko(price);
        Drain(_tickNo);
        Checks();
    }

    private void UpdateRenko(decimal price)
    {
        var candles = _s.SimCandles;
        if (!_haveBrick)
        {
            _top = _bottom = price;
            _haveBrick = true;
            candles.Add(new IndicatorCandle { Open = price, High = price, Low = price, Close = price, Time = _now });
            _s.SimCalculate(0);
            return;
        }

        var cur = candles[^1];
        cur.High = Math.Max(cur.High, price);
        cur.Low = Math.Min(cur.Low, price);
        cur.Close = price;

        decimal? close = null;
        decimal open = 0m;
        if (price >= _top + _box)
        {
            open = _top;
            close = _top + _box;
        }
        else if (price <= _bottom - _box)
        {
            open = _bottom;
            close = _bottom - _box;
        }

        if (close == null)
        {
            _s.SimCalculate(candles.Count - 1);
            return;
        }

        cur.Open = open;
        cur.Close = close.Value;
        cur.High = Math.Max(cur.High, Math.Max(open, close.Value));
        cur.Low = Math.Min(cur.Low, Math.Min(open, close.Value));
        _top = Math.Max(open, close.Value);
        _bottom = Math.Min(open, close.Value);
        _s.SimCalculate(candles.Count - 1);

        candles.Add(new IndicatorCandle { Open = close.Value, High = price, Low = price, Close = price, Time = _now });
        _s.SimCalculate(candles.Count - 1);
    }

    //------------------------------------------------------------
    // Broker
    //------------------------------------------------------------

    private void Schedule(Action a)
    {
        if (_syncDelivery)
        {
            a();
            return;
        }

        _queue.Add((_tickNo + _rnd.Next(0, 4), a));
    }

    private void Drain(long upTo)
    {
        while (true)
        {
            var idx = _queue.FindIndex(q => q.Due <= upTo);
            if (idx < 0)
                return;
            var a = _queue[idx].Act;
            _queue.RemoveAt(idx);
            a();
        }
    }

    private string Id(Order o) => $"#{System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(o) % 100000}";

    private void B(string m) => _log.WriteLine($"{_now:yyyy-MM-dd HH:mm:ss.fff} BROKER {m}");

    private void OnOpen(Order o)
    {
        B($"open {Id(o)} {o.Type} {o.Direction} {o.QuantityToFill} trig {o.TriggerPrice} sync={_syncDelivery}");
        _tm.AllOrders.Add(o);
        o.Unfilled = o.QuantityToFill;
        Schedule(() =>
        {
            if (o.Type == OrderTypes.Market)
            {
                var px = o.Direction == OrderDirections.Buy ? _price + Tick : _price - Tick;
                var c = o.Comment ?? "";
                if (c.Contains("ENTRY")) { _entries++; CheckEntryTime(); }
                if (c.Contains("ADD")) { _adds++; CheckEntryTime(); }
                if (c.Contains("EXIT")) _exits++;
                Fill(o, px);
                return;
            }

            var wrong = o.Direction == OrderDirections.Sell ? o.TriggerPrice >= _price : o.TriggerPrice <= _price;
            if (wrong)
            {
                _rejects++;
                o.State = OrderStates.Failed;
                _s.SimRegisterFailed(o, "Stop auf falscher Marktseite");
                return;
            }

            o.State = OrderStates.Active;
            _active.Add(o);
            B($"active {Id(o)}");
            _s.SimOrderChanged(o);
        });
    }

    private void OnModify(Order old, Order n)
    {
        B($"modify {Id(old)}->{Id(n)} trig {n.TriggerPrice} qty {n.QuantityToFill} sync={_syncDelivery}");
        _tm.AllOrders.Add(n);
        Schedule(() =>
        {
            var wrong = n.Direction == OrderDirections.Sell ? n.TriggerPrice >= _price : n.TriggerPrice <= _price;
            if (old.State != OrderStates.Active || wrong)
            {
                B($"modify FAILED {Id(old)} state {old.State} wrong {wrong}");
                n.State = OrderStates.Failed;
                _s.SimModifyFailed(old, n, wrong ? "falsche Seite" : "Order nicht aktiv");
                return;
            }

            if (_rnd.NextDouble() < 0.5)
            {
                // Aenderung am selben Objekt: Ersatzobjekt bekommt keine Rueckmeldung
                B($"modify inplace {Id(old)}");
                old.TriggerPrice = n.TriggerPrice;
                old.QuantityToFill = n.QuantityToFill;
                old.Unfilled = n.QuantityToFill;
                _s.SimOrderChanged(old);
                return;
            }

            B($"modify ok {Id(old)}->{Id(n)}");
            old.State = OrderStates.Done;
            old.SimMarkCanceled();
            _active.Remove(old);
            n.State = OrderStates.Active;
            n.Unfilled = n.QuantityToFill;
            _active.Add(n);

            if (_rnd.NextDouble() < 0.5)
            {
                _s.SimOrderChanged(old);
                _s.SimOrderChanged(n);
            }
            else
            {
                _s.SimOrderChanged(n);
                _s.SimOrderChanged(old);
            }
        });
    }

    private void OnCancel(Order o)
    {
        B($"cancel req {Id(o)} state {o.State}");
        Schedule(() =>
        {
            B($"cancel exec {Id(o)} state {o.State}");
            if (o.State != OrderStates.Active)
                return;
            o.State = OrderStates.Done;
            o.SimMarkCanceled();
            _active.Remove(o);
            _s.SimOrderChanged(o);
        });
    }

    private void CheckStops()
    {
        foreach (var o in _active.ToList())
        {
            if (o.Type != OrderTypes.Stop || o.State != OrderStates.Active)
                continue;

            var hit = o.Direction == OrderDirections.Sell ? _price <= o.TriggerPrice : _price >= o.TriggerPrice;
            if (!hit)
                continue;

            _stopFills++;
            var px = o.Direction == OrderDirections.Sell ? o.TriggerPrice - Tick : o.TriggerPrice + Tick;
            _active.Remove(o);
            Fill(o, px);
        }
    }

    private void Fill(Order o, decimal px)
    {
        B($"fill {Id(o)} {o.Type} {o.Direction} {o.QuantityToFill} @ {px}");
        var signed = o.Direction == OrderDirections.Buy ? o.QuantityToFill : -o.QuantityToFill;

        // Buchhaltung Broker
        _realized -= Math.Abs(signed) * 0.5m;
        if (_pos == 0 || Math.Sign(_pos) == Math.Sign(signed))
        {
            _avg = (_avg * Math.Abs(_pos) + px * Math.Abs(signed)) / (Math.Abs(_pos) + Math.Abs(signed));
            _pos += signed;
        }
        else
        {
            var closing = Math.Min(Math.Abs(signed), Math.Abs(_pos));
            _realized += (px - _avg) * closing * Math.Sign(_pos) * 2m;
            var rest = Math.Abs(signed) - closing;
            _pos += signed;
            if (_pos == 0) _avg = 0;
            else if (rest > 0) _avg = px;
        }

        var day = NyTime(_now).AddHours(6).Date;
        _dayPnl[day] = _realized;

        o.Unfilled = 0;
        o.State = OrderStates.Done;
        var trade = new MyTrade { OrderDirection = o.Direction, Price = px, Volume = o.QuantityToFill, Time = _now, Order = o };
        var pos = _pos;
        var avg = _avg;

        var steps = new List<Action>
        {
            () => _s.SimTrade(trade),
            () => { _tm.Position!.Volume = pos; _s.SimSetPosition(pos, avg); },
            () => _s.SimOrderChanged(o)
        };

        foreach (var step in steps.OrderBy(_ => _rnd.Next()))
            step();

        if (_pos == 0)
        {
            foreach (var a in _active.Where(x => x.AutoCancel).ToList())
            {
                a.State = OrderStates.Done;
                a.SimMarkCanceled();
                _active.Remove(a);
                _s.SimOrderChanged(a);
            }
        }
    }

    //------------------------------------------------------------
    // Pruefungen
    //------------------------------------------------------------

    private void CheckEntryTime()
    {
        var t = NyTime(_now).TimeOfDay;
        if (t < new TimeSpan(9, 30, 0) || t >= new TimeSpan(15, 45, 5))
            _violations.Add($"{_now:O} Einstieg ausserhalb Fenster (NY {t})");
    }

    private void Checks()
    {
        if (Math.Abs(_pos) > 20)
            _violations.Add($"{_now:O} Position {_pos} > 20");

        var protectedOk = _pos == 0 || _active.Any(o => o.Type == OrderTypes.Stop && o.State == OrderStates.Active &&
                                                         o.Direction == (_pos > 0 ? OrderDirections.Sell : OrderDirections.Buy) &&
                                                         o.QuantityToFill >= Math.Abs(_pos));
        if (!protectedOk)
        {
            if (_unprotectedSince == DateTime.MinValue)
                _unprotectedSince = _now;
        }
        else if (_unprotectedSince != DateTime.MinValue)
        {
            var sec = (_now - _unprotectedSince).TotalSeconds;
            _unprotectedSec += sec;
            if (sec > 3)
            {
                _unprotectedEpisodes++;
                _log.WriteLine($"{_now:O} SIM ungeschuetzt {sec:F1}s");
            }
            _unprotectedSince = DateTime.MinValue;
        }

        // Stop darf innerhalb eines Trades nur nachgezogen werden
        if (_pos > 0)
        {
            foreach (var o in _active.Where(o => o.Type == OrderTypes.Stop && o.Direction == OrderDirections.Sell))
            {
                if (o.TriggerPrice < _lastStopLong)
                {
                    _monotonicViolations++;
                    _log.WriteLine($"{_now:O} SIM Stop zurueck {_lastStopLong} -> {o.TriggerPrice}");
                }
                _lastStopLong = Math.Max(_lastStopLong, o.TriggerPrice);
            }
        }
        else
        {
            _lastStopLong = decimal.MinValue;
        }

        if (_pos < 0)
        {
            foreach (var o in _active.Where(o => o.Type == OrderTypes.Stop && o.Direction == OrderDirections.Buy))
            {
                if (o.TriggerPrice > _lastStopShort)
                {
                    _monotonicViolations++;
                    _log.WriteLine($"{_now:O} SIM Stop zurueck {_lastStopShort} -> {o.TriggerPrice}");
                }
                _lastStopShort = Math.Min(_lastStopShort, o.TriggerPrice);
            }
        }
        else
        {
            _lastStopShort = decimal.MaxValue;
        }

        var ny = NyTime(_now).TimeOfDay;
        if (_pos != 0 && ny >= new TimeSpan(15, 55, 10) && ny < new TimeSpan(18, 0, 0) && _flatViolationDay != _now.Date)
        {
            _flatViolationDay = _now.Date;
            _violations.Add($"{_now:O} Position {_pos} nach Flat-Zeit");
        }
    }

    private void Report()
    {
        // Bricks und Struktur-Ereignisse fuer den Abgleich mit der Pine-Referenz
        using (var w = new StreamWriter(Path.Combine(_outDir, "bricks.csv")))
        {
            w.WriteLine("bar,time,o,h,l,c");
            var candles = _s.SimCandles;
            for (var i = 0; i < candles.Count - 1; i++)
            {
                var c = candles[i];
                var h = _ignoreWicks ? Math.Max(c.Open, c.Close) : c.High;
                var l = _ignoreWicks ? Math.Min(c.Open, c.Close) : c.Low;
                w.WriteLine($"{i},{c.Time:O},{c.Open.ToString(Inv)},{h.ToString(Inv)},{l.ToString(Inv)},{c.Close.ToString(Inv)}");
            }
        }

        using (var w = new StreamWriter(Path.Combine(_outDir, "strategy_labels.csv")))
        {
            w.WriteLine("tag,text,bar,price");
            foreach (var kv in _s.Labels.OrderBy(k => k.Key, StringComparer.Ordinal))
                w.WriteLine($"{kv.Key},{kv.Value.Text},{kv.Value.Bar},{kv.Value.Price.ToString(Inv)}");
        }

        var days = _dayPnl.OrderBy(k => k.Key).ToList();
        decimal prevCum = 0, worstDay = 0, bestDay = 0;
        foreach (var kv in days)
        {
            var d = kv.Value - prevCum;
            worstDay = Math.Min(worstDay, d);
            bestDay = Math.Max(bestDay, d);
            prevCum = kv.Value;
        }

        var lines = new List<string>
        {
            $"Bricks: {_s.SimCandles.Count - 1}, Ticks: {_tickNo}",
            $"Einstiege {_entries}, Nachkaeufe {_adds}, Ausstiege {_exits}, Stop-Fills {_stopFills}, abgelehnte Stops {_rejects}",
            $"Netto (Broker, inkl. 0,5 $/Seite + 1 Tick Slippage): {_realized:F0} $ an {days.Count} Tagen; schlechtester Tag {worstDay:F0} $, bester {bestDay:F0} $",
            $"Ungeschuetzt gesamt {_unprotectedSec:F1}s, Episoden >3s: {_unprotectedEpisodes}",
            $"Stop zurueckgesetzt: {_monotonicViolations}, unerwartete Positionen: {_unexpected}",
            $"Regelverstoesse: {_violations.Count}"
        };
        lines.AddRange(_violations.Take(20));
        File.WriteAllLines(Path.Combine(_outDir, "report.txt"), lines);
        foreach (var l in lines)
            Console.WriteLine(l);
    }
}
