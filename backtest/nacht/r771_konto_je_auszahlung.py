#!/usr/bin/env python3
# r771: "Bei jeder Auszahlung ein Konto dazukaufen" - nur FTMO, selbstfinanziert, finaler Plan r770 (USDJPY Monatsletzter 3 %, im Tag zuerst), Skalierung linear.
# r750-Flotte steigt hoechstens eine Stufe je Auszahlungstag auf (wenn die Kasse die Gebuehr traegt) -> Stufen 1,2,3,... = je Auszahlung +1 Konto.
#   bisher: 1 -> 4 (bei der ersten Auszahlung 3 dazu) | je Auszahlung +1 bis 4 | je Auszahlung +1 bis FTMO-Gesamtgrenze 2 Mio. (bis 20 Konten, falls FTMO mehr als 400K erlaubt)
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
_s = open("nacht/r770b_investor_daten_final.py").read()
exec(compile(_s[:_s.index('if __name__ == "__main__":')], "r770b_teil", "exec"))      # TAGE, fl, kennz, MEIL, TN, KALP, KAL, dat
fl["ZIEL"] = 2e6
VAR = {"bisher: 1 -> 4 bei 1. Auszahlung": [[("FTMO", 1)], [("FTMO", 4)]],
       "je Auszahlung +1 Konto bis 4": [[("FTMO", k)] for k in range(1, 5)],
       "je Auszahlung +1 Konto bis 2 Mio. (20)": [[("FTMO", k)] for k in range(1, 21)]}


def job2(arg):
    nm, seed, n = arg
    fl["STUFEN"] = VAR[nm]; rng = np.random.default_rng(seed); nb = int(np.ceil(TN / 20)); out = []
    for _ in range(n):
        st_ = rng.integers(0, len(KAL) - 20, nb)
        out.append(kennz(fl["flotte"]([TAGE[a + i] for a in st_ for i in range(20)][:TN], KALP, "selbst"), 0))
    return out


if __name__ == "__main__":
    LOG = []
    def p(*a):
        s_ = " ".join(str(x) for x in a); print(s_, flush=True); LOG.append(s_)
    rows, ist_rows = [], []
    for nm in VAR:
        fl["STUFEN"] = VAR[nm]
        for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
            r_ = fl["flotte"](TAGE[i0:], list(KAL[i0:]), "selbst")
            V = pd.DataFrame(r_["V"], columns=["Kasse", "Konten", "Funded", "Netto_Tag"], index=dat[i0:]); jm = V.Netto_Tag.groupby(V.index.to_period("M")).sum()
            z4 = int(np.argmax(V.Funded.values >= 4e5)) if (V.Funded.values >= 4e5).any() else None
            z1 = int(np.argmax(V.Funded.values >= 1e6)) if (V.Funded.values >= 1e6).any() else None
            ist_rows.append(dict(Variante=nm, Start=ab, Kasse=round(r_["netto"]), letzte_12_Monate=round(jm.iloc[-12:].mean()), Funded_Ende=round(V.Funded.iloc[-1]),
                                 Konten=r_["konten"], verloren=r_["geplatzt"], ab_400K=str(V.index[z4].date()) if z4 is not None else "-", ab_1Mio=str(V.index[z1].date()) if z1 is not None else "-"))
        with Pool(4) as pool:
            R = [x for t in pool.map(job2, [(nm, 7710 + k, 150) for k in range(4)]) for x in t]
        fu = np.array([r["fu_m"] for r in R]); ks = np.array([r["ks_m"] for r in R]); me = np.array([r["meil"] for r in R], dtype=float); me[me < 0] = np.nan
        l6 = np.array([r["letzte6"] for r in R]); gp = np.array([r["geplatzt"] for r in R]); ko = np.array([r["konten"] for r in R])
        def mm(k):
            sh = np.mean(~np.isnan(me[:, k])); return f"{np.nanmedian(me[:, k]) / 21:.0f} M ({100 * sh:.0f} %)" if sh > 0 else "-"
        rows.append(dict(Variante=nm, Kasse_12M=round(np.median(ks[:, 11])), Kasse_24M=round(np.median(ks[:, 23])), Kasse_36M=round(np.median(ks[:, 35])),
                         Kasse_48M=round(np.median(ks[:, -1])), Kasse_48M_P5=round(np.quantile(ks[:, -1], .05)), je_Monat_nach_4J=round(np.median(l6)), je_Monat_nach_4J_P5=round(np.quantile(l6, .05)),
                         Funded_48M=round(np.median(fu[:, -1])), Konten_48M=np.median(ko), Kontoverluste=np.median(gp), bis_400K=mm(0), bis_1Mio=mm(1), bis_2Mio=mm(2)))
    pd.set_option("display.width", 280); M = pd.DataFrame(rows); I = pd.DataFrame(ist_rows)
    p("Monte-Carlo 48 Monate (600 Pfade, streng, selbstfinanziert, nur FTMO):"); p(M.to_string(index=False))
    p("\nEchter Verlauf:"); p(I.to_string(index=False))
    with pd.ExcelWriter("berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx", mode="a", if_sheet_exists="replace") as xw:
        M.to_excel(xw, sheet_name="Konto je Auszahlung MC", index=False); I.to_excel(xw, sheet_name="Konto je Auszahlung echt", index=False)
    open("nacht/r771_log.txt", "w").write("\n".join(LOG) + "\n")
