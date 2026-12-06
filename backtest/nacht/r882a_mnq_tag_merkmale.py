# r882a: MNQ-Orderflow-Merkmale je Tag aus Ticks (alle Tage berechnen, BEOBACHTEN nur Jahr 1 bis 30.11.2025). Aufruf: cd backtest/nacht && python3 r882a_mnq_tag_merkmale.py
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import lies
NS = 10**9; Z = {}
def utc(tag, h, m): return (tag + pd.Timedelta(hours=h, minutes=m)).tz_localize("America/New_York").tz_convert("UTC").value
for f in sorted(glob.glob("/home/user/btc/databento/MNQ_trades/20*/*.parquet")):
    tag = pd.Timestamp(f[-18:-8])
    if tag.day_of_week >= 5: continue
    d = lies(f); d = d.to_pandas() if hasattr(d, "to_pandas") else d
    d = d[d.inst == d.groupby("inst")["size"].sum().idxmax()]; t = d.t.values; s = d["size"].values.astype(float); sg = np.where(d.side.values == "B", 1.0, np.where(d.side.values == "A", -1.0, 0.0)); p = d.price.values
    a0, a930, a935, a1600 = utc(tag, 0, 0) if False else t.min(), utc(tag, 9, 30), utc(tag, 9, 35), utc(tag, 16, 0)
    on = t < a930; rth = (t >= a930) & (t < a1600)
    if on.sum() < 1000 or rth.sum() < 10000: continue
    z = {}
    z["on_imb"] = (s[on] * sg[on]).sum() / s[on].sum(); z["on_vol"] = s[on].sum(); z["on_gross"] = s[on][s[on] >= 10].sum() / s[on].sum()
    z["on_ret"] = np.log(p[on][-1] / p[on][0])
    o5 = (t >= a930) & (t < a935); z["o5_imb"] = (s[o5] * sg[o5]).sum() / max(s[o5].sum(), 1); z["o5_vol"] = s[o5].sum(); z["o5_gross"] = s[o5][s[o5] >= 10].sum() / max(s[o5].sum(), 1)
    # Kyle-Lambda (RTH dieses Tages): 1-Min Preisaenderung ~ 1-Min Netto-Volumen (fuer den FOLGETAG verwendet)
    mn = ((t[rth] - a930) // (60 * NS)).astype(int); df = pd.DataFrame({"m": mn, "nv": s[rth] * sg[rth], "p": p[rth]}).groupby("m").agg(nv=("nv", "sum"), p=("p", "last"))
    dp = df.p.diff().values[1:]; nv = df.nv.values[1:]; z["lam"] = (nv * dp).sum() / max((nv * nv).sum(), 1) * 1000
    z["rth_imb"] = (s[rth] * sg[rth]).sum() / s[rth].sum(); z["rth_vol"] = s[rth].sum()
    Z[tag] = z
M = pd.DataFrame(Z).T.sort_index().astype(float); M.to_parquet("r882_mnq_tag.parquet"); print(M.describe().T.round(4).to_string()); print(len(M), M.index.min(), M.index.max())
