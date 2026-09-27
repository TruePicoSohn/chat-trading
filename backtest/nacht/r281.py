# Runde 281: TradingView-Standard "MovingAvg2Line Cross" (SMA 5/10 Kreuz, immer im Markt, Umkehr) - ehrlicher Test.
# Zeitebenen 1/5/15/60m/1D, MNQ + MGC, 1 Mikro, Kosten 2,48 $ je Runde + 1 Tick je Seite. Einstieg naechste Kerze Eroeffnung (Pine-Standard).
# Kontrollen: gegen (Richtung umgedreht) und andere Laengen. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
PV = {"MNQ": (2.0, 0.25), "MGC": (10.0, 0.1)}
rows = []
for m, (pv, tick) in PV.items():
    d = markt.lade(m).reset_index(drop=True); d["ts"] = pd.to_datetime(d.t, unit="s", utc=True)
    for tf in ("1min", "5min", "15min", "60min", "1D"):
        b = d.set_index("ts").resample(tf, label="left", closed="left").agg(o=("o", "first"), c=("c", "last")).dropna()
        for f, s in ((5, 10), (10, 20), (20, 50), (50, 200)):
            mf, ms = b.c.rolling(f).mean(), b.c.rolling(s).mean()
            x = np.sign(mf - ms); kreuz = (x != x.shift(1)) & x.shift(1).notna() & (x != 0)
            sig = x.where(kreuz).ffill().shift(1)                     # Position ab naechster Kerze
            for mod, fl in (("mit", 1), ("gegen", -1)):
                p = (sig * fl).fillna(0)
                ret = p * (b.c - b.c.shift(1)).where(p.shift(1) == p, b.c - b.o) * pv
                wechsel = (p != p.shift(1)) & (p != 0)
                kost = wechsel * (np.where(p.shift(1).fillna(0) != 0, 2, 1) * (2.48 / 2 + tick * pv))
                net = (ret.fillna(0) - kost); j = net.index.year
                out = dict(Markt=m, TF=tf, MA=f"{f}/{s}", Modus=mod, Wechsel=int(wechsel.sum()))
                for lab, msk in (("L", j <= 2023), ("P", (j >= 2024) & (j <= 2025)), ("T", j == 2026)):
                    out[f"${lab}"] = round(net[msk].sum()); out[f"brutto{lab}"] = round(ret[msk].sum())
                g = net.groupby(net.index.date).sum() if tf != "1D" else net
                eq = g.cumsum(); out["maxDD"] = round((eq - eq.cummax()).min()); rows.append(out)
R = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
R.to_csv("nacht/r281_ma_kreuz.csv", index=False)
print(R.to_string(index=False))
