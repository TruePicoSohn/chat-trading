# Runde 524: Rohoel (WTI-CFD-Ticks HistData 2017-2026, MCL-Kosten: 2,48 $ Gebuehr / 100 Barrel + 2 Ticks = 0,045 $ je Barrel und Runde), 1-s-Ausfuehrung.
# (a) Box vor der NYMEX-Eroeffnung 08:45-09:00 (und 08:30-09:00), erster 5-min-Schluss ausserhalb bis 12:00/14:00, kein Ziel, flat 14:30 bzw. 16:50, Stop 0,10/0,15/0,25 Tages-ATR.
# (b) Trend-Ruecksetzer H1 Long UND Short (Haupt-Logik gespiegelt: EMA150, RSI14 kreuzt 35/65, Stop 2 ATR, 2R) - Oel hat keinen Dauer-Aufwaertstrend -> prueft Timing ohne Beta.
# Kontrolle jeweils Zufallsrichtung bzw. Zufalls-Einstiege.
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen
from r481_ict_grid import ausfuehren, flat_zeit
from r509_david_vier_jahre import kerzen_srv, indik, handel
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
K = 0.045; rng = np.random.default_rng(524); A, B = [], []
def flat_hm(sec, h, m):
    ny = pd.DatetimeIndex(pd.to_datetime(sec, unit="s", utc=True)).tz_convert("America/New_York")
    f = ny.normalize() + pd.Timedelta(hours=h, minutes=m); f = f.where(ny < f, f + pd.Timedelta(days=1))
    return ((f.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
for asset in [f"OIL{j}" for j in range(17, 24)]:   # HistData bietet WTI-Ticks nur bis 11/2023
    jahr = 2000 + int(asset[-2:]); s0, c1, hi, lo, *_ = raster(asset); k = kerzen(asset, 1)
    T = k.index.to_numpy(np.int64); H, L, C = (k[x].to_numpy(np.float64) for x in "hlc")
    ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy(); DT = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
    tg = pd.DataFrame({"d": DT, "h": H, "l": L}).groupby("d").agg(H=("h", "max"), L=("l", "min")); atr = (tg.H - tg.L).rolling(14).mean().shift(1)
    fuenf = ((T + 60) // 60) % 5 == 0; grp = pd.DataFrame({"i": np.arange(len(T)), "d": DT, "nm": NM}).groupby("d")
    for b0, ende, (fh, fm), sm in itertools.product((510, 525), (720, 840), ((14, 30), (16, 50)), (0.10, 0.15, 0.25)):
        S = []
        for d_, g in grp:
            ii = g.i.to_numpy(); nm = g.nm.to_numpy(); w = ii[(nm >= b0) & (nm < 540)]
            if len(w) < 8 or d_ not in atr.index or not np.isfinite(atr[d_]): continue
            bh, bl = H[w].max(), L[w].min(); kand = ii[fuenf[ii] & (nm + 1 >= 545) & (nm + 1 <= ende)]
            for j in kand:
                dd = 1 if C[j] > bh else (-1 if C[j] < bl else 0)
                if dd: S.append((T[j] + 60, dd, C[j], C[j] - dd * sm * atr[d_])); break
        if len(S) < 20: continue
        S = np.array(S); sec = S[:, 0].astype(np.int64); fl = flat_hm(sec, fh, fm); d = S[:, 1].astype(np.int64)
        R, _ = ausfuehren(s0, c1, hi, lo, sec, d, np.zeros(len(S), np.int64), S[:, 2], S[:, 3], np.full(len(S), 99.0), sec, fl, K)
        dz = rng.choice([-1, 1], len(S)).astype(np.int64)
        Rz, _ = ausfuehren(s0, c1, hi, lo, sec, dz, np.zeros(len(S), np.int64), S[:, 2], S[:, 2] - dz * np.abs(S[:, 2] - S[:, 3]), np.full(len(S), 99.0), sec, fl, K)
        A.append(dict(jahr=jahr, par=f"{b0}|{ende}|{fh}:{fm}|{sm}", n=np.isfinite(R).sum(), R=np.nansum(R), pf=pf(R[np.isfinite(R)]), Rz=np.nansum(Rz)))
    # (b) H1 Trend-Ruecksetzer Long+Short
    a = kerzen_srv(asset, 60); s_next = a.s_last.to_numpy().astype(np.int64) + 1; c, e, rsi, at = indik(a, 150); ok = (np.arange(len(c)) >= 300) & np.isfinite(at); rp = np.roll(rsi, 1)
    lg = ok & (c > e) & (rp <= 35) & (rsi > 35); sh = ok & (c < e) & (rp >= 65) & (rsi < 65); idx = np.flatnonzero(lg | sh); d = np.where(lg[idx], 1, -1).astype(np.int64)
    R, _ = handel(s0, c1, hi, lo, s_next[idx], d, 2.0 * at[idx], 2.0, False, K, 99.0); r = R[np.isfinite(R)]
    zp = []
    for _ in range(200):
        w = np.sort(rng.choice(np.flatnonzero(ok), len(idx), replace=False)); dw = np.where(c[w] > e[w], 1, -1).astype(np.int64)
        Rz, _ = handel(s0, c1, hi, lo, s_next[w], dw, 2.0 * at[w], 2.0, False, K, 99.0); zp.append(pf(Rz[np.isfinite(Rz)]))
    B.append(dict(jahr=jahr, n=len(r), pf=pf(r), R=r.sum(), pf_long=pf(r[d[np.isfinite(R)] == 1]), pf_short=pf(r[d[np.isfinite(R)] == -1]), zufall=np.nanmedian(zp), rang=np.mean(np.array(zp) < pf(r))))
    print(asset, "fertig", flush=True); del c1, hi, lo
Z = pd.DataFrame(A); Z.to_csv("nacht/r524_oel_box.csv", index=False)
P = Z.pivot_table(index="par", columns="jahr", values="pf"); S = Z.pivot_table(index="par", columns="jahr", values="R"); Sz = Z.pivot_table(index="par", columns="jahr", values="Rz")
print(f"\n(a) Oel Box 08:30/08:45-09:00, bis Schluss: {len(P)} Varianten | Median-PF je Jahr: " + " ".join(f"{j}:{P[j].median():.2f}" for j in P.columns))
print(f"    Jahre plus Median {(P > 1).sum(axis=1).median():.0f}/{P.shape[1]} | Gewinn 7 J.: {(S.sum(axis=1) > 0).mean():.0%} (Zufall {(Sz.sum(axis=1) > 0).mean():.0%}) | Median {S.sum(axis=1).median():+.1f} R")
Bd = pd.DataFrame(B); Bd.to_csv("nacht/r524_oel_trend.csv", index=False)
print("\n(b) Oel H1 Trend-Ruecksetzer Long+Short (2 ATR, 2R):"); print(Bd.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
print(f"    gesamt {Bd.n.sum()} Trades, {Bd.R.sum():+.1f} R, Rang gegen Zufall im Mittel {Bd.rang.mean():.0%}")
