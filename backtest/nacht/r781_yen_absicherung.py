#!/usr/bin/env python3
# r781: genau nach r781_vorab.json. H1 Tokio-Monatsletzter nach NQ-Monat, H2 London-Fix USDJPY gegen NQ-Monat.
import glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
rng = np.random.default_rng(781); LOG = []; ALPHA = 0.025
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def pf(x): x = np.asarray(x); v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
U = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob("backtest/daten/hd_usdjpy_*_1m.parquet"))]).sort_values("t").drop_duplicates("t")
tU, oU = U.t.values.astype(np.int64), U.o.values; del U
def pU(ts):
    i = np.searchsorted(tU, ts); i2 = np.minimum(i, len(tU) - 1)
    return np.where((i < len(tU)) & (tU[i2] - ts < 300), oU[i2], np.nan)
tage = pd.bdate_range("2013-01-02", "2026-10-31")
fz = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC")); da = ~np.isnan(pU(fz)); tage, fz = tage[da], fz[da]
me = pd.Series(tage).groupby([tage.year, tage.month]).transform("max").values == tage.values
ME, FZ = tage[me], fz[me]
# NQ-Minuten
d = pd.read_parquet("backtest/daten/nq_1m_db.parquet", columns=["t", "c_adj"]).sort_values("t")
tN, cN = d.t.values.astype(np.int64) + 60, d.c_adj.values; del d          # Zeit = Ende der Minute
def pN(ts, maxalt=900):
    i = np.searchsorted(tN, ts, "right") - 1; i2 = np.maximum(i, 0)
    return np.where((i >= 0) & (ts - tN[i2] <= maxalt), cN[i2], np.nan)
def ny_schluss(dt):                                     # Schluss 16:00 NY des Kalendertags dt (Ende Minute 15:59)
    return sek(pd.DatetimeIndex([pd.Timestamp(x.date()).replace(hour=16) for x in dt]).tz_localize("America/New_York"))
# Vormonats-Schluss: letzter NY-Handelstag des Vormonats mit Kurs um 16:00
alle = pd.bdate_range("2012-12-01", "2026-10-31"); sch = pd.Series(pN(ny_schluss(alle), 600), index=alle).dropna()
mon_schluss = sch.groupby([sch.index.year, sch.index.month]).last()
def vormonat(dt):
    y, m = (dt.year, dt.month - 1) if dt.month > 1 else (dt.year - 1, 12)
    return mon_schluss.get((y, m), np.nan)
# ---------------------------------------------------------------- H1
r1 = (pU(FZ) - pU(FZ + 7200) - 0.010) / pU(FZ)
mtd1 = []
for dt, f in zip(ME, FZ):
    vor = sch[sch.index < dt]                            # letzter US-Schluss VOR dem Fix (Vortag)
    mtd1.append(vor.iloc[-1] - vormonat(dt) if len(vor) else np.nan)
H = pd.DataFrame({"r": r1, "mtd": mtd1}, index=ME).dropna(); H = H[H.mtd != 0]; H["hoch"] = H.mtd > 0
p(f"r781 - Monatsletzte mit USDJPY- und NQ-Kurs: {len(H)} (NQ-Monat hoch: {H.hoch.sum()})")
ok1 = True
for nm, m in (("2013-19", H.index.year <= 2019), ("2020-26", H.index.year >= 2020)):
    a, b = H[m & H.hoch].r, H[m & ~H.hoch].r
    p(f"  H1 {nm}: NQ hoch n={len(a)} Schnitt {100 * a.mean():+.4f} % PF {pf(a):.2f} | NQ runter n={len(b)} Schnitt {100 * b.mean():+.4f} % PF {pf(b):.2f}")
    ok1 = ok1 and a.mean() > b.mean()
x, lab = H.r.values, H.hoch.values; dif = x[lab].mean() - x[~lab].mean()
zd = np.array([(lambda l: x[l].mean() - x[~l].mean())(rng.permutation(lab)) for _ in range(2000)]); pz1 = (np.sum(zd >= dif) + 1) / 2001
ok1 = ok1 and pz1 < ALPHA
p(f"  H1 2013-26: Unterschied {100 * dif:+.4f} %, Etiketten-Mischung p = {pz1:.3f} -> {'BESTANDEN' if ok1 else 'nicht bestanden'}")
# ---------------------------------------------------------------- H2
lon = lambda dt, hh, mm: sek(pd.DatetimeIndex([pd.Timestamp(x.date()).replace(hour=hh, minute=mm) for x in dt]).tz_localize("Europe/London"))
a0, a1 = lon(ME, 15, 30), lon(ME, 16, 0)
mtd2 = np.array([pN(np.array([t]))[0] - vormonat(dt) for t, dt in zip(a0, ME)])
roh = (pU(a1) - pU(a0)) / pU(a0)
H2 = pd.DataFrame({"roh": roh, "mtd": mtd2}, index=ME).dropna(); H2 = H2[H2.mtd != 0]
H2["brutto"] = -np.sign(H2.mtd) * H2.roh; H2["netto"] = H2.brutto - 0.010 / pU(a0[np.isin(ME, H2.index)])
L2, P2 = H2[H2.index.year <= 2019], H2[H2.index.year >= 2020]
zm = np.array([(np.where(rng.random(len(H2)) < .5, 1, -1) * H2.brutto.values - (H2.brutto - H2.netto).values).mean() for _ in range(2000)])
pz2 = (np.sum(zm >= H2.netto.mean()) + 1) / 2001
ok2 = pf(H2.netto) > 1.3 and pf(L2.netto) > 1 and pf(P2.netto) > 1 and pz2 < ALPHA
p(f"\n  H2 London-Fix USDJPY gegen NQ-Monat: 2013-26 n={len(H2)} Schnitt {100 * H2.netto.mean():+.4f} % PF {pf(H2.netto):.2f} | 2013-19 PF {pf(L2.netto):.2f} | 2020-26 PF {pf(P2.netto):.2f} | Zufallsrichtung p = {pz2:.3f}")
p(f"     (Info) ohne Richtung: USDJPY 15:30-16:00 London am Monatsletzten brutto {100 * H2.roh.mean():+.4f} % | -> {'BESTANDEN' if ok2 else 'nicht bestanden'}")
if ok1:
    for nm, m in (("2013-19", H.index.year <= 2019), ("2020-26", H.index.year >= 2020)):
        g = H[m]; fest = 3 * g.r / 0.007; staf = np.where(g.hoch, 4, 2) * g.r / 0.007
        p(f"  Anwendung {nm} (R bei Stop 0,7 %): fest 3 % {fest.sum():+.1f} | Staffel 4/2 % {staf.sum():+.1f}")
p(f"\n>>> r781: H1 {'BESTANDEN' if ok1 else 'nein'} | H2 {'BESTANDEN' if ok2 else 'nein'}")
open("backtest/nacht/r781_log.txt", "w").write("\n".join(LOG) + "\n")
