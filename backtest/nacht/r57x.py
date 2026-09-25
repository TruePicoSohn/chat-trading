# Variante mit einstellbarem Zeitraum: START (Trades davor verworfen), GRENZE (Auswahl davor, Pruefung danach), TAG (Dateiname).
# Runde 57: IFVG 3 Kerzen + CISD mit eigenen Filtern (Trend EMA, 60m-Trend, VWAP, Tageseroeffnung, Liquiditaets-Sweep
# Asia/London/Vortag, Volumen, Delta, Stop-Groesse, Discount/Premium). Einzelfilter und Paare.
# Auswahl auf 09/2021-12/2024, Pruefung 2025-09/2026.
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, ".")
import markt, scalp, lib
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")])
import os; START = pd.Timestamp(os.environ.get("START", "2000-01-01"), tz="UTC").timestamp(); GRENZE = pd.Timestamp(os.environ.get("GRENZE", "2025-01-01"), tz="UTC").timestamp(); TAG = os.environ.get("TAG", ""); MONATE = (pd.Timestamp("2026-09-25", tz="UTC").timestamp() - max(START, pd.Timestamp("2021-09-24", tz="UTC").timestamp())) / (86400 * 30.44)
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
BASIS = {"MGC": [(1, 3, False, 480, 720), (3, 3, False, 480, 720), (5, 3, False, 480, 720), (3, 2, False, 480, 970)],
         "MNQ": [(1, 3, False, 480, 720), (3, 3, True, 480, 720), (3, 2, False, 480, 720), (5, 3, False, 480, 720)]}
rows = []
for m in sys.argv[1:] or ("MGC", "MNQ"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True)
    print(m, "Anteil Minuten mit Delta-Daten", round(((d.buy + d.sell) > 0).mean(), 2), flush=True)
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    # Tagesniveaus je Handelstag (tag): Asia 18-02, London 02-08, Vortag Hoch/Tief, Tageseroeffnung
    nm1 = d.nymin.to_numpy(); asia = (nm1 >= 1080) | (nm1 < 120); lon = (nm1 >= 120) & (nm1 < 480)
    g = d.assign(ah=np.where(asia, d.h, np.nan), al=np.where(asia, d.l, np.nan), lh=np.where(lon, d.h, np.nan), ll=np.where(lon, d.l, np.nan)).groupby("tag")
    TG = pd.DataFrame({"ah": g.ah.max(), "al": g.al.min(), "lh": g.lh.max(), "ll": g.ll.min(), "hi": g.h.max(), "lo": g.l.min(), "op": g.o.first()})
    TG["vh"] = TG.hi.shift(1); TG["vl"] = TG.lo.shift(1)
    for tfm, K, ch, z0, z1 in BASIS[m]:
        if tfm == 1: k = d.copy()
        else:
            k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"),
                                                 buy=("buy", "sum"), sell=("sell", "sum"), tag=("tag", "first"), nymin=("nymin", "first")).reset_index(drop=True)
        o, h, l, c, v = (k[x].to_numpy(float) for x in "ohlcv"); nym = k.nymin.to_numpy(); tclose = k.t.to_numpy(np.int64) + 60 * tfm; tag = k.tag.to_numpy()
        pc = np.r_[c[0], c[:-1]]; trr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
        atrv = np.r_[np.nan, pd.Series(trr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()[:-1]]
        e50 = ema(c, 50); e200 = ema(c, 200)
        # 60m-Trend: letzter abgeschlossener 60m-Schluss vs. EMA20 (60m)
        h60 = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); h60["e"] = ema(h60.c.to_numpy(), 20); h60["tz"] = h60.t + 3600
        ix = np.searchsorted(h60.tz.to_numpy(), tclose, side="right") - 1
        t60 = np.where(ix >= 0, np.sign(h60.c.to_numpy()[ix] - h60.e.to_numpy()[ix]), 0)
        # Session-VWAP und laufendes Tages-Hoch/Tief
        tp = (h + l + c) / 3; kk = pd.DataFrame({"tag": tag, "pv": tp * v, "v": v, "h": h, "l": l})
        vwap = (kk.groupby("tag").pv.cumsum() / kk.groupby("tag").v.cumsum().replace(0, np.nan)).to_numpy()
        dhi = kk.groupby("tag").h.cummax().to_numpy(); dlo = kk.groupby("tag").l.cummin().to_numpy()
        tg = TG.reindex(tag); vavg = pd.Series(v).rolling(20).mean().shift(1).to_numpy()
        delta = (k.buy - k.sell).to_numpy(float)
        for ch2 in ([ch] if True else []):
            s = np.array(signale(o, h, l, c, K, ch2)); j = s[:, 0].astype(np.int64); dr = s[:, 1].astype(np.int64); ext = s[:, 2]
            st = np.abs(c[j] - ext) + tick
            basis = (st >= 4 * tick) & (nym[j] >= z0) & (nym[j] < z1)
            mitte = (dhi[j] + dlo[j]) / 2
            F = {"-": np.ones(len(j), bool),
                 "EMA50": np.sign(c[j] - e50[j]) == dr, "EMA200": np.sign(c[j] - e200[j]) == dr, "60m-Trend": t60[j] == dr,
                 "VWAP": np.sign(c[j] - vwap[j]) == dr, "Tagesopen": np.sign(c[j] - tg.op.to_numpy()[j]) == dr,
                 "Sweep Asia/London": np.where(dr == 1, ext < np.fmin(tg.al.to_numpy()[j], tg.ll.to_numpy()[j]), ext > np.fmax(tg.ah.to_numpy()[j], tg.lh.to_numpy()[j])),
                 "Sweep Vortag": np.where(dr == 1, dlo[j] < tg.vl.to_numpy()[j], dhi[j] > tg.vh.to_numpy()[j]),
                 "Discount/Premium": np.where(dr == 1, c[j] < mitte, c[j] > mitte),
                 "Volumen>=1,5x": v[j] >= 1.5 * vavg[j], "Delta mit": np.sign(delta[j]) == dr,
                 "Stop<=1,5ATR": st <= 1.5 * atrv[j], "Stop<=3ATR": st <= 3 * atrv[j], "Groesse>=1ATR": (h - l)[j] >= atrv[j],
                 "gegen EMA200": np.sign(c[j] - e200[j]) == -dr, "gegen 60m": t60[j] == -dr}
            namen = list(F); kombis = [(a,) for a in namen] + [(a, b) for a, b in itertools.combinations(namen[1:], 2)]
            for fk in kombis:
                mk = basis.copy()
                for f in fk: mk &= F[f]
                if mk.sum() < 60: continue
                for crv in (0.5, 0.75, 1.0, 1.5, 2.0):
                    a = pd.DataFrame({"t": tclose[j][mk], "dir": dr[mk], "typ": 0, "px": 0.0, "stop": st[mk], "ziel": crv * st[mk], "bis": 0})
                    tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
                    if len(tr) < 60: continue
                    tr = tr[tr.t_aus >= START]
                    if len(tr) < 30: continue
                    R = tr.R.to_numpy(); tt = tr.t_aus.to_numpy(); A = R[tt < GRENZE]; B = R[tt >= GRENZE]
                    rows.append(dict(m=m, tf=tfm, K=K, cisd="HT" if ch else "Er", zeit=f"{z0//60:02d}-{z1//60:02d}", filter=" + ".join(fk), crv=crv,
                                     n=len(R), mon=len(R) / MONATE, wr=(R > 0).mean(), pf=scalp.pf(R), pf_a=scalp.pf(A), n_b=len(B), pf_b=scalp.pf(B), wr_b=(B > 0).mean()))
        print(m, tfm, K, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle(f"nacht/r57{TAG}.pkl")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
for m in e.m.unique():
    x = e[(e.m == m) & (e.mon >= 5)]
    print(f"\n=== {m}: Top 25 nach PF 2021-24 (>= 5 Trades/Monat), rechts ungesehen 2025/26")
    print(x.sort_values("pf_a", ascending=False).head(25).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"--- {m}: in beiden Zeitraeumen PF >= 1,15 (>= 5 Trades/Monat)")
    print(x[(x.pf_a >= 1.15) & (x.pf_b >= 1.15)].sort_values("pf", ascending=False).head(25).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
