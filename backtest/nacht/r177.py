# Runde 177: MNQ-Tick-Tiefensuche ueber die GANZE NY-Sitzung 2026 (09:15-16:15) + zusaetzliche Endpruefung auf 2025-09..12 (nur Vormittag vorhanden).
# Minuten-Merkmale aus Ticks wie r162 (Delta, Sweeps, grosse Orders, Tempo, Absorption, Divergenz, Rendite, VWAP-Abstand), Entscheidung 10:00-15:30 alle 30 Min,
# Haltedauer 30/60/120 Min / bis 16:00. Lernen 2026-01..05, Validieren 2026-06..09, Endpruefung 2025-09..12 (nur Zeitpunkte, deren Ausstieg vor 12:00 liegt).
import sys, glob, os, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
import r175
L0, L1 = 555, 961
def tag_minuten(tag):
    xs = [pd.read_parquet(f) for f in (f"daten/ticks_MNQ/trades/{tag}.parquet", f"daten/ticks_MNQ/trades_nachmittag/{tag}.parquet") if os.path.exists(f)]
    x = pd.concat(xs).drop_duplicates().sort_values("t", kind="stable")
    z = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); mi = (z.dt.hour * 60 + z.dt.minute).to_numpy()
    sg = np.where(x.side == "B", 1, np.where(x.side == "A", -1, 0)); sz = x["size"].to_numpy(float); px = x.price.to_numpy(float)
    df = pd.DataFrame({"mi": mi, "d": sg * sz, "v": sz, "big": np.where(sz >= 10, sg * sz, 0), "px": px, "pv": px * sz, "t": x.t.to_numpy()})
    g = df.groupby("t").agg(np_=("px", "nunique"), d=("d", "sum"), mi=("mi", "first")); sw = g[g.np_ >= 3]; sweep = np.sign(sw.d).groupby(sw.mi).sum()
    m = df.groupby("mi").agg(o=("px", "first"), c=("px", "last"), d=("d", "sum"), v=("v", "sum"), n=("d", "size"), big=("big", "sum"), pv=("pv", "sum"))
    m["sweep"] = sweep.reindex(m.index).fillna(0); m = m.reindex(np.arange(L0, L1)); m["c"] = m.c.ffill(); m["o"] = m.o.fillna(m.c)
    m[["d", "v", "n", "big", "sweep", "pv"]] = m[["d", "v", "n", "big", "sweep", "pv"]].fillna(0); return m
tage = sorted(set(f[-18:-8] for f in glob.glob("daten/ticks_MNQ/trades/*.parquet")))
tage = [t for t in tage if t >= "2025-09-01"]
A = {k: [] for k in ("o", "c", "d", "v", "n", "big", "sweep", "pv")}; voll = []
for t in tage:
    m = tag_minuten(t); voll.append(os.path.exists(f"daten/ticks_MNQ/trades_nachmittag/{t}.parquet"))
    for k in A: A[k].append(m[k].to_numpy())
A = {k: np.array(v) for k, v in A.items()}; tage = np.array(tage); voll = np.array(voll); nT, L = A["c"].shape
mi = np.arange(L0, L1); rs = lambda x, w: pd.DataFrame(x).T.rolling(w).sum().T.to_numpy()
lc = np.log(A["c"]); lo = np.log(A["o"]); F = {}
for w in (5, 15, 60):
    dv, vv = rs(A["d"], w), rs(A["v"], w); r = np.c_[np.full((nT, w), np.nan), (lc[:, w:] - lc[:, :-w])] * 1e4
    F[f"Delta-Anteil {w}m"] = dv / np.where(vv > 0, vv, np.nan); F[f"Rendite {w}m"] = r; F[f"Sweeps {w}m"] = rs(A["sweep"], w)
    F[f"Grosse Orders {w}m"] = rs(A["big"], w) / np.where(vv > 0, vv, np.nan); F[f"Tempo {w}m"] = rs(A["n"], w) / w / np.maximum(np.nanmean(A["n"][:, :15], 1)[:, None], 1)
    F[f"Absorption {w}m"] = np.sign(dv) * np.abs(dv) / np.where(vv > 0, vv, np.nan) / (1 + np.abs(r)); F[f"Divergenz {w}m"] = np.sign(r) * -np.sign(dv) * np.abs(r)
vw = np.cumsum(np.where(mi >= 570, A["pv"], 0), 1) / np.maximum(np.cumsum(np.where(mi >= 570, A["v"], 0), 1), 1); F["VWAP-Abstand"] = (lc - np.log(np.where(vw > 0, vw, np.nan))) * 1e4
X = {}; Y = {}
for T in range(600, 931, 30):
    k = T - L0; X[T] = {n: v[:, k - 1] for n, v in F.items()}
    for h in (30, 60, 120, "bis 16:00"):
        e = k + h if h != "bis 16:00" else 960 - L0
        if e >= L: continue
        y = (lc[:, e] - lo[:, k]) * 1e4; ende = T + (h if h != "bis 16:00" else 960 - T)
        y[(~voll) & (ende > 719)] = np.nan                                  # 2025: nur Vormittag vorhanden
        Y[(T, h)] = (y, 1.74 / A["o"][:, k] * 1e4)
per = np.where(tage >= "2026-06-01", 1, np.where(tage >= "2026-01-01", 0, 2))
B = r175.bins(X, per == 0); cnt, ntest, R = r175.suche(B, Y, per)
print(f"MNQ ganze Sitzung: {nT} Tage (Lernen {int((per == 0).sum())}, Validieren {int((per == 1).sum())}, Endpruefung 2025 {int((per == 2).sum())}), {ntest:,} Regeln | Ueberlebende: {cnt}", flush=True)
rng = np.random.default_rng(3); NU = []
for i in range(15):
    c_, _, _ = r175.suche(B, Y, per, perm=rng.permutation(nT), sammle=False); NU.append(c_); print(f"  Null {i}: {c_}", flush=True)
NU = np.array(NU); print(f"NULL: Median {np.median(NU):.0f}, 95% {np.quantile(NU, .95):.0f}, Max {NU.max()} | echt {cnt} -> besser als {(NU < cnt).mean():.0%}")
if len(R):
    pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 100); print(R.sort_values("t_val", ascending=False).head(30).round(2).to_string(index=False))
    x = R[R.n_test > 0]; print(f"\nEndpruefung 2025 (nur Regeln mit Ausstieg vor 12:00): {len(x)} Regeln, im Plus {(x.bp_test > 0).mean():.0%}, Ø {x.bp_test.mean():+.1f} Bp")
