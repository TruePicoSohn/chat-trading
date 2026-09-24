exec(open("alle4.py").read().split("PR = [")[0])
PR = ["Fibonacci 30m"]
t2 = alle.kombi(PR, True, True, PR); g = kennz(t2); yy = pd.to_datetime(t2.t0, unit="s").dt.year
mon = pd.to_datetime(t2.t1, unit="s").dt.to_period("M"); pm = t2.R.groupby(mon).sum()
s_ = m = 0
for v in t2.R: s_ = s_ + 1 if v < 0 else 0; m = max(m, s_)
t2["name"] = ["Fibonacci" if s < 50 else "Korb" for s in t2.s]
print(f"Fib(neuestes)+Korb: n={g['n']} ({g['n']/60:.1f}/Mon) WR={np.mean(t2.R>0):.2f} PF={g['pf']:.2f} IS={kennz(t2,'IS')['pf']:.2f} OOS={kennz(t2,'OOS')['pf']:.2f} "
      f"sumR={g['sumR']:.1f} DD={g['dd']:.1f}R Mon+={np.mean(pm>0):.0%} Serie={m} | " + " ".join(f"{j}:{t2.R[yy==j].sum():+.0f}" for j in range(2021, 2027)))
print(t2.groupby("name").R.agg(n="size", sumR="sum", pf=lambda r: scalp.pf(r.to_numpy())).round(2).to_string())
