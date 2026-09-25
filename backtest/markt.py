import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc")
import numpy as np, pandas as pd, itertools, lib, strat2
SPEC = {"MGC": (0.1, 10.0), "MNQ": (0.25, 2.0), "ES": (0.25, 5.0), "MCL": (0.01, 100.0), "BTC": (5.0, 0.1), "BTCK": (5.0, 0.1), "MGCD": (0.1, 10.0), "MNQD": (0.25, 2.0), "ESD": (0.25, 5.0), "MCLD": (0.01, 100.0), "MGCX": (0.1, 10.0), "MNQX": (0.25, 2.0), "ESX": (0.25, 5.0), "MCLX": (0.01, 100.0)}   # ES gehandelt als MES
FEE = 1.24
def pf(r): return r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
def lade(m):
    d = pd.read_parquet(lib.HIER + f"m1_{m}.parquet")
    ny = pd.to_datetime(d["t"].to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    d["nymin"] = ny.hour * 60 + ny.minute; d["buy"] = 0; d["sell"] = 0
    d = d.reset_index(drop=True)
    # Rueckwaerts-Anpassung an Kontraktwechseln (Standard seit Runde 74; ROH=1 = unangepasste Daten wie bis Runde 73):
    # Sprung zwischen letztem Schluss des alten und erster Eroeffnung des neuen Kontrakts wird auf alle frueheren Preise addiert.
    import os
    if os.environ.get("ROH") != "1":
        tick = SPEC[m][0]; s = d["sym"].to_numpy(); w = np.flatnonzero(s[1:] != s[:-1]) + 1
        spr = np.round((d["o"].to_numpy()[w] - d["c"].to_numpy()[w - 1]) / tick) * tick
        adj = np.zeros(len(d))
        for i, x in zip(w, spr): adj[:i] += x
        for c in ("o", "h", "l", "c"): d[c] = d[c] + adj
    return d
def kandidaten(K, A, TR, tick):
    puf = 3 * tick; ms = 5 * tick
    C = {}
    for tiefe, sn, zm, td in itertools.product((0.5, 0.618), (0.786, 1.0), ("0", "-27", "2.0"), (60, 240)):
        C[f"Fib 30m NY {tiefe}/{sn}/{zm} T{td}"] = strat2.mit_trend(
            strat2.fibonacci(K[30], A[30], tiefe, sn, zm, "ny", puf=puf), *TR[td])
    for zm, td in itertools.product(("mess", 1.0, 2.0), (None, 60, 240)):
        a = strat2.kopf_schulter(K[15], A[15], "schluss", zm, "alle", puf=puf, min_stop=ms, max_stop=1e9)
        C[f"KS 15m {zm} T{td}"] = a if td is None else strat2.mit_trend(a, *TR[td])
    C["Ausbruch 30m Box12 2R T240"] = strat2.mit_trend(strat2.ausbruch(K[30], A[30], 12, 2.0, "schluss", 2.0, "alle",
                                                                         puf=puf, min_stop=ms, max_stop=1e9), *TR[240])
    return C
if __name__ == "__main__":
    rows = []; alle_tr = {}
    for m in sys.argv[1:] or SPEC:
        tick, pv = SPEC[m]
        mn = lade(m)
        SA = (mn["t"].to_numpy(np.int64), mn["o"].to_numpy(), mn["h"].to_numpy(), mn["l"].to_numpy(),
              mn["c"].to_numpy(), mn["nymin"].to_numpy(np.int64))
        K = {n: lib.kerzen(mn, n) for n in (15, 30)}
        A = {n: lib.atr(K[n], 14) for n in K}
        TR = {n: strat2.trend_htf(mn, n) for n in (60, 240)}
        jahr = pd.to_datetime(mn["t"], unit="s").dt.year
        for name, a in kandidaten(K, A, TR, tick).items():
            tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=FEE)
            if tr.empty: continue
            r = tr["R"].to_numpy(); y = pd.to_datetime(tr["t"], unit="s").dt.year
            eq = np.cumsum(r)
            row = dict(markt=m, strategie=name, n=len(tr), proMon=len(tr) / 60, wr=np.mean(r > 0), pf=pf(r), sumR=r.sum(),
                       maxDD=(np.maximum.accumulate(eq) - eq).max(),
                       pfL=pf(tr.loc[tr.dir == 1, "R"]), pfS=pf(tr.loc[tr.dir == -1, "R"]))
            for j in range(2021, 2027): row[str(j)] = pf(tr.loc[y == j, "R"])
            rows.append(row); alle_tr[(m, name)] = tr
        print(m, "fertig", flush=True)
    e = pd.DataFrame(rows); e.to_pickle(lib.HIER + "markt_ergeb.pkl"); pd.to_pickle(alle_tr, lib.HIER + "markt_trades.pkl")
    print("FERTIG")
