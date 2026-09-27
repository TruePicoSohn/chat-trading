# Runde 229: SCHNELLSTE AUSZAHLUNG - alles kreuz und quer verbinden. LucidFlex 50K und 150K, echte Regeln (wie r222).
# Kennzahlen je Start (jeder 3. Handelstag): Handelstage bis zur ERSTEN Auszahlung (inkl. Neustarts nach geplatzter Eval/Funded, Gebuehr je Eval),
# Anteil erste Auszahlung <= 30 / <= 60 Handelstage, Netto 12 Monate. Auswahl: Starts 10/2021-09/2024; Test: Starts 10/2024-03/2026 (Horizont bis 09/2026).
# Bausteine: P ORB Pro, B ORB 09:30, C ORB 10:00, L London (auch mit Nachkauf), I Tages-IFVG, M Monatswechsel (mit Netting/Uhrzeiten);
#            HG Holy Grail, LW Larry Williams, NA Noise-Area, K Level-Kette, VP Volumenprofil-Sweep (als Tagessummen addiert, ohne Netting = Naeherung).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools, time
src = open("nacht/r222.py").read(); exec(src.split("PAR = {")[0])                     # Bausteine + serie() aus r222
E18 = pd.read_pickle("nacht/r218_trades.pkl")
ADD = {"HG": HGdays,
       "LW": pd.DataFrame(E18["N4 LW-Breakout k0.75 mit Stop = Eroeffnung Ziel 2R [alle]"], columns=["dt", "usd"]).groupby("dt").usd.sum(),
       "NA": pd.DataFrame(E18["N1 Noise-Area N14 alle 30min Stop Grenze"], columns=["dt", "usd"]).groupby("dt").usd.sum()}
# K: Level-Kette Vortag Globex -> 5m-FVG -> 1m-IFVG, Fortsetzung, RTH, Stop Struktur, Ziel 2R (r224)
s224 = open("nacht/r224.py").read(); ns = {}
exec(s224.split("\npf = lambda")[0], ns)
mst, men, mh, ml, ms_ = (lambda tf: (lambda k: (lambda st: (st, np.r_[st[1:], len(k)], np.maximum.reduceat(ns["H"], st), np.minimum.reduceat(ns["L"], st), ns["SES"][st]))(np.flatnonzero(np.r_[True, (k[1:] != k[:-1]) | (ns["SES"][1:] != ns["SES"][:-1])])))(ns["LM"] // tf))(5)
sigK = ns["kette"](ns["O"], ns["H"], ns["L"], ns["C"], ns["MI"], ns["SES"], mst, men, mh, ml, ms_, ns["PGH"], ns["PGL"], 1, 2, 0)
kk = []
for (i, dr, sl, lev) in sigK:
    e = ns["O"][i] + dr * 0.25; dist = abs(e - sl)
    if 4 <= dist <= 150:
        u = ns["aus"](ns["O"], ns["H"], ns["L"], ns["MI"], i, dr, sl, e + dr * 2 * dist)
        if u == u: kk.append((ns["sdate"][ns["SES"][i]], u))
ADD["K"] = pd.DataFrame(kk, columns=["dt", "usd"]).groupby("dt").usd.sum()

# VP: Volumenprofil Vortag RTH, Sweep an VAH/VAL + 3m-MSS, RTH, Stop fest 30, raus 16:00 (r225a)
s225 = open("nacht/r225a.py").read(); nv = {}
exec(s225.split("\npf = lambda")[0], nv)
stv, env_, lov, lhv, llv, lcv, lsv, lmiv = nv["ltf"](3)
HIv, LOv = nv["LEV"]["VP Vortag RTH VAH/VAL"]
sigV = nv["signale"](stv, env_, lov, lhv, llv, lcv, lsv, lmiv, HIv, LOv, 4, 2)
vv = []
for (i, dr, lev, ext) in sigV:
    if i >= len(nv["O"]): continue
    e = nv["O"][i] + dr * 0.25
    u = nv["aus"](nv["O"], nv["H"], nv["L"], nv["MI"], i, dr, e - dr * 30.0, 0.0)
    if u == u: vv.append((nv["sdate"][nv["SES"][i]], u))
ADD["VP"] = pd.DataFrame(vv, columns=["dt", "usd"]).groupby("dt").usd.sum()

# POC: Volumenprofil Vortag RTH, POC-Kette (Bruch -> 5m-FVG -> 1m-IFVG), London, Stop Struktur, raus 16:00, GEGEN-Richtung (r225b)
s225b = open("nacht/r225b.py").read(); npc = {}
exec(s225b.split("\npf = lambda")[0], npc)
k5 = npc["LM"] // 5; st5 = np.flatnonzero(np.r_[True, (k5[1:] != k5[:-1]) | (npc["SES"][1:] != npc["SES"][:-1])]); en5 = np.r_[st5[1:], len(k5)]
HIp, LOp = npc["LEV"]["VP Vortag RTH POC (+-0)"]
sigP = npc["kette"](npc["O"], npc["H"], npc["L"], npc["C"], npc["MI"], npc["SES"], st5, en5, np.maximum.reduceat(npc["H"], st5), np.minimum.reduceat(npc["L"], st5), npc["SES"][st5], HIp, LOp, 1, 1, 0)
pp = []
for (i, dr, sl, lev) in sigP:
    e = npc["O"][i] + dr * 0.25; dist = abs(e - sl)
    if 4 <= dist <= 150:
        u = npc["aus"](npc["O"], npc["H"], npc["L"], npc["MI"], i, -dr, e + dr * dist, 0.0)
        if u == u: pp.append((npc["sdate"][npc["SES"][i]], u))
ADD["POC"] = pd.DataFrame(pp, columns=["dt", "usd"]).groupby("dt").usd.sum()
ADDA = {k: v.reindex(TAGE).fillna(0).to_numpy() for k, v in ADD.items()}
print({k: (round(float(v[v != 0].sum())), int((v != 0).sum())) for k, v in ADDA.items()}, flush=True)
PAR = {"50K": dict(ziel=3000, dd=2000, gtag=150, cap=2000, fee=150), "150K": dict(ziel=9000, dd=4500, gtag=250, cap=3000, fee=300)}
def geschaeft(pe, te, pf_, tf_, s0, horiz, P_):
    n = s0; ende = min(s0 + horiz, len(TAGE)); netto = 0.0; erste = -1
    while n < ende:
        netto -= P_["fee"]; bal = peak = 0.0; tage = 0; maxtag = 0.0; ok = False
        while n < ende:
            if bal + te[n] <= peak - P_["dd"]: n += 1; break
            bal += pe[n]; peak = max(peak, bal); n += 1
            if pe[n - 1] != 0: tage += 1; maxtag = max(maxtag, pe[n - 1])
            if bal >= P_["ziel"] and tage >= 2 and maxtag <= 0.5 * bal: ok = True; break
        if not ok: continue
        bal = peak = 0.0; gt = 0; zyk = 0.0; na = 0
        while n < ende:
            if bal + tf_[n] <= min(peak - P_["dd"], 100.0): n += 1; break
            bal += pf_[n]; zyk += pf_[n]; peak = max(peak, bal); gt += pf_[n] >= P_["gtag"]; n += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500:
                b_ = min(0.5 * bal, P_["cap"]); netto += 0.9 * b_; bal -= b_; gt = 0; zyk = 0.0; na += 1
                if erste < 0: erste = n - s0
                if na >= 5: break
    return netto, (erste if erste >= 0 else 999)
lern_st = [i for i in range(0, len(TAGE), 3) if TAGE[i] <= "2024-09-30"]
test_st = [i for i in range(0, len(TAGE), 3) if "2024-10-01" <= TAGE[i] <= "2026-03-31"]
def bewert(se, sf, starts, P_):
    X = np.array([geschaeft(se[0], se[1], sf[0], sf[1], s, 250, P_) for s in starts])
    t = X[:, 1]; return dict(Netto12M=X[:, 0].mean(), Median_Tage=np.median(t), P30=(t <= 30).mean(), P60=(t <= 60).mean(), P120=(t <= 120).mean())
def serie2(k):
    p, t = serie({s: q for s, q in k.items() if s in ("P", "C", "L", "B", "I", "M")} | {"HG": 0})
    for s in ("HG", "LW", "NA", "K", "VP", "POC"):
        if k.get(s, 0): a = ADDA[s] * k[s]; p = p + a; t = t + np.minimum(a, 0)
    return p, t
def name(k):
    f = lambda q: (f"{q[0]}" + (f"+{q[1]}@{q[2]}" if q[1] else "")) if isinstance(q, tuple) else str(q)
    return " ".join(f"{s}{f(q)}" for s, q in k.items() if (q[0] if isinstance(q, tuple) else q))
RAUM = dict(P=[(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (1, 2, 45), (2, 2, 45), (2, 3, 45)], C=[0, 1, 2, 3], L=[(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 2, 45), (2, 2, 45)],
            B=[0, 1, 2], I=[0, 1, 2, 3], M=[0, 1], HG=[0, 1, 2], LW=[0, 1, 2], NA=[0, 1], K=[0, 1, 2], VP=[0, 1, 2], POC=[0, 1, 2])
rng = np.random.default_rng(7); SER = {}; t0 = time.time()
def hole(k):
    key = name(k)
    if key not in SER: SER[key] = (k, serie2(k))
    return SER[key]
for _ in range(1200):
    k = {s: v[rng.integers(len(v))] for s, v in RAUM.items()}; hole(k)
print(f"{len(SER)} Zufalls-Aufstellungen in {time.time() - t0:.0f}s", flush=True)
for konto_, P_ in PAR.items():
    print(f"\n################ {konto_}", flush=True)
    res = []
    for key, (k, se) in SER.items():
        m = bewert(se, se, lern_st, P_); res.append((key, m))
    # lokale Suche um die besten 15 (nach P60, dann Median-Tage)
    score = lambda m: (m["P60"], -m["Median_Tage"], m["Netto12M"])
    res.sort(key=lambda x: score(x[1]), reverse=True)
    for key, _ in res[:15]:
        k0 = SER[key][0]
        for s, vals in RAUM.items():
            for v in vals:
                k2 = dict(k0); k2[s] = v; kk2, se2 = hole(k2)
                res.append((name(k2), bewert(se2, se2, lern_st, P_)))
    dedup = {}
    for key, m in res: dedup[key] = m
    R = pd.DataFrame([dict(Aufstellung=k, **m) for k, m in dedup.items()]).sort_values(["P60", "Median_Tage"], ascending=[False, True])
    R.to_csv(f"nacht/r229_{konto_}.csv", index=False)
    print("Top 10 nach Chance auf erste Auszahlung <= 60 Handelstage (Lernen):"); print(R.head(10).round(2).to_string(index=False))
    # getrennte Eval/Funded aus den Top 20
    top = list(R.Aufstellung[:20]); best = []
    for a, b in itertools.product(top, top):
        m = bewert(SER[a][1], SER[b][1], lern_st, P_); best.append((a, b, m))
    best.sort(key=lambda x: score(x[2]), reverse=True)
    a, b, m = best[0]
    print(f"\nBESTE getrennt: Eval [{a}] / Funded [{b}]: " + " | ".join(f"{kk} {v:.2f}" for kk, v in m.items()))
    ref = {"ORB Pro 2": dict(P=(2, 0, 0)), "Kombi P2 C1 L2": dict(P=(2, 0, 0), C=1, L=(2, 0, 0)),
           "150K-Alles r222": dict(P=(3, 0, 0), C=2, L=(2, 2, 45), B=1, I=2, HG=1)}
    print("\nTEST (Starts 10/2024-03/2026, ungesehen fuer die Auswahl):")
    for nm, (ke, kf) in [("BESTE gleich", (R.Aufstellung.iloc[0], R.Aufstellung.iloc[0])), ("BESTE getrennt", (a, b))] + [(n_, (name(k_), name(k_))) for n_, k_ in ref.items()]:
        for kx in (ke, kf):
            if kx not in SER: hole([v[0] for v in SER.values() if name(v[0]) == kx][0] if False else {**{s: (RAUM[s][0]) for s in RAUM}, **ref[nm]} if nm in ref else None)
        se = SER[ke][1] if ke in SER else hole(ref[nm])[1]; sf = SER[kf][1] if kf in SER else se
        ml = bewert(se, sf, lern_st, P_); mt = bewert(se, sf, test_st, P_)
        print(f"  {nm:16s} [{ke}{' / ' + kf if kf != ke else ''}]\n      Lernen: Median {ml['Median_Tage']:.0f} Tage, <=30T {ml['P30']:.0%}, <=60T {ml['P60']:.0%}, Netto12M {ml['Netto12M']:,.0f} $"
              f" | TEST: Median {mt['Median_Tage']:.0f} Tage, <=30T {mt['P30']:.0%}, <=60T {mt['P60']:.0%}, Netto12M {mt['Netto12M']:,.0f} $")
