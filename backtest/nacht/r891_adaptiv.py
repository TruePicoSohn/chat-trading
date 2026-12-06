# r891: selbst-anpassender Bestaetigungs-Filter fuer den ORB. Vorab r891_vorab.json. Aufruf: cd backtest/nacht && python3 r891_adaptiv.py
import glob, zipfile, numpy as np, pandas as pd
from math import erf, sqrt
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std(); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].sort_index()
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; mi = ny.hour * 60 + ny.minute
o900, o930 = K.o[mi == 540], K.o[mi == 570]; o900.index = o900.index.normalize(); o930.index = o930.index.normalize()
A1 = (np.sign(o930 - o900).reindex(O.index) == O.d)
src = open("r890_krypto_bestaetigung.py").read(); exec(src[src.index("def f5"):src.index("Bt, Et")]); Bt, Et = f5("BTC"), f5("ETH")
A2 = ((Bt.imb.reindex(O.index) == O.d) & (Et.imb.reindex(O.index) == O.d))
def adaptiv(R, best, n=250):
    w = np.ones(len(R)); r, b = R.values, best.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = 1.5 if b[i] else 0.5
    return pd.Series(w, index=R.index)
for nm, best, ab, teil in (("A1 NQ-Preis 09:00-09:30", A1, "2010-01-01", 2017), ("A2 BTC+ETH-Fluss 09:30-09:35", A2, "2019-01-01", 2022)):
    msk = best.notna() & (O.index >= ab); R = O.R[msk]; b = best[msk].astype(bool); w = adaptiv(R, b); g = R * w
    gueltig = R.index[250:]; R2, g2 = R[gueltig], g[gueltig]; diff = g2 - R2; t = diff.mean() / diff.std() * np.sqrt(len(diff))
    h1, h2 = R2.index.year <= teil, R2.index.year > teil
    ok = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2]) and pw(t) < 0.05
    print(f"\n{nm}: {len(R2)} Trades nach Vorlauf ({R2.index[0].date()} - {R2.index[-1].date()}), Filter aktiv an {(w[gueltig] != 1).mean():.0%} der Tage")
    for lab, m in (("gesamt", slice(None)), (f"bis {teil}", h1), (f"ab {teil + 1}", h2)):
        print(f"  {lab:9s}: Basis Sharpe {sh(R2[m]):.3f} PF {pf(R2[m]):.2f} Summe {R2[m].sum():+.0f} R | adaptiv Sharpe {sh(g2[m]):.3f} PF {pf(g2[m]):.2f} Summe {g2[m].sum():+.0f} R")
    print(f"  gepaarte Differenz p {pw(t):.4f} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
