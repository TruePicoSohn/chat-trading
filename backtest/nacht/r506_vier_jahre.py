# Runde 506b: Gold auf 4 Jahren echter Ticks (HistData 2023-2025 Bid/Ask-Mitte + Binance-Perp Dez 2025 - Nov 2026), alle ~2.000 Varianten (ICT/Indikatoren/MSNR, 1/2/3R).
# (1) Varianten mit PF > 1 in JEDEM Jahr (mind. 15 Trades/Jahr) - gegen Zufall (Vorzeichen der Jahres-Ergebnisse permutiert).
# (2) Auswahl NUR nach 2023-2024 (Lernen) -> Pruefen 2025, Test 2026. Varianten (beste K, eine je Familie) und Familien (parametergemittelt).
# (3) Rollierender Walk-Forward ueber alle 4 Jahre (monatliche Neuwahl, Fenster 6/12 Monate, K=5/10/20) gegen Zufallsauswahl.
import numpy as np, pandas as pd
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
T = pd.concat([pd.read_parquet(f"daten/hf/r493_trades_{a}.parquet").assign(quelle=a) for a in ("XAUH23", "XAUH24", "XAUH25", "XAU")], ignore_index=True)
T["zeit"] = pd.to_datetime(T.t, unit="s"); T["jahr"] = np.where(T.quelle == "XAU", 2026, T.zeit.dt.year); T["monat"] = T.zeit.dt.to_period("M")
T = T[~((T.quelle == "XAUH25") & (T.zeit >= "2025-12-01"))]
print(f"{T['var'].nunique()} Varianten, {len(T):,} Trades, {T.zeit.min():%Y-%m} .. {T.zeit.max():%Y-%m}", flush=True)
J = T.groupby(["var", "jahr"]).R.agg(n="size", s="sum", g=lambda r: r[r > 0].sum(), v=lambda r: -r[r < 0].sum()).reset_index(); J["pf"] = J.g / J.v
P = J.pivot(index="var", columns="jahr", values="pf"); N = J.pivot(index="var", columns="jahr", values="n"); Sm = J.pivot(index="var", columns="jahr", values="s")
gen = (N >= 15).all(axis=1); P, N, Sm = P[gen], N[gen], Sm[gen]
alle4 = (P > 1).all(axis=1); print(f"\n(1) {gen.sum()} Varianten mit >= 15 Trades in jedem Jahr; PF > 1 in ALLEN 4 Jahren: {alle4.sum()} ({alle4.mean():.1%})")
rng = np.random.default_rng(506); X = np.log(P.clip(lower=1e-3).to_numpy()); zuf = []
for _ in range(200): zuf.append(((X * rng.choice([-1, 1], X.shape)) > 0).all(axis=1).sum())
print(f"    Zufall (Vorzeichen je Variante/Jahr gemischt): Median {np.median(zuf):.0f}, 95 % {np.quantile(zuf, 0.95):.0f}")
print("    Anteil Varianten PF>1 je Jahr: " + " | ".join(f"{j}: {(P[j] > 1).mean():.0%} (Median {P[j].median():.2f})" for j in P.columns))
fam = T.drop_duplicates("var").set_index("var").fam
if alle4.sum():
    top = P[alle4].assign(fam=fam.reindex(P[alle4].index)); top["min_pf"] = P[alle4].min(axis=1)
    print(top.sort_values("min_pf", ascending=False).head(25).to_string(float_format=lambda v: f"{v:.2f}"))
# (2) Auswahl nur nach 2023-2024
L = T[T.jahr <= 2024]; V = T[T.jahr == 2025]; Te = T[T.jahr == 2026]
Lv = L.groupby("var").R.agg(n="size", g=lambda r: r[r > 0].sum(), v=lambda r: -r[r < 0].sum(), m="mean"); Lv["pf"] = Lv.g / Lv.v; Lv = Lv[Lv.n >= 40]; Lv["fam"] = fam.reindex(Lv.index)
print("\n(2) Auswahl nur nach 2023-2024 (Varianten, eine je Familie):")
for K in (5, 10, 20, 50):
    w = Lv.sort_values("pf", ascending=False).drop_duplicates("fam").head(K).index
    v, te = V[V["var"].isin(w)].R.to_numpy(), Te[Te["var"].isin(w)].R.to_numpy()
    print(f"    K={K:2d}: Lern-PF Median {Lv.loc[w].pf.median():.2f} -> 2025 PF {pf(v):.2f} ({v.sum():+.1f} R, {len(v)} Tr.) | 2026 PF {pf(te):.2f} ({te.sum():+.1f} R, {len(te)} Tr.)")
Lf = L.assign(fam=L.fam).groupby("fam").R.agg(n="size", m="mean"); Lf = Lf[Lf.n >= 200].sort_values("m", ascending=False)
print("  Familien (alle Parameter gemittelt), Top 12 nach R/Trade 2023-24:")
for f in Lf.head(12).index:
    a, b = V[V.fam == f].R.to_numpy(), Te[Te.fam == f].R.to_numpy()
    print(f"    {f:32s} Lern {Lf.loc[f, 'm']:+.3f} R/Tr (PF {pf(L[L.fam == f].R.to_numpy()):.2f}) -> 2025 {a.mean():+.3f} (PF {pf(a):.2f}) | 2026 {b.mean():+.3f} (PF {pf(b):.2f})")
# (3) Rollierender Walk-Forward
M = T.groupby(["var", "monat"]).R.agg(s="sum", n="size", g=lambda r: r[r > 0].sum(), v=lambda r: -r[r < 0].sum())
monate = sorted(T.monat.unique()); print(f"\n(3) Walk-Forward monatlich ({len(monate)} Monate):")
for fen in (6, 12):
    for K in (5, 10, 20):
        oos = []; zs = np.zeros(200)
        for i, m in enumerate(monate):
            if i < fen: continue
            S = M[M.index.get_level_values(1).isin(monate[i - fen:i])].groupby(level=0).sum(); S = S[S.n >= 15]; S["pf"] = S.g / S.v.replace(0, np.nan)
            S["fam"] = fam.reindex(S.index).to_numpy(); wahl = S.sort_values("pf", ascending=False).drop_duplicates("fam").head(K).index
            Tm = T[T.monat == m]; oos.append(Tm[Tm["var"].isin(wahl)]); ids = S.index.to_numpy(); sm = Tm.groupby("var").R.sum()
            for z in range(200): zs[z] += sm.reindex(rng.choice(ids, min(K, len(ids)), replace=False)).fillna(0).sum()
        O = pd.concat(oos); jahre = " ".join(f"{j}:{pf(g.R.to_numpy()):.2f}" for j, g in O.groupby("jahr"))
        print(f"    Fenster {fen:2d} M, K={K:2d}: {len(O):,} Tr., PF {pf(O.R.to_numpy()):.2f}, {O.R.sum():+.0f} R | Zufall Median {np.median(zs):+.0f} R, p = {(np.sum(zs >= O.R.sum()) + 1) / 201:.3f} | Jahre {jahre}", flush=True)
