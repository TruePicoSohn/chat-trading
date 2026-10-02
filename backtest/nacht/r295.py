# Runde 295: TradingView-Liste des Nutzers (MNQ Sitzungsplan 50K, 02.10.2025-02.10.2026) vs. unabhaengige Pine-Umsetzung r252 (Kerzen), Trade fuer Trade.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r252.py").read(); exec(src.split('if os.environ.get("CUT"): pd.to_pickle')[0]); exec("def ausf" + src.split("def ausf")[1].split("NEU = {")[0])
KT = dict(L=2, P=2, C=1, B=1, W=1, N=1, I=1)
bt = []
for k, lst in sig.items():
    for s in lst:
        r = ausf(*s)
        if r and "2025-10-02" <= r[0] <= "2026-09-23": bt.append(dict(dt=r[0], k=k, min=r[1], dd=r[2], bt=r[3] * KT[k]))
B = pd.DataFrame(bt)
x = pd.read_csv("nacht/r295_tv_sitzungsplan.csv"); x.columns = [c.strip("﻿") for c in x.columns]
e = x[x.Type.str.startswith("Entry")].copy(); a = x[x.Type.str.startswith("Exit")].groupby("Trade number")["Net PnL USD"].sum()
e["tv"] = e["Trade number"].map(a); e["dt"] = e["Date and time"].str[:10]; e["min"] = e["Date and time"].str[11:13].astype(int) * 60 + e["Date and time"].str[14:16].astype(int)
e["k"] = e.Signal.str[0]; e["dd"] = np.where(e.Signal.str[-1] == "L", 1, -1); e = e[e.dt <= "2026-09-23"]
M = e.merge(B, on=["dt", "k", "dd"], how="outer", suffixes=("_tv", "_bt"), indicator=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print(f"Zeitraum 02.10.2025-23.09.2026 | TradingView {len(e)} Trades, {e.tv.sum():+,.0f} $, PF {pf(e.tv):.2f} | Backtest (ohne Netting) {len(B)} Trades, {B.bt.sum():+,.0f} $, PF {pf(B.bt):.2f}")
print("\nBaustein | TV N / $ | Backtest N / $ | gleiche Trades | davon gleiche Minute | Ergebnis +-10 $")
for k in "LPCBWNI":
    g = M[M.k == k]; both = g[g._merge == "both"]
    print(f"   {k}     | {(g._merge != 'right_only').sum():3d} / {g.tv.sum():+8,.0f} | {(g._merge != 'left_only').sum():3d} / {g.bt.sum():+8,.0f} | {len(both):3d} | {(both.min_tv == both.min_bt).sum():3d} | {(abs(both.tv - both.bt) <= 10).mean():4.0%}")
print("\nNur in TradingView:"); print(M[M._merge == "left_only"][["dt", "k", "dd", "min_tv", "tv"]].to_string(index=False))
print("\nNur im Backtest:"); print(M[M._merge == "right_only"][["dt", "k", "dd", "min_bt", "bt"]].to_string(index=False))
b = M[M._merge == "both"].assign(diff=lambda d: d.tv - d.bt)
print("\nGroesste Abweichungen bei gleichen Trades:"); print(b.reindex(b["diff"].abs().sort_values(ascending=False).index).head(10)[["dt", "k", "dd", "min_tv", "min_bt", "tv", "bt", "diff"]].round(0).to_string(index=False))
# Netting-Pruefung: war bei "nur im Backtest" in TradingView gerade eine GEGENposition offen (oder Feiertag)?
x2 = x.copy(); x2["ts"] = pd.to_datetime(x2["Date and time"], errors="coerce").fillna(pd.Timestamp("2030-01-01")); en = x2[x2.Type.str.startswith("Entry")].set_index("Trade number"); ex = x2[x2.Type.str.startswith("Exit")].groupby("Trade number").ts.max()
pos = pd.DataFrame({"von": en.ts, "bis": ex, "dd": np.where(en.Signal.str[-1] == "L", 1, -1)})
nb = M[M._merge == "right_only"].copy(); grund = []
for r in nb.itertuples():
    t = pd.Timestamp(f"{r.dt} {int(r.min_bt) // 60:02d}:{int(r.min_bt) % 60:02d}")
    g = pos[(pos.von <= t) & (pos.bis > t)]
    grund.append("Gegenposition offen (Netting)" if len(g) and (g.dd != r.dd).any() else "sonstiges")
nb["grund"] = grund
print("\nNur im Backtest - Gruende:"); print(nb.groupby(["grund", "k"]).bt.agg(["count", "sum"]).round(0).to_string())
print(nb[nb.grund == "sonstiges"][["dt", "k", "dd", "min_bt", "bt"]].to_string(index=False))
