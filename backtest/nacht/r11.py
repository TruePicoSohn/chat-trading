import sys, io, contextlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r6.py").read().split("rows = []")[0])
    exec(open("nacht/r9.py").read().split("rows = []")[1].split("for nm, risiko")[0]) if False else None
def crabel2(m, von, bis, defn, tag2):
    tick_, pv_ = markt.SPEC[m]; dd = markt.lade(m); dd["t_close"] = dd.t + 60
    SA_ = (dd.t.to_numpy(np.int64), dd.o.to_numpy(), dd.h.to_numpy(), dd.l.to_numpy(), dd.c.to_numpy(), dd.nymin.to_numpy(np.int64))
    tg = dd[dd.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L; atr20 = rng.rolling(20).mean()
    ins = (tg.H < tg.H.shift()) & (tg.L > tg.L.shift()); nr7 = rng == rng.rolling(7).min()
    flag = nr7 | ins | (rng < 0.6 * atr20) if defn == "breit" else nr7 | ins
    lv = pd.concat([tg[["H", "L"]].shift(), flag.shift().rename("f")], axis=1).dropna(); lv = lv[lv.f.astype(bool)][["H", "L"]].assign(tagn=1)
    if tag2:
        tags = np.array(sorted(tg.index)); nxt = pd.Series(tags[1:], index=tags[:-1]); lv2 = lv.copy(); lv2.index = nxt.reindex(lv.index).to_numpy()
        lv = pd.concat([lv, lv2[~pd.isna(lv2.index)].assign(tagn=2)])
    x = dd[(dd.nymin >= von) & (dd.nymin < bis)].merge(lv, left_on="tag", right_index=True, how="inner")
    x = x[(x.c > x.H) | (x.c < x.L)].sort_values(["tagn", "t"]).groupby("tag").head(1); x = x.assign(dir=np.where(x.c > x.H, 1, -1))
    st = np.abs(x.c - np.where(x.dir == 1, x.L, x.H)) + 2 * tick_
    ok = x.dir.to_numpy() * trend_minute(m).reindex(x.t_close.to_numpy()).to_numpy() >= 3
    a = pd.DataFrame({"t": x.t_close.to_numpy(np.int64), "dir": x.dir.to_numpy(), "typ": 0, "px": 0.0, "stop": st, "ziel": 2 * st, "bis": 0})[ok]
    a = a[a.stop >= 3 * (2 * tick_ * pv_ + 1.24) / pv_]
    return lib.backtest(SA_, a, tick=tick_, pv=pv_, fee=1.24).rename(columns={"t_aus": "t1"})[["t1", "R", "stop"]]
V = {"Gold eng | Oel": (crabel2("MGC", 0, 14*60, "breit", False), crabel2("MCL", 8*60, 12*60, "nr7i", False)),
     "Gold eng+2.Tag | Oel": (crabel2("MGC", 0, 14*60, "breit", True), crabel2("MCL", 8*60, 12*60, "nr7i", False)),
     "Gold eng+2.Tag | Oel+2.Tag": (crabel2("MGC", 0, 14*60, "breit", True), crabel2("MCL", 8*60, 12*60, "nr7i", True))}
rows = []
for (nm, (g, o)), risiko, firma in itertools.product(V.items(), (750, 1000), ("Lucid", "MFFU")):
    t = pd.concat([usd(g, 10.0, risiko, "min1", 10), usd(o, 100.0, risiko, "min1", 10)]); t = t[t.q > 0]
    x = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
    rows.append(dict(portfolio=nm, risiko=risiko, firma=firma, trades_mon=len(t) / 60, wr=(t.R > 0).mean(), usd_mon=t.R.sum() / 60, **x))
e = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(e.drop(columns=["konten"]).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
