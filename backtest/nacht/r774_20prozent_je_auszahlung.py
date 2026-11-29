#!/usr/bin/env python3
# r774: "je Auszahlung 20 % ins Live-Konto" - FTMO Szenario A (finaler Plan r770, selbstfinanziert, Skalierung linear) laeuft immer weiter;
# 20 % jeder FTMO-Auszahlung gehen ins Live-Konto, 80 % behaeltst du; Live-Gewinne bleiben im Konto (Zinseszins, Risiko in % vom Kontostand).
# V1: ab der ersten Auszahlung | V2: erst 100.000 $ netto sammeln -> 100K ins Live-Konto, danach 20 % je Auszahlung. Gleiche Pfade wie r772/r773.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
_s = open("nacht/r772_prop_dann_live.py").read()
exec(compile(_s[:_s.rindex('if __name__ == "__main__":')], "r772_teil", "exec"))     # TAGE, fl, RET, KAL, dat, KALP, TN, ZIEL_NETTO
ANT = 0.20; FAK = (1.0, 0.5); VAR = ("V1 ab 1. Auszahlung", "V2 erst 100K, dann je Auszahlung")


def rechne(V, ret, var, f):
    ks = V[:, 0]; nt = V[:, 3]; n = len(V)
    if var.startswith("V1"):
        t0 = int(np.argmax(nt > 0)) if (nt > 0).any() else None; seed = 0.0
    else:
        t0 = int(np.argmax(ks >= ZIEL_NETTO)) if (ks >= ZIEL_NETTO).any() else None; seed = ZIEL_NETTO
    E = np.zeros(n); bar = ks.copy()
    if t0 is None: return t0, E, bar, 0.0
    e = 0.0; b = ks[t0 - 1] if t0 > 0 else 0.0
    if seed:
        e = seed; b = ks[t0] - seed
    else:
        e = ANT * max(nt[t0], 0.0); b = b + nt[t0] - ANT * max(nt[t0], 0.0)
    E[t0] = e; bar[t0] = b
    for t in range(t0 + 1, n):
        e *= (1 + f * ret[t]); ein = max(nt[t], 0.0)
        e += ANT * ein; b += nt[t] - ANT * ein
        E[t] = e; bar[t] = b
    g = np.cumprod(1 + f * ret[t0 + 1:]); dd = float(np.max(1 - g / np.maximum.accumulate(g))) if len(g) else 0.0
    return t0, E, bar, dd


def job(arg):
    seed, nn = arg
    rng = np.random.default_rng(seed); nb = int(np.ceil(TN / 20)); res = []; mon = np.arange(21, TN + 1, 21) - 1
    for _ in range(nn):
        st_ = rng.integers(0, len(KAL) - 20, nb); idx = np.array([a + i for a in st_ for i in range(20)][:TN])
        V = fl["flotte"]([TAGE[i] for i in idx], KALP, "selbst")["V"]; d = {}
        for v in VAR:
            for f in FAK:
                t0, E, bar, dd = rechne(V, RET[idx], v, f); d[(v, f)] = (E[mon], bar[mon], dd, t0)
        res.append(d)
    return res


if __name__ == "__main__":
    LOG = []
    def p(*a):
        s_ = " ".join(str(x) for x in a); print(s_, flush=True); LOG.append(s_)
    with Pool(4) as pool:
        R = [x for t in pool.map(job, [(7720 + k, 150) for k in range(4)]) for x in t]
    rows = []
    for v in VAR:
        for f in FAK:
            E = np.array([r[(v, f)][0] for r in R]); B = np.array([r[(v, f)][1] for r in R]); D = np.array([r[(v, f)][2] for r in R])
            T0 = np.array([np.nan if r[(v, f)][3] is None else r[(v, f)][3] for r in R], dtype=float)
            dB = np.diff(B, axis=1, prepend=0.0)
            rows.append(dict(Variante=v, Live_Risiko=f"x{f}".replace(".", ","), Live_Start_Monat=round(np.nanmedian(T0) / 21, 1),
                             fuer_dich_je_Monat_Jahr2=round(np.median(dB[:, 12:24].mean(axis=1))), fuer_dich_je_Monat_Jahr3=round(np.median(dB[:, 24:36].mean(axis=1))),
                             fuer_dich_je_Monat_Jahr4=round(np.median(dB[:, 36:48].mean(axis=1))),
                             Live_Konto_24M=round(np.median(E[:, 23])), Live_Konto_36M=round(np.median(E[:, 35])), Live_Konto_48M=round(np.median(E[:, -1])),
                             Live_Konto_48M_P5=round(np.quantile(E[:, -1], .05)), Live_Konto_48M_P95=round(np.quantile(E[:, -1], .95)),
                             bar_behalten_48M=round(np.median(B[:, -1])), Vermoegen_48M=round(np.median(E[:, -1] + B[:, -1])),
                             Live_Rueckgang_Median=f"{100 * np.median(D):.0f} %", Live_Rueckgang_P95=f"{100 * np.quantile(D, .95):.0f} %"))
    M = pd.DataFrame(rows); pd.set_option("display.width", 300)
    p("Monte-Carlo 48 Monate (600 Pfade wie r772/r773): 20 % jeder FTMO-Auszahlung ins Live-Konto, 80 % fuer dich, Live-Gewinne bleiben drin")
    p(M.to_string(index=False))
    ist = []
    for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
        V = fl["flotte"](TAGE[i0:], list(KAL[i0:]), "selbst")["V"]
        for v in VAR:
            for f in FAK:
                t0, E, bar, dd = rechne(V, RET[i0:], v, f)
                bm = pd.Series(np.diff(bar, prepend=0.0), index=dat[i0:]).groupby(dat[i0:].to_period("M")).sum()
                ist.append(dict(Start=ab, Variante=v, Live_Risiko=f"x{f}".replace(".", ","), Live_ab=str(dat[i0 + t0].date()) if t0 is not None else "-",
                                Live_Konto_Ende=round(E[-1]), bar_behalten=round(bar[-1]), fuer_dich_je_Monat_letzte_12=round(bm.iloc[-12:].mean()),
                                Vermoegen=round(E[-1] + bar[-1]), Live_Rueckgang=f"{100 * dd:.0f} %"))
    I = pd.DataFrame(ist); p("\nEchter Verlauf bis 11/2026:"); p(I.to_string(index=False))
    with pd.ExcelWriter("berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx", mode="a", if_sheet_exists="replace") as xw:
        M.to_excel(xw, sheet_name="20 % je Auszahlung MC", index=False); I.to_excel(xw, sheet_name="20 % je Auszahlung echt", index=False)
    open("nacht/r774_log.txt", "w").write("\n".join(LOG) + "\n")
