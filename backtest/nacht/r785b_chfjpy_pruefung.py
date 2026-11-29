#!/usr/bin/env python3
# r785b: Pruefung des einzigen r785-Treffers CHFJPY [A S20 L2 H4 gegen] (Vorab: "danach nur wenn bestanden: Nachbarn, Jahre").
# Verdacht: Rollover 17:00 NY (= 22:00 UTC im Winter) - Spread springt, HistData-M1 sind GELDKURSE -> Schein-Umkehr.
import glob, numpy as np, pandas as pd
def pf(x): x = np.asarray(x, float); x = x[np.isfinite(x)]; v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
TAGE = pd.bdate_range("2013-01-02", "2026-10-30")
def lade(sym, quelle):
    fs = sorted(glob.glob(quelle.format(sym=sym)))
    d = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("t").sort_values("t"); return d
def px_fn(d):
    t, c = d.t.values.astype(np.int64), d.c.values
    def px(ts):
        i = np.searchsorted(t + 60, ts, "right") - 1; i2 = np.maximum(i, 0); return np.where((i >= 0) & (ts - (t[i2] + 60) <= 600), c[i2], np.nan)
    return px
def regel(px, s0, s1, e0, e1, kost):        # Zeiten in Minuten ab 00:00 UTC des Tages (e1 darf > 1440)
    t0 = sek(TAGE.tz_localize("UTC")); a, b, x, y = (px(t0 + m * 60) for m in (s0, s1, e0, e1))
    s_ = np.sign(b - a); r = -s_ * (y - x) / x - kost; ok = np.isfinite(r) & (s_ != 0)
    return pd.Series(r[ok], index=TAGE[ok])
ny_sommer = np.array([pd.Timestamp(d).tz_localize("America/New_York").utcoffset().total_seconds() == -4 * 3600 for d in TAGE + pd.Timedelta(hours=12)])
SOM = pd.Series(ny_sommer, index=TAGE)
def zeile(nm, r):
    s = SOM.reindex(r.index).values; L, P = r[r.index.year <= 2019], r[r.index.year >= 2020]
    print(f"  {nm:52s} n={len(r)} PF {pf(r):.2f} | Lernen {pf(L):.2f} Pruefen {pf(P):.2f} | Winter {pf(r[~s]):.2f} Sommer {pf(r[s]):.2f}")
CH = lade("CHFJPY", "/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"); pC = px_fn(CH); kC = 2.8 * 0.01 / np.nanmedian(CH.c.values)
print("=== CHFJPY (HistData M1 = Geldkurs), Kosten 2,8 Pip")
zeile("Original: Signal 20-22 UTC, Handel 22:00-02:00", regel(pC, 1200, 1320, 1320, 1560, kC))
for verz in (5, 15, 30, 60, 90):
    zeile(f"Einstieg {verz} Min spaeter (22:{verz:02d}' -> 02:00)" if verz < 60 else f"Einstieg {verz} Min spaeter -> 02:00", regel(pC, 1200, 1320, 1320 + verz, 1560, kC))
zeile("Signal 20-21:55, Einstieg 21:55 (vor jedem Rollover)", regel(pC, 1200, 1315, 1315, 1560, kC))
print("  -> Rollover in New-Yorker Zeit fest: Signal 15-17 NY, Einstieg 17:00 NY / 18:00 NY")
t0ny = lambda h, m: sek(pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=h, minute=m) for d in TAGE]).tz_localize("America/New_York"))
def regel_ny(px, s, e_ein, e_aus_plus_min, kost):
    a, b = px(t0ny(*s[0])), px(t0ny(*s[1])); x = px(t0ny(*e_ein)); y = px(t0ny(*e_ein) + e_aus_plus_min * 60)
    s_ = np.sign(b - a); r = -s_ * (y - x) / x - kost; ok = np.isfinite(r) & (s_ != 0); return pd.Series(r[ok], index=TAGE[ok])
zeile("NY: Signal 15-17, Einstieg 17:00 NY, 4 Std.", regel_ny(pC, ((15, 0), (17, 0)), (17, 0), 240, kC))
zeile("NY: Signal 15-17, Einstieg 17:30 NY, bis 21:00 NY", regel_ny(pC, ((15, 0), (17, 0)), (17, 30), 210, kC))
zeile("NY: Signal 15-17, Einstieg 18:00 NY, bis 21:00 NY", regel_ny(pC, ((15, 0), (17, 0)), (18, 0), 180, kC))
zeile("NY: Signal 15-16:55, Einstieg 16:55 NY, bis 21:00 NY", regel_ny(pC, ((15, 0), (16, 55)), (16, 55), 245, kC))
# USDJPY: Tick-Minuten (MITTE + Spread) vs. M1-Geldkurs -> zeigt den Mechanismus
print("\n=== Gegenprobe Mechanismus USDJPY: Mittelkurs (aus Ticks) vs. Geldkurs (M1), gleiche Regel, Kosten 1,3 Pip")
UT = lade("USDJPY", "/home/user/btc/histdata/{sym}_1m/*.parquet"); UB = lade("USDJPY", "/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet")
kU = 1.3 * 0.01 / np.nanmedian(UT.c.values)
zeile("USDJPY Geldkurs (M1) 20-22 / 22-02", regel(px_fn(UB), 1200, 1320, 1320, 1560, kU))
zeile("USDJPY Mittelkurs (Ticks) 20-22 / 22-02", regel(px_fn(UT), 1200, 1320, 1320, 1560, kU))
zeile("USDJPY Mittelkurs, Einstieg 22:30", regel(px_fn(UT), 1200, 1320, 1350, 1560, kU))
z = pd.to_datetime(UT.t.values, unit="s", utc=True).tz_convert("America/New_York"); mi = z.hour * 60 + z.minute
sp = pd.Series(UT.sp.values / 0.01, index=mi).groupby(level=0).median()
print("  USDJPY Median-Spread (Pips) je NY-Minute: " + " | ".join(f"{m // 60:02d}:{m % 60:02d} {sp.get(m, np.nan):.1f}" for m in (16 * 60, 16 * 60 + 55, 17 * 60, 17 * 60 + 5, 17 * 60 + 15, 17 * 60 + 30, 18 * 60, 19 * 60)))
