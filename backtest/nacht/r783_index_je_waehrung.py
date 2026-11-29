#!/usr/bin/env python3
# r783: genau nach r783_vorab.json.
import glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
rng = np.random.default_rng(783); LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def pf(x): x = np.asarray(x); x = x[np.isfinite(x)]; v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
def lade(muster):
    D = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob(muster))]).sort_values("t").drop_duplicates("t")
    t, o = D.t.values.astype(np.int64), D.o.values
    def f(ts):
        i = np.searchsorted(t, ts); i2 = np.minimum(i, len(t) - 1)
        return np.where((i < len(t)) & (t[i2] - ts < 300), o[i2], np.nan)
    return f
pU, pE = lade("backtest/daten/hd_usdjpy_*_1m.parquet"), lade("backtest/daten/hd_eurusd*_1m.parquet")
tage = pd.bdate_range("2017-02-01", "2026-10-31")
fz = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC")); da = ~np.isnan(pU(fz)); tage = tage[da]
ME = tage[pd.Series(tage).groupby([tage.year, tage.month]).transform("max").values == tage.values]
lon = lambda dts, hh, mm: sek(pd.DatetimeIndex([pd.Timestamp(x.date()).replace(hour=hh, minute=mm) for x in dts]).tz_localize("Europe/London"))
def index_mtd(datei, dts):
    I = pd.read_csv(datei, parse_dates=["d"]).set_index("d").c
    ms = I.groupby([I.index.year, I.index.month]).last()
    out = []
    for x in dts:
        vor = I[I.index < x]; y, m = (x.year, x.month - 1) if x.month > 1 else (x.year - 1, 12)
        out.append(vor.iloc[-1] - ms.get((y, m), np.nan) if len(vor) else np.nan)
    return np.array(out)
def regel(f, kost, vz, mtd, dts):
    a0, a1 = lon(dts, 15, 30), lon(dts, 16, 0)
    s = np.sign(mtd) * vz; br = s * (f(a1) - f(a0)) / f(a0); ne = br - kost / f(a0); ok = np.isfinite(ne) & (s != 0)
    return pd.DataFrame({"brutto": br[ok], "netto": ne[ok], "kost": (kost / f(a0))[ok]}, index=dts[ok])
K1 = regel(pE, 0.0001, -1, index_mtd("backtest/daten/index_tage_grxeur.csv", ME), ME)
L, P = K1[K1.index.year <= 2021], K1[K1.index.year >= 2022]
zm = np.array([(np.where(rng.random(len(K1)) < .5, 1, -1) * K1.brutto.values - K1.kost.values).mean() for _ in range(2000)]); pz = (np.sum(zm >= K1.netto.mean()) + 1) / 2001
ok = pf(K1.netto) > 1.3 and pf(L.netto) > 1 and pf(P.netto) > 1 and pz < 0.05
p("r783 - London-Fix mit eigenem Aktienindex (Vorab r783_vorab.json)")
p(f"=== K1 EURUSD mit DAX-Monat: n={len(K1)} Schnitt {100 * K1.netto.mean():+.4f} % PF {pf(K1.netto):.2f} | 2017-21 PF {pf(L.netto):.2f} | 2022-26 PF {pf(P.netto):.2f} | Zufallsrichtung p = {pz:.3f} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
K2 = regel(pU, 0.010, +1, index_mtd("backtest/daten/index_tage_jpxjpy.csv", ME), ME)
p(f"  K2 (beschreibend) USDJPY mit Nikkei-Monat: n={len(K2)} PF {pf(K2.netto):.2f} | 2017-21 {pf(K2[K2.index.year <= 2021].netto):.2f} | 2022-26 {pf(K2[K2.index.year >= 2022].netto):.2f}")
p(f"\n>>> r783: {'BESTANDEN' if ok else 'nicht bestanden -> London-Fix-Absicherungs-Idee beendet, USDJPY-Signal nur Beobachtung'}")
open("backtest/nacht/r783_log.txt", "w").write("\n".join(LOG) + "\n")
