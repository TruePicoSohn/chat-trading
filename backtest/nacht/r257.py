# Runde 257: EIGENE STRATEGIE JE MARKT - Runde 3: Bot je Markt aus den Gewinnern von r256 (Auswahl NUR nach Lernen 2021-23 + Pruefen 2024-25),
# je Familie die beste Variante nach min(PF_L, PF_P), max. 6 Familien, danach EIN Konto (Netting). Ehrlicher Test 2026 + Kontrolle:
# dieselben Einstiege mit zufaelliger Richtung (100x) -> wie oft ist Zufall im Test so gut?
import sys, os; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
MARKT = os.environ.get("MARKT", "ES")
NS = {}; exec(open("nacht/r256.py").read().split("rows = []; rng")[0], NS)
O, H, L, C, MP, SD, ATR1, ATR5 = (NS[x] for x in ("O", "H", "L", "C", "MP", "SD", "ATR1", "ATR5")); PV = NS["PV_"]; SK = NS["SK_"]; kost = NS["KOST"]; tick = NS["TICK"]
DSTR = NS["ny"].strftime("%Y-%m-%d").to_numpy()
R = pd.read_csv(f"nacht/r256_{MARKT}_varianten.csv.gz"); R = R[R.Modus == "Regel"]
K = R[(R.N_L >= 40) & (R.N_P >= 30) & (R.PF_L > 1.1) & (R.PF_P > 1.1)].copy(); K["score"] = np.minimum(K.PF_L, K.PF_P)
K = K.sort_values("score", ascending=False).groupby("Familie").head(1).head(6)
print(f"##### {MARKT}: Auswahl (nur Lernen/Pruefen):"); print(K[["Signal", "TF", "Sitzung", "Einstieg", "Stop", "Ziel", "N", "PF_L", "PF_P", "PF_T", "N_T"]].round(2).to_string(index=False))
def handel(sig, e, bh, bl, bm, atrtf, sess, em, sm, R_, flip=None):
    s0, s1, s2 = [x for x in NS["SESS"] if x[0] == sess][0][1:]; N = len(C); frei = 0; out = []
    for z, j in enumerate(np.flatnonzero(sig != 0)):
        i0 = e[j]; dd = int(sig[j]) * (1 if flip is None else flip[z % len(flip)])
        if i0 < frei or MP[i0] < s0 or MP[i0] >= s1: continue
        sd0 = SD[i0]; f = -1
        if em == "sofort": f = i0; px = O[i0]
        else:
            lvl = (bh[j] + tick if dd > 0 else bl[j] - tick) if em == "Stop" else bm[j]; k = i0
            while k < N and k < i0 + 60 and SD[k] == sd0 and MP[k] < s2:
                if em == "Stop" and ((dd > 0 and H[k] >= lvl) or (dd < 0 and L[k] <= lvl)): f = k; px = max(lvl, O[k]) if dd > 0 else min(lvl, O[k]); break
                if em == "Limit" and ((dd > 0 and L[k] < lvl - tick / 2) or (dd < 0 and H[k] > lvl + tick / 2)): f = k; px = min(lvl, O[k]) if dd > 0 else max(lvl, O[k]); break
                k += 1
        if f < 0: continue
        dist = {"1m": 2 * ATR1[f], "5m": 2 * ATR5[f], "TF": atrtf[j], "30 Pkt": 30.0 * SK}[sm]
        if dist > 1e8: continue
        dist = max(dist, 8 * tick); st = px - dd * dist; tp = px + dd * R_ * dist; k = f
        while True:
            if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else (min(st, O[k]) if dd > 0 else max(st, O[k])); break
            if R_ > 0 and (em == "sofort" or k > f) and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
            if k + 1 >= N or SD[k + 1] != sd0 or MP[k + 1] >= s2: aus = C[k]; break
            k += 1
        out.append((DSTR[f], f, k, dd, (dd * (aus - px) - kost) * PV)); frei = k + 1
    return out
cache = {}; SIGS = []
for r in K.itertuples():
    if r.TF not in cache: cache[r.TF] = NS["merkmale2"](r.TF)
    SIGS.append((r, cache[r.TF]))
def bot(flips=None):
    rows = []
    for q, (r, (S, e, bh, bl, bm, atrtf)) in enumerate(SIGS):
        rows += handel(S[r.Signal], e, bh, bl, bm, atrtf, r.Sitzung, r.Einstieg, r.Stop, float(r.Ziel), None if flips is None else flips[q])
    rows.sort(key=lambda x: x[1]); offen = []; res = []
    for dt, f, k, dd, u in rows:                                        # Netting: Gegenrichtung zu offener Position auslassen
        offen = [o for o in offen if o[1] >= f]
        if any(o[0] != dd for o in offen): continue
        offen.append((dd, k)); res.append((dt, u))
    return pd.DataFrame(res, columns=["dt", "usd"])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
B = bot(); B["j"] = B.dt.str[:4].astype(int); tag = B.groupby("dt").usd.sum(); eq = tag.cumsum()
print(f"\n  BOT {MARKT} (1 Mikro-Kontrakt je Baustein): {len(B)} Trades, PF {pf(B.usd.to_numpy()):.2f}, Summe {B.usd.sum():+,.0f} $, max. Rueckgang {(eq - eq.cummax()).min():,.0f} $")
print("  Jahre:", " | ".join(f"{y}: {g.usd.sum():+,.0f} $ PF {pf(g.usd.to_numpy()):.2f} ({len(g)})" for y, g in B.groupby("j")))
t = B[B.j == 2026].usd.to_numpy(); rng = np.random.default_rng(1); z = []
for _ in range(100):
    fl = [rng.choice([-1, 1], 5000) for _ in SIGS]; Z = bot(fl); z.append(Z[Z.dt >= "2026"].usd.sum())
z = np.array(z); print(f"  TEST 2026: {t.sum():+,.0f} $ (PF {pf(t):.2f}, {len(t)} Trades) | Zufallsrichtung gleiche Einstiege: Median {np.median(z):+,.0f} $, Anteil >= Bot {np.mean(z >= t.sum()):.1%}")
pd.to_pickle({"K": K, "B": B, "tag": tag}, f"nacht/r257_{MARKT}.pkl")
