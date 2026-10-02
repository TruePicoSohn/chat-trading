# Runde 297b: Zarattini Noise Area auf MNQ - Robustheit (Band-Faktor 0,8/1,0/1,2/1,5, Rueckblick 10/14/20, Pruefung 30/60 Min), Muenze, Korrelation + Kombination mit Sitzungsplan.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, itertools
tick, pv = markt.SPEC["MNQ"]; kost = 2.48 + 2 * tick * pv; r0, r1 = 570, 960
d = markt.lade("MNQ").reset_index(drop=True); ts = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ts.dt.strftime("%Y-%m-%d"); d["nm"] = ts.dt.hour * 60 + ts.dt.minute
R = d[(d.nm >= r0) & (d.nm < r1)]; G = {dt: g.set_index("nm") for dt, g in R.groupby("dt")}
tage = [t for t in sorted(G) if len(G[t]) > 0.8 * (r1 - r0)]; op = {t: G[t].o.iloc[0] for t in tage}; cl = {t: G[t].c.iloc[-1] for t in tage}
mins = np.arange(r0, r1); M = np.full((len(tage), len(mins)), np.nan)
for i, t in enumerate(tage): M[i] = (G[t].c.reindex(mins) / op[t] - 1).abs().to_numpy()
VW = {t: (((G[t].h + G[t].l + G[t].c) / 3 * G[t].v).cumsum() / G[t].v.cumsum().replace(0, np.nan)) for t in tage}
per = lambda dt: 0 if dt < "2024" else (1 if dt < "2026" else 2); pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rng = np.random.default_rng(3)
def lauf(fak, lb, schritt, modus="mit"):
    sig = pd.DataFrame(M).rolling(lb, min_periods=int(lb * 0.7)).mean().shift(1).to_numpy() * fak; out = {}
    for i in range(lb + 1, len(tage)):
        t = tage[i]; g = G[t]; o = op[t]; pc = cl[tage[i - 1]]; ob, ub = max(o, pc), min(o, pc); vw = VW[t]; pos = 0; ein = 0.0; usd = 0.0
        fl = 1 if modus == "mit" else rng.choice([-1, 1])
        for m in range(r0 + schritt, r1, schritt):
            if m - 1 not in g.index: continue
            c = g.c[m - 1]; s_ = sig[i, m - 1 - r0]
            if s_ != s_: continue
            UB, LB, w = ob * (1 + s_), ub * (1 - s_), vw[m - 1]
            if pos == 1 and c < max(UB, w): usd += fl * (c - ein) * pv - kost; pos = 0
            if pos == -1 and c > min(LB, w): usd += fl * (ein - c) * pv - kost; pos = 0
            if pos == 0 and c > UB: pos, ein = 1, c + tick
            elif pos == 0 and c < LB: pos, ein = -1, c - tick
        if pos != 0: usd += fl * pos * (g.c.iloc[-1] - ein) * pv - kost
        if usd != 0: out[t] = usd
    return pd.Series(out)
rows = []; BEST = None
for fak, lb, sch in itertools.product((0.8, 1.0, 1.2, 1.5), (10, 14, 20), (30, 60)):
    for mod in ("mit", "Muenze"):
        s = lauf(fak, lb, sch, mod); p = s.index.map(per).to_numpy(); v = s.to_numpy()
        z = dict(Faktor=fak, Rueckblick=lb, Pruefung=sch, Modus=mod, N=len(s), **{f"PF_{l}": round(pf(v[p == k]), 2) for k, l in enumerate("LPT")}, Summe=round(v.sum()))
        rows.append(z)
        if mod == "mit" and fak == 1.0 and lb == 14 and sch == 30: BEST = s
X = pd.DataFrame(rows); X["besteht"] = (X.PF_L > 1) & (X.PF_P > 1) & (X.PF_T > 1); pd.set_option("display.width", 200)
print(X.groupby("Modus").agg(Var=("N", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median"), Summe=("Summe", "median")).round(2).to_string())
print(X[X.Modus == "mit"].sort_values(["Faktor", "Rueckblick", "Pruefung"]).to_string(index=False))
for mod in ("mit", "Muenze"):
    y = X[X.Modus == mod].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); print(f"Auswahl-Test {mod}: Top-6 -> PF 2026 Median {y.sort_values('s', ascending=False).head(6).PF_T.median():.2f}")
# Korrelation + Kombination mit Sitzungsplan (r240, Standard-Kontrakte)
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
p0, t0_, _ = baue(dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1), True)
PL = pd.Series(p0, index=TAGE); Z = BEST.reindex(PL.index).fillna(0)
print(f"\nKorrelation Tages-PnL Noise Area (1 Mikro) vs. Sitzungsplan: {np.corrcoef(PL, Z)[0, 1]:.2f}")
for nm, s in (("Plan", PL), ("Noise Area", Z), ("Plan + Noise Area", PL + Z)):
    eq = s.cumsum(); print(f"  {nm:18s} Summe {s.sum():+9,.0f} $ | PF {pf(s[s != 0].to_numpy()):.2f} | max. Rueckgang {(eq - eq.cummax()).min():8,.0f} $ | Sharpe/Jahr {s.mean() / s.std() * np.sqrt(252):.2f}")
