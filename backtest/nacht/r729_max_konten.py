# r729: Nutzer: "wenn 4 Mio. nicht das Ziel waere - was waere max. moeglich mit max. Konten?" Beschreibend: r728-Flotte ohne 4-Mio.-Grenze,
# weitere Anbieter (Platzhalter, je 4 Konten, FTMO-artige Regeln, 600 $) bis 100 Konten; FTMO-Skalierungsplan bis 2 Mio.; Langzeit 2021-2026, 48 Monate, selbstfinanziert/Investor.
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
src = open("nacht/r728_skalierung_4mio.py").read(); m = {"__name__": "modul"}; exec(src[:src.index('if __name__ == "__main__":')], m)
ANB, STUFEN = m["ANB"], m["STUFEN"]
for k in range(7, 22):                                    # weitere Platzhalter G.. bis 100 Konten
    nm = f"Weiterer Anbieter {k}"; ANB[nm] = dict(z1=0.10, z2=0.05, tage=4, geb=600.0, erst=False, max=4); STUFEN.append(STUFEN[-1] + [(nm, 4)])
m["ZIEL"] = 1e12
def flotte2(tage, kal, plan):
    r = m["flotte"](tage, kal, plan); return r
def job(arg):
    tage, plan, n, seed = arg; rng = np.random.default_rng(seed); kal = np.arange(1008) * 7.0 / 5.0; out = []
    for _ in range(n):
        r = m["flotte"](m["pfad"](tage, 1008, rng), kal, plan); V = r["V"]
        out.append(dict(funded=V[::21, 2].copy(), kasse=V[::21, 0].copy(), konten=V[::21, 1].copy(), mon=np.array([V[i * 21:(i + 1) * 21, 3].sum() for i in range(48)]),
                        geplatzt=r["geplatzt"], investor=r["investor"]))
    return plan, out
if __name__ == "__main__":
    m27 = {"__name__": "modul"}; s27 = open("nacht/r727_ftmo_investor.py").read(); s27 = s27[:s27.index("rng = np.random.default_rng(727)")]
    with contextlib.redirect_stdout(io.StringIO()): exec(s27, m27)
    tg = m27["VAR"]["NAS100 + Gold ueber Nacht (R 1.250)"]
    with Pool(4) as p: teile = p.map(job, [(tg, plan, 100, 7290 + 10 * i + j) for i, plan in enumerate(("selbst", "investor")) for j in range(4)])
    MC = {}
    for plan, R in teile: MC.setdefault(plan, []).extend(R)
    print(f"Stufen bis {sum(n for _, n in STUFEN[-1])} Konten bei {len(STUFEN[-1])} Anbietern (davon {len(STUFEN[-1]) - 3} Platzhalter)")
    for plan, R in MC.items():
        fu = np.array([r["funded"] for r in R]); ks = np.array([r["kasse"] for r in R]); ko = np.array([r["konten"] for r in R]); mon = np.array([r["mon"] for r in R])
        def bis(z): t = [np.argmax(f >= z) + 1 if (f >= z).any() else None for f in fu]; ok = [x for x in t if x]; return (np.median(ok) if ok else np.nan, 100 * len(ok) / len(t))
        print(f"\n{plan}: " + ", ".join(f"{z/1e6:.0f} Mio. in {bis(z)[0]:.0f} M. ({bis(z)[1]:.0f} %)" for z in (4e6, 6e6, 8e6, 1e7)))
        for mo in (12, 24, 36, 48):
            print(f"  Monat {mo}: Konten {np.median(ko[:, mo-1]):.0f}, freigegeben {np.median(fu[:, mo-1])/1e6:.1f} Mio. $, Kasse {np.median(ks[:, mo-1]):,.0f} $ (5 % {np.quantile(ks[:, mo-1], .05):,.0f}), "
                  f"Ertrag dieser Monat (Mittel der letzten 6) {np.median(mon[:, max(0, mo-6):mo].mean(axis=1)):,.0f} $")
        print(f"  Kontoverluste 48 M.: Median {np.median([r['geplatzt'] for r in R]):.0f}; Startgeld Median {np.median([r['investor'] for r in R]):,.0f} (95 % {np.quantile([r['investor'] for r in R], .95):,.0f})")
