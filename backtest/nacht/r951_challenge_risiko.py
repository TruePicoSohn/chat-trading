# r951: weniger Risiko nur in der Challenge. Vorab r951_vorab.json. Aufruf: cd backtest/nacht && python3 r951_challenge_risiko.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")])
def mult(v, ph, cum, S, PUF):
    if v.startswith("L"): return int(v[1:]) / 100.0 if ph < 3 else 1.0
    return mult_alt(v, ph, cum, S, PUF)
x = Y[dt >= "2021-01-01"]; c = C[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); ERG = {}
for v in ("C0", "L75", "L50"):
    E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]])
        az, geb, verl = konto(x[sel].values, c[sel].values, mo, v); a = np.array([b for _, b in az]); am = np.array([m for m, _ in az])
        E.append(dict(summe=a.sum(), verl=verl, erste=am.min() + 1 if len(am) else np.nan))
    E = pd.DataFrame(E); B = lauf("2021-01-01", "2026-12-31", v, n=1500); ERG[v] = (E, B)
    q(f"r951 {v:4s}: ECHT 48 Starts: Verluste {int((E.verl > 0).sum())} | 24 M Median {E.summe.median():,.0f} $ | 1. Auszahlung Monat {E.erste.median():.0f} || BOOTSTRAP: {B.summe.median() / 48:,.0f} $/Mon, Verlust {(B.verl > 0).mean():.0%}, 1. Ausz. Monat {B.erste.median():.0f}")
for v in ("L75", "L50"):
    (e0, b0), (e1, b1) = ERG["C0"], ERG[v]
    ok = (e1.verl > 0).sum() < (e0.verl > 0).sum() and e1.summe.median() >= 0.9 * e0.summe.median() and (b1.verl > 0).mean() < (b0.verl > 0).mean() and b1.summe.median() >= 0.9 * b0.summe.median()
    q(f"  -> {v}: {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r951_log.txt", "w").write("\n".join(LOG) + "\n")
