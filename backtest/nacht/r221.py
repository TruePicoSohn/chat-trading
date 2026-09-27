# Runde 221: Neue Funde (r218/r219/r220) gegen die Kombi P2 C1 L2: Korrelation der Tagesergebnisse, Wert als ZUSATZ-KONTO (eigenes Lucid-50K) und
# als Summe mit der Kombi (Naeherung ohne Netting). Kandidaten je 1 Kontrakt:
#  I  = Tages-IFVG -> 1m-IFVG, RTH, raus 16:00 (r220)        LW = Larry-Williams k0,75, Stop = Eroeffnung, Ziel 2R (r218)
#  NA = Noise-Area N14, alle 30 Min, Stop Grenze (r218)       HG = Holy Grail 15m ADX>25, 1 Kerze, bis 16:00 (r218b, korrigiert)
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r216.py").read().split("cache = {}")[0])            # Kombi-Bausteine (P, C, L), konto(), lucid(), TAGE
TR = pd.DataFrame(trades("P", SP, 2, 0, 0, "P") + trades("C", SC, 1, 0, 0, "C") + trades("L", SL, 2, 0, 0, "L"),
                  columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"])
pK, tK = konto(TR); K = pd.Series(pK, index=TAGE)
E18 = pd.read_pickle("nacht/r218_trades.pkl"); E18b = pd.read_pickle("nacht/r218b_trades.pkl"); I = pd.read_csv("nacht/r220_trades_1600.csv")
neu = {"I": I.groupby("dt").usd.sum(),
       "LW": pd.DataFrame(E18["N4 LW-Breakout k0.75 mit Stop = Eroeffnung Ziel 2R [alle]"], columns=["dt", "usd"]).groupby("dt").usd.sum(),
       "NA": pd.DataFrame(E18["N1 Noise-Area N14 alle 30min Stop Grenze"], columns=["dt", "usd"]).groupby("dt").usd.sum(),
       "HG": pd.DataFrame(E18b["Holy Grail 15m ADX>25 Ausloesung 1 Kerze(n) bis 16:00 mit"], columns=["dt", "usd"]).groupby("dt").usd.sum()}
D = pd.DataFrame({"Kombi": K, **{k: v.reindex(TAGE).fillna(0) for k, v in neu.items()}})
print("Korrelation der Tagesergebnisse:\n" + D.corr().round(2).to_string())
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
TA = np.array(TAGE); lern = TA < "2026-01-01"; test = ~lern
starts = [i for i in range(len(TAGE)) if (i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]) and TAGE[i] <= "2024-12-31"]
def kz(p, t=None):
    t = np.minimum(p, 0) if t is None else t; eq = np.cumsum(p); a = lucid(p, t, starts)
    return f"PF {pf(p[p != 0]):.2f} Summe {p.sum():+8,.0f} MaxDD {(eq - np.maximum.accumulate(eq)).min():7,.0f} | 2026 {p[test].sum():+7,.0f} | Lucid Eval {a[0]:.0%} in {a[1]:.0f} T, Ausz/Versuch {a[2]:5,.0f} $"
print(f"\nKombi P2 C1 L2: {kz(pK, tK)}")
for k in neu:
    for q in (1, 2, 3):
        p = D[k].to_numpy() * q; print(f"{k} {q} Kt. als eigenes Konto: {kz(p)}")
    p = pK + D[k].to_numpy(); print(f"Kombi + {k} (1 Kt., Summe ohne Netting): {kz(p, tK + np.minimum(D[k].to_numpy(), 0))}\n")
