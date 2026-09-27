# Runde 240b: Tick-Check 2026 der neuen Bausteine W (3WS-Fade Vorboerse, Stop Bibliothek, raus 16:10) und N3 (3WS 3m Nachmittag, Trail 1R/1R):
# gleiche Einstiege, Ausfuehrung auf Sekunden (echte Ticks) statt Minuten.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r240.py").read().split("def konto_ex")[0])
Z = np.load("nacht/r200_sek.npz")
def sek(dt, m, dr, dist, art):
    S = Z[dt]; s, o, h, l, c = S[0], S[1], S[2], S[3], S[4]; i = np.searchsorted(s, m * 60)
    if i >= len(s): return None
    e = o[i] + dr * 0.25; sl = e - dr * dist; best = e; akt = False; ende = 970 * 60 if art == "zeit" else 970 * 60
    for j in range(i, len(s)):
        if s[j] >= min(ende, 16 * 3600 + 14 * 60): return ((c[j - 1] - dr * 0.25) - e) * dr * 2 - 2.48
        if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl): return ((min(o[j], sl) if dr == 1 else max(o[j], sl)) - dr * 0.25 - e) * dr * 2 - 2.48
        if art == "trail":
            ex = h[j] if dr == 1 else l[j]
            if not akt and (ex - e) * dr >= dist: akt = True
            if akt:
                best = max(best, ex) if dr == 1 else min(best, ex); ns = best - dr * dist
                if (ns - sl) * dr > 0: sl = ns
    return ((c[-1] - dr * 0.25) - e) * dr * 2 - 2.48
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for k, art in (("W", "zeit"), ("N3", "trail")):
    rows = []
    for (nm, dt, ein, aus, dr, usd, mae) in EXA[k]:
        if dt < "2026-01-01" or dt not in Z.files: continue
        X = T7[(T7.tag == dt)]
        dist = None
        r_ = sek(dt, ein, dr, abs(mae) if False else None, art) if False else None
        rows.append((dt, ein, dr, usd))
    # Stop-Abstand erneut aus der Bibliothek holen
    X = {"W": ("Kerze Three White Soldiers / Black Crows 1m", "Vorboerse", "R:15m-EMA20"), "N3": ("Kerze Three White Soldiers / Black Crows 3m", "NY-Nachmittag", "B:ruhiger Vortag")}[k]
    Y = T7[(T7.einstieg == X[0]) & (T7.sitzung == X[1])]; Y = Y[Y[X[2]].astype(bool)].sort_values("j").groupby("tag").head(1).set_index("tag")
    a, b = [], []
    for dt, ein, dr, usd in rows:
        if dt not in Y.index: continue
        u2 = sek(dt, ein, dr, float(Y.loc[dt, "stop"]), art)
        if u2 is not None: a.append(usd); b.append(u2)
    a, b = np.array(a), np.array(b)
    print(f"{k} 2026: N {len(a)} | Kerzen PF {pf(a):.2f} ({a.sum():+,.0f} $) | Ticks PF {pf(b):.2f} ({b.sum():+,.0f} $) | Trades mit >10 $ Abweichung: {(np.abs(a - b) > 10).sum()}")
