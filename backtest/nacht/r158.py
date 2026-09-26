# Runde 158: KAPITULATIONS-KAUF (aus der Tick-Analyse r157) sauber ohne Blick in die Zukunft, auf 2 unabhaengigen Datensaetzen:
#   Binance BTCUSDT 1m 2019-2026 (Spot, mit Taker-Volumen) und CME MBT 1m aus echten Ticks 2025-2026.
# Ereignis: 60-Min-Rendite / (Schwankung der letzten 7 Tage * sqrt(60)) <= -Z  UND  60-Min-Volumen > V x Durchschnitt der letzten 24 h.
# Einstieg Long naechste Minute (Eroeffnung), raus nach H Minuten (optional Stop k x 60-Min-Schwankung). Sperre 60 Min nach Ereignis.
# Kosten 5 Bp je Runde (MBT). Auswahl NUR auf Binance 2019-2023, Pruefung Binance 2024-2026 und MBT 2025-2026 (anderer Markt/Boerse).
# Gegenprobe: dieselbe Regel gespiegelt (Short nach Uebertreibung nach oben) und zufaellige Einstiege gleicher Anzahl.
import glob, zipfile, io, itertools, numpy as np, pandas as pd, numba
def binance():
    D = []
    for f in sorted(glob.glob("daten/binance_1m/*.zip")):
        with zipfile.ZipFile(f) as z:
            x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5, 9])
        x.columns = ["t", "o", "h", "l", "c", "v", "vb"]
        x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float); x["t"] = np.where(x.t > 1e14, x.t // 1000, x.t) // 60000
        D.append(x)
    d = pd.concat(D).drop_duplicates("t").set_index("t").sort_index(); d.index = d.index.astype(np.int64)
    return d.reindex(np.arange(d.index.min(), d.index.max() + 1)).assign(c=lambda z: z.c.ffill()).fillna({"v": 0})
def mbt():
    Z, jahr, ok, M = pd.read_pickle("nacht/r156_Z.pkl"); d = M.rename(columns={}).copy(); d["o"] = d.o.fillna(d.c); d["h"] = d.h.fillna(d.c); d["l"] = d.l.fillna(d.c); return d
@numba.njit(cache=True)
def trades(o, c, lo, ev, dr, H, stopbp, sig, kosten):
    n = len(o); out = []
    i = 0
    while i < n - 1:
        if ev[i]:
            e = o[i + 1]; st = e * (1 - dr * stopbp * sig[i] / 1e4) if stopbp > 0 else 0.0; x = np.nan; k = i + 1
            while k < n and k <= i + H:
                if stopbp > 0 and ((dr == 1 and lo[k] <= st) or (dr == -1 and lo[k] >= st)): x = st; break
                k += 1
            if np.isnan(x): k = min(i + H, n - 1); x = c[k]
            out.append((i, dr * (x - e) / e * 1e4 - kosten)); i = max(k, i + 60)
        else: i += 1
    return out
def merkmale(d):
    lc = np.log(d.c); r1 = lc.diff() * 1e4; r60 = lc.diff(60) * 1e4
    sig = r1.rolling(7 * 1440, min_periods=1440).std().shift(1) * np.sqrt(60)
    v60 = d.v.rolling(60).sum(); vref = d.v.rolling(1440, min_periods=720).mean().shift(60) * 60
    return (r60 / sig).to_numpy(), (v60 / vref).to_numpy(), sig.to_numpy()
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
def auswerten(d, z, vr, sig, Z, V, H, stp, dr, jahre, rnd=False, seed=0):
    ev = (z <= -Z) if dr == 1 else (z >= Z); ev = ev & (vr > V) & np.isfinite(sig)
    if rnd:
        rng = np.random.default_rng(seed); ev2 = np.zeros(len(ev), bool); cand = np.flatnonzero(np.isfinite(sig)); ev2[rng.choice(cand, ev.sum(), replace=False)] = True; ev = ev2
    lo = d.l.to_numpy() if dr == 1 else d.h.to_numpy()
    T = trades(d.o.to_numpy(float), d.c.to_numpy(float), lo.astype(float), ev, dr, H, float(stp), np.nan_to_num(sig), 5.0)
    if not T: return {}
    ii = np.array([a for a, _ in T]); u = np.array([b for _, b in T]); y = pd.to_datetime(d.index.to_numpy()[ii] * 60, unit="s").year.to_numpy()
    return {yy: u[y == yy] for yy in jahre} | {"alle": u}
if __name__ == "__main__":
    B = binance(); zb, vb, sb = merkmale(B); print("Binance:", pd.to_datetime(B.index[0] * 60, unit="s"), "bis", pd.to_datetime(B.index[-1] * 60, unit="s"), flush=True)
    yB = pd.to_datetime(B.index.to_numpy() * 60, unit="s").year.to_numpy()
    rows = []
    for Z, V, H, stp in itertools.product((2.5, 3.0, 3.5, 4.0), (0.0, 1.5, 2.0, 3.0), (30, 60, 120, 240), (0, 2)):
        r = auswerten(B, zb, vb, sb, Z, V, H, stp, 1, range(2019, 2027))
        if not r: continue
        a = np.concatenate([r[y] for y in range(2019, 2024)]); b = np.concatenate([r[y] for y in range(2024, 2027)])
        rows.append(dict(Z=Z, V=V, H=H, stop=stp, n_lern=len(a), avg_lern=a.mean(), pf_lern=pf(a), n_pruef=len(b), avg_pruef=b.mean(), pf_pruef=pf(b)))
    T = pd.DataFrame(rows); pd.set_option("display.width", 220)
    print("\n== Binance: Lernzeit 2019-2023 (Top 12 nach Ø netto Bp, mind. 60 Trades) und Pruefung 2024-2026:")
    T_ = T[T.n_lern >= 60].sort_values("avg_lern", ascending=False); print(T_.head(12).round(2).to_string(index=False))
    print(f"\n   Anteil aller {len(T)} Varianten mit Ø>0 in Lernzeit {(T.avg_lern > 0).mean():.0%}, in Pruefzeit {(T.avg_pruef > 0).mean():.0%}, in beiden {((T.avg_lern > 0) & (T.avg_pruef > 0)).mean():.0%}")
    w = T_.iloc[0]; print(f"\n== GEWAEHLT (nur nach Lernzeit): Z {w.Z} V {w.V} H {int(w.H)} Stop {w.stop}")
    M_ = mbt(); zm, vm, sm_ = merkmale(M_)
    for nm, d_, z_, v_, s_, jj in (("Binance", B, zb, vb, sb, range(2019, 2027)), ("CME MBT (Ticks)", M_, zm, vm, sm_, (2025, 2026))):
        for lab, dr, rnd in (("Kapitulation Long", 1, False), ("gespiegelt: Short nach Anstieg", -1, False), ("Zufall gleiche Anzahl", 1, True)):
            r = auswerten(d_, z_, v_, s_, w.Z, w.V, int(w.H), w.stop, dr, jj, rnd)
            if not r: continue
            print(f"  {nm:16s} {lab:32s}: " + " | ".join(f"{y}: n={len(r[y])} Ø {r[y].mean():+.1f} Bp PF {pf(r[y]):.2f}" for y in jj if len(r[y])) + f" || gesamt Ø {r['alle'].mean():+.1f} Bp, Treffer {(r['alle'] > 0).mean():.0%}")
    T.to_pickle("nacht/r158.pkl")
