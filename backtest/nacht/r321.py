# Runde 321 (Nacht-Zyklus 18): KALIBRIERUNG MIT ZUFALLSREGELN. 300 sinnlose, aber realistisch gebaute Regeln je Markt durch denselben Test wie alle Familien der Nacht.
# Regel = zufaelliges Merkmal (Vortag/Uebernacht/bisheriger Tag) + zufaellige Quantil-Schwelle (nur Vergangenheit) + zufaellige Einstiegszeit + zufaellige Richtungsregel.
# Ergebnis = die ehrliche Messlatte: Welcher Anteil "besteht" bei REINEM Zufall mit Struktur (Muenze randomisiert nur die Richtung, nicht die Regel)?
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

def setups(X):
    O, H, L, C, V = X["O"], X["H"], X["L"], X["C"], X["V"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; T = {}
    a = np.nan_to_num(D.atr.to_numpy(), nan=np.nanmedian(D.atr)); rng = np.random.default_rng(321 if X["mk"] == "MNQ" else 322)
    zeiten = [r0, r0 + 15, r0 + 30, r0 + 60, r0 + 120, r0 + 240]
    cs = D.c; F = {"Vortagesrendite": (cs / cs.shift(1) - 1).shift(1), "5-Tage-Rendite": (cs / cs.shift(5) - 1).shift(1), "20-Tage-Rendite": (cs / cs.shift(20) - 1).shift(1),
                   "Vortagesspanne/ATR": ((D.h - D.l) / D.atr).shift(1), "Volumen Vortag rel.": (D.v / D.v.rolling(20).mean()).shift(1), "ATR-Regime": D.atr / D.atr.rolling(100, min_periods=30).mean(),
                   "Abstand SMA20": ((cs - cs.rolling(20).mean()) / D.atr).shift(1), "Wochentag": pd.Series(X["datum"].dayofweek, index=D.index).astype(float),
                   "Monatstag": pd.Series(X["datum"].day, index=D.index).astype(float)}
    F = {k: pd.Series(np.asarray(v, float)) for k, v in F.items()}
    for t in zeiten:
        F[f"Rendite seit Start bis {t - r0} Min"] = pd.Series((C[:, max(t - 1, r0)] - O[:, r0]) / a) if t > r0 else pd.Series((O[:, r0] - np.r_[np.nan, C[:-1, e - 1]]) / a)
        F[f"Spanne seit Start bis {t - r0} Min"] = pd.Series((H[:, r0:max(t, r0 + 1)].max(1) - L[:, r0:max(t, r0 + 1)].min(1)) / a)
    namen = list(F)
    for i in range(300):
        t = int(rng.choice(zeiten)); fn = namen[rng.integers(len(namen))]
        if "seit Start bis" in fn and int(fn.split("bis ")[1].split(" ")[0]) > t - r0: fn = "Vortagesrendite"
        f = F[fn]; q = float(rng.choice([0.2, 0.3, 0.5, 0.7, 0.8])); seite = rng.choice(["ueber", "unter"])
        sch = f.expanding(min_periods=60).quantile(q).shift(1).to_numpy(); v = f.to_numpy()
        m = (v > sch) if seite == "ueber" else (v < sch); m &= np.isfinite(sch)
        rr = int(rng.integers(4)); d = np.ones(S, int) if rr == 0 else (-np.ones(S, int) if rr == 1 else (np.sign(np.nan_to_num(v - np.nanmedian(v))).astype(int) * (1 if rr == 2 else -1)))
        T[f"Zufall {i:03d}: {fn} {seite} Q{q} um +{t - r0} Min, Richtung {['long', 'short', 'mit Merkmal', 'gegen Merkmal'][rr]}"] = (np.where(m & (d != 0), t, -1), np.where(m, d, 0))
    return T

if __name__ == "__main__":
    Xr = lauf("r321", ("MNQ", "BTC"), setups, seed=321, paare=False)
