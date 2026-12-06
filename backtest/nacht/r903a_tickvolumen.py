# r903a (Diagnose): taugt Tick-Zahl (wie MT5-tick_volume beim CFD) statt echtem Volumen fuer EFF? MNQ-Ticks 09:30-09:35 je Tag. Aufruf: cd backtest/nacht && python3 r903a_tickvolumen.py
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import lies
NS = 10**9; Z = []
for f in sorted(glob.glob("/home/user/btc/databento/MNQ_trades/20*/*.parquet")):
    tag = pd.Timestamp(f[-18:-8])
    if tag.day_of_week >= 5: continue
    a = (tag + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York").tz_convert("UTC").value; b = a + 5 * 60 * NS
    d = lies(f); d = d.to_pandas() if hasattr(d, "to_pandas") else d; d = d[(d.t >= a) & (d.t < b)]
    if len(d) < 500: continue
    d = d[d.inst == d.groupby("inst")["size"].sum().idxmax()]; p = d.price.values
    Z.append(dict(tag=tag, v=d["size"].sum(), n=len(d), pc=int((np.diff(p) != 0).sum()), body=abs(p[-1] - p[0])))
Z = pd.DataFrame(Z).set_index("tag"); rel = lambda x: x / x.rolling(20, min_periods=15).mean().shift(1)
E = pd.DataFrame({k: rel(Z.body / Z[k]) for k in ("v", "n", "pc")}).dropna()
L = [f"r903a - {len(E)} Tage MNQ 09:30-09:35 | Korrelation der Mengen: v~n {Z.v.corr(Z.n):.2f}, v~Preiswechsel {Z.v.corr(Z.pc):.2f}",
     f"  EFF relativ: Korr Volumen~Tradezahl {E.v.corr(E.n):.2f}, Volumen~Preiswechsel {E.v.corr(E.pc):.2f}",
     f"  EFF > 1 gleich eingestuft: Tradezahl {((E.v > 1) == (E.n > 1)).mean():.0%}, Preiswechsel {((E.v > 1) == (E.pc > 1)).mean():.0%}"]
print("\n".join(L)); open("r903a_log.txt", "w").write("\n".join(L) + "\n"); Z.to_parquet("r903a_mnq_eroeffnung.parquet")
