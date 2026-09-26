# Runde 125: GPT-ORB nur MNQ, ab 2025-01-01, 3m-Chart. Varianten: TradingView 3m, Ausstieg 1m (TV-Kerzenweg), Ausstieg 1m unguenstigster
# Kerzenweg, ohne Trailing. Dazu Lucid-50K-Simulation mit festen Kontrakten (EOD-Drawdown 2.000, Ziel 3.000, Konsistenz 50 %,
# Auszahlung nach 5 Tagen >= 150 $ und Saldo >= 1.000: 50 % bis 2.000, 90 % Anteil) und Eigenkonto-Kennzahlen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib
g = {}; exec(compile(open("nacht/r122.py").read().split("if __name__")[0], "r122", "exec"), g); lauf = g["lauf"]
def agg(d, tf):
    q = d.t // (tf * 60); return d.groupby(q).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
def lucid(tu, K, K0=8):
    x = tu.to_numpy() * K / K0; res = []
    for s in range(0, len(x) - 60, 3):
        bal = hoch = best = 0.0; i = s; st = "Zeit"
        while i < min(s + 120, len(x)):
            bal += x[i]; best = max(best, x[i]); hoch = max(hoch, bal)
            if bal <= min(hoch - 2000, 0): st = "geplatzt"; break
            if bal >= 3000 and best <= 0.5 * bal: st = "bestanden"; break
            i += 1
        aus = 0.0
        if st == "bestanden":
            bal = hoch = 0.0; gt = 0
            for k in range(i + 1, min(i + 151, len(x))):
                bal += x[k]; hoch = max(hoch, bal)
                if bal <= min(hoch - 2000, 0): break
                gt += x[k] >= 150
                if gt >= 5 and bal >= 1000: b = min(0.5 * bal, 2000); aus += 0.9 * b; bal -= b; hoch = bal; gt = 0
        res.append((st, i - s, aus))
    r = pd.DataFrame(res, columns=["st", "tage", "aus"]); return r
d, S, ctx = bib.signale("MNQ"); d = d[d.t >= pd.Timestamp("2025-01-01", tz="America/New_York").timestamp()].reset_index(drop=True); d3 = agg(d, 3)
P = dict(K=8, tp=20.0, sl=20.0, akt=1.5, off=1.0)
for orb, han, bn in (((555, 570), (570, 960), "Box 09:15-09:30"), ((570, 585), (585, 960), "Box 09:30-09:45")):
    for ej in (True, False):
        for vn, T in (("TradingView 3m", lauf(d3, orb=orb, handel=han, ein_je_tag=ej, **P)), ("Ausstieg 1m", lauf(d, orb=orb, handel=han, ein_je_tag=ej, sig_tf=3, **P)),
                      ("Ausstieg 1m unguenstig", lauf(d, orb=orb, handel=han, ein_je_tag=ej, sig_tf=3, pfad="schlecht", **P)), ("OHNE Trailing", lauf(d3, orb=orb, handel=han, ein_je_tag=ej, trail=False, **P))):
            u = T.usd.to_numpy(); eq = u.cumsum(); dd = (eq - np.maximum.accumulate(np.r_[0, eq])[1:]).min()
            T["jahr"] = T.tag.str[:4]; jj = " ".join(f"{y}: {gg.usd.sum():+,.0f} $ PF {gg.usd[gg.usd > 0].sum() / -gg.usd[gg.usd < 0].sum():.2f}" for y, gg in T.groupby("jahr"))
            tage = pd.bdate_range(T.tag.min(), T.tag.max()); tu = T.groupby(pd.to_datetime(T.tag)).usd.sum().reindex(tage, fill_value=0)
            z = f"MNQ {bn} {'1/Tag' if ej else 'mehrere'} {vn:22s}: {len(T):6d} Tr Treffer {np.mean(u > 0):.0%} Netto {u.sum():+11,.0f} $ PF {u[u > 0].sum() / -u[u < 0].sum():.2f} maxDD {dd:,.0f} $ | {jj}"
            if ej:
                for K in (2, 4, 8):
                    r = lucid(tu, K); z += f"\n      Lucid 50K mit {K} MNQ: bestanden {np.mean(r.st == 'bestanden'):.0%} geplatzt {np.mean(r.st == 'geplatzt'):.0%} Median Tage bis bestanden {r.tage[r.st == 'bestanden'].median():.0f} | Ø Auszahlung je Konto (150 Tage) {r.aus.mean():,.0f} $"
            print(z, flush=True)
