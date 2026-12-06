# r908: 'leichte Bewegung' als eigene Strategie (NQ-Futures 2010-2026). Vorab r908_vorab.json. Aufruf: cd backtest/nacht && python3 r908_leicht.py
import glob, numpy as np, pandas as pd, numba
from math import erf, sqrt
s05 = open("r905_level_fluss.py").read(); exec(s05[:s05.index("Z = []; sp = []")])
LOG = []
pf2 = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
Z = {k: [] for k in ("S1", "S2", "S3")}; sp = []; feat = []
tg = pd.Series(np.arange(len(K))).groupby(DAT).agg(["first", "last"]); vorher = None
for tag, (i0, i1) in tg.iterrows():
    m = MI[i0:i1 + 1]; sel = np.flatnonzero((m >= 570) & (m < 960)) + i0
    if tag.day_of_week >= 5 or len(sel) < 300: 
        continue
    r0 = sel[0]; ok = MI[r0] == 570 and (MI[sel] == 955).any() and (MI[sel] == 600).any()
    if ok and len(sp) >= 14:
        A = float(np.mean(sp[-14:])); iend = sel[np.flatnonzero(MI[sel] == 955)[0]]; i10 = sel[np.flatnonzero(MI[sel] == 600)[0]]
        k = tage_ix[tag]; pre9 = np.flatnonzero(m == 540)
        o18 = O_[vorher] if vorher is not None else np.nan
        vN = (CS[k - 1, 1439] - CS[k - 1, 1079] if k > 0 else np.nan) + vol_spanne(k, 0, 570)
        rows = {"S1": (O_[r0] - o18, vN, r0), "S2": ((O_[r0] - O_[i0 + pre9[0]]) if len(pre9) else np.nan, vol_spanne(k, 540, 570), r0), "S3": (C_[i10 - 1] - O_[r0], vol_spanne(k, 570, 600), i10)}
        f = {"tag": tag}
        for s, (mv, vv, ie) in rows.items():
            f[s] = abs(mv) / vv if np.isfinite(mv) and vv > 0 else np.nan
            if np.isfinite(mv) and abs(mv) > 0.05 * A:
                d = 1 if mv > 0 else -1; e = O_[ie]; R = 0.25 * A
                x, _, _, _ = walk(O_, H_, L_, C_, ie, 1, d, e, e - d * R, e + d * 2 * R, iend); Z[s].append(dict(tag=tag, R=(d * (x - e) - KOST * e) / R, kst=KOST * e / R))
        feat.append(f)
    sp.append(H_[sel].max() - L_[sel].min()); i18 = np.flatnonzero(m == 1080); vorher = i0 + i18[0] if len(i18) else None
F = pd.DataFrame(feat).set_index("tag"); EF = (F / F.rolling(20, min_periods=15).mean().shift(1)) > 1
E = []
for s in Z:
    D = pd.DataFrame(Z[s]).set_index("tag"); D["b"] = EF[s].reindex(D.index).fillna(False)
    for v, X_ in (("U", D), ("F", D[D.b])):
        L, P = X_[X_.index.year <= 2017], X_[X_.index.year >= 2018]; t = L.R.mean() / L.R.std() * np.sqrt(len(L))
        E.append(dict(v=f"{s}{v}", nL=len(L), nP=len(P), pfL=pf2(L.R), pfP=pf2(P.R), mP=P.R.mean(), p2=pf2(P.R - P.kst), p=pw(t), mL=L.R.mean()))
E = pd.DataFrame(E); mU = dict(zip(E.v, E.mP)); E = E.sort_values("p").reset_index(drop=True); m_ = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m_) + 1) / m_; E["bh"] = E.bh[::-1].cummax()[::-1]
E["ok"] = E.bh & (E.pfP > 1.15) & (E.mP > 0) & (E.p2 > 1) & np.array([(v[-1] == "U") or (mU[v] > mU[v[:-1] + "U"]) for v in E.v])
q(f"r908 - leichte Bewegung als eigene Strategie | {m_} Varianten | BH q 0,10: {E.bh.sum()} | BESTANDEN: {E.ok.sum()}")
for r in E.itertuples(): q(f"  {r.v:4s} | Lernen n {r.nL:4d} PF {r.pfL:.2f} Mittel {r.mL:+.3f} p {r.p:.4f} | Pruefen n {r.nP:4d} PF {r.pfP:.2f} Mittel {r.mP:+.3f} dopp.K {r.p2:.2f} | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r908_log.txt", "w").write("\n".join(LOG) + "\n")
