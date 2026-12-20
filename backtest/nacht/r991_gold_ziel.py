# r991: Gold-Nacht (GNF ALT) mit Ziel 0,5 ATR vs ohne Ziel; Gegenprobe Silber. Vorab nacht/r991_vorab.json (Commit c391381).
# Aufruf: cd backtest && python3 nacht/r991_gold_ziel.py
import sys, glob, numpy as np, pandas as pd
from scipy.stats import ttest_rel
src78 = open("nacht/r978_bigtrade_orb.py").read(); exec(src78[src78.index("def lauf("):src78.index("def handel(")])      # lauf()
sys.path.insert(0, "/home/user/btc"); from lesen import histdata_echt_utc
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
def gnf(sym, kost):
    G = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/btc/histdata/{sym}_1m/{sym}_1m_20*.parquet"))]).drop_duplicates("t").sort_values("t")
    tu = histdata_echt_utc(G.t.to_numpy().astype(np.int64) * 1000) // 1000
    nyz = pd.to_datetime(tu, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    G = G.assign(m=nyz.hour * 60 + nyz.minute, sitz=(nyz + pd.Timedelta(hours=6)).normalize())
    S = G.groupby("sitz").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("c", "size")); S = S[S.n >= 600]
    tr = np.maximum(S.h - S.l, np.maximum((S.h - S.c.shift()).abs(), (S.l - S.c.shift()).abs())); atr20 = tr.ewm(alpha=1 / 20, adjust=False).mean().shift(1)
    Z = []
    for sitz, g in G.groupby("sitz", sort=True):
        if sitz.year < 2013 or sitz not in atr20.index or not atr20[sitz] > 0: continue
        A = float(atr20[sitz]); mm = g.m.to_numpy(); v = np.flatnonzero(mm == 1200); e8 = np.flatnonzero(mm == 500); ex = np.flatnonzero(mm == 985)
        if not (len(v) and len(e8) and len(ex)) or not (v[0] < e8[0] < ex[0]): continue
        O, H, L, C = (g[x].to_numpy() for x in ("o", "h", "l", "c")); nacht = C[e8[0] - 1] - O[v[0]]
        if abs(nacht) / A <= 0.5: continue
        d = 1 if nacht > 0 else -1; k0 = int(e8[0]); e = O[k0]; R = 0.5 * A
        x_ohne = lauf(O, H, L, C, k0, d, e, e - d * R, e + d * 1e9, int(ex[0]))
        x_mit = lauf(O, H, L, C, k0, d, e, e - d * R, e + d * 0.5 * A, int(ex[0]))
        Z.append(dict(jahr=sitz.year, ohne=(d * (x_ohne - e) - kost) / R, mit=(d * (x_mit - e) - kost) / R))
    return pd.DataFrame(Z)
G = gnf("XAUUSD", 0.35); S = gnf("XAGUSD", 0.03)
q("r991 - Gold-Nacht (ALT, q > 0,5), Stop 0,5 ATR: ohne Ziel (jetzt) vs Ziel 0,5 ATR; Ergebnis je Trade in R nach Kosten")
ok = True
for nm, X in (("Gold 2013-19", G[G.jahr <= 2019]), ("Gold 2020-26", G[G.jahr >= 2020]), ("Gold gesamt", G), ("Silber 2013-26 (Gegenprobe)", S)):
    p = ttest_rel(X.mit, X.ohne, alternative="greater").pvalue
    q(f"  {nm:28s} n {len(X):4d} | ohne Ziel PF {pf(X.ohne.values):.2f} {X.ohne.mean():+.3f} R | mit Ziel PF {pf(X.mit.values):.2f} {X.mit.mean():+.3f} R | Differenz {(X.mit - X.ohne).mean():+.3f} R, p {p:.4f}")
    if nm.startswith("Gold 20"): ok &= (X.mit - X.ohne).mean() > 0
    if nm == "Gold gesamt": ok &= p < 0.05
    if nm.startswith("Silber"): ok &= (X.mit - X.ohne).mean() > 0 and p < 0.05
q(f"\nr991: {'BESTANDEN' if ok else 'nicht bestanden'}")
open("nacht/r991_log.txt", "w").write("\n".join(LOG) + "\n")
