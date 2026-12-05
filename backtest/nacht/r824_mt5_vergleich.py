# r824: MT5-Trades je Teil gegen Python-Tagesreihen (r808/r819). Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r824_mt5_vergleich.py <trades.csv>
import numpy as np, pandas as pd, io, contextlib, sys
with contextlib.redirect_stdout(io.StringIO()):
    src = open("r808_ftmo200k_swing.py").read(); exec(src[:src.index('    q("r808 -')].replace('if __name__ == "__main__":', "if True:"))
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D"); F = 8.75
N = pd.read_parquet("r819_trades_je_tag.parquet"); N.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(N.index, unit="D")
P = pd.DataFrame({"Kern": 0.45 * tb["Nasdaq"].reindex(alle_idx).fillna(0), "V3": 0.45 * (T.V3 * F).reindex(alle_idx).fillna(0),
     "FVG": 0.45 * (T.FVG * F).reindex(alle_idx).fillna(0), "R9": r9a}) * 2
P = P[(P.index >= "2026-01-01") & (P.index <= "2026-11-23")]
E = pd.read_csv(sys.argv[1], parse_dates=["ein", "aus"]); E = E[E.aus <= "2026-11-23 23:59"]
E["tag"] = (E.aus - pd.Timedelta(hours=7)).dt.normalize()                 # Serverzeit (GMT+2/+3) -> NY-Datum (7 h, gilt Sommer und Winter)
M = E.pivot_table(index="tag", columns="teil", values="gew", aggfunc="sum").reindex(P.index).fillna(0)
print("2026-01-01..11-23, 200K:   Python $ (r819/r770)   |   MT5 EUR (Vantage NAS100ft)   | Korrelation Tage")
for c in ["Kern", "V3", "FVG", "R9"]:
    print(f"  {c:5s} {P[c].sum():+10,.0f}  ({(P[c] != 0).sum():3d} Tage)   | {M[c].sum():+10,.0f}  ({(M[c] != 0).sum():3d} Tage) | {np.corrcoef(P[c], M[c])[0, 1]:.2f}")
print(f"  Summe {P.sum().sum():+10,.0f}                | {M.values.sum():+10,.0f}")
n_py = N.reindex(P.index).fillna(0); n_mt = E[E.teil == "FVG"].groupby("tag").size().reindex(P.index).fillna(0)
print(f"FVG Trades: Python {n_py['FVG'].sum():.0f} ({n_py['FVG'].mean():.2f}/Tag) | MT5 {n_mt.sum():.0f} ({n_mt.mean():.2f}/Tag), Tage mit >3 in MT5: {(n_mt > 3).sum()}")
F_ = E[E.teil == "FVG"].copy(); F_["dauer"] = (F_.aus - F_.ein).dt.total_seconds() / 60
print(f"FVG MT5: Stop {F_.kom_aus.str.startswith('sl').mean():.0%}, Ziel {F_.kom_aus.str.startswith('tp').mean():.0%}, Zeit {((~F_.kom_aus.fillna('').str[:2].isin(['sl', 'tp']))).mean():.0%} | Dauer Median {F_.dauer.median():.0f} Min, Stop in <= 2 Min: {((F_.dauer <= 2) & F_.kom_aus.str.startswith('sl')).mean():.0%}")
mon = pd.DataFrame({"Py_FVG": P.FVG.groupby(P.index.to_period("M")).sum(), "MT5_FVG": M.FVG.groupby(M.index.to_period("M")).sum(),
                    "Py_alle": P.sum(1).groupby(P.index.to_period("M")).sum(), "MT5_alle": M.sum(1).groupby(M.index.to_period("M")).sum()}).round(0)
print(mon.to_string())
r9 = pd.DataFrame({"Python_R9": P.R9.groupby(P.index.to_period("M")).sum(), "MT5_R9": M.R9.groupby(M.index.to_period("M")).sum(),
                   "Python_Kern": P.Kern.groupby(P.index.to_period("M")).sum(), "MT5_Kern": M.Kern.groupby(M.index.to_period("M")).sum(),
                   "Python_V3": P.V3.groupby(P.index.to_period("M")).sum(), "MT5_V3": M.V3.groupby(M.index.to_period("M")).sum()}).round(0)
print(r9.to_string()); print("Monats-Korrelation R9 %.2f | Kern %.2f | V3 %.2f" % (r9.Python_R9.corr(r9.MT5_R9), r9.Python_Kern.corr(r9.MT5_Kern), r9.Python_V3.corr(r9.MT5_V3)))
R = E[E.teil == "R9"].copy(); R["regel"] = R.kom_ein.str.split().str[0]; R["tage"] = (R.aus - R.ein).dt.total_seconds() / 86400
print("MT5 Rueckkauf je Regel:", R.groupby("regel").agg(n=("gew", "size"), summe=("gew", "sum"), haltetage=("tage", "median")).round(1).to_dict("index"))
