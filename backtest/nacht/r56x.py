# Variante mit einstellbarem Zeitraum: START (Trades davor verworfen), GRENZE (Auswahl davor, Pruefung danach), TAG (Dateiname).
# Runde 56: IFVG 3 Kerzen + CISD - Einstellungen optimieren (Zeitrahmen, Inversion nach K Kerzen, CISD-Art, ATR-Filter,
# Ziel, Zeitfenster, Richtung). Auswahl nur auf 09/2021-12/2024, Pruefung auf 2025-09/2026 (ungesehen).
import sys, itertools, numpy as np, pandas as pd; sys.path.insert(0, ".")
import markt, scalp, lib
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")])
import os; START = pd.Timestamp(os.environ.get("START", "2000-01-01"), tz="UTC").timestamp(); GRENZE = pd.Timestamp(os.environ.get("GRENZE", "2025-01-01"), tz="UTC").timestamp(); TAG = os.environ.get("TAG", ""); MONATE = (pd.Timestamp("2026-09-25", tz="UTC").timestamp() - max(START, pd.Timestamp("2021-09-24", tz="UTC").timestamp())) / (86400 * 30.44)
ZEIT = {"alle": (0, 1440), "NY 08-12": (480, 720), "NY 08-10": (480, 600), "NY 09:30-11:30": (570, 690),
        "NY 08-16": (480, 970), "London 03-08": (180, 480), "NY 10-12": (600, 720)}
rows = []
for m in sys.argv[1:] or ("MGC",):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True)
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    for tfm in (1, 3, 5, 15):
        if tfm == 1: k = d
        else:
            k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
            k["nymin"] = pd.to_datetime(k.t, unit="s", utc=True).dt.tz_convert("America/New_York").pipe(lambda x: x.dt.hour * 60 + x.dt.minute).to_numpy()
        o, h, l, c = (k[x].to_numpy() for x in "ohlc"); nym = k.nymin.to_numpy(); tclose = k.t.to_numpy(np.int64) + 60 * tfm
        pc = np.r_[c[0], c[:-1]]; trr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
        atrv = np.r_[np.nan, pd.Series(trr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()[:-1]]   # ATR(14) der Kerzen davor
        for K, ch in itertools.product((1, 2, 3), (False, True)):
            s = np.array(signale(o, h, l, c, K, ch))
            if len(s) == 0: continue
            j = s[:, 0].astype(np.int64); dr = s[:, 1].astype(np.int64); st = np.abs(c[j] - s[:, 2]) + tick
            spanne = (h - l)[j] / atrv[j]; koerper = np.abs(c - o)[j] / atrv[j]
            for (zn, (z0, z1)), (am, art), rich, crv in itertools.product(ZEIT.items(), ((0, "-"), (1.0, "Spanne"), (1.5, "Spanne"), (2.0, "Spanne"), (1.0, "Koerper"), (1.5, "Koerper")),
                                                                         ("beide", "long", "short"), (0.3, 0.5, 0.57, 0.75, 1.0, 1.5, 2.0)):
                mk = (st >= 4 * tick) & (nym[j] >= z0) & (nym[j] < z1)
                if am > 0: mk &= (spanne if art == "Spanne" else koerper) >= am
                if rich != "beide": mk &= dr == (1 if rich == "long" else -1)
                if mk.sum() < 30: continue
                a = pd.DataFrame({"t": tclose[j][mk], "dir": dr[mk], "typ": 0, "px": 0.0, "stop": st[mk], "ziel": crv * st[mk], "bis": 0})
                tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
                if len(tr) < 30: continue
                tr = tr[tr.t_aus >= START]
                if len(tr) < 30: continue
                R = tr.R.to_numpy(); tt = tr.t_aus.to_numpy(); A = R[tt < GRENZE]; B = R[tt >= GRENZE]
                rows.append(dict(m=m, tf=tfm, K=K, cisd="HT" if ch else "Er", zeit=zn, atr=f"{am}{art[0]}" if am else "-", rich=rich, crv=crv,
                                 n=len(R), mon=len(R) / MONATE, wr=(R > 0).mean(), pf=scalp.pf(R), n_a=len(A), pf_a=scalp.pf(A), wr_a=(A > 0).mean() if len(A) else np.nan,
                                 n_b=len(B), pf_b=scalp.pf(B), wr_b=(B > 0).mean() if len(B) else np.nan, R_b=B.sum()))
        print(m, tfm, len(rows), flush=True)
e = pd.DataFrame(rows); e.to_pickle(f"nacht/r56_{'_'.join(sys.argv[1:]) or 'MGC'}{TAG}.pkl")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
f = e[(e.n_a >= 40) & (e.mon >= 4)].sort_values("pf_a", ascending=False)
print("\n=== Top 40 nach PF 2021-2024 (mind. 4 Trades/Monat) - rechts: ungesehen 2025/26")
print(f.head(40).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
