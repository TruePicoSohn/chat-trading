# Runde 319 (Nacht-Zyklus 16): RASTER "SITZUNG A -> SITZUNG B". Eigenschaften einer frueheren Sitzung bestimmen den Trade zu Beginn einer spaeteren Sitzung.
# MNQ (NY-Raster): Asien 18-02, London 02-08:30, Vor-NY 08:30-09:30, NY-Vormittag 09:30-12:00; Ziele: London-Start, 08:30, 09:30, 12:00 (flat 16:00).
# BTC (UTC): Asien 00-08, Europa 08-13:30, USA 13:30-20:00; Ziele: 08:00, 13:30, 20:00 (+ Halten 1-3 Tage).
# Eigenschaften: Richtung; grosser Lauf (> 1 Sigma der eigenen Sitzungsrenditen, nur Vergangenheit); Schlusslage im oberen/unteren Viertel; Ausbruch der VORIGEN Sitzungsspanne.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; T = {}; sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    if X["raster"] == "ny":
        SES = {"Asien": (0, tny(2)), "London": (tny(2), tny(8, 30)), "Vor-NY": (tny(8, 30), tny(9, 30)), "NY-Vormittag": (tny(9, 30), tny(12))}
        ZIEL = {"London-Start": tny(2), "08:30": tny(8, 30), "09:30": tny(9, 30), "12:00": tny(12)}
    else:
        SES = {"Asien": (0, 480), "Europa": (480, 810), "USA": (810, 1200)}
        ZIEL = {"08:00": 480, "13:30": 810, "20:00": 1200}
    namen = list(SES)
    for i_, a_ in enumerate(namen):
        lo, hi = SES[a_]; ret = np.log(C[:, hi - 1] / O[:, lo]); sd = pd.Series(ret).rolling(60, min_periods=20).std().shift(1).to_numpy()
        hh, ll = H[:, lo:hi].max(1), L[:, lo:hi].min(1); pos = (C[:, hi - 1] - ll) / np.maximum(hh - ll, 1e-12)
        if i_ > 0:
            plo, phi = SES[namen[i_ - 1]]; vh, vl = H[:, plo:phi].max(1), L[:, plo:phi].min(1); br = np.where(hh > vh, 1, 0) - np.where(ll < vl, 1, 0)
        else: br = None
        EIG = {"Richtung": sgn(ret), "grosser Lauf (>1 Sigma)": np.where(abs(ret) > sd, sgn(ret), 0),
               "Schluss am Extrem (Viertel)": np.where(pos > 0.75, 1, np.where(pos < 0.25, -1, 0))}
        if br is not None: EIG[f"Ausbruch der {namen[i_ - 1]}-Spanne (nur eine Seite)"] = br
        for zn, zt in ZIEL.items():
            if zt < hi: continue
            for en, sg in EIG.items():
                m_ = sg != 0
                T[f"{a_}: {en} -> ab {zn} mitgehen"] = (np.where(m_, zt, -1), sg); T[f"{a_}: {en} -> ab {zn} faden"] = (np.where(m_, zt, -1), -sg)
    # Kombination der ersten zwei Sitzungen: gleiche Richtung / Umkehr
    a1, a2 = namen[0], namen[1]; r1 = sgn(np.log(C[:, SES[a1][1] - 1] / O[:, SES[a1][0]])); r2 = sgn(np.log(C[:, SES[a2][1] - 1] / O[:, SES[a2][0]]))
    for zn, zt in ZIEL.items():
        if zt < SES[a2][1]: continue
        g = (r1 == r2) & (r1 != 0); u = (r1 == -r2) & (r1 != 0)
        T[f"{a1}+{a2} gleiche Richtung -> ab {zn} mitgehen"] = (np.where(g, zt, -1), np.where(g, r2, 0)); T[f"{a1}+{a2} gleiche Richtung -> ab {zn} faden"] = (np.where(g, zt, -1), np.where(g, -r2, 0))
        T[f"{a2} dreht {a1} -> ab {zn} mit {a2}"] = (np.where(u, zt, -1), np.where(u, r2, 0)); T[f"{a2} dreht {a1} -> ab {zn} mit {a1}"] = (np.where(u, zt, -1), np.where(u, r1, 0))
    return T

if __name__ == "__main__":
    lauf("r319", ("MNQ", "BTC"), setups, seed=319, paare=False)
