# Auswertung r147: echt vs. Muenzwurf, Auswahl nur mit A+B, Endpruefung auf C (2026).
import sys, numpy as np, pandas as pd
MK = sys.argv[1]; E = pd.read_pickle(f"nacht/r147_{MK}_erg.pkl"); pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 42)
E = E[(E.n_A >= 60) & (E.n_B >= 40) & (E.n_C >= 15)].copy(); E["min_AB"] = E[["pf_A", "pf_B"]].min(axis=1)
E["tf"] = E.einstieg.str.extract(r" (\d+)m$")[0].fillna("-"); E["familie"] = E.einstieg.str.replace(r" \d+m$", "", regex=True).str.replace(r"ORB-Raster \d\d:00", "ORB-Raster", regex=True)
F = lambda v: f"{v:.2f}"; k = ["einstieg", "fenster", "filter", "exit", "n_A", "pf_A", "n_B", "pf_B", "n_C", "pf_C", "usd_C"]
print(f"== {MK}: Kombis mit genug Trades: echt {(~E.zufall).sum()}, Muenzwurf {E.zufall.sum()}")
for zuf, g in E.groupby("zufall"):
    s = "MUENZWURF" if zuf else "ECHT     "; print(f"{s}: PF>1 in A und B: {((g.pf_A > 1) & (g.pf_B > 1)).mean():.1%}")
    for gr in (1.2, 1.3, 1.5):
        x = g[(g.pf_A >= gr) & (g.pf_B >= gr)]
        if len(x): print(f"   A und B >= {gr}: {len(x):5d} Kombis -> 2026 (ungesehen): Median PF {x.pf_C.median():.2f}, {(x.pf_C > 1).mean():.0%} im Plus, Summe {x.usd_C.sum():+,.0f} $")
e = E[~E.zufall]
print("\n== Top 30 stabil (schlechterer PF aus A/B) und ihr 2026:"); print(e.sort_values("min_AB", ascending=False).head(30)[k].to_string(index=False, float_format=F))
print("\n== Top 30 mit mind. 150 Trades in A (haeufige Strategien):"); print(e[e.n_A >= 150].sort_values("min_AB", ascending=False).head(30)[k].to_string(index=False, float_format=F))
w = lambda g: ((g.pf_A > 1.1) & (g.pf_B > 1.1)).mean()
fam = E.groupby(["familie", "zufall"]).apply(w).unstack(); fam.columns = ["echt", "muenz"]; fam["vorsprung"] = fam.echt - fam.muenz
fam["pf_C_median(A,B>1,1)"] = e[(e.pf_A > 1.1) & (e.pf_B > 1.1)].groupby("familie").pf_C.median()
fam["n"] = e.groupby("familie").size()
print("\n== Familien: Anteil Kombis mit PF>1,1 in A und B (echt vs. Muenzwurf) + deren Median-PF 2026:")
print(fam[fam.n >= 50].sort_values("vorsprung", ascending=False).head(30).round(2).to_string())
print("\n== Welche Filter helfen? (Median PF A/B/C ueber alle Einstiege, echt)")
print(e.groupby("filter")[["pf_A", "pf_B", "pf_C"]].median().sort_values("pf_B", ascending=False).round(3).to_string())
print("\n== Einstiegs-Zeitebene: Anteil PF>1,1 in A und B (echt / Muenzwurf)")
tf = E.groupby(["tf", "zufall"]).apply(w).unstack(); tf.columns = ["echt", "muenz"]; print(tf.round(3).to_string())
print("\n== Ausstiege (Median PF, echt):"); print(e.groupby("exit")[["pf_A", "pf_B", "pf_C"]].median().round(3).to_string())
print("\n== Fenster (Median PF, echt):"); print(e.groupby("fenster")[["pf_A", "pf_B", "pf_C"]].median().round(3).to_string())
