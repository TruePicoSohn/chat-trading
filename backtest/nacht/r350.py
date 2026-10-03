# Runde 350: DAYTRADING-RASTER UEBER ALLE ZEITEN (Nutzer: "nicht nur Scalping, alles, auf allen Zeiten"). 5 Jahre 1m, MNQ + MGC (NY-Raster 18:00-16:00) und BTC (UTC-Tag, 24/7).
# Anker: jede halbe Stunde der ganzen Sitzung (MNQ/MGC 18:00-15:30 NY) bzw. jede Stunde (BTC 00-23 UTC). Je Anker 9 Familien x mit/gegen = 18 Setups (nur Vergangenheit, Einstieg zum Anker):
#  Momentum 60m / 15m, Spanne der ersten 15 Min ab Anker (Ausbruch binnen 60 Min), 4h-Hoch/Tief-Ausbruch binnen 60 Min, Abstand zum Sitzungs-VWAP > 0,3 ATR,
#  Lage in der 60m-Spanne (oberes/unteres Viertel), immer Long (Tageszeit-Drift), Vortag-Richtung, Luecke zum Vortagesschluss > 0,2 ATR.
# Rahmen304: allein / 8 Tagestrend-Filter zustimmend+gegen / 4 Regime; Ausstiege Sitzungsende, 60 Min, Stop 0,3/Ziel 0,6 ATR, Stop 0,5 ATR (BTC + 1-3 Tage); Muenze; Lernen<=2023, Pruefen 24-25, Test 2026.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
def setups(X):
    O, H, L, P, V = X["O"], X["H"], X["L"], X["P"], X["V"]; PH, PL = X["PH"], X["PL"]; S, M = P.shape; e = X["end"]; a_ = np.nan_to_num(X["atrU"], nan=np.nanmedian(X["atrU"]))
    D = X["D"]; T = {}; sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    vw = np.cumsum(P * np.maximum(V, 1e-9), 1) / np.maximum(np.cumsum(np.maximum(V, 1e-9), 1), 1e-9)
    if X["raster"] == "ny":
        anker = [(i, f"{(1080 + i) // 60 % 24:02d}:{(1080 + i) % 60:02d}") for i in range(0, 1290, 30)]
        vt_c = D.c.shift(1).to_numpy(); vt_dir = sgn((D.c - D.ro).shift(1).to_numpy())                      # Vortag RTH
    else:
        anker = [(i, f"{i // 60:02d}:00 UTC") for i in range(0, 1440, 60)]
        vt_c = pd.Series(P[:, -1]).shift(1).to_numpy(); vt_dir = sgn(pd.Series(P[:, -1] - P[:, 0]).shift(1).to_numpy())
    alle = lambda ok: np.where(ok, 1, 0)
    for a, nm in anker:
        if a + 75 >= e: continue
        def zwei(name, en, d):
            en = np.where(d != 0, en, -1); T[f"{nm} {name} mit"] = (en, d); T[f"{nm} {name} gegen"] = (en, -d)
        st = np.full(S, a)
        if a >= 61: zwei("Momentum 60m", st, sgn(P[:, a - 1] - P[:, a - 61]))
        if a >= 16: zwei("Momentum 15m", st, sgn(P[:, a - 1] - P[:, a - 16]))
        hi15, lo15 = PH[:, a:a + 15].max(1), PL[:, a:a + 15].min(1)
        u = erste(P > hi15[:, None], a + 15, a + 75); dn = erste(P < lo15[:, None], a + 15, a + 75)
        en = np.where((u >= 0) & ((dn < 0) | (u <= dn)), u, dn); d = np.where(en < 0, 0, np.where(en == u, 1, -1)); zwei("15m-Spanne Ausbruch", np.where(en >= 0, en + 1, -1), d)
        if a >= 240:
            h4, l4 = PH[:, a - 240:a].max(1), PL[:, a - 240:a].min(1)
            u = erste(P > h4[:, None], a, a + 60); dn = erste(P < l4[:, None], a, a + 60)
            en = np.where((u >= 0) & ((dn < 0) | (u <= dn)), u, dn); d = np.where(en < 0, 0, np.where(en == u, 1, -1)); zwei("4h-Hoch/Tief Ausbruch", np.where(en >= 0, en + 1, -1), d)
        if a >= 30:
            dv = (P[:, a - 1] - vw[:, a - 1]) / a_; zwei("VWAP-Abstand >0,3 ATR", st, np.where(np.abs(dv) > 0.3, sgn(dv), 0))
        if a >= 61:
            h6, l6 = PH[:, a - 60:a].max(1), PL[:, a - 60:a].min(1); lg = (P[:, a - 1] - l6) / np.maximum(h6 - l6, 1e-9)
            zwei("Lage 60m-Spanne Viertel", st, np.where(lg >= 0.75, 1, np.where(lg <= 0.25, -1, 0)))
        T[f"{nm} immer Long"] = (st, np.ones(S, int)); T[f"{nm} immer Short"] = (st, -np.ones(S, int))
        zwei("Vortag-Richtung", st, vt_dir)
        gap = (P[:, a - 1 if a > 0 else 0] - vt_c) / a_; zwei("Luecke zum Vortagesschluss >0,2 ATR", st, np.where(np.abs(gap) > 0.2, sgn(gap), 0))
    return T
if __name__ == "__main__":
    mk = sys.argv[1]
    Xr = lauf(f"r350_{mk}", (mk,), setups, paare=False, seed=350)
