# r882b: BEOBACHTEN (nur Jahr 1 bis 30.11.2025): MNQ-Tages-Orderflow vs ORB- und Kern-A-Ergebnis. Aufruf: cd backtest/nacht && python3 r882b_beobachten.py
import glob, numpy as np, pandas as pd
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
M = pd.read_parquet("r882_mnq_tag.parquet")
for k in ("on_vol", "o5_vol", "rth_vol"): M[k + "_r"] = M[k] / M[k].rolling(20, min_periods=10).median().shift(1)
M["lam_v"] = M.lam.shift(1); M["lam_r"] = M.lam_v / M.lam_v.rolling(20, min_periods=10).median().shift(1); M["rimb_v"] = M.rth_imb.shift(1)
X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]]
N = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna()
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/NQ_1m_202[456]*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); K.index = ny; mi = ny.hour * 60 + ny.minute
o930 = K.o[mi == 570]; c944 = K.c[mi == 584]; o930.index = o930.index.normalize(); c944.index = c944.index.normalize()
KA = pd.DataFrame({"R": N}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA = KA.dropna()
J1 = lambda df: df[(df.index >= "2024-11-25") & (df.index < "2025-12-01")]
for nm, B in (("ORB", J1(O.join(M, how="inner"))), ("Kern-A", J1(KA.join(M, how="inner")))):
    d = B.d; q(f"\n{nm}: {len(B)} Trades im Jahr 1, Mittel {B.R.mean():+.3f} R")
    G = {"Nacht-Fluss in Richtung": np.sign(B.on_imb) == d, "Nacht-Preis in Richtung": np.sign(B.on_ret) == d,
         "Nacht: Fluss gegen Preis (Divergenz)": np.sign(B.on_imb) != np.sign(B.on_ret), "Vortags-RTH-Fluss in Richtung": np.sign(B.rimb_v) == d,
         "Eroeffnung 5 Min: viele Grossauftraege (> Median)": B.o5_gross > B.o5_gross.median(), "Nacht: viele Grossauftraege (> Median)": B.on_gross > B.on_gross.median(),
         "Vortag Preiseinfluss hoch (Lambda > 20T-Median)": B.lam_r > 1, "Nacht-Volumen hoch (> 20T-Median)": B.on_vol_r > 1, "Eroeffnungs-Volumen hoch": B.o5_vol_r > 1}
    for g, m in G.items():
        m = m.fillna(False).astype(bool); a, b = B.R[m], B.R[~m]
        t = (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))
        q(f"  {g:48s} ja {a.mean():+.3f} (n {len(a):3d}) | nein {b.mean():+.3f} (n {len(b):3d}) | t {t:+.2f}")
open("r882b_log.txt", "w").write("\n".join(LOG) + "\n")
