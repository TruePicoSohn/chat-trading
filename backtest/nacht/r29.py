# Runde 29: mehr Trades - lockerere Tagesfilter (NR4, unter Durchschnitt, alle), Trend 2/3, weitere Sessions, weitere Maerkte
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import lib, markt, scalp
from trend5 import trend_minute
src = open("prop.py").read(); exec(src[src.index("def sim("):src.index('if __name__')])
SES = {"crabel": None, "asien20_30": (20*60, 30), "london03_15": (3*60, 15), "comex0820_15": (8*60+20, 15),
       "nyse0930_15": (9*60+30, 15), "nyse0930_5": (9*60+30, 5), "us1000_15": (10*60, 15), "london03_30": (3*60, 30), "asien18_60": (18*60, 60)}
CRV = {"crabel": 2}
def run(m):
    tick, pv = markt.SPEC[m]; dd = markt.lade(m); dd["t_close"] = dd.t + 60
    SA = (dd.t.to_numpy(np.int64), dd.o.to_numpy(), dd.h.to_numpy(), dd.l.to_numpy(), dd.c.to_numpy(), dd.nymin.to_numpy(np.int64))
    trd = trend_minute(m)
    tg = dd[dd.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); r = tg.H - tg.L
    ins = (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())
    F = {"ruhig": (r == r.rolling(7).min()) | ins, "nr4": (r == r.rolling(4).min()) | ins,
         "unter_schnitt": (r < r.rolling(10).mean()) | ins, "alle": pd.Series(True, index=tg.index)}
    F = {k: v.shift().fillna(False).astype(bool) for k, v in F.items()}
    vor = tg.shift()
    out = []
    for ses, spec in SES.items():
        if ses == "crabel":
            x = dd[dd.nymin < 14*60].join(vor, on="tag", how="inner"); x = x[(x.c > x.H) | (x.c < x.L)].groupby("tag").head(1)
            dr = np.where(x.c > x.H, 1, -1); st = np.where(dr == 1, x.c - x.L, x.H - x.c) + 2 * tick; tt_, tag_ = x.t_close.to_numpy(np.int64), x.tag.to_numpy()
            crvs = [2]
        else:
            s0, n = spec
            a = scalp.orb(dd, tick, s0, n, 1, fenster=60)
            tt_ = a.t.to_numpy(np.int64); dr = a.dir.to_numpy(); st = a.stop.to_numpy()
            tag_ = pd.Series(dd.tag.to_numpy(), index=dd.t_close.to_numpy()).reindex(tt_).to_numpy(); crvs = [1, 2, 3]
        tv = trd.reindex(tt_).to_numpy()
        for crv, tmin in itertools.product(crvs, (2, 3)):
            a = pd.DataFrame({"t": tt_, "dir": dr, "typ": 0, "px": 0.0, "stop": st, "ziel": crv * st, "bis": 0, "tag": tag_})
            ok = (dr * tv >= tmin) & (st >= 3 * (2 * tick * pv + 1.24) / pv)
            a = a[ok]
            if a.empty: continue
            tr = lib.backtest(SA, a.drop(columns="tag"), tick=tick, pv=pv, fee=1.24)
            tr["tag"] = pd.Series(dd.tag.to_numpy(), index=dd.t_close.to_numpy()).reindex(tr.t.to_numpy(np.int64)).to_numpy()
            for fn, fv in F.items():
                msk = pd.Series(tr.tag).map(fv).fillna(False).to_numpy().astype(bool)
                x = tr[msk]
                out.append(x.assign(m=m, ses=ses, crv=crv, tmin=tmin, filt=fn)[["t_ein", "t_aus", "R", "stop", "dir", "m", "ses", "crv", "tmin", "filt"]])
    return pd.concat(out)
if __name__ == "__main__":
    A = pd.concat([run(m) for m in ("MGC", "MCL", "MNQ", "ES")]); A.to_pickle("nacht/r29.pkl")
    j = pd.to_datetime(A.t_aus, unit="s").dt.year
    A["oos"] = j >= 2024
    def st(g):
        R = g.R.to_numpy(); o = g.oos.to_numpy()
        return pd.Series(dict(n=len(g), mon=len(g) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(), pf_is=scalp.pf(R[~o]), pf_oos=scalp.pf(R[o])))
    e = A.groupby(["m", "ses", "crv", "tmin", "filt"]).apply(st).reset_index(); e.to_pickle("nacht/r29_stat.pkl")
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
    g = e[(e.pf_is > 1.15) & (e.pf_oos > 1.15) & (e.n >= 60)].sort_values("avgR", ascending=False)
    print(g.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
