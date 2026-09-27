# Runde 263: Auswertung der Bibliothek (r147-Protokoll: 340 Einstiege x Filter x Fenster x 5 Ausstiege, echte Richtung vs. Muenzwurf) je Markt.
import sys, os, numpy as np, pandas as pd
for m in sys.argv[1:]:
    f = f"nacht/r147_{m}_erg.pkl"
    if not os.path.exists(f): print(m, "fehlt noch"); continue
    E = pd.read_pickle(f); E["ok"] = (E.n_A >= 30) & (E.n_B >= 20) & (E.n_C >= 10) & (E.pf_A > 1) & (E.pf_B > 1) & (E.pf_C > 1)
    E["rob"] = E.ok & (E.pf_A > 1.1) & (E.pf_B > 1.1); E["fam"] = E.einstieg.str.replace(r"\s\d+m$", "", regex=True).str.split(" ").str[:2].str.join(" ")
    g = E.groupby("zufall").agg(n=("ok", "size"), ok=("ok", "mean"), rob=("rob", "sum"))
    print(f"\n##### {m}: echte Richtung bestanden {g.loc[False, 'ok']:.1%} (robust {int(g.loc[False, 'rob'])}) | Muenzwurf {g.loc[True, 'ok']:.1%} (robust {int(g.loc[True, 'rob'])}) | Kombis je Modus {int(g.loc[False, 'n'])}")
    F = E.pivot_table(index="fam", columns="zufall", values="ok", aggfunc="mean"); F.columns = ["echt", "Muenze"]; F["Vorsprung"] = F.echt - F.Muenze
    print("  Familien mit Vorsprung:", ", ".join(f"{i} {r.echt:.2f}/{r.Muenze:.2f}" for i, r in F.sort_values("Vorsprung", ascending=False).head(8).iterrows()))
    X = E[~E.zufall & E.rob].sort_values("pf_B", ascending=False)
    print("  Beste robuste:"); print(X.head(8)[["einstieg", "fenster", "filter", "exit", "n_A", "pf_A", "pf_B", "pf_C", "n_C"]].round(2).to_string(index=False))
