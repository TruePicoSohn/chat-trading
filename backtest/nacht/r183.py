# Runde 183: MNQ verstehen (echte Ticks 2026, ganzer Tag). Beschreibend, keine Handelsregeln:
# (1) Wann lebt der Markt? Volumen, Trades und Schwankung je halbe Stunde NY.
# (2) Trend oder Umkehr? Varianz-Verhaeltnis VR(k) = Var(k-Sek-Rendite) / (k * Var(1-Sek-Rendite)) fuer 10 s .. 4 h, getrennt Asien/London/NY.
#     VR > 1: Bewegungen setzen sich fort (Trend), VR < 1: sie drehen zurueck (Umkehr).
# (3) Preiswirkung des Orderflows: Netto-Kaufdruck einer Minute (Delta) -> Preisbewegung in derselben Minute und danach (1, 5, 15, 60 Min). Bleibt die Wirkung oder verpufft sie?
# (4) Grosse Orders (>= 20 Kontrakte): Richtung des Preises in den 60 Sekunden danach.
import glob, os, numpy as np, pandas as pd
z = np.load("nacht/r179_sek.npz"); t, c = z["t"], z["c"]
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
ses = np.where((mi >= 1080) | (mi < 120), "Asien 18-02", np.where(mi < 570, "London 02-09:30", np.where(mi < 960, "NY 09:30-16", "Pause")))
full = pd.Series(np.log(c), index=t); grid = full.reindex(np.arange(t[0], t[-1] + 1)).ffill()      # Sekundenraster, fehlende Sekunden = letzter Kurs
gs = pd.Series(ses, index=t).reindex(grid.index).ffill().to_numpy()
print("== (2) Varianz-Verhaeltnis (1 = Zufallsweg, >1 Trend, <1 Umkehr):")
r1 = np.diff(grid.to_numpy()); v1 = {s: np.nanvar(r1[gs[1:] == s]) for s in ("Asien 18-02", "London 02-09:30", "NY 09:30-16")}
for k in (10, 60, 300, 900, 1800, 3600, 14400):
    rk = grid.to_numpy()[k:] - grid.to_numpy()[:-k]; s0 = gs[:-k]; s1 = gs[k:]
    txt = []
    for s in ("Asien 18-02", "London 02-09:30", "NY 09:30-16"):
        m = (s0 == s) & (s1 == s); vr = np.nanvar(rk[m][::max(1, k // 10)]) / (k * v1[s]); txt.append(f"{s}: {vr:.2f}")
    print(f"  {k:>6d} s: " + " | ".join(txt))
rows = []; imp = []; big = []
files = sorted(glob.glob("daten/ticks_MNQ/trades_nachmittag/*.parquet"))[::3]
for f in files:
    tag = f[-18:-8]; vor = (pd.Timestamp(tag) - pd.offsets.BDay(1)).strftime("%Y-%m-%d")
    fs = [g for g in (f"daten/ticks_MNQ/trades_asien/{vor}.parquet", f"daten/ticks_MNQ/trades_london/{tag}.parquet", f"daten/ticks_MNQ/trades/{tag}.parquet", f) if os.path.exists(g)]
    x = pd.concat([pd.read_parquet(g) for g in fs]).drop_duplicates().sort_values("t", kind="stable")
    zz = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); m_ = (zz.dt.hour * 60 + zz.dt.minute).to_numpy()
    sg = np.where(x.side == "B", 1, np.where(x.side == "A", -1, 0)); sz = x["size"].to_numpy(float)
    df = pd.DataFrame({"hh": (m_ // 30) * 30, "mi": m_, "v": sz, "d": sg * sz, "px": x.price.to_numpy(), "t": x.t.to_numpy()})
    h = df.groupby("hh").agg(v=("v", "sum"), n=("v", "size"), hi=("px", "max"), lo=("px", "min")); h["tag"] = tag; rows.append(h)
    mm = df.groupby("mi").agg(d=("d", "sum"), v=("v", "sum"), c=("px", "last")); mm = mm.reindex(np.arange(0, 1440)); mm["c"] = mm.c.ffill(); mm = mm.fillna({"d": 0, "v": 0})
    lc = np.log(mm.c.to_numpy()) * 1e4; da = mm.d.to_numpy() / np.maximum(mm.v.to_numpy(), 1)
    for lag in (0, 1, 5, 15, 60):
        fut = np.r_[lc[lag + 1:], np.full(lag + 1, np.nan)] - (lc if lag else np.r_[np.nan, lc[:-1]]) if lag else lc - np.r_[np.nan, lc[:-1]]
        imp.append((lag, da, fut))
    bg = df[df.v >= 20]
    for tt_, dd_, px in zip(bg.t.to_numpy(), np.sign(bg.d.to_numpy()), bg.px.to_numpy()):
        k1 = np.searchsorted(df.t.to_numpy(), tt_ + 60000)
        if k1 < len(df): big.append(dd_ * (df.px.to_numpy()[k1] - px))
H = pd.concat(rows).reset_index(); prof = H.groupby("hh").agg(v=("v", "mean"), n=("n", "mean"), sp=("hi", "mean")); prof["spanne"] = (H.hi - H.lo).groupby(H.hh).mean()
print(f"\n== (1) Durchschnitt je halbe Stunde NY ({len(files)} Tage): Volumen (Kontrakte), Trades, Spanne (Punkte)")
print(prof[["v", "n", "spanne"]].round(0).astype(int).T.rename(columns=lambda x: f"{x // 60:02d}:{x % 60:02d}").to_string())
print("\n== (3) Kaufdruck einer Minute (Delta-Anteil) -> Preis (Rang-Korrelation):")
for lag in (0, 1, 5, 15, 60):
    a = np.concatenate([d_ for l_, d_, f_ in imp if l_ == lag]); b = np.concatenate([f_ for l_, d_, f_ in imp if l_ == lag]); ok = np.isfinite(a) & np.isfinite(b)
    print(f"  {'gleiche Minute' if lag == 0 else f'die {lag} Min danach':>18s}: {pd.Series(a[ok]).rank().corr(pd.Series(b[ok]).rank()):+.3f}")
big = np.array(big); print(f"\n== (4) Grosse Orders (>= 20 Kontrakte, n={len(big)}): Preis 60 s danach in Orderrichtung Ø {big.mean():+.2f} Pkt, Anteil positiv {(big > 0).mean():.0%}")
