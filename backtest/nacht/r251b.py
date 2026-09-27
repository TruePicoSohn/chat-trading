# Runde 251b: Bausteine auf 3 Konten AUFTEILEN (weniger Gleichlauf) statt dieselbe Strategie 3x kopieren - Monate mit Auszahlung?
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r251.py").read().split("starts = [")[0])
starts = [i for i in range(0, len(TAGE), 5) if TAGE[i] <= "2025-09-30"]
AUF = {"3x gleicher Plan": [dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1)] * 3,
       "A: P+L 2x | B: C+B+W 2x | C: N3+I+W 2x": [dict(P=(2, 0, 0), L=(2, 0, 0)), dict(C=2, B=2, W=2), dict(N3=2, I=2, W=2)],
       "A: P 2x | B: L 2x + C | C: B+W+N3+I 2x": [dict(P=(2, 0, 0)), dict(L=(2, 0, 0), C=1), dict(B=2, W=2, N3=2, I=2)]}
for nm, konten in AUF.items():
    ser = [baue(k, True)[:2] for k in konten]; M = []; NET = []; BL = []
    for s in starts:
        mon = set(); net = 0.0; bl = 0
        for p, t in ser:
            aus, pl, geb = konto12(p, t, s); mon |= {MON[i] for i, _ in aus}; net += sum(b for _, b in aus) - geb; bl += pl
        M.append(len(mon)); NET.append(net); BL.append(bl)
    M, NET, BL = np.array(M), np.array(NET), np.array(BL)
    print(f"{nm:45s} | Monate mit Auszahlung Median {np.median(M):.0f} (25 % schlechteste {np.percentile(M, 25):.0f}) | >= 9 Monate {(M >= 9).mean():.0%} | geplatzt/Jahr {BL.mean():.1f} | Netto/Jahr Median {np.median(NET):,.0f} $ (5 % schlechteste {np.percentile(NET, 5):,.0f} $)")
