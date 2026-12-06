# r842c (beschreibend, keine Auswahl): Nachbarschaft der r842-Gewinner-Variante (5-Min-ORB) - Glaette statt Spitze? Kosten 0,006 %, NQ 1-Min 2010-26.
# Aufruf: cd backtest/nacht && python3 r842c_nachbarn.py
import glob, numpy as np, pandas as pd, numba
src = open("r842_orb_netz.py").read(); exec(src[src.index("@numba.njit(cache=True)\ndef pfad_exit"):src.index("@numba.njit(cache=True)\ndef burst")].replace("@numba.njit(cache=True)", "@numba.njit"))
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
K.index = ny; mi = ny.hour * 60 + ny.minute; K = K[(mi >= 570) & (mi < 960)]; K["m"] = (K.index.hour * 60 + K.index.minute).astype(np.int64)
G = [(L, th, st, tg) for L in (3, 5, 10) for th in (0.05, 0.10, 0.15) for st in (0.05, 0.075, 0.10, 0.15, 0.20) for tg in (5.0, 10.0, 0.0)]
Z, sp = [], []
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300: continue
    if len(sp) >= 14 and g.m.iloc[0] <= 571:
        atr = float(np.mean(sp[-14:])); a = (g.m.values, g.o.values, g.h.values, g.l.values, g.c.values); z = {"tag": tag, "atr": atr}
        for (L, th, st, tg) in G:
            p, e = orb(*a, L, th * atr, 1, st * atr, tg); z[(L, th, st, tg)] = (p - 0.00006 * e) / (st * atr) if np.isfinite(p) else np.nan   # in R
        Z.append(z)
    sp.append(g.h.max() - g.l.min())
R = pd.DataFrame(Z).set_index("tag"); pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
j = R.index.year; LOG = ["r842c - Nachbarschaft 5-Min-ORB (Stop x ATR, Ziel x R), PF Lernen 2010-17 / Pruefen 2018-26, R je Trade im Mittel"]
for L in (3, 5, 10):
    for th in (0.05, 0.10, 0.15):
        z = []
        for st in (0.05, 0.075, 0.10, 0.15, 0.20):
            for tg in (5.0, 10.0, 0.0):
                x = R[(L, th, st, tg)].dropna(); z.append(f"{st}/{'S' if tg == 0 else int(tg)}:{pf(x[x.index.year <= 2017]):.2f}/{pf(x[x.index.year >= 2018]):.2f}")
        LOG.append(f"  L{L} th{th}: " + " ".join(z))
allp = [pf(R[c].dropna()) for c in G]; LOG.append(f"  {len(G)} Nachbarn: PF gesamt Median {np.median(allp):.2f}, Anteil > 1,2: {np.mean(np.array(allp) > 1.2):.0%}, > 1,0: {np.mean(np.array(allp) > 1.0):.0%}")
x = R[(5, 0.10, 0.10, 10.0)].dropna(); LOG.append("  Gewinner je Jahr (R): " + " ".join(f"{y}:{v:+.0f}" for y, v in x.groupby(x.index.year).sum().items()))
R[[(5, 0.10, 0.10, 10.0), (5, 0.10, 0.10, 0.0)]].rename(columns=lambda c: f"L{c[0]}_th{c[1]}_st{c[2]}_tg{c[3]}").assign(atr=R.atr).to_parquet("r842c_gewinner_R.parquet")
print("\n".join(LOG)); open("r842c_log.txt", "w").write("\n".join(LOG) + "\n")
