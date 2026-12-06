# r837: Gold mit >= 0,7 Trades/Tag - Asien-Drift und NY-Vormittag mit echtem Spread. Vorab r837_vorab.json (Commit e7fb34e).
# Daten: XAUUSD-1-Min (r837a, Mitte, korrigierte UTC) -> NY-Zeit. Ergebnis in $/oz je Trade. Aufruf: cd backtest/nacht && python3 r837_gold_haeufig.py
import glob, numpy as np, pandas as pd
from math import erf, sqrt
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/histdata/XAUUSD_1m/*.parquet"))])
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
O = pd.Series(K.o.to_numpy(), index=ny); C = pd.Series(K.c.to_numpy(), index=ny)
def kurs(ts, tol=5):
    i = O.index.searchsorted(ts); return O.iloc[i] if i < len(O) and (O.index[i] - ts) <= pd.Timedelta(minutes=tol) else np.nan
def schluss17(d):                                                              # letzter Kurs vor der 17:00-Pause (bis 60 Min vorher)
    i = C.index.searchsorted(d + pd.Timedelta(hours=17)) - 1
    return C.iloc[i] if i >= 0 and (d + pd.Timedelta(hours=17) - C.index[i]) <= pd.Timedelta(minutes=60) else np.nan
tage = pd.bdate_range("2009-03-02", "2026-11-13")
Z = []
for D in tage:
    E = D - pd.Timedelta(days=3 if D.weekday() == 0 else 1)                       # Abend davor (So fuer Mo)
    V = D - pd.Timedelta(days=3 if D.weekday() == 0 else 1)                       # letzter Werktag vor D (Fr fuer Mo)
    Z.append(dict(D=D, a_ein=kurs(E + pd.Timedelta(hours=18, minutes=5)) if D.weekday() != 0 else kurs(D - pd.Timedelta(days=1) + pd.Timedelta(hours=18, minutes=5)),
                  a_aus=kurs(D + pd.Timedelta(hours=2)), s17=schluss17(V), v0820=kurs(V + pd.Timedelta(hours=8, minutes=20)),
                  n_ein=kurs(D + pd.Timedelta(hours=8, minutes=20)), n_aus=kurs(D + pd.Timedelta(hours=12))))
Z = pd.DataFrame(Z).set_index("D"); Z["sma20"] = Z.s17.rolling(20, min_periods=20).mean().shift(0)
asien = Z.a_aus - Z.a_ein; nyv = -(Z.n_aus - Z.n_ein)
R = {"H1": asien, "H2a": asien.where(Z.s17 > Z.sma20), "H2b": asien.where(Z.s17 < Z.v0820), "H3": nyv}
H4 = pd.concat([asien, nyv]).sort_index(); R["H4"] = H4
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
BL = [(2009, 2012), (2013, 2016), (2017, 2020), (2021, 2023), (2024, 2026)]
rng = np.random.default_rng(837); ERG = {}
q(f"r837 - Gold Asien-Drift / NY-Vormittag, {len(tage)} Werktage 2009-03..2026-11, Ergebnis $/oz netto (Kosten 0,30 je Runde)")
for nm, g in R.items():
    g = g.dropna(); x = g - 0.30; j = g.index.year; L, P = j <= 2017, j >= 2018
    hf = len(g) / len(tage); bl = [pf(x[(j >= a) & (j <= b)]) for a, b in BL]
    gp = g[P].to_numpy(); s = rng.choice([-1.0, 1.0], size=(2000, len(gp))); p = ((s * gp - 0.30).sum(1) >= x[P].sum()).mean()
    ERG[nm] = dict(hf=hf, pfL=pf(x[L]), pfP=pf(x[P]), bl=sum(b > 1.0 for b in bl), p=p)
    q(f"  {nm:4s} Trades/Tag {hf:.2f} | PF netto Lernen {pf(x[L]):.2f} Pruefen {pf(x[P]):.2f} | Bloecke {' '.join(f'{b:.2f}' for b in bl)} | "
      f"Kosten 0,20: {pf((g - 0.2)[P]):.2f} 0,40: {pf((g - 0.4)[P]):.2f} | Mittel {x.mean():+.2f} $/oz | Summe {x.sum():+,.0f} $/oz | p {p:.3f}")
ps = sorted(ERG, key=lambda k: ERG[k]["p"]); bh = set()
for i, k in enumerate(ps, 1):
    if ERG[k]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [k for k in ERG if k in bh and ERG[k]["hf"] >= 0.7 and min(ERG[k]["pfL"], ERG[k]["pfP"]) >= 1.15 and ERG[k]["bl"] >= 4 and ERG[k]["p"] < 0.05]
q(f"\n  BH-FDR q 0,10: {sorted(bh) or 'keine'}")
q(f"=============== ERGEBNIS r837: bestanden {OK or 'keine'}")
for nm in ("H1", "H3"):
    x = (R[nm].dropna() - 0.30); q(f"  {nm} je Jahr: " + " ".join(f"{y}:{v:+.0f}" for y, v in x.groupby(x.index.year).sum().items()))
open("r837_log.txt", "w").write("\n".join(LOG) + "\n")
