# Runde 154: Orderflow-Filter fuer ORB (ECHTE MNQ-Ticks 2026, Aggressor-Seite B=Kauf, A=Verkauf).
# Delta der Box (09:30-09:45 fuer B, 09:15-09:30 fuer A-Box) und Delta der Ausbruchsminute. ORB-Trades wie B (erster 1m-Ausbruch bis 10:45, Stop Box-Gegenseite,
# 3R, flat 16:10, 1m-Kerzen), OHNE und MIT Staerke-Filter. Frage: bringt "Delta in Ausbruchsrichtung" einen Vorteil? Nur 2026 (9 Monate) -> Hinweis, kein Beweis.
import sys, glob; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib
from r147 import simb
d, S, ctx = bib.signale("MNQ"); R_, B_, r60, tt = bib.filter_minute("MNQ", d, S, ctx)
t, o, h, l, c = (d[x].to_numpy() for x in "tohlc"); nm = d.nymin.to_numpy().astype(np.int64)
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d")
DL = {}
for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")):
    x = pd.read_parquet(f, columns=["t", "size", "side"]); z = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
    m = (z.dt.hour * 60 + z.dt.minute).to_numpy(); sg = np.where(x.side == "B", 1, np.where(x.side == "A", -1, 0)) * x["size"].to_numpy()
    vol = x["size"].to_numpy()
    DL[f[-18:-8]] = {"box930": sg[(m >= 570) & (m < 585)].sum() / max(vol[(m >= 570) & (m < 585)].sum(), 1),
                     "box915": sg[(m >= 555) & (m < 570)].sum() / max(vol[(m >= 555) & (m < 570)].sum(), 1), "min": pd.Series(sg).groupby(m).sum(), "vmin": pd.Series(vol).groupby(m).sum()}
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.inf
for nm_ in ("ORB NYSE 09:30 15m", "ORB NYSE 09:30 5m", "ORB US 10:00 15m"):
    j, dr, st = (np.asarray(x) for x in S[nm_]); ok = (st >= 4) & (st <= 150) & np.isin(ny[j], list(DL)); j, dr, st = j[ok], dr[ok].astype(np.int64), st[ok]
    r = simb(t, o, h, l, c, nm, j, dr, st, 3.0, 0.0, 0.0, 0.25, 2.0, 2.48); u = r[:, 0]; k = ~np.isnan(u)
    bx = np.array([DL[ny[q]]["box930"] for q in j]); mm = nm[j]
    brk = np.array([DL[ny[q]]["min"].get(nm[q], 0) / max(DL[ny[q]]["vmin"].get(nm[q], 1), 1) for q in j])
    stark = np.abs(tt[j]) >= 3
    print(f"\n== {nm_} (2026, 3R): alle {k.sum()} Tr PF {pf(u[k]):.2f} {np.nansum(u):+,.0f} $ | mit Staerke {(k & stark).sum()} Tr PF {pf(u[k & stark]):.2f}")
    for fn, msk in (("Box-Delta in Ausbruchsrichtung", bx * dr > 0), ("Box-Delta GEGEN Ausbruch", bx * dr < 0),
                    ("Ausbruchsminute Delta mit Richtung > 10 %", brk * dr > 0.10), ("Ausbruchsminute Delta schwach/gegen", brk * dr <= 0.10)):
        for sn, sm_ in (("", np.ones(len(j), bool)), (" + Staerke", stark)):
            q = k & msk & sm_; print(f"   {fn + sn:52s}: {q.sum():3d} Tr, Treffer {(u[q] > 0).mean():.0%}, PF {pf(u[q]):.2f}, {u[q].sum():+,.0f} $")
