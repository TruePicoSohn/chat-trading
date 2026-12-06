# r869 C: Risiko nach Kontostand (Challenge schneller / Bremse) fuer EIN 100K-Konto, Plan ohne BTC-TREND. Vorab r869_vorab.json (Commit 0c17d6c).
# Aufruf: cd backtest/nacht && python3 r869c_risiko.py
import numpy as np, pandas as pd
src = open("r865_10k_ziel.py").read(); exec(src[:src.index('q("r865 - Wie')]); LOG.clear()
Y = (T.y + orb + l20).rename("y")                                   # ohne TREND (r868)
def mult(v, ph, cum, S, PUF):
    if v == "C0": return 1.0
    if v == "C1": return 1.5 if ph < 3 else 1.0
    if v == "C2": return 2.0 if ph < 3 else 1.0
    if v == "C3": return 1.0 if ph < 3 else (1.25 if cum >= 0 else 0.5)
    if v == "C4": return 1.5 if ph < 3 else (1.25 if cum >= 0 else 0.5)
    if v == "C5": return 1.0 if ph < 3 else (1.5 if cum >= PUF + 0.03 * S else 1.0)
def konto(y, cr, mon, var, S0=1e5):
    geb0 = 540.0; S, ph, cum, ht, split, erste, geb, verl = S0, 1, 0.0, 0, 0.80, False, geb0, 0
    az, letzte, sperre, fen_g, fen_az, fen_start = [], -1, 0, 0.0, 0, 0
    for j in range(len(y)):
        if j < sperre: continue
        PUF = 0.10 * S; k = mult(var, ph, cum, S, PUF); f = S / 1e5 * k; v = y[j] * f; cum += v; ht += v != 0
        if v + cr[j] * f <= -0.05 * S or cum <= -0.10 * S:
            verl += 1; geb += geb0; S, ph, cum, ht, split, erste = S0, 1, 0.0, 0, 0.80, False; sperre = j + 1; continue
        if ph == 1 and cum >= 0.10 * S and ht >= 4: ph, cum, ht, sperre = 2, 0.0, 0, j + 2; continue
        if ph == 2 and cum >= 0.05 * S and ht >= 4: ph, cum, ht, sperre, letzte, fen_start, fen_g, fen_az = 3, 0.0, 0, j + 4, j + 3, j + 3, 0.0, 0; continue
        if ph != 3: continue
        fen_g += v
        if cum >= PUF + 0.02 * S0 and j - letzte >= 10:
            az.append((mon[j], split * (cum - PUF) + (0.0 if erste else geb0))); erste = True; cum = PUF; letzte = j; fen_az += 1
        if j - fen_start >= 84:
            if fen_g >= 0.10 * S and fen_az >= 2 and cum > 0 and S < 2e6: S = min(S + 0.25 * S0, 2e6); split = 0.90
            fen_start, fen_g, fen_az = j, 0.0, 0
    return az, geb, verl
def lauf(von, bis, var, n=1500, monate=48, seed=869):
    x = Y[(dt >= von) & (dt <= bis)]; c = C[(dt >= von) & (dt <= bis)]
    M = [(g.values, c[g.index].values) for _, g in x.groupby(x.index.to_period("M"))]; rng = np.random.default_rng(seed); E = []
    for _ in range(n):
        pick = rng.integers(0, len(M), monate); y = np.concatenate([M[i][0] for i in pick]); cr = np.concatenate([M[i][1] for i in pick])
        mon = np.concatenate([np.full(len(M[i][0]), k) for k, i in enumerate(pick)]); az, geb, verl = konto(y, cr, mon, var)
        a = np.array([v for _, v in az]); am = np.array([m for m, _ in az])
        E.append(dict(summe=a.sum(), netto=a.sum() - geb, verl=verl, erste=am.min() + 1 if len(am) else np.nan, j1=a[am < 12].sum() / 12, j2=a[(am >= 12) & (am < 24)].sum() / 12))
    return pd.DataFrame(E)
V = ["C0", "C1", "C2", "C3", "C4", "C5"]; R = {}
q("r869 C - Risiko nach Kontostand, EIN 100K-Konto (Scaling an), Plan ohne BTC-TREND, 1.500 Pfade x 48 Monate")
for nm, von, bis in (("LERNEN 2021-23", "2021-01-01", "2023-12-31"), ("PRUEFEN 2024-26", "2024-01-01", "2026-12-31")):
    q(f"\n{nm}:"); R[nm] = {}
    for v in V:
        E = lauf(von, bis, v); R[nm][v] = E
        q(f"  {v}: Auszahlung 4 J. Median {E.summe.median():8,.0f} $ (netto {E.netto.median():8,.0f}) = {E.summe.median() / 48:6,.0f} $/Mon | J1 {E.j1.median():5,.0f} J2 {E.j2.median():6,.0f} $/Mon | "
          f"erste Auszahlung Monat {E.erste.median():4.0f} | Konto verloren {(E.verl > 0).mean():4.0%} (Schnitt {E.verl.mean():.2f}x)")
L0 = (R["LERNEN 2021-23"]["C0"].verl > 0).mean()
kand = [v for v in V[1:] if (R["LERNEN 2021-23"][v].verl > 0).mean() <= L0 + 0.05]
w = max(kand, key=lambda v: R["LERNEN 2021-23"][v].summe.median()) if kand else None
q(f"\n  Lern-Auswahl (Verlust <= C0 + 5 Pp = {L0 + 0.05:.0%}): {w}")
if w:
    P0, Pw = R["PRUEFEN 2024-26"]["C0"], R["PRUEFEN 2024-26"][w]
    ok = Pw.summe.median() > P0.summe.median() and (Pw.verl > 0).mean() <= (P0.verl > 0).mean() + 0.05 and Pw.erste.median() <= P0.erste.median()
    q(f"  Pruefen: {w} Auszahlung {Pw.summe.median():,.0f} vs C0 {P0.summe.median():,.0f} | Verlust {(Pw.verl > 0).mean():.0%} vs {(P0.verl > 0).mean():.0%} | erste {Pw.erste.median():.0f} vs {P0.erste.median():.0f} -> {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r869c_log.txt", "w").write("\n".join(LOG) + "\n")
