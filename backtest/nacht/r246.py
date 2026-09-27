# Runde 246: Bringen die Gewinner der Gesamt-Maschine (r245) etwas FUER DAS LUCID-50K-GESCHAEFT?
# Auswahl NUR mit Lernen+Pruefen (Test 2026 bleibt aussen vor): je Familie beste Variante nach min(PF_L, PF_P), N_L>=60, N_P>=40, nur NY-Sitzungen.
# Dann gierig zum besten Plan (r240 "Sitzungsplan ohne R + I1", News-Regel an) hinzufuegen - exaktes Netting auf EINEM Konto, Lucid-Geschaeftssimulation.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
NS = {}; exec(open("nacht/r245.py").read().split("rows = []; rng")[0], NS)            # Maschine (eigener Namensraum: T = Zeitstempel dort)
DSTR = NS["ny"].strftime("%Y-%m-%d").to_numpy(); NYM = NS["nymin"]
R = pd.read_csv("nacht/r245_varianten.csv.gz"); R = R[R.Modus == "Regel"]
K = R[R.Sitzung.isin(["RTH", "NY-Nachmittag", "NY-Vormittag bis 16"]) & (R.N_L >= 60) & (R.N_P >= 40) & (R.PF_L > 1.1) & (R.PF_P > 1.1)].copy()
K["score"] = np.minimum(K.PF_L, K.PF_P); K = K.sort_values("score", ascending=False).groupby("Familie").head(1).head(10)
print("Kandidaten (nur nach Lernen/Pruefen ausgewaehlt):"); print(K[["Signal", "TF", "Sitzung", "Einstieg", "Stop", "Ziel", "N", "PF_L", "PF_P", "PF_T"]].to_string(index=False))

def handel(sig, e, bh, bl, bm, atrtf, sess, em, sm, R_, name):
    O, H, L, C, MP, SD, ATR1, ATR5 = (NS[x] for x in ("O", "H", "L", "C", "MP", "SD", "ATR1", "ATR5")); s0, s1, s2 = [x for x in NS["SESS"] if x[0] == sess][0][1:]
    tick = 0.25; kost = NS["KOST"]; N = len(C); frei = 0; out = []
    for j in np.flatnonzero(sig != 0):
        i0 = e[j]; dd = int(sig[j])
        if i0 < frei or MP[i0] < s0 or MP[i0] >= s1: continue
        sd0 = SD[i0]; f = -1
        if em == "sofort": f = i0; px = O[i0]
        else:
            lvl = (bh[j] + tick if dd > 0 else bl[j] - tick) if em == "Stop" else bm[j]; k = i0
            while k < N and k < i0 + 60 and SD[k] == sd0 and MP[k] < s2:
                if em == "Stop":
                    if dd > 0 and H[k] >= lvl: f = k; px = max(lvl, O[k]); break
                    if dd < 0 and L[k] <= lvl: f = k; px = min(lvl, O[k]); break
                else:
                    if dd > 0 and L[k] < lvl - tick * 0.5: f = k; px = min(lvl, O[k]); break
                    if dd < 0 and H[k] > lvl + tick * 0.5: f = k; px = max(lvl, O[k]); break
                k += 1
        if f < 0: continue
        dist = {"1m": 2 * ATR1[f], "5m": 2 * ATR5[f], "TF": atrtf[j], "30 Pkt": 30.0}[sm]
        if dist > 1e8: continue
        dist = max(dist, 8 * tick); st = px - dd * dist; tp = px + dd * R_ * dist; k = f; worst = 0.0
        while True:
            worst = min(worst, ((L[k] if dd > 0 else H[k]) - px) * dd)
            if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else (min(st, O[k]) if dd > 0 else max(st, O[k])); break
            if R_ > 0 and (em == "sofort" or k > f) and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
            if k + 1 >= N or SD[k + 1] != sd0 or MP[k + 1] >= s2: aus = C[k]; break
            k += 1
        usd = (dd * (aus - px) - kost) * 2.0; mae = max(-worst * 2.0 + kost * 2.0, 0)
        out.append((name, DSTR[f], int(NYM[f]), int(NYM[k]) + 1, dd, usd, mae)); frei = k + 1
    return out

cache = {}; NEU = {}
for r in K.itertuples():
    if r.TF not in cache: cache[r.TF] = NS["merkmale2"](r.TF)
    S, e, bh, bl, bm, atrtf = cache[r.TF]
    NEU[r.Signal + f" {r.TF}m {r.Sitzung}"] = handel(S[r.Signal], e, bh, bl, bm, atrtf, r.Sitzung, r.Einstieg, r.Stop, float(r.Ziel), "X")
    a = np.array([x[5] for x in NEU[list(NEU)[-1]]]); print(f"  nachgerechnet {list(NEU)[-1]:60s} N {len(a)} PF {a[a > 0].sum() / max(-a[a < 0].sum(), 1):.2f}")

# ---- Plan-Maschine aus r240
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
P_ = PAR["50K"]; BASIS = dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1)
def baue2(zusatz):
    p, t, skip = baue(BASIS, True)
    if not zusatz: return p, t, skip
    rows = []
    for s, q in BASIS.items():
        if s in ("P", "L"): rr = trades(s, SP if s == "P" else SL, q[0], q[1], q[2], s)
        elif s == "C": rr = trades("C", SC, q, 0, 0, "C")
        elif s == "B": rr = gen_B(q)
        elif s == "I": rr = gen_I(q)
        else: rr = [(a, b, c_, d_, e_, f * q, g_ * q) for (a, b, c_, d_, e_, f, g_) in EXA[s]]
        if s in ("B", "C"): rr = [x for x in rr if x[1] not in NW]
        rows += rr
    for z in zusatz: rows += NEU[z]
    return konto_ex(rows)
def zeile(nm, zus):
    p, t, skip = baue2(zus); nl, ml, pl_ = bew(p, t, lern_st, P_); nt, mt, pt = bew(p, t, test_st, P_); eq = np.cumsum(p)
    jahre = " ".join(f"{y}:{pf(p[(TA >= y) & (TA < str(int(y) + 1))][p[(TA >= y) & (TA < str(int(y) + 1))] != 0]):.2f}" for y in ("2022", "2023", "2024", "2025", "2026"))
    print(f"{nm:70s} PF {pf(p[p != 0]):.2f} 5J {p.sum():+9,.0f} $ MaxDD {(eq - np.maximum.accumulate(eq)).min():7,.0f} | {jahre} | Lernen {ml:.0f} T / {pl_:.0%} / {nl:,.0f} $ | TEST {mt:.0f} T / {pt:.0%} / {nt:,.0f} $", flush=True)
    return nl
print("\n=== Einzeln zum besten Plan hinzugefuegt (Lucid 50K)")
basis = zeile("BASIS Sitzungsplan ohne R + I1", [])
gew = {}
for z in NEU: gew[z] = zeile("+ " + z, [z])
print("\n=== Gierig (Auswahl nur nach LERN-Netto, Test nur ablesen)")
wahl = []; best = basis
for z in sorted(gew, key=gew.get, reverse=True):
    if gew[z] <= basis: break
    v = zeile("Plan + " + " + ".join(w.split("|")[0] for w in wahl + [z]), wahl + [z])
    if v > best: wahl.append(z); best = v
print("\nGewaehlt:", wahl)
