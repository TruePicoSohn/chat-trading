# r948: Bremse in echter Reihenfolge (rollende 24-Monats-Starts ab 2021). Vorab r948_vorab.json. Aufruf: cd backtest/nacht && python3 r948_rollend.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
def mult(v, ph, cum, S, PUF):
    if v.startswith("X"): th, fk = v[1:].split("_"); return float(fk) if cum <= -float(th) / 100.0 * S else 1.0
    return mult_alt(v, ph, cum, S, PUF)
x = Y[dt >= "2021-01-01"]; c = C[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique()
for v in ("C0", "X4_0.5", "X3_0.5", "X4_0.33"):
    E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]])
        az, geb, verl = konto(x[sel].values, c[sel].values, mo, v); a = np.array([b for _, b in az])
        E.append(dict(start=str(ms[k]), summe=a.sum(), verl=verl))
    E = pd.DataFrame(E)
    q(f"r948 {v:8s}: {len(E)} Starts | Starts mit Kontoverlust {(E.verl > 0).mean():.0%} ({int((E.verl > 0).sum())}) | Auszahlung 24 M Median {E.summe.median():,.0f} $ ({E.summe.median() / 24:,.0f} $/Mon) | schlechtester Start {E.summe.min():,.0f} $")
    globals()[f"E_{v.replace('.', '')}"] = E
a, b = E_C0, globals()["E_X4_05"]
q(f"  -> X4_0.5: {'BESTANDEN' if (b.verl > 0).mean() < (a.verl > 0).mean() and b.summe.median() >= 0.95 * a.summe.median() else 'nicht bestanden'}")
open("r948_log.txt", "w").write("\n".join(LOG) + "\n")
