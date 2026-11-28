#nullable enable
// Platzhalter fuer die ATAS-API (Kopie mit Orderflow: Footprint je Kerze, CumulativeTrade) (nur fuer Compile-Pruefung und Simulation hier).
// Signaturen nach docs.atas.net (ChartStrategy, Indicator, Order, MyTrade,
// TrendLine, AddText). Im echten Build werden die ATAS-DLLs verwendet.
// Die Simulations-Mechanik (Broker, Kerzen) steckt im Teil "SIM" von ChartStrategy.

using System;
using System.Collections.Generic;

#if STUB_ALL || STUB_OFT
namespace OFT.Attributes
{
    [AttributeUsage(AttributeTargets.Property)]
    public sealed class ParameterAttribute : Attribute
    {
    }
}
#endif

#if STUB_ALL || STUB_UTILS
namespace Utils.Common.Logging
{
    public static class LogExtensions
    {
        public static Action<string>? Sink;

        public static void LogInfo(this object source, string message) => Sink?.Invoke("INFO  " + message);
        public static void LogWarn(this object source, string message) => Sink?.Invoke("WARN  " + message);
        public static void LogDebug(this object source, string message) => Sink?.Invoke("DEBUG " + message);
        public static void LogError(this object source, string message, Exception? ex = null) => Sink?.Invoke("ERROR " + message + " " + ex);
    }

    public enum LoggingLevel
    {
        Debug,
        Info,
        Warning,
        Error
    }
}
#endif

#if STUB_ALL || STUB_DFC
namespace ATAS.DataFeedsCore
{
    public enum OrderDirections { Buy = 0, Sell = 1 }

    public enum OrderStates { None = 0, Active = 1, Done = 2, Failed = 3 }

    public enum OrderTypes { Limit = 0, Market = 1, Stop = 2, StopLimit = 3, Unknown }

    public class Security
    {
        public string? Code { get; set; }
    }

    public class Portfolio
    {
        public string? AccountID { get; set; }
    }

    public class Position
    {
        public decimal Volume { get; set; }
    }

    public class Order
    {
        private bool _canceled;

        public string? Id { get; set; }
        public Security? Security { get; set; }
        public Portfolio? Portfolio { get; set; }
        public OrderTypes Type { get; set; }
        public OrderDirections Direction { get; set; }
        public decimal TriggerPrice { get; set; }
        public decimal Price { get; set; }
        public decimal QuantityToFill { get; set; }
        public decimal Unfilled { get; set; }
        public string? Comment { get; set; }
        public DateTime Time { get; set; }
        public OrderStates State { get; set; }
        public bool Canceled => _canceled;
        public bool AutoCancel { get; set; }

        public Order Clone() => (Order)MemberwiseClone();

        // nur Simulation
        public void SimMarkCanceled() => _canceled = true;
    }

    public class MyTrade
    {
        public OrderDirections OrderDirection { get; set; }
        public decimal Price { get; set; }
        public decimal Volume { get; set; }
        public DateTime Time { get; set; }
        public Order? Order { get; set; }
    }
}
#endif

#if STUB_ALL || STUB_IND
namespace ATAS.Indicators
{
    using ATAS.DataFeedsCore;
    using ATAS.Indicators.Drawing;

    public class PriceVolumeInfo
    {
        public decimal Price { get; set; }
        public decimal Volume { get; set; }
        public decimal Ask { get; set; }
        public decimal Bid { get; set; }
    }

    public enum TradeDirection { Between = 0, Buy = 1, Sell = 2 }

    public class MarketDataArg
    {
        public decimal Price { get; set; }
        public decimal Volume { get; set; }
        public DateTime Time { get; set; }
        public TradeDirection Direction { get; set; }
    }

    public class CumulativeTrade
    {
        public decimal FirstPrice { get; set; }
        public decimal Lastprice { get; set; }
        public decimal Volume { get; set; }
        public DateTime Time { get; set; }
        public TradeDirection Direction { get; set; }
        public List<MarketDataArg> Ticks { get; set; } = new();
    }

    public class IndicatorCandle
    {
        public decimal Open { get; set; }
        public decimal High { get; set; }
        public decimal Low { get; set; }
        public decimal Close { get; set; }
        public decimal Volume { get; set; }
        public DateTime Time { get; set; }
        public DateTime LastTime { get; set; }
        // nur Simulation: Footprint je Preisstufe
        public SortedDictionary<decimal, PriceVolumeInfo> SimLevels { get; } = new();
        public PriceVolumeInfo? MaxVolumePriceInfo
        {
            get { PriceVolumeInfo? m = null; foreach (var v in SimLevels.Values) if (m == null || v.Volume > m.Volume) m = v; return m; }   // Gleichstand: tiefster Preis
        }
        public IEnumerable<PriceVolumeInfo> GetAllPriceLevels() => SimLevels.Values;
        public PriceVolumeInfo? GetPriceVolumeInfo(decimal price) => SimLevels.TryGetValue(price, out var v) ? v : null;
    }

    public interface IInstrumentInfo
    {
        decimal TickSize { get; }
        int TimeZone { get; }
    }

    public class InstrumentInfo : IInstrumentInfo
    {
        public decimal TickSize { get; set; } = 0.25m;
        public int TimeZone { get; set; }
    }

    public interface ITradingManager
    {
        IEnumerable<Order> Orders { get; }
        Position? Position { get; }
    }

    public interface IDataSeries
    {
    }

    public class PaintbarsDataSeries : IDataSeries
    {
        private readonly Dictionary<int, System.Windows.Media.Color?> _values = new();

        public PaintbarsDataSeries(string name)
        {
            Name = name;
        }

        public string Name { get; }
        public bool IsHidden { get; set; }

        public System.Windows.Media.Color? this[int bar]
        {
            get => _values.TryGetValue(bar, out var c) ? c : null;
            set => _values[bar] = value;
        }
    }

    public class SyncDictionary<TKey, TValue> : Dictionary<TKey, TValue> where TKey : notnull
    {
    }

    public abstract class Indicator
    {
        protected Indicator(bool useCandles = false)
        {
            DataSeries.Add(new PaintbarsDataSeries("default"));
        }

        public string Name { get; set; } = "";
        public bool DenyToChangePanel { get; set; }
        public List<IDataSeries> DataSeries { get; } = new();
        public List<TrendLine> TrendLines { get; } = new();
        public SyncDictionary<string, DrawingText> Labels { get; set; } = new();

        public int CurrentBar => SimCandles.Count;
        public IInstrumentInfo? InstrumentInfo { get; set; } = new InstrumentInfo();
        public ITradingManager? TradingManager { get; set; }

        // nur Simulation
        public List<IndicatorCandle> SimCandles { get; } = new();

        public IndicatorCandle GetCandle(int bar)
        {
            if (bar < 0 || bar >= SimCandles.Count)
                throw new ArgumentOutOfRangeException(nameof(bar), $"GetCandle({bar}) bei CurrentBar={SimCandles.Count}");
            return SimCandles[bar];
        }

        protected DrawingText AddText(string tag, string text, bool isAbovePrice, int bar, decimal price,
            System.Drawing.Color textColor, System.Drawing.Color outlineColor, System.Drawing.Color fillColor,
            float fontSize, DrawingText.TextAlign align, bool autoSize = false)
        {
            var t = new DrawingText(text, bar, price, isAbovePrice);
            Labels[tag] = t;
            return t;
        }

        protected abstract void OnCalculate(int bar, decimal value);
        protected virtual void OnCumulativeTrade(CumulativeTrade trade) { }
        protected virtual void OnUpdateCumulativeTrade(CumulativeTrade trade) { }
        public void SimCumulativeTrade(CumulativeTrade t) => OnCumulativeTrade(t);

        // nur Simulation
        public void SimCalculate(int bar) => OnCalculate(bar, 0m);
    }
}

namespace ATAS.Indicators.Drawing
{
    public class DrawingText
    {
        public enum TextAlign
        {
            Left,
            Center,
            Right
        }

        public DrawingText(string text, int bar, decimal price, bool above)
        {
            Text = text;
            Bar = bar;
            Price = price;
            Above = above;
        }

        public string Text { get; set; }
        public int Bar { get; set; }
        public decimal Price { get; set; }
        public bool Above { get; set; }
    }

    public class TrendLine
    {
        public TrendLine(int firstBar, decimal firstPrice, int secondBar, decimal secondPrice, System.Drawing.Pen pen)
        {
            FirstBar = firstBar;
            FirstPrice = firstPrice;
            SecondBar = secondBar;
            SecondPrice = secondPrice;
            Pen = pen;
        }

        public System.Drawing.Pen Pen { get; set; }
        public int FirstBar { get; set; }
        public int SecondBar { get; set; }
        public decimal FirstPrice { get; set; }
        public decimal SecondPrice { get; set; }
        public bool IsRay { get; set; }
    }
}
#endif

#if STUB_ALL || STUB_STRAT
namespace ATAS.Strategies.Chart
{
    using ATAS.DataFeedsCore;
    using ATAS.Indicators;
    using Utils.Common.Logging;

    public abstract partial class ChartStrategy : Indicator
    {
        protected ChartStrategy(bool useCandles = false) : base(useCandles)
        {
        }

        public decimal CurrentPosition { get; protected set; }
        public decimal AveragePrice { get; protected set; }
        public decimal OpenPnL { get; protected set; }
        public decimal ClosedPnL { get; protected set; }
        public Security? Security { get; set; } = new();
        public Portfolio? Portfolio { get; set; } = new();
        public IEnumerable<Order> Orders => SimOrders;

        public List<Order> SimOrders { get; } = new();
        public bool SimStarted { get; set; }
        public Action<Order>? SimOnOpen;
        public Action<Order, Order>? SimOnModify;
        public Action<Order>? SimOnCancel;
        public Action<string>? SimOnNotify;

        public void OpenOrder(Order order)
        {
            SimOrders.Add(order);
            SimOnOpen?.Invoke(order);
        }

        public void ModifyOrder(Order order, Order newOrder)
        {
            SimOrders.Add(newOrder);
            SimOnModify?.Invoke(order, newOrder);
        }

        public void CancelOrder(Order order) => SimOnCancel?.Invoke(order);

        // Standard: Strategie gestartet und letzte Bar
        protected virtual bool CanProcess(int bar) => SimStarted && bar == CurrentBar - 1;

        protected void RaiseShowNotification(string message, string? title = null, LoggingLevel level = LoggingLevel.Info)
            => SimOnNotify?.Invoke(message);

        protected decimal ShrinkPrice(decimal price) => Math.Round(price / 0.25m) * 0.25m;

        protected virtual void OnStarted() { }
        protected virtual void OnStopping() { }
        protected virtual void OnCurrentPositionChanged() { }
        protected virtual void OnNewMyTrade(MyTrade myTrade) { }
        protected virtual void OnOrderChanged(Order order) { }
        protected virtual void OnOrderRegisterFailed(Order order, string message) { }
        protected virtual void OnOrderModifyFailed(Order order, Order newOrder, string error) { }
        protected virtual void OnOrderCancelFailed(Order order, string message) { }

        // nur Simulation: Rueckrufe von aussen ausloesen
        public void SimStart() { SimStarted = true; OnStarted(); }
        public void SimStop() { OnStopping(); SimStarted = false; }
        public void SimSetPosition(decimal pos, decimal avg) { CurrentPosition = pos; AveragePrice = avg; OnCurrentPositionChanged(); }
        public void SimTrade(MyTrade t) => OnNewMyTrade(t);
        public void SimOrderChanged(Order o) => OnOrderChanged(o);
        public void SimRegisterFailed(Order o, string m) => OnOrderRegisterFailed(o, m);
        public void SimModifyFailed(Order o, Order n, string m) => OnOrderModifyFailed(o, n, m);
    }
}
#endif

#if SIM_SYSTEM_STUBS
// Windows-Typen, die es unter Linux nicht gibt (nur Simulation)
namespace System.Windows.Media
{
    public struct Color
    {
        public byte A, R, G, B;

        public static Color FromRgb(byte r, byte g, byte b) => new() { A = 255, R = r, G = g, B = b };
    }
}

namespace System.Drawing
{
    public class Pen
    {
        public Pen(Color color, float width)
        {
            Color = color;
            Width = width;
        }

        public Color Color { get; set; }
        public float Width { get; set; }
        public Drawing2D.DashStyle DashStyle { get; set; }
    }
}

namespace System.Drawing.Drawing2D
{
    public enum DashStyle { Solid, Dash, Dot, DashDot, DashDotDot, Custom }
}
#endif
