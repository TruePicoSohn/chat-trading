# Runde 253: PRUEFUNG 3 + 4 - Walk-Forward der Plan-Zusammenstellung, PBO (CSCV, Bailey/Borwein/Lopez de Prado/Zhu) und Deflated Sharpe Ratio.
# Universum: alle 127 Teilmengen der 7 Bausteine (L2 P2 C1 B1 W1 N3 1 I1, News-Regel), Tages-Ergebnis = Summe der Bausteine (Netting-Naeherung).
import sys, itertools, math; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
KOMP = {"L": dict(L=(2, 0, 0)), "P": dict(P=(2, 0, 0)), "C": dict(C=1), "B": dict(B=1), "W": dict(W=1), "N": dict(N3=1), "I": dict(I=1)}
S = {k: baue(v, True)[0] for k, v in KOMP.items()}; TA = np.array(TAGE); J = np.array([int(x[:4]) for x in TAGE])
names = list(S); M = np.column_stack([S[k] for k in names])
subs = [c for r in range(1, 8) for c in itertools.combinations(range(7), r)]
R = np.column_stack([M[:, list(c)].sum(1) for c in subs]); lab = ["".join(names[i] for i in c) for c in subs]; full = lab.index("LPCBWNI")
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
sharpe = lambda v: v.mean() / v.std() * np.sqrt(252) if v.std() > 0 else 0.0
# ---- Walk-Forward: Auswahl nur mit Vorjahren (nach Sharpe), Test im Folgejahr
print("=== Walk-Forward (Auswahl der Bausteine nur mit Daten VOR dem Testjahr)")
print("Testjahr | gewaehlt | Ergebnis gewaehlt: Summe PF | alle 7: Summe PF | Rang des gewaehlten im Testjahr (von 127)")
for y in (2023, 2024, 2025, 2026):
    ins = J < y; oos = J == y; best = int(np.argmax([sharpe(R[ins, q]) for q in range(R.shape[1])]))
    rk = (np.array([R[oos, q].sum() for q in range(R.shape[1])]) > R[oos, best].sum()).sum() + 1
    print(f"  {y} | {lab[best]:8s} | {R[oos, best].sum():+8,.0f} $ PF {pf(R[oos, best]):.2f} | {R[oos, full].sum():+8,.0f} $ PF {pf(R[oos, full]):.2f} | {rk}")
# ---- PBO mit CSCV (16 Bloecke, alle 12.870 Aufteilungen)
S_ = 16; bl = np.array_split(np.arange(len(TAGE)), S_); logits = []
for comb in itertools.combinations(range(S_), S_ // 2):
    ins = np.concatenate([bl[i] for i in comb]); oos = np.concatenate([bl[i] for i in range(S_) if i not in comb])
    si = R[ins].mean(0) / R[ins].std(0); so = R[oos].mean(0) / R[oos].std(0); b = int(np.argmax(si))
    w = (so < so[b]).sum() / (len(so) + 1) + 0.5 / (len(so) + 1); logits.append(math.log(w / (1 - w)))
logits = np.array(logits); print(f"\n=== PBO (Wahrscheinlichkeit der Ueberanpassung, CSCV 16 Bloecke, {len(logits)} Aufteilungen, 127 Plaene): {np.mean(logits <= 0):.1%}")
print(f"    Median-Rang des In-Sample-Besten ausserhalb der Stichprobe: {np.median(1 / (1 + np.exp(-logits))):.0%} (50 % = Zufall, 100 % = immer der Beste)")
# ---- Deflated Sharpe Ratio (Bailey & Lopez de Prado 2014) fuer den vollen Plan
r = R[:, full]; r = r[r != 0] if False else r; T_ = len(r); sr = r.mean() / r.std(); g3 = skew(r); g4 = kurtosis(r, fisher=False)
var_sr = np.var([R[:, q].mean() / R[:, q].std() for q in range(R.shape[1])])
emc = 0.5772156649
print(f"\n=== Deflated Sharpe Ratio voller Plan: Sharpe je Tag {sr:.3f} (annualisiert {sr * np.sqrt(252):.2f}), Schiefe {g3:.2f}, Woelbung {g4:.1f}, {T_} Tage")
for n_tr in (127, 1_000, 100_000, 1_000_000):
    sr0 = np.sqrt(max(var_sr, 1e-12)) * ((1 - emc) * norm.ppf(1 - 1 / n_tr) + emc * norm.ppf(1 - 1 / (n_tr * math.e)))
    sr0 = max(sr0, np.sqrt(1.0 / T_) * ((1 - emc) * norm.ppf(1 - 1 / n_tr) + emc * norm.ppf(1 - 1 / (n_tr * math.e))))
    dsr = norm.cdf((sr - sr0) * np.sqrt(T_ - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))
    print(f"    angenommene Anzahl getesteter Varianten {n_tr:>9,}: Schwelle Sharpe/Tag {sr0:.3f} -> DSR {dsr:.4f} (Wahrscheinlichkeit, dass die Kante echt ist)")
# ---- Permutationstest: Vorzeichen der Tagesergebnisse zufaellig (keine Kante) -> wie oft so gut?
rng = np.random.default_rng(3); z = np.array([(r * rng.choice([-1, 1], len(r))).sum() for _ in range(20000)])
print(f"\n=== Vorzeichen-Permutation (20.000x): Anteil Zufallsreihen >= echter Summe {r.sum():,.0f} $: {(z >= r.sum()).mean():.5f}")
