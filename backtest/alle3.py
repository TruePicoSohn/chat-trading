# Fibonacci als "Markt nach Beruehrung": Limit-Preis beruehrt -> Einstieg naechste Minute (so wie im Pine-Skript),
# Stop/Ziel-Preise bleiben die urspruenglichen. Dann Kern + Fibonacci + Korb neu rechnen.
from alle import *
a = strat2.mit_trend(strat2.fibonacci(K30, A30, 0.618, 1.0, "2.0", "ny", puf=3*tick), *TR240)
C = d.c.to_numpy(); rows = []
for r in a.itertuples():
    j0 = np.searchsorted(T, r.t); j1 = np.searchsorted(T, r.bis, side="right")
    if r.dir == 1:
        hit = np.nonzero(L[j0:j1] <= r.px - tick)[0]
    else:
        hit = np.nonzero(H[j0:j1] >= r.px + tick)[0]
    if len(hit) == 0: continue
    j = j0 + hit[0]; sp = r.px - r.dir * r.stop; tp = r.px + r.dir * r.ziel
    if (r.dir == 1 and L[j] <= sp) or (r.dir == -1 and H[j] >= sp): continue       # in derselben Minute schon am Stop: auslassen
    st = (C[j] - sp) * r.dir; zi = (tp - C[j]) * r.dir
    if st <= 0 or zi <= 0: continue
    rows.append((T[j] + 60, r.dir, st, zi))
fm = pd.DataFrame(rows, columns=["t", "dir", "stop", "ziel"]).assign(typ=0, px=0.0, bis=0)
fm = ms(fm)
tr = lib.backtest(SA, fm, tick=tick, pv=pv, fee=1.24); y = tr.t_ein < GRENZE
print(f"Fibonacci Markt-nach-Beruehrung allein: n={len(tr)} PF={scalp.pf(tr.R):.2f} IS={scalp.pf(tr.R[y]):.2f} OOS={scalp.pf(tr.R[~y]):.2f} sumR={tr.R.sum():.1f}")
# Ereignisse ersetzen
nr = NAMEN.index("Fibonacci 30m")
E2 = E[E.s != nr]
E2 = pd.concat([E2, pd.DataFrame({"j": np.searchsorted(T, tr.t_ein.to_numpy().astype(np.int64)), "ein": tr.ein.to_numpy(), "dir": tr.dir.to_numpy(),
                                  "stop": tr.stop.to_numpy(), "ziel": tr.ziel.to_numpy(), "s": nr})]).sort_values(["j", "s"]).reset_index(drop=True)
import alle; alle.E = E2
PR = ["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Fibonacci 30m"]
for name, korb in (("Kern + Fibonacci(Markt) + Korb", True), ("Kern + Fibonacci(Markt)", False)):
    t2 = alle.kombi(PR, korb, True, PR); g = kennz(t2); yy = pd.to_datetime(t2.t0, unit="s").dt.year
    t2["name"] = [NAMEN[int(s)] if s < 50 else "Korb" for s in t2.s]
    print(f"{name}: n={g['n']} PF={g['pf']:.2f} IS={kennz(t2,'IS')['pf']:.2f} OOS={kennz(t2,'OOS')['pf']:.2f} sumR={g['sumR']:.1f} DD={g['dd']:.1f}R | "
          + " ".join(f"{j}:{t2.R[yy==j].sum():+.0f}" for j in range(2021, 2027)))
    print(t2.groupby("name").R.agg(n="size", sumR="sum", pf=lambda r: scalp.pf(r.to_numpy())).round(2).to_string())
