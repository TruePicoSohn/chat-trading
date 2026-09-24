# Runde 12: Hilft "enger Vortag" auch anderen Strategien? (Fibonacci 30m, Korb-Trades, COMEX-ORB)
import sys, io, contextlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("alle4.py").read().split("PR = [")[0])
tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L
eng = ((rng == rng.rolling(7).min()) | ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift()))).shift().fillna(False)
weit = (rng > 1.3 * rng.rolling(20).mean()).shift().fillna(False)
tagOf = pd.Series(d.tag.to_numpy(), index=d.t.to_numpy())
def teile(nm, tr, tcol):
    tg_ = tagOf.reindex(tr[tcol].astype(np.int64).to_numpy()).to_numpy(); e_ = pd.Series(tg_).map(eng).fillna(False).to_numpy().astype(bool); w_ = pd.Series(tg_).map(weit).fillna(False).to_numpy().astype(bool)
    for lab, msk in (("alle", np.ones(len(tr), bool)), ("enger Vortag", e_), ("weiter Vortag", w_), ("sonst", ~e_ & ~w_)):
        r = tr.R.to_numpy()[msk]
        if len(r) > 20: print(f"{nm:14s} {lab:14s} n={len(r):5d} WR={np.mean(r>0):.2f} PF={scalp.pf(r):.2f} avgR={r.mean():.3f}")
fib = lib.backtest(SA, ms(strat2.mit_trend(strat2.fibonacci(K30, A30, 0.618, 1.0, "2.0", "ny", puf=3*tick), *TR240)), tick=tick, pv=pv, fee=1.24)
teile("Fibonacci", fib, "t_ein")
k = alle.kombi([], True, True, ["x"]); k["t0"] = (k.t0 // 60 * 60); teile("Korb", k, "t0")
teile("COMEX-ORB T5", lib.backtest(SA, S["COMEX-Ausbruch"], tick=tick, pv=pv, fee=1.24), "t_ein")
