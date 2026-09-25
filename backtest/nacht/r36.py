# Runde 36: Filtersuche auf neueren Daten. Schema A: Auswahl 01/2024-06/2025, Pruefung 07/2025-09/2026. Schema B: Auswahl 2024-2026, Pruefung 2021-2023
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, ".")
import scalp
X = pd.read_pickle("nacht/r35.pkl"); X["dt"] = pd.to_datetime(X.t, unit="s")
SCHEMA = sys.argv[1]
def train_maske(x):
    return ((x.dt >= "2024-01-01") & (x.dt < "2025-07-01")).to_numpy() if SCHEMA == "A" else (x.jahr >= 2024).to_numpy()
def test_maske(x):
    return (x.dt >= "2025-07-01").to_numpy() if SCHEMA == "A" else (x.jahr <= 2023).to_numpy()
BIN = {"ruhig": [("==", 1)], "ueber_vortag": [("==", 1), (">=", 0), ("==", 0)], "vwap": [(">", 0), ("<", 0)], "ema200": [("==", 1)], "ema200_steig": [("==", 1)],
       "vortag_richtung": [("==", 1), ("==", -1)], "gap": [(">", 0), ("<", 0)], "nacht": [(">", 0), ("<", 0)]}
QF = ["spanne_atr", "stop_atr", "relvol", "kerze", "kerze_vol", "minute", "vwap", "gap", "nacht"]
def conds(x):
    C = []
    for f, L in BIN.items():
        for op, v in L: C.append((f, op, v))
    isx = x[train_maske(x)]
    for f in QF:
        q = isx[f].quantile([0.33, 0.5, 0.67]).to_numpy()
        for v in q: C += [(f, "<=", round(float(v), 3)), (f, ">=", round(float(v), 3))]
    return C
def maske(x, c):
    f, op, v = c; s = x[f].to_numpy()
    return {"==": s == v, ">=": s >= v, "<=": s <= v, ">": s > v, "<": s < v}[op]
def kz(R):
    return len(R), scalp.pf(R) if len(R) else np.nan, R.mean() if len(R) else np.nan
out = []
for (m, ses, ex), x in X.groupby(["m", "ses", "exit"]):
    x = x.reset_index(drop=True); iis = train_maske(x); tst = test_maske(x); R = x.R.to_numpy(); tr = x.trend.to_numpy()
    b = tr >= 3; nbI, pbI, _ = kz(R[b & iis]); nbO, pbO, _ = kz(R[b & tst])
    C = conds(x); M = {c: maske(x, c) for c in C}
    kand = []
    for tmin in (0, 1, 2, 3):
        base = tr >= tmin
        for c1, c2 in itertools.chain(((c, None) for c in C), itertools.combinations(C, 2)):
            if c2 is not None and c1[0] == c2[0]: continue
            mk = base & M[c1] & (M[c2] if c2 is not None else True)
            nI, pI, aI = kz(R[mk & iis])
            if nI >= 1.3 * nbI and pI >= max(pbI, 1.3) and nI >= (20 if SCHEMA == 'A' else 30): kand.append((tmin, c1, c2, nI, pI, aI, mk))
    kand.sort(key=lambda k: -k[3] * k[5])     # meiste IS-Summe R
    for tmin, c1, c2, nI, pI, aI, mk in kand[:3]:
        nO, pO, aO = kz(R[mk & tst]); y = x.jahr.to_numpy()[mk]; Rm = R[mk]
        out.append(dict(m=m, ses=ses, exit=ex, basis_n_train=nbI, basis_pf_is=pbI, basis_pf_oos=pbO, regel=f"T>={tmin} & {c1[0]}{c1[1]}{c1[2]}" + (f" & {c2[0]}{c2[1]}{c2[2]}" if c2 else ""),
                        n_train=nI, n_test=nO, mon=nI / (18 if SCHEMA == "A" else 33), pf_is=pI, pf_oos=pO, wr=(Rm > 0).mean(), jahre_plus=sum(Rm[y == a].sum() > 0 for a in range(2022, 2027))))
e = pd.DataFrame(out); e.to_pickle(f"nacht/r36{SCHEMA}.pkl"); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 400); pd.set_option("display.max_colwidth", 60)
g = e[(e.pf_oos >= 1.3) & (e.pf_oos >= e.basis_pf_oos)].sort_values("pf_oos", ascending=False)
print(g.head(40).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
print("\nAnteil Regeln, deren OOS-PF >= Basis-OOS-PF:", round((e.pf_oos >= e.basis_pf_oos).mean(), 2), "| OOS-PF > 1:", round((e.pf_oos > 1).mean(), 2), "| Median OOS-PF", round(e.pf_oos.median(), 2), "Basis", round(e.basis_pf_oos.median(), 2))
