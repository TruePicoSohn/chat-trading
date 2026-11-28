# r724 Gold (Vorab nacht/r724_vorab.json, Commit bf97ba8): GNF ALT+NEU (wie r719) gegen G1 (Long-Gewinner bis 02:00 NY, Stop auf Einstieg),
# G2 (alle offenen Longs bis 02:00, Stop bleibt), C1 Kontrolle (Short-Gewinner bis 02:00). Finanzierung 0,015 % vom Kurs je Nacht (Stress 0,03 %).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 59100, 7200, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
a, k20, e, x, atrv = T.a.values, T.k72000.values, T.k30000.values, T.k59100.values, T.ATRv.values
jahr = JAHR_TAG[T.d.values]; wt = WT_TAG[T.d.values]
# naechster Handelstag (Kalendertag +1) und dessen 02:00-Index
nxt = {int(d): i for i, d in enumerate(T.d.values)}; k2 = np.array([T.k7200.values[nxt[int(d) + 1]] if (int(d) + 1) in nxt else -1 for d in T.d.values])

def weg(ein_i, aus_i, sd, st):
    """Pfad ab Index ein_i (Preis MO[ein_i]) bis MO[aus_i] mit festem Stop-Level st; Rueckgabe (Ausstiegspreis, gestoppt?)."""
    for r in range(ein_i + 1, aus_i):
        if sd > 0 and ML[r] <= st: return min(st, MO[r]), True
        if sd < 0 and MH[r] >= st: return max(st, MO[r]), True
    return MO[aus_i], False

ok = (k20 >= a) & (e > k20) & (x > e) & np.isfinite(atrv) & (atrv > 0)
rr = np.where(ok, MC[np.maximum(e - 1, 0)] - MO[np.maximum(k20, 0)], 0.0); q = np.abs(rr) / np.where(ok, atrv, np.inf)
I = np.flatnonzero(ok & (q > 0.5))
def lauf(art, fin=0.00015):
    out = []
    for i in I:
        sd = int(np.sign(rr[i])); ein = MO[e[i]]; st = ein - sd * 0.5 * atrv[i]
        aus, gest = weg(e[i], x[i], sd, st); g = sd * (aus - ein); kosten = 0.42
        darf = (not gest) and wt[i] <= 3 and k2[i] > x[i]
        if darf and ((art == "G1" and sd > 0 and g > 0) or (art == "G2" and sd > 0) or (art == "C1" and sd < 0 and g > 0)):
            st2 = ein if art in ("G1", "C1") else st
            aus2, _ = weg(x[i], k2[i], sd, st2); g = sd * (aus2 - ein); kosten += fin * MO[x[i]]
        w = 2.0 if q[i] > 0.75 else 1.0; out.append((jahr[i], (g - kosten) * w))
    return np.array(out)
B = BLOECKE
def bl(R): return [R[(R[:, 0] >= j0) & (R[:, 0] <= j1), 1].sum() for _, j0, j1 in B]
basis = lauf("GNF"); bb = bl(basis); print(f"Gold-Tage mit Signal: {len(I)}; Bloecke {[nm for nm, _, _ in B]}")
def zeile(nm, R):
    v = R[:, 1]; eq = np.cumsum(v); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    return f"{nm:4s}: gesamt {v.sum():+8.1f} $/oz | PF {pf_(v):.2f} | Rueckgang {dd:6.1f} | Bloecke " + " ".join(f"{z:+7.1f}" for z in bl(R))
print(zeile("GNF", basis))
for art in ("G1", "G2", "C1"):
    R = lauf(art); R2 = lauf(art, 0.0003); b = bl(R)
    besser = sum(z > y for z, y in zip(b, bb)); ok_ = besser >= 4 and R[:, 1].sum() > basis[:, 1].sum() and R2[:, 1].sum() > basis[:, 1].sum()
    print(zeile(art, R) + f" | besser in {besser}/5 | Stress 0,03 %: {R2[:, 1].sum():+.1f} -> {'BESTANDEN' if ok_ else 'nicht bestanden'}")
