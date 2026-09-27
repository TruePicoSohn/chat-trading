# Runde 266: Gold-Bot (r257) - Deflated Sharpe + Lucid 50K allein und ZUSAMMEN mit dem MNQ-Sitzungsplan auf EINEM Konto; DSR auch fuer die Swing-Bots.
# Achtung: Gold-Bausteine wurden mit 2021-2025 ausgewaehlt -> Lucid-Zahlen 2021-25 sind fuer Gold "in-sample"; ehrlich ist nur 2026.
# Tages-Tief Gold: Summe der Verlust-Trades des Tages (vorsichtig: als ob alle Verlierer gleichzeitig offen waeren).
import sys, math; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis
exec(open("nacht/r251.py").read().split("starts = [")[0])            # TAGE, p0 (MNQ), t0_, konto12, MON
G = pd.read_pickle("nacht/r257_MGC.pkl")["B"]
gp = G.groupby("dt").usd.sum(); gt = G[G.usd < 0].groupby("dt").usd.sum()
pG = np.array([gp.get(d, 0.0) for d in TAGE]); tG = np.array([gt.get(d, 0.0) for d in TAGE])
def dsr(r, n_tr, T_=None):
    r = np.asarray(r, float); T_ = len(r); sr = r.mean() / r.std(); g3 = skew(r); g4 = kurtosis(r, fisher=False); emc = 0.5772156649
    sr0 = np.sqrt(1.0 / T_) * ((1 - emc) * norm.ppf(1 - 1 / n_tr) + emc * norm.ppf(1 - 1 / (n_tr * math.e)))
    return sr * np.sqrt(252), norm.cdf((sr - sr0) * np.sqrt(T_ - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2))
print("=== Deflated Sharpe (Tagesergebnisse; Versuche = Varianten der Maschine je Markt x 3 Modi)")
for nm, r in (("Gold-Bot intraday", pG),):
    for n_tr in (100_000, 1_000_000):
        s, d = dsr(r, n_tr); print(f"  {nm}: Sharpe/Jahr {s:.2f} | {n_tr:,} Versuche -> DSR {d:.3f}")
for m, mod in (("ES", "gegen"), ("MCL", "Regel")):
    try:
        exec(open("nacht/r265.py").read().split("pf = lambda")[0].replace('os.environ.get("MARKT", "ES")', f'"{m}"').replace('os.environ.get("MODUS", "Regel")', f'"{mod}"'))
        B = bot(); d_ = B.groupby("dt").usd.sum(); idx = pd.date_range(B.dt.min(), B.dt.max(), freq="B").strftime("%Y-%m-%d")
        r = d_.reindex(idx).fillna(0).to_numpy()
        for n_tr in (100_000, 1_000_000):
            s, dd = dsr(r, n_tr); print(f"  Swing-Bot {m} ({mod}): Sharpe/Jahr {s:.2f} | {n_tr:,} Versuche -> DSR {dd:.3f}")
    except Exception as ex: print("  Swing", m, "Fehler:", ex)
print(f"\n=== Korrelation Tagesergebnisse MNQ-Plan vs. Gold-Bot: {np.corrcoef(p0, pG)[0, 1]:+.2f}")
starts = [i for i in range(0, len(TAGE), 5) if TAGE[i] <= "2025-09-30"]
print("\n=== Lucid 50K Flex, 12-Monats-Fenster (Start alle 5 Handelstage 10/2021-09/2025) - Gold 2021-25 in-sample!")
print("Aufstellung | Monate mit Auszahlung Median | geplatzt/Jahr | Netto/Jahr Median (5 % schlechteste) | Jahre mit Verlust")
for nm, p, t in (("MNQ-Plan allein", p0, t0_), ("Gold-Bot x1 allein", pG, tG), ("Gold-Bot x3 allein", 3 * pG, 3 * tG),
                 ("MNQ + Gold x1", p0 + pG, t0_ + tG), ("MNQ + Gold x2", p0 + 2 * pG, t0_ + 2 * tG), ("MNQ + Gold x3", p0 + 3 * pG, t0_ + 3 * tG)):
    M = []; NET = []; BL = []
    for s in starts:
        aus, pl, geb = konto12(p, t, s); M.append(len({MON[i] for i, _ in aus})); NET.append(sum(b for _, b in aus) - geb); BL.append(pl)
    M, NET, BL = np.array(M), np.array(NET), np.array(BL)
    print(f"  {nm:18s} | {np.median(M):3.0f} | {BL.mean():4.1f} | {np.median(NET):8,.0f} $ ({np.percentile(NET, 5):8,.0f} $) | {(NET < 0).mean():4.0%}")
TA = np.array(TAGE); w = TA >= "2026-01-01"
print(f"\n=== Nur 2026 (fuer Gold ungesehen): MNQ {p0[w].sum():+,.0f} $ | Gold x1 {pG[w].sum():+,.0f} $ | zusammen {(p0 + pG)[w].sum():+,.0f} $ | groesster Rueckgang zusammen {((np.cumsum((p0 + pG)[w])) - np.maximum.accumulate(np.cumsum((p0 + pG)[w]))).min():,.0f} $")
