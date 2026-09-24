# Eigene 1-Minuten-Scalping-Ideen, 5 Jahre, echte Kosten, Stop vor Ziel
import sys, itertools, numpy as np, pandas as pd, lib, markt
FEE = 1.24
def pf(r): return r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf

def vorbereiten(m):
    d = markt.lade(m)
    tick, pv = markt.SPEC[m]
    d["rng"] = d.h - d.l
    d["atr"] = d.rng.rolling(30).mean()
    d["vavg"] = d.v.rolling(30).mean()
    tp = (d.h + d.l + d.c) / 3
    d["vwap"] = (tp * d.v).groupby(d.tag).cumsum() / d.v.groupby(d.tag).cumsum()
    for n in (20, 50, 200): d[f"e{n}"] = d.c.ewm(span=n, adjust=False).mean()
    d["t_close"] = d.t + 60
    return d, tick, pv

def auftr(t, dr, stop, ziel):
    return pd.DataFrame({"t": np.asarray(t, np.int64), "dir": np.asarray(dr, np.int64), "typ": 0, "px": 0.0,
                         "stop": np.asarray(stop, float), "ziel": np.asarray(ziel, float), "bis": 0})

def in_zeit(d, von, bis): return (d.nymin >= von) & (d.nymin < bis)

# 1) Eroeffnungsspanne-Ausbruch (ORB)
def orb(d, tick, start, n, k, fenster=120):
    sp = d[in_zeit(d, start, start + n)].groupby("tag").agg(H=("h", "max"), L=("l", "min"), cnt=("h", "size"))
    sp = sp[sp.cnt >= n - 1]
    x = d[in_zeit(d, start + n, start + n + fenster)].join(sp, on="tag", how="inner")
    lo = x.c > x.H; sh = x.c < x.L
    x = x[lo | sh]; x = x.groupby("tag").head(1)
    dr = np.where(x.c > x.H, 1, -1)
    stop = np.where(dr == 1, x.c - x.L, x.H - x.c) + 2 * tick
    return auftr(x.t_close, dr, stop, k * stop)

# 2) Stop-Run-Fade: altes Hoch/Tief kurz durchstochen, Kerze schliesst wieder innerhalb
def sweep(d, tick, L, k, von, bis, min_ex=1):
    hh = d.h.rolling(L).max().shift(1); ll = d.l.rolling(L).min().shift(1)
    ok = (d.tag.shift(L) == d.tag) & in_zeit(d, von, bis)
    sS = ok & (d.h >= hh + min_ex * tick) & (d.c < hh)
    sL = ok & (d.l <= ll - min_ex * tick) & (d.c > ll)
    a = []
    for s, dr, ext in ((sS, -1, d.h), (sL, 1, d.l)):
        x = d[s]; stop = (ext[s] - x.c).abs() + 2 * tick
        a.append(auftr(x.t_close, np.full(len(x), dr), stop, k * stop))
    return pd.concat(a)

# 3) Pullback zur EMA20 im Trend (EMA20>EMA50>EMA200 und ueber VWAP), bestaetigt durch Schluss
def pullback(d, tick, k, von, bis, swing=5):
    up = (d.e20 > d.e50) & (d.e50 > d.e200) & (d.c > d.vwap)
    dn = (d.e20 < d.e50) & (d.e50 < d.e200) & (d.c < d.vwap)
    tz = in_zeit(d, von, bis)
    sL = tz & up & (d.l <= d.e20) & (d.c > d.e20) & (d.c > d.o)
    sS = tz & dn & (d.h >= d.e20) & (d.c < d.e20) & (d.c < d.o)
    lo = d.l.rolling(swing).min(); hi = d.h.rolling(swing).max()
    a = []
    for s, dr, ext in ((sL, 1, lo), (sS, -1, hi)):
        x = d[s]; stop = (x.c - ext[s]).abs() + 2 * tick
        a.append(auftr(x.t_close, np.full(len(x), dr), stop, k * stop))
    return pd.concat(a)

# 4) Impulskerze (Range und Volumen weit ueber Schnitt): folgen oder ausfaden
def impuls(d, tick, fr, fv, k, richtung, von, bis):
    s = in_zeit(d, von, bis) & (d.rng > fr * d.atr) & (d.v > fv * d.vavg) & ((d.c - d.o).abs() > 0.6 * d.rng)
    x = d[s]; dr = np.sign(x.c - x.o).astype(int) * richtung
    stop = np.where(richtung == 1, 0.5 * x.rng, 0.5 * x.rng) + 2 * tick   # Stop halbe Kerze
    return auftr(x.t_close, dr, stop, k * stop)

def kandidaten(d, tick):
    C = {}
    for (st, nm), n, k in itertools.product(((3*60, "London"), (8*60+20, "COMEX"), (9*60+30, "NYSE")), (5, 15, 30), (1, 2, 3)):
        C[f"ORB {nm} {n}m k{k}"] = orb(d, tick, st, n, k)
    for L, k, (von, bis, zn) in itertools.product((30, 60, 120), (1, 2), ((8*60+20, 11*60+30, "NYvorm"), (3*60, 8*60+20, "London"), (11*60+30, 16*60, "NYnachm"))):
        C[f"Sweep L{L} k{k} {zn}"] = sweep(d, tick, L, k, von, bis)
    for k, (von, bis, zn) in itertools.product((1, 1.5, 2, 3), ((8*60+20, 11*60+30, "NYvorm"), (3*60, 8*60+20, "London"), (11*60+30, 16*60, "NYnachm"))):
        C[f"Pullback k{k} {zn}"] = pullback(d, tick, k, von, bis)
    for fr, ri, k, (von, bis, zn) in itertools.product((3, 5), (1, -1), (1, 2), ((8*60+20, 11*60+30, "NYvorm"), (3*60, 8*60+20, "London"))):
        C[f"Impuls {fr}xATR {'folgen' if ri==1 else 'fade'} k{k} {zn}"] = impuls(d, tick, fr, 2, k, ri, von, bis)
    return C

def min_stop(a, tick, pv, faktor):
    # Stop mindestens so gross, dass die Kosten <= 1/faktor des Risikos sind
    kosten = (2 * tick * pv + FEE) / pv
    return a[a.stop >= faktor * kosten]

if __name__ == "__main__":
    rows = []; alle = {}
    for m in sys.argv[1:] or ["MGC"]:
        d, tick, pv = vorbereiten(m)
        SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
        monate = (d.t.iloc[-1] - d.t.iloc[0]) / (30.4 * 86400)
        for name, a in kandidaten(d, tick).items():
            for mf in (3, 6):
                aa = min_stop(a.dropna(), tick, pv, mf)
                tr = lib.backtest(SA, aa, tick=tick, pv=pv, fee=FEE)
                if len(tr) < 100: continue
                r = tr.R.to_numpy(); y = pd.to_datetime(tr.t, unit="s").dt.year
                row = dict(markt=m, strat=name, minstop=mf, n=len(tr), proMon=len(tr)/monate, wr=np.mean(r > 0), pf=pf(r),
                           avgR=r.mean(), IS=pf(tr.R[y < 2024]), OOS=pf(tr.R[y >= 2024]))
                for j in range(2021, 2027): row[str(j)] = pf(tr.R[y == j])
                rows.append(row); alle[(m, name, mf)] = tr
        print(m, "fertig", flush=True)
    e = pd.DataFrame(rows); e.to_pickle(lib.HIER + "scalp_ergeb.pkl"); pd.to_pickle(alle, lib.HIER + "scalp_trades.pkl")
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    print(e.sort_values("pf", ascending=False).head(40).to_string(float_format=lambda x: f"{x:.2f}"))
    print("Anteil PF>1:", (e.pf > 1).mean(), " Anzahl:", len(e))
