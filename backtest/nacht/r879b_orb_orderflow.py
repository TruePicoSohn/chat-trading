# r879 B: MNQ-Ticks (Aggressor) in der ORB-Kerze 09:30-09:35 ET als Hilfe fuer den Nasdaq-ORB. Vorab r879_vorab.json (Commit d6de483). Aufruf: cd backtest/nacht && python3 r879b_orb_orderflow.py
import sys, glob, numpy as np, pandas as pd
from math import erf, sqrt
sys.path.insert(0, "/home/user/btc"); from lesen import lies
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
F = {}
for f in sorted(glob.glob("/home/user/btc/databento/MNQ_trades/20*/*.parquet")):
    tag = pd.Timestamp(f[-18:-8])
    if tag.day_of_week >= 5: continue
    a = (tag + pd.Timedelta(hours=9, minutes=30)).tz_localize("America/New_York").tz_convert("UTC").value; b = a + 5 * 60 * 10**9
    d = lies(f); d = d.to_pandas() if hasattr(d, "to_pandas") else d; d = d[(d.t >= a) & (d.t < b)]
    if len(d) < 100: continue
    d = d[d.inst == d.groupby("inst")["size"].sum().idxmax()]                    # Hauptkontrakt
    buy, sell = d["size"][d.side == "B"].sum(), d["size"][d.side == "A"].sum(); F[tag] = (buy - sell, buy + sell)
F = pd.DataFrame(F, index=["delta", "vol"]).T.sort_index(); F["vmed"] = F.vol.rolling(20, min_periods=10).median().shift(1)
X = pd.read_parquet("r866_trades.parquet"); B = X[X.bot == "ORB"].set_index("tag")[["d", "R"]]; B = B[B.index.isin(F.index)].join(F)
q(f"r879 B - ORB-Tage mit Ticks: {len(B)} ({B.index.min().date()} - {B.index.max().date()}), Ticktage gesamt {len(F)}")
d = B.d; Z = {"O1": np.sign(B.delta) == d, "O2": (np.sign(B.delta) == d) & (B.delta.abs() / B.vol > 0.1), "O3": B.vol > B.vmed, "O4": np.sign(B.delta) == -d}
grenze = pd.Timestamp("2025-12-01"); L, P = B.index < grenze, B.index >= grenze; ERG = []
for k, ag in Z.items():
    ag = ag.fillna(False).astype(bool).values; a1, b1 = B.R[L & ag], B.R[L & ~ag]
    if min(len(a1), len(b1)) < 30: q(f"  {k}: zu wenige ({len(a1)}/{len(b1)})"); continue
    t = (a1.mean() - b1.mean()) / sqrt(a1.var() / len(a1) + b1.var() / len(b1)); w = B.R * np.where(ag, 1.5, 0.5)
    ERG.append(dict(f=k, nA=len(a1), nD=len(b1), mA=a1.mean(), mD=b1.mean(), p=pw(t), mA2=B.R[P & ag].mean(), mD2=B.R[P & ~ag].mean(), nA2=int((P & ag).sum()),
                    sh0=sh(B.R[P]), shW=sh(w[P]), pf0=pf(B.R[P]), pfH=pf(B.R[P & ag])))
E = pd.DataFrame(ERG).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & (E.mA2 > E.mD2) & (E.shW > E.sh0) & (E.pfH > E.pf0)
q(f"  {m} Hypothesen | BH: {E.bh.sum()} | bestaetigt: {E.ok.sum()}  (Delta in Richtung bei {(np.sign(B.delta) == d).mean():.0%} der ORB-Tage)")
for r in E.itertuples():
    q(f"  {r.f}: Lernen n {r.nA}/{r.nD} R {r.mA:+.3f}/{r.mD:+.3f} p {r.p:.4f} | Pruefen R {r.mA2:+.3f}/{r.mD2:+.3f} (n {r.nA2}) | Sharpe {r.sh0:.3f}/{r.shW:.3f} | PF {r.pf0:.2f}/{r.pfH:.2f} | {'BH' if r.bh else '-'} {'J' if r.ok else '-'}")
F.to_parquet("r879b_orb_delta.parquet"); open("r879b_log.txt", "w").write("\n".join(LOG) + "\n")
