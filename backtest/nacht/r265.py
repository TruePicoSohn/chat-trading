# Runde 265: SWING-BOT je Markt aus r261 (MARKT, MODUS = Regel oder gegen): Auswahl NUR Lernen 2021-23 + Pruefen 2024-25, je Familie beste
# Variante nach min(PF_L, PF_P), max. 6 Familien, EIN Konto (Netting). Test 2026 + Kontrolle: gleiche Einstiege mit Zufallsrichtung (100x).
import sys, os; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
MARKT = os.environ.get("MARKT", "ES"); MODUS = os.environ.get("MODUS", "Regel")
NS = {}; exec(open("nacht/r261.py").read().split("rows = []; rng")[0], NS)
O, H, L, C, T = (NS[x] for x in ("O", "H", "L", "C", "T")); PV = NS["PV_"]; kost = NS["KOST"]; tick = NS["TICK"]; N = len(C)
DSTR = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d").to_numpy()
R = pd.read_csv(f"nacht/r261_{MARKT}_varianten.csv.gz"); R = R[R.Modus == MODUS]
K = R[(R.N_L >= 40) & (R.N_P >= 25) & (R.PF_L > 1.1) & (R.PF_P > 1.1)].copy(); K["score"] = np.minimum(K.PF_L, K.PF_P)
K = K.sort_values("score", ascending=False).groupby("Familie").head(1).head(6)
print(f"##### {MARKT} Swing ({MODUS}): Auswahl nur Lernen/Pruefen"); print(K[["Signal", "TF", "Sitzung", "Einstieg", "Stop", "Ziel", "N", "PF_L", "PF_P", "PF_T", "N_T"]].round(2).to_string(index=False))
HOLD = {"1 Tag": 1440, "3 Tage": 4320, "10 Tage": 14400}
def handel(sig, e, bh, bl, bm, atrtf, hold, em, sm, Rz, tf, flip=None):
    frei = 0; out = []
    for z, j in enumerate(np.flatnonzero(sig != 0)):
        i0 = e[j]; dd = int(sig[j]) * (1 if flip is None else flip[z % len(flip)])
        if i0 < frei or atrtf[j] > 1e8: continue
        f = -1
        if em == "sofort": f = i0; px = O[i0]
        else:
            lvl = (bh[j] + tick if dd > 0 else bl[j] - tick) if em == "Stop" else bm[j]; k = i0
            while k < N and k < i0 + tf:
                if em == "Stop" and ((dd > 0 and H[k] >= lvl) or (dd < 0 and L[k] <= lvl)): f = k; px = max(lvl, O[k]) if dd > 0 else min(lvl, O[k]); break
                if em == "Limit" and ((dd > 0 and L[k] < lvl - tick / 2) or (dd < 0 and H[k] > lvl + tick / 2)): f = k; px = min(lvl, O[k]) if dd > 0 else max(lvl, O[k]); break
                k += 1
        if f < 0: continue
        dist = max(sm * atrtf[j], 8 * tick); st = px - dd * dist; tp = px + dd * Rz * dist; k = f
        while True:
            if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else (min(st, O[k]) if dd > 0 else max(st, O[k])); break
            if Rz > 0 and (em == "sofort" or k > f) and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
            if k + 1 >= N or k - f >= hold: aus = C[k]; break
            k += 1
        out.append((DSTR[f], f, k, dd, (dd * (aus - px) - kost) * PV)); frei = k + 1
    return out
cache = {}; SIGS = []
for r in K.itertuples():
    if r.TF not in cache: cache[r.TF] = NS["merkmale2"](r.TF)
    S, e, bh, bl, bm, atrtf = cache[r.TF]; s = S[r.Signal] * (-1 if MODUS == "gegen" else 1)
    SIGS.append((r, (s, e, bh, bl, bm, atrtf)))
def bot(flips=None):
    rows = []
    for q, (r, (s, e, bh, bl, bm, atrtf)) in enumerate(SIGS):
        rows += handel(s, e, bh, bl, bm, atrtf, HOLD[r.Sitzung], r.Einstieg, float(r.Stop[0]), float(r.Ziel), r.TF, None if flips is None else flips[q])
    rows.sort(key=lambda x: x[1]); offen = []; res = []
    for dt, f, k, dd, u in rows:
        offen = [o for o in offen if o[1] >= f]
        if any(o[0] != dd for o in offen): continue
        offen.append((dd, k)); res.append((dt, u, dd))
    return pd.DataFrame(res, columns=["dt", "usd", "dr"])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
B = bot(); B["j"] = B.dt.str[:4].astype(int); eq = B.usd.cumsum()
print(f"\n  SWING-BOT {MARKT} ({MODUS}, 1 Mikro je Baustein): {len(B)} Trades, PF {pf(B.usd.to_numpy()):.2f}, Summe {B.usd.sum():+,.0f} $, max. Rueckgang {(eq - eq.cummax()).min():,.0f} $")
print("  Jahre:", " | ".join(f"{y}: {g.usd.sum():+,.0f} $ PF {pf(g.usd.to_numpy()):.2f} ({len(g)})" for y, g in B.groupby("j")))
print(f"  Long {B[B.dr > 0].usd.sum():+,.0f} $ | Short {B[B.dr < 0].usd.sum():+,.0f} $")
t = B[B.j == 2026].usd.to_numpy(); rng = np.random.default_rng(1); z = []
for _ in range(100):
    Z = bot([rng.choice([-1, 1], 5000) for _ in SIGS]); z.append(Z[Z.dt >= "2026"].usd.sum())
z = np.array(z); print(f"  TEST 2026: {t.sum():+,.0f} $ (PF {pf(t):.2f}, {len(t)} Trades) | Zufallsrichtung gleiche Einstiege: Median {np.median(z):+,.0f} $, Anteil >= Bot {np.mean(z >= t.sum()):.0%}")
