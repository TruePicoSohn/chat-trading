# r945: Rueckgangs-Bremse. Vorab r945_vorab.json. Aufruf: cd backtest/nacht && python3 r945_bremse.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
ER = pd.read_parquet("r924_orb_er.parquet"); wk = adaptiv_w(KA.R, KA.b, 1.25, 0.75)
Y = (T.y + (Ro * adaptiv_w(ER.R, ER.ER, 1.25, 0.5).reindex(Ro.index).fillna(1.0) * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)).rename("y")
mult_alt = mult
def mult(v, ph, cum, S, PUF):
    if v.startswith("B"): return 0.5 if cum <= -int(v[1:]) / 100.0 * S else 1.0
    return mult_alt(v, ph, cum, S, PUF)
R = {}
for v in ("C0", "B4", "B5", "B6", "B7"):
    r = [f"{v}:"]
    for von, bis, zn in (("2021-01-01", "2023-12-31", "21-23"), ("2024-01-01", "2026-12-31", "24-26"), ("2021-01-01", "2026-12-31", "21-26")):
        E = lauf(von, bis, v, n=1500); R[(v, zn)] = E; r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
a0 = R[("C0", "21-23")].summe.median(); kand = [v for v in ("B4", "B5", "B6", "B7") if R[(v, "21-23")].summe.median() >= 0.95 * a0]
if kand:
    sel = min(kand, key=lambda v: (R[(v, "21-23")].verl > 0).mean()); a, b = R[("C0", "24-26")], R[(sel, "24-26")]
    ok = (a.verl > 0).mean() - (b.verl > 0).mean() >= 0.02 and b.summe.median() >= 0.95 * a.summe.median()
    q(f"  Lern-Auswahl {sel}: Pruefen Verlust {(b.verl > 0).mean():.0%} vs {(a.verl > 0).mean():.0%}, Auszahlung {b.summe.median() / 48:,.0f} vs {a.summe.median() / 48:,.0f} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
else: q("  keine Variante mit >= 95 % Auszahlung im Lernen -> nicht bestanden")
open("r945_log.txt", "w").write("\n".join(LOG) + "\n")
