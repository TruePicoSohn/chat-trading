import sys, io, contextlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r6.py").read().split("rows = []")[0])
d_ = markt.lade("MGC"); d_["t_close"] = d_.t + 60; trd = trend_minute("MGC")
tg = d_[d_.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L
eng = ((rng == rng.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))).shift().fillna(False)
a = scalp.orb(d_.assign(rng=d_.h - d_.l), tick, 8*60+20, 30, 3)
tt = trd.reindex(a.t.to_numpy()).to_numpy(); tagv = pd.Series(d_.set_index("t_close").tag.reindex(a.t.to_numpy()).to_numpy()).map(eng).fillna(False).to_numpy()
orb = lib.backtest(SA, a[(a.dir.to_numpy() * tt >= 3) & tagv], tick=tick, pv=pv, fee=1.24).rename(columns={"t_aus": "t1"})[["t1", "R", "stop"]]
rows = []
for nm, risiko, maxkt, firma in itertools.product(("Crabel Gold+Oel", "Crabel Gold+Oel + ORB eng"), (750, 1000, 1250), (10,), ("Lucid", "MFFU")):
    parts = [usd(G["Crabel MGC"], 10.0, risiko, "min1", maxkt), usd(MCL, 100.0, risiko, "min1", maxkt)]
    if "ORB" in nm: parts.append(usd(orb, 10.0, risiko, "min1", maxkt))
    t = pd.concat(parts); t = t[t.q > 0]
    s = t.sort_values("datum").R; eq = s.cumsum()
    x = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
    rows.append(dict(strategie=nm, risiko=risiko, firma=firma, trades=len(t), wr=(t.R > 0).mean(), usd_mon=t.R.sum() / 60, maxDD=(eq.cummax() - eq).max(), **x))
e = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(e.drop(columns=["konten"]).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
