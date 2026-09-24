# Runde 2: klassische Ausbrueche (Crabel NR7/Inside-Day, Williams Vola-Ausbruch, Asien-Spanne) auf 4 Maerkten, 1m-Ausfuehrung
import sys; sys.path.insert(0, "."); import numpy as np, pandas as pd, itertools, markt, lib, scalp
GR = pd.Timestamp("2024-01-01").value // 10**9
def auftr(t, dr, st, zi): return pd.DataFrame({"t": np.asarray(t, np.int64), "dir": np.asarray(dr, int), "typ": 0, "px": 0.0, "stop": st, "ziel": zi, "bis": 0})
def erster_bruch(d, tags_lv, von, bis):
    """tags_lv: DataFrame index tag, Spalten H, L. Erster 1m-Schluss ueber H / unter L im Fenster -> (t_close, dir, c, tag)"""
    x = d[(d.nymin >= von) & (d.nymin < bis)].join(tags_lv, on="tag", how="inner")
    x = x[(x.c > x.H) | (x.c < x.L)].groupby("tag").head(1)
    return x.assign(dir=np.where(x.c > x.H, 1, -1))
rows = []
trend = None
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m); d["t_close"] = d.t + 60
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    if m == "MGC":
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            exec(open("korb.py").read().split("def lauf")[0])
        i60 = mk.idx[60]; t5 = np.where(i60 >= 0, S.sum(0)[np.clip(i60, 0, None)], 0.0)
        trend = pd.Series(t5, index=d.t_close.to_numpy())
    tg = d[d.nymin < 16*60+10].groupby("tag").agg(H=("h", "max"), L=("l", "min"), sym=("sym", "nunique"))
    rng = tg.H - tg.L
    vor = pd.DataFrame({"H": tg.H.shift(), "L": tg.L.shift(), "R": rng.shift(), "nr7": (rng == rng.rolling(7).min()).shift(),
                        "nr4": (rng == rng.rolling(4).min()).shift(), "inside": ((tg.H < tg.H.shift()) & (tg.L > tg.L.shift())).shift()}).dropna()
    o18 = d[d.nymin == 18*60].groupby("tag").o.first()
    asia = d[(d.nymin >= 18*60) | (d.nymin < 2*60)].groupby("tag").agg(H=("h", "max"), L=("l", "min"))
    def lauf(name, x, st, zi_mult):
        a = auftr(x.t_close, x.dir, st, zi_mult * st if zi_mult else np.zeros(len(x)))
        a = a[a.stop >= 3 * (2 * tick * pv + 1.24) / pv]
        for tf in ([0, 3] if m == "MGC" else [0]):
            aa = a
            if tf: tt = trend.reindex(aa.t.to_numpy()).to_numpy(); aa = aa[aa.dir.to_numpy() * tt >= tf]
            tr = lib.backtest(SA, aa, tick=tick, pv=pv, fee=1.24)
            if len(tr) < 40: continue
            y = tr.t_ein < GR
            rows.append(dict(markt=m, test=name + (f" Trend>={tf}" if tf else ""), n=len(tr), wr=(tr.R > 0).mean(), pf=scalp.pf(tr.R),
                             IS=scalp.pf(tr.R[y]), OOS=scalp.pf(tr.R[~y]), sumR=tr.R.sum()))
    # Crabel: Ausbruch aus Vortagesspanne an NR7/NR4/Inside/alle, Einstieg 03:00-12:00 NY, Stop andere Seite (max 1 Vortagesspanne)
    for filt in ("alle", "nr7", "nr4", "inside"):
        lv = vor if filt == "alle" else vor[vor[filt].astype(bool)]
        x = erster_bruch(d, lv[["H", "L"]], 3*60, 12*60)
        st = np.where(x.dir == 1, x.c - x.L, x.H - x.c) + 2 * tick
        for zm in (0, 1, 2):
            lauf(f"Crabel {filt} Ziel {'Tagesschluss' if zm == 0 else str(zm)+'R'}", x, st, zm)
    # Williams: Eroeffnung 18:00 +- k x Vortagesspanne, Stop Eroeffnung, halten bis 16:10
    for k in (0.3, 0.5, 0.7):
        lv = pd.DataFrame({"H": o18 + k * vor.R, "L": o18 - k * vor.R}).dropna()
        x = erster_bruch(d, lv, 0, 12*60).join(o18.rename("o18"), on="tag")
        st = (x.c - x.o18).abs() + 2 * tick
        lauf(f"Williams k{k} bis Tagesschluss", x, st, 0)
    # Asien-Spanne 18:00-02:00 -> Ausbruch 02:00-08:00
    x = erster_bruch(d, asia, 2*60, 8*60)
    st = np.where(x.dir == 1, x.c - x.L, x.H - x.c) + 2 * tick
    for zm in (0, 1, 2): lauf(f"Asien-Ausbruch Ziel {'Tagesschluss' if zm == 0 else str(zm)+'R'}", x, st, zm)
    print(m, "fertig", flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r2.pkl")
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 300)
print("Varianten", len(e), "PF>1:", round((e.pf > 1).mean(), 2))
print(e.sort_values("IS", ascending=False).round(2).to_string(index=False))
