# r899: Orderflow ueber lange Historie als adaptive Bestaetigung (BVC-Delta NQ, echter Binance-Taker-Fluss BTC). Vorab r899_vorab.json (Commit 8b86730).
# Aufruf: cd backtest/nacht && python3 r899_orderflow_lang.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
from scipy.special import ndtr
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std(); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
def adaptiv(R, b, n):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return w
def bvc(c, v, same):
    dp = np.r_[np.nan, np.diff(c)]; dp[~same] = np.nan
    sg = pd.Series(dp).rolling(1000, min_periods=200).std().shift(1).values
    z = np.nan_to_num(dp / sg); return v * (2 * ndtr(z) - 1), v * np.sign(np.nan_to_num(dp))
# ---------- Diagnose: BVC gegen echtes MNQ-Delta
B = pd.read_parquet("r884_mnq_1m.parquet").sort_values(["tag", "m"]).reset_index(drop=True)
same = np.r_[False, B.tag.values[1:] == B.tag.values[:-1]]
B["bvc"], B["tr"] = bvc(B.c.values.astype(float), B.v.values.astype(float), same)
q("r899 - Diagnose: geschaetztes Delta gegen echtes MNQ-Tick-Delta (2024-11 - 2026-11)")
q(f"  je 1-Min-Kerze: Korrelation BVC {B.bvc.corr(B.delta):.2f} | Tick-Regel {B.tr.corr(B.delta):.2f} | Vorzeichen gleich BVC {(np.sign(B.bvc) == np.sign(B.delta)).mean():.0%}")
mm = B.m.values   # Minuten seit 09:30 (MNQ-Kerzen nur RTH; Fenster-Fix nach erstem Lauf, Hypothesen unveraendert)
for lab, sel in (("09:30-09:45", mm < 15), ("09:30-10:30", mm < 60), ("ganze RTH", mm < 390)):
    g = B[sel].groupby("tag")[["bvc", "tr", "delta"]].sum()
    q(f"  Fenster {lab} je Tag (n {len(g)}): Korr BVC {g.bvc.corr(g.delta):.2f} | TR {g.tr.corr(g.delta):.2f} | Vorzeichen gleich BVC {(np.sign(g.bvc) == np.sign(g.delta)).mean():.0%} TR {(np.sign(g.tr) == np.sign(g.delta)).mean():.0%}")
# ---------- NQ-Futures 2010-2026
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; mi = ny.hour * 60 + ny.minute
gap = np.r_[False, (K.inst.values[1:] == K.inst.values[:-1]) & (np.diff(K.t.values) <= 300)]
K["bvc"], K["tr"] = bvc(K.c.values.astype(float), K.v.values.astype(float), gap)
selV = (mi >= 540) & (mi < 570); selN = (mi >= 1080) | (mi < 570)
fV = K[selV].groupby(K.index[selV].normalize())[["bvc", "tr"]].sum()
dN = (K.index[selN] + pd.Timedelta(hours=6)).normalize(); fN = K[selN].groupby(dN)["bvc"].sum()
o900, o930 = K.o[mi == 540], K.o[mi == 570]; o900.index = o900.index.normalize(); o930.index = o930.index.normalize()
o900, o930 = o900[~o900.index.duplicated()], o930[~o930.index.duplicated()]; c944 = K.c[mi == 584]; c944.index = c944.index.normalize(); c944 = c944[~c944.index.duplicated()]
pv = np.sign(o930 - o900)
q(f"  Redundanz NQ 2010-2026: Vorzeichen BVC-V == Preis 09:00-09:30 an {(np.sign(fV.bvc) == pv.reindex(fV.index)).mean():.0%} der Tage, TR-V {(np.sign(fV.tr) == pv.reindex(fV.index)).mean():.0%}, BVC-N == Preis Nacht {(np.sign(fN) == np.sign(o930 - K.c[mi == 1080].groupby((K.index[mi == 1080] + pd.Timedelta(hours=6)).normalize()).last()).reindex(fN.index)).mean():.0%}")
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].sort_index()
Nq = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna(); KA = pd.DataFrame({"R": Nq}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA = KA.dropna(); KA = KA[KA.d != 0]
H = []
def teste(nm, D, merk, n, grenze):
    D = D.copy(); D["b"] = (np.sign(merk.reindex(D.index)) == D.d); D = D[merk.reindex(D.index).notna()]
    w = adaptiv(D.R, D.b, n); g = D.R * w; R2, g2 = D.R.iloc[n:], g.iloc[n:]; d = g2 - R2; t = d.mean() / d.std() * np.sqrt(len(d))
    h1, h2 = R2.index.year <= grenze, R2.index.year > grenze; beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
    ag, ng = D.R[D.b].iloc[:], D.R[~D.b]
    H.append(dict(k=nm, p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | Haelfte1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | Haelfte2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | Summe {R2.sum():+.0f}->{g2.sum():+.0f} | best./nicht {ag.mean():+.3f}/{ng.mean():+.3f} (Anteil {D.b.mean():.0%}) | aktiv {(w[n:] != 1).mean():.0%}"))
    return pd.Series(w, index=D.index)
teste("F1 ORB x BVC-V", O, fV.bvc, 250, 2017); teste("F2 KA x BVC-V", KA, fV.bvc, 250, 2017)
teste("F3 ORB x BVC-N", O, fN, 250, 2017); teste("F4 KA x BVC-N", KA, fN, 250, 2017)
teste("F5 ORB x TR-V", O, fV.tr, 250, 2017); teste("F6 KA x TR-V", KA, fV.tr, 250, 2017)
# ---------- BTC-Bots mit echtem Taker-Fluss
s85 = open("r885_krypto_fluss.py").read(); exec(s85[s85.index("KOST, NACHT"):s85.index("def stunden")])
for sym in ("BTC", "ETH"):
    Dk = lade(sym); m_ = Dk.index.hour * 60 + Dk.index.minute; s = Dk[(m_ >= 510) & (m_ < 660)]
    g = s.groupby(s.index.normalize()).agg(v=("v", "sum"), tb=("tb", "sum"), n_=("v", "size")); g = g[g.n_ >= 140]
    globals()[f"fl_{sym}"] = (2 * g.tb - g.v) / g.v
for bot, n in (("BTC_T1", 150), ("BTC_T2", 80)):
    D = X[X.bot == bot].set_index("tag")[["d", "R"]].sort_index()
    teste(f"{'F7' if bot == 'BTC_T1' else 'F8'} {bot} x BTC-Fluss", D, fl_BTC, n, 2022)
for bot, n in (("BTC_T1", 150), ("BTC_T2", 80)):
    D = X[X.bot == bot].set_index("tag")[["d", "R"]].sort_index()
    teste(f"{'F9' if bot == 'BTC_T1' else 'F10'} {bot} x ETH-Fluss", D, fl_ETH, n, 2022)
H = pd.DataFrame(H); H = H.sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"\n  {m} Hypothesen | BH q 0,10: {H.bh.sum()} | BESTANDEN: {H.ok.sum()}")
for r in H.itertuples(): q(f"  {r.k:24s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r899_log.txt", "w").write("\n".join(LOG) + "\n")
