# r933: Nasdaq-ORB zu anderen Uhrzeiten + ER5. Vorab r933_vorab.json. Aufruf: cd backtest/nacht && python3 r933_orb_zeiten.py
import glob, numpy as np, pandas as pd, numba
s05 = open("r905_level_fluss.py").read(); exec(s05[:s05.index("# Volumen je (Tag, Minute)")])
LOG = []
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
ZEIT = {"03:00": (180, 565), "08:30": (510, 565), "10:00": (600, 955), "14:00": (840, 955)}
Z = {k: [] for k in ZEIT}; sp = []
tg = pd.Series(np.arange(len(K))).groupby(DAT).agg(["first", "last"])
for tag, (i0, i1) in tg.iterrows():
    m = MI[i0:i1 + 1]; sel = np.flatnonzero((m >= 570) & (m < 960)) + i0
    if tag.day_of_week >= 5 or len(sel) < 300: continue
    if len(sp) >= 14:
        A = float(np.mean(sp[-14:]))
        for k, (auf, aus) in ZEIT.items():
            w = np.flatnonzero((m >= auf) & (m < auf + 5)) + i0; ie = np.flatnonzero(m == auf + 5); ix = np.flatnonzero(m == aus)
            if len(w) < 4 or not len(ie) or not len(ix): continue
            ie, ix = ie[0] + i0, ix[0] + i0; body = C_[w[-1]] - O_[w[0]]
            weg = abs(C_[w[0]] - O_[w[0]]) + np.abs(np.diff(C_[w])).sum(); er = abs(body) / weg if weg > 0 else np.nan
            rec = dict(tag=tag, er=er, R=np.nan)
            if abs(body) > 0.05 * A:
                d = 1 if body > 0 else -1; e = O_[ie]; R = 0.1 * A
                x, _, _, _ = walk(O_, H_, L_, C_, ie, 1, d, e, e - d * R, e + d * 10 * R, ix); rec["R"] = (d * (x - e) - KOST * e) / R; rec["k"] = KOST * e / R
            Z[k].append(rec)
    sp.append(H_[sel].max() - L_[sel].min())
E = {}; SER = {}
for k in ZEIT:
    D = pd.DataFrame(Z[k]).set_index("tag"); D["rel"] = D.er / D.er.rolling(20, min_periods=15).mean().shift(1); D = D.dropna(subset=["R"])
    for v, X in (("U", D), ("F", D[D.rel > 1])):
        j = X.index.year; L, P = j <= 2017, j >= 2018; x = X.R
        E[(k, v)] = dict(pfL=pf_(x[L]), pfP=pf_(x[P]), nL=L.sum(), nP=P.sum(), p2=pf_((X.R - X.k)[P]), p=pw(x.mean() / x.std() * np.sqrt(len(x))), mL=x[L].mean(), mP=x[P].mean())
        e = E[(k, v)]; q(f"  ORB {k} {'ohne' if v == 'U' else 'ER5 '}: n {len(x):4d} | PF Lernen {e['pfL']:.2f} ({e['mL']:+.3f}) Pruefen {e['pfP']:.2f} ({e['mP']:+.3f}) dopp.K {e['p2']:.2f} | p {e['p']:.4f}")
        if v == "F": SER[k] = x
F = {k[0]: v for k, v in E.items() if k[1] == "F"}; ps = sorted(F, key=lambda k: F[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if F[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in F if k in bh and min(F[k]["pfL"], F[k]["pfP"]) > 1.15 and min(F[k]["nL"], F[k]["nP"]) >= 40 and F[k]["p2"] > 1.0]
q(f"r933 - Nasdaq-ORB andere Zeiten + ER5: BH {sorted(bh) or 'keine'} | BESTANDEN {OK or 'keine'}")
if OK:
    X0 = pd.read_parquet("r866_trades.parquet"); O = X0[X0.bot == "ORB"].set_index("tag").R
    for k in OK: j = SER[k].index.intersection(O.index); q(f"  Korrelation {k} vs 09:30-ORB: {SER[k][j].corr(O[j]):+.2f} (gemeinsam {len(j)})")
pd.DataFrame(SER).to_parquet("r933_serien.parquet"); open("r933_log.txt", "w").write("\n".join(LOG) + "\n")
