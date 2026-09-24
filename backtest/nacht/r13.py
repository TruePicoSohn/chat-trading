# Runde 13: Paket "enger Vortag": Crabel Gold + Crabel Oel + COMEX-ORB (eng, T>=3) + Fibonacci (eng) - Prop-Sim
import sys, io, contextlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r6.py").read().split("rows = []")[0])
tgx = markt.lade("MGC"); tgx = tgx[tgx.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rr = tgx.H - tgx.L
engx = ((rr == rr.rolling(7).min()) | ((tgx.H < tgx.H.shift()) & (tgx.L > tgx.L.shift()))).shift().fillna(False)
tagOf = pd.Series(d.tag.to_numpy(), index=d.t.to_numpy())
def nur_eng(tr, col):
    m_ = pd.Series(tagOf.reindex(tr[col].astype(np.int64).to_numpy()).to_numpy()).map(engx).fillna(False).to_numpy().astype(bool); return tr[m_]
fib = lib.backtest(SA, ms(strat2.mit_trend(strat2.fibonacci(K30, A30, 0.618, 1.0, "2.0", "ny", puf=3*tick), *TR240)), tick=tick, pv=pv, fee=1.24)
fibE = nur_eng(fib, "t_ein").rename(columns={"t_aus": "t1"})[["t1", "R", "stop"]]
orb = lib.backtest(SA, S["COMEX-Ausbruch"].assign(stop=S["COMEX-Ausbruch"].stop), tick=tick, pv=pv, fee=1.24)
a_ = scalp.orb(d, tick, 8*60+20, 30, 3); tt = trend_t.reindex(a_.t.to_numpy()).to_numpy()
orbE = nur_eng(lib.backtest(SA, ms(a_[a_.dir.to_numpy() * tt >= 3]), tick=tick, pv=pv, fee=1.24), "t_ein").rename(columns={"t_aus": "t1"})[["t1", "R", "stop"]]
P = {"Crabel G+O": [(G["Crabel MGC"], 10.0), (MCL, 100.0)],
     "Crabel G+O + ORB eng": [(G["Crabel MGC"], 10.0), (MCL, 100.0), (orbE, 10.0)],
     "Crabel G+O + ORB eng + Fib eng": [(G["Crabel MGC"], 10.0), (MCL, 100.0), (orbE, 10.0), (fibE, 10.0)]}
rows = []
for (nm, parts), risiko, firma in itertools.product(P.items(), (500, 750, 1000), ("Lucid", "MFFU")):
    t = pd.concat([usd(x, p, risiko, "min1", 10) for x, p in parts]); t = t[t.q > 0]
    s = sim(t[["datum", "R"]], 1.0, firma, eval_max=250)
    rows.append(dict(paket=nm, risiko=risiko, firma=firma, trades_mon=len(t) / 60, wr=(t.R > 0).mean(), usd_mon=t.R.sum() / 60, **s))
e = pd.DataFrame(rows); pd.set_option("display.width", 250)
print(e.drop(columns=["konten"]).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
