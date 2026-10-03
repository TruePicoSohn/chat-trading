# Runde 332 (Nacht-Zyklus 25): ANCHORED VWAP (AVWAP, Brian Shannon u. a.) - VWAP ab Ankerpunkten ueber mehrere Tage, nur Vergangenheit:
# Anker: Wochenbeginn, Monatsbeginn, Jahresbeginn, letzter FOMC-Tag, letzter NFP-Tag, letzter Tag mit Luecke > 1 ATR, letztes 20-Tage-Hoch, letztes 20-Tage-Tief,
# 52-Wochen-Hoch, 52-Wochen-Tief, Vortag (Sitzungsbeginn gestern). Tages-AVWAP (aus Tageskerzen typischer Preis x Volumen bis gestern) + heutiger Verlauf bis zur Minute.
# Setups: Eroeffnung ueber/unter AVWAP (mitgehen), erster Test von oben/unten -> Abprallen / Durchbruch. MNQ (RTH) und BTC (UTC-Tag).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import kalender, warnings; warnings.filterwarnings("ignore")

def setups(X):
    O, H, L, C, V = X["O"], X["H"], X["L"], X["C"], X["V"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]; T = {}
    dt = X["datum"]; tag = dt.strftime("%Y-%m-%d").to_numpy(); a = np.nan_to_num(D.atr.to_numpy(), nan=np.nanmedian(D.atr)); sgn = lambda x: np.sign(np.nan_to_num(x)).astype(int)
    lo0 = 0 if X["raster"] == "utc" else 0
    tp = (H + L + C) / 3; pv_tag = np.nansum(tp * V, 1); v_tag = np.nansum(V, 1)                       # ganze Sitzung (inkl. Nacht) je Tag
    cpv = np.cumsum(pv_tag); cv = np.cumsum(v_tag)
    def anker_index(maske):        # letzter Anker-Tag VOR heute (Index), -1 wenn keiner
        idx = np.where(maske, np.arange(S), -1); return pd.Series(idx).replace(-1, np.nan).ffill().shift(1).fillna(-1).astype(int).to_numpy()
    wk = dt.to_period("W").to_numpy(); mo = dt.to_period("M").to_numpy(); yr = dt.year.to_numpy()
    gap = (D.ro - D.c.shift(1)).abs().to_numpy() / a
    hh20 = (D.h >= D.h.rolling(20).max()).to_numpy(); ll20 = (D.l <= D.l.rolling(20).min()).to_numpy()
    hh52 = (D.h >= D.h.rolling(250, min_periods=60).max()).to_numpy(); ll52 = (D.l <= D.l.rolling(250, min_periods=60).min()).to_numpy()
    ANK = {"Wochenbeginn": np.r_[True, wk[1:] != wk[:-1]], "Monatsbeginn": np.r_[True, mo[1:] != mo[:-1]], "Jahresbeginn": np.r_[True, yr[1:] != yr[:-1]],
           "letzter FOMC-Tag": np.isin(tag, sorted(kalender.FOMC)), "letzter NFP-Tag": np.isin(tag, sorted(kalender.NFP)), "letzter Luecken-Tag (>1 ATR)": gap > 1,
           "letztes 20-Tage-Hoch": hh20, "letztes 20-Tage-Tief": ll20, "52-Wochen-Hoch": hh52, "52-Wochen-Tief": ll52, "Vortag": np.ones(S, bool)}
    cumv_m = np.cumsum(np.nan_to_num(V), 1); cumpv_m = np.cumsum(np.nan_to_num(tp * V), 1)
    for an, mk_ in ANK.items():
        ai = anker_index(mk_)
        if an in ("Wochenbeginn", "Monatsbeginn", "Jahresbeginn"):                       # Anker = Beginn der laufenden Periode (kann heute sein)
            ai = np.array([k if mk_[k] else ai[k] for k in range(S)])
        ok = ai >= 0
        base_pv = np.where(ok, cpv[np.maximum(ai, 0)] - pv_tag[np.maximum(ai, 0)], np.nan) - np.r_[0, cpv[:-1]] * 0      # Summe ab Anker-Tag
        pv_bis_gestern = np.r_[0, cpv[:-1]] - np.where(ok, cpv[np.maximum(ai, 0)] - pv_tag[np.maximum(ai, 0)], np.nan)
        v_bis_gestern = np.r_[0, cv[:-1]] - np.where(ok, cv[np.maximum(ai, 0)] - v_tag[np.maximum(ai, 0)], np.nan)
        heute = np.arange(S) == ai                                                           # Anker ist heute -> nur heutige Minuten
        pv_b = np.where(heute, 0, pv_bis_gestern); v_b = np.where(heute, 0, v_bis_gestern)
        av = (pv_b[:, None] + cumpv_m) / np.maximum(v_b[:, None] + cumv_m, 1e-9)            # AVWAP je Minute (inkl. dieser Minute)
        av = np.where(ok[:, None], av, np.nan)
        lag = np.roll(av, 1, 1); lag[:, 0] = np.nan                                          # AVWAP bis zur VORIGEN Minute (Level vor dem Test)
        auf = C[:, r0 - 1] > lag[:, r0] if r0 > 0 else C[:, 0] > lag[:, 1]
        st = r0 if r0 > 0 else 1
        T[f"AVWAP {an}: Eroeffnung darueber/darunter -> mitgehen"] = (np.where(ok, st, -1), np.where(ok, np.where(auf, 1, -1), 0))
        t_o = erste((L <= lag) & auf[:, None], st + 1, e - 30); t_u = erste((H >= lag) & ~auf[:, None], st + 1, e - 30)
        ein = np.where(auf, t_o, t_u)
        T[f"AVWAP {an}: erster Test -> Abprallen"] = (ein, np.where(ein >= 0, np.where(auf, 1, -1), 0))
        T[f"AVWAP {an}: erster Test -> Durchbruch"] = (ein, np.where(ein >= 0, np.where(auf, -1, 1), 0))
        d_ = (C[:, st] - lag[:, st]) / a
        T[f"AVWAP {an}: weit entfernt (>1 ATR) -> zurueck"] = (np.where(abs(np.nan_to_num(d_)) > 1, st, -1), np.where(abs(np.nan_to_num(d_)) > 1, -sgn(d_), 0))
    return T

if __name__ == "__main__":
    lauf("r332", ("MNQ", "BTC"), setups, seed=332, paare=True)
