# r860: ORB 5 Min haeufiger (Mindest-Koerper 0,05 / 0 ATR) gegen Bot-Fassung 0,10. Vorab r860_vorab.json. Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r860_orb_haeufiger.py
import glob, numpy as np, pandas as pd, numba
from r797_ftmo_flotte import flotte
src = open("r842_orb_netz.py").read(); exec(src[src.index("@numba.njit(cache=True)\ndef pfad_exit"):src.index("@numba.njit(cache=True)\ndef burst")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
mi = K.index.hour * 60 + K.index.minute; K = K[(mi >= 570) & (mi < 960)].copy(); K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
TH = (0.10, 0.05, 0.0); Z, sp, ntage = [], [], 0
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300: continue
    if len(sp) >= 14 and g.m.iloc[0] <= 571:
        ntage += 1; atr = float(np.mean(sp[-14:])); a = (g.m.values, g.o.values, g.h.values, g.l.values, g.c.values); z = {"tag": tag}
        for th in TH:
            p, e = orb(*a, 5, th * atr, 1, 0.10 * atr, 10.0); z[th] = (p - 0.00006 * e) / (0.1 * atr) if np.isfinite(p) else np.nan
        Z.append(z)
    sp.append(g.h.max() - g.l.min())
R = pd.DataFrame(Z).set_index("tag"); j = R.index.year; L, P = j <= 2017, j >= 2018
q(f"r860 - ORB 5 Min, Mindest-Koerper-Varianten, NQ {R.index[0].date()}..{R.index[-1].date()}, R je Trade")
for th in TH:
    x = R[th].dropna(); jj = x.index.year
    q(f"  th {th:.2f}: {len(x) / ntage * 5:.1f} Trades/Woche | PF Lernen {pf(x[jj <= 2017]):.2f} ({x[jj <= 2017].sum():+.0f} R) | Pruefen {pf(x[jj >= 2018]):.2f} ({x[jj >= 2018].sum():+.0f} R) | Treffer {(x > 0).mean():.0%}")
kand = [th for th in (0.05, 0.0) if R[th].notna().sum() / ntage >= 0.6]
w = max(kand, key=lambda th: R[th][L].sum()) if kand else None
q(f"  Kandidaten mit >= 3/Woche: {kand} -> Lern-Bester th {w}")
T = pd.read_parquet("r836_tage.parquet"); dt = T.index; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
def ftmo(orbR):
    y = T.y + orbR.reindex(dt).fillna(0) * 250; nn, vv = [], []
    for i0 in STARTS:
        r = flotte(y.values, dt, i0, min(int(dt.searchsorted(dt[i0] + pd.DateOffset(months=24))), len(dt)), 2000, 1, puffer=5000, carry=T.carry.values); nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
    return np.median(nn), np.mean(vv), y.groupby(y.index.to_period("M")).sum().mean()
b = ftmo(R[0.10].fillna(0)); q(f"  FTMO-Plan mit Bot-Fassung th 0,10: {b[2]:+,.0f} $/Mon | 24 M Median {b[0]:+,.0f} | verloren {b[1]:.2f}x")
ok = False
if w is not None:
    c = ftmo(R[w].fillna(0)); xp, bp = R[w][P].dropna(), R[0.10][P].dropna()
    ok = xp.sum() > bp.sum() and pf(xp) > 1.3 and c[0] > b[0] and c[1] <= b[1]
    q(f"  FTMO-Plan mit th {w}: {c[2]:+,.0f} $/Mon | 24 M Median {c[0]:+,.0f} | verloren {c[1]:.2f}x | Pruefen Summe {xp.sum():+.0f} vs {bp.sum():+.0f} R, PF {pf(xp):.2f}")
q(f"=============== ERGEBNIS r860: {'th ' + str(w) + ' UEBERNEHMEN' if ok else 'Bot-Fassung th 0,10 bleibt'}")
R.to_parquet("r860_R.parquet"); open("r860_log.txt", "w").write("\n".join(LOG) + "\n")
