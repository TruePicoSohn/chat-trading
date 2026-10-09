#nullable enable

// MNQ Renko | LuxAlgo CHoCH/BOS V2  (ATAS Windows, ChartStrategy)
//
// Neuaufbau des FIX7-Bots. Erkennung = 1:1-Port der LuxAlgo-"Smart Money
// Concepts"-Funktionen leg(), getCurrentStructure() und der Bruchlogik aus
// displayStructure() (intern Laenge 5, Swing Laenge 50). Sonst nichts aus dem
// LuxAlgo-Skript.
//
// Handel (nur auf der Live-Bar, CanProcess):
//   interner CHoCH        -> Einstieg (flat) bzw. Ausstieg + Umkehr (Gegenposition)
//   interner BOS (Richtung)-> Stop nachziehen (Einstand / internes Tief|Hoch) + optional +2 Kontrakte
//   n Bricks nach Einstieg -> Stop auf Einstand, nur wenn der Kurs schon darueber liegt
// Risiko: Kontrakte aus $-Risiko je Trade, Tagesverlust-Limit, optionales Tagesziel,
// Flat zum Sessionende, harte Obergrenze 20.

using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using ATAS.DataFeedsCore;
using ATAS.Indicators;
using ATAS.Indicators.Drawing;
using ATAS.Strategies.Chart;
using Utils.Common.Logging;
using DashStyle = System.Drawing.Drawing2D.DashStyle;
using DrawingColor = System.Drawing.Color;
using DrawingPen = System.Drawing.Pen;
using MediaColor = System.Windows.Media.Color;

namespace MNQStrategies
{
    //================================================================
    // LuxAlgo-Struktur (ohne ATAS-Abhaengigkeit, einzeln testbar)
    //================================================================

    public readonly struct SmcBar
    {
        public SmcBar(decimal open, decimal high, decimal low, decimal close)
        {
            Open = open;
            High = high;
            Low = low;
            Close = close;
        }

        public decimal Open { get; }
        public decimal High { get; }
        public decimal Low { get; }
        public decimal Close { get; }
    }

    public enum SmcKind
    {
        Bos,
        Choch
    }

    public sealed class SmcEvent
    {
        public SmcEvent(bool isInternal, bool bullish, SmcKind kind, decimal level, int pivotBar, int breakBar)
        {
            IsInternal = isInternal;
            Bullish = bullish;
            Kind = kind;
            Level = level;
            PivotBar = pivotBar;
            BreakBar = breakBar;
        }

        public bool IsInternal { get; }
        public bool Bullish { get; }
        public SmcKind Kind { get; }
        public decimal Level { get; }
        public int PivotBar { get; }
        public int BreakBar { get; }
    }

    // Pine-Semantik: na-Vergleiche sind falsch, ta.change() ist auf der ersten
    // Bar na, ta.crossover(a, b) = a > b und a[1] <= b[1] (b ist eine Serie).
    public sealed class LuxAlgoStructure
    {
        public const int Bullish = 1;
        public const int Bearish = -1;

        private sealed class Pivot
        {
            public decimal? Current;
            public decimal? Last;
            public bool Crossed;
            public int BarIndex = -1;
        }

        private sealed class Structure
        {
            public readonly Pivot High = new();
            public readonly Pivot Low = new();
            public int Leg;                 // var leg = 0  (0 = BEARISH_LEG, 1 = BULLISH_LEG)
            public int? PreviousLeg;        // fuer ta.change(leg)
            public int Bias;                // trend.bias: 0, BULLISH, BEARISH
            public decimal? PrevHighLevel;  // Serienhistorie des crossover-Arguments
            public decimal? PrevLowLevel;   // Serienhistorie des crossunder-Arguments
        }

        private readonly Structure _internal = new();
        private readonly Structure _swing = new();
        private decimal? _prevClose;

        public LuxAlgoStructure(int internalLength = 5, int swingLength = 50, bool confluenceFilter = false)
        {
            InternalLength = internalLength;
            SwingLength = swingLength;
            ConfluenceFilter = confluenceFilter;
        }

        public int InternalLength { get; set; }
        public int SwingLength { get; set; }
        public bool ConfluenceFilter { get; set; }
        public int LastBar { get; private set; } = -1;

        public decimal? InternalHigh => _internal.High.Current;
        public decimal? InternalLow => _internal.Low.Current;
        public decimal? SwingHigh => _swing.High.Current;
        public decimal? SwingLow => _swing.Low.Current;
        public int InternalBias => _internal.Bias;
        public int SwingBias => _swing.Bias;

        public void Reset()
        {
            ResetStructure(_internal);
            ResetStructure(_swing);
            _prevClose = null;
            LastBar = -1;
        }

        // Muss fuer bar = 0, 1, 2, ... lueckenlos aufgerufen werden.
        public void Process(int bar, Func<int, SmcBar> getBar, List<SmcEvent> events)
        {
            events.Clear();
            if (bar != LastBar + 1)
                throw new InvalidOperationException($"LuxAlgoStructure: Bar {bar} erwartet {LastBar + 1}");

            var b = getBar(bar);

            // Pine-Reihenfolge: getCurrentStructure(swingsLengthInput,false),
            // getCurrentStructure(5,false,true), displayStructure(true), displayStructure()
            UpdatePivots(bar, Math.Max(1, SwingLength), _swing, getBar);
            UpdatePivots(bar, Math.Max(1, InternalLength), _internal, getBar);
            DisplayStructure(bar, b, true, events);
            DisplayStructure(bar, b, false, events);

            _prevClose = b.Close;
            LastBar = bar;
        }

        private static void ResetStructure(Structure s)
        {
            s.High.Current = s.High.Last = null;
            s.High.Crossed = false;
            s.High.BarIndex = -1;
            s.Low.Current = s.Low.Last = null;
            s.Low.Crossed = false;
            s.Low.BarIndex = -1;
            s.Leg = 0;
            s.PreviousLeg = null;
            s.Bias = 0;
            s.PrevHighLevel = null;
            s.PrevLowLevel = null;
        }

        // leg(size): newLegHigh = high[size] > ta.highest(size); newLegLow = low[size] < ta.lowest(size)
        private static int Leg(int bar, int size, Structure s, Func<int, SmcBar> getBar)
        {
            if (bar >= size)
            {
                var highest = decimal.MinValue;
                var lowest = decimal.MaxValue;
                for (var k = bar - size + 1; k <= bar; k++)
                {
                    var c = getBar(k);
                    if (c.High > highest)
                        highest = c.High;
                    if (c.Low < lowest)
                        lowest = c.Low;
                }

                var pivot = getBar(bar - size);
                if (pivot.High > highest)
                    s.Leg = 0;
                else if (pivot.Low < lowest)
                    s.Leg = 1;
            }

            return s.Leg;
        }

        // getCurrentStructure(size, false, internal)
        private static void UpdatePivots(int bar, int size, Structure s, Func<int, SmcBar> getBar)
        {
            var currentLeg = Leg(bar, size, s, getBar);
            int? change = s.PreviousLeg.HasValue ? currentLeg - s.PreviousLeg.Value : null;
            s.PreviousLeg = currentLeg;

            if (!change.HasValue || change.Value == 0)
                return;

            var source = getBar(bar - size);
            var pivot = change.Value == 1 ? s.Low : s.High;   // +1 = Beginn Bullish-Leg = Pivot-Tief
            pivot.Last = pivot.Current;
            pivot.Current = change.Value == 1 ? source.Low : source.High;
            pivot.Crossed = false;
            pivot.BarIndex = bar - size;
        }

        // Bruchlogik aus displayStructure(internal)
        private void DisplayStructure(int bar, SmcBar b, bool isInternal, List<SmcEvent> events)
        {
            var s = isInternal ? _internal : _swing;

            var bullishBar = true;
            var bearishBar = true;
            if (ConfluenceFilter)
            {
                // wortgleich zu LuxAlgo (inkl. math.min(close, open - low))
                var upper = b.High - Math.Max(b.Close, b.Open);
                var lowerTerm = Math.Min(b.Close, b.Open - b.Low);
                bullishBar = upper > lowerTerm;
                bearishBar = upper < lowerTerm;
            }

            // --- bullisher Bruch: ta.crossover(close, high.currentLevel)
            var high = s.High;
            var crossover = high.Current.HasValue && _prevClose.HasValue && s.PrevHighLevel.HasValue &&
                            b.Close > high.Current.Value && _prevClose.Value <= s.PrevHighLevel.Value;
            s.PrevHighLevel = high.Current;

            var bullExtra = !isInternal ||
                            (_internal.High.Current.HasValue && _swing.High.Current.HasValue &&
                             _internal.High.Current.Value != _swing.High.Current.Value && bullishBar);

            if (crossover && !high.Crossed && bullExtra)
            {
                var kind = s.Bias == Bearish ? SmcKind.Choch : SmcKind.Bos;
                events.Add(new SmcEvent(isInternal, true, kind, high.Current!.Value, high.BarIndex, bar));
                high.Crossed = true;
                s.Bias = Bullish;
            }

            // --- bearisher Bruch: ta.crossunder(close, low.currentLevel)
            var low = s.Low;
            var crossunder = low.Current.HasValue && _prevClose.HasValue && s.PrevLowLevel.HasValue &&
                             b.Close < low.Current.Value && _prevClose.Value >= s.PrevLowLevel.Value;
            s.PrevLowLevel = low.Current;

            var bearExtra = !isInternal ||
                            (_internal.Low.Current.HasValue && _swing.Low.Current.HasValue &&
                             _internal.Low.Current.Value != _swing.Low.Current.Value && bearishBar);

            if (crossunder && !low.Crossed && bearExtra)
            {
                var kind = s.Bias == Bullish ? SmcKind.Choch : SmcKind.Bos;
                events.Add(new SmcEvent(isInternal, false, kind, low.Current!.Value, low.BarIndex, bar));
                low.Crossed = true;
                s.Bias = Bearish;
            }
        }
    }

    //================================================================
    // Strategie
    //================================================================

    [DisplayName("MNQ Renko | LuxAlgo CHoCH/BOS V2")]
    public class MnqRenkoLuxAlgoChochBosV2 : ChartStrategy
    {
        private const string OrderTag = "LXV2|";
        private const string LegacyOrderTag = "MNQ|PINE|";
        private const decimal HardMaxContracts = 20m;

        // LuxAlgo-Standardfarben
        private static readonly DrawingColor BullColor = DrawingColor.FromArgb(255, 0x08, 0x99, 0x81);
        private static readonly DrawingColor BearColor = DrawingColor.FromArgb(255, 0xF2, 0x36, 0x45);

        // Uhr austauschbar fuer die Simulation; live = Systemzeit (UTC)
        internal static Func<DateTime> UtcClock = () => DateTime.UtcNow;

        private readonly object _sync = new();
        private readonly List<Action> _outbox = new();
        private readonly LuxAlgoStructure _smc = new();
        private readonly List<SmcEvent> _events = new();
        private readonly Func<int, SmcBar> _getBar;
        private readonly PaintbarsDataSeries _paintBars = new("CHoCH/BOS Bricks");
        private readonly Queue<(string Tag, TrendLine Line)> _drawings = new();

        // Bar-Buchhaltung
        private int _lastClosedProcessed = -1;
        private int _firstLiveBar = int.MaxValue;
        private long _liveBrick;
        private decimal _lastPrice;

        // Trade-Zustand
        private int _dir;
        private decimal _stopPrice;
        private decimal _plannedStop;
        private long _entryBrick = -1;
        private bool _beDone;
        private bool _exitWanted;
        private string _exitReason = "";
        private decimal _absBeforeAdd;
        private int _stopRejects;

        private Order? _entryOrder;
        private bool _entryIsAdd;
        private Order? _exitOrder;
        private Order? _stopOrder;
        private Order? _modifyOld;      // laufende Stop-Aenderung: bisheriger Stop
        private Order? _modifyNew;      // laufende Stop-Aenderung: Ersatzobjekt (Clone)
        private readonly HashSet<Order> _zombies = new();
        private bool _stopModifyFailed;
        private DateTime _stopBusySinceUtc;
        private DateTime _lastStopSendUtc;
        private DateTime _lastExitSendUtc;
        private DateTime _stopFillHoldUntilUtc;
        private readonly HashSet<Order> _ownStops = new();
        private readonly HashSet<Order> _cancelSent = new();

        private decimal _expectedPos;
        private DateTime _syncDeadlineUtc;

        private int _pendingEntryDir;
        private long _pendingEntryBrick = -1;
        private decimal _pendingEntrySignalClose;
        private string _pendingEntryReason = "";

        // Tag
        private TimeZoneInfo? _ny;
        private DateTime _tradingDay;
        private decimal _realizedToday;
        private bool _dayLocked;
        private string _dayLockReason = "";
        private decimal _bookPos;
        private decimal _bookAvg;
        private string _lastNotice = "";

        public MnqRenkoLuxAlgoChochBosV2() : base(true)
        {
            Name = "MNQ Renko | LuxAlgo CHoCH/BOS V2";
            DenyToChangePanel = true;
            DataSeries[0] = _paintBars;
            _paintBars.IsHidden = !ColorSignalBricks;
            _getBar = ReadBar;
        }

        //------------------------------------------------------------
        // Parameter
        //------------------------------------------------------------

        [Display(Name = "Risiko je Trade ($, 0 = feste Startgroesse)", GroupName = "1 Risiko", Order = 10)]
        [OFT.Attributes.Parameter]
        public decimal RiskPerTradeUsd { get; set; } = 300m;

        [Display(Name = "Max. Kontrakte beim Einstieg", GroupName = "1 Risiko", Order = 20)]
        [OFT.Attributes.Parameter]
        public decimal MaxInitialContracts { get; set; } = 10m;

        [Display(Name = "Max. Kontrakte gesamt (hart max. 20)", GroupName = "1 Risiko", Order = 30)]
        [OFT.Attributes.Parameter]
        public decimal MaxTotalContracts { get; set; } = 20m;

        [Display(Name = "Tagesverlust-Limit ($, 0 = aus)", GroupName = "1 Risiko", Order = 40)]
        [OFT.Attributes.Parameter]
        public decimal DailyLossLimitUsd { get; set; } = 500m;

        [Display(Name = "Tagesziel aktiv (Eval)", GroupName = "1 Risiko", Order = 50)]
        [OFT.Attributes.Parameter]
        public bool UseDailyProfitTarget { get; set; } = true;

        [Display(Name = "Tagesziel ($)", GroupName = "1 Risiko", Order = 60)]
        [OFT.Attributes.Parameter]
        public decimal DailyProfitTargetUsd { get; set; } = 300m;

        [Display(Name = "Tagesziel inkl. offener Gewinne", GroupName = "1 Risiko", Order = 70)]
        [OFT.Attributes.Parameter]
        public bool ProfitTargetIncludesOpen { get; set; } = true;

        [Display(Name = "Dollar je Punkt (MNQ = 2)", GroupName = "1 Risiko", Order = 80)]
        [OFT.Attributes.Parameter]
        public decimal PointValue { get; set; } = 2m;

        [Display(Name = "Gebuehr je Kontrakt und Seite ($)", GroupName = "1 Risiko", Order = 90)]
        [OFT.Attributes.Parameter]
        public decimal FeePerSideUsd { get; set; } = 0.5m;

        [Display(Name = "Session-Filter (NY-Zeit)", GroupName = "2 Session", Order = 10)]
        [OFT.Attributes.Parameter]
        public bool UseSessionFilter { get; set; } = true;

        [Display(Name = "Session-Start (HH:mm NY)", GroupName = "2 Session", Order = 20)]
        [OFT.Attributes.Parameter]
        public string SessionStart { get; set; } = "09:30";

        [Display(Name = "Letzter Einstieg (HH:mm NY)", GroupName = "2 Session", Order = 30)]
        [OFT.Attributes.Parameter]
        public string LastEntryTime { get; set; } = "15:45";

        [Display(Name = "Flat zum Session-Ende", GroupName = "2 Session", Order = 40)]
        [OFT.Attributes.Parameter]
        public bool FlatAtSessionEnd { get; set; } = true;

        [Display(Name = "Flat-Zeit (HH:mm NY)", GroupName = "2 Session", Order = 50)]
        [OFT.Attributes.Parameter]
        public string FlatTime { get; set; } = "15:55";

        [Display(Name = "Interne Struktur-Laenge (LuxAlgo 5)", GroupName = "3 Struktur", Order = 10)]
        [OFT.Attributes.Parameter]
        public int InternalLength { get; set; } = 5;

        [Display(Name = "Swing-Struktur-Laenge (LuxAlgo 50)", GroupName = "3 Struktur", Order = 20)]
        [OFT.Attributes.Parameter]
        public int SwingLength { get; set; } = 50;

        [Display(Name = "Confluence-Filter intern (LuxAlgo)", GroupName = "3 Struktur", Order = 30)]
        [OFT.Attributes.Parameter]
        public bool ConfluenceFilter { get; set; }

        [Display(Name = "Renko-Dochte ignorieren (Brick-Grenzen)", GroupName = "3 Struktur", Order = 40)]
        [OFT.Attributes.Parameter]
        public bool IgnoreRenkoWicks { get; set; }

        [Display(Name = "Long erlaubt", GroupName = "4 Handel", Order = 10)]
        [OFT.Attributes.Parameter]
        public bool AllowLong { get; set; } = true;

        [Display(Name = "Short erlaubt", GroupName = "4 Handel", Order = 20)]
        [OFT.Attributes.Parameter]
        public bool AllowShort { get; set; } = true;

        [Display(Name = "Umkehr bei Gegen-CHoCH", GroupName = "4 Handel", Order = 30)]
        [OFT.Attributes.Parameter]
        public bool ReverseOnOppositeChoch { get; set; } = true;

        [Display(Name = "Stop-Puffer (Ticks)", GroupName = "4 Handel", Order = 40)]
        [OFT.Attributes.Parameter]
        public int StopBufferTicks { get; set; }

        [Display(Name = "Min. Stop-Abstand zum Kurs (Ticks)", GroupName = "4 Handel", Order = 50)]
        [OFT.Attributes.Parameter]
        public int MinStopDistanceTicks { get; set; } = 4;

        [Display(Name = "Max. Kursabweichung Einstieg (Ticks, 0 = aus)", GroupName = "4 Handel", Order = 60)]
        [OFT.Attributes.Parameter]
        public int MaxEntrySlipTicks { get; set; } = 10;

        [Display(Name = "Not-Stop wenn keine Struktur (Punkte)", GroupName = "4 Handel", Order = 70)]
        [OFT.Attributes.Parameter]
        public decimal EmergencyStopPoints { get; set; } = 30m;

        [Display(Name = "Stop nachziehen bei internem BOS", GroupName = "5 Management", Order = 10)]
        [OFT.Attributes.Parameter]
        public bool EnableBosTrail { get; set; } = true;

        [Display(Name = "Nachkauf bei internem BOS", GroupName = "5 Management", Order = 20)]
        [OFT.Attributes.Parameter]
        public bool EnablePyramiding { get; set; } = true;

        [Display(Name = "Kontrakte je BOS-Nachkauf", GroupName = "5 Management", Order = 30)]
        [OFT.Attributes.Parameter]
        public decimal ContractsPerBos { get; set; } = 2m;

        [Display(Name = "Nach Nachkauf Stop auf neuen Einstand", GroupName = "5 Management", Order = 40)]
        [OFT.Attributes.Parameter]
        public bool MoveStopToBeAfterAdd { get; set; } = true;

        [Display(Name = "Einstand nach geschlossenen Bricks (0 = aus)", GroupName = "5 Management", Order = 50)]
        [OFT.Attributes.Parameter]
        public int BeAfterBricks { get; set; } = 6;

        [Display(Name = "Einstand plus Ticks", GroupName = "5 Management", Order = 60)]
        [OFT.Attributes.Parameter]
        public int BePlusTicks { get; set; } = 1;

        [Display(Name = "Position schliessen beim Stoppen", GroupName = "6 Sicherheit", Order = 10)]
        [OFT.Attributes.Parameter]
        public bool ClosePositionOnStopping { get; set; } = true;

        [Display(Name = "Popup-Meldungen", GroupName = "6 Sicherheit", Order = 20)]
        [OFT.Attributes.Parameter]
        public bool ShowNotifications { get; set; } = true;

        [Display(Name = "Interne CHoCH/BOS anzeigen", GroupName = "7 Anzeige", Order = 10)]
        [OFT.Attributes.Parameter]
        public bool ShowInternalStructure { get; set; } = true;

        // Swing-Struktur (Laenge 50) wird nicht gehandelt; standardmaessig ausgeblendet,
        // damit nur die CHoCH/BOS im Chart stehen, auf die der Bot reagiert.
        [Display(Name = "Swing CHoCH/BOS anzeigen (nicht gehandelt)", GroupName = "7 Anzeige", Order = 20)]
        [OFT.Attributes.Parameter]
        public bool ShowSwingStructure { get; set; }

        [Display(Name = "Max. Marken im Chart", GroupName = "7 Anzeige", Order = 30)]
        [OFT.Attributes.Parameter]
        public int MaxDrawings { get; set; } = 400;

        private bool _colorSignalBricks;

        [Display(Name = "Signal-Brick einfaerben", GroupName = "7 Anzeige", Order = 40)]
        [OFT.Attributes.Parameter]
        public bool ColorSignalBricks
        {
            get => _colorSignalBricks;
            set
            {
                _colorSignalBricks = value;
                _paintBars.IsHidden = !value;
            }
        }

        //------------------------------------------------------------
        // ATAS-Einstiegspunkte
        //------------------------------------------------------------

        protected override void OnStarted()
        {
            base.OnStarted();

            lock (_sync)
            {
                _ny = FindNewYorkZone();
                ResetTradeState();
                _entryOrder = null;
                _exitOrder = null;
                _stopOrder = null;
                _modifyOld = null;
                _modifyNew = null;
                _zombies.Clear();
                _ownStops.Clear();
                _cancelSent.Clear();
                _expectedPos = CurrentPosition;
                _bookPos = 0m;
                _bookAvg = 0m;
                _tradingDay = default;
                UpdateDay();

                var account = GetAccountPosition();
                if (account == 0m)
                    CancelLeftoverOrders();
                else
                    Notify($"ACHTUNG: Konto hat bereits Position {account}. Alte Orders bleiben stehen; der Bot steigt erst ein, wenn das Konto flat ist.");

                Notify($"Gestartet | Risiko/Trade {RiskPerTradeUsd} $ | max {EffectiveMax()} Kontrakte | Tagesverlust {DailyLossLimitUsd} $ | " +
                       $"Session {SessionStart}-{LastEntryTime} NY, flat {FlatTime} | NY jetzt {NyNow():HH:mm}");
            }

            Flush();
        }

        protected override void OnStopping()
        {
            lock (_sync)
            {
                ClearPendingEntry("");
                if (_entryOrder != null && _entryOrder.State == OrderStates.Active)
                    CancelOnce(_entryOrder);

                if (CurrentPosition != 0 && ClosePositionOnStopping)
                    RequestExit("Strategie gestoppt");
            }

            Flush();
            base.OnStopping();
        }

        protected override void OnCalculate(int bar, decimal value)
        {
            lock (_sync)
            {
                try
                {
                    CalculateCore(bar);
                }
                catch (Exception ex)
                {
                    this.LogError("LXV2 OnCalculate", ex);
                    NotifyOnce($"Fehler in OnCalculate: {ex.Message}");
                }
            }

            Flush();
        }

        protected override void OnCurrentPositionChanged()
        {
            base.OnCurrentPositionChanged();

            lock (_sync)
            {
                try
                {
                    PositionChanged();
                }
                catch (Exception ex)
                {
                    this.LogError("LXV2 OnCurrentPositionChanged", ex);
                }
            }

            Flush();
        }

        protected override void OnNewMyTrade(MyTrade myTrade)
        {
            base.OnNewMyTrade(myTrade);

            lock (_sync)
            {
                BookTrade(myTrade.OrderDirection == OrderDirections.Buy ? myTrade.Volume : -myTrade.Volume, myTrade.Price);
            }
        }

        protected override void OnOrderChanged(Order order)
        {
            base.OnOrderChanged(order);

            lock (_sync)
            {
                try
                {
                    OrderChanged(order);
                }
                catch (Exception ex)
                {
                    this.LogError("LXV2 OnOrderChanged", ex);
                }
            }

            Flush();
        }

        protected override void OnOrderRegisterFailed(Order order, string message)
        {
            base.OnOrderRegisterFailed(order, message);

            lock (_sync)
            {
                if (order == _entryOrder)
                {
                    _entryOrder = null;
                    _expectedPos = CurrentPosition;
                    if (CurrentPosition == 0)
                        _dir = 0;
                    Notify($"Einstieg abgelehnt: {message}");
                }

                if (order == _exitOrder)
                {
                    _exitOrder = null;
                    _expectedPos = CurrentPosition;
                    Notify($"Ausstieg abgelehnt: {message} - neuer Versuch");
                }

                if (order == _stopOrder || order == _modifyNew)
                {
                    if (order == _modifyNew)
                    {
                        _stopOrder = _modifyOld != null && !IsTerminal(_modifyOld) ? _modifyOld : null;
                        _modifyOld = null;
                        _modifyNew = null;
                        _stopModifyFailed = true;
                    }
                    else
                    {
                        _stopOrder = null;
                    }

                    _ownStops.Remove(order);
                    _stopRejects++;
                    Notify($"Stop abgelehnt ({_stopRejects}x): {message}");

                    if (_stopRejects >= 3 && CurrentPosition != 0)
                        RequestExit("Stop wird wiederholt abgelehnt");
                }
            }

            Flush();
        }

        protected override void OnOrderModifyFailed(Order order, Order newOrder, string error)
        {
            base.OnOrderModifyFailed(order, newOrder, error);

            lock (_sync)
            {
                if (newOrder == _modifyNew)
                {
                    _ownStops.Remove(newOrder);
                    _stopOrder = !IsTerminal(order) ? order : null;
                    _modifyOld = null;
                    _modifyNew = null;
                    _stopModifyFailed = true;
                    Notify($"Stop-Aenderung fehlgeschlagen: {error} - Stop wird ersetzt");
                }
            }

            Flush();
        }

        protected override void OnOrderCancelFailed(Order order, string message)
        {
            base.OnOrderCancelFailed(order, message);

            lock (_sync)
            {
                _cancelSent.Remove(order);
                this.LogWarn($"LXV2 Storno fehlgeschlagen: {message}");
            }
        }

        //------------------------------------------------------------
        // Berechnung je Tick
        //------------------------------------------------------------

        private void CalculateCore(int bar)
        {
            if (bar == 0)
                ResetStructureAndDrawings();

            var isLastBar = bar == CurrentBar - 1;
            if (isLastBar)
                _lastPrice = GetCandle(bar).Close;

            // jede geschlossene Bar genau einmal, lueckenlos
            for (var closed = _lastClosedProcessed + 1; closed < bar; closed++)
                ProcessClosedBar(closed, bar, isLastBar);

            if (!isLastBar)
                return;

            // Bars, die ab jetzt schliessen, sind live (alles davor ist Historie)
            if (_firstLiveBar == int.MaxValue)
                _firstLiveBar = bar;

            if (!CanProcess(bar))
                return;

            LiveTick();
        }

        private void ProcessClosedBar(int closed, int currentBar, bool isLastBar)
        {
            _smc.InternalLength = Math.Max(1, InternalLength);
            _smc.SwingLength = Math.Max(1, SwingLength);
            _smc.ConfluenceFilter = ConfluenceFilter;
            _smc.Process(closed, _getBar, _events);
            _lastClosedProcessed = closed;
            _paintBars[closed] = null;

            foreach (var ev in _events)
                Draw(ev);

            if (!isLastBar || closed < _firstLiveBar || !CanProcess(currentBar))
                return;

            _liveBrick++;
            OnLiveBrickClosed(GetCandle(closed).Close);
        }

        private SmcBar ReadBar(int index)
        {
            var c = GetCandle(index);
            if (!IgnoreRenkoWicks)
                return new SmcBar(c.Open, c.High, c.Low, c.Close);

            return new SmcBar(c.Open, Math.Max(c.Open, c.Close), Math.Min(c.Open, c.Close), c.Close);
        }

        private void ResetStructureAndDrawings()
        {
            _smc.Reset();
            _lastClosedProcessed = -1;
            _firstLiveBar = int.MaxValue;
            _drawings.Clear();
            TrendLines.Clear();
            Labels.Clear();
        }

        private void LiveTick()
        {
            UpdateDay();
            CheckDayRisk();
            CheckSessionFlat();
            CheckSyncTimeout();

            if (_pendingEntryDir != 0)
                TryExecutePendingEntry();

            RetryExitIfNeeded();
            SyncStop();
        }

        //------------------------------------------------------------
        // Signale
        //------------------------------------------------------------

        private void OnLiveBrickClosed(decimal close)
        {
            UpdateDay();

            if (_pendingEntryDir != 0 && _pendingEntryBrick != _liveBrick)
                ClearPendingEntry("Signal verfallen (neuer Brick, Einstieg nicht moeglich)");

            foreach (var ev in _events)
            {
                if (!ev.IsInternal)
                    continue;

                var d = ev.Bullish ? 1 : -1;
                var text = $"{(ev.Kind == SmcKind.Choch ? "CHoCH" : "BOS")} {(ev.Bullish ? "bullish" : "bearish")} | Level {ev.Level} | Close {close}";
                this.LogInfo("LXV2 " + text);

                if (ev.Kind == SmcKind.Choch)
                {
                    Notify(text);
                    OnChoch(d, close);
                }
                else
                {
                    OnBos(d, ev.Level);
                }
            }

            if (CurrentPosition != 0)
                ManageBreakEven();
        }

        private void OnChoch(int d, decimal close)
        {
            var pos = Math.Sign(CurrentPosition);

            if (pos == -d)
            {
                RequestExit("Gegen-CHoCH");
                if (ReverseOnOppositeChoch)
                    SetPendingEntry(d, close, "Umkehr nach CHoCH");
                return;
            }

            if (pos == 0)
                SetPendingEntry(d, close, "CHoCH");
        }

        private void OnBos(int d, decimal level)
        {
            if (Math.Sign(CurrentPosition) != d || _exitWanted)
                return;

            if (EnableBosTrail)
                TrailOnBos(d, level);

            if (EnablePyramiding)
                TryPyramid(d);
        }

        private void SetPendingEntry(int d, decimal close, string reason)
        {
            _pendingEntryDir = d;
            _pendingEntryBrick = _liveBrick;
            _pendingEntrySignalClose = close;
            _pendingEntryReason = reason;
        }

        private void ClearPendingEntry(string why)
        {
            if (_pendingEntryDir != 0 && why.Length > 0)
                Notify($"Kein Einstieg ({_pendingEntryReason}): {why}");

            _pendingEntryDir = 0;
            _pendingEntryBrick = -1;
            _pendingEntryReason = "";
        }

        private void TryExecutePendingEntry()
        {
            if (_pendingEntryDir == 0)
                return;

            if (_pendingEntryBrick != _liveBrick)
            {
                ClearPendingEntry("Signal verfallen");
                return;
            }

            var d = _pendingEntryDir;

            // endgueltige Sperren
            if ((d > 0 && !AllowLong) || (d < 0 && !AllowShort))
            {
                ClearPendingEntry("Richtung deaktiviert");
                return;
            }

            if (!EntryWindowOpen(out var why))
            {
                ClearPendingEntry(why);
                return;
            }

            // voruebergehende Sperren: innerhalb desselben Bricks erneut versuchen
            if (CurrentPosition != 0 || Busy())
                return;

            if (HasActiveOwnStops())
            {
                CancelOwnStops(null);
                return;
            }

            var account = GetAccountPosition();
            if (account != 0m)
            {
                NotifyOnce($"Einstieg wartet: Konto-Position {account}");
                return;
            }

            var tick = Tick();
            if (MaxEntrySlipTicks > 0 && Math.Abs(_lastPrice - _pendingEntrySignalClose) > MaxEntrySlipTicks * tick)
            {
                ClearPendingEntry($"Kurs {_lastPrice} zu weit vom Signal {_pendingEntrySignalClose}");
                return;
            }

            var level = d > 0 ? _smc.InternalLow : _smc.InternalHigh;
            if (!level.HasValue)
            {
                ClearPendingEntry("kein internes Tief/Hoch fuer den Stop");
                return;
            }

            var stop = d > 0
                ? FloorTick(level.Value - StopBufferTicks * tick)
                : CeilTick(level.Value + StopBufferTicks * tick);
            var riskPoints = d > 0 ? _lastPrice - stop : stop - _lastPrice;
            if (riskPoints < Math.Max(1, MinStopDistanceTicks) * tick)
            {
                ClearPendingEntry($"Stop {stop} zu nah/falsche Seite (Kurs {_lastPrice})");
                return;
            }

            var qty = ContractsForRisk(riskPoints);
            if (qty < 1m)
            {
                ClearPendingEntry($"Stop zu weit: {riskPoints} Pkt = {riskPoints * PointValue:F0} $ je Kontrakt, Budget {RiskBudget():F0} $");
                return;
            }

            _plannedStop = stop;
            var reason = _pendingEntryReason;
            ClearPendingEntry("");
            SendEntry(d, qty, false, $"{reason} | Stop {stop} | Risiko {riskPoints * PointValue * qty:F0} $");
        }

        private void TrailOnBos(int d, decimal level)
        {
            var avg = AveragePrice;
            if (avg <= 0m)
                return;

            var beyondEntry = d > 0 ? level > avg : level < avg;
            if (!beyondEntry)
            {
                this.LogInfo($"LXV2 BOS {level} nicht jenseits Einstand {avg} - Stop bleibt {_stopPrice}");
                return;
            }

            var desired = BePrice(d, avg);
            var swing = d > 0 ? _smc.InternalLow : _smc.InternalHigh;
            if (swing.HasValue)
            {
                var tick = Tick();
                var candidate = d > 0
                    ? FloorTick(swing.Value - StopBufferTicks * tick)
                    : CeilTick(swing.Value + StopBufferTicks * tick);
                if (d > 0 ? candidate > desired : candidate < desired)
                    desired = candidate;
            }

            TryRaiseStop(desired, "BOS-Trail");
        }

        private void TryPyramid(int d)
        {
            if (!EntryWindowOpen(out _) || Busy() || GetAccountPosition() != CurrentPosition)
                return;

            var abs = Math.Abs(CurrentPosition);
            var add = Math.Min(Math.Floor(ContractsPerBos), EffectiveMax() - abs);
            if (add < 1m)
                return;

            var avg = AveragePrice;
            var tick = Tick();
            var minDist = Math.Max(1, MinStopDistanceTicks) * tick;

            if (MoveStopToBeAfterAdd)
            {
                var newAvg = (abs * avg + add * _lastPrice) / (abs + add);
                var newBe = BePrice(d, newAvg);
                var valid = d > 0 ? newBe <= _lastPrice - minDist : newBe >= _lastPrice + minDist;
                if (!valid)
                {
                    this.LogInfo($"LXV2 Nachkauf ausgelassen: neuer Einstand {newBe} zu nah am Kurs {_lastPrice}");
                    return;
                }
            }
            else if (RiskPerTradeUsd > 0m && _stopPrice > 0m)
            {
                var riskAfter = ((d > 0 ? avg - _stopPrice : _stopPrice - avg) * abs +
                                 (d > 0 ? _lastPrice - _stopPrice : _stopPrice - _lastPrice) * add) * PointValue;
                if (riskAfter > RiskPerTradeUsd)
                {
                    this.LogInfo($"LXV2 Nachkauf ausgelassen: Risiko danach {riskAfter:F0} $ > {RiskPerTradeUsd} $");
                    return;
                }
            }

            SendEntry(d, add, true, $"BOS-Nachkauf +{add}");
        }

        private void ManageBreakEven()
        {
            if (_beDone || _entryBrick < 0 || BeAfterBricks <= 0)
                return;

            // Brick, in dem eingestiegen wurde, zaehlt nicht mit
            var bricks = _liveBrick - _entryBrick - 1;
            if (bricks < BeAfterBricks)
                return;

            var d = Math.Sign(CurrentPosition);
            var be = BePrice(d, AveragePrice);

            if (_stopPrice > 0m && (d > 0 ? _stopPrice >= be : _stopPrice <= be))
            {
                _beDone = true;
                return;
            }

            if (TryRaiseStop(be, $"Einstand nach {bricks} Bricks"))
                _beDone = true;
            else
                this.LogInfo($"LXV2 Einstand {be} noch nicht moeglich (Kurs {_lastPrice}) - naechster Brick");
        }

        //------------------------------------------------------------
        // Orders
        //------------------------------------------------------------

        private void SendEntry(int d, decimal qty, bool isAdd, string reason)
        {
            var order = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell,
                Type = OrderTypes.Market,
                QuantityToFill = qty,
                AutoCancel = true,
                Comment = OrderTag + (isAdd ? "ADD" : "ENTRY")
            };

            _entryOrder = order;
            _entryIsAdd = isAdd;
            _absBeforeAdd = Math.Abs(CurrentPosition);
            _dir = d;
            _expectedPos = CurrentPosition + (d > 0 ? qty : -qty);
            _syncDeadlineUtc = UtcClock().AddSeconds(10);

            Notify($"{(isAdd ? "NACHKAUF" : "EINSTIEG")} {(d > 0 ? "LONG" : "SHORT")} {qty} | {reason}");
            Post(() => OpenOrder(order));
        }

        private void RequestExit(string reason)
        {
            ClearPendingEntryIfSameSide();

            if (CurrentPosition == 0)
                return;

            if (!_exitWanted)
            {
                _exitWanted = true;
                _exitReason = reason;
            }

            if (_entryOrder != null && _entryOrder.State == OrderStates.Active)
                CancelOnce(_entryOrder);

            if (_exitOrder != null)
                return;

            var qty = Math.Abs(CurrentPosition);
            var order = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = CurrentPosition > 0 ? OrderDirections.Sell : OrderDirections.Buy,
                Type = OrderTypes.Market,
                QuantityToFill = qty,
                Comment = OrderTag + "EXIT"
            };

            _exitOrder = order;
            _expectedPos = 0m;
            _syncDeadlineUtc = UtcClock().AddSeconds(3);
            _lastExitSendUtc = UtcClock();

            Notify($"AUSSTIEG {qty} | {reason}");
            Post(() => OpenOrder(order));
        }

        // Ein Ausstieg darf keine ausstehende Umkehr loeschen, wohl aber einen
        // Einstieg in die Richtung der Position, die gerade geschlossen wird.
        private void ClearPendingEntryIfSameSide()
        {
            if (_pendingEntryDir != 0 && _pendingEntryDir == Math.Sign(CurrentPosition))
                ClearPendingEntry("");
        }

        private void RetryExitIfNeeded()
        {
            if (!_exitWanted || CurrentPosition == 0 || Busy())
                return;

            if ((UtcClock() - _lastExitSendUtc).TotalSeconds < 2)
                return;

            RequestExit(_exitReason + " (Wiederholung)");
        }

        private void SyncStop()
        {
            var pos = CurrentPosition;
            if (pos == 0)
            {
                CancelOwnStops(null);
                return;
            }

            var now = UtcClock();
            if (now < _stopFillHoldUntilUtc)
                return;

            var d = Math.Sign(pos);
            var qty = Math.Abs(pos);
            var side = d > 0 ? OrderDirections.Sell : OrderDirections.Buy;

            if (_stopPrice <= 0m)
            {
                _stopPrice = FallbackStop(d);
                Notify($"Not-Stop gesetzt: {_stopPrice}");
            }

            // Laufende Aenderung: abgeschlossen wird sie nur ueber ATAS-Rueckmeldungen
            // (OnOrderChanged / OnOrderModifyFailed). Clone() kopiert den Status
            // "Active" mit, daher wird der Status des Ersatzobjekts hier nicht abgefragt.
            if (_modifyNew != null)
            {
                if ((now - _stopBusySinceUtc).TotalSeconds <= 10)
                    return;

                Notify("Stop-Aenderung ohne Bestaetigung - Stop wird ersetzt");
                _ownStops.Remove(_modifyNew);
                _zombies.Add(_modifyNew);
                _stopOrder = _modifyOld != null && !IsTerminal(_modifyOld) ? _modifyOld : null;
                _modifyOld = null;
                _modifyNew = null;
                _stopModifyFailed = true;
            }

            if (_stopOrder != null && IsTerminal(_stopOrder))
                _stopOrder = null;

            // Registrierung laeuft noch
            if (_stopOrder != null && _stopOrder.State == OrderStates.None)
            {
                if ((now - _stopBusySinceUtc).TotalSeconds > 10)
                    NotifyOnce("Stop-Order seit 10 s ohne Bestaetigung");
                return;
            }

            CancelOwnStops(_stopOrder);

            var crossed = d > 0 ? _lastPrice > 0m && _lastPrice <= _stopPrice : _lastPrice >= _stopPrice;

            if (_stopOrder == null)
            {
                if (crossed)
                {
                    RequestExit($"Kurs {_lastPrice} schon jenseits Stop {_stopPrice}");
                    return;
                }

                // erst wenn alte Stops bestaetigt weg sind (sonst zwei Stops im Markt)
                if (HasActiveOwnStops())
                {
                    if ((now - _stopBusySinceUtc).TotalSeconds > 10)
                        NotifyOnce("Alter Stop noch aktiv - warte auf Storno-Bestaetigung");
                    return;
                }

                if ((now - _lastStopSendUtc).TotalSeconds < 1)
                    return;

                PlaceStop(side, _stopPrice, qty);
                return;
            }

            var sameSide = _stopOrder.Direction == side;
            var samePrice = _stopOrder.TriggerPrice == _stopPrice;
            var sameQty = _stopOrder.QuantityToFill == qty;
            if (sameSide && samePrice && sameQty)
                return;

            if (!sameSide || _stopModifyFailed)
            {
                // ersetzen: alten Stop stornieren, neuer folgt nach Bestaetigung
                _stopModifyFailed = false;
                CancelOnce(_stopOrder);
                _stopOrder = null;
                _stopBusySinceUtc = now;
                return;
            }

            if (!samePrice && crossed)
            {
                RequestExit($"Kurs {_lastPrice} schon jenseits neuem Stop {_stopPrice}");
                return;
            }

            var old = _stopOrder;
            var replacement = old.Clone();
            replacement.TriggerPrice = _stopPrice;
            replacement.QuantityToFill = qty;
            _modifyOld = old;
            _modifyNew = replacement;
            _ownStops.Add(replacement);
            _stopBusySinceUtc = now;
            this.LogInfo($"LXV2 Stop aendern {old.TriggerPrice}/{old.QuantityToFill} -> {_stopPrice}/{qty}");
            Post(() => ModifyOrder(old, replacement));
        }

        private void PlaceStop(OrderDirections side, decimal price, decimal qty)
        {
            var order = new Order
            {
                Portfolio = Portfolio,
                Security = Security,
                Direction = side,
                Type = OrderTypes.Stop,
                TriggerPrice = price,
                QuantityToFill = qty,
                AutoCancel = true,
                Comment = OrderTag + "STOP"
            };

            _stopOrder = order;
            _ownStops.Add(order);
            _stopBusySinceUtc = UtcClock();
            _lastStopSendUtc = _stopBusySinceUtc;
            this.LogInfo($"LXV2 Stop neu {side} {qty} @ {price}");
            Post(() => OpenOrder(order));
        }

        private bool TryRaiseStop(decimal price, string reason)
        {
            var d = Math.Sign(CurrentPosition);
            if (d == 0)
                return false;

            if (_stopPrice > 0m && (d > 0 ? price <= _stopPrice : price >= _stopPrice))
                return false;

            var minDist = Math.Max(1, MinStopDistanceTicks) * Tick();
            var valid = d > 0 ? price <= _lastPrice - minDist : price >= _lastPrice + minDist;
            if (!valid)
            {
                this.LogInfo($"LXV2 {reason}: Stop {price} zu nah am Kurs {_lastPrice} - nicht verschoben");
                return false;
            }

            var old = _stopPrice;
            _stopPrice = price;
            Notify($"{reason}: Stop {old} -> {price}");
            SyncStop();
            return true;
        }

        private void CancelOwnStops(Order? keep)
        {
            foreach (var order in _ownStops)
            {
                if (order == keep)
                    continue;

                if (order.State == OrderStates.Active)
                    CancelOnce(order);
            }
        }

        private bool HasActiveOwnStops()
        {
            foreach (var order in _ownStops)
            {
                if (!IsTerminal(order))
                    return true;
            }

            return false;
        }

        private void CancelOnce(Order order)
        {
            if (!_cancelSent.Add(order))
                return;

            Post(() => CancelOrder(order));
        }

        private void CancelLeftoverOrders()
        {
            var seen = new HashSet<Order>();

            void Consider(Order? order)
            {
                if (order == null || order.State != OrderStates.Active || !seen.Add(order))
                    return;

                var comment = order.Comment ?? string.Empty;
                if (!comment.StartsWith(OrderTag, StringComparison.Ordinal) &&
                    !comment.StartsWith(LegacyOrderTag, StringComparison.Ordinal))
                    return;

                Notify($"Alte Bot-Order storniert: {comment} {order.Direction} {order.QuantityToFill}");
                Post(() => CancelOrder(order));
            }

            try
            {
                var managerOrders = TradingManager?.Orders;
                if (managerOrders != null)
                {
                    foreach (var order in managerOrders)
                        Consider(order);
                }
            }
            catch (Exception ex)
            {
                this.LogWarn($"LXV2 TradingManager.Orders: {ex.Message}");
            }

            foreach (var order in Orders)
                Consider(order);
        }

        private void OrderChanged(Order order)
        {
            if (order == _entryOrder && IsTerminal(order))
            {
                _entryOrder = null;
                if (order.State == OrderStates.Failed || order.Canceled)
                    _expectedPos = CurrentPosition;
            }

            if (order == _exitOrder && IsTerminal(order))
            {
                _exitOrder = null;
                if (order.State == OrderStates.Failed || order.Canceled)
                    _expectedPos = CurrentPosition;
            }

            if (_modifyNew != null && (order == _modifyNew || order == _modifyOld))
                HandleModifyCallback(order);

            if (_zombies.Contains(order) && order.State == OrderStates.Active && order != _stopOrder)
                CancelOnce(order);

            if (order == _stopOrder && IsTerminal(order))
            {
                var filled = order.State == OrderStates.Done && !order.Canceled;
                _stopOrder = null;
                if (filled)
                {
                    // Positions-Update abwarten, sonst wuerde SyncStop doppelt aussteigen
                    _stopFillHoldUntilUtc = UtcClock().AddSeconds(5);
                    Notify($"STOP AUSGEFUEHRT @ {order.TriggerPrice}");
                }
            }

            if (IsTerminal(order))
            {
                _ownStops.Remove(order);
                _cancelSent.Remove(order);
                _zombies.Remove(order);
            }

            if (_pendingEntryDir != 0 && CanProcess(CurrentBar - 1))
                TryExecutePendingEntry();

            SyncStop();
        }

        private void HandleModifyCallback(Order order)
        {
            var oldOrder = _modifyOld!;
            var newOrder = _modifyNew!;

            if (order == oldOrder)
            {
                if (IsTerminal(oldOrder))
                {
                    if (oldOrder.State == OrderStates.Done && !oldOrder.Canceled)
                    {
                        // waehrend der Aenderung ausgefuehrt
                        _ownStops.Remove(newOrder);
                        _zombies.Add(newOrder);
                        _stopOrder = oldOrder;
                    }
                    else
                    {
                        // Cancel/Replace: das Ersatzobjekt ist jetzt der Stop
                        _stopOrder = newOrder;
                    }

                    _modifyOld = null;
                    _modifyNew = null;
                    return;
                }

                if (oldOrder.TriggerPrice == newOrder.TriggerPrice && oldOrder.QuantityToFill == newOrder.QuantityToFill)
                {
                    // Aenderung am selben Objekt
                    _ownStops.Remove(newOrder);
                    _stopOrder = oldOrder;
                    _modifyOld = null;
                    _modifyNew = null;
                }

                return;
            }

            // Rueckmeldung zum Ersatzobjekt
            if (IsTerminal(newOrder) && (newOrder.Canceled || newOrder.State == OrderStates.Failed))
            {
                _ownStops.Remove(newOrder);
                _stopOrder = !IsTerminal(oldOrder) ? oldOrder : null;
                _stopModifyFailed = true;
            }
            else
            {
                _stopOrder = newOrder;
            }

            _modifyOld = null;
            _modifyNew = null;
        }

        private void PositionChanged()
        {
            var pos = CurrentPosition;
            _stopFillHoldUntilUtc = DateTime.MinValue;

            if (pos == 0)
            {
                OnFlat();
                return;
            }

            var d = Math.Sign(pos);

            if (Math.Abs(pos) > EffectiveMax())
            {
                Notify($"Position {pos} ueber Obergrenze {EffectiveMax()} - wird geschlossen");
                RequestExit("Obergrenze");
            }
            else if (d != _dir && _entryOrder == null)
            {
                Notify($"Unerwartete Position {pos} - wird geschlossen");
                _dir = d;
                _stopPrice = 0m;
                _entryBrick = _liveBrick;
                RequestExit("Unerwartete Position");
            }
            else if (_entryBrick < 0)
            {
                _entryBrick = _liveBrick;
                _beDone = false;
                _stopRejects = 0;
                _stopPrice = _plannedStop;
                Notify($"POSITION {pos} @ {AveragePrice} | Stop {_stopPrice}");
            }
            else if (_entryIsAdd && Math.Abs(pos) > _absBeforeAdd && MoveStopToBeAfterAdd)
            {
                TryRaiseStop(BePrice(d, AveragePrice), "Nachkauf -> Einstand");
            }

            if (_entryOrder == null && _exitOrder == null)
                _expectedPos = pos;

            SyncStop();
        }

        private void OnFlat()
        {
            _modifyOld = null;
            _modifyNew = null;
            CancelOwnStops(null);
            _stopOrder = null;
            _stopModifyFailed = false;
            _stopPrice = 0m;
            _entryBrick = -1;
            _beDone = false;
            _stopRejects = 0;
            _exitWanted = false;
            _exitReason = "";
            _entryIsAdd = false;

            if (_entryOrder == null)
            {
                _dir = 0;
                _expectedPos = 0m;
            }

            Notify($"FLAT | Tages-P&L {DayPnl():F0} $");

            if (_pendingEntryDir != 0 && CanProcess(CurrentBar - 1))
                TryExecutePendingEntry();
        }

        private void CheckSyncTimeout()
        {
            if (_entryOrder != null || _exitOrder != null)
                return;

            if (CurrentPosition != _expectedPos && UtcClock() >= _syncDeadlineUtc)
            {
                this.LogWarn($"LXV2 Positions-Sync: erwartet {_expectedPos}, ist {CurrentPosition}");
                _expectedPos = CurrentPosition;
            }
        }

        private bool Busy()
        {
            return _entryOrder != null ||
                   _exitOrder != null ||
                   (CurrentPosition != _expectedPos && UtcClock() < _syncDeadlineUtc);
        }

        private static bool IsTerminal(Order order)
        {
            return order.Canceled || order.State == OrderStates.Done || order.State == OrderStates.Failed;
        }

        //------------------------------------------------------------
        // Tag, Session, Risiko
        //------------------------------------------------------------

        private void UpdateDay()
        {
            var ny = NyNow();
            // CME-Handelstag beginnt 18:00 NY
            var day = ny.TimeOfDay >= new TimeSpan(18, 0, 0) ? ny.Date.AddDays(1) : ny.Date;
            if (day == _tradingDay)
                return;

            _tradingDay = day;
            _realizedToday = 0m;
            _dayLocked = false;
            _dayLockReason = "";
            this.LogInfo($"LXV2 Neuer Handelstag {day:yyyy-MM-dd}");
        }

        private void CheckDayRisk()
        {
            if (_dayLocked)
            {
                ClearPendingEntry("");
                if (CurrentPosition != 0 && !_exitWanted)
                    RequestExit(_dayLockReason);
                return;
            }

            var pnl = DayPnl();
            if (DailyLossLimitUsd > 0m && pnl <= -DailyLossLimitUsd)
            {
                LockDay($"Tagesverlust-Limit erreicht ({pnl:F0} $)");
                return;
            }

            if (UseDailyProfitTarget && DailyProfitTargetUsd > 0m)
            {
                var target = ProfitTargetIncludesOpen ? pnl : _realizedToday;
                if (target >= DailyProfitTargetUsd)
                    LockDay($"Tagesziel erreicht ({target:F0} $)");
            }
        }

        private void LockDay(string reason)
        {
            _dayLocked = true;
            _dayLockReason = reason;
            ClearPendingEntry("");
            Notify($"TAGESSPERRE: {reason}");
            if (CurrentPosition != 0)
                RequestExit(reason);
        }

        private void CheckSessionFlat()
        {
            if (!FlatAtSessionEnd)
                return;

            var t = NyNow().TimeOfDay;
            if (t < ParseTime(FlatTime, new TimeSpan(15, 55, 0)) || t >= new TimeSpan(18, 0, 0))
                return;

            ClearPendingEntry("");
            if (CurrentPosition != 0 && !_exitWanted)
                RequestExit("Session-Ende");
        }

        private bool EntryWindowOpen(out string why)
        {
            why = "";
            if (_dayLocked)
            {
                why = "Tagessperre: " + _dayLockReason;
                return false;
            }

            var t = NyNow().TimeOfDay;
            if (UseSessionFilter)
            {
                var start = ParseTime(SessionStart, new TimeSpan(9, 30, 0));
                var end = ParseTime(LastEntryTime, new TimeSpan(15, 45, 0));
                if (t < start || t >= end)
                {
                    why = $"ausserhalb Session (NY {t:hh\\:mm})";
                    return false;
                }
            }

            if (FlatAtSessionEnd)
            {
                var flat = ParseTime(FlatTime, new TimeSpan(15, 55, 0));
                if (t >= flat && t < new TimeSpan(18, 0, 0))
                {
                    why = "nach Flat-Zeit";
                    return false;
                }
            }

            return true;
        }

        private decimal ContractsForRisk(decimal riskPoints)
        {
            var cap = Math.Min(Math.Floor(MaxInitialContracts), EffectiveMax());
            if (RiskPerTradeUsd <= 0m)
                return Math.Max(0m, cap);

            var perContract = riskPoints * PointValue + 2m * FeePerSideUsd;
            if (perContract <= 0m)
                return 0m;

            var qty = Math.Floor(RiskBudget() / perContract);
            return Math.Max(0m, Math.Min(qty, cap));
        }

        private decimal RiskBudget()
        {
            var budget = RiskPerTradeUsd;
            if (DailyLossLimitUsd > 0m)
                budget = Math.Min(budget, DailyLossLimitUsd + DayPnl());
            return budget;
        }

        private decimal DayPnl()
        {
            var open = 0m;
            if (CurrentPosition != 0 && AveragePrice > 0m && _lastPrice > 0m)
                open = (_lastPrice - AveragePrice) * CurrentPosition * PointValue;
            return _realizedToday + open;
        }

        // Eigene Buchfuehrung aus den Fills (Durchschnittskosten), in Dollar.
        private void BookTrade(decimal signedQty, decimal price)
        {
            if (signedQty == 0m)
                return;

            _realizedToday -= Math.Abs(signedQty) * FeePerSideUsd;

            if (_bookPos == 0m || Math.Sign(_bookPos) == Math.Sign(signedQty))
            {
                var newAbs = Math.Abs(_bookPos) + Math.Abs(signedQty);
                _bookAvg = (_bookAvg * Math.Abs(_bookPos) + price * Math.Abs(signedQty)) / newAbs;
                _bookPos += signedQty;
                return;
            }

            var closing = Math.Min(Math.Abs(signedQty), Math.Abs(_bookPos));
            _realizedToday += (price - _bookAvg) * closing * Math.Sign(_bookPos) * PointValue;
            var remaining = Math.Abs(signedQty) - closing;
            _bookPos += signedQty;

            if (_bookPos == 0m)
                _bookAvg = 0m;
            else if (remaining > 0m)
                _bookAvg = price;
        }

        private decimal FallbackStop(int d)
        {
            var tick = Tick();
            var minDist = Math.Max(1, MinStopDistanceTicks) * tick;
            var level = d > 0 ? _smc.InternalLow : _smc.InternalHigh;
            if (level.HasValue)
            {
                var s = d > 0 ? FloorTick(level.Value - StopBufferTicks * tick) : CeilTick(level.Value + StopBufferTicks * tick);
                if (d > 0 ? s <= _lastPrice - minDist : s >= _lastPrice + minDist)
                    return s;
            }

            var points = EmergencyStopPoints > 0m ? EmergencyStopPoints : 30m;
            return d > 0 ? FloorTick(_lastPrice - points) : CeilTick(_lastPrice + points);
        }

        private decimal BePrice(int d, decimal avg)
        {
            var offset = Math.Max(0, BePlusTicks) * Tick();
            return d > 0 ? CeilTick(avg + offset) : FloorTick(avg - offset);
        }

        private decimal EffectiveMax()
        {
            return Math.Max(1m, Math.Min(Math.Floor(MaxTotalContracts), HardMaxContracts));
        }

        private decimal GetAccountPosition()
        {
            try
            {
                return TradingManager?.Position?.Volume ?? 0m;
            }
            catch
            {
                return 0m;
            }
        }

        private void ResetTradeState()
        {
            _dir = 0;
            _stopPrice = 0m;
            _plannedStop = 0m;
            _entryBrick = -1;
            _beDone = false;
            _exitWanted = false;
            _exitReason = "";
            _stopRejects = 0;
            _stopModifyFailed = false;
            _entryIsAdd = false;
            _pendingEntryDir = 0;
            _pendingEntryBrick = -1;
            _pendingEntryReason = "";
            _dayLocked = false;
            _dayLockReason = "";
            _realizedToday = 0m;
        }

        //------------------------------------------------------------
        // Zeit
        //------------------------------------------------------------

        private DateTime NyNow()
        {
            var utc = UtcClock();
            if (_ny != null)
                return TimeZoneInfo.ConvertTimeFromUtc(utc, _ny);

            return UsEasternFromUtc(utc);
        }

        private static TimeZoneInfo? FindNewYorkZone()
        {
            foreach (var id in new[] { "Eastern Standard Time", "America/New_York" })
            {
                try
                {
                    return TimeZoneInfo.FindSystemTimeZoneById(id);
                }
                catch
                {
                    // naechste ID
                }
            }

            return null;
        }

        // Reserve, falls Windows die Zeitzone nicht kennt: US-Sommerzeit von
        // 2. Sonntag im Maerz 02:00 bis 1. Sonntag im November 02:00 (Ortszeit).
        public static DateTime UsEasternFromUtc(DateTime utc)
        {
            var standard = utc.AddHours(-5);
            var year = standard.Year;
            var dstStart = NthSunday(year, 3, 2).AddHours(2);
            var dstEnd = NthSunday(year, 11, 1).AddHours(1);
            var isDst = standard >= dstStart && standard < dstEnd;
            return isDst ? utc.AddHours(-4) : standard;
        }

        private static DateTime NthSunday(int year, int month, int n)
        {
            var first = new DateTime(year, month, 1);
            var offset = ((int)DayOfWeek.Sunday - (int)first.DayOfWeek + 7) % 7;
            return first.AddDays(offset + 7 * (n - 1));
        }

        private static TimeSpan ParseTime(string text, TimeSpan fallback)
        {
            return TimeSpan.TryParse(text, out var t) ? t : fallback;
        }

        //------------------------------------------------------------
        // Preise
        //------------------------------------------------------------

        private decimal Tick()
        {
            var tick = InstrumentInfo?.TickSize ?? 0.25m;
            return tick > 0m ? tick : 0.25m;
        }

        private decimal FloorTick(decimal price)
        {
            var tick = Tick();
            return Math.Floor(price / tick) * tick;
        }

        private decimal CeilTick(decimal price)
        {
            var tick = Tick();
            return Math.Ceiling(price / tick) * tick;
        }

        //------------------------------------------------------------
        // Anzeige
        //------------------------------------------------------------

        private void Draw(SmcEvent ev)
        {
            if (ColorSignalBricks && ev.IsInternal)
            {
                _paintBars[ev.BreakBar] = ev.Kind == SmcKind.Choch
                    ? (ev.Bullish ? MediaColor.FromRgb(0x08, 0x99, 0x81) : MediaColor.FromRgb(0xF2, 0x36, 0x45))
                    : (ev.Bullish ? MediaColor.FromRgb(0x05, 0x5E, 0x50) : MediaColor.FromRgb(0x95, 0x21, 0x2B));
            }

            if (ev.IsInternal ? !ShowInternalStructure : !ShowSwingStructure)
                return;

            if (ev.PivotBar < 0)
                return;

            var color = ev.Bullish ? BullColor : BearColor;
            var pen = new DrawingPen(color, ev.IsInternal ? 1f : 2f)
            {
                DashStyle = ev.IsInternal ? DashStyle.Dash : DashStyle.Solid
            };

            var line = new TrendLine(ev.PivotBar, ev.Level, ev.BreakBar, ev.Level, pen);
            TrendLines.Add(line);

            var tag = $"LXV2_{(ev.IsInternal ? "I" : "S")}{(ev.Bullish ? "B" : "S")}_{ev.BreakBar}";
            var text = ev.Kind == SmcKind.Choch ? "CHoCH" : "BOS";
            var mid = (ev.PivotBar + ev.BreakBar) / 2;

            AddText(
                tag,
                text,
                ev.Bullish,
                mid,
                ev.Level,
                color,
                DrawingColor.Transparent,
                DrawingColor.Transparent,
                ev.IsInternal ? 8f : 10f,
                DrawingText.TextAlign.Center,
                false);

            _drawings.Enqueue((tag, line));
            var max = Math.Max(10, MaxDrawings);
            while (_drawings.Count > max)
            {
                var oldest = _drawings.Dequeue();
                TrendLines.Remove(oldest.Line);
                Labels.Remove(oldest.Tag);
            }
        }

        //------------------------------------------------------------
        // Meldungen und Ausgang (ATAS-Aufrufe ausserhalb der Sperre)
        //------------------------------------------------------------

        private void Notify(string message)
        {
            this.LogInfo("LXV2 " + message);
            if (ShowNotifications)
                Post(() => RaiseShowNotification(message));
        }

        private void NotifyOnce(string message)
        {
            if (message == _lastNotice)
                return;

            _lastNotice = message;
            Notify(message);
        }

        private void Post(Action action)
        {
            _outbox.Add(action);
        }

        private void Flush()
        {
            List<Action> actions;
            lock (_sync)
            {
                if (_outbox.Count == 0)
                    return;

                actions = new List<Action>(_outbox);
                _outbox.Clear();
            }

            foreach (var action in actions)
            {
                try
                {
                    action();
                }
                catch (Exception ex)
                {
                    this.LogError("LXV2 Order/Meldung", ex);
                }
            }
        }
    }
}
