# r922: A1-Filter auf Kern-A V2 (Range-Stop wie im EA). Vorab r922_vorab.json. Aufruf: cd backtest/nacht && python3 r922_ka_v2.py
import glob, numpy as np, pandas as pd, numba
s05 = open("r905_level_fluss.py").read(); exec(s05[:s05.index("# Volumen je (Tag, Minute)")])
LOG = []
Z = []; sp = []; kurs20 = pd.Series(C_, index=DAT).groupby(DAT.year).median()
tg = pd.Series(np.arange(len(K))).groupby(DAT).agg(["first", "last"])
for tag, (i0, i1) in tg.iterrows():
    m = MI[i0:i1 + 1]; sel = np.flatnonzero((m >= 570) & (m < 960)) + i0
    if tag.day_of_week >= 5 or len(sel) < 300: continue
    if MI[sel[0]] == 570 and len(sp) >= 14 and (MI[sel] == 585).any() and (MI[sel] == 955).any():
        A = float(np.mean(sp[-14:])); i45 = sel[np.flatnonzero(MI[sel] == 585)[0]]; iend = sel[np.flatnonzero(MI[sel] == 955)[0]]
        mv = C_[i45 - 1] - O_[sel[0]]
        rg = np.flatnonzero((m >= 555) & (m < 570)) + i0; p9 = np.flatnonzero(m == 540) + i0
        if abs(mv) > 0.15 * A and len(rg) >= 5:
            d = 1 if mv > 0 else -1; e = O_[i45]; st = L_[rg].min() if d == 1 else H_[rg].max(); R = d * (e - st)
            f = kurs20[tag.year] / 20000.0 if tag.year <= 2018 else 1.0
            if 4 * f <= R <= 150 * f:
                x, _, _, _ = walk(O_, H_, L_, C_, i45, 1, d, e, st, e + d * 2 * R, iend)
                b = (np.sign(O_[sel[0]] - O_[p9[0]]) == d) if len(p9) else False
                Z.append(dict(tag=tag, d=d, R=(d * (x - e) - KOST * e) / R, b=bool(b)))
    sp.append(H_[sel].max() - L_[sel].min())
D = pd.DataFrame(Z).set_index("tag").sort_index(); pf_ = lambda x: x[x > 0].sum() / -x[x < 0].sum()
q(f"r922 - Kern-A V2 NQ-Futures: {len(D)} Trades {D.index[0].date()} - {D.index[-1].date()} | PF {pf_(D.R):.2f} Mittel {D.R.mean():+.3f} R | A1 bestaetigt {D.b.mean():.0%}: {D.R[D.b].mean():+.3f} vs nicht {D.R[~D.b].mean():+.3f}")
n = 250; ev = np.arange(len(D)) >= n; R2 = D.R[ev]; h1, h2 = R2.index.year <= 2017, R2.index.year > 2017
for hi, lo in ((1.5, 0.5), (1.25, 0.75)):
    w = np.ones(len(D)); r, bb = D.R.values, D.b.values
    for i in range(n, len(D)):
        rr, bk = r[i - n:i], bb[i - n:i]
        if bk.any() and (~bk).any() and rr[bk].mean() - rr[~bk].mean() > 0: w[i] = hi if bb[i] else lo
    g = R2 * (w[ev] / w[ev].mean()); d = g - R2; t = d.mean() / d.std() * np.sqrt(len(d)); beide = sh(g[h1]) > sh(R2[h1]) and sh(g[h2]) > sh(R2[h2])
    q(f"  Gewichte {hi}/{lo}: Sharpe {sh(R2):.3f}->{sh(g):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g[h2]):.3f} | p {pw(t):.4f} | aktiv {(w[ev] != 1).mean():.0%} | {'BESTANDEN' if (beide and pw(t) < 0.05) else 'nicht'}")
open("r922_log.txt", "w").write("\n".join(LOG) + "\n")
