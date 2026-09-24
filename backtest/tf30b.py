exec(open("tf30.py").read().split("S30 = {}")[0])
import alle
S2 = {"ORB30 09:30": orb30(9*60+30, 4, 3, 5),
      "Fibonacci 30m": ms(strat2.mit_trend(strat2.fibonacci(K30, A30, 0.618, 1.0, "2.0", "ny", puf=3*tick), *TR240)),
      "EMA20-Kerze 30m": S["EMA20-Kerze 30m"], "Donchian NY 60m": S["Donchian NY 60m"]}
N2 = list(S2); EV = []
for nr, (name, a) in enumerate(S2.items()):
    tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
    EV.append(pd.DataFrame({"j": np.searchsorted(T, tr.t_ein.to_numpy().astype(np.int64)), "ein": tr.ein.to_numpy(), "dir": tr.dir.to_numpy(),
                            "stop": tr.stop.to_numpy(), "ziel": tr.ziel.to_numpy(), "s": nr}))
alle.E = pd.concat(EV).sort_values(["j", "s"]).reset_index(drop=True); alle.NAMEN = N2
PR = N2
for name, s, korb in (("Korb allein", [], True), ("Fib + Korb", ["Fibonacci 30m"], True), ("ORB30 + Fib", ["ORB30 09:30", "Fibonacci 30m"], False),
                      ("ORB30 + Fib + Korb", ["ORB30 09:30", "Fibonacci 30m"], True), ("ORB30 + Korb", ["ORB30 09:30"], True),
                      ("alle 30m + Korb", N2, True), ("alle 30m ohne Korb", N2, False)):
    t2 = alle.kombi(s, korb, True, PR); g = kennz(t2); yy = pd.to_datetime(t2.t0, unit="s").dt.year
    mon = pd.to_datetime(t2.t1, unit="s").dt.to_period("M"); pm = t2.R.groupby(mon).sum()
    print(f"{name:20s} n={g['n']:5d} ({g['n']/60:4.1f}/Mon) PF={g['pf']:.2f} IS={kennz(t2,'IS')['pf']:.2f} OOS={kennz(t2,'OOS')['pf']:.2f} "
          f"sumR={g['sumR']:6.1f} DD={g['dd']:5.1f}R R/DD={g['rdd']:.1f} Mon+={np.mean(pm>0):.0%} | " + " ".join(f"{j}:{t2.R[yy==j].sum():+.0f}" for j in range(2021, 2027)))
