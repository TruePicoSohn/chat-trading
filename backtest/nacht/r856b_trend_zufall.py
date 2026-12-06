# r856b (Nachpruefung, NICHT vorab - beschreibend): BTC Tages-Trend T1 (Schluss > SMA50 long) gegen Zufall mit gleicher Haltedauer und gegen Kaufen-und-Halten.
# Aufruf: cd backtest/nacht && python3 r856b_trend_zufall.py
import glob, zipfile, numpy as np, pandas as pd
src = open("r856_btc_weiter.py").read(); exec(src[src.index("LOG = []"):src.index("E, SER = {}, {}")].replace("q(f", "print(f"))
Dd = D.dropna(); C_, O_ = Dd.C.values, Dd.O.values; idx = Dd.index; s50 = Dd.C.rolling(50).mean().values
tr_, pos = [], 0
for i in range(100, len(Dd) - 1):
    want = 1 if C_[i] > s50[i] else 0
    if pos == 1 and want == 0: tr_.append((t0, i + 1)); pos = 0
    elif pos == 0 and want == 1: pos = 1; t0 = i + 1
tr_ = [(a, b) for a, b in tr_ if idx[a] >= pd.Timestamp("2019-01-01")]
net = lambda a, b: (O_[b] - O_[a]) / O_[a] - KOST - HALT * (b - a)
ist = np.array([net(a, b) for a, b in tr_]); dauer = np.array([b - a for a, b in tr_]); lo, hi = min(a for a, _ in tr_), max(b for _, b in tr_)
rng = np.random.default_rng(856); zuf = []
for _ in range(2000):
    s = 0.0
    for du in dauer:
        a = rng.integers(lo, hi - du); s += net(a, a + du)
    zuf.append(s)
zuf = np.array(zuf); bh = (O_[hi] - O_[lo]) / O_[lo]
print(f"r856b - T1: {len(ist)} Trades, Summe {100 * ist.sum():+.0f} %, im Markt {dauer.sum() / (hi - lo):.0%} der Tage | Zufall gleiche Dauern: Median {100 * np.median(zuf):+.0f} %, "
      f"95 %-Grenze {100 * np.quantile(zuf, 0.95):+.0f} % -> Rang-p {np.mean(zuf >= ist.sum()):.3f} | Kaufen-und-Halten (ohne Haltekosten) {100 * bh:+.0f} %")
j = np.array([idx[a].year for a, _ in tr_])
for y0, y1 in ((2019, 2022), (2023, 2026)):
    m = (j >= y0) & (j <= y1); print(f"  {y0}-{y1}: Summe {100 * ist[m].sum():+.0f} %, groesster Verlust {100 * ist[m].min():+.1f} %, Trades {m.sum()}")
open("r856b_log.txt", "w").write(f"T1 Summe {100 * ist.sum():+.0f} %, Zufall Median {100 * np.median(zuf):+.0f} %, 95 % {100 * np.quantile(zuf, 0.95):+.0f} %, Rang-p {np.mean(zuf >= ist.sum()):.3f}\n")
