# r580b: Orderflow-Filter OF1-OF3 mit AUSGEGLICHENEN Gruppen (r580: feste Schwellen -> Gruppen von 1-25 % = nicht auswertbar).
# VORAB: Drittel-Grenzen NUR aus Block 0 (alle 5 Basen zusammen), angewandt auf Block 1 und 2 (ausserhalb der Grenzbildung).
# Urteil je Filter: hilft (Hypothese), wenn PF(oberes Drittel) > PF(unteres Drittel) in Block 1 UND Block 2 (5 Basen zusammen) UND in mind. 4 von 5 Basen (Bloecke 1+2).
import numpy as np, pandas as pd
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
T = pd.read_csv("nacht/r580_orderflow_trades.csv"); B0 = T[T.Block == 0]; A = T[T.Block > 0]
for of in ("OF1", "OF2", "OF3"):
    lo, hi = np.quantile(B0[of], [1 / 3, 2 / 3]); oben = A[of] > hi; unten = A[of] <= lo
    bl = {b: (pf(A[(A.Block == b) & oben].R.to_numpy()), pf(A[(A.Block == b) & unten].R.to_numpy()), int(((A.Block == b) & oben).sum()), int(((A.Block == b) & unten).sum())) for b in (1, 2)}
    ba = {nm: (pf(A[(A.Basis == nm) & oben].R.to_numpy()), pf(A[(A.Basis == nm) & unten].R.to_numpy())) for nm in A.Basis.unique()}
    nb = sum(o > u for o, u in ba.values()); ok = all(o > u for o, u, *_ in bl.values()) and nb >= 4
    print(f"{of}: Grenzen aus Block 0 {lo:.3f} / {hi:.3f} | " + " | ".join(f"Block {b}: oben {o:.2f} (N {no}) vs unten {u:.2f} (N {nu})" for b, (o, u, no, nu) in bl.items())
          + f" | Basen oben>unten {nb}/5 -> {'HILFT (Hypothese)' if ok else 'hilft nicht'}")
    for nm, (o, u) in ba.items(): print(f"     {nm:32s} oben {o:.2f} | unten {u:.2f}")
