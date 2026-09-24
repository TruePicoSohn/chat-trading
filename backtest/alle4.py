# Wie im Pine-Skript: immer nur EIN wartendes Fibonacci-Setup (das neueste ersetzt das alte), gueltig bis 16:10
from alle import *
import alle
a = ms(strat2.mit_trend(strat2.fibonacci(K30, A30, 0.618, 1.0, "2.0", "ny", puf=3*tick), *TR240)).sort_values("t").reset_index(drop=True)
nxt = a.t.shift(-1).fillna(2**62).astype(np.int64)
a["bis"] = np.minimum(a.bis, nxt - 1)
tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); y = tr.t_ein < GRENZE
print(f"Fibonacci nur neuestes Setup: n={len(tr)} PF={scalp.pf(tr.R):.2f} IS={scalp.pf(tr.R[y]):.2f} OOS={scalp.pf(tr.R[~y]):.2f} sumR={tr.R.sum():.1f}")
nr = NAMEN.index("Fibonacci 30m")
alle.E = pd.concat([E[E.s != nr], pd.DataFrame({"j": np.searchsorted(T, tr.t_ein.to_numpy().astype(np.int64)), "ein": tr.ein.to_numpy(), "dir": tr.dir.to_numpy(),
                    "stop": tr.stop.to_numpy(), "ziel": tr.ziel.to_numpy(), "s": nr})]).sort_values(["j", "s"]).reset_index(drop=True)
PR = ["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Fibonacci 30m"]
t2 = alle.kombi(PR, True, True, PR); g = kennz(t2); yy = pd.to_datetime(t2.t0, unit="s").dt.year
mon = pd.to_datetime(t2.t1, unit="s").dt.to_period("M"); pm = t2.R.groupby(mon).sum()
s_ = m = 0
for v in t2.R: s_ = s_ + 1 if v < 0 else 0; m = max(m, s_)
print(f"Kern + Fibonacci + Korb: n={g['n']} WR={np.mean(t2.R>0):.2f} PF={g['pf']:.2f} IS={kennz(t2,'IS')['pf']:.2f} OOS={kennz(t2,'OOS')['pf']:.2f} sumR={g['sumR']:.1f} "
      f"DD={g['dd']:.1f}R Mon+={np.mean(pm>0):.0%} Serie={m} | " + " ".join(f"{j}:{t2.R[yy==j].sum():+.0f}" for j in range(2021, 2027)))
t2["name"] = [NAMEN[int(s)] if s < 50 else "Korb" for s in t2.s]
print(t2.groupby("name").R.agg(n="size", sumR="sum", pf=lambda r: scalp.pf(r.to_numpy())).round(2).to_string())
