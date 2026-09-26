# Runde 156: Mikrostruktur-Analyse auf ECHTEN MBT-Ticks (CME Micro-Bitcoin, 2025-01 bis 2026-09): WAS kommt VOR einer Preisbewegung?
# Minuten-Merkmale aus jedem Trade (Aggressor B=Kauf/A=Verkauf): Delta, Delta-Anteil, Delta grosser Orders (>= 10 Kontrakte), Anzahl Trades, Volumen,
# Sweeps (mehrere Preisstufen in derselben Millisekunde), Absorption (viel Delta, wenig Preisbewegung), Divergenz Preis vs. Delta, jeweils 1/5/15/60 Min.
# Ziel: kuenftige Rendite 5/15/60 Min (Basispunkte). Masszahl: Rang-Korrelation (IC) und Differenz oberstes vs. unterstes Zehntel, 2025 und 2026 GETRENNT.
# Kosten MBT: 4 $ Gebuehr + 2 Ticks Schlupf = ca. 5 Bp je Runde -> nur Effekte > 5 Bp sind handelbar.
import glob, numpy as np, pandas as pd
rows = []
for f in sorted(glob.glob("daten/ticks_MBT/trades/*.parquet")):
    x = pd.read_parquet(f)
    if len(x) < 100: continue
    x = x.sort_values("t", kind="stable"); sg = np.where(x.side == "B", 1, np.where(x.side == "A", -1, 0)); sz = x["size"].to_numpy(float); px = x.price.to_numpy(float)
    mi = x.t.to_numpy() // 60000
    df = pd.DataFrame({"mi": mi, "d": sg * sz, "v": sz, "big": np.where(sz >= 10, sg * sz, 0), "px": px, "t": x.t.to_numpy()})
    # Sweep: in derselben Millisekunde >= 3 verschiedene Preise (aggressive Order frisst mehrere Stufen)
    g = df.groupby("t").agg(np_=("px", "nunique"), d=("d", "sum"), mi=("mi", "first"))
    sw = g[g.np_ >= 3]; sweep = (np.sign(sw.d)).groupby(sw.mi).sum()
    m = df.groupby("mi").agg(c=("px", "last"), o=("px", "first"), h=("px", "max"), l=("px", "min"), d=("d", "sum"), v=("v", "sum"), n=("d", "size"), big=("big", "sum"))
    m["sweep"] = sweep.reindex(m.index).fillna(0); rows.append(m)
M = pd.concat(rows); M = M[~M.index.duplicated()].sort_index()
idx = np.arange(M.index.min(), M.index.max() + 1); M = M.reindex(idx)
M["c"] = M.c.ffill(); M[["d", "v", "n", "big", "sweep"]] = M[["d", "v", "n", "big", "sweep"]].fillna(0)
aktiv = M.v.rolling(60, min_periods=1).sum() > 0     # Handelspausen (Wochenende, 17-18 Uhr) ausschliessen
lc = np.log(M.c)
F = pd.DataFrame(index=M.index)
for w in (1, 5, 15, 60):
    dv = M.d.rolling(w).sum(); vv = M.v.rolling(w).sum()
    F[f"Delta-Anteil {w}m"] = dv / vv.replace(0, np.nan)
    F[f"Rendite {w}m"] = lc.diff(w) * 1e4
    F[f"Grosse Orders Delta {w}m"] = M.big.rolling(w).sum() / vv.replace(0, np.nan)
    F[f"Sweeps netto {w}m"] = M.sweep.rolling(w).sum()
    F[f"Volumen rel. {w}m"] = vv / M.v.rolling(1440, min_periods=200).mean() / w
    F[f"Trades rel. {w}m"] = M.n.rolling(w).sum() / M.n.rolling(1440, min_periods=200).mean() / w
    # Absorption: starkes Delta, aber Preis bewegt sich kaum/entgegen -> Vorzeichen = Richtung des Deltas, Staerke = |Delta| / (|Rendite|+1)
    F[f"Absorption {w}m"] = np.sign(dv) * (dv.abs() / vv.replace(0, np.nan)) / (1 + (lc.diff(w) * 1e4).abs())
    F[f"Divergenz {w}m"] = np.sign(lc.diff(w)) * -np.sign(dv) * (lc.diff(w) * 1e4).abs()      # >0: Preis rauf, Delta runter (oder umgekehrt)
tz = pd.to_datetime(M.index * 60, unit="s", utc=True).tz_convert("America/New_York")
F["Stunde NY"] = tz.hour
Z = {h: (lc.shift(-h) - lc) * 1e4 for h in (5, 15, 60)}
jahr = tz.year.to_numpy(); ok = aktiv.to_numpy() & (M.v.rolling(5).sum() > 0).to_numpy()
F.to_pickle("nacht/r156_F.pkl"); pd.to_pickle((Z, jahr, ok, M[["c", "o", "h", "l", "v", "d"]]), "nacht/r156_Z.pkl")
res = []
for col in F.columns:
    if col == "Stunde NY": continue
    for h, z in Z.items():
        for y in (2025, 2026):
            s = ok & (jahr == y) & F[col].notna().to_numpy() & z.notna().to_numpy()
            a, b = F[col].to_numpy()[s], z.to_numpy()[s]
            if len(a) < 5000: continue
            ic = pd.Series(a).rank().corr(pd.Series(b).rank())
            q = pd.qcut(pd.Series(a).rank(method="first"), 10, labels=False); top = b[q.to_numpy() == 9].mean(); bot = b[q.to_numpy() == 0].mean()
            res.append(dict(merkmal=col, h=h, jahr=y, ic=ic, top=top, bot=bot, spread=top - bot))
R = pd.DataFrame(res); R.to_pickle("nacht/r156_R.pkl")
P = R.pivot_table(index=["merkmal", "h"], columns="jahr", values=["ic", "spread"])
P.columns = [f"{a}_{b}" for a, b in P.columns]
P["gleich"] = np.sign(P.ic_2025) == np.sign(P.ic_2026); P["min_abs_spread"] = np.minimum(P.spread_2025.abs(), P.spread_2026.abs()) * P.gleich
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
print("== Merkmale mit GLEICHER Richtung 2025 und 2026, sortiert nach kleinerem Zehntel-Abstand (Bp, oberstes minus unterstes Zehntel):")
print(P[P.gleich].sort_values("min_abs_spread", ascending=False).head(40).round(3).to_string())
print("\n== Tageszeit (NY): Ø Rendite der naechsten 60 Min je Stunde (Bp), 2025 / 2026:")
hh = pd.DataFrame({"h": F["Stunde NY"].to_numpy(), "z": Z[60].to_numpy(), "j": jahr, "ok": ok}); hh = hh[hh.ok]
print(hh.groupby(["h", "j"]).z.mean().unstack().round(1).T.to_string())
