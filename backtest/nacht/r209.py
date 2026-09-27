# Runde 209: Kombi erweitern um neue Kandidaten aus r205/r208 - Auswahl NUR auf 2021-2025, Test 2026.
#  L  = London-ORB: Box 03:00-03:15, erster 5m-Schluss ausserhalb bis 04:15, nur |Trend|>=3, Stop 30 Pkt, kein Ziel, raus 16:00 (r205-Plateau 02:15-04:00)
#  Mo = Montag long 09:35-16:00, Stop 0,5 ATR (r208)
#  M  = Monatswechsel long (r181)
#  Ein Konto (Gegenposition -> neues Signal auslassen, gleiche Richtung aufstocken) UND Variante "L auf eigenem Konto".
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools
exec(open("nacht/r206.py").read().split("TA = np.array(TAGE)")[0])     # Daten, gen(), genP(), konto(), lucid()
GL = {k: g[(g.mi >= 0) & (g.mi < 1000)].reset_index(drop=True) for k, g in d[d.dt >= "2021-10-22"].groupby("dt")}
def genL(box=(180, 195), tf=5, win=60, stop=30.0, tmin=3):
    rows = []
    for dt in TAGE:
        g = GL.get(dt)
        if g is None: continue
        bx = g[(g.mi >= box[0]) & (g.mi < box[1])]
        if len(bx) < 0.8 * (box[1] - box[0]): continue
        bH, bL = bx.h.max(), bx.l.min()
        for k in range(len(g)):
            m = g.mi.iat[k]
            if m < box[1]: continue
            if m >= box[1] + win: break
            if ((m - box[1] + 1) % tf) != 0: continue
            dr = 1 if g.c.iat[k] > bH else -1 if g.c.iat[k] < bL else 0
            if dr == 0: continue
            if abs(g.tt.iat[k]) >= tmin and k + 1 < len(g):
                e, x, kx, mae = handel(g, k + 1, dr, stop, None, 960)
                rows.append(("L", dt, int(g.mi.iat[k + 1]), int(g.mi.iat[kx]), dr, (x - e) * dr * PV - FEE, mae * PV))
            break
    return rows
def genMo():
    rows = []
    for dt in TAGE:
        if pd.Timestamp(dt).dayofweek != 0 or not np.isfinite(atr.get(dt, np.nan)): continue
        g = G[dt]; i = np.flatnonzero(g.mi.to_numpy() == 575)
        if not len(i): continue
        e, x, kx, mae = handel(g, i[0], 1, 0.5 * atr[dt], None, 960)
        rows.append(("Mo", dt, 575, int(g.mi.iat[kx]), 1, (x - e) * PV - FEE, mae * PV))
    return rows
def genM():
    rows = []; mt = set(rt[(rt.groupby(mon).cumcount(ascending=False) == 0) | (rt.groupby(mon).cumcount() < 2)])
    for dt in TAGE:
        if dt not in mt or not np.isfinite(atr.get(dt, np.nan)): continue
        g = G[dt]; i = np.flatnonzero(g.mi.to_numpy() == 575)
        if not len(i): continue
        e, x, kx, mae = handel(g, i[0], 1, 0.5 * atr[dt], None, 959)
        rows.append(("M", dt, 575, int(g.mi.iat[kx]), 1, (x - e) * PV - FEE, mae * PV))
    return rows
TR = pd.DataFrame(genP() + gen() + genL() + genMo() + genM(), columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"]).reset_index(drop=True)
TA = np.array(TAGE); lern = TA < "2026-01-01"; test = ~lern
starts = [i for i in range(len(TAGE)) if (i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]) and TAGE[i] <= "2024-12-31"]
print("Bausteine je 1 Kontrakt:")
for s, g in TR.groupby("s"):
    v = g.usd.to_numpy(); j = g.dt.str[:4].to_numpy()
    print(f"  {s:3s} N {len(v):4d} PF {pf(v):.2f} Summe {v.sum():+8,.0f} $ Ø MAE {g.mae.mean():4.0f} $ | " + " ".join(f"{y}:{pf(v[j == y]):.2f}" for y in sorted(set(j))))
# Korrelation der Tagesergebnisse (je 1 Kontrakt, einzeln)
D = pd.DataFrame({s: pd.Series(g.groupby("dt").usd.sum()).reindex(TAGE).fillna(0) for s, g in TR.groupby("s")})
print("\nKorrelation der Tagesergebnisse:\n" + D.corr().round(2).to_string())
rows = []
for kP, kB, kC, kL, kMo, kM in itertools.product((1, 2, 3), (0, 1, 2), (0, 1, 2), (0, 1, 2, 3), (0, 1), (0, 1)):
    k = dict(P=kP, B=kB, C=kC, L=kL, Mo=kMo, M=kM); p, t = konto(TR, k)
    a = lucid(p, t, starts); eq = np.cumsum(p[lern])
    rows.append(dict(**k, PF_21_25=round(pf(p[lern][p[lern] != 0]), 2), Summe_21_25=round(p[lern].sum()), MaxDD_21_25=round((eq - np.maximum.accumulate(eq)).min()),
                     Eval=round(a[0], 2), Tage=a[1], Ausz_je_Versuch=round(a[2]), Funded_geplatzt=round(a[3], 2),
                     PF_2026=round(pf(p[test][p[test] != 0]), 2), Summe_2026=round(p[test].sum())))
R = pd.DataFrame(rows).sort_values("Ausz_je_Versuch", ascending=False); R.to_csv("nacht/r209_kombis.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
print(f"\n{len(R)} Kombinationen, EIN Lucid-50K-Konto, Rang nach 2021-25 (Auszahlung je Eval-Versuch):"); print(R.head(12).to_string(index=False))
print("\nReferenz Kombi Pro (P2 B1 C2):"); print(R[(R.P == 2) & (R.B == 1) & (R.C == 2) & (R.L == 0) & (R.Mo == 0) & (R.M == 0)].to_string(index=False))
# L auf eigenem Konto
print("\nL allein auf eigenem Lucid-50K-Konto:")
for kL in (1, 2, 3, 4):
    p, t = konto(TR, dict(L=kL)); a = lucid(p, t, starts)
    print(f"  L{kL}: Eval {a[0]:.0%} in {a[1]:.0f} T | Auszahlung/Versuch {a[2]:,.0f} $ | geplatzt {a[3]:.0%} | 2026 Summe {p[test].sum():+,.0f} $")
