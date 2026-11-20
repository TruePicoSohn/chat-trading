# Runde 521: Sitzungsplan-Baustein P (Ausbruch aus der Vorboersen-Box 09:15-09:30 NY, erster 5-min-Schluss ausserhalb 09:35-15:55, Stop 30 Pkt, bis 16:00)
# auf 10 Jahren NAS100-CFD-Ticks (2017-01..2026-10), sekundengenau, MNQ-Kosten. ACHTUNG: P wurde nach Sicht der r515-Ergebnisse herausgegriffen (Nachpruefung).
# Nachbarschaft: Box-Beginn 09:00/09:10/09:15/09:20, Stop 20/30/45 Pkt fest bzw. 0,10/0,15/0,25 Tages-ATR, Einstieg bis 12:00 oder 15:55, Ziel keins/2R. Kontrolle: Zufallsrichtung.
import sys, os, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen
from r486_mffu_builder import simuliere
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
PREFIX = os.environ.get("PREFIX", "NQH"); TICK, PV, FEE = 0.25, float(os.environ.get("PV", "2.0")), 2.48; rng = np.random.default_rng(521)
STOPS = tuple(os.environ.get("STOPS", "20,30,45,a0.10,a0.15,a0.25").split(",")); BASIS_STOP = os.environ.get("BASIS_STOP", "30"); TAG = os.environ.get("TAG", "")

@numba.njit(cache=True)
def ausf(s0, c, hi, lo, e_sec, e_dir, e_sl, e_tp, e_flat, tick):
    n = len(c); m = len(e_sec); X = np.full(m, np.nan); E = np.full(m, np.nan)
    for k in range(m):
        i = e_sec[k] - s0
        if i < 0 or i >= n - 2: continue
        dd = e_dir[k]; e = c[i] + dd * tick; sl = e_sl[k]; tp = e_tp[k]; fl = e_flat[k] - s0; x = np.nan; q = i + 1
        while q < n:
            if q >= fl: x = c[q] - dd * tick; break
            if (dd > 0 and lo[q] <= sl) or (dd < 0 and hi[q] >= sl): x = (min(sl, hi[q]) if dd > 0 else max(sl, lo[q])) - dd * tick; break
            if not np.isnan(tp) and ((dd > 0 and hi[q] >= tp) or (dd < 0 and lo[q] <= tp)): x = tp; break
            q += 1
        X[k] = x; E[k] = e
    return E, X

zeilen = []; basis = []
for asset in [f"{PREFIX}{j}" for j in range(17, 27)]:
    jahr = 2000 + int(asset[-2:]); s0, c1, hi, lo, *_ = raster(asset); k = kerzen(asset, 1)
    T = k.index.to_numpy(np.int64); H, L, C = (k[x].to_numpy(np.float64) for x in "hlc")
    ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy(); DT = ny.strftime("%Y-%m-%d").to_numpy()
    rth = (NM >= 570) & (NM < 960); D = pd.DataFrame({"d": DT[rth], "h": H[rth], "l": L[rth]}).groupby("d").agg(H=("h", "max"), L=("l", "min"))
    atr = (D.H - D.L).rolling(14).mean().shift(1)
    fuenf = ((T + 60) // 60) % 5 == 0
    for b0, stop, ende, ziel in itertools.product((540, 550, 555, 560), STOPS, (720, 955), (0.0, 2.0)):
        S = []
        for d_, g in pd.DataFrame({"i": np.arange(len(T)), "d": DT, "nm": NM}).groupby("d"):
            ii = g.i.to_numpy(); nm = g.nm.to_numpy(); w = ii[(nm >= b0) & (nm < 570)]
            if len(w) < (570 - b0) // 2 or d_ not in atr.index or not np.isfinite(atr[d_]): continue
            bh, bl = H[w].max(), L[w].min(); kand = ii[fuenf[ii] & (nm + 1 >= 575) & (nm + 1 <= ende)]
            for j in kand:
                dd = 1 if C[j] > bh else (-1 if C[j] < bl else 0)
                if dd == 0: continue
                sd = float(stop) if stop[0] != "a" else float(stop[1:]) * atr[d_]
                S.append((T[j] + 60, dd, C[j] - dd * sd, (C[j] + dd * ziel * sd) if ziel else np.nan)); break
        if len(S) < 20: continue
        S = np.array(S); sec = S[:, 0].astype(np.int64); ein = pd.to_datetime(sec, unit="s", utc=True).tz_convert("America/New_York")
        f = ein.normalize() + pd.Timedelta(hours=16); flat = ((f.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
        E, X = ausf(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2], S[:, 3], flat, TICK); ok = np.isfinite(X)
        usd = ((X - E) * S[:, 1] * PV - FEE)[ok]
        dz = rng.choice([-1, 1], len(S)).astype(np.int64); slz = S[:, 2] * 0 + (E - dz * np.abs(E - S[:, 2]))
        Ez, Xz = ausf(s0, c1, hi, lo, sec, dz, slz, np.full(len(S), np.nan), flat, TICK); uz = ((Xz - Ez) * dz * PV - FEE)[np.isfinite(Xz)]
        zeilen.append(dict(jahr=jahr, box=b0, stop=stop, ende=ende, ziel=ziel, n=len(usd), usd=usd.sum(), pf=pf(usd), usd_z=uz.sum(), pf_z=pf(uz)))
        if b0 == 555 and stop == BASIS_STOP and ende == 955 and ziel == 0.0:
            basis += [dict(datum=ein[j].strftime("%Y-%m-%d"), minute=ein[j].hour * 60 + ein[j].minute, usd=u) for j, u in zip(np.flatnonzero(ok), usd)]
    print(asset, "fertig", flush=True); del c1, hi, lo
Z = pd.DataFrame(zeilen); Z.to_csv(f"nacht/r521{TAG}_baustein_p.csv", index=False); key = ["box", "stop", "ende", "ziel"]
B = Z[(Z.box == 555) & (Z.stop == BASIS_STOP) & (Z.ende == 955) & (Z.ziel == 0)]
print("\nBasis P (Box 09:15, Stop 30, bis 15:55, kein Ziel): " + " | ".join(f"{r.jahr}: {r.n} Tr PF {r.pf:.2f} {r.usd:+,.0f}$ (Zufall {r.pf_z:.2f})" for r in B.itertuples()))
P = Z.pivot_table(index=key, columns="jahr", values="pf"); S_ = Z.pivot_table(index=key, columns="jahr", values="usd"); Sz = Z.pivot_table(index=key, columns="jahr", values="usd_z")
plus = (P > 1).sum(axis=1)
print(f"Nachbarn: {len(P)} | PF>1 je Jahr: " + " ".join(f"{j}:{(P[j] > 1).mean():.0%}" for j in P.columns))
print(f"Jahre plus je Nachbar: Median {plus.median():.0f}/10, >=8/10: {(plus >= 8).mean():.0%} | Gewinn 10 Jahre: {(S_.sum(axis=1) > 0).mean():.0%} (Zufallsrichtung {(Sz.sum(axis=1) > 0).mean():.0%}) | "
      f"Median {S_.sum(axis=1).median():+,.0f} $ (Zufall {Sz.sum(axis=1).median():+,.0f} $)")
for col in key: print(f"  {col}: " + " | ".join(f"{k_}: {(v.groupby(key).usd.sum() > 0).mean():.0%} plus, Median {v.groupby(key).usd.sum().median():+,.0f} $" for k_, v in Z.groupby(col)))
Bt = pd.DataFrame(basis); Bt.to_csv(f"nacht/r521{TAG}_p_basis_trades.csv", index=False)
for kt in (2, 4):
    tage = [(d, list(g.sort_values("minute").usd * kt)) for d, g in Bt.groupby("datum", sort=True)]
    res = pd.DataFrame([simuliere(tage, s, max_tage=252) for s in range(0, max(1, len(tage) - 252), 10)])
    print(f"MFFU Builder nur P x{kt} (10 Jahre, {len(res)} Starts): mind. 1 Auszahlung {(res.Auszahlungen > 0).mean():.0%}, Median {res.Auszahlungen.median():.0f}, erste nach {res.erste_Auszahlung_Tag.median():.0f} T., "
          f"Evals {res.Evals.median():.0f}, netto/Jahr Median {res.netto.median():,.0f} $ (25 % {res.netto.quantile(0.25):,.0f} / 75 % {res.netto.quantile(0.75):,.0f})")
