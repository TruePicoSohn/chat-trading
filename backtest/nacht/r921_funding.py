# r921: BTC-Funding als adaptive Bestaetigung BTC_T1/T2. Vorab r921_vorab.json. Aufruf: cd backtest/nacht && python3 r921_funding.py
import numpy as np, pandas as pd
s19 = open("r919_breit_adaptiv.py").read(); exec(s19[:s19.index("X = pd.read_parquet")])
f = pd.read_parquet("/home/user/btc/binance/funding/funding.parquet"); f = f[f.sym == "BTC"].sort_values("zeit")
f["t"] = pd.to_datetime(f.zeit).dt.tz_localize("UTC") if pd.to_datetime(f.zeit).dt.tz is None else pd.to_datetime(f.zeit)
f["rel"] = f.last_funding_rate - f.last_funding_rate.rolling(90, min_periods=45).median().shift(1)
X = pd.read_parquet("r866_trades.parquet"); E = []
q(f"r921 - BTC-Funding {len(f)} Termine {f.t.iloc[0].date()} - {f.t.iloc[-1].date()}")
for bot, n in (("BTC_T1", 150), ("BTC_T2", 80)):
    B = X[X.bot == bot].set_index("tag").sort_index()
    ein = (B.index + pd.Timedelta(hours=11)).tz_localize("America/New_York").tz_convert("UTC")
    i = np.searchsorted(f.t.values, ein.values, side="left") - 1; rel = np.where(i >= 0, f.rel.values[np.maximum(i, 0)], np.nan)
    B = B.assign(rel=rel).dropna(subset=["rel"]); B = B[B.rel != 0]
    gegen = ((B.rel > 0) & (B.d == -1)) | ((B.rel < 0) & (B.d == 1))
    for k, b in ((f"{'F1' if bot == 'BTC_T1' else 'F3'} {bot} gegen Menge", gegen), (f"{'F2' if bot == 'BTC_T1' else 'F4'} {bot} mit Menge", ~gegen)):
        p, beide, s0, s1, m_ = bewerte(B, b, n, 2022); E.append(dict(k=k, p=p, beide=beide, txt=f"n {m_:3d} | Sharpe {s0:.3f}->{s1:.3f} | b/nicht {B.R[b].mean():+.3f}/{B.R[~b].mean():+.3f} (Anteil {b.mean():.0%})"))
E = pd.DataFrame(E).sort_values("p").reset_index(drop=True); m = len(E)
E["bh"] = E.p <= 0.10 * (np.arange(m) + 1) / m; E["bh"] = E.bh[::-1].cummax()[::-1]; E["ok"] = E.bh & E.beide & (E.p < 0.05)
q(f"  {m} Hypothesen | BH q 0,10: {E.bh.sum()} | BESTANDEN: {E.ok.sum()}")
for r in E.itertuples(): q(f"  {r.k:22s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("r921_log.txt", "w").write("\n".join(LOG) + "\n")
