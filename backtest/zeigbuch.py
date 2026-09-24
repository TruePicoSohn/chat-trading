import pandas as pd, numpy as np, sys
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
e = pd.read_pickle(sys.argv[1])
# 1) Familien-Ueberblick
print(e.groupby(["fam", "markt"]).pf_oos.median().unstack().round(2))
# 2) Ehrliche Auswahl: pro Familie die Variante (par, tf, richtung) mit bestem MEDIAN-IS-PF ueber alle 4 Maerkte,
#    dann deren OOS-Werte je Markt
g = e.groupby(["fam", "par", "tf", "richtung"])
sel = g.pf_is.median().reset_index().sort_values("pf_is", ascending=False).groupby("fam").head(1)
print("\nAuswahl nur nach 2021-2023 (Median ueber Maerkte), dann 2024-2026:")
for r in sel.itertuples():
    z = e[(e.fam == r.fam) & (e.par == r.par) & (e.tf == r.tf) & (e.richtung == r.richtung)].set_index("markt")
    print(f"{r.fam:26s} {r.par:34s} {r.tf:>3}m {r.richtung:7s} IS-Median {r.pf_is:.2f} | OOS " +
          " ".join(f"{m} {z.loc[m, 'pf_oos']:.2f}({z.loc[m, 'n']/60:.0f}/Mon)" for m in z.index))
# 3) Einzelmaerkte: Varianten mit IS > 1.15 UND OOS > 1.15 im selben Markt
ok = e[(e.pf_is > 1.15) & (e.pf_oos > 1.15)]
print(f"\nVarianten mit IS und OOS > 1.15 im selben Markt: {len(ok)} von {len(e)}")
print(ok.sort_values("pf_oos", ascending=False).head(25).round(2).to_string(index=False))
