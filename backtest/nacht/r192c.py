# Runde 192c: Robustheit der besten ChatGPT-Verbesserung (Box 09:15, 5m, 1 Trade, Stop fest 20 Pkt, kein Ziel/Trailing, flat 16:00, ohne Filter):
# Nachbarn (Signal 1/3/5/15 Min, Stop 10/15/20/30/40 Pkt, Box 09:15/09:30, 1 oder 3 Trades) auf Ticks 2026 UND 1m-Kerzen 2021-2025.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, r192
z = np.load("nacht/r179_sek.npz"); exT = (z["t"].astype(np.int64), z["o"], z["h"], z["l"], z["c"]); MT = r192.minuten(*exT); MT["tt"] = 0.0
ROLL = {"2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-06-15", "2026-06-16", "2026-09-14", "2026-09-15", "2026-09-16"}; MT = MT[~MT.dt.isin(ROLL)]
d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-09-27").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
exK = (d.t.to_numpy(np.int64), d.o.to_numpy(float), d.h.to_numpy(float), d.l.to_numpy(float), d.c.to_numpy(float)); MK = r192.minuten(*exK); MK["tt"] = 0.0
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
src = open("nacht/r192.py").read()
rows = []
for box, tf, stp, maxT in itertools.product(((555, 570), (570, 585)), (1, 3, 5, 15), (10, 15, 20, 30, 40), (1, 3)):
    r192.lauf.__globals__["TICK"] = 0.25
    cfg = (box, tf, maxT, "20 Pkt", "keins", (0, 0), False)
    # Stop-Abstand variabel: kleine Anpassung ueber globale Ersetzung (Stop "20 Pkt" -> stp)
    code = src.split("def lauf")[1].split("if __name__")[0].replace('sl_abst = 20.0 if stopart == "20 Pkt"', f'sl_abst = {float(stp)} if stopart == "20 Pkt"')
    g = dict(r192.__dict__); exec("def lauf" + code, g); L = g["lauf"]
    T = L(exT, MT, cfg); K = L(exK, MK, cfg); yk = K.dt.str[:4]; a = T[T.dt < "2026-06-01"].usd.to_numpy(); b = T[T.dt >= "2026-06-01"].usd.to_numpy()
    rows.append(dict(box=f"{box[0] // 60}:{box[0] % 60:02d}", tf=tf, stop=stp, maxT=maxT, ticks_JanMai=round(pf(a), 2), ticks_JunSep=round(pf(b), 2), kerzen_21_25=round(pf(K.usd.to_numpy()), 2),
                     jahre_plus=int(sum(pf(K[yk == y].usd.to_numpy()) > 1 for y in yk.unique())), kerzen_summe=round(K.usd.sum()), ticks_summe=round(T.usd.sum())))
R = pd.DataFrame(rows); R.to_pickle("nacht/r192c.pkl"); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 100); print(R.to_string(index=False))
