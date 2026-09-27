# Runde 187: FEHLERPRUEFUNG Scalping (r186).
# (1) Verzerrung durch "Stop zuerst in der Sekunde": Stichprobe von Scalps auf ROHEN TICKS in echter Reihenfolge nachrechnen und mit Sekunden-Ergebnis vergleichen.
# (2) S5 korrigiert (runde Marke aus der ERoeffnung der Kerze) und Luecken-Ausstieg korrigiert (letzter Kurs VOR der Luecke).
import os, numpy as np, pandas as pd, numba
TICK = 0.25
SG = pd.read_parquet("nacht/r186_trades.parquet")
@numba.njit(cache=True)
def tick_scalp(tt, pp, st_ms, d, tp_p, sl_p, maxms):
    out = np.full(len(st_ms), np.nan)
    for q in range(len(st_ms)):
        i = np.searchsorted(tt, st_ms[q])
        if i >= len(tt) or tt[i] - st_ms[q] > 5000: continue
        dq = d[q]; e = pp[i] + dq * TICK; sl = e - dq * sl_p; tp = e + dq * tp_p; x = np.nan
        for j in range(i + 1, len(tt)):
            if tt[j] - tt[i] >= maxms or tt[j] - tt[j - 1] > 600000: x = pp[j - 1] - dq * TICK; break
            if dq * (pp[j] - sl) <= 0: x = pp[j] - dq * TICK; break
            if dq * (pp[j] - tp) >= TICK: x = tp; break
        if x == x: out[q] = (x - e) * dq * 2.0 - 2.48
    return out
rng = np.random.default_rng(1); tage = rng.choice(sorted(SG.tag.unique()), 25, replace=False); X = SG[SG.tag.isin(tage)].copy()
res = []
for tag in [str(x) for x in tage]:
    vor = (pd.Timestamp(tag) - pd.offsets.BDay(1)).strftime("%Y-%m-%d")
    fs = [f"daten/ticks_MNQ/trades_asien/{vor}.parquet", f"daten/ticks_MNQ/trades_london/{tag}.parquet", f"daten/ticks_MNQ/trades/{tag}.parquet", f"daten/ticks_MNQ/trades_nachmittag/{tag}.parquet"]
    x = pd.concat([pd.read_parquet(f, columns=["t", "price"]) for f in fs if os.path.exists(f)]).sort_values("t", kind="stable")
    tt = x.t.to_numpy(np.int64); pp = x.price.to_numpy(float); g = X[X.tag == tag]
    for (tp_p, sl_p) in ((2, 2), (4, 4), (8, 8), (12, 6)):
        v = tick_scalp(tt, pp, (g.st.to_numpy(np.int64) * 1000), g.dr.to_numpy(np.int64), float(tp_p), float(sl_p), 900000)
        res.append(pd.DataFrame({"paar": f"{tp_p}/{sl_p}", "setup": g.setup.to_numpy(), "sek": g[f"{tp_p}/{sl_p}|mit"].to_numpy(), "tick": v}))
R = pd.concat(res).dropna()
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum()
print(f"== (1) Stichprobe {len(R):,} Scalps an 25 Tagen: Sekunden-Rechnung vs. ROHE TICKS (echte Reihenfolge)")
for p, g in R.groupby("paar"):
    print(f"  Ziel/Stop {p:5s}: Sekunden Ø {g.sek.mean():+.2f} $ PF {pf(g.sek.to_numpy()):.2f} Treffer {(g.sek > 0).mean():.0%} | Ticks Ø {g.tick.mean():+.2f} $ PF {pf(g.tick.to_numpy()):.2f} Treffer {(g.tick > 0).mean():.0%} | gleiches Ergebnis {(np.abs(g.sek - g.tick) < 0.01).mean():.0%}")
print(f"  Brutto vor Kosten (Ticks, alle Paare): Ø {R.tick.mean() + 3.48:+.2f} $ je Scalp (Kosten 3,48 $)")
