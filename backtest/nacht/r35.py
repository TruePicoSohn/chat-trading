# Runde 35: neue Filter fuer Eroeffnungs-Scalps -> mehr Trades bei hoeherem PF
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from trend5 import trend_minute
from r34 import sim
SES = {"nyse0930_5": (570, 5), "nyse0930_15": (570, 15), "us1000_15": (600, 15), "comex0820_15": (500, 15), "london03_15": (180, 15), "asien20_30": (1200, 30)}
EX = {"2R": (2, 0, 0, 0, 0, 0), "3R": (3, 0, 0, 0, 0, 0), "3R+BE1": (3, 1, 0, 0, 0, 0), "5R+BE1+trail2/1": (5, 1, 2, 1, 0, 0)}
rows = []
for m in ("MGC", "MCL", "ES", "MNQ"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    tt = trend_minute(m).reindex(d.t_close.to_numpy()).fillna(0).to_numpy()
    tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last"), O=("o", "first")); r = tg.H - tg.L
    atr = r.rolling(14).mean().shift(); ruhig = ((r == r.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))).shift().fillna(False).astype(bool)
    vH, vL, vC, vO = tg.H.shift(), tg.L.shift(), tg.C.shift(), tg.O.shift()
    tagO = d.groupby("tag").o.first()
    pvw = ((d.h + d.l + d.c) / 3 * d.v).groupby(d.tag).cumsum() / d.v.groupby(d.tag).cumsum().replace(0, np.nan)
    e200 = d.c.ewm(span=200).mean(); e200s = e200 - e200.shift(30)
    c, h, l, o, v = (d[k].to_numpy() for k in "chlov")
    arr = (d.t.to_numpy(np.int64), o, h, l, c, d.nymin.to_numpy(np.int64))
    for snm, (s0, n) in SES.items():
        a = scalp.orb(d, tick, s0, n, 1, fenster=60)
        j = np.searchsorted(d.t_close.to_numpy(), a.t.to_numpy()); dr = a.dir.to_numpy().astype(np.int64); st = a.stop.to_numpy()
        ok = st >= 3 * (2 * tick * pv + 1.24) / pv; j, dr, st = j[ok], dr[ok], st[ok]
        tag = d.tag.to_numpy()[j]
        # Spanne: Hoehe und Volumen
        spm = (d.nymin >= s0) & (d.nymin < s0 + n); sp = d[spm].groupby("tag").agg(sH=("h", "max"), sL=("l", "min"), sV=("v", "sum"), sO=("o", "first"))
        sp["relv"] = sp.sV / sp.sV.rolling(20).mean().shift()
        S = sp.reindex(tag)
        A = atr.reindex(tag).to_numpy()
        F = pd.DataFrame({
            "trend": dr * tt[j], "ruhig": ruhig.reindex(tag).to_numpy().astype(float),
            "spanne_atr": (S.sH - S.sL).to_numpy() / A, "stop_atr": st / A, "relvol": S.relv.to_numpy(),
            "nacht": dr * (S.sO.to_numpy() - tagO.reindex(tag).to_numpy()) / A,          # Bewegung seit 18:00 bis Spannenbeginn in Richtung
            "gap": dr * (S.sO.to_numpy() - vC.reindex(tag).to_numpy()) / A,            # zum Vortagesschluss (16:10)
            "vortag_richtung": dr * np.sign(vC.reindex(tag).to_numpy() - vO.reindex(tag).to_numpy()),
            "ueber_vortag": dr * np.where(c[j] > vH.reindex(tag).to_numpy(), 1, np.where(c[j] < vL.reindex(tag).to_numpy(), -1, 0)),
            "vwap": dr * (c[j] - pvw.to_numpy()[j]) / A, "ema200": dr * np.sign(c[j] - e200.to_numpy()[j]), "ema200_steig": dr * np.sign(e200s.to_numpy()[j]),
            "kerze": np.where(dr == 1, (c[j] - l[j]), (h[j] - c[j])) / np.maximum(h[j] - l[j], tick),
            "kerze_vol": v[j] / pd.Series(v).rolling(60).mean().to_numpy()[j],
            "minute": d.nymin.to_numpy()[j] - (s0 + n), "wtag": pd.to_datetime(d.t.to_numpy()[j], unit="s").dayofweek})
        o_ = np.argsort(j, kind="stable"); j, dr, st, F = j[o_], dr[o_], st[o_], F.iloc[o_].reset_index(drop=True)
        for enm, (k, be, ts, td, nb, tl) in EX.items():
            res = sim(*arr, j.astype(np.int64), dr, st, float(k), float(be), float(ts), float(td), nb, tl, tick, pv, 1.24)
            rows.append(F.assign(m=m, ses=snm, exit=enm, R=res[:, 0], t=res[:, 2]))
    print(m, flush=True)
X = pd.concat(rows); X = X[X.R.notna()]; X["jahr"] = pd.to_datetime(X.t, unit="s").dt.year; X.to_pickle("nacht/r35.pkl")
