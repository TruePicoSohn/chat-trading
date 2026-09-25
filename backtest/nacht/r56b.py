# Runde 56b: beste robuste IFVG-Einstellungen aus r56 in der Prop-Simulation (Lucid/MFFU, Startpunkte ueber 5 Jahre)
import sys, numpy as np, pandas as pd; sys.path.insert(0, ".")
import markt, scalp, lib
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")])
p = open("prop.py").read(); exec(p[p.index("def sim("):p.index('if __name__')])
def trades(m, tfm, K, ch, z0, z1, am, art, rich, crv):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True)
    SA = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
    k["nymin"] = pd.to_datetime(k.t, unit="s", utc=True).dt.tz_convert("America/New_York").pipe(lambda x: x.dt.hour * 60 + x.dt.minute).to_numpy()
    o, h, l, c = (k[x].to_numpy() for x in "ohlc"); nym = k.nymin.to_numpy(); tclose = k.t.to_numpy(np.int64) + 60 * tfm
    pc = np.r_[c[0], c[:-1]]; trr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atrv = np.r_[np.nan, pd.Series(trr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()[:-1]]
    s = np.array(signale(o, h, l, c, K, ch)); j = s[:, 0].astype(np.int64); dr = s[:, 1].astype(np.int64); st = np.abs(c[j] - s[:, 2]) + tick
    mk = (st >= 4 * tick) & (nym[j] >= z0) & (nym[j] < z1)
    if am: mk &= (((h - l) if art == "S" else np.abs(c - o))[j] / atrv[j]) >= am
    if rich: mk &= dr == rich
    a = pd.DataFrame({"t": tclose[j][mk], "dir": dr[mk], "typ": 0, "px": 0.0, "stop": st[mk], "ziel": crv * st[mk], "bis": 0})
    tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24)
    tr["datum"] = pd.to_datetime(tr.t_aus, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    return tr
KAND = {"MNQ 3m K3 Hoch/Tief 09:30-11:30 long 0,5R": ("MNQ", 3, 3, True, 570, 690, 0, "", 1, 0.5),
        "MNQ 3m K2 Eroeff. 08-12 Koerper>=1ATR long 0,5R": ("MNQ", 3, 2, False, 480, 720, 1.0, "K", 1, 0.5),
        "MNQ 3m K1 Eroeff. 08-16 Koerper>=1ATR long 0,5R": ("MNQ", 3, 1, False, 480, 970, 1.0, "K", 1, 0.5),
        "Gold 15m K1 Eroeff. alle Zeiten Spanne>=1ATR short 0,5R": ("MGC", 15, 1, False, 0, 1440, 1.0, "S", -1, 0.5),
        "Gold 1m K3 08-12 beide 0,57R (deine)": ("MGC", 1, 3, False, 480, 720, 0, "", 0, 0.57)}
rows = []
for nm, a in KAND.items():
    tr = trades(*a); R = tr.R.to_numpy(); y = pd.to_datetime(tr.t_aus, unit="s").dt.year
    print(nm, "| Trades", len(R), "| WR", round((R > 0).mean(), 2), "| PF", round(scalp.pf(R), 2), "| PF je Jahr", {int(k): round(scalp.pf(g.R.to_numpy()), 2) for k, g in tr.groupby(y)}, flush=True)
    for risk in (150, 250, 400):
        for firma in ("Lucid", "MFFU"):
            r = sim(tr[["datum", "R"]], risk, firma, eval_max=250)
            rows.append(dict(strategie=nm[:45], risiko=risk, firma=firma, bestanden=r["bestanden"], geplatzt=r["geplatzt"], zeit=r["zeit"],
                             tage_bis_best=r["tage_bis_bestanden"], mit_payout=r["mit_auszahlung"], usd_je_konto=r["ausgezahlt_je_konto"], tage_1_payout=r["tage_bis_1_auszahlung"]))
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
