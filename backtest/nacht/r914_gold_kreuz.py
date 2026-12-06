# r914: Gold-Nacht + Bestaetigung aus Silber/EURUSD/USDJPY im Signalfenster, adaptiv. Vorab r914_vorab.json. Aufruf: cd backtest/nacht && python3 r914_gold_kreuz.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def adaptiv(R, b, n):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
def lade(m):
    fs = sorted(glob.glob(f"/home/user/btc/histdata/{m}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{m}_1m/*.parquet"))
    d = pd.concat([pd.read_parquet(f, columns=["t", "o", "c"]) for f in fs]).drop_duplicates("t").sort_values("t")
    ny = pd.to_datetime(d.t.values, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); return ny, d.o.values, d.c.values
X = pd.read_parquet("r866_trades.parquet"); G = X[X.bot == "GOLD"].set_index("tag")[["d", "R"]].sort_index()
def richtung(m):
    ny, o, c = lade(m); out = {}
    for tag in G.index:
        a, b = tag - pd.Timedelta(hours=4), tag + pd.Timedelta(hours=8, minutes=20)
        i0, i1 = ny.searchsorted(a), ny.searchsorted(b)
        if i0 >= len(ny) or i1 >= len(ny) or i1 <= i0 + 60 or (ny[i0] - a) > pd.Timedelta(minutes=30) or (ny[i1] - b) > pd.Timedelta(minutes=10): continue
        out[tag] = np.sign(c[i1 - 1] - o[i0])
    return pd.Series(out)
S = {"X1": (richtung("XAGUSD"), 1), "X2": (richtung("EURUSD"), 1), "X3": (richtung("USDJPY"), -1)}
H = []
for k, (r_, vz) in S.items():
    D = G[r_.reindex(G.index).notna()].copy(); D["b"] = (r_.reindex(D.index) * vz == D.d)
    for n in (100, 60, 150):
        w = adaptiv(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[n:], g.iloc[n:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
        h1, h2 = R2.index.year <= 2017, R2.index.year > 2017; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
        txt = f"n {len(R2):3d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%}) | p {pw(t):.4f} | {'beide' if beide else '-'}"
        if n == 100: H.append(dict(k=k, p=pw(t), beide=beide, txt=txt))
        else: q(f"  Nachbar {k} n={n}: {txt}")
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"r914 - Gold-Nacht x verwandte Maerkte | {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k} {r.txt} | {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r914_log.txt", "w").write("\n".join(LOG) + "\n")
