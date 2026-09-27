# Runde 249: BTC-Runde 3 - Gewinner der Maschine (r248, Auswahl NUR nach Lernen 2019-22 + Pruefen 2023-24) als EIN Konto.
# Je Trade 1 % Risiko (Ergebnis in R = Gewinn / Stop-Abstand), Kosten 6 bzw. 12 Bp je Runde. Kontrollen: gleiche Einstiege mit Zufallsrichtung, nur Long / nur Short.
import sys, os; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
os.environ.setdefault("KOSTBP", "6")
NS = {}; exec(open("nacht/r248.py").read().split("rows = []; rng")[0], NS)
T, O, H, L, C = (NS[x] for x in ("T", "O", "H", "L", "C")); JAHR = pd.to_datetime(T, unit="s").year.to_numpy()
R = pd.read_csv("nacht/r248_varianten_6bp.csv.gz"); R = R[R.Modus == "Regel"]
K = R[(R.N_L >= 40) & (R.N_P >= 25) & (R.PF_L > 1.1) & (R.PF_P > 1.1)].copy(); K["score"] = np.minimum(K.PF_L, K.PF_P)
K = K.sort_values("score", ascending=False).groupby("Familie").head(1).head(8)
print("Auswahl (nur Lernen/Pruefen):"); print(K[["Signal", "TF", "Sitzung", "Einstieg", "Stop", "Ziel", "N", "PF_L", "PF_P", "PF_T", "N_T"]].to_string(index=False))
HOLD = {"1 Tag": 1440, "3 Tage": 4320, "10 Tage": 14400}; EM = {"sofort": 0, "Stop": 1, "Limit": 2}
def handel(sig, e, bh, bl, bm, atrtf, hold, em, sm, Rz, tf, kost, tick=0.0125):
    N = len(C); frei = 0; out = []
    for j in np.flatnonzero(sig != 0):
        i0 = e[j]; dd = int(sig[j])
        if i0 < frei or atrtf[j] > 1e8: continue
        f = -1
        if em == 0: f = i0; px = O[i0]
        else:
            lvl = (bh[j] + tick if dd > 0 else bl[j] - tick) if em == 1 else bm[j]; k = i0
            while k < N and k < i0 + tf:
                if em == 1 and ((dd > 0 and H[k] >= lvl) or (dd < 0 and L[k] <= lvl)): f = k; px = max(lvl, O[k]) if dd > 0 else min(lvl, O[k]); break
                if em == 2 and ((dd > 0 and L[k] < lvl - tick / 2) or (dd < 0 and H[k] > lvl + tick / 2)): f = k; px = min(lvl, O[k]) if dd > 0 else max(lvl, O[k]); break
                k += 1
        if f < 0: continue
        dist = max(sm * atrtf[j], 8 * tick); st = px - dd * dist; tp = px + dd * Rz * dist; k = f
        while True:
            if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else (min(st, O[k]) if dd > 0 else max(st, O[k])); break
            if Rz > 0 and (em == 0 or k > f) and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
            if k + 1 >= N or k - f >= hold: aus = C[k]; break
            k += 1
        out.append((f, k, dd, (dd * (aus - px) - kost) / dist)); frei = k + 1
    return out
cache = {}; TR = {}
for kost in (0.06, 0.12):
    alle = []
    for r in K.itertuples():
        if r.TF not in cache: cache[r.TF] = NS["merkmale2"](r.TF)
        S, e, bh, bl, bm, atrtf = cache[r.TF]
        tr = handel(S[r.Signal], e, bh, bl, bm, atrtf, HOLD[r.Sitzung], EM[r.Einstieg], float(r.Stop[0]), float(r.Ziel), r.TF, kost)
        for x in tr: alle.append((r.Signal, *x))
    TR[kost] = pd.DataFrame(alle, columns=["Signal", "ein", "aus", "dr", "R"])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for kost, D in TR.items():
    D = D.sort_values("aus"); D["jahr"] = JAHR[D.aus.to_numpy()]; eq = D.R.cumsum()
    print(f"\n=== Konto aus {len(K)} Bausteinen, Kosten {kost * 100:.0f} Bp je Runde, 1 % Risiko je Trade: {len(D)} Trades, PF {pf(D.R.to_numpy()):.2f}, "
          f"Summe {D.R.sum():+.0f} R, groesster Rueckgang {(eq - eq.cummax()).min():.1f} R")
    print("  Jahre (R):", " | ".join(f"{y}: {g.R.sum():+.1f} R PF {pf(g.R.to_numpy()):.2f} ({len(g)})" for y, g in D.groupby("jahr")))
    print(f"  nur Long: {D[D.dr > 0].R.sum():+.1f} R PF {pf(D[D.dr > 0].R.to_numpy()):.2f} | nur Short: {D[D.dr < 0].R.sum():+.1f} R PF {pf(D[D.dr < 0].R.to_numpy()):.2f}")
    t = D[D.jahr >= 2025]; print(f"  TEST 2025-26: {len(t)} Trades, {t.R.sum():+.1f} R, PF {pf(t.R.to_numpy()):.2f}")
    print("  je Baustein (TEST 2025-26):", " | ".join(f"{s.split('|')[0][:22]}: {g.R.sum():+.1f} R" for s, g in t.groupby("Signal")))
bh = pd.Series(C).groupby(JAHR).agg(["first", "last"]); print("\nZum Vergleich BTC Kaufen & Halten je Jahr:", " | ".join(f"{y}: {np.exp((r_['last'] - r_['first']) / 100) * 100 - 100:+.0f} %" for y, r_ in bh.iterrows()))
