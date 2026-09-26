# Runde 107: Regime-Filter fuer die Grundpaket-Bots, vorab festgelegt (keine Suche), nur Vortagesdaten:
#  R1 Tageskurs ueber/unter SMA200 in Handelsrichtung | R2 ATR20 > ATR100 (Volatilitaet steigt) | R3 Tages-ADX14 > 25 | R4 |Rendite 60 Tage| > 5 %
# Test auf 2021-26 (Futures) UND 2016-21 (HistData, ungesehen), Bots wie r105 (13 nachbildbare Grundpaket-Bots).
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, neu87
src = open("nacht/r105.py").read(); exec(src[:src.index("for suf, name, grenzen in")])
def regime(m):
    d = markt.lade(m); g = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last")).sort_index()
    h, l, c = g.H.to_numpy(), g.L.to_numpy(), g.C.to_numpy(); pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr20 = pd.Series(tr).rolling(20).mean(); atr100 = pd.Series(tr).rolling(100).mean(); sma200 = pd.Series(c).rolling(200).mean()
    f = pd.DataFrame({"sma_seite": np.sign(c - sma200.to_numpy()), "vola_steigt": (atr20 > atr100).astype(float).to_numpy(), "adx": neu87._adx(h, l, c, 14), "r60": pd.Series(c).pct_change(60).to_numpy()}, index=g.index)
    return f.shift(1)                                                  # nur Vortage
for suf, name in (("", "2021-26 Futures"), ("D", "2016-21 HistData (ungesehen)")):
    T = paket(suf); rows = []
    for m0 in ("MGC", "MNQ", "ES", "MCL"):
        x = T[T.m == m0].copy(); F = regime(m0 + suf)
        d = markt.lade(m0 + suf); tg = pd.Series(d.tag.to_numpy(), index=d.t.to_numpy())
        x["tag"] = tg.reindex(x.t_ein.to_numpy(), method="ffill").to_numpy(); x = x.join(F, on="tag")
        rows.append(x)
    X = pd.concat(rows)
    print(f"\n== {name}: Trades {len(X)}")
    FIL = {"ohne": np.ones(len(X), bool), "R1 SMA200-Seite": (X.sma_seite.to_numpy() == X.dr.to_numpy()), "R2 Vola steigt": X.vola_steigt.to_numpy() > 0, "R3 ADX > 25": X.adx.to_numpy() > 25, "R4 |60-Tage| > 5 %": np.abs(X.r60.to_numpy()) > 0.05}
    for fn, fm in FIL.items():
        for m0 in ("MGC", "MNQ", "ES", "MCL", "alle"):
            sel = fm & ((X.m == m0).to_numpy() if m0 != "alle" else True)
            R = X.R.to_numpy()[sel]
            print(f"   {fn:18s} {m0:4s}: n {len(R):4d} | PF {scalp.pf(R):.2f} | Summe R {R.sum():+7.1f}", flush=True)
