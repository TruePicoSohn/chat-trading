# r882d (Diagnose, keine Auswahl): Nachbar-Fenster fuer den Nacht-Fluss + Preis-Version, beide Jahre getrennt. Aufruf: cd backtest/nacht && python3 r882d_nachbarn.py
import sys, glob, numpy as np, pandas as pd
from math import erf, sqrt
sys.path.insert(0, "/home/user/btc"); from lesen import lies
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
def utc(tag, h, m): return (tag + pd.Timedelta(hours=h, minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value
FEN = {"00UTC-09:30": None, "04:00-09:30": (4, 0), "07:00-09:30": (7, 0), "08:30-09:30": (8, 30), "09:00-09:30": (9, 0)}; Z = {}
for f in sorted(glob.glob("/home/user/btc/databento/MNQ_trades/20*/*.parquet")):
    tag = pd.Timestamp(f[-18:-8])
    if tag.day_of_week >= 5: continue
    d = lies(f); d = d.to_pandas() if hasattr(d, "to_pandas") else d; d = d[d.inst == d.groupby("inst")["size"].sum().idxmax()]
    t = d.t.values; s = d["size"].values.astype(float); sg = np.where(d.side.values == "B", 1.0, np.where(d.side.values == "A", -1.0, 0.0)); p = d.price.values; e = utc(tag, 9, 30); z = {}
    for nm, hm in FEN.items():
        m = (t < e) & ((t >= utc(tag, *hm)) if hm else True)
        if m.sum() < 100: continue
        z["f_" + nm] = (s[m] * sg[m]).sum() / s[m].sum(); z["p_" + nm] = p[m][-1] - p[m][0]
    Z[tag] = z
M = pd.DataFrame(Z).T.astype(float); X = pd.read_parquet("r866_trades.parquet"); O = X[X.bot == "ORB"].set_index("tag")[["d", "R"]].join(M, how="inner")
print("Fenster (ET)   | Art   | Jahr 1: mit / gegen (t)           | Jahr 2: mit / gegen (t)           | beide Jahre gepoolt t")
for nm in FEN:
    for art in ("f", "p"):
        k = f"{art}_{nm}"; out = []
        for B in (O[O.index < "2025-12-01"], O[O.index >= "2025-12-01"], O):
            B = B.dropna(subset=[k]); ag = (np.sign(B[k]) == B.d).values; a, b = B.R[ag], B.R[~ag]; t = (a.mean() - b.mean()) / sqrt(a.var() / len(a) + b.var() / len(b)); out.append((a.mean(), b.mean(), t))
        print(f"{nm:14s} | {'Fluss' if art == 'f' else 'Preis'} | {out[0][0]:+.3f} / {out[0][1]:+.3f} ({out[0][2]:+.2f})          | {out[1][0]:+.3f} / {out[1][1]:+.3f} ({out[1][2]:+.2f})          | {out[2][2]:+.2f}")
