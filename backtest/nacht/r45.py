# Runde 45: Value-Area-Filter (Vorwoche/Vormonat/Vortag, ausserhalb in Richtung) auf ALLE Strategien und Maerkte
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from r29 import run
LV = {m: pd.read_pickle(f"nacht/r40_levels_{m}.pkl") for m in ("MGC", "MCL", "ES", "MNQ")}
D = {m: markt.lade(m).reset_index(drop=True) for m in LV}
# Kandidaten: Eroeffnungsspannen/Crabel (r29, mit Richtung) + Strategien aus Studien/Internet (r38)
teile = []
for m in LV:
    x = pd.read_pickle("nacht/r29_mgc.pkl") if m == "MGC" else run(m)
    x = x[(x.crv == 3) | (x.ses == "crabel")]
    teile.append(x.assign(name=x.ses + " " + x.crv.astype(str) + "R T>=" + x.tmin.astype(str) + " " + x.filt)[["t_ein", "t_aus", "R", "dir", "m", "name"]])
    print(m, flush=True)
B = pd.read_pickle("nacht/r38_tr.pkl"); B = B[~B.strat.str.contains("ohne Groessenfilter")]
for fn, mk in (("ohne", B.trend > -99), ("T>=3", B.trend >= 3)):
    x = B[mk]; teile.append(x.assign(name=x.strat + " [" + fn + "]")[["t_ein", "t_aus", "R", "dir", "m", "name"]])
C = pd.concat(teile).reset_index(drop=True)
out = []
for m, g in C.groupby("m"):
    d = D[m]; j = np.searchsorted(d.t.to_numpy(), g.t_ein.to_numpy(np.int64)) - 1; c = d.c.to_numpy()[j]; dr = g.dir.to_numpy()
    for blk in ("Tag", "Woche", "Monat"):
        z = LV[m][blk].to_numpy()[j]; vah, val = z[:, 1], z[:, 2]
        C.loc[g.index, f"VA {blk}"] = np.where(dr == 1, c > vah, c < val)
y = pd.to_datetime(C.t_aus, unit="s").dt.year.to_numpy(); C["neu"] = y >= 2024
for (m, nm), g in C.groupby(["m", "name"]):
    R = g.R.to_numpy(); nu = g.neu.to_numpy()
    if len(R) < 60: continue
    b_alt, b_neu = scalp.pf(R[~nu]), scalp.pf(R[nu])
    for blk in ("Tag", "Woche", "Monat"):
        mk = g[f"VA {blk}"].to_numpy().astype(bool)
        if mk.sum() < 40: continue
        out.append(dict(m=m, strategie=nm, va=blk, n_basis=len(R), n_filter=mk.sum(), basis_21_23=b_alt, basis_24_26=b_neu,
                        filter_21_23=scalp.pf(R[mk & ~nu]), filter_24_26=scalp.pf(R[mk & nu]), filter_gesamt=scalp.pf(R[mk])))
e = pd.DataFrame(out); e.to_pickle("nacht/r45.pkl")
e["hilft_beide"] = (e.filter_21_23 > e.basis_21_23) & (e.filter_24_26 > e.basis_24_26)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 60); f = lambda v: f"{v:.2f}"
print("\nAnteil, bei denen der VA-Filter in BEIDEN Zeitraeumen hilft:"); print(e.groupby(["va", "m"]).hilft_beide.mean().unstack().round(2).to_string())
g = e[e.hilft_beide & (e.filter_21_23 > 1.2) & (e.filter_24_26 > 1.2) & (e.n_filter >= 80)].sort_values("filter_gesamt", ascending=False)
print("\n== VA-Filter hilft in beiden Zeitraeumen, beide PF > 1,2, >= 80 Trades"); print(g.head(40).to_string(index=False, float_format=f))
