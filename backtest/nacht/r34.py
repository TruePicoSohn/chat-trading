# Runde 34: neue 1m-Scalps mit mitgezogenem Stop (Break-even, R-Trailing, Kerzen-Trailing) - Gold, Oel, MES, MNQ
import sys, itertools, numpy as np, pandas as pd, numba; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from trend5 import trend_minute

@numba.njit(cache=True)
def sim(t, o, h, l, c, nm, sj, sd_, sdist, k, be, ts, td, nb, tl, tick, pv, fee):
    n = len(sj); N = len(t); out = np.full((n, 3), np.nan); frei = -1
    for q in range(n):
        i = sj[q] + 1
        if i >= N or i <= frei: continue
        if nm[i] >= 970 and nm[i] < 1080: continue
        if t[i] - t[i - 1] > 300: continue
        d = sd_[q]; sd = sdist[q]; fill = o[i] + d * tick; stop = fill - d * sd
        ziel = fill + d * k * sd if k > 0 else (1e12 if d == 1 else -1e12)
        mfe = 0.0; aus = np.nan; m = i
        while m < N:
            if nm[m] >= 970 and nm[m] < 1080: aus = o[m] - d * tick; break
            if m > i and t[m] - t[m - 1] > 3600: aus = c[m - 1] - d * tick; m -= 1; break
            if d == 1 and l[m] <= stop: aus = min(o[m], stop) - tick; break
            if d == -1 and h[m] >= stop: aus = max(o[m], stop) + tick; break
            if (d == 1 and h[m] >= ziel + tick) or (d == -1 and l[m] <= ziel - tick): aus = ziel; break
            if tl > 0 and m - i + 1 >= tl: aus = c[m] - d * tick; break
            ex = h[m] if d == 1 else l[m]; mfe = max(mfe, (ex - fill) * d)
            if be > 0 and mfe >= be * sd:
                ns = fill + d * tick
                stop = max(stop, ns) if d == 1 else min(stop, ns)
            if ts > 0 and mfe >= ts * sd:
                if nb > 0:
                    lo_ = 1e12; hi_ = -1e12
                    for b in range(max(i, m - nb + 1), m + 1):
                        lo_ = min(lo_, l[b]); hi_ = max(hi_, h[b])
                    ns = lo_ - tick if d == 1 else hi_ + tick
                else:
                    ns = fill + d * (mfe - td * sd)
                stop = max(stop, ns) if d == 1 else min(stop, ns)
            m += 1
        if np.isnan(aus): break
        out[q, 0] = ((aus - fill) * d * pv - fee) / (sd * pv); out[q, 1] = t[i]; out[q, 2] = t[min(m, N - 1)] + 60
        frei = m
    return out

EXITS = {"1R": (1, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "3R": (3, 0, 0, 0, 0, 0),
         "2R+BE1": (2, 1, 0, 0, 0, 0), "3R+BE1": (3, 1, 0, 0, 0, 0), "3R+BE0.5": (3, 0.5, 0, 0, 0, 0),
         "trail 1R/1R": (0, 0, 1, 1, 0, 0), "trail 1R/0.5R": (0, 0, 1, 0.5, 0, 0), "trail 0.5R/0.75R": (0, 0, 0.5, 0.75, 0, 0),
         "5R+BE1+trail2/1": (5, 1, 2, 1, 0, 0), "kerzen5 ab 1R": (0, 0, 1, 0, 5, 0), "kerzen3 ab 0.5R": (0, 0, 0.5, 0, 3, 0),
         "kerzen10 ab 1R": (0, 0, 1, 0, 10, 0), "3R+BE1+kerzen5 ab 1.5R": (3, 1, 1.5, 0, 5, 0), "2R zeit30": (2, 0, 0, 0, 0, 30)}

def signale(m):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    tt = trend_minute(m).reindex(d.t_close.to_numpy()).fillna(0).to_numpy()
    tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); r = tg.H - tg.L
    ruhig = (((r == r.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))).shift().fillna(False)).astype(bool)
    ru = d.tag.map(ruhig).fillna(False).to_numpy().astype(bool)
    minst = 3 * (2 * tick * pv + 1.24) / pv
    S = {}
    # A) Eroeffnungsspannen
    for nmx, (s0, n) in {"ORB asien20_30": (1200, 30), "ORB london03_15": (180, 15), "ORB comex0820_15": (500, 15),
                         "ORB nyse0930_5": (570, 5), "ORB nyse0930_15": (570, 15), "ORB us1000_15": (600, 15)}.items():
        a = scalp.orb(d, tick, s0, n, 1, fenster=60)
        j = np.searchsorted(d.t_close.to_numpy(), a.t.to_numpy()); S[nmx] = (j, a.dir.to_numpy().astype(np.int64), a.stop.to_numpy())
    # B) Donchian-Ausbruch 30 Kerzen, Stop unter 15-Kerzen-Tief, 03:00-11:30
    hh = d.h.rolling(30).max().shift(); ll = d.l.rolling(30).min().shift(); l15 = d.l.rolling(15).min(); h15 = d.h.rolling(15).max()
    zeit = (d.nymin >= 180) & (d.nymin < 690)
    lo = zeit & (d.c > hh) & (d.c.shift() <= hh.shift()); sh = zeit & (d.c < ll) & (d.c.shift() >= ll.shift())
    j = np.flatnonzero((lo | sh).to_numpy()); dr = np.where(lo.to_numpy()[j], 1, -1)
    st = np.where(dr == 1, d.c.to_numpy()[j] - l15.to_numpy()[j], h15.to_numpy()[j] - d.c.to_numpy()[j]) + 2 * tick
    S["Donchian30"] = (j, dr, st)
    # C) VWAP-Ruecksetzer: Tages-VWAP (ab 18:00), Kerze beruehrt VWAP und schliesst in Trendrichtung, 03:00-12:00
    pv_ = (d.h + d.l + d.c) / 3 * d.v; vw = pv_.groupby(d.tag).cumsum() / d.v.groupby(d.tag).cumsum().replace(0, np.nan)
    zeit = (d.nymin >= 180) & (d.nymin < 720)
    lo = zeit & (d.l <= vw) & (d.c > vw) & (d.c > d.o) & (d.c.shift(5) > vw.shift(5)); sh = zeit & (d.h >= vw) & (d.c < vw) & (d.c < d.o) & (d.c.shift(5) < vw.shift(5))
    j = np.flatnonzero((lo | sh).to_numpy()); dr = np.where(lo.to_numpy()[j], 1, -1)
    lmin = d.l.rolling(5).min().to_numpy(); hmax = d.h.rolling(5).max().to_numpy()
    st = np.where(dr == 1, d.c.to_numpy()[j] - lmin[j], hmax[j] - d.c.to_numpy()[j]) + 2 * tick
    S["VWAP-Ruecksetzer"] = (j, dr, st)
    # D) Innenkerzen-Ausbruch 5m (letzte 5m-Kerze innerhalb der vorigen), 1m-Schluss ueber/unter der Mutterkerze
    k5 = d.assign(b=d.t // 300).groupby("b").agg(t=("t", "first"), h=("h", "max"), l=("l", "min"))
    ins = (k5.h < k5.h.shift()) & (k5.l > k5.l.shift())
    mH = k5.h.shift().where(ins).shift(); mL = k5.l.shift().where(ins).shift()   # gilt in der 5m-Kerze nach der Innenkerze
    b = d.t // 300; H_ = b.map(mH).to_numpy(); L_ = b.map(mL).to_numpy(); c = d.c.to_numpy()
    zeit = ((d.nymin >= 180) & (d.nymin < 720)).to_numpy()
    lo = zeit & (c > H_); sh = zeit & (c < L_)
    j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); st = np.where(dr == 1, c[j] - L_[j], H_[j] - c[j]) + 2 * tick
    first = pd.Series(b.to_numpy()[j]).duplicated().to_numpy(); j, dr, st = j[~first], dr[~first], st[~first]
    S["Innenkerze5m"] = (j, dr, st)
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), c, d.nymin.to_numpy(np.int64))
    return S, arr, tt, ru, minst, tick, pv

if __name__ == "__main__":
    rows = []; alle = []
    for m in ("MGC", "MCL", "ES", "MNQ"):
        S, arr, tt, ru, minst, tick, pv = signale(m)
        for (snm, (j, dr, st)), (tmin, filt) in itertools.product(S.items(), ((3, "ruhig"), (3, "alle"), (0, "alle"))):
            ok = np.asarray((st >= minst) & np.isfinite(st) & (dr * tt[j] >= tmin) & ((ru[j]) if filt == "ruhig" else True), bool)
            jj, dd, ss = j[ok].astype(np.int64), dr[ok].astype(np.int64), st[ok]
            o_ = np.argsort(jj, kind="stable"); jj, dd, ss = jj[o_], dd[o_], ss[o_]
            for enm, (k, be, ts, td, nb, tl) in EXITS.items():
                r = sim(*arr, jj, dd, ss, float(k), float(be), float(ts), float(td), nb, tl, tick, pv, 1.24)
                r = r[~np.isnan(r[:, 0])]
                if len(r) < 30: continue
                R = r[:, 0]; y = pd.to_datetime(r[:, 2], unit="s").year.to_numpy(); oos = y >= 2024
                rows.append(dict(m=m, sig=snm, tmin=tmin, filt=filt, exit=enm, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R),
                                 avgR=R.mean(), pf_is=scalp.pf(R[~oos]), pf_oos=scalp.pf(R[oos]),
                                 jahre_plus=sum(R[y == a].sum() > 0 for a in range(2022, 2027))))
        print(m, "fertig", flush=True)
    e = pd.DataFrame(rows); e.to_pickle("nacht/r34.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    f = lambda v: f"{v:.2f}"
    print("\n== Median-PF je Ausstieg (alle Signale/Maerkte)"); print(e.groupby("exit").pf.median().sort_values().to_string(float_format=f))
    print("\n== Median-PF je Signal"); print(e.groupby(["sig", "filt", "tmin"]).pf.median().unstack([1, 2]).to_string(float_format=f))
    g = e[(e.pf_is > 1.2) & (e.pf_oos > 1.2) & (e.n >= 80) & (e.jahre_plus >= 4)].sort_values("avgR", ascending=False)
    print("\n== stabil (IS/OOS > 1,2, >= 80 Trades, >= 4 von 5 Jahren plus)"); print(g.head(60).to_string(index=False, float_format=f))
