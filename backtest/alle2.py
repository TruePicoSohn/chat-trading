from alle import *
PR = list(pd.read_pickle("alle_einzel.pkl").sort_values("IS", ascending=False).strategie)
for name, s, korb in (("Kern: COMEX+News+FOMC", ["COMEX-Ausbruch", "News 10:00", "FOMC 14:00"], False),
                      ("Kern + Korb", ["COMEX-Ausbruch", "News 10:00", "FOMC 14:00"], True),
                      ("Kern + Fibonacci", ["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Fibonacci 30m"], False),
                      ("Kern + Fibonacci + Korb", ["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Fibonacci 30m"], True),
                      ("Kern + Vortag", ["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Vortag-Ausbruch"], False)):
    tr = kombi(s, korb, True, PR); g = kennz(tr); y = pd.to_datetime(tr.t0, unit="s").dt.year
    mon = pd.to_datetime(tr.t1, unit="s").dt.to_period("M"); pm = tr.R.groupby(mon).sum()
    s_ = 0; m = 0
    for v in tr.R: s_ = s_ + 1 if v < 0 else 0; m = max(m, s_)
    print(f"{name:26s} n={g['n']:5d} ({g['n']/60:4.1f}/Mon) PF={g['pf']:.2f} IS={kennz(tr,'IS')['pf']:.2f} OOS={kennz(tr,'OOS')['pf']:.2f} "
          f"sumR={g['sumR']:6.1f} DD={g['dd']:5.1f}R R/DD={g['rdd']:.1f} Mon+={np.mean(pm>0):.0%} Serie={m} | " + " ".join(f"{j}:{tr.R[y==j].sum():+.0f}" for j in range(2021, 2027)))
