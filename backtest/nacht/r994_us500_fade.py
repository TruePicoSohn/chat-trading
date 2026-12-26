# r994: Gegenprobe US500-CFD - Luecken-Fade an Quartalszahlen-Reaktionstagen (Regel wie r993 H3). Vorab nacht/r994_vorab.json (Commit 37cf7f8).
# Aufruf: cd backtest && python3 nacht/r994_us500_fade.py
import glob, numpy as np, pandas as pd
from scipy.stats import ttest_1samp
src78 = open("nacht/r978_bigtrade_orb.py").read(); exec(src78[src78.index("def lauf("):src78.index("def handel(")])      # lauf()
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/ftmo-1/histdata_m1/SPXUSD_1m/SPXUSD_1m_*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
K = K.assign(tag=ny.normalize(), m=ny.hour * 60 + ny.minute); K = K[(K.m >= 570) & (K.m < 960)]
tage = pd.DatetimeIndex(sorted(K.tag.unique()))
E8 = pd.read_csv("daten/earnings_8k_202.csv", parse_dates=["annahme_utc"]); et = E8.annahme_utc.dt.tz_convert("America/New_York").dt.tz_localize(None)
reak = set()
for t in et:                                                                     # Zuordnung wie r993
    ziel = t.normalize() + pd.Timedelta(days=1) if t.hour * 60 + t.minute >= 960 else t.normalize()
    i = tage.searchsorted(ziel)
    if i < len(tage) and (tage[i] - ziel).days <= 4: reak.add(tage[i])
Z = []; sp = []; vc = None
for tag, g in K.groupby("tag", sort=True):
    if len(g) < 300: vc = None; continue
    m = g.m.to_numpy(); O, H, L, C = (g[x].to_numpy() for x in ("o", "h", "l", "c")); e5 = np.flatnonzero(m == 575); ex = np.flatnonzero(m == 955)
    if len(sp) >= 14 and vc is not None and m[0] == 570 and len(e5) and len(ex):
        A = float(np.mean(sp[-14:])); gap = O[0] - vc
        if abs(gap) > 0.1 * A:
            d = -1 if gap > 0 else 1; k0 = int(e5[0]); e = O[k0]; R = 0.1 * A
            x = lauf(O, H, L, C, k0, d, e, e - d * R, e + d * 1.0 * A, int(ex[0]))
            Z.append(dict(tag=tag, reak=tag in reak, r1=(d * (x - e) - 0.0001 * e) / R, r2=(d * (x - e) - 0.0002 * e) / R))
    sp.append(H.max() - L.min()); vc = C[-1]
Z = pd.DataFrame(Z)
q(f"r994 - US500-CFD {tage.min():%Y-%m} - {tage.max():%Y-%m}: Fade-Signale {len(Z)}, davon an Reaktionstagen {int(Z.reak.sum())} (Reaktionstage im Zeitraum {sum(1 for t in reak if t >= tage.min())})")
for nm, X in (("Reaktionstage", Z[Z.reak]), ("Kontrolle: andere Tage", Z[~Z.reak])):
    h1, h2 = X[X.tag.dt.year <= 2019], X[X.tag.dt.year >= 2020]
    q(f"  {nm:24s}: n {len(X):4d} | PF {pf(X.r1.values):.2f} ({X.r1.mean():+.3f} R) | doppelte Kosten PF {pf(X.r2.values):.2f} | 2013-19 {h1.r1.mean():+.3f} R (n {len(h1)}) | 2020-26 {h2.r1.mean():+.3f} R (n {len(h2)})")
X = Z[Z.reak]; p = ttest_1samp(X.r1, 0, alternative="greater").pvalue
ok = pf(X.r1.values) > 1.15 and p < 0.05 and X[X.tag.dt.year <= 2019].r1.mean() > 0 and X[X.tag.dt.year >= 2020].r1.mean() > 0
q(f"\n  p (R > 0) {p:.4f} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
open("nacht/r994_log.txt", "w").write("\n".join(LOG) + "\n")
