# r827: MT5-Test des Nutzers (R823-Fassung: Kern 0,28 %, V3 11,8, FVG 7,9, Rueckkauf 15 %, 100K, NAS100, 2025-01..2026-11) je Teil gegen Python.
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r827_mt5_vergleich.py <trades.csv aus r824_mt5_bericht.py>
import sys, io, contextlib, numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    src = open("r808_ftmo200k_swing.py").read(); exec(src[:src.index('    q("r808 -')].replace('if __name__ == "__main__":', "if True:"))
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D"); F = 8.75
P = pd.DataFrame({"Kern": 0.5 * 0.45 * tb["Nasdaq"].reindex(alle_idx).fillna(0), "V3": 1.5 * 0.45 * (T.V3 * F).reindex(alle_idx).fillna(0),
                  "FVG": 0.45 * (T.FVG * F).reindex(alle_idx).fillna(0), "R9": 1.5 * r9a})          # 100K-Einheiten, Groessen wie im Test
A0, A1 = "2025-01-01", "2026-11-23"; P = P[(P.index >= A0) & (P.index <= A1)]
E = pd.read_csv(sys.argv[1], parse_dates=["ein", "aus"]); E = E[E.aus <= A1 + " 23:59"]
E["tag"] = (E.aus - pd.Timedelta(hours=7)).dt.normalize()
M = E.pivot_table(index="tag", columns="teil", values="gew", aggfunc="sum").reindex(P.index).fillna(0)
print(f"{A0}..{A1}, 100K, Groessen der R823-Fassung:  Python $  |  MT5 EUR (NAS100)  | Korrelation Tage | Korrelation Monate")
mp, mm = P.groupby(P.index.to_period("M")).sum(), M.groupby(M.index.to_period("M")).sum()
for c in ["Kern", "V3", "FVG", "R9"]:
    print(f"  {c:5s} {P[c].sum():+9,.0f}  | {M[c].sum():+9,.0f}  | {np.corrcoef(P[c], M[c])[0, 1]:.2f} | {mp[c].corr(mm[c]):.2f}")
print(f"  Summe {P.values.sum():+9,.0f}  | {M.values.sum():+9,.0f}")
print("Jahre (Python | MT5):", {j: (round(P[P.index.year == j].values.sum()), round(M[M.index.year == j].values.sum())) for j in (2025, 2026)})
print("R9 je Jahr (Python | MT5):", {j: (round(P.R9[P.index.year == j].sum()), round(M.R9[M.index.year == j].sum())) for j in (2025, 2026)})
