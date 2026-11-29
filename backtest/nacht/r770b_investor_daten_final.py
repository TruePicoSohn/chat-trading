#!/usr/bin/env python3
# r770b_investor_daten_final.py = automatische Kopie von r767_investor_daten.py (r770): USDJPY nur Monatsletzter, 3 % Risiko (3.000 $), im Tag ZUERST (chronologisch, r769). Sonst unveraendert.
# r767: Zahlen fuers Investor-PDF ohne Ziel-Deckel, maximale Skalierung, alle 4 Systeme (Einsaetze wie r766: 1.250 / 625 je Teil / 625 / 1.500).
# Flotte/Konto aus r750, Skalierung vorsichtig linear (+25.000 $ je Stufe, r766b), ZIEL ohne Deckel.
# Szenario A: nur FTMO (1 -> 4 Konten, Skalierung bis 2 Mio. ueber alle FTMO-Konten). Szenario B: r750-Stufen (FTMO 4, The5ers 1, Blue Guardian 4, weitere Anbieter A-H je 4).
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
g = {"__name__": "modul"}; s = open("nacht/r765_mehr_gold_usdjpy.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("rows = []")], g)
KAL, dat, nas1, gold1, btc1, uME = (g[k] for k in ("KAL", "dat", "nas1", "gold1", "btc1", "uME"))
R_I, R_G, R_B, R_U = 1250, 1250, 625, 3000
TAGE = [[(u * R_U, r * R_U) for u, r in j] + [(u * R_G, r * R_G) for u, r in gg] + [(u * R_I, r * R_I) for u, r in n] + [(u * R_B, r * R_B) for u, r in b]
        for gg, n, b, j in zip(gold1, nas1, btc1, uME)]   # r770: USDJPY zuerst (laeuft nachts vor allen anderen, r769)
s750 = open("nacht/r750_skalierung_cfd.py").read(); s750 = s750[:s750.index("def pfad")]
alt = "zuw = 0.25 * k.groesse"; assert s750.count(alt) == 1
fl = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(s750.replace(alt, "zuw = 25000.0"), fl)
fl["ZIEL"] = 1e15
ST_B = [list(x) for x in fl["STUFEN"]]; ST_A = ST_B[:2]
MEIL = [4e5, 1e6, 2e6, 4e6, 1e7]
TN = 1008; KALP = [int(i * 365 / 252) for i in range(TN)]


def kennz(r_, kal0):
    V = r_["V"]; fu = V[:, 2]; ks = V[:, 0]
    mon = np.arange(21, len(V) + 1, 21) - 1
    ms = [int(np.argmax(fu >= m)) if (fu >= m).any() else -1 for m in MEIL]
    return dict(fu_m=fu[mon], ks_m=ks[mon], meil=ms, netto=ks[-1], investor=max(0.0, -ks.min()), geplatzt=r_["geplatzt"], konten=r_["konten"],
                letzte6=V[-126:, 3].sum() / 6, ftmo=r_["ftmo"], erstes=r_["erstes"])


def job(arg):
    szen, plan, seed, n = arg
    fl["STUFEN"] = ST_A if szen == "A" else ST_B
    rng = np.random.default_rng(seed); nb = int(np.ceil(TN / 20)); out = []
    for _ in range(n):
        st_ = rng.integers(0, len(KAL) - 20, nb)
        tg = [TAGE[a + i] for a in st_ for i in range(20)][:TN]
        out.append(kennz(fl["flotte"](tg, KALP, plan), 0))
    return out


if __name__ == "__main__":
    ERG = {"mc": {}, "ist": {}}
    for szen in ("A", "B"):
        for plan in ("selbst", "investor"):
            fl["STUFEN"] = ST_A if szen == "A" else ST_B
            for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
                r_ = fl["flotte"](TAGE[i0:], list(KAL[i0:]), plan)
                V = pd.DataFrame(r_["V"], columns=["Kasse", "Konten", "Funded", "Netto_Tag"], index=dat[i0:])
                ERG["ist"][(szen, plan, ab)] = dict(V=V, netto=r_["netto"], investor=max(0.0, -V.Kasse.min()), geplatzt=r_["geplatzt"], konten=r_["konten"])
                jm = V.Netto_Tag.groupby(V.index.to_period("M")).sum()
                print(f"IST {szen} {plan:8s} {ab}: Kasse {r_['netto']:>13,.0f} $ | letzte 12 M {jm.iloc[-12:].mean():>10,.0f} $/Monat | Funded Ende {V.Funded.iloc[-1]:>12,.0f} | "
                      f"Konten {r_['konten']} | Startgeld {max(0, -V.Kasse.min()):,.0f}", flush=True)
            with Pool(4) as pool:
                teile = pool.map(job, [(szen, plan, 7670 + 10 * k + (0 if szen == "A" else 1000) + (0 if plan == "selbst" else 500), 150) for k in range(4)])
            R = [x for t in teile for x in t]; ERG["mc"][(szen, plan)] = R
            fu = np.array([r["fu_m"] for r in R]); ks = np.array([r["ks_m"] for r in R]); me = np.array([r["meil"] for r in R], dtype=float); me[me < 0] = np.nan
            print(f"MC  {szen} {plan:8s}: Kasse 24M {np.median(ks[:, 23]):>12,.0f} | 48M {np.median(ks[:, -1]):>13,.0f} (5 %: {np.quantile(ks[:, -1], .05):,.0f}) | "
                  f"letzte 6 M {np.median([r['letzte6'] for r in R]):>10,.0f} $/Monat | Funded 48M {np.median(fu[:, -1]):>12,.0f} | Startgeld {np.median([r['investor'] for r in R]):,.0f} "
                  f"(95 %: {np.quantile([r['investor'] for r in R], .95):,.0f}) | Meilensteine Monate " +
                  " ".join(f"{int(m / 1e3)}k:{np.nanmedian(me[:, k]) / 21:.0f}({100 * np.mean(~np.isnan(me[:, k])):.0f}%)" for k, m in enumerate(MEIL)), flush=True)
    pickle.dump(ERG, open(SP + "r770.pkl", "wb"))
    print("gespeichert", SP + "r770.pkl")
