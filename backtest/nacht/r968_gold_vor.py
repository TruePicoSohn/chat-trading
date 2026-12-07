# r968: Gold-Nacht x Bewegung kurz vor dem Einstieg. Vorab r968_vorab.json. Aufruf: cd backtest/nacht && python3 r968_gold_vor.py
import glob, numpy as np, pandas as pd
s19 = open("r919_breit_adaptiv.py").read(); exec(s19[:s19.index("X = pd.read_parquet")])
d = pd.concat([pd.read_parquet(f, columns=["t", "o", "c"]) for f in sorted(glob.glob("/home/user/btc/histdata/XAUUSD_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(d.t.values, unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None); d.index = ny; mi = ny.hour * 60 + ny.minute; tg = ny.normalize()
pick = lambda m, col: d[col][mi == m].groupby(tg[mi == m]).first()
o800, o720, c819 = pick(480, "o"), pick(440, "o"), pick(499, "c")
X = pd.read_parquet("r866_trades.parquet"); G = X[X.bot == "GOLD"].set_index("tag").sort_index(); E = []
for k, ref in (("V1 08:00-08:19", o800), ("V2 07:20-08:19", o720)):
    s = np.sign(c819 - ref); D = G[s.reindex(G.index).notna()]; b = s.reindex(D.index) == D.d
    p, beide, s0, s1, mm = bewerte(D, b, 100, 2017); E.append(dict(k=k, p=p, beide=beide, txt=f"n {mm:3d} | Sharpe {s0:.3f}->{s1:.3f} | b/nicht {D.R[b].mean():+.3f}/{D.R[~b].mean():+.3f} (Anteil {b.mean():.0%})"))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & E.beide & (E.p < 0.05)
q(f"r968 - Gold-Nacht x Bewegung vor dem Einstieg | BESTANDEN: {E.ok.sum()}")
for r in E.itertuples(): q(f"  {r.k:15s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r968_log.txt", "w").write("\n".join(LOG) + "\n")
