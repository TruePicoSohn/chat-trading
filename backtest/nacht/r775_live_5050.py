#!/usr/bin/env python3
# r775: wie r774 (20 % jeder FTMO-Auszahlung ins Live-Konto, 80 % fuer dich), zusaetzlich Live-Konto 50/50:
# jeden Monat (21 Handelstage) wird die Haelfte des Live-Gewinns entnommen, die Haelfte bleibt (Verluste bleiben im Konto, Einzahlungen zaehlen nicht als Gewinn).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
_s = open("nacht/r772_prop_dann_live.py").read()
exec(compile(_s[:_s.rindex('if __name__ == "__main__":')], "r772_teil", "exec"))     # TAGE, fl, RET, KAL, dat, KALP, TN, ZIEL_NETTO
ANT, LIVE_RAUS = 0.20, 0.50; FAK = (1.0, 0.5); VAR = ("V2 erst 100K, dann je Auszahlung", "V1 ab 1. Auszahlung")


def rechne(V, ret, var, f):
    ks = V[:, 0]; nt = V[:, 3]; n = len(V)
    if var.startswith("V1"):
        t0 = int(np.argmax(nt > 0)) if (nt > 0).any() else None; seed = 0.0
    else:
        t0 = int(np.argmax(ks >= ZIEL_NETTO)) if (ks >= ZIEL_NETTO).any() else None; seed = ZIEL_NETTO
    E = np.zeros(n); prop = ks.copy(); lv = np.zeros(n)          # prop = fuer dich aus FTMO (kumuliert), lv = aus Live entnommen (kumuliert)
    if t0 is None: return t0, E, prop, lv
    if seed: e = seed; p_ = ks[t0] - seed
    else:
        p_ = (ks[t0 - 1] if t0 > 0 else 0.0) + nt[t0] - ANT * max(nt[t0], 0.0); e = ANT * max(nt[t0], 0.0)
    basis = e; l_ = 0.0; E[t0] = e; prop[t0] = p_
    for t in range(t0 + 1, n):
        e *= (1 + f * ret[t]); ein = max(nt[t], 0.0)
        e += ANT * ein; basis += ANT * ein; p_ += nt[t] - ANT * ein
        if (t - t0) % 21 == 0:
            g = e - basis
            if g > 0: l_ += LIVE_RAUS * g; e -= LIVE_RAUS * g
            basis = e
        E[t] = e; prop[t] = p_; lv[t] = l_
    return t0, E, prop, lv


def job(arg):
    seed, nn = arg
    rng = np.random.default_rng(seed); nb = int(np.ceil(TN / 20)); res = []; mon = np.arange(21, TN + 1, 21) - 1
    for _ in range(nn):
        st_ = rng.integers(0, len(KAL) - 20, nb); idx = np.array([a + i for a in st_ for i in range(20)][:TN])
        V = fl["flotte"]([TAGE[i] for i in idx], KALP, "selbst")["V"]; d = {}
        for v in VAR:
            for f in FAK:
                t0, E, pr, lv = rechne(V, RET[idx], v, f); d[(v, f)] = (E[mon], pr[mon], lv[mon])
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
            E = np.array([r[(v, f)][0] for r in R]); PR = np.array([r[(v, f)][1] for r in R]); LV = np.array([r[(v, f)][2] for r in R])
            dP = np.diff(PR, axis=1, prepend=0.0); dL = np.diff(LV, axis=1, prepend=0.0); dG = dP + dL
            def j(arr, a, b, q=.5): return round(np.quantile(arr[:, a:b].mean(axis=1), q))
            rows.append(dict(Variante=v, Live_Risiko=f"x{f}".replace(".", ","),
                             gesamt_je_Monat_J2=j(dG, 12, 24), gesamt_je_Monat_J3=j(dG, 24, 36), gesamt_je_Monat_J4=j(dG, 36, 48), gesamt_J4_P5=j(dG, 36, 48, .05), gesamt_J4_P95=j(dG, 36, 48, .95),
                             davon_FTMO_J4=j(dP, 36, 48), davon_Live_J4=j(dL, 36, 48),
                             Live_Konto_24M=round(np.median(E[:, 23])), Live_Konto_48M=round(np.median(E[:, -1])), Live_Konto_48M_P5=round(np.quantile(E[:, -1], .05)),
                             entnommen_gesamt_48M=round(np.median(PR[:, -1] + LV[:, -1]))))
    M = pd.DataFrame(rows); pd.set_option("display.width", 300)
    p("Monte-Carlo 48 Monate (600 Pfade wie r772-r774): FTMO 80 % fuer dich / 20 % ins Live-Konto; Live-Gewinn monatlich 50 % raus / 50 % bleibt")
    p(M.to_string(index=False))
    ist = []
    for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
        V = fl["flotte"](TAGE[i0:], list(KAL[i0:]), "selbst")["V"]
        for v in VAR:
            for f in FAK:
                t0, E, pr, lv = rechne(V, RET[i0:], v, f)
                gm = pd.Series(np.diff(pr + lv, prepend=0.0), index=dat[i0:]).groupby(dat[i0:].to_period("M")).sum()
                lm = pd.Series(np.diff(lv, prepend=0.0), index=dat[i0:]).groupby(dat[i0:].to_period("M")).sum()
                ist.append(dict(Start=ab, Variante=v, Live_Risiko=f"x{f}".replace(".", ","), gesamt_je_Monat_letzte_12=round(gm.iloc[-12:].mean()),
                                davon_Live_letzte_12=round(lm.iloc[-12:].mean()), Live_Konto_Ende=round(E[-1]), entnommen_gesamt=round(pr[-1] + lv[-1])))
    I = pd.DataFrame(ist); p("\nEchter Verlauf bis 11/2026:"); p(I.to_string(index=False))
    with pd.ExcelWriter("berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx", mode="a", if_sheet_exists="replace") as xw:
        M.to_excel(xw, sheet_name="Live 50-50 MC", index=False); I.to_excel(xw, sheet_name="Live 50-50 echt", index=False)
    open("nacht/r775_log.txt", "w").write("\n".join(LOG) + "\n")
