# Runde 206: BELASTUNGSTEST Kombi Pro (P2 B1 C2) - (a) Schlupf, (b) Nachbar-Einstellungen, (c) Monte-Carlo-Rueckgaenge/Eval-Chancen,
# (d) Walk-Forward (jedes Jahr Kontrakte nur aus Vorjahren waehlen), (e) Kontrakte je Kontogroesse (Lucid 50K / 150K).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools
src = open("nacht/r204.py").read()
exec(src.split("rows = []\nfor dt, g in")[0])                        # Daten, Trend, ATR, handel()
G = {k: g[(g.mi >= 570) & (g.mi < 1000)].reset_index(drop=True) for k, g in d[d.dt >= "2021-10-22"].groupby("dt")}
G = {k: g for k, g in G.items() if len(g) >= 300}
TAGE = sorted(G); rt = pd.Series(TAGE); mon = rt.str[:7]
def gen(pstop=30.0, crvB=3.0, crvC=2.0, tmin=3, boxP=(555, 570)):
    rows = []
    for dt in TAGE:
        g = G[dt]; ga = d[(d.dt == dt)] if boxP[0] < 570 else None
        for key, a, b, fen, crv in (("B", 570, 585, 60, crvB), ("C", 600, 630, 120, crvC)):
            box = g[(g.mi >= a) & (g.mi < b)]
            if len(box) < (b - a) - 1: continue
            bH, bL = box.h.max(), box.l.min()
            for k in range(len(g)):
                if g.mi.iat[k] < b or g.mi.iat[k] >= b + fen: continue
                dr = 1 if g.c.iat[k] > bH else -1 if g.c.iat[k] < bL else 0
                if dr == 0: continue
                if abs(g.tt.iat[k]) >= tmin:
                    dist = (g.c.iat[k] - bL if dr == 1 else bH - g.c.iat[k]) + 2 * TICK
                    if 4 <= dist <= 150 and k + 1 < len(g) and g.mi.iat[k] < 945:
                        e, x, kx, mae = handel(g, k + 1, dr, dist, crv, 970)
                        rows.append((key, dt, int(g.mi.iat[k + 1]), int(g.mi.iat[kx]), dr, (x - e) * dr * PV - FEE, mae * PV))
                break
    return rows
# P braucht die Box 09:15-09:30 (vor 09:30) -> eigene Tagesdaten
GP = {k: g[(g.mi >= 555) & (g.mi < 1000)].reset_index(drop=True) for k, g in d[d.dt >= "2021-10-22"].groupby("dt")}
def genP(stop=30.0, box=(555, 570), tf=5):
    rows = []
    for dt in TAGE:
        g = GP[dt]; bx = g[(g.mi >= box[0]) & (g.mi < box[1])]
        if len(bx) < (box[1] - box[0]) - 2: continue
        bH, bL = bx.h.max(), bx.l.min()
        for k in range(len(g)):
            m = g.mi.iat[k]
            if m < box[1] or m >= 959 or ((m - box[1] + 1) % tf) != 0: continue
            dr = 1 if g.c.iat[k] > bH else -1 if g.c.iat[k] < bL else 0
            if dr == 0: continue
            if k + 1 >= len(g) or g.mi.iat[k + 1] >= 960: break
            e, x, kx, mae = handel(g, k + 1, dr, stop, None, 960)
            rows.append(("P", dt, int(g.mi.iat[k + 1]), int(g.mi.iat[kx]), dr, (x - e) * dr * PV - FEE, mae * PV)); break
    return rows
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def konto(TR, k):
    p = dict.fromkeys(TAGE, 0.0); tief = dict.fromkeys(TAGE, 0.0); n = 0
    for dt, g in TR[TR.s.isin([s for s, q in k.items() if q > 0])].groupby("dt"):
        offen = []
        for r in g.itertuples():
            offen = [o for o in offen if o[1] > r.ein]
            if any(o[0] != r.dr for o in offen): continue
            offen.append((r.dr, r.aus)); p[dt] += r.usd * k[r.s]; tief[dt] -= r.mae * k[r.s]; n += 1
    return np.array([p[t] for t in TAGE]), np.array([tief[t] for t in TAGE])
def lucid(p, tief, idx, ziel=3000, dd=2000, gtag=150, cap=2000):
    out = []
    for s in idx:
        bal = peak = 0.0; n = s; ok = None
        while n < len(p):
            if bal + tief[n] <= peak - dd: ok = False; break
            bal += p[n]; peak = max(peak, bal); n += 1
            if bal >= ziel: ok = True; break
        if not ok: out.append((0, n - s, 0.0, 0, 1)); continue
        tp_ = n - s; bal = peak = 0.0; gt = 0; aus = 0.0; na = 0; pl = 0
        for m in range(n, min(n + 250, len(p))):
            if bal + tief[m] <= min(peak - dd, 100.0): pl = 1; break
            bal += p[m]; peak = max(peak, bal); gt += p[m] >= gtag
            if gt >= 5 and bal > 0:
                b_ = min(0.5 * bal, cap); aus += 0.9 * b_; bal -= b_; gt = 0; na += 1
                if na >= 5: break
        out.append((1, tp_, aus, na, pl))
    X = np.array(out, float); e = X[:, 0] == 1
    return X[:, 0].mean(), (np.median(X[e, 1]) if e.any() else np.nan), X[:, 2].mean(), (X[e, 4].mean() if e.any() else np.nan)
TA = np.array(TAGE); lern = TA < "2026-01-01"; test = ~lern
starts = [i for i in range(len(TAGE)) if (i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]) and TAGE[i] <= "2024-12-31"]
BASIS = pd.DataFrame(genP() + gen(), columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"]).reset_index(drop=True)
K0 = dict(P=2, B=1, C=2)
p0, t0 = konto(BASIS, K0)
print(f"Basis Kombi P2 B1 C2: 2021-25 PF {pf(p0[lern][p0[lern] != 0]):.2f} Summe {p0[lern].sum():+,.0f} | 2026 PF {pf(p0[test][p0[test] != 0]):.2f} Summe {p0[test].sum():+,.0f}")
# (a) Schlupf
print("\n(a) Zusaetzlicher Schlupf je Seite (Punkte) -> Kombi P2 B1 C2 und ORB Pro allein (2 Kt.):")
for sl in (0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0):
    TRs = BASIS.assign(usd=BASIS.usd - 2 * sl * PV)
    pk, tk = konto(TRs, K0); pp, tp = konto(TRs, dict(P=2, B=0, C=0))
    a = lucid(pk, tk, starts); b = lucid(pp, tp, starts)
    print(f"  +{sl:4.2f} Pkt: Kombi PF {pf(pk[pk != 0]):.2f} Summe 5J {pk.sum():+9,.0f} $ Lucid/Versuch {a[2]:6,.0f} $ | ORB Pro PF {pf(pp[pp != 0]):.2f} Summe {pp.sum():+9,.0f} $ Lucid/Versuch {b[2]:6,.0f} $")
# (b) Nachbar-Einstellungen
print("\n(b) Nachbar-Einstellungen (alle mit P2 B1 C2):")
nb = []
cacheP = {s: genP(stop=s) for s in (20.0, 25.0, 30.0, 35.0, 40.0)}
cacheBC = {(cb, cc, tm): gen(crvB=cb, crvC=cc, tmin=tm) for cb, cc, tm in itertools.product((2.0, 3.0, 4.0), (1.5, 2.0, 3.0), (2, 3, 4))}
for sP, (cb, cc, tm) in itertools.product(cacheP, cacheBC):
    TRn = pd.DataFrame(cacheP[sP] + cacheBC[(cb, cc, tm)], columns=BASIS.columns).sort_values(["dt", "ein"])
    p, t = konto(TRn, K0)
    nb.append(dict(P_Stop=sP, B_Ziel=cb, C_Ziel=cc, Trend=tm, PF_21_25=round(pf(p[lern][p[lern] != 0]), 2), Summe_21_25=round(p[lern].sum()),
                   PF_2026=round(pf(p[test][p[test] != 0]), 2), Summe_2026=round(p[test].sum())))
NB = pd.DataFrame(nb); NB.to_csv("nacht/r206_nachbarn.csv", index=False)
print(f"  {len(NB)} Nachbarn: PF 2021-25 min {NB.PF_21_25.min():.2f} / Median {NB.PF_21_25.median():.2f} / max {NB.PF_21_25.max():.2f} | "
      f"PF 2026 min {NB.PF_2026.min():.2f} / Median {NB.PF_2026.median():.2f} | alle > 1,2 (21-25): {(NB.PF_21_25 > 1.2).mean():.0%}")
print("  Einfluss je Stellschraube (Median-PF 2021-25):")
for c in ("P_Stop", "B_Ziel", "C_Ziel", "Trend"): print(f"   {c}: " + " | ".join(f"{k}: {v:.2f}" for k, v in NB.groupby(c).PF_21_25.median().items()))
# (c) Monte Carlo: Monatsbloecke ziehen -> 12-Monats-Pfade
print("\n(c) Monte Carlo (10.000 x 12 Monate aus zufaellig gezogenen echten Monaten 2021-2026), Kombi P2 B1 C2:")
M = pd.Series(p0, index=pd.to_datetime(TAGE)); Mt = pd.Series(t0, index=pd.to_datetime(TAGE))
blocks = [(g.to_numpy(), Mt[g.index].to_numpy()) for _, g in M.groupby(M.index.to_period("M"))]
rng = np.random.default_rng(1); dds = []; jahr = []; ev = []
for _ in range(10000):
    ids = rng.integers(0, len(blocks), 12); pth = np.concatenate([blocks[i][0] for i in ids]); tf_ = np.concatenate([blocks[i][1] for i in ids])
    eq = np.cumsum(pth); dds.append((eq - np.maximum.accumulate(eq)).min()); jahr.append(eq[-1])
    bal = peak = 0.0; r_ = 0
    for x, y in zip(pth, tf_):
        if bal + y <= peak - 2000: r_ = -1; break
        bal += x; peak = max(peak, bal)
        if bal >= 3000: r_ = 1; break
    ev.append(r_)
dds, jahr, ev = np.array(dds), np.array(jahr), np.array(ev)
print(f"  12-Monats-Ergebnis: 5 % schlechteste {np.percentile(jahr, 5):+,.0f} $ | Median {np.median(jahr):+,.0f} $ | Anteil Jahre im Minus {(jahr < 0).mean():.1%}")
print(f"  Max. Rueckgang im Jahr: Median {np.median(dds):,.0f} $ | 5 % schlimmste {np.percentile(dds, 5):,.0f} $ | 1 % {np.percentile(dds, 1):,.0f} $")
print(f"  Lucid 50K Eval (Ziel 3.000, Trailing 2.000): bestanden {(ev == 1).mean():.0%} | geplatzt {(ev == -1).mean():.0%} | offen nach 12 M {(ev == 0).mean():.0%}")
# (d) Walk-Forward: jedes Jahr Kontrakte (P,B,C je 0-3) nach bestem Vorjahres-Verhaeltnis Summe/MaxDD waehlen, Summe <= Budget 8 Kontrakte
print("\n(d) Walk-Forward (Auswahl nur aus allen Vorjahren, Kennzahl Gewinn/max. Rueckgang, fixe Obergrenze 5 Kontrakte gesamt):")
grid = [dict(P=a, B=b, C=c) for a, b, c in itertools.product(range(4), range(4), range(4)) if 0 < a + b + c <= 5]
cache = {tuple(k.values()): konto(BASIS, k)[0] for k in grid}
wf = []
for jahr_ in ("2023", "2024", "2025", "2026"):
    vor = TA < f"{jahr_}-01-01"; jet = np.char.startswith(TA.astype(str), jahr_)
    def score(v):
        eq = np.cumsum(v[vor]); dd = -(eq - np.maximum.accumulate(eq)).min(); return eq[-1] / max(dd, 1)
    best = max(cache, key=lambda k: score(cache[k])); v = cache[best][jet]; fix = cache[(2, 1, 2)][jet]; orb = cache[(2, 0, 0)][jet]
    wf.append((jahr_, best, v.sum(), fix.sum(), orb.sum()))
    print(f"  {jahr_}: gewaehlt P{best[0]} B{best[1]} C{best[2]} -> {v.sum():+8,.0f} $ (PF {pf(v[v != 0]):.2f}) | fest P2B1C2 {fix.sum():+8,.0f} $ | ORB Pro 2 {orb.sum():+8,.0f} $")
# (e) Kontrakte je Kontogroesse
print("\n(e) Kontrakte je Kontogroesse (Lucid Flex: 50K Ziel 3.000/DD 2.000/Gewinntag 150/max 2.000 | 150K Ziel 9.000/DD 4.500/Gewinntag 250/max 3.000):")
for konto_, par in (("50K", (3000, 2000, 150, 2000)), ("150K", (9000, 4500, 250, 3000))):
    res = []
    for k in [dict(P=a, B=b, C=c) for a, b, c in itertools.product(range(0, 7), range(0, 4), range(0, 5))]:
        if sum(k.values()) == 0: continue
        p, t = konto(BASIS, k); a = lucid(p, t, starts, *par)
        res.append((k["P"], k["B"], k["C"], a[0], a[1], a[2], a[3]))
    Rk = pd.DataFrame(res, columns=["P", "B", "C", "Eval", "Tage", "Auszahlung_je_Versuch", "Funded_geplatzt"]).sort_values("Auszahlung_je_Versuch", ascending=False)
    print(f"  {konto_}: beste 5 (2021-24 Starts):"); print(Rk.head(5).round(2).to_string(index=False))
