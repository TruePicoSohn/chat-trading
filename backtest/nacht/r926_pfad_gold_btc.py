# r926: Pfad-Effizienz fuer Gold-Nacht und BTC-Bots. Vorab r926_vorab.json. Aufruf: cd backtest/nacht && python3 r923a_gold_tickminuten.py && python3 r926_pfad_gold_btc.py
import glob, zipfile, numpy as np, pandas as pd
s19 = open("r919_breit_adaptiv.py").read(); exec(s19[:s19.index("X = pd.read_parquet")])
X = pd.read_parquet("r866_trades.parquet"); rel = lambda x: x / x.rolling(20, min_periods=15).mean().shift(1)
M = pd.read_parquet("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r923_gold_min.parquet")
gm, gc = M.m.values, M.c.values; gweg = np.r_[0, np.cumsum(np.abs(np.diff(gc)))]
def um(ts): return int(pd.Timestamp(ts).tz_localize("America/New_York").tz_convert("UTC").value // 60_000_000_000)
G = X[X.bot == "GOLD"].set_index("tag").sort_index(); er = {}
for tag in G.index:
    a, b = um(tag - pd.Timedelta(hours=4)), um(tag + pd.Timedelta(hours=8, minutes=20)); i0, i1 = np.searchsorted(gm, a), np.searchsorted(gm, b)
    if i1 - i0 < 300 or i0 >= len(gm) or gm[i0] - a > 30: continue
    w = gweg[i1 - 1] - gweg[i0]
    if w > 0: er[tag] = abs(gc[i1 - 1] - gc[i0]) / w
G = G.join(pd.Series(er, name="er"), how="inner"); G["b"] = rel(G.er) > 1; G = G[rel(G.er).notna()]
s85 = open("r885_krypto_fluss.py").read(); exec(s85[s85.index("KOST, NACHT"):s85.index("def stunden")])
Bk = lade("BTC"); m_ = Bk.index.hour * 60 + Bk.index.minute; s = Bk[(m_ >= 510) & (m_ < 660)].copy(); s["tg"] = s.index.normalize()
s["schritt"] = s.groupby("tg").c.diff().abs(); s.loc[s.groupby("tg").head(1).index, "schritt"] = (s.c - s.o).abs()
g = s.groupby("tg").agg(o=("o", "first"), c=("c", "last"), weg=("schritt", "sum"), n_=("c", "size")); g = g[(g.n_ >= 140) & (g.weg > 0)]
erB = (g.c - g.o).abs() / g.weg
E = []
p, beide, s0, s1, mm = bewerte(G, G.b, 100, 2017); E.append(dict(k="S1 GOLD x ER", p=p, beide=beide, txt=f"n {mm:3d} | Sharpe {s0:.3f}->{s1:.3f} | b/nicht {G.R[G.b].mean():+.3f}/{G.R[~G.b].mean():+.3f} (Anteil {G.b.mean():.0%})"))
for k, bot, n in (("S2 BTC_T1 x ER", "BTC_T1", 150), ("S3 BTC_T2 x ER", "BTC_T2", 80)):
    D = X[X.bot == bot].set_index("tag").sort_index().join(erB.rename("er"), how="inner"); D["b"] = rel(D.er) > 1; D = D[rel(D.er).notna()]
    p, beide, s0, s1, mm = bewerte(D, D.b, n, 2022); E.append(dict(k=k, p=p, beide=beide, txt=f"n {mm:3d} | Sharpe {s0:.3f}->{s1:.3f} | b/nicht {D.R[D.b].mean():+.3f}/{D.R[~D.b].mean():+.3f} (Anteil {D.b.mean():.0%})"))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & E.beide & (E.p < 0.05)
q(f"r926 - Pfad-Effizienz Gold/BTC | {m} Hypothesen | BH q 0,10: {E.bh.sum()} | BESTANDEN: {E.ok.sum()}")
for r in E.itertuples(): q(f"  {r.k:15s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r926_log.txt", "w").write("\n".join(LOG) + "\n")
