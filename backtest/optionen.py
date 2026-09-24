# Synthetischer Options-Backtest auf Gold (wie im Ravish-Video): Preise per Black-76 mit GVZ (implizite Vola, CBOE)
# als Vola fuer ALLE Strikes (kein Skew!), Gold = MGC-Tagesschluss (Rollsprünge bereinigt). 1 Kontrakt = 10 oz.
# Kosten: 0,30 $/oz je Bein und Transaktion (Geld-Brief-Spanne + Gebuehr, grob).
import numpy as np, pandas as pd, itertools
from scipy.stats import norm
import markt
d = markt.lade("MGC")
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["datum"] = ny.dt.tz_localize(None).dt.normalize()
x = d[d.nymin <= 16 * 60].groupby("datum").agg(c=("c", "last"), sym=("sym", "last"))
ret = np.where(x.sym == x.sym.shift(), x.c / x.c.shift() - 1, 0.0); ret[0] = 0
S = pd.Series(1000 * np.cumprod(1 + ret) * 0 + x.c.iloc[0] * np.cumprod(1 + ret), index=x.index)   # rollbereinigt
g = pd.read_csv("../GVZ_History.csv"); g["DATE"] = pd.to_datetime(g.DATE); g = g.set_index("DATE").GVZ / 100
V = g.reindex(S.index).ffill()
S, V = S[V.notna()], V[V.notna()]
tage = S.index; KOST = 0.30; OZ = 10

def b76(s, k, sig, T, call):
    if T <= 1e-6: return max(s - k, 0) if call else max(k - s, 0)
    v = sig * np.sqrt(T); d1 = (np.log(s / k) + 0.5 * v * v) / v; d2 = d1 - v
    return s * norm.cdf(d1) - k * norm.cdf(d2) if call else k * norm.cdf(-d2) - s * norm.cdf(-d1)
def strike(s, sig, T, delta, call):
    v = sig * np.sqrt(T); d1 = norm.ppf(delta) if call else -norm.ppf(delta)
    return round(s * np.exp(-(d1 * v - 0.5 * v * v)) / 5) * 5

def lauf(dte, kurz, flug, tp, stopx, abstand_tage):
    """kurz: Delta der verkauften Optionen (0 = am Geld, Iron Fly), flug: Delta der gekauften Fluegel (0 = keine = Strangle)"""
    offen = []; pnl_tag = pd.Series(0.0, index=tage); trades = []
    naechst = tage[0]
    for i, t in enumerate(tage):
        s, sig = S.iloc[i], V.iloc[i]
        # bestehende Positionen bewerten
        for p in list(offen):
            T = max((p["exp"] - t).days, 0) / 365
            wert = sum(q * b76(s, k, sig, T, c) for (q, k, c) in p["beine"])      # q=-1 verkauft, +1 gekauft
            gv = p["kredit"] + wert                                            # Gewinn je oz (vor Schlusskosten)
            pnl_tag.iloc[i] += (gv - p["letzt"]) * OZ; p["letzt"] = gv
            raus = T <= 0 or (tp and gv >= tp * p["kredit"]) or (stopx and -gv >= stopx * p["kredit"])
            if raus:
                kost = 0 if T <= 0 else KOST * len(p["beine"])
                pnl_tag.iloc[i] -= kost * OZ
                trades.append(dict(t=t, gewinn=(gv - kost) * OZ, risiko=p["risiko"] * OZ)); offen.remove(p)
        # neue Position
        if t >= naechst and i < len(tage) - dte:
            T = dte / 365; beine = []
            if kurz == 0:
                k = round(s / 5) * 5; beine += [(-1, k, True), (-1, k, False)]
            else:
                beine += [(-1, strike(s, sig, T, kurz, True), True), (-1, strike(s, sig, T, kurz, False), False)]
            if flug:
                beine += [(1, strike(s, sig, T, flug, True), True), (1, strike(s, sig, T, flug, False), False)]
            kredit = -sum(q * b76(s, k, sig, T, c) for (q, k, c) in beine) - KOST * len(beine)
            if flug:
                breite = max(abs(beine[2][1] - beine[0][1]), abs(beine[3][1] - beine[1][1])); risiko = breite - kredit
            else:
                risiko = (stopx or 3) * kredit
            offen.append(dict(beine=beine, kredit=kredit, letzt=0.0, exp=t + pd.Timedelta(days=dte), risiko=risiko))
            pnl_tag.iloc[i] -= 0  # Kosten schon im Kredit
            naechst = t + pd.Timedelta(days=abstand_tage)
    tr = pd.DataFrame(trades)
    return tr, pnl_tag

rows = []
for name, dte, kurz, flug, tp, stopx, ab in [
    ("Strangle 30T 20D, TP50%, Stop 2x", 30, 0.20, 0, 0.5, 2, 7),
    ("Strangle 30T 20D, bis Verfall", 30, 0.20, 0, 0, 0, 7),
    ("Iron Condor 30T 20D/5D, TP50%", 30, 0.20, 0.05, 0.5, 0, 7),
    ("Iron Condor 30T 20D/10D, TP50%", 30, 0.20, 0.10, 0.5, 0, 7),
    ("Iron Condor 30T 20D/10D, bis Verfall", 30, 0.20, 0.10, 0, 0, 7),
    ("Iron Condor 7T 20D/10D, bis Verfall", 7, 0.20, 0.10, 0, 0, 7),
    ("Iron Condor 7T 15D/5D, bis Verfall", 7, 0.15, 0.05, 0, 0, 7),
    ("Iron Fly 7T am Geld/15D, TP25%", 7, 0, 0.15, 0.25, 0, 7),
    ("Iron Fly 30T am Geld/15D, TP25%", 30, 0, 0.15, 0.25, 0, 7)]:
    tr, pt = lauf(dte, kurz, flug, tp, stopx, ab)
    g_ = tr.gewinn; eq = pt.cumsum(); dd = (eq.cummax() - eq).max(); y = tr.t.dt.year
    rows.append(dict(strategie=name, n=len(tr), wr=np.mean(g_ > 0), pf=g_[g_ > 0].sum() / -g_[g_ < 0].sum(), usd_mon=g_.sum() / 60,
                     avgGewinn=g_[g_ > 0].mean(), avgVerlust=g_[g_ < 0].mean(), groessterVerlust=g_.min(), maxDD=dd,
                     **{str(j): g_[y == j].sum() for j in range(2021, 2027)}))
e = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print("Gold Tage:", S.index[0].date(), "-", S.index[-1].date(), "| GVZ Mittel", round(V.mean(), 3),
      "| echte 30T-Vola Mittel", round(pd.Series(np.log(S).diff()).rolling(21).std().mean() * np.sqrt(252), 3))
print(e.round(2).to_string(index=False))
e.to_pickle("optionen.pkl")
