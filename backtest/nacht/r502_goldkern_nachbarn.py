# Runde 502: Nachbarschaft der 3 Gold-Kern-Familien auf echten Ticks (1-s-Ausfuehrung, Ziel 2R, ohne Tagesstopp), Gold und Silber.
# Frage: Haengt der Vorteil an genau den gewaehlten Einstellungen (Zeitfenster, ADX, Stop, EMA, Kerzenlaenge) oder traegt die ganze Umgebung?
# Getrennt: Lernteil (< 2026-07-28) und Testteil (>= 2026-07-28). Kennzahl je Familie: Anteil Nachbarn mit PF > 1, Median-PF.
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, zickzack_mss
from r481_ict_grid import ausfuehren, flat_zeit, KOSTEN
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
TEST = int(pd.Timestamp("2026-07-28").timestamp()); rng = np.random.default_rng(502)

def rahmen(k):
    o, h, l, c = (k[x].to_numpy(np.float64) for x in "ohlc"); S = pd.Series
    tr = np.maximum(h, np.roll(c, 1)) - np.minimum(l, np.roll(c, 1)); tr[0] = h[0] - l[0]
    atr14 = S(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(); atr10 = S(tr).rolling(10).mean().to_numpy()
    up_m = S(h).diff(); dn_m = -S(l).diff(); pdm = np.where((up_m > dn_m) & (up_m > 0), up_m, 0); mdm = np.where((dn_m > up_m) & (dn_m > 0), dn_m, 0)
    trs = S(tr).ewm(alpha=1 / 14, adjust=False).mean() + 1e-12
    pdi = 100 * S(pdm).ewm(alpha=1 / 14, adjust=False).mean() / trs; mdi = 100 * S(mdm).ewm(alpha=1 / 14, adjust=False).mean() / trs
    adx = (100 * (pdi - mdi).abs() / (pdi + mdi + 1e-12)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    ema = {n: S(c).ewm(span=n, adjust=False).mean().to_numpy() for n in (100, 200, 300)}
    ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
    tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()
    dfh = pd.DataFrame({"h": h, "l": l, "tag": tag}).groupby("tag").agg(H=("h", "max"), L=("l", "min")).shift(1)
    vh = pd.Series(tag).map(dfh.H).to_numpy(); vl = pd.Series(tag).map(dfh.L).to_numpy()
    return dict(h=h, l=l, c=c, atr14=atr14, atr10=atr10, adx=adx, ema=ema, mi=mi, tag=tag, vh=vh, vl=vl, t=k.index.to_numpy())

def fenster(mi, von, bis): return ((mi >= von) & (mi < bis)) if von < bis else ((mi >= von) | (mi < bis))
def spanne(R, von, bis):
    S = pd.Series; m = fenster(R["mi"], von, bis); tag = R["tag"]
    hh = S(np.where(m, R["h"], np.nan)).groupby(tag).cummax().groupby(tag).ffill().to_numpy()
    ll = S(np.where(m, R["l"], np.nan)).groupby(tag).cummin().groupby(tag).ffill().to_numpy()
    fertig = ~m & S(m).groupby(tag).cumsum().gt(0).to_numpy()
    return np.where(fertig, hh, np.nan), np.where(fertig, ll, np.nan)
x = lambda a, b: (a > b) & (np.roll(a, 1) <= np.roll(b, 1))

def sig_ausbruch(R, lvl_h, lvl_l, kz, adx_min, stop_mult, ema_n, tf):
    c = R["c"]; sg = np.where(x(c, lvl_h), 1, np.where(x(lvl_l, c), -1, 0))
    m = (sg != 0) & kz & np.isfinite(R["atr14"]) & (R["adx"] > adx_min); m[:210] = False
    if ema_n: e = R["ema"][ema_n]; m &= ((sg == 1) & (c > e)) | ((sg == -1) & (c < e))
    j = np.flatnonzero(m); d = sg[j]; sec = R["t"][j] + tf * 60
    return np.column_stack([sec, d, np.zeros(len(j)), c[j], c[j] - d * stop_mult * R["atr14"][j], sec])

def sig_mss(R, mss, sh, sl, kz, puffer, ema_n, tf):
    c = R["c"]; up = c > R["ema"][ema_n]; atr = R["atr10"]; m = (mss != 0) & kz & np.isfinite(atr); m[:210] = False
    m &= (mss == 1) == up; j = np.flatnonzero(m); d = mss[j].astype(np.int64); sw = np.where(d == 1, sl[j], sh[j]); ref = c[j]
    st = np.where(d == 1, np.minimum(sw, ref - puffer * atr[j]), np.maximum(sw, ref + puffer * atr[j])); ok = np.isfinite(sw) & (np.abs(ref - st) <= 6 * atr[j])
    j, d, ref, st = j[ok], d[ok], ref[ok], st[ok]; sec = R["t"][j] + tf * 60
    return np.column_stack([sec, d, np.zeros(len(j)), ref, st, sec])

if __name__ == "__main__":
    zeilen = []
    for asset in ("XAU", "XAG"):
        s0, c1, hi, lo, *_ = raster(asset); kosten = KOSTEN[asset]
        def lauf(fam, par, S):
            if len(S) < 15: return
            S = S[np.argsort(S[:, 0], kind="stable")]; sec = S[:, 0].astype(np.int64)
            Rr, te = ausfuehren(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), 2.0), S[:, 5].astype(np.int64), flat_zeit(sec), kosten)
            ok = np.isfinite(Rr); r = Rr[ok]; L = te[ok] < TEST
            zeilen.append(dict(asset=asset, fam=fam, par=par, n=len(r), pf=pf(r), pf_lern=pf(r[L]), pf_test=pf(r[~L]), R=r.sum(), n_test=(~L).sum()))
        for tf in (10, 15, 20):
            R = rahmen(kerzen(asset, tf))
            # 1) MSS Asien + Trend
            for links in (4, 5, 6):
                mss, bos, sh, sl = zickzack_mss(R["h"], R["l"], R["c"], links)
                for von, bis, pu, en in itertools.product((1140, 1200, 1260), (1380, 0, 60), (0.3, 0.5, 0.8), (100, 200, 300)):
                    lauf("MSS Asien", (tf, links, von, bis, pu, en), sig_mss(R, mss, sh, sl, fenster(R["mi"], von, bis), pu, en, tf))
            # 2) Asien-Range in NY + Trend + ADX (Zufallsauswahl aus dem Gitter, Basis immer dabei)
            gitter = list(itertools.product((1140, 1200, 1260), (1380, 0, 60), (360, 420, 480), (630, 690, 750), (15, 20, 25), (1.0, 1.5, 2.0), (100, 200, 300)))
            wahl = [gitter[i] for i in rng.choice(len(gitter), 120, replace=False)] + [(1200, 0, 420, 690, 20, 1.5, 200)]
            cache = {}
            for av, ab, nv, nb, ad, sm, en in wahl:
                if (av, ab) not in cache: cache[(av, ab)] = spanne(R, av, ab)
                lh, ll = cache[(av, ab)]; lauf("AsienRange NY", (tf, av, ab, nv, nb, ad, sm, en), sig_ausbruch(R, lh, ll, fenster(R["mi"], nv, nb), ad, sm, en, tf))
            # 3) Vortag London + ADX (ohne Trend)
            for nv, nb, ad, sm in itertools.product((60, 120, 180), (240, 300, 360), (15, 20, 25), (1.0, 1.5, 2.0)):
                lauf("Vortag London", (tf, nv, nb, ad, sm), sig_ausbruch(R, R["vh"], R["vl"], fenster(R["mi"], nv, nb), ad, sm, 0, tf))
            print(asset, tf, "fertig", len(zeilen), flush=True)
        del c1, hi, lo
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r502_nachbarn.csv", index=False)
    BASIS = {"MSS Asien": (15, 5, 1200, 0, 0.5, 200), "AsienRange NY": (15, 1200, 0, 420, 690, 20, 1.5, 200), "Vortag London": (15, 120, 300, 20, 1.5)}
    for (a, f), g in Z.groupby(["asset", "fam"]):
        b = g[g.par == BASIS[f]]
        bs = f"Basis PF {b.pf.iloc[0]:.2f} (Lern {b.pf_lern.iloc[0]:.2f} / Test {b.pf_test.iloc[0]:.2f}, n {b.n.iloc[0]})" if len(b) else "Basis fehlt"
        print(f"{a} {f:14s}: {len(g)} Nachbarn | Jahr: {(g.pf > 1).mean():.0%} PF>1, Median {g.pf.median():.2f} | Lern: {(g.pf_lern > 1).mean():.0%}, Median {g.pf_lern.median():.2f} | "
              f"Test: {(g.pf_test > 1).mean():.0%}, Median {g.pf_test.median():.2f} | {bs}")
