# r906: EFF-Fund auf QQQ und 11 Grossaktien (Massive, echtes Volumen). Vorab r906_vorab.json. Aufruf: cd backtest/nacht && python3 r906_eff_aktien.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s70 = open("r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
def welch(a, b): return (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
def orb(sym, kost):
    d = pd.read_parquet(f"/home/user/btc/massive/aktien/{sym}_1m.parquet"); ny = pd.to_datetime(d.t.values, unit="ms").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    d.index = ny; d["m"] = ny.hour * 60 + ny.minute; d = d[(d.m >= 570) & (d.m < 960)]; Z = []; sp = []
    for tag, g in d.groupby(d.index.normalize()):
        if len(g) < 300 or g.m.iloc[0] != 570: continue
        m, o, h, l, c, v = g.m.values, g.o.values.astype(float), g.h.values.astype(float), g.l.values.astype(float), g.c.values.astype(float), g.v.values.astype(float)
        if len(sp) >= 14 and (m == 955).any() and (m == 575).any():
            A = float(np.mean(sp[-14:])); i0 = int(np.flatnonzero(m == 575)[0]); iend = int(np.flatnonzero(m == 955)[0]); body = c[i0 - 1] - o[0]
            eff = abs(body) / max(v[:i0].sum(), 1)
            if abs(body) > 0.05 * A:
                dd = 1 if body > 0 else -1; e = o[i0]; R = 0.1 * A
                x, _, _, _ = walk(o, h, l, c, i0, 1, dd, e, e - dd * R, e + dd * 10 * R, iend); Z.append(dict(tag=tag, sym=sym, R=(dd * (x - e) - kost * e) / R, eff=eff))
            else: Z.append(dict(tag=tag, sym=sym, R=np.nan, eff=eff))
        sp.append(h.max() - l.min())
    Z = pd.DataFrame(Z).set_index("tag"); Z["b"] = Z.eff / Z.eff.rolling(20, min_periods=15).mean().shift(1) > 1
    Z = Z[Z.eff.rolling(20, min_periods=15).mean().shift(1).notna()]; return Z.dropna(subset=["R"])
Qq = orb("QQQ", 0.0001); a, b = Qq.R[Qq.b], Qq.R[~Qq.b]; p1 = pw(welch(a, b))
q(f"r906 - QQQ ORB: {len(Qq)} Trades PF {a[a > 0].sum() / -Qq.R[Qq.R < 0].sum() if False else (Qq.R[Qq.R > 0].sum() / -Qq.R[Qq.R < 0].sum()):.2f} | EFF {a.mean():+.3f} (n {len(a)}) vs nicht {b.mean():+.3f} (n {len(b)}) | p {p1:.4f}")
AK = ["AAPL", "AMD", "AMZN", "AVGO", "COST", "GOOGL", "META", "MSFT", "NFLX", "NVDA", "TSLA"]; ALL = []; plus = 0
for s in AK:
    Z = orb(s, 0.0003); ALL.append(Z); x, y = Z.R[Z.b], Z.R[~Z.b]; plus += x.mean() > y.mean()
    q(f"  {s:5s}: n {len(Z):3d} | EFF {x.mean():+.3f} (n {len(x)}) vs nicht {y.mean():+.3f} (n {len(y)})")
A_ = pd.concat(ALL); x, y = A_.R[A_.b], A_.R[~A_.b]; p2 = pw(welch(x, y))
q(f"  gepoolt: EFF {x.mean():+.3f} (n {len(x)}) vs nicht {y.mean():+.3f} (n {len(y)}) | p {p2:.4f} | Aktien mit EFF > nicht: {plus} von 11")
P = sorted([("Q1", p1, p1 < 0.05), ("Q2", p2, p2 < 0.05 and plus >= 7)], key=lambda z: z[1])
bh = [p <= 0.10 * (k + 1) / 2 for k, (_, p, _) in enumerate(P)]; bh = [any(bh[k:]) for k in range(2)]
for (nm, p, ok), b_ in zip(P, bh): q(f"  {nm}: p {p:.4f} | {'BH' if b_ else '-'} | {'BESTANDEN' if (ok and b_) else 'nicht'}")
E = pd.read_parquet("r902_orb_eff.parquet"); j = E.join(Qq[["b"]].rename(columns={"b": "bq"}), how="inner")
q(f"  Diagnose NQ gleicher Zeitraum: {len(j)} gemeinsame ORB-Tage | EFF-Einstufung NQ == QQQ an {(j.EFF == j.bq).mean():.0%} | NQ-R EFF {j.R[j.EFF].mean():+.3f} vs nicht {j.R[~j.EFF].mean():+.3f}")
open("r906_log.txt", "w").write("\n".join(LOG) + "\n")
