# Runde 316 (Nacht-Zyklus 13): ANALOG-TAGE ("aehnliche Tage", Mustersuche / k-naechste-Nachbarn) - nur echte Vergangenheit.
# Zu einer Entscheidungszeit t: Pfad der 5-Min-Schluesse seit Eroeffnung (MNQ 09:30, BTC 00:00 UTC) in ATR-Einheiten (+ Uebernacht/Vortag). Suche die k aehnlichsten
# FRUEHEREN Sitzungen (euklidisch / Korrelation / DTW), Vorhersage = Rest-des-Tages-Rendite der Nachbarn: Mittelwert-Vorzeichen oder Mehrheit >= 60 %.
# MNQ: t = 10:00/10:30/11:00/12:00, flat 16:00. BTC: t = 06:00/13:30 UTC, Halten bis 24:00 bzw. 1-3 Tage.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

@numba.njit
def dtw(a, b, w):
    n = len(a); D = np.full((n + 1, n + 1), 1e18); D[0, 0] = 0.0
    for i in range(1, n + 1):
        for j in range(max(1, i - w), min(n, i + w) + 1):
            c = (a[i - 1] - b[j - 1]) ** 2; D[i, j] = c + min(D[i - 1, j], D[i, j - 1], D[i - 1, j - 1])
    return D[n, n]

@numba.njit
def knn(F, y, k, art, start):
    S = F.shape[0]; pm = np.zeros(S); pv = np.zeros(S); ok = np.zeros(S, np.bool_)
    for s in range(start, S):
        d = np.full(s, 1e18)
        for q in range(s):
            if not np.isfinite(y[q]): continue
            if art == 0: d[q] = ((F[s] - F[q]) ** 2).sum()
            elif art == 1:
                a = F[s] - F[s].mean(); b = F[q] - F[q].mean(); den = np.sqrt((a * a).sum() * (b * b).sum()) + 1e-12; d[q] = 1 - (a * b).sum() / den
            else: d[q] = dtw(F[s], F[q], 3)
        o = np.argsort(d)[:k]; vals = y[o]; pm[s] = vals.mean(); pv[s] = (vals > 0).mean(); ok[s] = True
    return pm, pv, ok

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; T = {}
    a = np.nan_to_num(D.atr.to_numpy(), nan=np.nanmedian(D.atr)); krypto = X["raster"] == "utc"
    start0 = 0 if krypto else r0
    zeiten = (360, 810) if krypto else (r0 + 30, r0 + 60, r0 + 90, r0 + 150)
    vort = np.nan_to_num(pd.Series(C[:, e - 1] - O[:, start0]).shift(1).to_numpy() / a)
    for t in zeiten:
        pts = np.arange(start0 + 4, t, 5)
        F = np.c_[(C[:, pts] - O[:, start0][:, None]) / a[:, None], vort]
        if not krypto: F = np.c_[F, (O[:, r0] - np.r_[np.nan, C[:-1, e - 1]]) / a]
        F = np.nan_to_num(F); y = (C[:, e - 1] - C[:, t]) / a
        for art, an in ((0, "euklidisch"), (1, "Korrelation"), (2, "DTW")):
            for k in (10, 30, 100):
                pm, pv, ok = knn(F, y, k, art, 250)
                tl = f"{(t + (1080 if not krypto else 0)) // 60 % 24:02d}:{t % 60:02d}"
                T[f"Analog {an} k={k} um {tl}: Mittelwert"] = (np.where(ok & (pm != 0), t, -1), np.where(ok, np.sign(pm), 0).astype(int))
                m6 = ok & ((pv >= 0.6) | (pv <= 0.4))
                T[f"Analog {an} k={k} um {tl}: Mehrheit 60 %"] = (np.where(m6, t, -1), np.where(m6, np.where(pv >= 0.6, 1, -1), 0))
        print("  Zeit", t, "fertig", flush=True)
    return T

if __name__ == "__main__":
    lauf("r316", ("MNQ", "BTC"), setups, seed=316, paare=False)
