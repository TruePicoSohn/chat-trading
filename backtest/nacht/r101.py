# Runde 101: Paket VON GRUND AUF nur mit 2021-2023 bauen (kompletter Walk-Forward des Auswahlverfahrens), Bewertung 2024-09/2026.
# Kandidaten: r91 Auswahl A (alle Einstiege 1m-4h, alle Filter/Konfluenzen, 2021-23: >= 100 Trades, PF >= 1,3, 2022 und 2023 je >= 1,2)
# + die 17 bisherigen Bots (nur wenn sie 2021-23 die gleiche Regel erfuellen) + Monatswende MNQ/MES.
# Vorauswahl je Markt: beste 150 nach t-Wert der Tages-$ 2021-23, max. 2 je Einstiegs-Familie. Dann gierig nach t-Wert 2021-23 (Verbesserung >= 0,1).
# Aufruf: python nacht/r101.py [echt|zufall]
import sys, io, contextlib, pickle, glob, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
art = sys.argv[1] if len(sys.argv) > 1 else "echt"
TI = pd.DatetimeIndex(tage_idx); G24 = np.searchsorted(TI, pd.Timestamp("2024-01-01")); T24 = pd.Timestamp("2024-01-01", tz="UTC").timestamp()
JG = lambda y: (pd.Timestamp(f"{y}-01-01", tz="UTC").timestamp(), pd.Timestamp(f"{y + 1}-01-01", tz="UTC").timestamp())
def regel_a(df):
    R = df.R.to_numpy(); t = df.t_aus.to_numpy(); a = t < T24
    p = [scalp.pf(R[(t >= JG(y)[0]) & (t < JG(y)[1])]) if ((t >= JG(y)[0]) & (t < JG(y)[1])).sum() >= 5 else 0 for y in (2022, 2023)]
    return a.sum() >= 30 and scalp.pf(R[a]) >= 1.3 and min(p) >= 1.2
KAND = {}
for m_ in ("MGC", "MNQ", "ES", "MCL"):
    f = f"nacht/r91_{m_}{'_zufall' if art == 'zufall' else ''}_trA.pkl"
    try: SC = pickle.load(open(f, "rb"))
    except FileNotFoundError: print("fehlt", f); continue
    for (mm, name), df in SC.items(): KAND[(mm, "r91: " + name[5:])] = df.dropna()
if art == "echt":
    B = pickle.load(open("nacht/r92_bots.pkl", "rb"))
    for k, g in B.items():
        if regel_a(g): KAND[(k[0], "Bot: " + k[2])] = g[["t_ein", "t_aus", "R", "stop"]]
import os
if os.environ.get("EINFACH") == "1":       # nur einfache Regeln: hoechstens 1 Filter, keine Konfluenz
    def einfach(k):
        if k[1].startswith("Bot: "): return True
        teile = k[1][5:].split(" | ")
        return len(teile) == 3 and " + " not in teile[1] and not teile[1].startswith("Konfluenz")
    KAND = {k: v for k, v in KAND.items() if einfach(k)}
print(art, "Kandidaten gesamt:", len(KAND), flush=True)
# Vorauswahl
vor = []
for m_ in ("MGC", "MNQ", "ES", "MCL"):
    L = []
    for k, df in KAND.items():
        if k[0] != m_: continue
        x = tage_usd(df, m_); L.append((tstat(x[:G24]), k))
    L.sort(reverse=True); fam = {}
    for ts_, k in L:
        f_ = k[1].split(" | ")[0]
        if fam.get(f_, 0) >= 2: continue
        fam[f_] = fam.get(f_, 0) + 1; vor.append(k)
        if sum(1 for q in vor if q[0] == m_) >= 150: break
print("Vorauswahl:", len(vor), flush=True)
SEL = {m_: [] for m_ in ("MGC", "MNQ", "ES", "MCL")}; DT = {m_: np.zeros(len(tage_idx)) for m_ in SEL}; genutzt = set(); log = []
for schritt in range(25):
    ges = sum(DT.values()); best = (tstat(ges[:G24]) + 0.1, None, None)
    for k in vor:
        f_ = (k[0], k[1].split(" | ")[0])
        if f_ in genutzt: continue
        dn = tage_usd(blocke(SEL[k[0]] + [KAND[k]]), k[0]); ts_ = tstat((ges - DT[k[0]] + dn)[:G24])
        if ts_ > best[0]: best = (ts_, k, dn)
    if best[1] is None: break
    k = best[1]; SEL[k[0]].append(KAND[k]); DT[k[0]] = best[2]; genutzt.add((k[0], k[1].split(" | ")[0])); tot = sum(DT.values())
    log.append((k[0], k[1][:90], round(best[0], 2), round(tstat(tot[G24:]), 2), round(tot[G24:].sum())))
    print("   +", log[-1], flush=True)
tot = sum(DT.values())
print(f"\nPaket ({len(log)} Bots, nur 2021-23 gewaehlt): 2021-23 t {tstat(tot[:G24]):.2f} ({tot[:G24].sum():,.0f} $) | 2024-26 UNGESEHEN t {tstat(tot[G24:]):.2f} ({tot[G24:].sum():,.0f} $)")
pol = POL["dynamisch 15 % / 8 %"]
TR = pd.concat([blocke(v).assign(m=m_) for m_, v in SEL.items() if v]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
globals()["DAYS"] = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx][G24:]
for firma in ("Lucid", "MFFU"):
    ss = range(0, len(DAYS) - 300, 5); res = [konto_ev(s, pol, firma, eval_max=150, fund_tage=150) for s in ss]; st = np.array([r[0] for r in res])
    erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
    print(f"   {firma} ab 2024 (ungesehen): bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} | 1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f} | Ø je Konto {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $")
pickle.dump(dict(SEL=SEL, log=log), open(f"nacht/r101_{art}{'_einfach' if os.environ.get('EINFACH') == '1' else ''}.pkl", "wb"))
