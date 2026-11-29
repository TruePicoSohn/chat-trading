#!/usr/bin/env python3
# r772: FTMO (Szenario A: 1 -> 4 Konten bei 1. Auszahlung, Skalierung linear, selbstfinanziert, finaler Plan r770) bis 100.000 $ netto ausgezahlt,
# dann Live-Konto (eigenes Geld, Zinseszins: Risiko in % vom aktuellen Kontostand) mit denselben Bots; FTMO laeuft weiter.
# Live-Risiko x1 = wie FTMO-Plan (Index 1,25 %, Gold 1,25 % je ALT+NEU-Tag, BTC 0,625 %, USDJPY 3 %), x0,5 = halb.
# Varianten: 100K einmal ins Live-Konto (spaetere Auszahlungen behalten) | alles reinvestieren (spaetere Auszahlungen ebenfalls ins Live-Konto).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from multiprocessing import Pool
_s = open("nacht/r770b_investor_daten_final.py").read()
exec(compile(_s[:_s.index('if __name__ == "__main__":')], "r770b_teil", "exec"))      # TAGE, fl, ST_A, KAL, dat, KALP, TN, nas1, gold1, btc1, uME
fl["ZIEL"] = 2e6; fl["STUFEN"] = ST_A
F_I, F_G, F_B, F_U = 0.0125, 0.0125, 0.00625, 0.03
RET = np.array([sum(u for u, _ in n) * F_I + sum(u for u, _ in gg) * F_G + sum(u for u, _ in b) * F_B + sum(u for u, _ in j) * F_U
                for gg, n, b, j in zip(gold1, nas1, btc1, uME)])
ZIEL_NETTO = 100000.0
VAR = [("100K einmal, Auszahlungen behalten", False), ("alles reinvestieren", True)]
FAK = (1.0, 0.5)


def live(V, ret):
    """V: Flotten-Tagesmatrix (Kasse, Konten, Funded, Netto_Tag); ret: Tagesrendite-Pfad x1. Liefert je Variante/Faktor Live-Kontostand und Bar-Kasse."""
    ks = V[:, 0]; nt = V[:, 3]
    t0 = int(np.argmax(ks >= ZIEL_NETTO)) if (ks >= ZIEL_NETTO).any() else None
    out = {}
    for vn, rein in VAR:
        for f in FAK:
            E = np.zeros(len(V)); bar = ks.copy(); dd = 0.0
            if t0 is not None:
                e = ZIEL_NETTO; peak = e; bar = ks.copy(); bar[t0:] -= ZIEL_NETTO
                for t in range(t0 + 1, len(V)):
                    e *= (1 + f * ret[t])
                    if rein: e += nt[t]; bar[t] = bar[t0]
                    peak = max(peak, e); dd = max(dd, 1 - e / peak) if not rein else dd
                    E[t] = e
                if rein:                                   # Rueckgang ohne Einzahlungen messen: nur die Handelsrenditen
                    g = np.cumprod(1 + f * ret[t0 + 1:]); dd = float(np.max(1 - g / np.maximum.accumulate(g))) if len(g) else 0.0
                E[t0] = ZIEL_NETTO
            out[(vn, f)] = dict(E=E, bar=bar, dd=dd)
    return t0, out


def job(arg):
    seed, n = arg
    rng = np.random.default_rng(seed); nb = int(np.ceil(TN / 20)); res = []
    for _ in range(n):
        st_ = rng.integers(0, len(KAL) - 20, nb); idx = np.array([a + i for a in st_ for i in range(20)][:TN])
        r_ = fl["flotte"]([TAGE[i] for i in idx], KALP, "selbst"); V = r_["V"]
        t0, L = live(V, RET[idx])
        mon = np.arange(21, TN + 1, 21) - 1
        res.append(dict(t0=t0, kasse=V[mon, 0], prop_l6=V[-126:, 3].sum() / 6,
                        **{f"{vn}|{f}": dict(E=L[(vn, f)]["E"][mon], bar=L[(vn, f)]["bar"][mon], dd=L[(vn, f)]["dd"]) for vn, _ in VAR for f in FAK}))
    return res


if __name__ == "__main__":
    LOG = []
    def p(*a):
        s_ = " ".join(str(x) for x in a); print(s_, flush=True); LOG.append(s_)
    jahr = pd.Series(RET).groupby(dat.year).apply(lambda r: np.prod(1 + r) - 1)
    g1 = np.cumprod(1 + RET); dd1 = np.max(1 - g1 / np.maximum.accumulate(g1)); g5 = np.cumprod(1 + 0.5 * RET); dd5 = np.max(1 - g5 / np.maximum.accumulate(g5))
    p("Live-Konto allein (Zinseszins, 2021-01..2026-11): x1 Rendite je Jahr " + " | ".join(f"{y} {100 * v:+.0f} %" for y, v in jahr.items()) +
      f" | gesamt x{g1[-1]:.1f}, groesster Rueckgang {100 * dd1:.0f} % | x0,5: gesamt x{g5[-1]:.1f}, Rueckgang {100 * dd5:.0f} %")
    with Pool(4) as pool:
        R = [x for t in pool.map(job, [(7720 + k, 150) for k in range(4)]) for x in t]
    t0 = np.array([r["t0"] if r["t0"] is not None else np.nan for r in R], dtype=float)
    p(f"\nMonte-Carlo 48 Monate, 600 Pfade: 100.000 $ netto von FTMO erreicht nach Median {np.nanmedian(t0) / 21:.1f} Monaten "
      f"(25-75 %: {np.nanquantile(t0, .25) / 21:.1f}-{np.nanquantile(t0, .75) / 21:.1f}), in 48 Monaten erreicht: {100 * np.mean(~np.isnan(t0)):.0f} %")
    rows = []
    for vn, _ in VAR:
        for f in FAK:
            k = f"{vn}|{f}"; E = np.array([r[k]["E"] for r in R]); B = np.array([r[k]["bar"] for r in R]); D = np.array([r[k]["dd"] for r in R])
            W = E + B
            rows.append(dict(Variante=vn, Live_Risiko=f"x{f}".replace(".", ","),
                             **{f"Vermoegen_{m}M": round(np.median(W[:, m - 1])) for m in (24, 36, 48)},
                             Vermoegen_48M_P5=round(np.quantile(W[:, -1], .05)), Vermoegen_48M_P95=round(np.quantile(W[:, -1], .95)),
                             Live_Konto_48M=round(np.median(E[:, -1])), davon_bar_48M=round(np.median(B[:, -1])),
                             Live_Rueckgang_Median=f"{100 * np.median(D):.0f} %", Live_Rueckgang_P95=f"{100 * np.quantile(D, .95):.0f} %"))
    M = pd.DataFrame(rows); pd.set_option("display.width", 280)
    p(f"(nur FTMO ohne Live: Kasse 48M Median {np.median([r['kasse'][-1] for r in R]):,.0f} $, FTMO-Ertrag letzte 6 Monate {np.median([r['prop_l6'] for r in R]):,.0f} $/Monat)")
    p(M.to_string(index=False))
    ist_rows = []
    for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
        r_ = fl["flotte"](TAGE[i0:], list(KAL[i0:]), "selbst"); V = r_["V"]
        t0_, L = live(V, RET[i0:])
        for vn, _ in VAR:
            for f in FAK:
                d = L[(vn, f)]
                ist_rows.append(dict(Start=ab, Variante=vn, Live_Risiko=f"x{f}".replace(".", ","), FTMO_100K_netto_am=str(dat[i0 + t0_].date()) if t0_ is not None else "-",
                                     Live_Konto_Ende=round(d["E"][-1]), bar_Ende=round(d["bar"][-1]), Vermoegen_Ende=round(d["E"][-1] + d["bar"][-1]), Live_Rueckgang=f"{100 * d['dd']:.0f} %"))
    I = pd.DataFrame(ist_rows); p("\nEchter Verlauf bis 11/2026:"); p(I.to_string(index=False))
    with pd.ExcelWriter("berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx", mode="a", if_sheet_exists="replace") as xw:
        M.to_excel(xw, sheet_name="Prop dann Live MC", index=False); I.to_excel(xw, sheet_name="Prop dann Live echt", index=False)
    open("nacht/r772_log.txt", "w").write("\n".join(LOG) + "\n")
