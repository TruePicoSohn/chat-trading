# Runde 432 (Nutzer: "keine Regeln - du sagst wo es lang geht"): DIE MASCHINE ENTSCHEIDET ALLES. Fuer jede Minute schaetzt ein Gradient-Boosting-Modell den
#   NETTO-Ertrag (nach Gebuehr + Schlupf) von 6 Aktionen: Long/Short x 3 Ausstiege (Stop/Ziel/Zeit in ATR: 1/1/10, 1/2/30, 2/4/60). Handel nur, wenn die beste
#   geschaetzte Aktion > Schwelle; sonst nichts. Keine vorgegebene Regel. Merkmale: Renditen 1..60 Min (ATR-Einheiten), Volatilitaets-Verhaeltnis, Orderflow-Delta,
#   Volumen, VWAP-/Tageshoch-/Tagestief-Abstand, Kerzenform, Uhrzeit, Wochentag, BTC/ETH-Vorlauf (z), MNQ-z.
#   Walk-Forward: Training nur auf allen Vormonaten (>= 3), Vorhersage naechster Monat. Echte Fuellung (Markt +1 Tick, Stop +1 Tick, Ziel Limit 1 Tick durch).
#   Eichung: identische Pipeline auf zufaellig gemischten Kerzen (je Tag).
import sys; _s = open("nacht/r431_krypto_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
from sklearn.ensemble import HistGradientBoostingRegressor
AKT = [(d, s, z, t) for d in (1, -1) for (s, z, t) in ((1.0, 1.0, 10), (1.0, 2.0, 30), (2.0, 4.0, 60))]
@numba.njit
def ergebnis_jede_minute(O, H, L, C, tag, atr, d, sa, za, tmax):
    n = len(O); res = np.full(n, np.nan); ende = np.zeros(n, np.int64)
    for i in range(n - 1):
        if tag[i + 1] != tag[i] or atr[i] <= 0: continue
        e = O[i + 1] + d * TK; s = e - d * sa * atr[i]; z = e + d * za * atr[i]; j = i + 1
        while True:
            if (d == 1 and L[j] <= s) or (d == -1 and H[j] >= s):
                x = (min(O[j], s) if d == 1 else max(O[j], s)) - d * TK; res[i] = (x - e) * d - 0.5; break
            if j > i + 1 and ((d == 1 and H[j] >= z + TK) or (d == -1 and L[j] <= z - TK)):
                res[i] = (z - e) * d - 0.5; break
            if j - (i + 1) >= tmax or j + 1 >= n or tag[j + 1] != tag[j]:
                res[i] = (C[j] - d * TK - e) * d - 0.5; break
            j += 1
        ende[i] = j
    return res, ende
def merkmale(B, t_utc, mit_krypto=True):
    O, H, L, C, V, DL, tod, vwap = (B[k] for k in ("O", "H", "L", "C", "V", "DL", "tod", "vwap")); tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag)); a = np.where(atr > 0, atr, np.nan)
    F = {}
    for k in (1, 3, 5, 15, 30, 60):
        r = C - np.r_[np.full(k, np.nan), C[:-k]]; r[np.r_[np.ones(k, bool), tag[k:] != tag[:-k]]] = np.nan; F[f"r{k}"] = r / a
    F["vol_verh"] = atr / rolling_tag(tr_, 60, "mean", tag)
    for k in (1, 5, 15): F[f"delta{k}"] = rolling_tag(DL, k, "sum", tag) / np.maximum(rolling_tag(V, k, "sum", tag), 1)
    F["vol_rel"] = V / rolling_tag(V, 60, "mean", tag); F["vwap_ab"] = (C - vwap) / a
    hh = pd.Series(H).groupby(tag).cummax().to_numpy(); ll = pd.Series(L).groupby(tag).cummin().to_numpy()
    F["tageshoch_ab"] = (hh - C) / a; F["tagestief_ab"] = (C - ll) / a; F["tag_pos"] = (C - ll) / np.maximum(hh - ll, TK)
    F["koerper"] = (C - O) / a; F["docht_o"] = (H - np.maximum(O, C)) / a; F["docht_u"] = (np.minimum(O, C) - L) / a
    F["uhrzeit"] = tod.astype(float); F["wochentag"] = np.array([pd.Timestamp(os.path.basename(DATEN[k])[:10]).dayofweek for k in range(len(DATEN))])[tag].astype(float)
    tl = pd.Series(C).groupby(tag).transform("first").to_numpy(); F["seit_tagesbeginn"] = (C - tl) / a
    if mit_krypto:
        for an in ("btc", "eth"):
            z = krypto(an, t_utc)
            for k in (1, 5): F[f"{an}_z{k}"] = z[k]
        mz = mnq_z(B); F["mnq_z1"] = mz[1]; F["mnq_z5"] = mz[5]
    return pd.DataFrame(F).astype(np.float32), atr
def lauf(B, t_utc, name):
    O, H, L, C = B["O"], B["H"], B["L"], B["C"]; tag = B["tag"].astype(np.int64)
    X, atr = merkmale(B, t_utc); Y = []; EN = []
    for d, sa, za, tm in AKT:
        r, e = ergebnis_jede_minute(O, H, L, C, tag, atr, d, sa, za, tm); Y.append(r); EN.append(e)
    Y = np.vstack(Y).T; EN = np.vstack(EN).T
    monat = np.array([os.path.basename(DATEN[k])[:7] for k in range(len(DATEN))])[tag]; mon = sorted(set(monat)); P = np.full(Y.shape, np.nan)
    for mi in range(3, len(mon)):
        tr = np.isin(monat, mon[:mi]); te = monat == mon[mi]
        for a_ in range(len(AKT)):
            ok = tr & np.isfinite(Y[:, a_])
            m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=400, l2_regularization=1.0, random_state=0)
            m.fit(X[ok], np.clip(Y[ok, a_], -40, 40)); P[te, a_] = m.predict(X[te])
    test = np.isfinite(P).all(axis=1); tage_t = np.unique(tag[test]); nT = len(tage_t); zeilen = []
    best_a = np.where(test, np.nanargmax(np.nan_to_num(P, nan=-1e9), axis=1), -1); best_p = np.where(test, np.nanmax(np.nan_to_num(P, nan=-1e9), axis=1), -1e9)
    for thr in (0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0):
        i = 0; v = []; n = len(O)
        while i < n - 1:
            if best_p[i] > thr and np.isfinite(Y[i, best_a[i]]): v.append(Y[i, best_a[i]] * 2.0); i = EN[i, best_a[i]] + 1   # nicht ueberlappend
            else: i += 1
        v = np.array(v); zeilen.append((thr, len(v) / nT, (v > 0).mean() if len(v) else 0, pf(v), v.sum() / nT if len(v) else 0))
    R = pd.DataFrame(zeilen, columns=["Schwelle_Pkt", "Trades_Tag", "WR", "PF", "USD_Tag"])
    print(f"\n=== {name}: Walk-Forward {mon[3]}..{mon[-1]} ({nT} Tage, nur Vorhersagen ausserhalb des Trainings) ===\n" + R.round(3).to_string(index=False), flush=True)
    return R, P, Y
if __name__ == "__main__":
    B = balken(); t = utc_minute(B); pd.set_option("display.width", 250)
    R, P, Y = lauf(B, t, "ECHT"); R.to_csv("nacht/r432_ki_kurve.csv", index=False)
    lauf(mischen(B, np.random.default_rng(432)), t, "ZUFALL (Kerzen je Tag gemischt)")
