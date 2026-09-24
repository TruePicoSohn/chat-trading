import sys; sys.path.insert(0, ".")
import numpy as np, pandas as pd, lib, scalp
exec(open("trendscalp.py").read().split("rows = []")[0])
tr0 = pd.read_pickle("trendscalp_tr.pkl")
for key in [("ORB COMEX 30m k2", 5), ("ORB COMEX 30m k3", 5), ("ORB COMEX 30m k2", 7), ("ORB NYSE 30m k2", 7)]:
    tr = tr0[key]
    dauer = (tr.t_aus - tr.t_ein) / 60
    print(key, "Haltedauer Median/Mittel min:", dauer.median(), round(dauer.mean()), "Gruende:", tr.grund.value_counts().to_dict(),
          "Stop Median Pkt:", round(tr.stop.median(), 2))
# Kontrolle: gleiche Tage, gleiche Stop-/Zielgroesse, aber Einstieg sofort nach Spannenende in Trendrichtung (kein Ausbruch noetig)
for (st, nm) in ((8*60+20, "COMEX"), (9*60+30, "NYSE")):
    sp = d[scalp.in_zeit(d, st, st+30)].groupby("tag").agg(H=("h","max"), L=("l","min"), tc=("t_close","last"))
    nt = net_t.reindex(sp.tc.to_numpy()).to_numpy()
    for ab in (5, 7):
        for k in (2, 3):
            s = np.abs(nt) >= ab
            x = sp[s]; dr = np.sign(nt[s]).astype(int); stop = (x.H - x.L).to_numpy() + 2*tick
            a = scalp.min_stop(scalp.auftr(x.tc, dr, stop, k*stop), tick, pv, 3)
            tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); y = pd.to_datetime(tr.t, unit="s").dt.year
            print(f"KONTROLLE {nm} ab{ab} k{k}: n={len(tr)} wr={np.mean(tr.R>0):.2f} pf={scalp.pf(tr.R):.2f} IS={scalp.pf(tr.R[y<2024]):.2f} OOS={scalp.pf(tr.R[y>=2024]):.2f}")
