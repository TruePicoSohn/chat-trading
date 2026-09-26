# Runde 162: MNQ-Mikrostruktur am Vormittag (ECHTE Ticks 2026, 09:15-12:00): was sagt die naechsten 5/15/30 Min voraus?
# Merkmale je Minute: Delta-Anteil, Sweeps, grosse Orders (>= 10 Kontrakte), Trade-Tempo, Rendite, Absorption, Abstand zum Box-Hoch/Tief (09:30-09:45), VWAP-Abstand.
# Jan-Mai (Lernen) vs. Jun-Sep (Pruefen): Rang-Korrelation und Zehntel-Abstand. Kosten MNQ ca. 1,5 Pkt je Runde (Gebuehr 2,48 $ + 2 Ticks) -> in Bp ca. 0,6.
import glob, numpy as np, pandas as pd
rows = []
for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")):
    x = pd.read_parquet(f).sort_values("t", kind="stable")
    if len(x) < 1000: continue
    z = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); mi = (z.dt.hour * 60 + z.dt.minute).to_numpy()
    sg = np.where(x.side == "B", 1, np.where(x.side == "A", -1, 0)); sz = x["size"].to_numpy(float); px = x.price.to_numpy(float)
    df = pd.DataFrame({"mi": mi, "d": sg * sz, "v": sz, "big": np.where(sz >= 10, sg * sz, 0), "px": px, "pv": px * sz, "t": x.t.to_numpy()})
    g = df.groupby("t").agg(np_=("px", "nunique"), d=("d", "sum"), mi=("mi", "first")); sw = g[g.np_ >= 3]; sweep = np.sign(sw.d).groupby(sw.mi).sum()
    m = df.groupby("mi").agg(o=("px", "first"), c=("px", "last"), h=("px", "max"), l=("px", "min"), d=("d", "sum"), v=("v", "sum"), n=("d", "size"), big=("big", "sum"), pv=("pv", "sum"))
    m["sweep"] = sweep.reindex(m.index).fillna(0); m = m.reindex(np.arange(555, 720)); m["c"] = m.c.ffill(); m["o"] = m.o.fillna(m.c)
    m[["d", "v", "n", "big", "sweep", "pv"]] = m[["d", "v", "n", "big", "sweep", "pv"]].fillna(0); m["tag"] = f[-18:-8]; m["mi"] = m.index
    box = m.loc[570:584]; m["bH"] = box.h.max(); m["bL"] = box.l.min()
    m["vwap"] = (m.pv.where(m.mi >= 570, 0).cumsum() / m.v.where(m.mi >= 570, 0).cumsum().replace(0, np.nan))
    rows.append(m)
M = pd.concat(rows, ignore_index=True); lc = np.log(M.c); F = pd.DataFrame(index=M.index); g = M.groupby("tag")
for w in (1, 5, 15):
    dv = g.d.transform(lambda s: s.rolling(w).sum()); vv = g.v.transform(lambda s: s.rolling(w).sum())
    F[f"Delta-Anteil {w}m"] = dv / vv.replace(0, np.nan); F[f"Rendite {w}m"] = g.c.transform(lambda s: np.log(s).diff(w)) * 1e4
    F[f"Sweeps {w}m"] = g.sweep.transform(lambda s: s.rolling(w).sum()); F[f"Grosse Orders {w}m"] = g.big.transform(lambda s: s.rolling(w).sum()) / vv.replace(0, np.nan)
    F[f"Tempo {w}m"] = g.n.transform(lambda s: s.rolling(w).sum()) / g.n.transform(lambda s: s.expanding().mean()) / w
    F[f"Absorption {w}m"] = np.sign(dv) * (dv.abs() / vv.replace(0, np.nan)) / (1 + F[f"Rendite {w}m"].abs())
F["Abstand Box-Mitte (Box-Breiten)"] = np.where(M.mi >= 585, (M.c - (M.bH + M.bL) / 2) / (M.bH - M.bL).replace(0, np.nan), np.nan)
F["VWAP-Abstand Bp"] = (np.log(M.c) - np.log(M.vwap)) * 1e4
Zf = {h: (g.c.transform(lambda s: np.log(s).shift(-h)) - np.log(g.o.transform(lambda s: s.shift(-1)))) * 1e4 for h in (5, 15, 30)}
lern = (M.tag < "2026-06-01") & (M.mi >= 575) & (M.mi < 690); pr = (M.tag >= "2026-06-01") & (M.mi >= 575) & (M.mi < 690)
res = []
for c in F.columns:
    for h, zz in Zf.items():
        r = {}
        for nm, sel in (("lern", lern), ("pruef", pr)):
            a = F[c][sel]; b = zz[sel]; ok = a.notna() & b.notna(); a, b = a[ok], b[ok]
            if len(a) < 2000: continue
            q = pd.qcut(a.rank(method="first"), 10, labels=False); r[f"ic_{nm}"] = a.rank().corr(b.rank()); r[f"spread_{nm}"] = b[q == 9].mean() - b[q == 0].mean()
        res.append(dict(merkmal=c, h=h, **r))
R = pd.DataFrame(res); R["gleich"] = np.sign(R.ic_lern) == np.sign(R.ic_pruef); R["min_spread"] = np.minimum(R.spread_lern.abs(), R.spread_pruef.abs()) * R.gleich
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 100)
print("== MNQ-Vormittag: Merkmale mit gleicher Richtung Jan-Mai und Jun-Sep (Zehntel-Abstand in Bp; Kosten ca. 0,6 Bp je Runde):")
print(R[R.gleich].sort_values("min_spread", ascending=False).head(30).round(3).to_string(index=False))
M.to_pickle("nacht/r162_M.pkl"); F.to_pickle("nacht/r162_F.pkl")
