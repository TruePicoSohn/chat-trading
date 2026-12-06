# r839: Stop-and-Reverse-Trailer auf NQ 1-Min (Hauptsitzung), Vorab r839_vorab.json. Aufruf: cd backtest/nacht && python3 r839_sar_nq.py
import glob, numpy as np, pandas as pd, numba
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
@numba.njit(cache=True)
def sar_kerzen(o, h, l, c, d):
    """Kursweg je Kerze O -> naeheres Extrem -> anderes -> C; Stop-Fuellung zum Level (Eroeffnung jenseits -> zur Eroeffnung). Rueckgabe Brutto-Punkte, Runden."""
    n = len(o); pts = np.empty(4 * n)
    for i in range(n):
        pts[4 * i] = o[i]
        if h[i] - o[i] < o[i] - l[i]: pts[4 * i + 1] = h[i]; pts[4 * i + 2] = l[i]
        else: pts[4 * i + 1] = l[i]; pts[4 * i + 2] = h[i]
        pts[4 * i + 3] = c[i]
    p0 = pts[0]; k = 1; r = 0; e = 0.0
    while k < 4 * n:                                                          # erste Bewegung um d bestimmt die Richtung
        if pts[k] >= p0 + d: r = 1; e = p0 + d; break
        if pts[k] <= p0 - d: r = -1; e = p0 - d; break
        k += 1
    if r == 0: return 0.0, 0
    best = e; g = 0.0; m = 0; prev = e
    for j in range(k, 4 * n):
        p = pts[j]; offen = (j % 4 == 0)
        if r == 1:
            lv = best - d
            if p <= lv:
                f = p if offen else lv; g += f - e; m += 1; r = -1; e = f; best = min(f, p)
            elif p > best: best = p
        else:
            lv = best + d
            if p >= lv:
                f = p if offen else lv; g += e - f; m += 1; r = 1; e = f; best = max(f, p)
            elif p < best: best = p
        # nach der Wende kann dieselbe Strecke (bis p) schon den neuen Stop beruehren - vernachlaessigt (shortcut: Kerzenweg mit 4 Punkten, Ticks waeren genauer)
    g += r * (pts[4 * n - 1] - e); m += 1
    return g, m
# Selbstpruefung: steigt nur -> 1 Long-Runde mit Gewinn ~ Anstieg - d
_o = np.arange(100.0, 200.0); gg, mm = sar_kerzen(_o, _o + 0.5, _o - 0.1, _o + 0.4, 2.0); assert mm == 1 and gg > 90, (gg, mm)
K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("/home/user/btc/databento/NQ_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
K.index = ny; mi = ny.hour * 60 + ny.minute; K = K[(mi >= 570) & (mi < 955)]
F = (0.05, 0.10, 0.20, 0.30); Z = []; spannen = []
for tag, g in K.groupby(K.index.normalize()):
    if len(g) < 300: continue
    if len(spannen) >= 14:
        atr = float(np.mean(spannen[-14:])); z = {"tag": tag, "atr": atr}
        for f in F: z[f"g{f}"], z[f"n{f}"] = sar_kerzen(g.o.values, g.h.values, g.l.values, g.c.values, f * atr)
        Z.append(z)
    spannen.append(g.h.max() - g.l.min())
R = pd.DataFrame(Z).set_index("tag"); R.to_parquet("r839_tage.parquet")
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
L, P = R.index.year <= 2017, R.index.year >= 2018
q(f"r839 - Stop-and-Reverse-Trailer NQ 1-Min 09:30-15:55, {len(R)} Tage {R.index[0].date()}..{R.index[-1].date()}, PF der Tage, Punkte je Kontrakt")
OK = []
for f in F:
    br, n = R[f"g{f}"], R[f"n{f}"]; x15, x30 = br - 1.5 * n, br - 3.0 * n
    q(f"  f={f:.2f} ATR: Runden/Tag {n.mean():5.1f} | brutto PF {pf(br[L]):.2f}/{pf(br[P]):.2f} | netto 1,5 Pkt Lernen {pf(x15[L]):.2f} ({x15[L].sum():+,.0f}) Pruefen {pf(x15[P]):.2f} ({x15[P].sum():+,.0f}) | 3,0 Pkt Pruefen {pf(x30[P]):.2f}")
    if pf(x15[L]) > 1.1 and pf(x15[P]) > 1.1 and pf(x30[P]) > 1.0: OK.append(f)
q(f"=============== ERGEBNIS r839: " + (f"bestanden f = {OK}" if OK else "KEINE Variante besteht"))
open("r839_log.txt", "w").write("\n".join(LOG) + "\n")
