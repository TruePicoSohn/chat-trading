# Runde 538: Eroeffnungs-Luecken NAS100 2017-26 / S&P 2018-26 als MFFU-Tageshandel (sekundengenau, MNQ/MES-Kosten): Luecke = (Eroeffnung 09:30 - Vortagesschluss 16:00) / Tages-ATR.
# FADE: gegen die Luecke ab 09:30, Ziel = Vortagesschluss (Lueckenschluss), Stop y*ATR, sonst flat 16:00. FORTSETZUNG: mit der Luecke, Ziel keins (16:00), Stop y*ATR.
# Schwelle x = 0,1/0,2/0,3/0,5 ATR, Stop y = 0,3/0,6/1,0 ATR, getrennt Luecke nach oben/unten. Ergebnis in $ je Kontrakt; Jahre plus.
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r481_ict_grid import ausfuehren
from r539_tages_meanrev import tagesdaten, M
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
def ny_sek(daten, minute):
    t = pd.to_datetime(daten).tz_localize("America/New_York") + pd.to_timedelta(minute, unit="m")
    return ((t.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
for name, pv, kost in (("NAS100", 2.0, 1.74), ("SP500", 5.0, 1.0)):
    qs, _, (auf, zu) = M[name]; D = tagesdaten(qs, auf, zu)
    # Tages-ATR aus RTH-Spannen
    hl = []
    for q in qs:
        k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["h", "l"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
        mi = ny.hour * 60 + ny.minute; m = (mi >= 570) & (mi < 960); g = pd.DataFrame({"t": ny.strftime("%Y-%m-%d")[m], "h": k.h.to_numpy()[m], "l": k.l.to_numpy()[m]}).groupby("t").agg(H=("h", "max"), L=("l", "min"))
        hl.append(g)
    HL = pd.concat(hl); HL = HL[~HL.index.duplicated(keep="last")]; HL.index = pd.to_datetime(HL.index); D = D.join(HL, how="inner")
    D["atr"] = (D.H - D.L).rolling(14).mean().shift(1); D["vc"] = D.c.shift(1); D["gap"] = (D.o - D.vc) / D.atr; D = D.dropna()
    tage = D.index.strftime("%Y-%m-%d"); E_ALL = ny_sek(tage, 570); F_ALL = ny_sek(tage, 959)
    cache = {q: raster(q)[:4] for q in qs}
    def lauf(mask, richtung, stop_atr, ziel_luecke):
        idx = np.flatnonzero(mask); out = np.full(len(idx), np.nan)
        for q, (s0, c1, hi, lo) in cache.items():
            sel = (E_ALL[idx] >= s0) & (F_ALL[idx] < s0 + len(c1))
            if not sel.any(): continue
            ii = idx[sel]; o = D.o.to_numpy()[ii]; a = D.atr.to_numpy()[ii]; vc = D.vc.to_numpy()[ii]; d = richtung[ii] if isinstance(richtung, np.ndarray) else np.full(len(ii), richtung)
            st = o - d * stop_atr * a; rr = np.abs(o - vc) / (stop_atr * a) if ziel_luecke else np.full(len(ii), 1e9)
            R, _ = ausfuehren(s0, c1, hi, lo, E_ALL[ii] - 1, d.astype(np.int64), np.zeros(len(ii), np.int64), o, st, rr, E_ALL[ii], F_ALL[ii], kost)
            out[sel] = R * stop_atr * a * pv
        return out, D.index[idx]
    print(f"\n===== {name} {D.index[0]:%Y-%m}..{D.index[-1]:%Y-%m}, {len(D)} Tage =====")
    g = D.gap.to_numpy()
    for art, x, y, seite in itertools.product(("Fade", "Fortsetzung"), (0.1, 0.2, 0.3, 0.5), (0.3, 0.6, 1.0), ("oben", "unten")):
        mask = (g > x) if seite == "oben" else (g < -x)
        d = (-1 if seite == "oben" else 1) * (1 if art == "Fade" else -1)
        usd, dd = lauf(mask, d, y, art == "Fade"); ok = np.isfinite(usd); u = usd[ok]
        if len(u) < 30: continue
        j = pd.Series(u).groupby(dd[ok].year).sum()
        print(f"  {art:11s} Luecke {seite:5s} > {x:.1f} ATR, Stop {y:.1f}: {len(u):4d} Tr, Schnitt {u.mean():+6.1f} $, Treffer {(u > 0).mean():.0%}, PF {pf(u):.2f}, Jahre plus {(j > 0).sum()}/{len(j)}", flush=True)
    del cache
