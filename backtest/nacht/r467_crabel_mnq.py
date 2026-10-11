# Runde 467: Gold-Crabel (enger Vortag + Trend >= 3, Stop andere Vortagesseite, 2R) unveraendert auf MNQ.
# Pruefung 2021-26 (Futures) und 2016-21 (NAS100-Ersatz, ungesehen). Dazu Gold zum Vergleich.
# Neue Kennzahl: Geld je Monat (Durchschnitt, bester, schlechtester Monat) je 1 Kontrakt.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, lib, scalp
from trend5 import trend_minute

def monate(tr):
    m = pd.to_datetime(tr.t_ein, unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%Y-%m")
    s = tr.groupby(m.to_numpy()).usd.sum()
    alle = pd.period_range(s.index.min(), s.index.max(), freq="M").strftime("%Y-%m")
    return s.reindex(alle, fill_value=0.0)

from functools import lru_cache
@lru_cache(None)
def basis(m):
    d = markt.lade(m); d["t_close"] = d.t + 60
    return d, trend_minute(m)

def lauf(m, von, bis, ziel_r, trend_min):
    tick, pv = markt.SPEC[m]; d, trm = basis(m)
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L; atr20 = rng.rolling(20).mean()
    ins = (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())
    DEF = {"Spanne<0.6xATR20": rng < 0.6 * atr20, "NR7|Inside": (rng == rng.rolling(7).min()) | ins,
           "NR7|Inside|<0.6ATR": (rng == rng.rolling(7).min()) | ins | (rng < 0.6 * atr20)}
    out = []
    for nm, flag in DEF.items():
        lv = pd.concat([tg[["H", "L"]].shift(), flag.shift().rename("f")], axis=1).dropna()
        lv = lv[lv.f.astype(bool)][["H", "L"]]
        x = d[(d.nymin >= von) & (d.nymin < bis)].merge(lv, left_on="tag", right_index=True, how="inner")
        x = x[(x.c > x.H) | (x.c < x.L)].sort_values("t").groupby("tag").head(1)
        x = x.assign(dir=np.where(x.c > x.H, 1, -1)); st = np.abs(x.c - np.where(x.dir == 1, x.L, x.H)) + 2 * tick
        ok = x.dir.to_numpy() * trm.reindex(x.t_close.to_numpy()).to_numpy() >= trend_min
        a = pd.DataFrame({"t": x.t_close.to_numpy(np.int64), "dir": x.dir.to_numpy(), "typ": 0, "px": 0.0, "stop": st,
                          "ziel": ziel_r * st, "bis": 0})[ok]
        a = a[a.stop >= 3 * (2 * tick * pv + 1.24) / pv]
        tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
        if tr.empty: out.append((nm, None)); continue
        out.append((nm, tr))
    return out

def zeile(m, fenster, nm, ziel_r, trend_min, tr):
    if tr is None or tr.empty: return f"{m:5s} {fenster:11s} {nm:20s} {ziel_r}R T>={trend_min}: keine Trades"
    mo = monate(tr); u = tr.usd
    pfu = u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.inf
    jahre = pd.to_datetime(tr.t_ein, unit="s").dt.year
    pj = " ".join(f"{j}:{scalp.pf(tr.R[jahre == j]):.2f}" for j in sorted(jahre.unique()))
    return (f"{m:5s} {fenster:11s} {nm:20s} {ziel_r}R T>={trend_min}: n={len(tr):4d} ({len(tr)/len(mo):.1f}/Mon) WR={(tr.R>0).mean():.0%} "
            f"PF_R={scalp.pf(tr.R):.2f} PF_$={pfu:.2f} Summe={u.sum():+,.0f}$ | Monat: Schnitt {mo.mean():+,.0f}$ bester {mo.max():+,.0f}$ "
            f"schlechtester {mo.min():+,.0f}$ Plus-Monate {(mo>0).mean():.0%} | Stop Median {tr.risiko.median():,.0f}$ | Jahre PF_R {pj}")

if __name__ == "__main__":
    FENSTER = {"00:00-14:00": (0, 14*60), "09:30-14:00": (9*60+30, 14*60)}
    for m in ("MNQ", "MNQD", "MGC", "MGCD"):
        for fn, (von, bis) in FENSTER.items():
            if m.startswith("MGC") and fn != "00:00-14:00": continue
            for ziel_r in (2.0, 1.0, 3.0):
                for trend_min in (3, -99):
                    if m.startswith("MGC") and (ziel_r != 2.0 or trend_min != 3): continue
                    for nm, tr in lauf(m, von, bis, ziel_r, trend_min):
                        print(zeile(m, fn, nm, ziel_r, trend_min if trend_min > -99 else 0, tr), flush=True)
    print("FERTIG")
