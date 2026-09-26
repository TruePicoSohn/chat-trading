# Runde 178: MNQ NACHT (Asien 18:00-00:00 + London/Vorboerse 00:00-09:30), ECHTE Ticks 2026.
# (a) Tagesebene: Orderflow/Preis der Nacht (Asien, London getrennt) -> Rendite NY 09:30-10:30, 09:30-16:00 und Erfolg der ORB-Strategien B/C (r176).
# (b) Tiefensuche in der Nacht: Entscheidung jede volle Stunde 19:00-08:00, Haltedauer 30/60/120 Min, Kombinationen 1-3 Bedingungen, Kosten 1,74 Pkt.
#     Lernen Jan-Apr, Validieren Mai-Jun, Endpruefung Jul-Sep; NULL durch vertauschte Tage.
import sys, glob, os; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, r175
def lese(f):
    x = pd.read_parquet(f).sort_values("t", kind="stable"); return x
def grid(teile):
    x = pd.concat(teile).drop_duplicates().sort_values("t", kind="stable")
    z = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); m = (z.dt.hour * 60 + z.dt.minute).to_numpy(); sm = (m - 1080) % 1440   # 0 = 18:00
    sg = np.where(x.side == "B", 1, np.where(x.side == "A", -1, 0)); sz = x["size"].to_numpy(float); px = x.price.to_numpy(float)
    df = pd.DataFrame({"sm": sm, "d": sg * sz, "v": sz, "big": np.where(sz >= 10, sg * sz, 0), "px": px, "t": x.t.to_numpy()})
    g = df.groupby("t").agg(np_=("px", "nunique"), d=("d", "sum"), sm=("sm", "first")); sw = g[g.np_ >= 3]; sweep = np.sign(sw.d).groupby(sw.sm).sum()
    mm = df.groupby("sm").agg(o=("px", "first"), c=("px", "last"), d=("d", "sum"), v=("v", "sum"), n=("d", "size"), big=("big", "sum"))
    mm["sweep"] = sweep.reindex(mm.index).fillna(0); mm = mm.reindex(np.arange(0, 1320)); mm["c"] = mm.c.ffill().bfill(); mm["o"] = mm.o.fillna(mm.c)
    return mm.fillna(0)
tage = []; A = {k: [] for k in ("o", "c", "d", "v", "n", "big", "sweep")}
for f in sorted(glob.glob("daten/ticks_MNQ/trades_london/*.parquet")):
    tag = f[-18:-8]; vor = (pd.Timestamp(tag) - pd.offsets.BDay(1)).strftime("%Y-%m-%d")
    teile = [lese(f)]
    for g_ in (f"daten/ticks_MNQ/trades_asien/{vor}.parquet", f"daten/ticks_MNQ/trades/{tag}.parquet", f"daten/ticks_MNQ/trades_nachmittag/{tag}.parquet"):
        if os.path.exists(g_): teile.append(lese(g_))
    if not os.path.exists(f"daten/ticks_MNQ/trades_asien/{vor}.parquet") or not os.path.exists(f"daten/ticks_MNQ/trades/{tag}.parquet"): continue
    m = grid(teile); tage.append(tag)
    for k in A: A[k].append(m[k].to_numpy())
A = {k: np.array(v) for k, v in A.items()}; tage = np.array(tage); nT, L = A["c"].shape; lc = np.log(A["c"]); lo = np.log(A["o"])
S = lambda hhmm: ((hhmm // 100) * 60 + hhmm % 100 - 1080) % 1440
print(f"Tage mit Asien + London + NY: {nT}")
# (a) Tagesebene
def fen(a, b): return slice(S(a), S(b))
feat = {}
for nm, (a, b) in (("Asien", (1800, 2359)), ("London", (200, 830)), ("Vorboerse", (830, 930))):
    s_ = fen(a, b); v = A["v"][:, s_].sum(1)
    feat[f"{nm} Delta-Anteil"] = A["d"][:, s_].sum(1) / np.maximum(v, 1); feat[f"{nm} Sweeps netto"] = A["sweep"][:, s_].sum(1)
    feat[f"{nm} grosse Orders"] = A["big"][:, s_].sum(1) / np.maximum(v, 1); feat[f"{nm} Rendite"] = (lc[:, s_.stop - 1] - lc[:, s_.start]) * 1e4
ziel = {"NY 09:30-10:30": (lc[:, S(1030) - 1] - lo[:, S(930)]) * 1e4, "NY 09:30-16:00": (lc[:, S(1559)] - lo[:, S(930)]) * 1e4}
lern = tage < "2026-06-01"
print("\n== (a) Rang-Korrelation Nacht-Merkmal -> NY-Rendite (Jan-Mai | Jun-Sep):")
for fn, x in feat.items():
    print(f"  {fn:26s} " + " | ".join(f"{zn}: {pd.Series(x[lern]).rank().corr(pd.Series(z[lern]).rank()):+.2f} / {pd.Series(x[~lern]).rank().corr(pd.Series(z[~lern]).rank()):+.2f}" for zn, z in ziel.items()))
# (b) Tiefensuche Nacht
F = {}
rs = lambda x, w: pd.DataFrame(x).T.rolling(w).sum().T.to_numpy()
for w in (15, 60):
    dv, vv = rs(A["d"], w), rs(A["v"], w); r = np.c_[np.full((nT, w), np.nan), (lc[:, w:] - lc[:, :-w])] * 1e4
    F[f"Delta-Anteil {w}m"] = dv / np.where(vv > 0, vv, np.nan); F[f"Rendite {w}m"] = r; F[f"Sweeps {w}m"] = rs(A["sweep"], w)
    F[f"Grosse Orders {w}m"] = rs(A["big"], w) / np.where(vv > 0, vv, np.nan); F[f"Volumen rel {w}m"] = vv / w / np.maximum(np.nanmean(A["v"][:, :S(930)], 1)[:, None], 1e-9)
    F[f"Divergenz {w}m"] = np.sign(r) * -np.sign(dv) * np.abs(r)
F["Rendite seit 18:00"] = (lc - lc[:, [0]]) * 1e4
X = {}; Y = {}
for hh in list(range(1900, 2400, 100)) + list(range(0, 900, 100)):
    k = S(hh); X[hh] = {n: v[:, k - 1] for n, v in F.items()}
    for h in (30, 60, 120):
        if k + h > S(929): continue
        Y[(hh, h)] = ((lc[:, k + h] - lo[:, k]) * 1e4, 1.74 / A["o"][:, k] * 1e4)
per = np.where(tage < "2026-05-01", 0, np.where(tage < "2026-07-01", 1, 2)); B = r175.bins(X, per == 0)
cnt, ntest, R = r175.suche(B, Y, per)
print(f"\n== (b) Nacht-Tiefensuche: {ntest:,} Regeln | Ueberlebende {cnt}", flush=True)
rng = np.random.default_rng(5); NU = [r175.suche(B, Y, per, perm=rng.permutation(nT), sammle=False)[0] for _ in range(15)]
print(f"NULL: Median {np.median(NU):.0f}, 95% {np.quantile(NU, .95):.0f}, Max {max(NU)} | echt {cnt} -> besser als {(np.array(NU) < cnt).mean():.0%}")
if len(R):
    pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 100); print(R.sort_values("t_val", ascending=False).head(25).round(2).to_string(index=False))
    print(f"Endpruefung Jul-Sep: im Plus {(R.bp_test > 0).mean():.0%}, Ø {R.bp_test.mean():+.1f} Bp")
