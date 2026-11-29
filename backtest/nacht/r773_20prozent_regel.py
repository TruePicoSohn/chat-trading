#!/usr/bin/env python3
# r773: wie r772 (FTMO Szenario A bis 100.000 $ netto, dann Live-Konto mit Zinseszins, FTMO laeuft weiter), plus Nutzer-Regel:
# "pro 100.000 $ Gewinn 20.000 $ in die Bots, Rest raus". Umsetzung monatlich: Live-Gewinn des Monats (wenn positiv) -> 80 % entnommen, 20 % bleiben;
# FTMO-Auszahlungen des Monats -> 20 % ins Live-Konto, 80 % entnommen. Verluste bleiben im Konto (kein Nachschuss). Mehr Kapital = automatisch groessere Lots.
# Vergleich: 0 % (100K einmal, nichts nachlegen, Live-Gewinne bleiben drin = r772 "einmal"), 20 %, 50 %, 100 % (alles reinvestieren).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
_s = open("nacht/r772_prop_dann_live.py").read()
exec(compile(_s[:_s.rindex('if __name__ == "__main__":')], "r772_teil", "exec"))      # TAGE, fl, RET, KAL, dat, KALP, TN, ZIEL_NETTO
ANTEILE = (0.2, 0.5, 1.0); FAK = (1.0, 0.5)


def live_regel(V, ret, anteil, f):
    """Monatliche Abrechnung (21 Tage). Liefert Live-Konto, entnommen (kumuliert, inkl. FTMO-Anteil), Tagesreihen."""
    ks = V[:, 0]; nt = V[:, 3]; n = len(V)
    t0 = int(np.argmax(ks >= ZIEL_NETTO)) if (ks >= ZIEL_NETTO).any() else None
    E = np.zeros(n); ent = ks.copy()                     # vor t0: alles Ausgezahlte ist "entnommen" (Kasse)
    if t0 is None: return t0, E, ent
    e = ZIEL_NETTO; ent[t0:] = ks[t0] - ZIEL_NETTO; basis = e; prop_monat = 0.0; ent_k = ent[t0]
    for t in range(t0 + 1, n):
        e *= (1 + f * ret[t]); prop_monat += nt[t]
        if (t - t0) % 21 == 0 or t == n - 1:
            gew = e - basis
            if gew > 0: ent_k += (1 - anteil) * gew; e -= (1 - anteil) * gew
            e += anteil * prop_monat; ent_k += (1 - anteil) * prop_monat; prop_monat = 0.0; basis = e
        E[t] = e; ent[t] = ent_k
    E[t0] = ZIEL_NETTO
    return t0, E, ent


def job(arg):
    seed, nn = arg
    rng = np.random.default_rng(seed); nb = int(np.ceil(TN / 20)); res = []
    mon = np.arange(21, TN + 1, 21) - 1
    for _ in range(nn):
        st_ = rng.integers(0, len(KAL) - 20, nb); idx = np.array([a + i for a in st_ for i in range(20)][:TN])
        V = fl["flotte"]([TAGE[i] for i in idx], KALP, "selbst")["V"]; d = {}
        for a in ANTEILE:
            for f in FAK:
                t0, E, ent = live_regel(V, RET[idx], a, f); d[(a, f)] = (E[mon], ent[mon])
        res.append(d)
    return res


if __name__ == "__main__":
    LOG = []
    def p(*a):
        s_ = " ".join(str(x) for x in a); print(s_, flush=True); LOG.append(s_)
    with Pool(4) as pool:
        R = [x for t in pool.map(job, [(7720 + k, 150) for k in range(4)]) for x in t]   # gleiche Pfade wie r772
    rows = []
    for a in ANTEILE:
        for f in FAK:
            E = np.array([r[(a, f)][0] for r in R]); N = np.array([r[(a, f)][1] for r in R])
            ent_m = np.diff(N, axis=1, prepend=0.0)          # Entnahme je Monat
            rows.append(dict(Regel=f"{int(a * 100)} % rein / {int(100 - a * 100)} % raus", Live_Risiko=f"x{f}".replace(".", ","),
                             Entnahme_je_Monat_Jahr3=round(np.median(ent_m[:, 24:36].mean(axis=1))), Entnahme_je_Monat_Jahr4=round(np.median(ent_m[:, 36:48].mean(axis=1))),
                             Entnahme_je_Monat_Jahr4_P5=round(np.quantile(ent_m[:, 36:48].mean(axis=1), .05)),
                             entnommen_bis_48M=round(np.median(N[:, -1])), Live_Konto_48M=round(np.median(E[:, -1])),
                             Vermoegen_48M=round(np.median(E[:, -1] + N[:, -1])), Vermoegen_48M_P5=round(np.quantile(E[:, -1] + N[:, -1], .05))))
    M = pd.DataFrame(rows); pd.set_option("display.width", 280)
    p("Monte-Carlo 48 Monate (600 Pfade wie r772): FTMO bis 100K netto, dann Live; 'entnommen' = alles, was du rausnimmst (FTMO + Live)")
    p(M.to_string(index=False))
    ist = []
    for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
        V = fl["flotte"](TAGE[i0:], list(KAL[i0:]), "selbst")["V"]
        for a in ANTEILE:
            for f in FAK:
                t0, E, ent = live_regel(V, RET[i0:], a, f)
                em = pd.Series(np.diff(ent, prepend=0.0), index=dat[i0:]).groupby(dat[i0:].to_period("M")).sum()
                ist.append(dict(Start=ab, Regel=f"{int(a * 100)} % rein", Live_Risiko=f"x{f}".replace(".", ","), Live_Konto_Ende=round(E[-1]), entnommen=round(ent[-1]),
                                Entnahme_je_Monat_letzte_12=round(em.iloc[-12:].mean())))
    I = pd.DataFrame(ist); p("\nEchter Verlauf bis 11/2026:"); p(I.to_string(index=False))
    with pd.ExcelWriter("berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx", mode="a", if_sheet_exists="replace") as xw:
        M.to_excel(xw, sheet_name="20-Prozent-Regel MC", index=False); I.to_excel(xw, sheet_name="20-Prozent-Regel echt", index=False)
    open("nacht/r773_log.txt", "w").write("\n".join(LOG) + "\n")
