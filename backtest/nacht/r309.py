# Runde 309 (Nacht-Zyklus 6): FAMILIENTEST "Fuehrung MNQ vs. ES" (vorab festgelegt, damit der r308-Kandidat nicht nur ein Einzeltreffer ist) + MNQ/ES-Spread-Ideen.
#  10 Level (Vortag, Uebernacht, Vorwoche, 20 Tage, OR 15/30/60, Asien, London, P-Box 09:15-09:30) x 4 Regeln (MNQ fuehrt -> mit/gegen MNQ; ES fuehrt -> MNQ mit/gegen ES)
#  x Beruehrung/Schluss = 80 Setups. Dazu 14 Spread-/Relative-Staerke-Setups. Kreuz und quer wie immer (allein, Tagesfilter, Regime, Paare), Muenze.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    Y = matrizen("ES", "ny"); A, ok = ausrichten(X, Y); Oq, Hq, Lq, Cq = A["O"], A["H"], A["L"], A["C"]
    sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    def lev_tag(Hx, Lx, n):
        h = pd.Series(np.nanmax(Hx[:, r0:e], 1)).rolling(n).max().shift(1).to_numpy(); l = pd.Series(np.nanmin(Lx[:, r0:e], 1)).rolling(n).min().shift(1).to_numpy(); return h, l
    def lev_fenster(Hx, Lx, lo, hi): return np.nanmax(Hx[:, lo:hi], 1), np.nanmin(Lx[:, lo:hi], 1)
    LEV = {"Vortag": (lambda Hx, Lx: lev_tag(Hx, Lx, 1), r0), "Vorwoche (5 T)": (lambda Hx, Lx: lev_tag(Hx, Lx, 5), r0), "20 Tage": (lambda Hx, Lx: lev_tag(Hx, Lx, 20), r0),
           "Uebernacht": (lambda Hx, Lx: lev_fenster(Hx, Lx, 0, r0), r0), "Asien 18-02": (lambda Hx, Lx: lev_fenster(Hx, Lx, 0, tny(2)), tny(2)),
           "London 02-08:30": (lambda Hx, Lx: lev_fenster(Hx, Lx, tny(2), tny(8, 30)), r0), "P-Box 09:15-09:30": (lambda Hx, Lx: lev_fenster(Hx, Lx, tny(9, 15), r0), r0),
           "OR 15": (lambda Hx, Lx: lev_fenster(Hx, Lx, r0, r0 + 15), r0 + 15), "OR 30": (lambda Hx, Lx: lev_fenster(Hx, Lx, r0, r0 + 30), r0 + 30), "IB 60": (lambda Hx, Lx: lev_fenster(Hx, Lx, r0, r0 + 60), r0 + 60)}
    for ln, (f, s0) in LEV.items():
        mh, ml = f(H, L); qh, ql = f(Hq, Lq)
        rmH = np.maximum.accumulate(np.where(j >= s0, H, -np.inf), 1); rmL = np.minimum.accumulate(np.where(j >= s0, L, np.inf), 1)
        rqH = np.fmax.accumulate(np.where(j >= s0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= s0, Lq, np.inf), 1)
        for art in ("Beruehrung", "Schluss"):
            bmH = (H > mh[:, None]) if art == "Beruehrung" else (C > mh[:, None]); bmL = (L < ml[:, None]) if art == "Beruehrung" else (C < ml[:, None])
            bqH = (Hq > qh[:, None]) if art == "Beruehrung" else (Cq > qh[:, None]); bqL = (Lq < ql[:, None]) if art == "Beruehrung" else (Cq < ql[:, None])
            en, dr = erst2(erste(bmH & (rqH < qh[:, None]), s0, e - 30), erste(bmL & (rqL > ql[:, None]), s0, e - 30))
            T[f"{ln} {art}: MNQ fuehrt -> mit MNQ"] = (en, dr); T[f"{ln} {art}: MNQ fuehrt -> gegen MNQ (ICT-SMT)"] = (en, -dr)
            en, dr = erst2(erste(bqH & (rmH < mh[:, None]), s0, e - 30), erste(bqL & (rmL > ml[:, None]), s0, e - 30))
            T[f"{ln} {art}: ES fuehrt -> MNQ mit ES"] = (en, dr); T[f"{ln} {art}: ES fuehrt -> MNQ gegen ES"] = (en, -dr)
    # ---------------- Spread / relative Staerke
    lr = lambda Cx, i0, i1: np.log(Cx[:, i1] / Cx[:, i0])
    rs_on = lr(C, 0, r0 - 1) - lr(Cq, 0, r0 - 1)
    T["Rel. Staerke Uebernacht MNQ-ES -> MNQ in Richtung"] = (np.where(rs_on != 0, r0, -1), sgn(rs_on)); T["Rel. Staerke Uebernacht -> MNQ gegen"] = (np.where(rs_on != 0, r0, -1), -sgn(rs_on))
    pv = pd.Series(lr(C, r0, e - 1) - lr(Cq, r0, e - 1)).shift(1).to_numpy()
    T["Rel. Staerke Vortag -> MNQ in Richtung"] = (np.where(pv != 0, r0, -1), sgn(pv)); T["Rel. Staerke Vortag -> MNQ gegen"] = (np.where(pv != 0, r0, -1), -sgn(pv))
    p5 = pd.Series(lr(C, r0, e - 1) - lr(Cq, r0, e - 1)).rolling(5).sum().shift(1).to_numpy()
    T["Rel. Staerke 5 Tage -> MNQ in Richtung"] = (np.where(p5 != 0, r0, -1), sgn(p5)); T["Rel. Staerke 5 Tage -> MNQ gegen"] = (np.where(p5 != 0, r0, -1), -sgn(p5))
    for mins in (30, 90, 210):
        d_ = lr(C, r0, r0 + mins) - lr(Cq, r0, r0 + mins); sd = pd.Series(d_).rolling(60, min_periods=20).std().shift(1).to_numpy(); z = d_ / (sd + 1e-12)
        m = abs(z) > 1
        T[f"Spread-z nach {mins} Min > 1 -> MNQ in Richtung"] = (np.where(m, r0 + mins, -1), np.where(m, sgn(z), 0)); T[f"Spread-z nach {mins} Min > 1 -> MNQ gegen"] = (np.where(m, r0 + mins, -1), np.where(m, -sgn(z), 0))
    return T

if __name__ == "__main__":
    import rahmen304
    Xr = lauf("r309", ("MNQ",), setups, seed=309)
    Xr["besteht"] = (Xr.PF_L > 1) & (Xr.PF_P > 1) & (Xr.PF_T > 1)
    A1 = Xr[Xr.Ebene == "1 allein"].copy(); A1["Regel"] = A1.Setup.str.split(": ").str[-1].where(A1.Setup.str.contains(": "), "Spread/RS")
    print("\n#### Familien je Regel (allein, alle Level/Ausstiege):")
    print(A1.groupby(["Regel", "Kontrolle"]).agg(Var=("besteht", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(3).to_string())
    m = A1[(A1.Kontrolle == "mit") & (A1.Ausstieg == "Sitzungsende") & A1.Setup.str.contains("MNQ fuehrt -> mit")]
    print(m[["Setup", "N", "PF_L", "PF_P", "PF_T", "Summe"]].to_string(index=False))
