# Strategien, die auf einem 30m-Chart laufen koennen (Signale nur bei 30m-Schluss, Einstieg naechste 30m-Eroeffnung)
from alle import *
import alle
K = K30.copy(); K["tr5"] = trend_t.reindex(K.tc.to_numpy()).to_numpy()
def orb30(start, fenster_bars, k, ab):
    rows = []
    for tag, g in K.groupby("tag"):
        r = g[g.nymin == start]
        if r.empty: continue
        Hh, Ll = r.h.iloc[0], r.l.iloc[0]
        w = g[(g.nymin > start) & (g.nymin <= start + 30 * fenster_bars)]
        for x in w.itertuples():
            if x.c > Hh or x.c < Ll:
                d_ = 1 if x.c > Hh else -1
                if d_ * x.tr5 >= ab:
                    st = (x.c - Ll if d_ == 1 else Hh - x.c) + 2 * tick
                    rows.append((x.tc, d_, st, k * st))
                break
    return ms(pd.DataFrame(rows, columns=["t", "dir", "stop", "ziel"]).assign(typ=0, px=0.0, bis=0))
S30 = {}
for start, fb, k, ab in itertools.product((8*60, 8*60+30, 9*60+30), (2, 4), (2, 3), (3, 5)):
    S30[f"ORB30 {start//60:02d}:{start%60:02d} F{fb} k{k} T{ab}"] = orb30(start, fb, k, ab)
rows = []
for name, a in S30.items():
    tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
    if len(tr) < 50: continue
    y = tr.t_ein < GRENZE
    rows.append(dict(name=name, n=len(tr), pf=scalp.pf(tr.R), IS=scalp.pf(tr.R[y]), OOS=scalp.pf(tr.R[~y]), sumR=tr.R.sum(),
                     L=(tr.dir == 1).sum(), S=(tr.dir == -1).sum()))
e = pd.DataFrame(rows).sort_values("IS", ascending=False)
pd.set_option("display.width", 200); print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
e.to_pickle("tf30.pkl")
