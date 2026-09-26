# Runde 150b: dieselben eigenen Hypothesen (r150) auf MGC (Gold) und BTC (Binance 1m, Kosten wie MBT). Jeder Markt fuer sich bewertet.
# Auswahl nur nach A (bis 2023), dann B (2024-25), C (2026). H7 entfaellt (NQ/ES-spezifisch).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, r150
r150.SP.update({"MGC": (0.1, 10.0, 2.48), "BTC": (5.0, 0.1, 4.0)})
pd.set_option("display.width", 250); F = lambda v: f"{v:.2f}"; E = []
for m in ("MGC", "BTC"):
    d = r150.tagesdaten(m); X = r150.signale(d); E.append(r150.bewerten(d, X, m))
E = pd.concat(E); E.to_pickle("nacht/r150b.pkl"); e = E[~E.zufall]
for m in ("MGC", "BTC"):
    print(f"\n===== {m}: AUSWAHL NUR NACH A (beste Variante je Hypothese, n_A>=40) -> B -> C")
    for hy, g in e[(e.markt == m) & (e.n_A >= 40)].groupby("hyp"):
        w = g.sort_values("pf_A", ascending=False).iloc[0]
        print(f"{hy:26s} {w['var']:40s} A {w.pf_A:.2f} ({w.n_A}) -> B {w.pf_B:.2f} ({w.n_B}) -> C {w.pf_C:.2f} ({w.n_C}, {w.usd_C:+,.0f} $)")
    for zuf in (False, True):
        x = E[(E.markt == m) & (E.zufall == zuf) & (E.n_A >= 40) & (E.n_B >= 25) & (E.pf_A > 1.15) & (E.pf_B > 1.15)]
        print(f"  Ueberlebende A>1,15 und B>1,15 - {'Muenzwurf' if zuf else 'echt'}: {len(x)} von {len(E[(E.markt == m) & (E.zufall == zuf)])}")
        if not zuf and len(x): print(x[["hyp", "var", "n_A", "pf_A", "n_B", "pf_B", "n_C", "pf_C", "usd_C"]].to_string(index=False, float_format=F))
