# Runde 322 (Nacht-Zyklus 19): MARKET PROFILE 2.0 (TPO, 30-Min-Perioden ab Eroeffnung). Dalton-Tagestypen zur Entscheidungszeit (11:00 / 12:00 NY bzw. +90/+150 Min):
# Trendtag (Ausdehnung >= 1 x IB nur auf einer Seite) -> mit; Normaltag (breite IB, kaum Ausdehnung) -> Extreme faden; Normal-Variation; Neutraltag (beide Seiten) -> zur Mitte;
# Single Prints (nur von einer Periode beruehrt) -> erster Retest prallt ab; Poor High/Low (2+ Perioden mit gleichem Extrem) -> wird wieder angelaufen; Excess-Schwanz (Einzel-TPO
# am Extrem) -> zurueck in den Wert; Kurs ausserhalb des sich bildenden TPO-Wertbereichs (70 %) -> zurueck; Profilform (P/b) -> Richtung des Bauchs.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

def setups(X):
    O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    a = np.nan_to_num(D.atr.to_numpy(), nan=np.nanmedian(D.atr)); sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int); ar = np.arange(S)
    ibh, ibl = H[:, r0:r0 + 60].max(1), L[:, r0:r0 + 60].min(1); ibr = ibh - ibl; ibm = pd.Series(ibr).rolling(20, min_periods=5).mean().shift(1).to_numpy()
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    for tz in (90, 150):
        t = r0 + tz; hh, ll = H[:, r0:t].max(1), L[:, r0:t].min(1); up = hh - ibh; dn = ibl - ll; cl = C[:, t - 1]
        trend_u = (up >= ibr) & (dn <= 0); trend_d = (dn >= ibr) & (up <= 0)
        T[f"Trendtag bis +{tz} Min -> mit"] = (np.where(trend_u | trend_d, t, -1), np.where(trend_u, 1, np.where(trend_d, -1, 0)))
        T[f"Trendtag bis +{tz} Min -> gegen"] = (np.where(trend_u | trend_d, t, -1), np.where(trend_u, -1, np.where(trend_d, 1, 0)))
        nv_u = (up > 0) & (up < ibr) & (dn <= 0); nv_d = (dn > 0) & (dn < ibr) & (up <= 0)
        T[f"Normal-Variation bis +{tz} Min -> mit"] = (np.where(nv_u | nv_d, t, -1), np.where(nv_u, 1, np.where(nv_d, -1, 0)))
        T[f"Normal-Variation bis +{tz} Min -> gegen"] = (np.where(nv_u | nv_d, t, -1), np.where(nv_u, -1, np.where(nv_d, 1, 0)))
        neu = (up > 0) & (dn > 0); mid = (hh + ll) / 2
        T[f"Neutraltag bis +{tz} Min -> zur Mitte"] = (np.where(neu & (cl != mid), t, -1), np.where(neu, -sgn(cl - mid), 0))
        T[f"Neutraltag bis +{tz} Min -> Schlussseite mit"] = (np.where(neu & (cl != mid), t, -1), np.where(neu, sgn(cl - mid), 0))
        normal = (ibr > 1.2 * ibm) & (up <= 0.1 * ibr) & (dn <= 0.1 * ibr)
        en, dr = erst2(erste(L <= ibl[:, None], t, e - 30), erste(H >= ibh[:, None], t, e - 30))
        T[f"Normaltag (breite IB) ab +{tz}: IB-Extreme faden"] = (np.where(normal, en, -1), np.where(normal, dr, 0))
        # TPO-Profil bis t (Preis-Raster 40 Stufen), Wertbereich 70 %, Single Prints, Poor High/Low, Excess, Profilform
        n_p = tz // 30; VAH = np.full(S, np.nan); VAL = np.full(S, np.nan); spH = np.full(S, np.nan); spL = np.full(S, np.nan)
        poorH = np.zeros(S, bool); poorL = np.zeros(S, bool); excH = np.zeros(S, bool); excL = np.zeros(S, bool); form = np.zeros(S, int)
        for s in range(S):
            lo_, hi_ = ll[s], hh[s]
            if not np.isfinite(lo_) or hi_ <= lo_: continue
            bins = np.linspace(lo_, hi_, 41); cnt = np.zeros(40)
            ph_ = []; pl_ = []
            for p in range(n_p):
                a_, b_ = r0 + 30 * p, r0 + 30 * (p + 1); ph = H[s, a_:b_].max(); pl = L[s, a_:b_].min(); ph_.append(ph); pl_.append(pl)
                i0 = max(0, np.searchsorted(bins, pl) - 1); i1 = min(39, np.searchsorted(bins, ph) - 1); cnt[i0:i1 + 1] += 1
            o_ = np.argsort(-cnt); tot = cnt.sum(); acc = 0; sel = []
            for q in o_:
                sel.append(q); acc += cnt[q]
                if acc >= 0.7 * tot: break
            VAL[s], VAH[s] = bins[min(sel)], bins[max(sel) + 1]
            single = np.where(cnt == 1)[0]
            if len(single):
                spH[s] = bins[single.max() + 1] if bins[single.max() + 1] < hi_ - 1e-9 else np.nan; spL[s] = bins[single.min()] if bins[single.min()] > lo_ + 1e-9 else np.nan
            tick = 0.25 if X["raster"] == "ny" else hi_ * 1e-5
            poorH[s] = sum(abs(x - hi_) <= tick for x in ph_) >= 2; poorL[s] = sum(abs(x - lo_) <= tick for x in pl_) >= 2
            excH[s] = cnt[-2:].max() <= 1 and cnt[:-2].max() >= 3; excL[s] = cnt[:2].max() <= 1 and cnt[2:].max() >= 3
            poc = (bins[cnt.argmax()] + bins[cnt.argmax() + 1]) / 2; form[s] = 1 if poc > lo_ + 0.66 * (hi_ - lo_) else (-1 if poc < lo_ + 0.34 * (hi_ - lo_) else 0)
        aus = (cl > VAH) | (cl < VAL)
        T[f"Ausserhalb des TPO-Wertbereichs um +{tz} -> zurueck"] = (np.where(aus, t, -1), np.where(cl > VAH, -1, np.where(cl < VAL, 1, 0)))
        T[f"Ausserhalb des TPO-Wertbereichs um +{tz} -> weiter"] = (np.where(aus, t, -1), np.where(cl > VAH, 1, np.where(cl < VAL, -1, 0)))
        T[f"Poor High/Low bis +{tz} -> Extrem anlaufen"] = (np.where(poorH ^ poorL, t, -1), np.where(poorH & ~poorL, 1, np.where(poorL & ~poorH, -1, 0)))
        T[f"Excess-Schwanz bis +{tz} -> vom Schwanz weg"] = (np.where(excH ^ excL, t, -1), np.where(excH & ~excL, -1, np.where(excL & ~excH, 1, 0)))
        T[f"Profilform P/b bis +{tz} -> Richtung Bauch"] = (np.where(form != 0, t, -1), form); T[f"Profilform P/b bis +{tz} -> gegen Bauch"] = (np.where(form != 0, t, -1), -form)
        en, dr = erst2(erste((L <= spH[:, None]) & (cl > spH)[:, None], t, e - 30), erste((H >= spL[:, None]) & (cl < spL)[:, None], t, e - 30))
        T[f"Single-Print-Retest ab +{tz} -> Abprallen"] = (en, dr); T[f"Single-Print-Retest ab +{tz} -> Durchbruch"] = (en, -dr)
    return T

if __name__ == "__main__":
    lauf("r322", ("MNQ", "BTC"), setups, seed=322, paare=True)
