# Runde 192b: Gegenpruefung der r192-Varianten auf 1m-Kerzen MNQ 2021-09..2025 (ungesehen): Original ChatGPT, die 5 stabilsten Tick-Varianten
# und die Nachbarn der besten (Robustheit). Enges Trailing (1,5/1) ist auf Kerzen NICHT pruefbar (Kerzen-Artefakt) -> nur Varianten ohne/mit weitem Trailing.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, r192
R = pd.read_pickle("nacht/r192.pkl"); R["min"] = R[["pf_A", "pf_B"]].min(axis=1); e = R[~R.zufall & (R.trail != "1.5/1.0")]
wahl = e.sort_values("min", ascending=False).head(12)
d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-09-27").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
ex = (d.t.to_numpy(np.int64), d.o.to_numpy(float), d.h.to_numpy(float), d.l.to_numpy(float), d.c.to_numpy(float))
M = r192.minuten(*ex); M["tt"] = r192.TT.reindex(M.t.to_numpy() + 60).fillna(0).to_numpy()
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
rows = []
for _, w in wahl.iterrows():
    box = (570, 585) if w.box == "9:30" else (555, 570); trs, tro = map(float, w.trail.split("/"))
    cfg = (box, int(w.tf), int(w.maxT), w.stop, w.ziel, (trs, tro), bool(w.staerke)); T = r192.lauf(ex, M, cfg); y = T.dt.str[:4]
    rows.append(dict(box=w.box, tf=w.tf, maxT=w.maxT, stop=w.stop, ziel=w.ziel, trail=w.trail, staerke=w.staerke, ticks_pf_A=round(w.pf_A, 2), ticks_pf_B=round(w.pf_B, 2),
                     kerzen_n=len(T), kerzen_pf_21_25=round(pf(T.usd.to_numpy()), 2), je_Jahr=" ".join(f"{a}:{pf(T[y == a].usd.to_numpy()):.2f}" for a in sorted(y.unique())), summe=round(T.usd.sum())))
pd.set_option("display.width", 260); print(pd.DataFrame(rows).to_string(index=False))
