# 1-Minuten-Einstiege nur in Richtung des Gold-Trendkorbs (netto aus letzter fertiger 60m-Kerze)
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd, itertools, lib, scalp
exec(open("korb.py").read().split("def lauf")[0])
i = mk.idx[60]; p_net = np.where(i >= 0, netto[np.clip(i, 0, None)], 0.0)
d, tick, pv = scalp.vorbereiten("MGC")
assert len(d) == len(mk.d) and (d.t.to_numpy() == mk.d["t"].to_numpy()).all()
net_t = pd.Series(p_net, index=d.t_close.to_numpy())
SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
monate = (d.t.iloc[-1] - d.t.iloc[0]) / (30.4 * 86400)
Z = {"NYvorm": (8*60+20, 11*60+30), "London": (3*60, 8*60+20), "NYnachm": (11*60+30, 16*60), "alle": (0, 16*60)}
rows = []; alle = {}
def lauf(name, a):
    a = a.dropna(); nt = net_t.reindex(a.t.to_numpy()).to_numpy()
    for ab in (1, 5, 7):
        aa = a[((a.dir == 1) & (nt >= ab)) | ((a.dir == -1) & (nt <= -ab))]
        aa = scalp.min_stop(aa, tick, pv, 3)
        tr = lib.backtest(SA, aa, tick=tick, pv=pv, fee=1.24)
        if len(tr) < 100: continue
        r = tr.R.to_numpy(); y = pd.to_datetime(tr.t, unit="s").dt.year
        row = dict(strat=name, ab=ab, n=len(tr), proMon=len(tr)/monate, wr=np.mean(r > 0), pf=scalp.pf(r),
                   usdMon=tr.usd.sum()/monate, IS=scalp.pf(tr.R[y < 2024]), OOS=scalp.pf(tr.R[y >= 2024]))
        for j in range(2021, 2027): row[str(j)] = scalp.pf(tr.R[y == j])
        rows.append(row); alle[(name, ab)] = tr
for k, (zn, (v, b)) in itertools.product((1, 1.5, 2, 3), Z.items()):
    lauf(f"Pullback k{k} {zn}", scalp.pullback(d, tick, k, v, b))
for L, k, (zn, (v, b)) in itertools.product((30, 60, 120), (1, 2, 3), Z.items()):
    # im Trend: Fehlausbruch GEGEN den Trend ausfaden = Einstieg mit dem Trend
    lauf(f"Sweep L{L} k{k} {zn}", scalp.sweep(d, tick, L, k, v, b))
for (st, nm), n, k in itertools.product(((3*60, "London"), (8*60+20, "COMEX"), (9*60+30, "NYSE")), (5, 15, 30), (1, 2, 3)):
    lauf(f"ORB {nm} {n}m k{k}", scalp.orb(d, tick, st, n, k))
e = pd.DataFrame(rows); e.to_pickle("trendscalp.pkl"); pd.to_pickle(alle, "trendscalp_tr.pkl")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
print(e.sort_values("pf", ascending=False).head(35).to_string(float_format=lambda x: f"{x:.2f}"))
print("Anteil PF>1:", round((e.pf > 1).mean(), 2), "von", len(e), "| je Schwelle:", e.groupby("ab").pf.median().round(3).to_dict())
