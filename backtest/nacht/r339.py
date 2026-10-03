# Runde 339 (Zyklus 30): PIVOT-PUNKTE (klassisch/Floor, Woodie, Fibonacci, DeMark) aus Vortag, Vorwoche, Vormonat: Eroeffnung ueber/unter P (mitgehen),
# erster Test von R1/S1 bzw. R2/S2 -> Abprallen / Durchbruch. MNQ (RTH-Kerzen) und BTC (UTC-Tage).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    ro = O[:, r0] if r0 > 0 else O[:, 0]; st = r0 if r0 > 0 else 1
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    def zurueck(lt, lh):
        u1 = erste(L <= lt[:, None], st, e - 30); d1 = erste(H >= lh[:, None], st, e - 30)
        u2 = erste((C > lt[:, None]) & (j > np.where(u1 < 0, M, u1)[:, None]), st, e - 30); d2 = erste((C < lh[:, None]) & (j > np.where(d1 < 0, M, d1)[:, None]), st, e - 30)
        return erst2(u2, d2)
    grp = {"Tag": np.arange(S), "Woche": pd.factorize(X["datum"].to_period("W"))[0], "Monat": pd.factorize(X["datum"].to_period("M"))[0]}
    for gn, g in grp.items():
        agg = pd.DataFrame(dict(g=g, o=D.o.to_numpy(), h=D.h.to_numpy(), l=D.l.to_numpy(), c=D.c.to_numpy())).groupby("g").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
        prev = agg.shift(1).reindex(g).reset_index(drop=True); h, l, c, o = prev.h.to_numpy(), prev.l.to_numpy(), prev.c.to_numpy(), prev.o.to_numpy(); rg = h - l
        P = (h + l + c) / 3; Pw = (h + l + 2 * c) / 4
        x = np.where(c < o, h + 2 * l + c, np.where(c > o, 2 * h + l + c, h + l + 2 * c)); Pd = x / 4
        ARTEN = {"klassisch": (P, 2 * P - l, 2 * P - h, P + rg, P - rg), "Woodie": (Pw, 2 * Pw - l, 2 * Pw - h, Pw + rg, Pw - rg),
                 "Fibonacci": (P, P + 0.382 * rg, P - 0.382 * rg, P + 0.618 * rg, P - 0.618 * rg), "DeMark": (Pd, x / 2 - l, x / 2 - h, None, None)}
        for an, (p_, r1, s1, r2, s2) in ARTEN.items():
            if gn != "Tag" and an in ("Woodie", "DeMark"): continue
            T[f"{gn}-Pivot {an}: Eroeffnung ueber/unter P -> mitgehen"] = (np.where(np.isfinite(p_), st, -1), np.sign(np.nan_to_num(ro - p_)).astype(int))
            T[f"{gn}-Pivot {an}: R1/S1 abprallen"] = zurueck(s1, r1)
            T[f"{gn}-Pivot {an}: R1/S1 Durchbruch"] = erst2(erste(C > r1[:, None], st, e - 30), erste(C < s1[:, None], st, e - 30))
            if r2 is not None:
                T[f"{gn}-Pivot {an}: R2/S2 abprallen"] = zurueck(s2, r2)
                T[f"{gn}-Pivot {an}: R2/S2 Durchbruch"] = erst2(erste(C > r2[:, None], st, e - 30), erste(C < s2[:, None], st, e - 30))
            T[f"{gn}-Pivot {an}: P-Test von oben/unten abprallen"] = zurueck(np.where(ro > p_, p_, -np.inf), np.where(ro < p_, p_, np.inf))
    return T
if __name__ == "__main__":
    lauf("r339", ("MNQ", "BTC"), setups, seed=339, paare=False)
