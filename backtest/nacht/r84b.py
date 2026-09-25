# Runde 84b (neue Checklisten-Ideen): Pakettest der r83-Kandidaten (Auswahl nur 01/2024-06/2025). Gierige Aufnahme zum 17er-Grundpaket nach t-Wert NUR in 01/2024-06/2025,
# Bewertung 07/2025-09/2026 (ungesehen) und rueckwaerts 2021-2023. Aufruf: python nacht/r83b.py echt|zufall
import sys, io, contextlib, glob, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
art = sys.argv[1]
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
TI = pd.DatetimeIndex(tage_idx); G24 = np.searchsorted(TI, pd.Timestamp("2024-01-01")); G257 = np.searchsorted(TI, pd.Timestamp("2025-07-01"))
SC = {}
for f in glob.glob("nacht/r84_*_zufall_tr.pkl" if art == "zufall" else "nacht/r84_[A-Z]*[A-Z]_tr.pkl"): SC.update(pickle.load(open(f, "rb")))
kand = [(k, v.dropna()) for k, v in SC.items()]
print(art, "Kandidaten (Auswahl 01/2024-06/2025):", len(kand), flush=True)
AUS = slice(G24, G257); TEST = slice(G257, None); ALT = slice(0, G24)
SEL = {m_: [BASE[m_]] for m_ in BASE}; DT = {m_: tage_usd(BASE[m_], m_) for m_ in BASE}; genutzt = set(); log = []
for schritt in range(20):
    ges = sum(DT.values()); best = (tstat(ges[AUS]) + 0.1, None, None, None)
    for k, v in kand:
        b = (k[0], k[1].split(" | ")[0])
        if b in genutzt: continue
        dn = tage_usd(blocke(SEL[k[0]] + [v]), k[0]); ts_ = tstat((ges - DT[k[0]] + dn)[AUS])
        if ts_ > best[0]: best = (ts_, k, v, dn)
    if best[1] is None: break
    k = best[1]; SEL[k[0]].append(best[2]); DT[k[0]] = best[3]; genutzt.add((k[0], k[1].split(" | ")[0]))
    tot = sum(DT.values()); log.append((k[0], k[1][5:95], round(best[0], 2), round(tstat(tot[TEST]), 2), round(tot[TEST].sum())))
    print("   +", log[-1], "(Auswahl-t, Test-t, Test-$)", flush=True)
b0 = sum(tage_usd(BASE[m_], m_) for m_ in BASE); tot = sum(DT.values())
for nm_, x in (("Basis 17", b0), (f"Basis + {len(log)} neue", tot)):
    print(f"{nm_:18s} Auswahl 01/24-06/25 t {tstat(x[AUS]):.2f} ({x[AUS].sum():,.0f} $) | TEST 07/25-09/26 t {tstat(x[TEST]):.2f} ({x[TEST].sum():,.0f} $) | rueckwaerts 2021-23 t {tstat(x[ALT]):.2f} ({x[ALT].sum():,.0f} $)")
pol = POL["dynamisch 15 % / 8 %"]
def propt(name, SELx):
    TR = pd.concat([blocke(v).assign(m=m_) for m_, v in SELx.items()]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    globals()["DAYS"] = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx][G257:]
    for firma in ("Lucid", "MFFU"):
        ss = range(0, len(DAYS) - 200, 5); res = [konto_ev(s, pol, firma, eval_max=100, fund_tage=100) for s in ss]; st = np.array([r[0] for r in res])
        ev_n, ev = kette(DAYS, pol, firma)
        print(f"{name:22s} {firma:5s} TEST 07/25-09/26 | bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} "
              f"| Ø je Konto (100 Tage funded) {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $ | 1 Konto ab 07/25: {ev_n} Evals, {sum(b for _, b in ev):,.0f} $", flush=True)
propt("17 Bots", {m_: [BASE[m_]] for m_ in BASE}); propt(f"17 + {len(log)} neue", SEL)
