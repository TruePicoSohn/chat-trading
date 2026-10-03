# Runde 305 (Nacht-Zyklus 2): ~120 neue Setups je Markt aus NEUEN Quellen/Methoden:
#  A Intermarket: ES, Gold (MGC), Oel (MCL), BTC -> MNQ | ETH, SOL, MNQ, ES, Gold -> BTC (Richtung Uebernacht / erste 15 / 30 Min / Vortag, mitgehen + faden, Nachzuegler-Aufholen)
#  B Gelernte Saisonalitaet (walk-forward: Stunde der Sitzung + Wochentag, Vorzeichen nur aus FRUEHEREN Jahren)
#  C Maschinelles Lernen walk-forward (Logit, Random Forest, Gradient Boosting, kNN; je Jahr nur auf frueheren Jahren trainiert) zu 3 Entscheidungszeiten
#  D Andrea-Unger-Methode: 3 Basis-Ausbrueche x 10 Tagesmuster als Setup-Bedingung
# Kreuz und quer wie r304 (allein, Tagesfilter, Regime, Paare). Muenze als Kontrolle.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

QUELLEN = {"MNQ": ("ES", "MGC", "MCL", "BTC"), "BTC": ("ETH", "SOL", "MNQ", "ES", "MGC")}

def setups(X):
    O, H, L, C, V = X["O"], X["H"], X["L"], X["C"], X["V"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
    a = D.atr.to_numpy(); pc = D.c.shift(1).to_numpy(); ph, pl = D.h.shift(1).to_numpy(), D.l.shift(1).to_numpy(); ro = D.ro.to_numpy(); T = {}
    def bruch(hoch, tief, lo, hi):
        up = erste(C > hoch[:, None], lo, hi); dn = erste(C < tief[:, None], lo, hi)
        ent = np.where((up >= 0) & ((dn < 0) | (up <= dn)), up, np.where(dn >= 0, dn, -1)); return ent, np.where(ent < 0, 0, np.where(ent == up, 1, -1))
    lr = lambda A, i0, i1: np.log(A[:, i1 - 1] / A[:, i0]) * 1e4          # Rendite in Bp zwischen Minute i0 und i1-1
    ziel_on = lr(C, X["on"][0], r0); ziel_15 = lr(C, r0, r0 + 15); ziel_30 = lr(C, r0, r0 + 30)
    # ---------------- A Intermarket
    IM = {}
    for q in QUELLEN[X["mk"]]:
        Xq = matrizen(q, X["raster"]); A, ok = ausrichten(X, Xq); Cq = A["C"]
        qd = pd.Series(Xq["D"].c.to_numpy(), index=Xq["D"].index)
        pos = pd.Index(Xq["datum"]).get_indexer(X["datum"]); vt = np.full(S, np.nan); qr = np.log(qd / qd.shift(1)).to_numpy(); vt[pos >= 0] = np.r_[np.nan, qr[:-1]][pos[pos >= 0]]   # Vortag der Quelle
        W = {"Uebernacht": (lr(Cq, X["on"][0], r0), r0), "erste 15 Min": (lr(Cq, r0, r0 + 15), r0 + 15), "erste 30 Min": (lr(Cq, r0, r0 + 30), r0 + 30), "Vortag": (vt, r0)}
        for wn, (rq, ein) in W.items():
            sg = np.sign(np.nan_to_num(rq)).astype(int); has = sg != 0
            T[f"{q} {wn} -> mitgehen"] = (np.where(has, ein, -1), sg); T[f"{q} {wn} -> faden"] = (np.where(has, ein, -1), -sg)
            IM[(q, wn)] = rq
        # Nachzuegler: Quelle bewegt sich staerker (in ATR-Einheiten der Rendite) als Ziel in den ersten 30 Min -> Ziel holt auf
        zq = (rq_ := IM[(q, "erste 30 Min")]) / (np.nanstd(rq_) + 1e-9) - ziel_30 / (np.nanstd(ziel_30) + 1e-9)
        T[f"{q} Nachzuegler-Aufholen 10:00"] = (np.where(abs(np.nan_to_num(zq)) > 1, r0 + 30, -1), np.sign(np.nan_to_num(zq)).astype(int))
        T[f"{q} Nachzuegler faden 10:00"] = (np.where(abs(np.nan_to_num(zq)) > 1, r0 + 30, -1), -np.sign(np.nan_to_num(zq)).astype(int))
    if X["mk"] == "MNQ":
        g, o_ = IM[("MGC", "Uebernacht")], ziel_on
        ro_ = (np.nan_to_num(g) > 0) & (o_ < 0); rn = (np.nan_to_num(g) < 0) & (o_ > 0)
        T["Risk-off (Gold hoch, MNQ runter ueber Nacht) -> short"] = (np.where(ro_ | rn, r0, -1), np.where(ro_, -1, np.where(rn, 1, 0)))
        bt = np.nan_to_num(IM[("BTC", "Uebernacht")]); T["BTC-Uebernacht stark (>2 %) -> MNQ mit"] = (np.where(abs(bt) > 200, r0, -1), np.sign(bt).astype(int))
        es = np.nan_to_num(IM[("ES", "erste 30 Min")]); dv = np.sign(es) != np.sign(ziel_30)
        T["MNQ/ES-Divergenz 10:00 -> ES-Richtung"] = (np.where(dv & (es != 0), r0 + 30, -1), np.sign(es).astype(int))
    else:
        nq = np.nan_to_num(IM[("MNQ", "Vortag")]); T["MNQ-Vortag stark (>1,5 %) -> BTC mit"] = (np.where(abs(nq) > 0.015, r0, -1), np.sign(nq).astype(int))
        et = np.nan_to_num(IM[("ETH", "Uebernacht")]); bt = ziel_on; dv = np.sign(et) != np.sign(bt)
        T["ETH/BTC-Divergenz -> ETH-Richtung"] = (np.where(dv & (et != 0), r0, -1), np.sign(et).astype(int))
    # ---------------- B Gelernte Saisonalitaet (expandierend, nur fruehere Jahre)
    jahr = X["jahr"]; jahre = np.unique(jahr)
    def gelernt(rv, n_min=150):
        sg = np.zeros(S, int)
        for y in jahre:
            alt = (jahr < y) & np.isfinite(rv)
            if alt.sum() < n_min: continue
            sg[jahr == y] = int(np.sign(np.nanmean(rv[alt])))
        return sg
    stunden = range(0, e - 60, 60)
    for h0 in stunden:
        rv = np.log(C[:, h0 + 59] / C[:, h0]) * 1e4 if h0 > 0 else np.log(C[:, 59] / O[:, 0]) * 1e4
        sg = gelernt(rv); lab = f"{((h0 + (1080 if X['raster'] == 'ny' else 0)) // 60) % 24:02d}:00"
        T[f"Saison Stunde {lab} (gelernt)"] = (np.where(sg != 0, h0, -1), sg)
    wd = X["datum"].dayofweek.to_numpy(); rest = np.log(C[:, e - 1] / C[:, r0]) * 1e4
    for w in range(5):
        rv = np.where(wd == w, rest, np.nan); sg = gelernt(rv, 40); T[f"Saison Wochentag {w} (gelernt)"] = (np.where((wd == w) & (sg != 0), r0, -1), sg)
    # ---------------- C Maschinelles Lernen walk-forward
    from sklearn.linear_model import LogisticRegression; from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier; from sklearn.neighbors import KNeighborsClassifier
    from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
    cs = D.c; basis = np.c_[np.log(cs / cs.shift(1)).shift(1), np.log(cs / cs.shift(5)).shift(1), np.log(cs / cs.shift(20)).shift(1),
                           ((D.h - D.l).rolling(5).mean() / (D.h - D.l).rolling(20).mean()).shift(1), (ro - pc) / a, (H[:, X["on"][0]:r0].max(1) - L[:, X["on"][0]:r0].min(1)) / a,
                           (cs.shift(1) - cs.rolling(20).mean().shift(1)) / D.atr, (cs.shift(1) - cs.rolling(50).mean().shift(1)) / D.atr, wd,
                           pd.Series(__import__("talib").RSI(cs.to_numpy(), 14)).shift(1).to_numpy()]
    basis = np.c_[basis, np.column_stack([np.nan_to_num(IM[(q, "Uebernacht")]) for q in QUELLEN[X["mk"]]])]
    tp = (H + L + C) / 3; vv = np.where(j >= r0, V + 1e-9, 0); cv = np.cumsum(vv, 1); vwap = np.cumsum(tp * vv, 1) / np.maximum(cv, 1e-9)
    modelle = {"Logit": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.5, max_iter=500)), "Random Forest": lambda: RandomForestClassifier(200, max_depth=4, min_samples_leaf=20, random_state=0, n_jobs=-1),
               "Gradient Boosting": lambda: HistGradientBoostingClassifier(max_depth=3, max_iter=150, learning_rate=0.05, random_state=0), "kNN": lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(50))}
    for zt, zn in ((r0, "Eroeffnung"), (r0 + 30, "+30 Min"), (r0 + 240, "+4 Std")):
        Fm = np.c_[basis, (np.log(C[:, zt] / C[:, r0]) * 1e4 / (a / pc * 1e4 + 1e-9)) if zt > r0 else np.zeros(S), (C[:, zt] - vwap[:, zt]) / a if zt > r0 else np.zeros(S)]
        y = (C[:, e - 1] > C[:, zt]).astype(int); okf = np.isfinite(Fm).all(1)
        for mn, mk_ in modelle.items():
            p = np.full(S, np.nan)
            for yr in jahre:
                tr = okf & (jahr < yr); te = okf & (jahr == yr)
                if tr.sum() < 200 or te.sum() == 0: continue
                m_ = mk_().fit(Fm[tr], y[tr]); p[te] = m_.predict_proba(Fm[te])[:, 1]
            sg = np.where(np.isnan(p), 0, np.where(p > 0.5, 1, -1)); T[f"ML {mn} {zn}"] = (np.where(sg != 0, zt, -1), sg)
            sk = np.where(np.isnan(p), 0, np.where(p > 0.56, 1, np.where(p < 0.44, -1, 0))); T[f"ML {mn} {zn} nur sicher"] = (np.where(sk != 0, zt, -1), sk)
    # ---------------- D Unger: Basis-Ausbrueche x Tagesmuster
    o_, h_, l_, c_ = D.o, D.h, D.l, D.c; rg = h_ - l_
    MU = {"Vortag gruen": (c_ > o_), "Vortag rot": (c_ < o_), "Vortag schmal (< 5T-Mittel)": rg < rg.rolling(5).mean(), "Vortag weit (> 5T-Mittel)": rg > rg.rolling(5).mean(),
          "Vortag Innentag": (h_ < h_.shift(1)) & (l_ > l_.shift(1)), "Vortag Aussentag": (h_ > h_.shift(1)) & (l_ < l_.shift(1)),
          "Vortag Schluss oberes Drittel": (c_ - l_) > 2 / 3 * rg, "Vortag Schluss unteres Drittel": (c_ - l_) < 1 / 3 * rg,
          "2 Tage hoeherer Schluss": (c_ > c_.shift(1)) & (c_.shift(1) > c_.shift(2)), "2 Tage tieferer Schluss": (c_ < c_.shift(1)) & (c_.shift(1) < c_.shift(2))}
    MU = {k: v.shift(1).fillna(False).to_numpy(bool) for k, v in MU.items()}
    b2h, b2l = H[:, r0:r0 + 120].max(1), L[:, r0:r0 + 120].min(1); b3h, b3l = H[:, r0:r0 + 180].max(1), L[:, r0:r0 + 180].min(1)
    BAS = {"Vortages-Hoch/Tief-Ausbruch": bruch(ph, pl, r0, e - 30), "2-Std-Spanne-Ausbruch": bruch(b2h, b2l, r0 + 120, e - 30), "3-Std-Spanne-Ausbruch": bruch(b3h, b3l, r0 + 180, e - 30)}
    for bn, (be, bd) in BAS.items():
        T[f"Unger {bn}"] = (be, bd)
        for mn, mm in MU.items(): T[f"Unger {bn} | {mn}"] = (np.where(mm, be, -1), np.where(mm, bd, 0))
    return T

if __name__ == "__main__":
    lauf("r305", ("MNQ", "BTC"), setups, seed=305)
