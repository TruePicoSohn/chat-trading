# Runde 80: WALK-FORWARD. Gesamter Auswahlprozess nur mit 2021-2023: Kandidaten aus r75 (WF=1, strenge Regel auf 2022/2023), gierige Aufnahme
# nach t-Wert der Tage bis 2023. Danach Bewertung NUR auf 2024-09/2026 (ungesehen): Basis 17 Bots vs. Basis + WF-Auswahl, dazu Prop ab 2024.
import sys, io, contextlib, glob, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
G24 = np.searchsorted(pd.DatetimeIndex(tage_idx), pd.Timestamp("2024-01-01"))
SC = {}
for f in glob.glob("nacht/r75_*_day_wf_tr.pkl"): SC.update(pickle.load(open(f, "rb")))
kand = [(k, v.dropna()) for k, v in SC.items()]
print("WF-Kandidaten (strenge Regel nur auf 2021-2023):", len(kand), flush=True)
SEL = {m_: [BASE[m_]] for m_ in BASE}; DT = {m_: tage_usd(BASE[m_], m_) for m_ in BASE}; genutzt = set(); log = []
for schritt in range(20):
    ges = sum(DT.values()); best = (tstat(ges[:G24]) + 0.1, None, None, None)
    for k, v in kand:
        b = (k[0], k[1].split(" | ")[0])
        if b in genutzt: continue
        dn = tage_usd(blocke(SEL[k[0]] + [v]), k[0]); ts_ = tstat((ges - DT[k[0]] + dn)[:G24])
        if ts_ > best[0]: best = (ts_, k, v, dn)
    if best[1] is None: break
    k = best[1]; SEL[k[0]].append(best[2]); DT[k[0]] = best[3]; genutzt.add((k[0], k[1].split(" | ")[0]))
    tot = sum(DT.values()); log.append((k[0], k[1][5:95], round(best[0], 2), round(tstat(tot[G24:]), 2), round(tot[G24:].sum())))
    print("   +", log[-1], flush=True)
b0 = sum(tage_usd(BASE[m_], m_) for m_ in BASE); tot = sum(DT.values())
print(f"\nBasis 17:        2021-23 t {tstat(b0[:G24]):.2f} ({b0[:G24].sum():,.0f} $) | 2024-26 UNGESEHEN t {tstat(b0[G24:]):.2f} ({b0[G24:].sum():,.0f} $)")
print(f"Basis + WF ({len(log)}): 2021-23 t {tstat(tot[:G24]):.2f} ({tot[:G24].sum():,.0f} $) | 2024-26 UNGESEHEN t {tstat(tot[G24:]):.2f} ({tot[G24:].sum():,.0f} $)")
pol = POL["dynamisch 15 % / 8 %"]
def prop24(name, SELx):
    TR = pd.concat([blocke(v).assign(m=m_) for m_, v in SELx.items()]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    globals()["DAYS"] = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx][G24:]
    for firma in ("Lucid", "MFFU"):
        ss = range(0, len(DAYS) - 300, 5); res = [konto_ev(s, pol, firma, eval_max=150, fund_tage=150) for s in ss]; st = np.array([r[0] for r in res]); erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
        ev_n, ev = kette(DAYS, pol, firma)
        print(f"{name:28s} {firma:5s} 2024-26 | bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} | 1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f} "
              f"| Ø je Konto (bis 7 Mon. funded) {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $ | 1 Konto ab 2024: {ev_n} Evals, {sum(b for _, b in ev):,.0f} $", flush=True)
prop24("17 Bots", {m_: [BASE[m_]] for m_ in BASE})
prop24(f"17 + {len(log)} WF-Auswahl", SEL)
