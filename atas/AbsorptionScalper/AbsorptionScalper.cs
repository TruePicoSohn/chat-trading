// ============================================================================
//  ABSORPTIONS-SCALPER fuer ATAS / ATAS X  -  NQ/MNQ, nur NY Kill Zone (Standard 09:30-11:00 New York)
//
//  LONG-Setup (Short gespiegelt):
//   1. Signal-Kerze gruen (Schluss > Eroeffnung), aber Gesamt-Delta NEGATIV (Delta-Divergenz)
//   2. Kerzen-POC unten (unter dem Kerzenkoerper bzw. im unteren Drittel)
//   3. Starkes negatives Delta im unteren Docht (Delta der Preisstufen unter dem Koerper <= -X % des Kerzenvolumens) = Absorption
//   4. Bestaetigung: die naechste Kerze schliesst ueber dem Schluss der Signal-Kerze (einstellbar: ueber dem POC / keine)
//   5. Einstieg (einstellbar):
//      E1 "woertlich": Limit 1 Tick ueber dem POC der Signal-Kerze, Stop 3 Ticks unter dem POC
//      E2 (Standard):  Stop-Kauf 1 Tick ueber dem Hoch der Bestaetigungs-Kerze, Stop 3 Ticks unter dem Tief der Signal-Kerze
//      E3:             Markt sofort, Stop 3 Ticks unter dem POC
//   6. Ziel fest 1:3 (CRV einstellbar). Einstiegsauftrag 3 Kerzen gueltig. Nur 1 Position gleichzeitig. Flat um 12:00 NY.
//
//  BACKTEST auf echten NQ-Ticks mit Aggressor-Seite (09/2025-09/2026, 277 Tage, Runden 346/346b, Kosten NQ 5 $/Runde + 1 Tick Schlupf):
//   E1 woertlich (Stop 3 Ticks am POC): PF 0,2-0,7 - der Stop ist zu eng, wird fast immer abgeholt. NICHT handeln.
//   E2 auf 2-Min-Kerzen, Docht-Delta 5 %, POC unter Koerper, Kill Zone, 1:3: 165 Trades (0,6 je Tag), 43 % Treffer, PF 1,66 (Lernen 1,51 / Test 2,08),
//      ~190 $ je Tag mit 1 NQ (~18 $ mit 1 MNQ).
//   ABER: nur 2-Min-Kerzen sind positiv (1 Min PF 1,05; 1,5 Min 0,73; 2,5 Min 0,87; 3 Min 0,97) -> nicht robust, nur 1 Jahr Daten.
//   -> NUR im SIM-Konto testen. "Handel aktiv" steht standardmaessig AUS (dann nur Signale im Log).
//
//  Chart: NQ oder MNQ, Zeitrahmen 2 Minuten (Standard-Ergebnis), Kerzen ab 09:30 ausgerichtet. Nur fertige Kerzen werden ausgewertet.
//  Nicht in ATAS kompiliert getestet - Fehlermeldungen bitte schicken.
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

[DisplayName("Absorptions-Scalper (NY Kill Zone)")]
public class AbsorptionScalper : ChartStrategy
{
    public enum EinstiegsArt { E1_Limit_ueber_POC_woertlich, E2_Stop_ueber_Hoch, E3_Markt }
    public enum PocLage { Unter_Koerper, Unteres_Drittel }
    public enum Bestaetigung { Schluss_ueber_Signal_Schluss, Schluss_ueber_POC, Keine }

    [Display(Name = "Handel aktiv (sonst nur Signale im Log)", GroupName = "1 Allgemein", Order = 1)]
    public bool HandelAktiv { get; set; } = false;
    [Display(Name = "Kontrakte", GroupName = "1 Allgemein", Order = 2)]
    public int Kontrakte { get; set; } = 1;
    [Display(Name = "Nur Long", GroupName = "1 Allgemein", Order = 3)]
    public bool NurLong { get; set; } = false;
    [Display(Name = "Nur Short", GroupName = "1 Allgemein", Order = 4)]
    public bool NurShort { get; set; } = false;

    [Display(Name = "Kill Zone Start (HHMM New York)", GroupName = "2 Zeit", Order = 10)]
    public int KzStart { get; set; } = 930;
    [Display(Name = "Kill Zone Ende (HHMM New York, keine neuen Einstiege danach)", GroupName = "2 Zeit", Order = 11)]
    public int KzEnde { get; set; } = 1100;
    [Display(Name = "Alles flat um (HHMM New York)", GroupName = "2 Zeit", Order = 12)]
    public int FlatUm { get; set; } = 1200;
    [Display(Name = "Kerzenzeit ist UTC", GroupName = "2 Zeit", Order = 13)]
    public bool KerzenzeitUtc { get; set; } = true;
    [Display(Name = "Feiertage JJJJ-MM-TT (Komma)", GroupName = "2 Zeit", Order = 14)]
    public string Feiertage { get; set; } = "2026-11-26,2026-11-27,2026-12-24,2026-12-25,2027-01-01,2027-01-18,2027-02-15,2027-03-26,2027-05-31,2027-06-18,2027-07-05,2027-09-06,2027-11-25,2027-11-26,2027-12-24";

    [Display(Name = "Docht-Delta mind. (% des Kerzenvolumens)", GroupName = "3 Signal", Order = 20)]
    public decimal DochtDeltaProzent { get; set; } = 5m;
    [Display(Name = "Delta-Divergenz verlangen (gruen bei negativem Delta)", GroupName = "3 Signal", Order = 21)]
    public bool DeltaDivergenz { get; set; } = true;
    [Display(Name = "POC-Lage", GroupName = "3 Signal", Order = 22)]
    public PocLage PocModus { get; set; } = PocLage.Unter_Koerper;
    [Display(Name = "Bestaetigungs-Kerze", GroupName = "3 Signal", Order = 23)]
    public Bestaetigung BestModus { get; set; } = Bestaetigung.Schluss_ueber_Signal_Schluss;

    [Display(Name = "Einstieg", GroupName = "4 Auftrag", Order = 30)]
    public EinstiegsArt Einstieg { get; set; } = EinstiegsArt.E2_Stop_ueber_Hoch;
    [Display(Name = "Einstieg Ticks ueber Level", GroupName = "4 Auftrag", Order = 31)]
    public int EinstiegTicks { get; set; } = 1;
    [Display(Name = "Stop Ticks unter Level", GroupName = "4 Auftrag", Order = 32)]
    public int StopTicks { get; set; } = 3;
    [Display(Name = "CRV (Ziel = CRV x Risiko)", GroupName = "4 Auftrag", Order = 33)]
    public decimal Crv { get; set; } = 3m;
    [Display(Name = "Einstiegsauftrag gueltig (Kerzen)", GroupName = "4 Auftrag", Order = 34)]
    public int GueltigKerzen { get; set; } = 3;

    private static readonly TimeZoneInfo NewYork = FindeNewYork();
    private int _verarbeitet = -1;
    private Order _einstieg; private int _einstiegBar; private Order _stop, _ziel;
    private decimal _slKurs, _risikoPlan; private int _dir;
    private DateTime _flatTag = DateTime.MinValue;

    private decimal Tick => InstrumentInfo.TickSize > 0 ? InstrumentInfo.TickSize : 0.25m;

    protected override void OnCalculate(int bar, decimal value)
    {
        int k = bar - 1;                                   // zuletzt FERTIGE Kerze = Bestaetigungs-Kerze
        if (k < 2 || k <= _verarbeitet) return;
        _verarbeitet = k;
        bool live = k >= CurrentBar - 2;

        var cb = GetCandle(k);                              // Bestaetigung
        var cs = GetCandle(k - 1);                          // Signal
        DateTime nyEnde = NachNewYork(cb.LastTime);         // Schlusszeit der Bestaetigungs-Kerze
        int hhmm = nyEnde.Hour * 100 + nyEnde.Minute;
        bool feiertag = Feiertage.Contains(nyEnde.ToString("yyyy-MM-dd"));

        // Einstiegsauftrag nach Ablauf loeschen
        if (_einstieg != null && _einstieg.State == OrderStates.Active && k - _einstiegBar >= GueltigKerzen)
        { CancelOrder(_einstieg); Log("Einstieg abgelaufen - geloescht."); _einstieg = null; }

        // Flat-Zeit
        if (hhmm >= FlatUm && nyEnde.Date != _flatTag)
        {
            _flatTag = nyEnde.Date;
            if (live) AllesSchliessen("Flat-Zeit");
            return;
        }
        if (hhmm <= KzStart || hhmm > KzEnde) return;
        if (NachNewYork(cs.Time).Hour * 100 + NachNewYork(cs.Time).Minute < KzStart) return;   // Signal-Kerze muss in der Kill Zone beginnen

        int d = Absorption(cs);
        if (d == 0) return;
        if ((d > 0 && NurShort) || (d < 0 && NurLong)) return;
        decimal poc = cs.MaxVolumePriceInfo != null ? cs.MaxVolumePriceInfo.Price : cs.Close;
        bool best = BestModus == Bestaetigung.Keine
                    || (BestModus == Bestaetigung.Schluss_ueber_Signal_Schluss && (d > 0 ? cb.Close > cs.Close : cb.Close < cs.Close))
                    || (BestModus == Bestaetigung.Schluss_ueber_POC && (d > 0 ? cb.Close > poc : cb.Close < poc));
        if (!best) return;

        decimal lvl, sl;
        switch (Einstieg)
        {
            case EinstiegsArt.E1_Limit_ueber_POC_woertlich: lvl = poc + d * EinstiegTicks * Tick; sl = poc - d * StopTicks * Tick; break;
            case EinstiegsArt.E2_Stop_ueber_Hoch: lvl = d > 0 ? cb.High + EinstiegTicks * Tick : cb.Low - EinstiegTicks * Tick; sl = d > 0 ? cs.Low - StopTicks * Tick : cs.High + StopTicks * Tick; break;
            default: lvl = cb.Close; sl = poc - d * StopTicks * Tick; break;
        }
        decimal risiko = (lvl - sl) * d;
        Log($"SIGNAL {(d > 0 ? "LONG" : "SHORT")} {nyEnde:yyyy-MM-dd HH:mm} | POC {poc} | Delta {cs.Delta} | Einstieg {Runden(lvl)} Stop {Runden(sl)} Ziel {Runden(lvl + d * Crv * risiko)}");
        if (!live || feiertag || risiko < 2 * Tick) return;
        if (!HandelAktiv) { Log("Handel aus - nur Signal."); return; }
        if (CurrentPosition != 0 || (_einstieg != null && _einstieg.State == OrderStates.Active)) { Log("Position/Auftrag offen - ausgelassen."); return; }

        _dir = d; _slKurs = Runden(sl); _risikoPlan = risiko; _einstiegBar = k;
        var o = new Order { Portfolio = Portfolio, Security = Security, Direction = d > 0 ? OrderDirections.Buy : OrderDirections.Sell, QuantityToFill = Kontrakte, Comment = "Absorption Einstieg" };
        if (Einstieg == EinstiegsArt.E1_Limit_ueber_POC_woertlich) { o.Type = OrderTypes.Limit; o.Price = Runden(lvl); }
        else if (Einstieg == EinstiegsArt.E2_Stop_ueber_Hoch) { o.Type = OrderTypes.Stop; o.TriggerPrice = Runden(lvl); }
        else o.Type = OrderTypes.Market;
        _einstieg = o;
        OpenOrder(o);
    }

    // Absorption der Signal-Kerze: +1 Long, -1 Short, 0 nichts
    private int Absorption(IndicatorCandle c)
    {
        if (c.Volume <= 0 || c.MaxVolumePriceInfo == null) return 0;
        decimal poc = c.MaxVolumePriceInfo.Price, oben = Math.Max(c.Open, c.Close), unten = Math.Min(c.Open, c.Close);
        decimal dUnten = 0m, dOben = 0m;
        foreach (var lv in c.GetAllPriceLevels())
        {
            decimal delta = lv.Ask - lv.Bid;              // Ask = aggressive Kaeufer, Bid = aggressive Verkaeufer
            if (lv.Price < unten) dUnten += delta;
            else if (lv.Price > oben) dOben += delta;
        }
        decimal schwelle = DochtDeltaProzent / 100m * c.Volume;
        decimal spanne = c.High - c.Low;
        bool longOk = c.Close > c.Open && (!DeltaDivergenz || c.Delta < 0)
                      && (PocModus == PocLage.Unter_Koerper ? poc < unten : poc <= c.Low + spanne / 3m)
                      && dUnten < 0 && dUnten <= -schwelle;
        bool shortOk = c.Close < c.Open && (!DeltaDivergenz || c.Delta > 0)
                       && (PocModus == PocLage.Unter_Koerper ? poc > oben : poc >= c.High - spanne / 3m)
                       && dOben > 0 && dOben >= schwelle;
        return longOk ? 1 : shortOk ? -1 : 0;
    }

    // Stop und Ziel erst nach Fuellung setzen; Ziel = CRV x tatsaechliches Risiko; OCO von Hand
    protected override void OnOrderChanged(Order order)
    {
        if (order == _einstieg && order.State == OrderStates.Done)
        {
            decimal e = _slKurs + _dir * _risikoPlan;          // geplanter Einstiegskurs (Ziel = CRV x geplantes Risiko)
            decimal r = _risikoPlan;
            _stop = new Order { Portfolio = Portfolio, Security = Security, Direction = _dir > 0 ? OrderDirections.Sell : OrderDirections.Buy, Type = OrderTypes.Stop, TriggerPrice = _slKurs, QuantityToFill = Kontrakte, Comment = "Absorption Stop" };
            _ziel = new Order { Portfolio = Portfolio, Security = Security, Direction = _dir > 0 ? OrderDirections.Sell : OrderDirections.Buy, Type = OrderTypes.Limit, Price = Runden(e + _dir * Crv * r), QuantityToFill = Kontrakte, Comment = "Absorption Ziel" };
            OpenOrder(_stop); OpenOrder(_ziel);
            Log($"Gefuellt {e} | Stop {_stop.TriggerPrice} | Ziel {_ziel.Price}");
            _einstieg = null;
        }
        else if (order == _stop && order.State == OrderStates.Done) { if (_ziel != null && _ziel.State == OrderStates.Active) CancelOrder(_ziel); Log("Stop gefuellt."); }
        else if (order == _ziel && order.State == OrderStates.Done) { if (_stop != null && _stop.State == OrderStates.Active) CancelOrder(_stop); Log("Ziel gefuellt."); }
        else if (order.State == OrderStates.Failed) Log($"{order.Comment}: abgelehnt.");
    }

    private void AllesSchliessen(string grund)
    {
        if (_einstieg != null && _einstieg.State == OrderStates.Active) CancelOrder(_einstieg);
        if (_stop != null && _stop.State == OrderStates.Active) CancelOrder(_stop);
        if (_ziel != null && _ziel.State == OrderStates.Active) CancelOrder(_ziel);
        if (!HandelAktiv || CurrentPosition == 0) return;
        OpenOrder(new Order { Portfolio = Portfolio, Security = Security, Direction = CurrentPosition > 0 ? OrderDirections.Sell : OrderDirections.Buy, Type = OrderTypes.Market, QuantityToFill = Math.Abs(CurrentPosition), Comment = grund });
    }

    private decimal Runden(decimal preis) => Math.Round(preis / Tick) * Tick;
    private DateTime NachNewYork(DateTime t) => !KerzenzeitUtc ? t : TimeZoneInfo.ConvertTimeFromUtc(DateTime.SpecifyKind(t, DateTimeKind.Utc), NewYork);
    private static TimeZoneInfo FindeNewYork()
    {
        try { return TimeZoneInfo.FindSystemTimeZoneById("America/New_York"); }
        catch { return TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time"); }
    }
    private void Log(string text) => this.LogInfo(text);
}
