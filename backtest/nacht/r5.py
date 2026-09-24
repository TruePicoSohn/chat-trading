# Runde 5: Crabel+Trend in Kombi mit Fib+Korb (MGC) und parallel MCL; Prop-Simulation
import sys, io, contextlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("prop.py").read().split('if __name__ == "__main__":')[0])
from trend5 import trend_minute
import markt
def crabel(m, filt, von, bis, stopart, ab, zm):
    tick_, pv_ = markt.SPEC[m]; dd = markt.lade(m); dd["t_close"] = dd.t + 60
    SA_ = (dd.t.to_numpy(np.int64), dd.o.to_numpy(), dd.h.to_numpy(), dd.l.to_numpy(), dd.c.to_numpy(), dd.nymin.to_numpy(np.int64))
    trd = trend_minute(m)
    tg = dd[dd.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min")); rng = tg.H - tg.L
    fl = pd.DataFrame({"nr7": rng == rng.rolling(7).min(), "inside": (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())}); fl["nr7|inside"] = fl.nr7 | fl.inside
    vor = pd.concat([tg.shift(), fl.shift()], axis=1).dropna(); lv = vor[vor[filt].astype(bool)][["H", "L"]]
    x = dd[(dd.nymin >= von) & (dd.nymin < bis)].join(lv, on="tag", how="inner")
    x = x[(x.c > x.H) | (x.c < x.L)].groupby("tag").head(1); x = x.assign(dir=np.where(x.c > x.H, 1, -1))
    ref = np.where(x.dir == 1, x.L, x.H) if stopart == "seite" else (x.H + x.L) / 2
    st = np.abs(x.c - ref) + 2 * tick_; tt = trd.reindex(x.t_close.to_numpy()).to_numpy()
    a = pd.DataFrame({"t": x.t_close.to_numpy(np.int64), "dir": x.dir.to_numpy(), "typ": 0, "px": 0.0, "stop": st, "ziel": zm * st, "bis": 0})
    a = a[(a.stop >= 3 * (2 * tick_ * pv_ + 1.24) / pv_) & (a.dir.to_numpy() * tt >= ab)]
    return lib.backtest(SA_, a, tick=tick_, pv=pv_, fee=1.24)
cg = crabel("MGC", "nr7|inside", 0, 14*60, "seite", 3, 2)
cl = crabel("MCL", "nr7|inside", 8*60, 12*60, "mitte", 3, 2)
print("Crabel MGC", len(cg), round(scalp.pf(cg.R), 2), "| Crabel MCL", len(cl), round(scalp.pf(cl.R), 2), flush=True)
# Crabel MGC als Ereignis in die Kombi (Prioritaet vor Fibonacci)
alle.NAMEN = NAMEN + ["Crabel"]; nr = len(NAMEN)
alle.E = pd.concat([alle.E, pd.DataFrame({"j": np.searchsorted(T, cg.t_ein.to_numpy().astype(np.int64)), "ein": cg.ein.to_numpy(), "dir": cg.dir.to_numpy(),
                    "stop": cg.stop.to_numpy(), "ziel": cg.ziel.to_numpy(), "s": nr})]).sort_values(["j", "s"]).reset_index(drop=True)
def als_tr(t2):
    t2 = t2.copy(); t2["datum"] = pd.to_datetime(t2.t1, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize(); return t2[["datum", "R"]]
def tr_von(bt):
    return pd.DataFrame({"datum": pd.to_datetime(bt.t_aus.astype(np.int64), unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize(), "R": bt.R.to_numpy()})
V = {"Fib+Korb": als_tr(alle.kombi(["Fibonacci 30m"], True, True, ["Fibonacci 30m"])),
     "Crabel+Fib+Korb": als_tr(alle.kombi(["Crabel", "Fibonacci 30m"], True, True, ["Crabel", "Fibonacci 30m"])),
     "Crabel+Fib (ohne Korb)": als_tr(alle.kombi(["Crabel", "Fibonacci 30m"], False, True, ["Crabel", "Fibonacci 30m"])),
     "nur Crabel MGC": tr_von(cg), "Crabel MGC + MCL": pd.concat([tr_von(cg), tr_von(cl)])}
V["Crabel+Fib+Korb + Crabel MCL"] = pd.concat([V["Crabel+Fib+Korb"], tr_von(cl)])
for k, t in V.items():
    s = t.sort_values("datum").R; eq = s.cumsum(); y = t.sort_values("datum").datum.dt.year
    print(f"{k:32s} n={len(t)} WR={(t.R>0).mean():.2f} PF={scalp.pf(t.R.to_numpy()):.2f} sumR={t.R.sum():.1f} DD={(eq.cummax()-eq).max():.1f}R | "
          + " ".join(f"{j}:{s[y.values==j].sum():+.0f}" for j in range(2021, 2027)), flush=True)
rows = []
for (k, t), firma, risiko in itertools.product(V.items(), ("MFFU", "Lucid"), (150, 250, 350, 500)):
    rows.append(dict(strategie=k, firma=firma, risiko=risiko, **sim(t, risiko, firma)))
e = pd.DataFrame(rows); e.to_pickle("nacht/r5.pkl"); pd.set_option("display.width", 230); pd.set_option("display.max_rows", 100)
print(e.sort_values("ausgezahlt_je_konto", ascending=False).head(25).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
