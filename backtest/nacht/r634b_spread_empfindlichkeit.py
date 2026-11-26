# r634b: nur Information - dieselben Hypothesen (r634, Regeln unveraendert) mit halbem Spread und ohne Spread (= Brutto-Kante), weil der HistData-Spread
# (Median 0,35-0,60 $) vermutlich breiter ist als ein Rohspread-Konto. Bid/Ask werden um die Mitte zusammengeschoben: Bid = Mitte - f x Spread/2, Ask = Mitte + f x Spread/2.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r634_gold_hypothesen.py").read().rsplit('if __name__ == "__main__":', 1)[0]
for f in (0.5, 0.0):
    g = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
    for b_, a_ in (("BO", "AO"), ("BH", "AH"), ("BL", "AL"), ("BC", "AC")):
        m = (g[b_] + g[a_]) / 2; s = g[a_] - g[b_]; g[b_][:] = m - f * s / 2; g[a_][:] = m + f * s / 2
    z = []
    for nm, X in (("H1 Asien-Fehlausbruch ausfaden", g["h1"](0.10, 30)), ("H1b Vortages-Fehlausbruch ausfaden", g["h1"](0.05, 30, tageslevel=True)),
                  ("H1k Asien-Ausbruch mitgehen", g["h1"](0.10, 30, modus="mit")), ("H3 London->NY Fortsetzung", g["h3"](0.25)), ("H4 COMEX-Momentum", g["h4"](g["hh"](9))),
                  ("H5 Asien-Drift long", g["h5"]())):
        E, T = g["kennz"](X, 2021, 2023), g["kennz"](X, 2024, 2026)
        z.append(dict(Hypothese=nm, Spread=f"{f:.0%}", E_PF=E["PF"], T_PF=T["PF"], E_usd=E["usd"], T_usd=T["usd"], Jahre_plus=sum(g["kennz"](X, j, j)["usd"] > 0 for j in range(2021, 2027))))
    print(pd.DataFrame(z).to_string(index=False), flush=True)
