# r576b: VORAB festgelegte Nachbarschafts-Pruefung der zwei r576-Treffer (2 von 420 "mit", 1 "gegen" = Zufallsniveau -> nur Familie zaehlt).
#   K1 "Vorlauf faden zur NY-Kassa-Eroeffnung 09:30": Bewegung der LB Min vor 09:30 > thr x sATR -> um 09:30 dagegen, Stop k x sATR.
#      LB {60, 120, 240, 360} x thr {0,25; 0,5; 0,75; 1,0} x k {0,25; 0,5; 0,75} x Ausstieg {60m, 240m, 2R (max 240m)} = 144
#   K2 "Impuls nach London-Schluss 16:00 London (~11:00 NY)": Bewegung der ersten N Min > thr x sATR -> folgen, Stop k x sATR.
#      N {3, 5, 10, 15} x thr {0,1; 0,2; 0,3; 0,4} x k {0,25; 0,5; 0,75} x 3 Ausstiege = 144
# VORAB-URTEIL je Familie (wie r573b/r574b): robust, wenn >= 50 % der Varianten PF >= 1,05 in allen drei Zeitraeumen UND Median des schwaechsten Zeitraums >= 1,05.
# Zusaetzlich beschreibend: Long-/Short-Seite der Original-Variante und Jahr fuer Jahr.
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
exec(open("nacht/r576_sitzungen.py").read().split('ZR = ((')[0])
ZR = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))

def satr_tage(D, op):
    U, H, L = D["U"], D["H"], D["L"]; tage = sorted(op); r = []
    for t in tage:
        i, u0 = op[t]; a, b = np.searchsorted(U, [u0, u0 + 60]); r.append(H[a:b].max() - L[a:b].min() if b > a else np.nan)
    return tage, pd.Series(r).rolling(14, min_periods=10).mean().shift(1).to_numpy()

def familie(D, op, art, p1, thr, k):
    O, C, U, MS = D["O"], D["C"], D["U"], D["MS"]; tage, sat = satr_tage(D, op); S = {}
    for kk, t in enumerate(tage):
        i, u0 = op[t]; sa = sat[kk]
        if not np.isfinite(sa) or sa <= 0: continue
        ms0 = MS[i] - (U[i] - u0)
        ex = (("60m", min(ms0 + 60, ENDE_MAX), 0.0), ("240m", min(ms0 + 240, ENDE_MAX), 0.0), ("2R", min(ms0 + 240, ENDE_MAX), 2.0))
        if art == "K1":
            a, b = np.searchsorted(U, [u0 - p1, u0])
            if b - a < p1 // 4: continue
            mv = C[b - 1] - C[a]
            if abs(mv) <= thr * sa: continue
            d = -int(np.sign(mv)); P = i; st = C[i - 1] - d * k * sa
        else:
            a, b = np.searchsorted(U, [u0, u0 + p1])
            if b - a < max(2, p1 // 3) or b >= len(O): continue
            mv = C[b - 1] - O[a]
            if abs(mv) <= thr * sa: continue
            d = int(np.sign(mv)); P = b; st = C[b - 1] - d * k * sa
        for en, ende, rr in ex:
            if MS[P] < ende: S.setdefault(en, []).append((P, d, st, ende, rr))
    return {e: np.array(v, dtype=float) for e, v in S.items()}

if __name__ == "__main__":
    t0 = time.time(); DS = {"nq": laden("daten/nq_1m_db.parquet"), "mnq": laden("daten/mnq_1m_db.parquet")}
    OP = {(key, art): oeffnungen(DS[key], *(("MI", 570) if art == "K1" else ("MIL", 960))) for key in DS for art in ("K1", "K2")}
    zeilen = []
    for art, nacht in (("K1", False), ("K2", False)):
        grid = itertools.product((60, 120, 240, 360) if art == "K1" else (3, 5, 10, 15), (0.25, 0.5, 0.75, 1.0) if art == "K1" else (0.1, 0.2, 0.3, 0.4), (0.25, 0.5, 0.75))
        for p1, thr, k in grid:
            F = {key: familie(DS[key], OP[(key, art)], art, p1, thr, k) for key in DS}
            for en in ("60m", "240m", "2R"):
                z = {"Familie": art, "p1": p1, "thr": thr, "k": k, "Ausstieg": en}
                for zr, key, jahre, skal in ZR:
                    X = F[key].get(en); r = lauf(DS[key], X, jahre, skal, nacht) if X is not None and len(X) else {0: np.array([])}
                    z[f"PF {zr}"] = pf(r[0]) if len(r[0]) else np.nan; z[f"N {zr}"] = len(r[0])
                zeilen.append(z)
    R = pd.DataFrame(zeilen).round(3); R.to_csv("nacht/r576b_nachbarn.csv", index=False); pd.set_option("display.width", 250)
    pfc = [f"PF {zr}" for zr, *_ in ZR]
    for art, nm in (("K1", "Vorlauf faden zur NY-Eroeffnung"), ("K2", "Impuls nach London-Schluss")):
        X = R[R.Familie == art]; m = X[pfc].min(axis=1)
        robust = ((m >= 1.05).mean() >= 0.5) and (m.median() >= 1.05)
        print(f"\n{nm}: {len(X)} Varianten | alle 3 >= 1,05: {100 * (m >= 1.05).mean():.0f} % | >= 1,10: {100 * (m >= 1.10).mean():.0f} % | Median schwaechster {m.median():.2f} | "
              f"Median je Zeitraum {X[pfc].median().round(2).to_dict()} -> VORAB-URTEIL: {'ROBUST' if robust else 'NICHT robust'}")
        for g in ("p1", "thr", "k", "Ausstieg"):
            G = X.assign(minPF=m).groupby(g)[pfc + ["minPF"]].median().round(2); G["Anteil>=1,05"] = X.assign(minPF=m).groupby(g).minPF.apply(lambda v: round((v >= 1.05).mean(), 2))
            print(f"  je {g}:"); print(G.to_string())
    print(f"Laufzeit {time.time() - t0:.0f}s")
