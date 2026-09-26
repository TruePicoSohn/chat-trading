# Runde 115b: Auswertung der Zwei-Epochen-Mischung (r115). "Stabil in Epoche" = n >= 60, PF >= 1,3, beide Haelften >= 1,1.
# Kreuzprobe: Auswahl in Epoche A -> Median-PF in Epoche B (und umgekehrt), echt gegen Muenzwurf; Familien-Auswertung.
import pandas as pd, numpy as np, glob
K = ["einstieg", "filter", "ausstieg"]; pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 60); F = lambda v: f"{v:.2f}"
stabil = lambda x, s: (x[f"n_{s}"] >= 60) & (x[f"pf_{s}"] >= 1.3) & (x[f"pf_h1_{s}"] >= 1.1) & (x[f"pf_h2_{s}"] >= 1.1)
ALLE = []
for m in ("MGC", "MNQ", "ES", "MCL"):
    for z in ("", "_zufall"):
        try: a = pd.read_pickle(f"nacht/r115_{m}_alt{z}.pkl"); n = pd.read_pickle(f"nacht/r115_{m}_neu{z}.pkl")
        except FileNotFoundError: continue
        X = pd.merge(a[K + ["n", "pf", "pf_h1", "pf_h2"]], n[K + ["n", "pf", "pf_h1", "pf_h2"]], on=K, suffixes=("_alt", "_neu"))
        X["m"] = m; X["zufall"] = bool(z); ALLE.append(X)
        sa = X[stabil(X, "alt")]; sn = X[stabil(X, "neu")]; beide = X[stabil(X, "alt") & stabil(X, "neu")]
        print(f"{m:3s} {'MUENZWURF' if z else 'echt     '} | Kombis {len(X):6d} | stabil 2016-21: {len(sa):5d} -> 2021-26 Median-PF {sa.pf_neu.median():.2f} ({(sa.pf_neu > 1).mean():.0%} > 1)"
              f" | stabil 2021-26: {len(sn):5d} -> 2016-21 {sn.pf_alt.median():.2f} ({(sn.pf_alt > 1).mean():.0%} > 1) | in BEIDEN stabil: {len(beide)}")
E = pd.concat(ALLE); E["familie"] = E.einstieg.str.replace(r" \d+m$| 4h$", "", regex=True).str.replace(r"ORB-Raster \d\d:\d\d \d+m", "ORB-Raster", regex=True)
e = E[~E.zufall]; beide = e[stabil(e, "alt") & stabil(e, "neu")]
print(f"\n== In BEIDEN Epochen stabil (echt): {len(beide)} | Muenzwurf: {int((stabil(E[E.zufall], 'alt') & stabil(E[E.zufall], 'neu')).sum())}")
print(beide.sort_values("pf_alt", ascending=False).head(40)[["m"] + K + ["n_alt", "pf_alt", "n_neu", "pf_neu"]].to_string(index=False, float_format=F))
print("\n== Familien (echt, ohne Filter-Auswahl): Median-PF je Epoche und Anteil Kombis mit PF > 1 in BEIDEN Epochen, gegen Muenzwurf")
fam = E.groupby(["m", "familie", "zufall"]).apply(lambda g: pd.Series({"kombis": len(g), "pf_alt": g.pf_alt.median(), "pf_neu": g.pf_neu.median(), "beide_ueber_1": ((g.pf_alt > 1) & (g.pf_neu > 1)).mean()})).reset_index()
fe = fam[~fam.zufall].merge(fam[fam.zufall][["m", "familie", "beide_ueber_1"]], on=["m", "familie"], suffixes=("", "_zufall"))
fe["vorsprung"] = fe.beide_ueber_1 - fe.beide_ueber_1_zufall
print(fe.sort_values("vorsprung", ascending=False).head(30).to_string(index=False, float_format=F))
E.to_pickle("nacht/r115_alle.pkl"); fe.to_pickle("nacht/r115_familien.pkl")
