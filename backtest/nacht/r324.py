# Runde 324 (Nacht-Zyklus 20): GOLD-SPEZIAL (MGC, Handelszeit des Gold-Bots 08:20-13:30 NY, flat 13:30, Kosten 0,45 Pkt).
# London-Fixing AM (05:30 NY) / PM (10:00 NY): Lauf davor faden/mitgehen; COMEX-Eroeffnung 08:20: ORB 10/20/30 mitgehen/faden; London-Sitzung -> 08:20;
# Shanghai-Eroeffnung (20:00-22:00 NY) -> 08:20; Risk-off mit MNQ (Uebernacht/erste 30 Min); NFP/CPI/FOMC; Monatsende; Wochentag; Luecke 13:30 -> 08:20;
# runde Marken (10/50 $); Vortagslage; 10:00-Wende.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import rahmen304
from rahmen304 import *
import kalender, warnings; warnings.filterwarnings("ignore")
def tny(h, m=0): return ((h * 60 + m) - 1080) % 1440
_orig = rahmen304.matrizen
def matrizen_gold(mk, raster=None):
    X = _orig(mk, raster)
    if mk == "MGC" and (raster or "ny") == "ny":
        X["r0"], X["end"] = tny(8, 20), tny(13, 30); rahmen304.tagesdaten(X)
    return X

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    a = np.nan_to_num(D.atr.to_numpy(), nan=np.nanmedian(D.atr)); sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    tag = X["datum"].strftime("%Y-%m-%d").to_numpy(); wd = X["datum"].dayofweek.to_numpy()
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    def zurueck(lt, lh, lo, hi):
        u1 = erste(L < lt[:, None], lo, hi); d1 = erste(H > lh[:, None], lo, hi)
        u2 = erste((C > lt[:, None]) & (j > np.where(u1 < 0, M, u1)[:, None]), lo, hi); d2 = erste((C < lh[:, None]) & (j > np.where(d1 < 0, M, d1)[:, None]), lo, hi)
        return erst2(u2, d2)
    mv = lambda a_, b_: C[:, b_ - 1] - O[:, a_]
    def regel(nm, m_, ein, richt):
        T[nm] = (np.where(m_ & (richt != 0), ein, -1), np.where(m_, richt, 0).astype(int))
    alle = np.ones(S, bool)
    # Fixing
    for fn, ft in (("AM-Fixing 05:30", tny(5, 30)), ("PM-Fixing 10:00", tny(10))):
        for vor in (30, 60):
            r_ = mv(ft - vor, ft); ein = max(ft, r0) if ft >= r0 else r0
            regel(f"{fn}: {vor} Min davor faden", alle, ein, -sgn(r_)); regel(f"{fn}: {vor} Min davor mitgehen", alle, ein, sgn(r_))
    # COMEX-Eroeffnung ORB
    for mins in (10, 20, 30):
        bh, bl = H[:, r0:r0 + mins].max(1), L[:, r0:r0 + mins].min(1)
        T[f"COMEX-ORB {mins} Min Ausbruch"] = erst2(erste(C > bh[:, None], r0 + mins, e - 15), erste(C < bl[:, None], r0 + mins, e - 15))
        T[f"COMEX-ORB {mins} Min Fehlausbruch faden"] = zurueck(bl, bh, r0 + mins, e - 15)
    # Sitzungen davor
    for sn, (lo, hi) in (("London 02:00-08:20", (tny(2), r0)), ("Shanghai 20:00-22:00", (tny(20), tny(22))), ("Uebernacht 18:00-08:20", (0, r0))):
        r_ = mv(lo, hi); regel(f"{sn} -> ab 08:20 mitgehen", alle, r0, sgn(r_)); regel(f"{sn} -> ab 08:20 faden", alle, r0, -sgn(r_))
    # Risk-off mit MNQ
    Xm = matrizen("MNQ", "ny"); A, _ = ausrichten(X, Xm); Cm, Om = A["C"], A["O"]
    mon = Cm[:, tny(9, 29)] - Om[:, 0]; m30 = Cm[:, tny(9, 59)] - Om[:, tny(9, 30)]
    regel("MNQ Uebernacht runter -> Gold long 08:20 (Risk-off)", mon < 0, r0, np.ones(S, int)); regel("MNQ Uebernacht hoch -> Gold short 08:20", mon > 0, r0, -np.ones(S, int))
    regel("MNQ erste 30 Min runter -> Gold long 10:00", m30 < 0, tny(10), np.ones(S, int)); regel("MNQ erste 30 Min hoch -> Gold short 10:00", m30 > 0, tny(10), -np.ones(S, int))
    regel("MNQ erste 30 Min -> Gold gleiche Richtung 10:00", alle, tny(10), sgn(m30))
    # Termine
    for ev, menge, tt in (("NFP", kalender.NFP, tny(8, 30)), ("CPI", kalender.CPI, tny(8, 30)), ("FOMC", kalender.FOMC, tny(14))):
        m_ = np.isin(tag, sorted(menge))
        if tt + 15 >= e: tt2 = None
        else:
            r_ = mv(tt, tt + 15); regel(f"{ev}: 15-Min-Reaktion mitgehen", m_, tt + 14, sgn(r_)); regel(f"{ev}: 15-Min-Reaktion faden", m_, tt + 14, -sgn(r_))
        regel(f"Tag vor {ev} long", np.r_[m_[1:], False], r0, np.ones(S, int))
    # Kalender
    ym = X["datum"].strftime("%Y-%m").to_numpy(); letzter = np.r_[ym[1:] != ym[:-1], True]; erster = np.r_[True, ym[1:] != ym[:-1]]
    regel("Letzter Handelstag Monat long", letzter, r0, np.ones(S, int)); regel("Erster Handelstag Monat long", erster, r0, np.ones(S, int))
    for w, wn in enumerate("Mo Di Mi Do Fr".split()): regel(f"{wn} long 08:20", wd == w, r0, np.ones(S, int)); regel(f"{wn} short 08:20", wd == w, r0, -np.ones(S, int))
    # Luecke 13:30 Vortag -> 08:20
    pc = np.r_[np.nan, C[:-1, e - 1]]; g = (O[:, r0] - pc) / a
    for th in (0.1, 0.3):
        m_ = abs(g) > th; regel(f"Luecke > {th} ATR mitgehen", m_, r0, sgn(g)); regel(f"Luecke > {th} ATR faden", m_, r0, -sgn(g))
    # Runde Marken
    for st in (10.0, 50.0):
        nr_ = np.round(O[:, r0] / st) * st
        T[f"Runde Marke {st:.0f} $: erster Test faden"] = zurueck(np.where(nr_ < O[:, r0], nr_, -np.inf), np.where(nr_ > O[:, r0], nr_, np.inf), r0, e - 15)
        T[f"Runde Marke {st:.0f} $: Ausbruch"] = erst2(erste(C > np.where(nr_ > O[:, r0], nr_, O[:, r0] + st)[:, None], r0, e - 15), erste(C < np.where(nr_ < O[:, r0], nr_, O[:, r0] - st)[:, None], r0, e - 15))
    # Vortagslage, 10:00-Wende
    pos = ((D.c - D.l) / (D.h - D.l)).shift(1).to_numpy()
    regel("Vortag Schluss oberes Drittel -> long", pos > 2 / 3, r0, np.ones(S, int)); regel("Vortag Schluss unteres Drittel -> short", pos < 1 / 3, r0, -np.ones(S, int))
    regel("Vortag Schluss oberes Drittel -> short", pos > 2 / 3, r0, -np.ones(S, int)); regel("Vortag Schluss unteres Drittel -> long", pos < 1 / 3, r0, np.ones(S, int))
    r_ = mv(r0, tny(10)); regel("10:00-Wende (08:20-10:00 faden)", alle, tny(10), -sgn(r_)); regel("10:00 mitgehen (08:20-10:00)", alle, tny(10), sgn(r_))
    return T

if __name__ == "__main__":
    rahmen304.matrizen = matrizen_gold; matrizen = matrizen_gold
    lauf("r324", ("MGC",), setups, seed=324, paare=True)
