# Runde 375: Kann man VORHERSAGEN, welche Welle weiterlaeuft? (Nutzer: "ich will die Trades irgendwie nehmen koennen")
# r374: Wellenlaenge im Schnitt = 2T (Zufallsweg) -> blindes Mitgehen = 0. Jetzt: Merkmale im Moment der Bestaetigung (Kurs T vom Extrem weg) -> Modell (nur Lernen) waehlt Wellen.
# Handel: Einstieg Stop bei Bestaetigung (+1 Tick Schlupf), Ausstieg bei Bestaetigung der Gegenwelle (Extrem - T, -1 Tick), Gebuehr 0,5 Pkt -> netto = L - 2T - 1.
# Merkmale: Delta in der Bestaetigungsstrecke, Sekunden fuer T (Tempo), Volumen, Laenge der Vorwelle, Laenge der Vor-Vorwelle (gleiche Richtung), VWAP-Abstand, EMA20/50,
#   Minute, Abstand Sitzungs-Hoch/Tief, Tagesspanne, Kaufdruck 60 s, gleichgerichtete Wellen in Folge (hoeheres Hoch/tieferes Tief).
import sys; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
@numba.njit
def wellen(px, T):
    # je Welle: Bestaetigungs-Index, Richtung, Startpreis(Swing), Laenge L (Swing -> Extrem)
    out = np.empty((len(px) // 2 + 5, 4)); k = 0; ri = 0; ext = px[0]; start = px[0]; ib = 0
    for i in range(len(px)):
        p = px[i]
        if ri >= 0 and p > ext: ext = p
        if ri <= 0 and p < ext: ext = p
        if ri == 0:
            if p >= start + T: ri = 1; ext = p; ib = i
            elif p <= start - T: ri = -1; ext = p; ib = i
        elif ri == 1 and p <= ext - T:
            out[k, 0] = ib; out[k, 1] = 1; out[k, 2] = start; out[k, 3] = ext - start; k += 1; start = ext; ri = -1; ext = p; ib = i
        elif ri == -1 and p >= ext + T:
            out[k, 0] = ib; out[k, 1] = -1; out[k, 2] = start; out[k, 3] = start - ext; k += 1; start = ext; ri = 1; ext = p; ib = i
    return out[:k]
NAMEN = ["delta_T", "sek_fuer_T", "vol_T", "vorwelle", "vorvorwelle", "vwap", "ema20", "ema50", "minute", "abst_extrem", "spanne", "druck60", "hoeher_hoch"]
def merk(W, px, ts, T_, Td):
    cd, cv, vw, mi = Td["cd"], Td["cv"], Td["vw"], Td["mi"]; F = []
    runmax = np.maximum.accumulate(px); runmin = np.minimum.accumulate(px)
    # Beginn der Bestaetigungsstrecke: letzter Tick am Startpreis vor Bestaetigung ~ Index der Vorwellen-Bestaetigung (grob: Swing-Zeitpunkt unbekannt -> Index, wo Kurs zuletzt = start)
    for k in range(len(W)):
        ib = int(W[k, 0]); d = W[k, 1]; st = W[k, 2]
        j0 = int(W[k - 1, 0]) if k > 0 else 0
        seg = px[j0:ib + 1]; js = j0 + (int(np.argmax(seg)) if d == -1 else int(np.argmin(seg)))   # Swing-Index
        i60 = np.searchsorted(ts, ts[ib] - 60000); m = mi[ib]
        vm = Td["e20"].get(m - 1, np.nan); vm50 = Td["e50"].get(m - 1, np.nan)
        vor = W[k - 1, 3] if k > 0 else np.nan; vorvor = W[k - 2, 3] if k > 1 else np.nan
        hh = (st > W[k - 2, 2]) * 1.0 if (k > 1 and d == -1) else ((st < W[k - 2, 2]) * 1.0 if (k > 1 and d == 1) else np.nan)  # Swing hoeher (bei Abwaertswelle) / tiefer
        F.append([d * (cd[ib] - cd[js]), (ts[ib] - ts[js]) / 1000, cv[ib] - cv[js], vor / T_, vorvor / T_, d * (px[ib] - vw[ib]) / T_, d * (px[ib] - vm) / T_, d * (px[ib] - vm50) / T_, m,
                  ((runmax[ib] - px[ib]) if d == 1 else (px[ib] - runmin[ib])) / T_, (runmax[ib] - runmin[ib]) / T_, d * (cd[ib] - cd[i60]) / max(cv[ib] - cv[i60], 1), hh])
    return np.array(F)
def sitzung(sn):
    Z = []; liste = []
    for di, (tg, px, ts, sz, sg, ts0, te, vor) in enumerate(tage(sn)):
        liste.append(tg); Td = tagesdaten(px, ts, sz, sg, ts0); Td["e20"] = Td["e20"].to_dict(); Td["e50"] = Td["e50"].to_dict()
        for T in (10.0, 15.0, 20.0):
            W = wellen(px, T)
            W = W[ts[W[:, 0].astype(int)] < te]
            if len(W) < 3: continue
            F = merk(W, px, ts, T, Td); netto = (W[:, 3] - 2 * T - 1.0) * 2
            Z.append(np.column_stack([np.full(len(W), T), np.full(len(W), di), netto, ts[W[:, 0].astype(int)], F]))
    np.savez_compressed(f"nacht/r370_daten/r375_{sn}.npz", A=np.concatenate(Z), tage=np.array(liste)); print(sn, len(liste), flush=True)
if __name__ == "__main__":
    import multiprocessing as mp
    if not all(os.path.exists(f"nacht/r370_daten/r375_{sn}.npz") for sn in SITZ):
        with mp.Pool(4) as pool: pool.map(sitzung, list(SITZ))
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    pd.set_option("display.width", 300); pd.set_option("display.max_columns", 30)
    def pf(v): v = np.asarray(v); return round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2) if len(v) else np.nan
    rows = []; GEW = {}
    for sn in SITZ:
        z = np.load(f"nacht/r370_daten/r375_{sn}.npz"); A = z["A"]; nT = len(z["tage"]); nL = int(nT * 2 / 3)
        for T in (10.0, 15.0, 20.0):
            B = A[A[:, 0] == T]; L = B[:, 1] < nL; v = B[:, 2]; X = np.nan_to_num(B[:, 4:]); y = (v > 0).astype(int)
            sc = StandardScaler().fit(X[L]); lr = LogisticRegression(C=0.05, max_iter=3000).fit(sc.transform(X[L]), y[L]); s1 = lr.predict_proba(sc.transform(X))[:, 1]
            gb = HistGradientBoostingRegressor(max_depth=3, min_samples_leaf=300, learning_rate=0.04, max_iter=150, l2_regularization=1.0).fit(X[L], v[L]); s2 = gb.predict(X)
            GEW[f"{sn} T{int(T)}"] = pd.Series(lr.coef_[0], index=NAMEN).round(2)
            base = dict(Sitzung=sn, T=int(T))
            rows.append({**base, "Auswahl": "alle Wellen", "TpT_L": round(L.sum() / nL, 1), "WR_L": round((v[L] > 0).mean() * 100), "PF_L": pf(v[L]), "TpT_T": round((~L).sum() / (nT - nL), 1), "WR_T": round((v[~L] > 0).mean() * 100), "PF_T": pf(v[~L]), "PnL_T": round(v[~L].sum() / (nT - nL), 1)})
            for nm, s in (("Logistisch", s1), ("Boosting", s2)):
                for keep in (0.1, 0.25, 0.5):
                    th = np.quantile(s[L], 1 - keep); m = s >= th
                    rows.append({**base, "Auswahl": f"{nm} beste {int(keep * 100)} %", "TpT_L": round((m & L).sum() / nL, 1), "WR_L": round((v[m & L] > 0).mean() * 100), "PF_L": pf(v[m & L]),
                                 "TpT_T": round((m & ~L).sum() / (nT - nL), 1), "WR_T": round((v[m & ~L] > 0).mean() * 100), "PF_T": pf(v[m & ~L]), "PnL_T": round(v[m & ~L].sum() / (nT - nL), 1)})
    R = pd.DataFrame(rows); R.to_csv("nacht/r375_wellen_modell.csv", index=False)
    print(R.to_string(index=False)); print("\nGewichte (logistisch, + = Welle laeuft eher weiter):"); print(pd.DataFrame(GEW).to_string())
