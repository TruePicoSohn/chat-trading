# Runde 549: Renko (Prozent-Steine) mehrjaehrig auf Minutenschluessen AUS TICKS: NAS100 2017-26, S&P 2018-26, Gold 2009-26. Steine 0,25/0,5/1,0/2,0 % des Kurses.
# Regeln: TREND "N Steine in Folge -> mit, raus nach U Gegensteinen" (N 2/3/4, U 1/2), long+short bzw. nur long;
#         MR "N Steine gegen -> kaufen, raus nach 1/2 Steinen zurueck oder Stop nach K weiteren Steinen" (nur long, optional nur ueber Tages-SMA200).
# Fuellung = Minutenschluss, an dem der Stein entsteht (Spruenge/Luecken realistisch). Kosten: Spread je Runde + 4 %/Jahr Finanzierung fuer Haltezeit.
# Kontrolle: gleiche Einstiegszeitpunkte mit Zufallsrichtung (Trend) bzw. Zufalls-Long ueber SMA200 mit gleicher Haltedauer (MR).
import sys, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from ict_bausteine import kerzen
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
MAERKTE = {"NAS100": ([f"NQH{j}" for j in range(17, 27)], 2.0), "SP500": ([f"SPH{j}" for j in range(18, 27)], 0.8), "Gold": ([f"XAUH{j:02d}" for j in range(9, 27)], 0.35)}
rng = np.random.default_rng(549)

@numba.njit(cache=True)
def renko(c, pct):
    n = len(c); idx = np.empty(n, np.int64); d = np.empty(n, np.int8); m = 0; ref = c[0]; letzte = 0
    for i in range(1, n):
        g = pct * ref
        while True:
            if c[i] >= ref + g * (1 if letzte >= 0 else 2):
                ref = ref + g * (1 if letzte >= 0 else 2); letzte = 1; idx[m] = i; d[m] = 1; m += 1; g = pct * ref
            elif c[i] <= ref - g * (1 if letzte <= 0 else 2):
                ref = ref - g * (1 if letzte <= 0 else 2); letzte = -1; idx[m] = i; d[m] = -1; m += 1; g = pct * ref
            else: break
    return idx[:m], d[:m]

@numba.njit(cache=True)
def trend(bi, bd, c, N, U, nur_long):
    m = len(bi); E = np.full(m, -1, np.int64); X = np.full(m, -1, np.int64); D = np.zeros(m, np.int8); k = 0; lauf = 0; pos = 0; gegen = 0; e = -1
    for j in range(m):
        lauf = lauf + 1 if (j > 0 and bd[j] == bd[j - 1]) else 1
        if pos != 0:
            if bd[j] != pos: gegen += 1
            else: gegen = 0
            if gegen >= U: X[k] = bi[j]; k += 1; pos = 0; gegen = 0
        if pos == 0 and lauf >= N and (bd[j] == 1 or not nur_long):
            pos = bd[j]; E[k] = bi[j]; D[k] = pos; gegen = 0
    return E[:k], X[:k], D[:k]

@numba.njit(cache=True)
def mr(bi, bd, c, ok, N, Z, K):
    m = len(bi); E = np.full(m, -1, np.int64); X = np.full(m, -1, np.int64); k = 0; runter = 0; pos = 0; hoch = 0; weiter = 0
    for j in range(m):
        if pos == 1:
            if bd[j] == 1: hoch += 1
            else: weiter += 1
            if hoch >= Z or weiter >= K: X[k] = bi[j]; k += 1; pos = 0
            continue
        runter = runter + 1 if bd[j] == -1 else 0
        if runter >= N and ok[bi[j]]: pos = 1; E[k] = bi[j]; hoch = 0; weiter = 0; runter = 0
    return E[:k], X[:k]

zeilen = []
for name, (qs, spread) in MAERKTE.items():
    K = pd.concat([kerzen(q, 1) for q in qs]); K = K[~K.index.duplicated()].sort_index()
    c = K.c.to_numpy(np.float64); t = pd.to_datetime(K.index.to_numpy(), unit="s"); jahr = t.year.to_numpy()
    tag = pd.Series(c, index=t).resample("D").last().dropna(); sma = tag.rolling(200).mean(); ok_tag = (tag > sma).shift(1)
    ok = ok_tag.reindex(t.normalize()).fillna(False).to_numpy().astype(np.bool_)
    def rendite(E, X, D):
        tage = (t[X] - t[E]).days.to_numpy() if len(E) else np.array([])
        return (D * (c[X] - c[E]) - spread) / c[E] - 0.04 / 365 * tage
    for pct in (0.0025, 0.005, 0.01, 0.02):
        bi, bd = renko(c, pct)
        for N, U, nl in itertools.product((2, 3, 4), (1, 2), (False, True)):
            E, X, D = trend(bi, bd, c, N, U, nl)
            if len(E) < 20: continue
            R = rendite(E, X, D.astype(np.float64)); dz = rng.choice([-1.0, 1.0], len(E)) if not nl else np.ones(len(E)); Rz = rendite(E, X, dz)
            jp = pd.Series(R).groupby(jahr[E]).sum()
            zeilen.append(dict(markt=name, stein=pct, art="Trend" + (" long" if nl else " L/S"), par=f"N{N} U{U}", n=len(R), pf=pf(R), mittel=R.mean() * 100, jahre_plus=(jp > 0).sum(), jahre=len(jp), kontrolle_pf=pf(Rz)))
        for N, Z, Kk, filt in itertools.product((2, 3, 4, 5), (1, 2), (2, 4), (False, True)):
            E, X = mr(bi, bd, c, ok if filt else np.ones(len(c), np.bool_), N, Z, Kk)
            if len(E) < 20: continue
            R = rendite(E, X, np.ones(len(E))); jp = pd.Series(R).groupby(jahr[E]).sum()
            hold = X - E; kand = np.flatnonzero(ok[:-200000]) if filt else np.arange(len(c) - 200000); w = rng.choice(kand, len(E)); Xw = np.minimum(w + rng.choice(hold, len(E)), len(c) - 1)
            Rz = rendite(w, Xw, np.ones(len(E)))
            zeilen.append(dict(markt=name, stein=pct, art="MR long" + (" SMA200" if filt else ""), par=f"N{N} Z{Z} K{Kk}", n=len(R), pf=pf(R), mittel=R.mean() * 100, jahre_plus=(jp > 0).sum(), jahre=len(jp), kontrolle_pf=pf(Rz)))
    print(name, "fertig", flush=True)
Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r549_renko.csv", index=False)
g = Z.groupby(["markt", "art", "stein"]).agg(varianten=("pf", "size"), pf_median=("pf", "median"), anteil_pf_gt1=("pf", lambda x: (x > 1).mean()),
                                              jahre_plus_median=("jahre_plus", "median"), kontrolle_pf_median=("kontrolle_pf", "median"), trades_median=("n", "median"))
print(g.round(2).to_string())
print("\nBeste (PF, mind. 30 Trades, Jahre plus >= 70 %):")
B = Z[(Z.n >= 30) & (Z.jahre_plus >= 0.7 * Z.jahre)].sort_values("pf", ascending=False).head(15)
print(B.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
