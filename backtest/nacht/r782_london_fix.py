#!/usr/bin/env python3
# r782: genau nach r782_vorab.json (Commit 6a1e04e).
import glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
rng = np.random.default_rng(782); LOG = []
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
KO = {"USDJPY": (pU, 0.010, +1), "EURUSD": (pE, 0.0001, -1)}        # +1: Aktien hoch -> Paar long (Dollar hoch); EURUSD umgekehrt
tage = pd.bdate_range("2013-01-02", "2026-10-31")
fz = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC")); da = ~np.isnan(pU(fz)); tage = tage[da]
me = pd.Series(tage).groupby([tage.year, tage.month]).transform("max").values == tage.values
pos = np.arange(len(tage)); me_pos = pos[me]
plac = np.zeros(len(tage), bool)
for k in me_pos:
    plac[max(0, k - 5):k] = True
d = pd.read_parquet("backtest/daten/nq_1m_db.parquet", columns=["t", "c_adj"]).sort_values("t")
tN, cN = d.t.values.astype(np.int64) + 60, d.c_adj.values; del d
def pN(ts, maxalt=900):
    i = np.searchsorted(tN, ts, "right") - 1; i2 = np.maximum(i, 0)
    return np.where((i >= 0) & (ts - tN[i2] <= maxalt), cN[i2], np.nan)
alle = pd.bdate_range("2012-12-01", "2026-10-31")
sch = pd.Series(pN(sek(pd.DatetimeIndex([pd.Timestamp(x.date()).replace(hour=16) for x in alle]).tz_localize("America/New_York")), 600), index=alle).dropna()
mon_schluss = sch.groupby([sch.index.year, sch.index.month]).last()
def vormonat(dt):
    y, m = (dt.year, dt.month - 1) if dt.month > 1 else (dt.year - 1, 12)
    return mon_schluss.get((y, m), np.nan)
lon = lambda dts, hh, mm: sek(pd.DatetimeIndex([pd.Timestamp(x.date()).replace(hour=hh, minute=mm) for x in dts]).tz_localize("Europe/London"))

def regel(markt, dts, h0, m0, h1, m1, signal_bei=(15, 30)):
    f, kost, vz = KO[markt]
    a0, a1, s0 = lon(dts, h0, m0), lon(dts, h1, m1), lon(dts, *signal_bei)
    mtd = pN(s0) - np.array([vormonat(x) for x in dts])
    roh = (f(a1) - f(a0)) / f(a0); s = np.sign(mtd) * vz
    br = s * roh; ne = br - kost / f(a0)
    ok = np.isfinite(ne) & (s != 0)
    return pd.DataFrame({"brutto": br[ok], "netto": ne[ok], "kost": (kost / f(a0))[ok]}, index=dts[ok])

ME = tage[me]
p("r782 - London-Fix-Absicherungsfluss (Vorab 6a1e04e). Regel: Dollar MIT dem NQ-Monat, 15:30 -> 16:00 London, Monatsletzter")
G1 = regel("EURUSD", ME, 15, 30, 16, 0)
L, P = G1[G1.index.year <= 2019], G1[G1.index.year >= 2020]
zm = np.array([(np.where(rng.random(len(G1)) < .5, 1, -1) * G1.brutto.values - G1.kost.values).mean() for _ in range(2000)]); pz = (np.sum(zm >= G1.netto.mean()) + 1) / 2001
ok1 = pf(G1.netto) > 1.3 and pf(L.netto) > 1 and pf(P.netto) > 1 and pz < 0.05
p(f"\n=== G1 HAUPTPRUEFUNG EURUSD: n={len(G1)} Schnitt {100 * G1.netto.mean():+.4f} % PF {pf(G1.netto):.2f} Treffer {100 * (G1.netto > 0).mean():.0f} % | 2013-19 PF {pf(L.netto):.2f} | 2020-26 PF {pf(P.netto):.2f} | Zufallsrichtung p = {pz:.4f}")
p("    je Jahr PF: " + " | ".join(f"{y} {pf(g.netto):.2f}" for y, g in G1.groupby(G1.index.year)))
p(f"    -> {'BESTANDEN' if ok1 else 'nicht bestanden'}")
U1 = regel("USDJPY", ME, 15, 30, 16, 0)
p(f"\n  (zum Vergleich, nachtraeglich gedreht) USDJPY: n={len(U1)} PF {pf(U1.netto):.2f} | 2013-19 {pf(U1[U1.index.year <= 2019].netto):.2f} | 2020-26 {pf(U1[U1.index.year >= 2020].netto):.2f}")
p("    je Jahr PF: " + " | ".join(f"{y} {pf(g.netto):.2f}" for y, g in U1.groupby(U1.index.year)))
j = pd.concat([G1.netto.rename("eur"), U1.netto.rename("jpy")], axis=1).dropna(); p(f"    Korrelation EURUSD/USDJPY-Ergebnis je Monat: {j.corr().iloc[0, 1]:+.2f}")
p("\n=== G2 PLACEBO: 5 Handelstage VOR dem Monatsletzten (gleiche Regel)")
for mk in ("USDJPY", "EURUSD"):
    X = regel(mk, tage[plac], 15, 30, 16, 0); p(f"  {mk}: n={len(X)} Schnitt {100 * X.netto.mean():+.4f} % PF {pf(X.netto):.2f} (brutto {100 * X.brutto.mean():+.4f} %)")
p("\n=== G3 NACHBARN (Monatsletzter, beschreibend)")
for (h0, m0, h1, m1) in ((15, 0, 16, 0), (15, 45, 16, 0), (15, 30, 15, 45), (16, 0, 16, 30)):
    zeile = []
    for mk in ("USDJPY", "EURUSD"):
        X = regel(mk, ME, h0, m0, h1, m1); zeile.append(f"{mk} PF {pf(X.netto):.2f} (brutto {100 * X.brutto.mean():+.4f} %)")
    p(f"  {h0:02d}:{m0:02d}-{h1:02d}:{m1:02d}: " + " | ".join(zeile))
plac_ok = True
for mk in ("USDJPY", "EURUSD"):
    X = regel(mk, tage[plac], 15, 30, 16, 0); Y = regel(mk, ME, 15, 30, 16, 0); plac_ok = plac_ok and X.brutto.mean() < 0.5 * Y.brutto.mean()
p(f"\n>>> r782: G1 {'BESTANDEN' if ok1 else 'nicht bestanden'} | Placebo klar schwaecher: {'ja' if plac_ok else 'NEIN'} -> {'KANDIDAT' if ok1 and plac_ok else 'kein Kandidat'}")
pd.concat([G1.add_prefix("eur_"), U1.add_prefix("jpy_")], axis=1).to_csv("backtest/nacht/r782_monate.csv")
open("backtest/nacht/r782_log.txt", "w").write("\n".join(LOG) + "\n")
