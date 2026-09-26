# Runde 161: Kapitulations-Kauf (Regel r158/r159 unveraendert: 60-Min-Absturz <= -4 Sigma der letzten 7 Tage, Long 60 Min, kein Stop)
# (a) TICK-GENAU auf MBT: Einstieg erster Trade NACH Ende der Signalminute +1 Tick (5 Pkt), Ausstieg erster Trade nach 60 Min -1 Tick, 4 $ Gebuehr, 0,1 BTC.
# (b) Uebertragbarkeit auf Aktienindex/Gold-Futures (1m-Kerzen 2021-2026): MNQ, ES, MGC, MCL - Kosten je Markt real (Gebuehr + 1 Tick je Seite).
import sys, glob; sys.path.insert(0, "nacht"); sys.path.insert(0, ".")
import numpy as np, pandas as pd, r158, markt
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
M = r158.mbt(); z, v, s = r158.merkmale(M)
ev = np.flatnonzero((z <= -4.0) & np.isfinite(s)); keep = []; last = -10**9
for i in ev:
    if i - last >= 60: keep.append(i); last = i
T = []; files = {f[-18:-8]: f for f in glob.glob("daten/ticks_MBT/trades/*.parquet")}; cache = {}
def ticks_ab(ms):
    tag = pd.Timestamp(ms, unit="ms").strftime("%Y-%m-%d"); out = []
    for dt in (tag, (pd.Timestamp(ms, unit="ms") + pd.Timedelta(days=1)).strftime("%Y-%m-%d")):
        if dt in files:
            if dt not in cache: cache[dt] = pd.read_parquet(files[dt], columns=["t", "price"]).sort_values("t")
            out.append(cache[dt])
    return pd.concat(out) if out else None
for i in keep:
    m = int(M.index[i]); t0 = (m + 1) * 60000; t1 = t0 + 60 * 60000; x = ticks_ab(t0)
    if x is None: continue
    a = x[x.t >= t0]; b = x[x.t >= t1]
    if len(a) == 0 or len(b) == 0 or a.t.iloc[0] - t0 > 120000 or b.t.iloc[0] - t1 > 300000: continue
    e = a.price.iloc[0] + 5; xp = b.price.iloc[0] - 5; T.append((pd.Timestamp(t0, unit="ms"), (xp - e) * 0.1 - 4.0, (xp - e) / e * 1e4))
T = pd.DataFrame(T, columns=["zeit", "usd", "bp"])
print(f"== (a) MBT tick-genau: {len(T)} Trades | Ø {T.usd.mean():+.2f} $ je Kontrakt ({T.bp.mean():+.1f} Bp brutto nach Schlupf) | Treffer {(T.usd > 0).mean():.0%} | PF {pf(T.usd):.2f} | Summe {T.usd.sum():+,.0f} $")
for y, g in T.groupby(T.zeit.dt.year): print(f"     {y}: {len(g)} Trades, PF {pf(g.usd):.2f}, Summe {g.usd.sum():+,.0f} $")
T.to_pickle("nacht/r161_mbt.pkl")
print("\n== (b) gleiche Regel auf anderen Futures (1m-Kerzen, Einstieg naechste Eroeffnung, 60 Min):")
for m_, tick, pv in (("MNQ", 0.25, 2.0), ("ES", 0.25, 5.0), ("MGC", 0.1, 10.0), ("MCL", 0.01, 100.0)):
    d = markt.lade(m_); d = d.set_index((d.t // 60).astype(np.int64)); d = d[~d.index.duplicated()]
    d = d.reindex(np.arange(d.index.min(), d.index.max() + 1)); d["c"] = d.c.ffill()
    for k in "ohl": d[k] = d[k].fillna(d.c)
    d["v"] = d.v.fillna(0); zz, vv, ss = r158.merkmale(d)
    for Z in (3.5, 4.0):
        e_ = np.flatnonzero((zz <= -Z) & np.isfinite(ss) & (d.v.rolling(5).sum().to_numpy() > 0)); u = []; yy = []; last = -10**9
        o, c = d.o.to_numpy(), d.c.to_numpy()
        for i in e_:
            if i - last < 60 or i + 61 >= len(d): continue
            last = i; en = o[i + 1] + tick; ex = c[i + 60] - tick
            if not (np.isfinite(en) and np.isfinite(ex)): continue
            u.append((ex - en) * pv - 2.48); yy.append(pd.Timestamp(int(d.index[i]) * 60, unit="s").year)
        u = np.array(u); yy = np.array(yy)
        print(f"  {m_:4s} Z {Z}: {len(u)} Trades, Ø {u.mean():+.1f} $ je Kontrakt, Treffer {(u > 0).mean():.0%}, PF {pf(u):.2f} | " + " ".join(f"{y}:{pf(u[yy == y]):.2f}" for y in sorted(set(yy))))
