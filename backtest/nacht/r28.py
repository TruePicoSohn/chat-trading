# Runde 27: Flossbach Teil 1 - Spanne der ersten 4h-Kerze, in der NY-Session Ausbruch -> Rueckkehr in die Spanne -> Gegenrichtung (5m)
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht"); import numpy as np, pandas as pd, itertools, markt, lib, scalp
from trend5 import trend_minute
GR = pd.Timestamp("2024-01-01").value // 10**9
rows = []
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m); d["t_close"] = d.t + 60
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    K5 = lib.kerzen(d, 5).rename(columns={"tc": "t_close"}); trm = trend_minute(m)
    dd_ = K5.c.diff(); up = dd_.clip(lower=0).ewm(alpha=1/14, adjust=False).mean(); dn = (-dd_).clip(lower=0).ewm(alpha=1/14, adjust=False).mean(); K5["rsi"] = 100 - 100 / (1 + up / dn)
    tg = d[d.nymin < 970].groupby("tag").agg(Hh=("h", "max"), Ll=("l", "min")); rng = tg.Hh - tg.Ll
    eng = ((rng == rng.rolling(7).min()) | ((tg.Hh < tg.Hh.shift()) & (tg.Ll > tg.Ll.shift()))).shift().fillna(False)
    for (s4, lab4), (von, bis), ziel, stopart in itertools.product(((18*60, "18-22 Uhr"), (0, "00-04 Uhr")), ((570, 720), (570, 960)),
                                                                     ("Gegenseite", "Mitte", "2R"), ("Docht", "Docht+Puffer")):
        if s4 == 18*60: box = d[(d.nymin >= 18*60) & (d.nymin < 22*60)]
        else: box = d[(d.nymin >= 0) & (d.nymin < 4*60)]
        R = box.groupby("tag").agg(RH=("h", "max"), RL=("l", "min"))
        x = K5[(K5.nymin >= von) & (K5.nymin < bis)].join(R, on="tag", how="inner").sort_values("t")
        out = []
        for tag, g in x.groupby("tag"):
            RH, RL = g.RH.iloc[0], g.RL.iloc[0]; hoch = tief = None
            for r in g.itertuples():
                if r.h > RH: hoch = max(hoch or r.h, r.h)
                if r.l < RL: tief = min(tief or r.l, r.l)
                if hoch is not None and r.c < RH and r.c > RL:       # oben ausgebrochen, zurueck in der Spanne -> Short
                    dr, ext = -1, hoch
                elif tief is not None and r.c > RL and r.c < RH:
                    dr, ext = 1, tief
                else: continue
                st = abs(r.c - ext) + (2 * tick if stopart == "Docht" else 0.1 * (RH - RL))
                zi = (r.c - RL if dr == -1 else RH - r.c) if ziel == "Gegenseite" else (abs(r.c - (RH + RL) / 2) if ziel == "Mitte" else 2 * st)
                if zi > 0: out.append((r.t_close, dr, st, zi, tag, r.rsi))
                break
        a = pd.DataFrame(out, columns=["t", "dir", "stop", "ziel", "tag", "rsi"]).assign(typ=0, px=0.0, bis=0)
        a = a[a.stop >= 3 * (2 * tick * pv + 1.24) / pv]
        tt = trm.reindex(a.t.to_numpy()).to_numpy(); e_ = a.tag.map(eng).fillna(False).to_numpy().astype(bool)
        rs = a.rsi.to_numpy(); dv = a.dir.to_numpy()
        lose = np.where(dv == 1, rs >= 37, rs <= 60.5); streng = np.where(dv == 1, (rs >= 50) & (rs <= 60.5), (rs >= 37) & (rs <= 50))
        for filt in ("alle", "RSI locker", "RSI streng", "RSI streng + ruhiger Vortag"):
            msk = np.ones(len(a), bool) if filt == "alle" else lose if filt == "RSI locker" else streng if filt == "RSI streng" else streng & e_
            tr = lib.backtest(SA, a[msk].drop(columns=["tag", "rsi"]), tick=tick, pv=pv, fee=1.24)
            if len(tr) < 30: continue
            y = tr.t_ein < GR
            rows.append(dict(markt=m, box=lab4, fenster=f"{von//60}:{von%60:02d}-{bis//60}", ziel=ziel, stop=stopart, filter=filt, n=len(tr), wr=(tr.R > 0).mean(),
                             pf=scalp.pf(tr.R), IS=scalp.pf(tr.R[y]), OOS=scalp.pf(tr.R[~y])))
    print(m, "fertig", flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r28.pkl"); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 60)
print("Varianten", len(e), "PF>1:", round((e.pf > 1).mean(), 2), "| Median-PF je Markt:", e.groupby("markt").pf.median().round(2).to_dict(), "| je Filter:", e.groupby("filter").pf.median().round(2).to_dict())
print(e[(e.IS > 1.1) & (e.OOS > 1.1)].sort_values("pf", ascending=False).head(15).round(2).to_string(index=False))
