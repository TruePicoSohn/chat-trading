# Runde 331: Gegenprobe der BTC-Empfehlung auf ETH und SOL (gleiche Regel ohne Anpassung: Ichimoku 9/26/52 nur long + Choppiness(14) < 50, Tageskerzen 24/7, 20 Bp).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for sym in ("btc", "eth", "sol"):
    b = pd.read_parquet(f"daten/{sym}_binance_1m_247.parquet"); b.index = pd.to_datetime(b.t, unit="s", utc=True)
    x = b.resample("1D").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).dropna(); h, l, c = x.h.to_numpy(), x.l.to_numpy(), x.c.to_numpy()
    ret = np.r_[0, np.diff(np.log(c))]; jahr = x.index.year.to_numpy(); per = np.where(jahr <= 2023, 0, np.where(jahr <= 2025, 1, 2))
    tk = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()).to_numpy() / 2; kj = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()).to_numpy() / 2
    sa = pd.Series((tk + kj) / 2).shift(26).to_numpy(); sb = ((pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2).shift(26).to_numpy()
    tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))
    chop = 100 * np.log10(pd.Series(tr).rolling(14).sum().to_numpy() / (pd.Series(h).rolling(14).max() - pd.Series(l).rolling(14).min()).to_numpy()) / np.log10(14)
    for nm, pos in (("Ichimoku long + Chop<50", ((c > np.fmax(sa, sb)) & (tk > kj) & (chop < 50)).astype(float)), ("Ichimoku long ohne Filter", ((c > np.fmax(sa, sb)) & (tk > kj)).astype(float)),
                    ("Kaufen und Halten", np.ones(len(c)))):
        ps = np.r_[0, pos[:-1]]; r = ps * ret - np.abs(np.diff(np.r_[0, ps])) * 20 / 1e4 / 2; eq = np.exp(np.cumsum(r))
        q = [pf(r[(per == k) & (r != 0)]) for k in range(3)]; dd = (eq / np.maximum.accumulate(eq) - 1).min()
        print(f"{sym.upper():4s} {nm:28s} PF {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} | 100 EUR -> {100 * eq[-1]:6.0f} EUR | max. Rueckgang {dd * 100:4.0f} % | " +
              " ".join(f"{y}:{(np.exp(r[jahr == y].sum()) - 1) * 100:+4.0f}%" for y in range(2021, 2027)))
