# Runde 211: BELASTUNGSTEST der neuen besten Kombi P2 C1 L2 (r209: ORB Pro + ORB 10:00 + London-ORB 03:00), Vergleich P2 B1 C2 und ORB Pro allein.
# (a) Schlupf (b) Nachbarn fuer L und P (c) Monte Carlo 12 Monate (d) Walk-Forward (e) Kontrakte je Kontogroesse Lucid 50K/150K.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools
exec(open("nacht/r209.py").read().split("TR = pd.DataFrame(")[0])
BC = gen(); P0 = genP(); L0 = genL()
TR = pd.DataFrame(P0 + BC + L0, columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"]).reset_index(drop=True)
TA = np.array(TAGE); lern = TA < "2026-01-01"; test = ~lern
starts = [i for i in range(len(TAGE)) if (i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]) and TAGE[i] <= "2024-12-31"]
NEU = dict(P=2, C=1, L=2); ALT = dict(P=2, B=1, C=2); ORB = dict(P=2)
def kurz(p, t):
    a = lucid(p, t, starts); eq = np.cumsum(p)
    return f"PF {pf(p[p != 0]):.2f} Summe5J {p.sum():+8,.0f} MaxDD {(eq - np.maximum.accumulate(eq)).min():7,.0f} | Lucid Eval {a[0]:.0%} in {a[1]:.0f} T, Ausz/Versuch {a[2]:5,.0f} $, Funded geplatzt {a[3]:.0%}"
print("Ausgangslage (Kosten 2,48 $ + 1 Tick je Seite):")
for n, k in (("NEU  P2 C1 L2", NEU), ("ALT  P2 B1 C2", ALT), ("ORB Pro 2", ORB)): print(f"  {n}: {kurz(*konto(TR, k))} | 2026 {konto(TR, k)[0][test].sum():+,.0f} $")
print("\n(a) Zusaetzlicher Schlupf je Seite:")
for sl in (0.5, 1.0, 2.0, 3.0):
    TRs = TR.assign(usd=TR.usd - 2 * sl * PV)
    print(f"  +{sl} Pkt: NEU {kurz(*konto(TRs, NEU))}\n  {'':9s}ORB {kurz(*konto(TRs, ORB))}")
print("\n(b) Nachbar-Einstellungen London-ORB (je 1 Kontrakt allein, alle Jahre) - Plateau?")
nb = []
for bs, stp, tm in itertools.product((150, 165, 180, 195, 210, 225), (20.0, 30.0, 40.0), (2, 3, 4)):
    v = pd.DataFrame(genL(box=(bs, bs + 15), stop=stp, tmin=tm), columns=TR.columns)
    if not len(v): continue
    j = v.dt.str[:4]
    nb.append(dict(Box=f"{bs//60:02d}:{bs%60:02d}", Stop=stp, Trend=tm, N=len(v), PF=round(pf(v.usd.to_numpy()), 2), Summe=round(v.usd.sum()),
                   Jahre_im_Plus=int(sum(pf(g.usd.to_numpy()) > 1 for _, g in v.groupby(j))), PF_2026=round(pf(v[j == "2026"].usd.to_numpy()), 2)))
NB = pd.DataFrame(nb); NB.to_csv("nacht/r211_L_nachbarn.csv", index=False); pd.set_option("display.width", 220)
print(f"  {len(NB)} Nachbarn: PF min {NB.PF.min():.2f} Median {NB.PF.median():.2f} max {NB.PF.max():.2f} | PF>1,2: {(NB.PF > 1.2).mean():.0%} | alle 6 Jahre im Plus: {(NB.Jahre_im_Plus == 6).mean():.0%}")
for c in ("Box", "Stop", "Trend"): print(f"   {c}: " + " | ".join(f"{k}: PF {v:.2f}" for k, v in NB.groupby(c).PF.median().items()))
print("\n(c) Monte Carlo 10.000 x 12 Monate (echte Monate zufaellig gezogen):")
for n, k in (("NEU", NEU), ("ALT", ALT), ("ORB", ORB)):
    p0, t0 = konto(TR, k); M = pd.Series(p0, index=pd.to_datetime(TAGE)); Mt = pd.Series(t0, index=pd.to_datetime(TAGE))
    blocks = [(g.to_numpy(), Mt[g.index].to_numpy()) for _, g in M.groupby(M.index.to_period("M"))]
    rng = np.random.default_rng(1); dds, jahr, ev = [], [], []
    for _ in range(5000):
        ids = rng.integers(0, len(blocks), 12); pth = np.concatenate([blocks[i][0] for i in ids]); tf_ = np.concatenate([blocks[i][1] for i in ids])
        eq = np.cumsum(pth); dds.append((eq - np.maximum.accumulate(eq)).min()); jahr.append(eq[-1])
        bal = peak = 0.0; r_ = 0
        for x, y in zip(pth, tf_):
            if bal + y <= peak - 2000: r_ = -1; break
            bal += x; peak = max(peak, bal)
            if bal >= 3000: r_ = 1; break
        ev.append(r_)
    dds, jahr, ev = map(np.array, (dds, jahr, ev))
    print(f"  {n}: 12 Monate Median {np.median(jahr):+,.0f} $, schlechteste 5 % {np.percentile(jahr, 5):+,.0f} $, Jahre im Minus {(jahr < 0).mean():.1%} | "
          f"max. Rueckgang Median {np.median(dds):,.0f} $, schlimmste 5 % {np.percentile(dds, 5):,.0f} $ | Lucid-Eval bestanden {(ev == 1).mean():.0%}")
print("\n(d) Walk-Forward: jedes Jahr Kontrakte (P,B,C,L je 0-3, max 6 gesamt) nur aus Vorjahren (Gewinn/max. Rueckgang):")
grid = [dict(P=a, B=b, C=c, L=l_) for a, b, c, l_ in itertools.product(range(4), range(4), range(4), range(4)) if 0 < a + b + c + l_ <= 6]
cache = {tuple(k.values()): konto(TR, k)[0] for k in grid}; tot = {"wf": 0, "neu": 0, "orb": 0}
for jahr_ in ("2023", "2024", "2025", "2026"):
    vor = TA < f"{jahr_}-01-01"; jet = np.char.startswith(TA.astype(str), jahr_)
    sc = lambda v: np.cumsum(v[vor])[-1] / max(-(np.cumsum(v[vor]) - np.maximum.accumulate(np.cumsum(v[vor]))).min(), 1)
    best = max(cache, key=lambda k: sc(cache[k])); v = cache[best][jet]; nv = cache[(2, 0, 1, 2)][jet]; ov = cache[(2, 0, 0, 0)][jet]
    tot["wf"] += v.sum(); tot["neu"] += nv.sum(); tot["orb"] += ov.sum()
    print(f"  {jahr_}: gewaehlt P{best[0]} B{best[1]} C{best[2]} L{best[3]} -> {v.sum():+8,.0f} $ (PF {pf(v[v != 0]):.2f}) | fest P2 C1 L2 {nv.sum():+8,.0f} $ | ORB Pro 2 {ov.sum():+8,.0f} $")
print(f"  Summe 2023-26: Walk-Forward {tot['wf']:+,.0f} $ | fest NEU {tot['neu']:+,.0f} $ | ORB Pro {tot['orb']:+,.0f} $")
print("\n(e) Kontrakte je Kontogroesse (Starts 2021-24):")
for konto_, par in (("50K", (3000, 2000, 150, 2000)), ("150K", (9000, 4500, 250, 3000))):
    res = []
    for a, c, l_ in itertools.product(range(0, 7), range(0, 4), range(0, 7)):
        if a + c + l_ == 0: continue
        k = dict(P=a, C=c, L=l_); p, t = konto(TR, k); r = lucid(p, t, starts, *par)
        res.append((a, c, l_, r[0], r[1], r[2], r[3], p[test].sum()))
    Rk = pd.DataFrame(res, columns=["P", "C", "L", "Eval", "Tage", "Ausz_je_Versuch", "Funded_geplatzt", "Summe_2026"]).sort_values("Ausz_je_Versuch", ascending=False)
    print(f"  {konto_}:"); print(Rk.head(6).round(2).to_string(index=False))
