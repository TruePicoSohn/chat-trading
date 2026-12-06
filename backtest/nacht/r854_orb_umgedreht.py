# r854 (beschreibend, Nutzerfrage): ORB 5 Min umgedreht. (a) Gegenrichtung, gleicher Stop 0,1 ATR / Ziel 10R. (b) Spiegelbild: Gegenrichtung, Ziel 1R, Stop 10R
# (= genau die andere Seite jedes ORB-Trades, Treffer ~80 %). NQ 1-Min 2010-2026, Kosten 0,006 %. Aufruf: cd backtest/nacht && python3 r854_orb_umgedreht.py
import glob, numpy as np, pandas as pd, numba
s9 = open("r849_ausstiege.py").read(); exec(s9[s9.index("@numba.njit(cache=True)"):s9.index("RASTER =")].replace("@numba.njit(cache=True)", "@numba.njit"))
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
K.index = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
mi = K.index.hour * 60 + K.index.minute; K = K[(mi >= 570) & (mi < 960)].copy(); K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
sp, Z = [], []
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300: continue
    if len(sp) >= 14 and g.m.iloc[0] == 570:
        atr = float(np.mean(sp[-14:])); m, o, h, l, c = g.m.values, g.o.values, g.h.values, g.l.values, g.c.values; i5 = np.searchsorted(m, 575)
        if i5 < len(m) and m[i5] == 575:
            bd = c[i5 - 1] - o[0]
            if bd != 0 and abs(bd) > 0.1 * atr:
                d = 1 if bd > 0 else -1; e = o[i5]; R = 0.1 * atr; k = 0.00006 * e
                Z.append(dict(tag=tag, orig=(aus(m, o, h, l, c, i5, e, d, R, 10.0, 0, 0, 0, 955, 0) - k) / R,
                              gegen=(aus(m, o, h, l, c, i5, e, -d, R, 10.0, 0, 0, 0, 955, 0) - k) / R,
                              spiegel=(aus(m, o, h, l, c, i5, e, -d, 10 * R, 0.1, 0, 0, 0, 955, 0) - k) / R))
    sp.append(g.h.max() - g.l.min())
R = pd.DataFrame(Z).set_index("tag"); pf = lambda x: x[x > 0].sum() / -x[x < 0].sum(); LOG = ["r854 - ORB 5 Min umgedreht, NQ 2010-2026, R je Trade (1R = 0,1 ATR), Kosten 0,006 %"]
for nm, txt in (("orig", "ORB wie im Bot (mit Kerze, Stop 1R, Ziel 10R)"), ("gegen", "(a) Gegenrichtung, Stop 1R, Ziel 10R"), ("spiegel", "(b) Spiegelbild: Gegenrichtung, Ziel 1R, Stop 10R")):
    x = R[nm]; j = x.index.year
    LOG.append(f"  {txt:52s} Treffer {(x > 0).mean():4.0%} | PF {pf(x):.2f} (2010-17 {pf(x[j <= 2017]):.2f}, 2018-26 {pf(x[j >= 2018]):.2f}) | Summe {x.sum():+6.0f} R | 2026 {x[j == 2026].sum():+.0f} R")
print("\n".join(LOG)); open("r854_log.txt", "w").write("\n".join(LOG) + "\n")
