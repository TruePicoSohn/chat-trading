# Runde 340 (Zyklus 31): DIVERGENZEN (RSI14, MACD-Histogramm, Stochastik %K) - regulaer (Umkehr) und versteckt (Fortsetzung), auf Wendepunkten (Staerke 2, erst nach
# Bestaetigung). Erste Divergenz je Sitzung -> Einstieg bei Bestaetigung. MNQ 5/15 Min (09:30-15:30), BTC 15/60 Min (UTC-Tag). Jeweils "mit" und "gegen".
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import talib
@numba.njit
def div(bH, bL, ind):
    nb = len(bH); out = np.full(4, -1); dr = np.zeros(4, np.int64)     # 0 regulaer bull/bear, 1 versteckt
    lh = -1; ll = -1
    for t in range(4, nb):
        k = t - 2
        if not np.isfinite(ind[k]): continue
        if bL[k] <= bL[k - 1] and bL[k] <= bL[k - 2] and bL[k] < bL[k + 1] and bL[k] < bL[k + 2]:
            if ll >= 0:
                if out[0] < 0 and bL[k] < bL[ll] and ind[k] > ind[ll]: out[0] = t; dr[0] = 1
                if out[1] < 0 and bL[k] > bL[ll] and ind[k] < ind[ll]: out[1] = t; dr[1] = 1
            ll = k
        if bH[k] >= bH[k - 1] and bH[k] >= bH[k - 2] and bH[k] > bH[k + 1] and bH[k] > bH[k + 2]:
            if lh >= 0:
                if out[0] < 0 and bH[k] > bH[lh] and ind[k] < ind[lh]: out[0] = t; dr[0] = -1
                if out[1] < 0 and bH[k] < bH[lh] and ind[k] > ind[lh]: out[1] = t; dr[1] = -1
            lh = k
    return out, dr
def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; T = {}
    lo, e = (X["r0"], X["end"]) if X["raster"] == "ny" else (0, X["end"])
    for k in ((5, 15) if X["mk"] == "MNQ" else (15, 60)):
        # Indikator auf durchgehender Kerzenreihe (ueber Sitzungen), dann je Sitzung ausgeschnitten
        nb = (e - 30 - lo) // k; idx = lo + np.arange(nb) * k; stt = np.arange(0, nb * k, k)
        bC = C[:, idx + k - 1]; bH = np.maximum.reduceat(H[:, lo:lo + nb * k], stt, axis=1); bL = np.minimum.reduceat(L[:, lo:lo + nb * k], stt, axis=1)
        fc, fh, fl = bC.ravel(), bH.ravel(), bL.ravel()
        IND = {"RSI14": talib.RSI(fc, 14), "MACD-Hist": talib.MACD(fc)[2], "Stoch %K": talib.STOCH(fh, fl, fc)[0]}
        for inn, iv in IND.items():
            iv = iv.reshape(S, nb); SG = np.full((S, 2), -1); SD = np.zeros((S, 2), int)
            for s in range(S):
                o_, d_ = div(bH[s], bL[s], iv[s]); SG[s] = o_[:2]; SD[s] = d_[:2]
            for q, art in ((0, "regulaer"), (1, "versteckt")):
                ein = np.where(SG[:, q] >= 0, lo + (SG[:, q] + 1) * k - 1, -1)
                T[f"{inn}-Divergenz {art} {k}m -> mit"] = (ein, SD[:, q]); T[f"{inn}-Divergenz {art} {k}m -> gegen"] = (ein, -SD[:, q])
    return T
if __name__ == "__main__":
    lauf("r340", ("MNQ", "BTC"), setups, seed=340, paare=False)
