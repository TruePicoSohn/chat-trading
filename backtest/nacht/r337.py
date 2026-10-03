# Runde 337 (Zyklus 28): ZEITPUNKT DES TAGESEXTREMS. "Das Tief steht schon": Tagestief in den ersten X Min (15/30/60), zur Pruefzeit (+60/+90/+150) noch nicht unterschritten
# und Kurs ueber Eroeffnung -> long bis Schluss (spiegelbildlich Hoch). Varianten: zusaetzlich ueber VWAP / Abstand zum Extrem > 0,3 ATR; Gegenrichtung als Kontrolle.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
def setups(X):
    O, H, L, C, V = X["O"], X["H"], X["L"], X["C"], X["V"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    a = np.nan_to_num(D.atr.to_numpy(), nan=np.nanmedian(D.atr)); ro = O[:, r0]
    tp = (H + L + C) / 3; vv = np.where(j >= r0, V + 1e-9, 0); vwap = np.cumsum(tp * vv, 1) / np.maximum(np.cumsum(vv, 1), 1e-9)
    for x in (15, 30, 60):
        for pz in (60, 90, 150):
            if pz <= x: continue
            t = r0 + pz; lo_f, hi_f = L[:, r0:r0 + x].min(1), H[:, r0:r0 + x].max(1); lo_all, hi_all = L[:, r0:t].min(1), H[:, r0:t].max(1); cl = C[:, t - 1]
            tief_steht = (lo_all >= lo_f) & (cl > ro); hoch_steht = (hi_all <= hi_f) & (cl < ro)
            for zus, mz_l, mz_s in (("", np.ones(S, bool), np.ones(S, bool)), (" + ueber/unter VWAP", cl > vwap[:, t - 1], cl < vwap[:, t - 1]),
                                    (" + > 0,3 ATR vom Extrem", cl - lo_f > 0.3 * a, hi_f - cl > 0.3 * a)):
                ml = tief_steht & mz_l & ~(hoch_steht & mz_s); ms = hoch_steht & mz_s & ~(tief_steht & mz_l)
                dr = np.where(ml, 1, np.where(ms, -1, 0)); en = np.where(dr != 0, t, -1)
                T[f"Extrem in ersten {x} Min, Pruefung +{pz}{zus} -> mit"] = (en, dr); T[f"Extrem in ersten {x} Min, Pruefung +{pz}{zus} -> gegen"] = (en, -dr)
    return T
if __name__ == "__main__":
    lauf("r337", ("MNQ", "BTC"), setups, seed=337, paare=False)
