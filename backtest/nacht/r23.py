# Runde 23: Trade-Management fuer die Scalps (dynamisches TP/SL): festes Ziel, Break-even, Nachziehen, Teilgewinn, Zeitausstieg
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp
from numba import njit
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
@njit
def manage(O, H, L, T, NYM, j0s, dirs, stops, ziel, be_ab, trail, teil, zeit, tick, pv, fee):
    out = np.full(len(j0s), np.nan); frei = -1
    for k in range(len(j0s)):
        j = j0s[k]
        if j <= frei or j >= len(O): continue
        d = dirs[k]; r = stops[k]; ein = O[j] + d * tick; sl = ein - d * r
        tp = ein + d * ziel * r if ziel > 0 else 1e12 * d
        best = ein; teil_ok = False; res = 0.0; rest = 1.0; m = j
        while m < len(O):
            if (NYM[m] >= 970 and NYM[m] < 1080) or (zeit > 0 and m - j >= zeit) or (m > j and T[m] - T[m-1] > 3600):
                px = O[m] - d * tick; res += rest * (px - ein) * d; break
            if (d == 1 and L[m] <= sl) or (d == -1 and H[m] >= sl):
                px = (min(O[m], sl) - tick) if d == 1 else (max(O[m], sl) + tick); res += rest * (px - ein) * d; break
            if teil > 0 and not teil_ok and ((d == 1 and H[m] >= ein + teil * r + tick) or (d == -1 and L[m] <= ein - teil * r - tick)):
                res += 0.5 * teil * r; rest = 0.5; teil_ok = True; sl = ein if d == 1 else ein   # Rest auf Break-even
            if (d == 1 and H[m] >= tp + tick) or (d == -1 and L[m] <= tp - tick):
                res += rest * ziel * r; break
            best = max(best, H[m]) if d == 1 else min(best, L[m])
            if be_ab > 0 and (best - ein) * d >= be_ab * r:
                sl = max(sl, ein) if d == 1 else min(sl, ein)
            if trail > 0 and (best - ein) * d >= trail * r:
                sl = max(sl, best - trail * r) if d == 1 else min(sl, best + trail * r)
            m += 1
        out[k] = (res * pv - fee) / (r * pv); frei = m
    return out
rows = []
for m in ("MGC", "MCL"):
    d, tick, pv = scalp.vorbereiten(m)
    O, H, L, T, NYM = d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.t.to_numpy(np.int64), d.nymin.to_numpy(np.int64)
    tg = d[d.nymin < 970].groupby("tag").agg(Hh=("h", "max"), Ll=("l", "min")); rng = tg.Hh - tg.Ll
    eng = ((rng == rng.rolling(7).min()) | ((tg.Hh < tg.Hh.shift()) & (tg.Ll > tg.Ll.shift()))).shift().fillna(False)
    trm = trend_minute(m); tagOf = pd.Series(d.tag.to_numpy(), index=d.t_close.to_numpy())
    SIG = {"London 15m": scalp.orb(d, tick, 180, 15, 1, fenster=60), "COMEX 15m": scalp.orb(d, tick, 500, 15, 1, fenster=60),
           "NYSE 15m": scalp.orb(d, tick, 570, 15, 1, fenster=60)}
    for nm, a in SIG.items():
        a = scalp.min_stop(a.dropna(), tick, pv, 3)
        tt = trm.reindex(a.t.to_numpy()).to_numpy(); e_ = pd.Series(tagOf.reindex(a.t.to_numpy()).to_numpy()).map(eng).fillna(False).to_numpy().astype(bool)
        a = a[e_ & (a.dir.to_numpy() * tt >= 3)].sort_values("t")
        j0 = np.searchsorted(T, a.t.to_numpy())
        for ziel, be, tr_, teil, zeit in [(1, 0, 0, 0, 0), (1.5, 0, 0, 0, 0), (2, 0, 0, 0, 0), (3, 0, 0, 0, 0), (2, 1, 0, 0, 0), (3, 1, 0, 0, 0),
                                          (0, 0, 1, 0, 0), (0, 1, 1.5, 0, 0), (2, 0, 0, 1, 0), (3, 0, 0, 1, 0), (0, 0, 1, 1, 0),
                                          (1, 0, 0, 0, 30), (2, 0, 0, 0, 60), (0, 0, 0, 0, 30), (0, 0, 0, 0, 90)]:
            R = manage(O, H, L, T, NYM, j0, a.dir.to_numpy(np.int64), a.stop.to_numpy(), ziel, be, tr_, teil, zeit, tick, pv, 1.24)
            ok = ~np.isnan(R); r = R[ok]; y = a.t.to_numpy()[ok] < GR
            lab = f"Ziel {ziel}R" if ziel else "kein Ziel"
            lab += (f", BE ab {be}R" if be else "") + (f", nachziehen {tr_}R" if tr_ else "") + (", halb bei 1R" if teil else "") + (f", max {zeit} min" if zeit else "")
            rows.append(dict(markt=m, scalp=nm, management=lab, n=len(r), wr=(r > 0).mean(), pf=scalp.pf(r), avgR=r.mean(), IS=scalp.pf(r[y]), OOS=scalp.pf(r[~y])))
    print(m, "fertig", flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r23.pkl"); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
for (m, s), g in e.groupby(["markt", "scalp"]):
    print(f"\n{m} {s}"); print(g.sort_values("avgR", ascending=False).head(6).drop(columns=["markt", "scalp"]).round(2).to_string(index=False))
