# r754 (Vorab nacht/r754_vorab.json): Kalendermonat weglassen? Alle 4 Bots, Lernen/Pruefen, Zufalls-Kontrolle, jeder Monat einzeln.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; s = open("nacht/r752_wochentage.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("def pf(")], g)
BOTS = g["BOTS"]; MN = ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"]
def pf(x): return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
rng = np.random.default_rng(754); zeilen = []
for nm, (D, grenze, _) in BOTS.items():
    D = D[D.datum <= "2026-11-30"].copy(); D["m"] = D.datum.dt.month - 1; D["j"] = D.datum.dt.year; L = D[D.datum < grenze]; P = D[D.datum >= grenze]
    print(f"\n=== {nm}: Lernen {L.datum.min().year}-{L.datum.max().year} ({len(L)} Trades/Tage), Pruefen {P.datum.min().year}-{P.datum.max().year} ({len(P)})")
    print("Monat | Lernen Schnitt / Summe | Pruefen Schnitt / Summe | Jahre im Minus (alle) | weglassen -> Lernen / Pruefen | Urteil")
    for m in range(12):
        l, p = L[L.m == m].R, P[P.m == m].R; jahr = D[D.m == m].groupby("j").R.sum()
        bl, bp = -l.sum() > 0, -p.sum() > 0
        urteil = "in BEIDEN besser -> Kandidat" if bl and bp else ("nur Pruefen besser" if bp else ("nur Lernen besser" if bl else "schlechter"))
        print(f" {MN[m]}  | {l.mean():+.3f} / {l.sum():+6.1f}     | {p.mean():+.3f} / {p.sum():+6.1f}      | {int((jahr < 0).sum())} von {len(jahr)}              | {L.R.sum() - l.sum():+6.1f} / {P.R.sum() - p.sum():+6.1f} | {urteil}")
        zeilen.append(dict(Bot=nm, Monat=MN[m], Lern_Schnitt=l.mean(), Lern_Summe=l.sum(), Pruef_Schnitt=p.mean(), Pruef_Summe=p.sum(), Jahre_Minus=int((jahr < 0).sum()), Jahre=len(jahr), Urteil=urteil))
    print(f" alle  | Lernen {L.R.sum():+.1f} (PF {pf(L.R.values):.2f}) | Pruefen {P.R.sum():+.1f} (PF {pf(P.R.values):.2f})")
    lm = L.groupby("m").R.mean(); w = int(lm.idxmin()); d = P[P.m == w].R; ohne = P[P.m != w].R
    z = [rng.permutation(P.m.values) for _ in range(2000)]; sim = np.array([P.R.values[zz == w].mean() if (zz == w).any() else np.nan for zz in z]); pw = np.mean(sim <= d.mean())
    gilt = lm.min() < 0; echt = gilt and ohne.sum() > P.R.sum() and pf(ohne.values) > pf(P.R.values) and pw < 0.05
    print(f" -> Regel: schlechtester Lern-Monat {MN[w]} (Schnitt {lm.min():+.3f}{'' if gilt else ', >= 0 -> laut Regel nicht weglassen'}): Pruefen {P.R.sum():+.1f} -> {ohne.sum():+.1f}, "
          f"PF {pf(P.R.values):.2f} -> {pf(ohne.values):.2f}, Zufalls-p {pw:.2f} => {'ECHT' if echt else 'nicht echt'}")
    pm = P.groupby("m").R.mean(); print(f"    (zur Anschauung: schlechtester Pruef-Monat waere {MN[int(pm.idxmin())]})")
Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r754_monate.csv", index=False)
print("\nKandidaten (Weglassen in Lernen UND Pruefen besser):", Z[Z.Urteil.str.startswith("in BEIDEN")][["Bot", "Monat"]].values.tolist())
