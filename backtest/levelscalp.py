# 1m-Einstiege an Vortages-Levels (POC/VAH/VAL/PDH/PDL aus Volumenprofil), gefiltert mit SYMMETRISCHEM Trend (60m)
import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd, itertools, lib, scalp, levels1m
exec(open("korb.py").read().split("def lauf")[0])
i60 = mk.idx[60]
summe = S.sum(0)                                        # -5..+5, Long und Short gleich gewichtet
t5 = np.where(i60 >= 0, summe[np.clip(i60, 0, None)], 0.0)
d, tick, pv = scalp.vorbereiten("MGC")
d["trend"] = t5
SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
monate = (d.t.iloc[-1] - d.t.iloc[0]) / (30.4 * 86400)
SESS = sys.argv[1] if len(sys.argv) > 1 else "voll"
LV = levels1m.profil_levels(d, tick, SESS)
d = d.join(LV, on="tag")
lo5 = d.l.rolling(5).min(); hi5 = d.h.rolling(5).max(); pc = d.c.shift(1); ptag = d.tag.shift(1)
NAMEN = ["poc", "vah", "val", "pdh", "pdl"]

def signale(art, lv, ab, von, bis):
    L = d[lv]; tz = (d.nymin >= von) & (d.nymin < bis) & (ptag == d.tag) & L.notna()
    up = d.trend >= ab; dn = d.trend <= -ab
    if art == "Abpraller":      # kommt von der Trendseite, sticht an/durch das Level, schliesst wieder auf der Trendseite
        sL = tz & up & (pc > L) & (d.l <= L) & (d.c > L) & (d.c > d.o)
        sS = tz & dn & (pc < L) & (d.h >= L) & (d.c < L) & (d.c < d.o)
        stL = d.c - np.minimum(d.l, L) + 2 * tick; stS = np.maximum(d.h, L) - d.c + 2 * tick
    else:                        # Ausbruch in Trendrichtung per 1m-Schluss
        sL = tz & up & (pc <= L) & (d.c > L)
        sS = tz & dn & (pc >= L) & (d.c < L)
        stL = d.c - lo5 + 2 * tick; stS = hi5 - d.c + 2 * tick
    out = []
    for s, dr, st in ((sL, 1, stL), (sS, -1, stS)):
        x = d[s].assign(stop=st[s]).groupby("tag").head(1)     # nur erste Beruehrung je Tag, Level und Richtung
        out.append(x.assign(dir=dr, lv=lv))
    return pd.concat(out)

rows = []; alle = {}
def bewerte(name, sig, k, extra):
    a = scalp.min_stop(scalp.auftr(sig.t_close, sig.dir, sig.stop, k * sig.stop), tick, pv, 3)
    tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
    if len(tr) < 80: return
    r = tr.R.to_numpy(); y = pd.to_datetime(tr.t, unit="s").dt.year
    row = dict(name=name, k=k, **extra, n=len(tr), proMon=len(tr)/monate, nLong=(tr.dir == 1).sum(), nShort=(tr.dir == -1).sum(),
               wr=np.mean(r > 0), pf=scalp.pf(r), pfL=scalp.pf(tr.R[tr.dir == 1]), pfS=scalp.pf(tr.R[tr.dir == -1]),
               avgR=r.mean(), IS=scalp.pf(tr.R[y < 2024]), OOS=scalp.pf(tr.R[y >= 2024]))
    for j in range(2021, 2027): row[str(j)] = scalp.pf(tr.R[y == j])
    rows.append(row); alle[(name, k, tuple(extra.values()))] = tr

Z = {"London": (3*60, 8*60+20), "NY": (8*60+20, 16*60), "03-16": (3*60, 16*60)}
for art, ab, (zn, (v, b)) in itertools.product(("Abpraller", "Ausbruch"), (1, 3, 5), Z.items()):
    sigs = {lv: signale(art, lv, ab, v, b) for lv in NAMEN}
    for k in (1, 1.5, 2, 3):
        for lv in NAMEN:
            bewerte(f"{art} {lv}", sigs[lv], k, dict(trend=ab, zeit=zn))
        bewerte(f"{art} ALLE", pd.concat(sigs.values()), k, dict(trend=ab, zeit=zn))
# Vergleich: COMEX-Eroeffnungsausbruch mit symmetrischem Trend
for ab, k in itertools.product((1, 3, 5), (2, 3)):
    a = scalp.orb(d, tick, 8*60+20, 30, k)
    tt = pd.Series(d.trend.to_numpy(), index=d.t_close.to_numpy()).reindex(a.t.to_numpy()).to_numpy()
    a = a[((a.dir == 1) & (tt >= ab)) | ((a.dir == -1) & (tt <= -ab))]
    bewerte("ORB COMEX 30m", a.rename(columns={"t": "t_close"}).assign(stop=a.stop.to_numpy()), k, dict(trend=ab, zeit="NY"))
e = pd.DataFrame(rows); e.to_pickle(f"levelscalp_{SESS}.pkl"); pd.to_pickle(alle, f"levelscalp_{SESS}_tr.pkl")
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 500)
f = lambda x: f"{x:.2f}"
print("Sitzung:", SESS, "| Varianten:", len(e), "| Anteil PF>1:", round((e.pf > 1).mean(), 2))
print(e[e.n >= 150].sort_values("pf", ascending=False).head(30).drop(columns=["avgR"]).to_string(float_format=f))
print("\nMedian-PF je Level/Art:"); print(e.groupby("name").pf.median().round(3).sort_values().to_string())
print("\nMedian-PF je Trendschwelle:", e.groupby("trend").pf.median().round(3).to_dict())
print(e[e.name == "ORB COMEX 30m"].drop(columns=["avgR"]).to_string(float_format=f))
