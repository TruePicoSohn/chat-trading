# r923: Gold-Nacht x EFF/Tick-Volumen. Vorab r923_vorab.json. Aufruf: cd backtest/nacht && python3 r923a_gold_tickminuten.py && python3 r923_gold_eff.py
import numpy as np, pandas as pd
s19 = open("r919_breit_adaptiv.py").read(); exec(s19[:s19.index("X = pd.read_parquet")])
M = pd.read_parquet("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r923_gold_min.parquet")
m, n_, c = M.m.values, M.n.values.astype(float), M.c.values; cs = np.r_[0, np.cumsum(n_)]
X = pd.read_parquet("r866_trades.parquet"); G = X[X.bot == "GOLD"].set_index("tag").sort_index()
def um(ts): return int(pd.Timestamp(ts).tz_localize("America/New_York").tz_convert("UTC").value // 60_000_000_000)
Z = {}
for tag in G.index:
    a, b = um(tag - pd.Timedelta(hours=4)), um(tag + pd.Timedelta(hours=8, minutes=20))
    i0, i1 = np.searchsorted(m, a), np.searchsorted(m, b)                      # [a, b)
    if i1 - i0 < 300 or i0 >= len(m) or m[i0] - a > 30: continue
    mv = c[i1 - 1] - (c[i0 - 1] if i0 > 0 and a - m[i0 - 1] < 30 else c[i0]); Z[tag] = (mv, cs[i1] - cs[i0])
F = pd.DataFrame(Z, index=["mv", "n"]).T; F["eff"] = F.mv.abs() / F.n
rel = lambda x: x / x.rolling(20, min_periods=15).mean().shift(1)
G = G.join(F, how="inner"); G["EFF"] = rel(G.eff) > 1; G["RV"] = rel(G.n) > 1; G = G[rel(G.eff).notna()]
q(f"r923 - Gold-Nacht {len(G)} Trades | Richtung aus Ticks == Bot-Richtung: {(np.sign(G.mv) == G.d).mean():.0%} | EFF-Anteil {G.EFF.mean():.0%}")
q("  Hinweis: 20-Tage-Bezug ueber Gold-Signaltage (nicht alle Tage) - vorab nicht festgelegt, Abweichung offen genannt")
E = []
for k, f in (("G1 GOLD x EFF_G", "EFF"), ("G2 GOLD x RV_G", "RV")):
    p, beide, s0, s1, mm = bewerte(G, G[f], 100, 2017)
    E.append(dict(k=k, f=f, p=p, beide=beide, txt=f"n {mm:3d} | Sharpe {s0:.3f}->{s1:.3f} | b/nicht {G.R[G[f]].mean():+.3f}/{G.R[~G[f]].mean():+.3f} (Anteil {G[f].mean():.0%})"))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); mm = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(mm) + 1) / mm; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & E.beide & (E.p < 0.05)
q(f"  {mm} Hypothesen | BH q 0,10: {E.bh.sum()} | BESTANDEN: {E.ok.sum()}")
for r in E.itertuples():
    q(f"  {r.k:16s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
    if r.ok: q("    Nachbarn: " + " | ".join(f"n {nn}: p {bewerte(G, G[r.f], nn, 2017)[0]:.4f} beide {bewerte(G, G[r.f], nn, 2017)[1]}" for nn in (60, 150)))
open("r923_log.txt", "w").write("\n".join(LOG) + "\n")
