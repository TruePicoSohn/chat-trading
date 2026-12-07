# r945b (Diagnose/Nachbarn zu r945): Schwelle 2/3/4/5 % x Faktor 0,33/0,5/0,67, plus Wirkung auf die erste Auszahlung und Jahr 1. Aufruf: cd backtest/nacht && python3 r945b_bremse_nachbarn.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
def mult(v, ph, cum, S, PUF):
    if v.startswith("X"): th, fk = v[1:].split("_"); return float(fk) if cum <= -float(th) / 100.0 * S else 1.0
    return mult_alt(v, ph, cum, S, PUF)
for v in ["C0"] + [f"X{th}_{fk}" for th in (2, 3, 4, 5) for fk in (0.33, 0.5, 0.67)]:
    r = [f"{v:8s}:"]
    for von, bis, zn in (("2021-01-01", "2023-12-31", "21-23"), ("2024-01-01", "2026-12-31", "24-26"), ("2021-01-01", "2026-12-31", "21-26")):
        E = lauf(von, bis, v, n=1500); r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}" + (f", J1 {E.j1.median():,.0f}, 1. Ausz. Monat {E.erste.median():.0f}" if zn == "21-26" else ""))
    q(" | ".join(r))
open("r945b_log.txt", "w").write("\n".join(LOG) + "\n")
