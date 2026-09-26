# Runde 170: MNQ Eroeffnungsphase (Tagesebene). Merkmale 09:30-09:45 aus TICKS (Delta-Anteil, Sweeps netto, grosse Orders netto, Tempo) und aus PREIS/VOLUMEN
# (Rendite 09:30-09:45, Spanne rel. zum 14-Tage-Schnitt, Volumen rel., Nachtluecke, Lage im Vortag) -> Rendite 09:45-10:45 und 09:45-11:59.
# Ticks: 2026 (Jan-Mai lernen, Jun-Sep pruefen). Preis/Volumen-Merkmale zusaetzlich auf 1m-Kerzen MNQ und ES 2021-2025 (ungesehen) geprueft.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
M = pd.read_pickle("nacht/r162_M.pkl")
def tag_tick(g):
    o = g[(g.mi >= 570) & (g.mi < 585)]; v = o.v.sum()
    return pd.Series({"Delta-Anteil": o.d.sum() / max(v, 1), "Sweeps netto": o.sweep.sum(), "Grosse Orders netto": o.big.sum() / max(v, 1), "Tempo": o.n.sum() / max(g[g.mi < 570].n.sum() / 15, 1)})
T = M.groupby("tag").apply(tag_tick)
def tag_preis(d, von="2000"):
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d = d.assign(dt=ny.dt.strftime("%Y-%m-%d"), mi=ny.dt.hour * 60 + ny.dt.minute)
    r = d[(d.mi >= 570) & (d.mi < 960)]; G = r.groupby("dt")
    def at(m, col): x = r[r.mi == m].groupby("dt")[col].first(); return x
    o930, c944, c1044, c1159, c1559 = at(570, "o"), at(584, "c"), at(644, "c"), at(719, "c"), at(959, "c")
    first = r[r.mi < 585].groupby("dt").agg(h=("h", "max"), l=("l", "min"), v=("v", "sum")); day = G.agg(H=("h", "max"), L=("l", "min"), C=("c", "last"))
    atr = (day.H - day.L).rolling(14).mean().shift(); vref = first.v.rolling(20).mean().shift()
    X = pd.DataFrame({"Rendite 15m": np.log(c944 / o930) * 1e4, "Spanne rel": (first.h - first.l) / atr, "Volumen rel": first.v / vref,
                      "Nachtluecke": np.log(o930 / day.C.shift()) * 1e4, "Lage im Vortag": (o930 - day.L.shift()) / (day.H - day.L).shift(),
                      "z_1045": np.log(c1044 / c944) * 1e4, "z_1159": np.log(c1159 / c944) * 1e4, "z_1559": np.log(c1559 / c944) * 1e4})
    return X[X.index >= von]
P26 = tag_preis(markt.lade("MNQ"), "2026-01-01"); D = T.join(P26, how="inner")
lern = D.index < "2026-06-01"; pd.set_option("display.width", 220)
print(f"Tage mit Ticks: {len(D)} (lernen {lern.sum()}, pruefen {(~lern).sum()})\n== Rang-Korrelation Merkmal -> Rendite ab 09:45 (Ticks 2026):")
res = []
for c in ["Delta-Anteil", "Sweeps netto", "Grosse Orders netto", "Tempo", "Rendite 15m", "Spanne rel", "Volumen rel", "Nachtluecke", "Lage im Vortag"]:
    for z in ("z_1045", "z_1159", "z_1559"):
        a = D[lern][[c, z]].dropna(); b = D[~lern][[c, z]].dropna()
        res.append((c, z, a[c].rank().corr(a[z].rank()), b[c].rank().corr(b[z].rank())))
R = pd.DataFrame(res, columns=["merkmal", "ziel", "ic_lern", "ic_pruef"]); R["gleich"] = np.sign(R.ic_lern) == np.sign(R.ic_pruef)
print(R.round(3).to_string(index=False))
print("\n== Preis/Volumen-Merkmale auf 5 Jahren (ungesehen 2021-2025), MNQ und ES: Rang-Korrelation je Jahr")
for m in ("MNQ", "ES"):
    X = tag_preis(markt.lade(m), "2021-10-01"); X = X[X.index < "2026-01-01"]
    for c in ["Rendite 15m", "Spanne rel", "Volumen rel", "Nachtluecke", "Lage im Vortag"]:
        for z in ("z_1159", "z_1559"):
            ic = X.groupby(X.index.str[:4]).apply(lambda g: g[c].rank().corr(g[z].rank()))
            print(f"  {m:3s} {c:16s} -> {z}: " + " ".join(f"{y}:{v:+.2f}" for y, v in ic.items()) + f" | gesamt {X[c].rank().corr(X[z].rank()):+.3f}")
