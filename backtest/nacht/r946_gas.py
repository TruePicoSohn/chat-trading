# r946: Bremse + Gas. Vorab r946_vorab.json. Aufruf: cd backtest/nacht && python3 r946_gas.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
GAS = {"G0": (1.0, False), "G1": (1.25, False), "G2": (1.5, False), "G3": (1.25, True), "G4": (1.5, True)}
def mult(v, ph, cum, S, PUF):
    if v in GAS:
        if cum <= -0.04 * S: return 0.5
        fk, nur3 = GAS[v]
        if ph == 3 and cum >= PUF + 0.02 * S: return fk
        if ph < 3 and not nur3 and cum >= 0.03 * S: return fk
        return 1.0
    return mult_alt(v, ph, cum, S, PUF)
R = {}
for v in ["C0"] + list(GAS):
    r = [f"{v}:"]
    for von, bis, zn in (("2021-01-01", "2023-12-31", "21-23"), ("2024-01-01", "2026-12-31", "24-26"), ("2021-01-01", "2026-12-31", "21-26")):
        E = lauf(von, bis, v, n=1500); R[(v, zn)] = E; r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
v0 = (R[("C0", "21-23")].verl > 0).mean(); kand = [v for v in GAS if (R[(v, "21-23")].verl > 0).mean() <= v0]
sel = max(kand, key=lambda v: R[(v, "21-23")].summe.median()); a, b = R[("C0", "24-26")], R[(sel, "24-26")]
ok = b.summe.median() > a.summe.median() and (b.verl > 0).mean() <= (a.verl > 0).mean()
q(f"  Lern-Auswahl {sel}: Pruefen {b.summe.median() / 48:,.0f} vs {a.summe.median() / 48:,.0f} $/Mon, Verlust {(b.verl > 0).mean():.0%} vs {(a.verl > 0).mean():.0%} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r946_log.txt", "w").write("\n".join(LOG) + "\n")
