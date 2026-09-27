# Runde 232: SITZUNGSPLAN - je Sitzung eigene Strategie, mehrere Trades pro Tag. LucidFlex-Geschaeft wie r229 (schnellste Auszahlung + Netto).
#  London: L London-ORB (+ R = ROC10 m. EMA50-Trend 15m, volatile Tage, Trail 1R/1R) | Vorboerse: W (3WS-Fade) | NY-Vormittag: P, C, B | NY-Nachmittag: N3 (3WS 3m ruhiger Vortag, Trail)
#  Bausteine aus der Bibliothek (r207) je nur 1. Signal pro Tag und Sitzung, als Tagessummen addiert (Naeherung ohne Netting).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r229.py").read(); exec(src.split("lern_st = [")[0])
T7 = pd.read_parquet("nacht/r207_trades.parquet", columns=["einstieg", "j", "sitzung", "tag", "B:Volatil (ATR>Median)", "B:ruhiger Vortag", "R:15m-EMA20", "Trail 1R/1R|mit", "bis 16:10|gegen"])
def bst(ein, sitz, filt, spalte):
    X = T7[(T7.einstieg == ein) & (T7.sitzung == sitz)]; X = X[X[filt].astype(bool)].dropna(subset=[spalte]).sort_values("j").groupby("tag").head(1)
    return X.groupby("tag")[spalte].sum().reindex(TAGE).fillna(0).to_numpy()
NEU = {"R": bst("ROC 10 mit EMA50-Trend 15m", "London", "B:Volatil (ATR>Median)", "Trail 1R/1R|mit"),
       "W": bst("Kerze Three White Soldiers / Black Crows 1m", "Vorboerse", "R:15m-EMA20", "bis 16:10|gegen"),
       "N3": bst("Kerze Three White Soldiers / Black Crows 3m", "NY-Nachmittag", "B:ruhiger Vortag", "Trail 1R/1R|mit")}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
TA = np.array(TAGE)
for k, v in NEU.items():
    print(f"{k}: Trades {int((v != 0).sum())} | PF 21-23 {pf(v[TA < '2024']):.2f} 24-25 {pf(v[(TA >= '2024') & (TA < '2026')]):.2f} 2026 {pf(v[TA >= '2026']):.2f} | Summe {v.sum():+,.0f} $")
lern_st = [i for i in range(0, len(TAGE), 3) if TAGE[i] <= "2024-09-30"]; test_st = [i for i in range(0, len(TAGE), 3) if "2024-10-01" <= TAGE[i] <= "2026-03-31"]
def bewert(p, t, starts, P_):
    X = np.array([geschaeft(p, t, p, t, s, 250, P_) for s in starts]); tt = X[:, 1]
    return X[:, 0].mean(), np.median(tt), (tt <= 60).mean()
PL = {"Kombi P2 C1 L2": (dict(P=(2, 0, 0), C=1, L=(2, 0, 0)), {}),
      "Sitzungsplan 1x": (dict(P=(2, 0, 0), C=1, L=(2, 0, 0), B=1), {"R": 1, "W": 1, "N3": 1}),
      "Sitzungsplan + I + VP": (dict(P=(2, 0, 0), C=1, L=(2, 0, 0), B=1, I=2), {"R": 1, "W": 1, "N3": 1, "VP": 1}),
      "150K Sitzungsplan": (dict(P=(3, 0, 0), C=2, L=(2, 2, 45), B=1, I=2), {"R": 2, "W": 1, "N3": 2, "VP": 1})}
for nm, (k, add) in PL.items():
    p, t = serie(k | {"HG": 0})
    for s, q in add.items():
        a = (NEU[s] if s in NEU else ADDA[s]) * q; p = p + a; t = t + np.minimum(a, 0)
    tage_trade = (p != 0).mean(); g150 = (p >= 150).mean()
    for kto in ("50K", "150K"):
        if (kto == "150K") != nm.startswith("150K") and nm != "Kombi P2 C1 L2": continue
        P_ = PAR[kto]; nl, ml, pl = bewert(p, t, lern_st, P_); nt, mt, pt = bewert(p, t, test_st, P_)
        print(f"{nm:24s} {kto}: Tage mit Trade {tage_trade:.0%}, Tage >=150 $ {g150:.0%}, PF {pf(p[p != 0]):.2f}, 5J {p.sum():+,.0f} $ | Lernen: Median {ml:.0f} T bis Auszahlung, <=60T {pl:.0%}, Netto12M {nl:,.0f} $ | TEST: Median {mt:.0f} T, <=60T {pt:.0%}, Netto12M {nt:,.0f} $")
