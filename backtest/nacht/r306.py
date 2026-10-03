# Runde 306 (Nacht-Zyklus 3): VOLUMEN, ORDERFLUSS, UEBERNACHT-DRIFT - ~100 Setups je Markt
#  MNQ (5 Jahre, nur Kerzen): relatives Volumen (RVOL) zur gleichen Uhrzeit, Volumen-Spitzen, Preis/Volumen-Divergenz, Delta-Naeherung (Schlusslage x Volumen),
#      Volumen-Unsicherheits-Kennzahl (MDPI 2026: erste 30 Min / vorige Intervalle) + Intraday-Momentum, NY-Fed "Overnight Drift" (Boyarchenko et al.: nach
#      Verkaufsdruck am Schluss steigt der Kurs ueber Nacht, v. a. zur Europa-Eroeffnung 02:00-03:00 ET).
#  BTC (5 Jahre ECHTE Taker-Kauf/Verkauf-Volumen): CVD 1h/4h/24h mitgehen/faden, CVD-Preis-Divergenz, Taker-Quote-Extreme, Absorption, Volumen-Spitzen,
#      Viertelstunden-Fluss; dazu Halten 1-3 Tage (Kosten!).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")

def setups(X):
    O, H, L, C, V = X["O"], X["H"], X["L"], X["C"], X["V"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
    a = D.atr.to_numpy(); ro = D.ro.to_numpy(); jahr = X["jahr"]; T = {}
    krypto = X["raster"] == "utc"
    def erst2(u, d_):
        ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
    sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    # Delta: echt (Krypto) oder Naeherung ueber Schlusslage in der Kerze (MNQ)
    if krypto: DL = X["B"] - X["SE"]
    else: DL = V * np.where(H > L, (2 * C - H - L) / np.maximum(H - L, 1e-9), 0)
    # Volumen-Profil je Minute: Mittel der letzten 20 Sitzungen (nur Vergangenheit)
    Vm = pd.DataFrame(V).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    cumV = lambda lo, hi: V[:, lo:hi].sum(1); cumVm = lambda lo, hi: Vm[:, lo:hi].sum(1)
    # ---------------- RVOL
    for mins in (5, 15, 30):
        rv = cumV(r0, r0 + mins) / (cumVm(r0, r0 + mins) + 1e-9); dirm = sgn(C[:, r0 + mins - 1] - ro)
        for lo_, hi_, lab in ((1.5, 99, "hoch (>1,5)"), (0, 0.8, "niedrig (<0,8)")):
            m = (rv > lo_) & (rv < hi_)
            T[f"RVOL {mins} Min {lab} -> Richtung mitgehen"] = (np.where(m, r0 + mins, -1), np.where(m, dirm, 0))
            T[f"RVOL {mins} Min {lab} -> Richtung faden"] = (np.where(m, r0 + mins, -1), np.where(m, -dirm, 0))
        bh, bl = H[:, r0:r0 + mins].max(1), L[:, r0:r0 + mins].min(1)
        u = erste(C > bh[:, None], r0 + mins, e - 30); d_ = erste(C < bl[:, None], r0 + mins, e - 30); en, dr = erst2(u, d_)
        T[f"ORB {mins} nur bei RVOL > 1,2"] = (np.where(rv > 1.2, en, -1), np.where(rv > 1.2, dr, 0))
        T[f"ORB {mins} nur bei RVOL < 0,9"] = (np.where(rv < 0.9, en, -1), np.where(rv < 0.9, dr, 0))
    # ---------------- Volumen-Spitzen (Minute > k x Mittel derselben Minute)
    for k in (3, 5):
        sp = (V > k * Vm) & (Vm > 0); i_ = erste(sp, r0 + 5, e - 30); d0 = np.where(i_ >= 0, sgn(C[np.arange(S), np.maximum(i_, 0)] - O[np.arange(S), np.maximum(i_, 0)]), 0)
        T[f"Volumen-Spitze {k}x -> mitgehen"] = (i_, d0); T[f"Volumen-Spitze {k}x -> faden"] = (i_, -d0)
    # Klimax: Spitze am bisherigen Tageshoch/-tief -> faden
    runH = np.maximum.accumulate(np.where(j >= r0, H, -np.inf), 1); runL = np.minimum.accumulate(np.where(j >= r0, L, np.inf), 1)
    sp3 = (V > 3 * Vm) & (Vm > 0)
    kh = erste(sp3 & (H >= runH), r0 + 30, e - 30); kl = erste(sp3 & (L <= runL), r0 + 30, e - 30); en, dr = erst2(kl, kh)
    T["Volumen-Klimax am Tagesextrem -> Umkehr"] = (en, dr)
    # Absorption: hohes Volumen, kleine Spanne (Minute) -> Richtung des Gegen-Deltas
    rgm = pd.DataFrame(H - L).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    ab = (V > 3 * Vm) & ((H - L) < 0.5 * rgm) & (Vm > 0); ia = erste(ab, r0 + 5, e - 30)
    T["Absorption (viel Volumen, kleine Kerze) -> gegen Delta"] = (ia, np.where(ia >= 0, -sgn(DL[np.arange(S), np.maximum(ia, 0)]), 0))
    T["Absorption -> mit Delta"] = (ia, np.where(ia >= 0, sgn(DL[np.arange(S), np.maximum(ia, 0)]), 0))
    # ---------------- Preis/Volumen- und Preis/Delta-Divergenz (neues Tageshoch, aber Delta seit Start faellt)
    cd = np.cumsum(np.where(j >= r0, DL, 0), 1); cdmax = np.maximum.accumulate(np.where(j >= r0, cd, -np.inf), 1); cdmin = np.minimum.accumulate(np.where(j >= r0, cd, np.inf), 1)
    neuH = (H >= runH) & (j >= r0 + 30); neuL = (L <= runL) & (j >= r0 + 30)
    dvs = erste(neuH & (cd < cdmax - 0.3 * np.abs(cdmax)), r0 + 30, e - 30); dvl = erste(neuL & (cd > cdmin + 0.3 * np.abs(cdmin)), r0 + 30, e - 30)
    T["Delta-Divergenz am Tagesextrem -> Umkehr"] = erst2(dvl, dvs)
    vh = pd.DataFrame(V).rolling(30, min_periods=10).mean().to_numpy(); vh0 = np.where(j >= r0 + 60, vh, np.nan)
    pvs = erste(neuH & (vh < 0.7 * Vm.mean(1)[:, None]), r0 + 60, e - 30); pvl = erste(neuL & (vh < 0.7 * Vm.mean(1)[:, None]), r0 + 60, e - 30)
    T["Neues Tagesextrem bei schwachem Volumen -> Umkehr"] = erst2(pvl, pvs)
    # ---------------- Delta / CVD Fenster (mitgehen/faden)
    for lab, lo_, hi_ in (("erste 15 Min", r0, r0 + 15), ("erste 30 Min", r0, r0 + 30), ("letzte Stunde vor Start", r0 - 60, r0), ("4 Std vor Start", r0 - 240, r0), ("Uebernacht", X["on"][0], r0)):
        dsum = DL[:, lo_:hi_].sum(1); vsum = V[:, lo_:hi_].sum(1) + 1e-9; q = dsum / vsum
        m = abs(q) > np.nanpercentile(abs(q[X["per"] == 0]), 70)
        T[f"Delta {lab} -> mitgehen"] = (np.where(dsum != 0, hi_, -1), sgn(dsum)); T[f"Delta {lab} -> faden"] = (np.where(dsum != 0, hi_, -1), -sgn(dsum))
        T[f"Delta {lab} extrem (Top 30 %) -> mitgehen"] = (np.where(m, hi_, -1), np.where(m, sgn(dsum), 0)); T[f"Delta {lab} extrem -> faden"] = (np.where(m, hi_, -1), np.where(m, -sgn(dsum), 0))
        pr = C[:, hi_ - 1] - O[:, lo_]; dv = sgn(pr) * sgn(dsum) < 0
        T[f"Delta/Preis-Divergenz {lab} -> Delta-Richtung"] = (np.where(dv, hi_, -1), np.where(dv, sgn(dsum), 0))
    # ---------------- Volumen-Unsicherheit (MDPI 2026) + Intraday-Momentum (erste 30 Min -> letzte 30 Min)
    unsich = cumV(r0, r0 + 30) / (cumVm(r0, r0 + 30) * 1 + 1e-9); f30 = sgn(C[:, r0 + 29] - D.c.shift(1).to_numpy() if not krypto else C[:, r0 + 29] - ro)
    T["Intraday-Momentum: erste 30 Min -> letzte 30 Min"] = (np.full(S, e - 31), f30)
    T["Intraday-Momentum nur hohe Unsicherheit"] = (np.where(unsich > 1.2, e - 31, -1), np.where(unsich > 1.2, f30, 0))
    T["Intraday-Momentum nur niedrige Unsicherheit"] = (np.where(unsich < 0.9, e - 31, -1), np.where(unsich < 0.9, f30, 0))
    # ---------------- Uebernacht-Drift (NY Fed) - Einstieg in der Nacht, Ausstieg am Sitzungsende ODER per 60-Min-/Stop-Varianten
    if not krypto:
        letzt30 = D.c.shift(0)  # Platzhalter
        dl_close = pd.Series(DL[:, e - 30:e].sum(1)).shift(1).to_numpy()     # Delta-Naeherung letzte 30 Min VORTAG
        vtag = sgn(D.c.shift(1) - D.o.shift(1))
        for ein, lab in ((0, "18:00"), (420, "01:00"), (480, "02:00"), (540, "03:00")):
            T[f"Uebernacht-Drift long ab {lab}"] = (np.full(S, ein), np.ones(S, int))
            T[f"Uebernacht-Drift long ab {lab} nach Verkaufsdruck am Vortagsschluss"] = (np.where(dl_close < 0, ein, -1), np.where(dl_close < 0, 1, 0))
            T[f"Uebernacht-Drift long ab {lab} nach rotem Vortag"] = (np.where(vtag < 0, ein, -1), np.where(vtag < 0, 1, 0))
            T[f"Uebernacht: Vortagsschluss-Delta faden ab {lab}"] = (np.where(dl_close != 0, ein, -1), -sgn(dl_close))
    else:
        # Krypto: Fluss-Spezialitaeten (echte Taker-Daten)
        tq = X["B"] / (X["B"] + X["SE"] + 1e-9)
        for lab, lo_, hi_ in (("24h", 0, M), ("13:30-Fenster 4h", r0 - 240, r0)):
            q = (X["B"][:, lo_:hi_].sum(1) / (V[:, lo_:hi_].sum(1) + 1e-9)) if hi_ <= M else None
            if lab == "24h":
                q = pd.Series(X["B"].sum(1) / (V.sum(1) + 1e-9)).shift(1).to_numpy()   # Vortag
                lab = "Vortag"; ein = 0
            else: ein = r0
            z = (q - pd.Series(q).rolling(60, min_periods=20).mean().shift(1).to_numpy()) / (pd.Series(q).rolling(60, min_periods=20).std().shift(1).to_numpy() + 1e-9)
            for th in (1.0, 2.0):
                m = abs(z) > th
                T[f"Taker-Quote {lab} z>{th} -> mitgehen"] = (np.where(m, ein, -1), np.where(m, sgn(z), 0)); T[f"Taker-Quote {lab} z>{th} -> faden"] = (np.where(m, ein, -1), np.where(m, -sgn(z), 0))
        cvd_d = pd.Series(DL.sum(1)); pr_d = pd.Series(np.log(C[:, -1] / O[:, 0]))
        for n in (3, 7):
            cv = cvd_d.rolling(n).sum().shift(1).to_numpy(); pv = pr_d.rolling(n).sum().shift(1).to_numpy(); dv = sgn(cv) * sgn(pv) < 0
            T[f"CVD {n} Tage -> mitgehen"] = (np.where(cv != 0, 0, -1), sgn(cv)); T[f"CVD {n} Tage -> faden"] = (np.where(cv != 0, 0, -1), -sgn(cv))
            T[f"CVD/Preis-Divergenz {n} Tage -> CVD-Richtung"] = (np.where(dv, 0, -1), np.where(dv, sgn(cv), 0))
        q15 = np.zeros((S, M)); q15[:, ::15] = DL[:, ::15]
        for lab, lo_, hi_ in (("4h", r0 - 240, r0), ("12h", r0 - 720, r0)):
            s_ = q15[:, lo_:hi_].sum(1); T[f"Viertelstunden-Eroeffnungsfluss {lab} -> mitgehen"] = (np.where(s_ != 0, r0, -1), sgn(s_))
        gr = (V > 5 * Vm) & (Vm > 0); ig = erste(gr, 0, M - 60)
        T["Krypto Volumen-Spitze 5x (ganzer Tag) -> mit Delta"] = (ig, np.where(ig >= 0, sgn(DL[np.arange(S), np.maximum(ig, 0)]), 0))
        T["Krypto Volumen-Spitze 5x (ganzer Tag) -> gegen Delta"] = (ig, np.where(ig >= 0, -sgn(DL[np.arange(S), np.maximum(ig, 0)]), 0))
        vs = pd.Series(V.sum(1)); vz = ((vs - vs.rolling(30).mean()) / vs.rolling(30).std()).shift(1).to_numpy(); pd_ = sgn(pr_d.shift(1).to_numpy())
        T["Vortag Volumen z>2 -> Vortagesrichtung mitgehen"] = (np.where(vz > 2, 0, -1), np.where(vz > 2, pd_, 0)); T["Vortag Volumen z>2 -> faden"] = (np.where(vz > 2, 0, -1), np.where(vz > 2, -pd_, 0))
        T["Vortag Volumen sehr niedrig (z<-1) -> Vortagesrichtung"] = (np.where(vz < -1, 0, -1), np.where(vz < -1, pd_, 0))
    # ---------------- Tages-Volumen-Regime (beide)
    vs = pd.Series(V.sum(1)); vrel = (vs / vs.rolling(20).mean()).shift(1).to_numpy(); pdir = sgn(pd.Series(C[:, e - 1] - (O[:, r0] if not krypto else O[:, 0])).shift(1).to_numpy())
    T["Vortag hohes Volumen (>1,3) -> Vortagesrichtung"] = (np.where(vrel > 1.3, r0, -1), np.where(vrel > 1.3, pdir, 0))
    T["Vortag hohes Volumen (>1,3) -> gegen Vortag"] = (np.where(vrel > 1.3, r0, -1), np.where(vrel > 1.3, -pdir, 0))
    T["Vortag niedriges Volumen (<0,8) -> Vortagesrichtung"] = (np.where(vrel < 0.8, r0, -1), np.where(vrel < 0.8, pdir, 0))
    T["Vortag niedriges Volumen (<0,8) -> gegen Vortag"] = (np.where(vrel < 0.8, r0, -1), np.where(vrel < 0.8, -pdir, 0))
    # VWAP mit Volumen-Bestaetigung
    tp = (H + L + C) / 3; vv = np.where(j >= r0, V + 1e-9, 0); cv_ = np.cumsum(vv, 1); vwap = np.cumsum(tp * vv, 1) / np.maximum(cv_, 1e-9)
    ab_ = np.where(j > r0, np.sign(C - vwap), 0); kr = (ab_ != np.roll(ab_, 1, 1)) & (ab_ != 0) & (V > 2 * Vm)
    k1 = erste(kr, r0 + 15, e - 30); T["VWAP-Kreuz mit Volumen (>2x) -> mitgehen"] = (k1, np.where(k1 >= 0, ab_[np.arange(S), np.maximum(k1, 0)], 0).astype(int))
    T["VWAP-Kreuz mit Volumen -> faden"] = (k1, np.where(k1 >= 0, -ab_[np.arange(S), np.maximum(k1, 0)], 0).astype(int))
    # OBV-Trend intraday zum Mittag
    obv = np.cumsum(np.where(j >= r0, np.sign(np.diff(C, prepend=C[:, :1], axis=1)) * V, 0), 1); mid = r0 + 150
    T["Intraday-OBV bis Mittag -> mitgehen"] = (np.full(S, mid), sgn(obv[:, mid])); T["Intraday-OBV bis Mittag -> faden"] = (np.full(S, mid), -sgn(obv[:, mid]))
    return T

if __name__ == "__main__":
    lauf("r306", ("MNQ", "BTC"), setups, seed=306)
