# Runde 433 (Nutzer: "keine Regeln - du sagst wo es lang geht"): WERKZEUGE, DIE HIER NIE BENUTZT WURDEN.
#   A) Varianz-Verhaeltnis (Hurst-Ersatz): Trend-Phase (VR > s) -> mit 5-Min-Bewegung gehen; Ruecklauf-Phase (VR < s) -> gegen 5-Min-Ausreisser.
#   B) Kalman-Filter (lokaler linearer Trend je Tag): geschaetzte Steigung / Unsicherheit > s -> mitgehen (bzw. dagegen).
#   C) Permutations-Entropie (Ordnung 3, 30 Kerzen): geordneter Markt (niedrige Entropie) -> mitgehen; ungeordnet -> nichts.
#   D) Fourier-Zyklus (gleitendes 64er-Fenster, entrendet): dominante Welle stark (Leistungsanteil > s) -> Richtung der Welle in der naechsten Minute.
#   E) kNN-Analogsuche (letzte 20 Renditen in ATR): 50 aehnlichste Vergangenheitsmuster -> mittlere Folgebewegung 10 Min. Walk-Forward je Monat.
#   F) Neuronales Netz (MLP 64-32) auf 30 Renditen + 10 Delta + Volumen + Uhrzeit -> Richtung 10 Min. Walk-Forward je Monat.
#   Echte Fuellung (sim2: Markt +1 Tick, Stop +1 Tick, Ziel 1 Tick durch), 0,5 Pkt Gebuehr. A-D: 3-Teil-Pruefung; E-F: Walk-Forward Apr-Sep, Teil 1 = Apr-Jun, Teil 2 = Jul-Sep.
#   Eichung: alles identisch auf je Tag gemischten Kerzen.
import sys, itertools; _s = open("nacht/r431_krypto_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
@numba.njit
def kalman(C, tag, atr, c):
    n = len(C); sl = np.zeros(n); sz = np.zeros(n); lv = C[0]; b = 0.0; P00 = 1.0; P01 = 0.0; P11 = 1.0
    for i in range(n):
        R = max(atr[i], 0.25) ** 2; Q = (c * max(atr[i], 0.25)) ** 2
        if i == 0 or tag[i] != tag[i - 1]: lv = C[i]; b = 0.0; P00 = R; P01 = 0.0; P11 = Q * 100; sl[i] = 0; sz[i] = 0; continue
        lv = lv + b; P00 = P00 + 2 * P01 + P11 + Q * 0.1; P01 = P01 + P11; P11 = P11 + Q
        S = P00 + R; K0 = P00 / S; K1 = P01 / S; y = C[i] - lv
        lv += K0 * y; b += K1 * y; P11 = P11 - K1 * P01; P01 = P01 - K0 * P01; P00 = P00 - K0 * P00
        sl[i] = b; sz[i] = b / np.sqrt(max(P11, 1e-12))
    return sl, sz
@numba.njit
def perm_entropie(C, tag, w):
    n = len(C); out = np.full(n, np.nan)
    for i in range(w + 3, n):
        if tag[i - w - 2] != tag[i]: continue
        cnt = np.zeros(6)
        for j in range(i - w + 1, i + 1):
            a = C[j - 2]; b = C[j - 1]; c = C[j]
            if a <= b and b <= c: k = 0
            elif a <= c and c < b: k = 1
            elif c < a and a <= b: k = 2
            elif b < a and a <= c: k = 3
            elif b <= c and c < a: k = 4
            else: k = 5
            cnt[k] += 1
        p = cnt / cnt.sum(); h = 0.0
        for q in p:
            if q > 0: h -= q * np.log(q)
        out[i] = h / np.log(6.0)
    return out
def zyklus(C, tag, W=64):
    n = len(C); richt = np.zeros(n); anteil = np.zeros(n)
    from numpy.lib.stride_tricks import sliding_window_view
    X = sliding_window_view(C, W); tt = sliding_window_view(tag, W); ok = tt[:, 0] == tt[:, -1]
    x = np.arange(W) - (W - 1) / 2
    for s_ in range(0, len(X), 20000):
        Xb = X[s_:s_ + 20000]; Xb = Xb - Xb.mean(axis=1, keepdims=True); bt = (Xb * x).sum(axis=1) / (x * x).sum(); Xb = Xb - bt[:, None] * x
        F = np.fft.rfft(Xb * np.hanning(W), axis=1); Pw = np.abs(F) ** 2; Pw[:, 0] = 0; Pw[:, 1] = 0; Pw = Pw[:, :W // 4 + 1]      # Perioden 4..32 Min
        k = np.argmax(Pw, axis=1); fr = Pw[np.arange(len(k)), k] / np.maximum(Pw.sum(axis=1), 1e-12); ph = np.angle(F[np.arange(len(k)), k])
        w = 2 * np.pi * k / W; t_end = W - 1; jetzt = np.cos(w * t_end + ph); naechst = np.cos(w * (t_end + 1) + ph)
        idx = np.arange(s_, s_ + len(Xb)) + W - 1; richt[idx] = np.sign(naechst - jetzt); anteil[idx] = fr
    endi = np.arange(len(X)) + W - 1; anteil[endi[~ok]] = 0
    return richt, anteil
def signale_regeln(B):
    O, H, L, C, V, DL, tod = (B[k] for k in ("O", "H", "L", "C", "V", "DL", "tod")); tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    r1 = C - np.r_[C[0], C[:-1]]; r1[np.r_[True, tag[1:] != tag[:-1]]] = 0
    r5 = C - np.r_[np.full(5, np.nan), C[:-5]]; r5[np.r_[np.ones(5, bool), tag[5:] != tag[:-5]]] = np.nan; z5 = np.nan_to_num(r5 / np.where(atr > 0, atr * np.sqrt(5), np.nan))
    S = {}
    for W in (60, 120):
        v1 = rolling_tag(r1 ** 2, W, "mean", tag); v5 = rolling_tag(np.nan_to_num(r5) ** 2, W, "mean", tag); vr = np.nan_to_num(v5 / np.maximum(5 * v1, 1e-9), nan=1.0)
        for s in (1.2, 1.4, 1.7): S[f"VR{W}>{s} mit 5-Min"] = np.where((vr > s) & (abs(z5) > 0.5), np.sign(z5), 0)
        for s in (0.8, 0.6): S[f"VR{W}<{s} gegen 5-Min-Ausreisser"] = np.where((vr < s) & (abs(z5) > 1.5), -np.sign(z5), 0)
    for c in (0.02, 0.1):
        sl, sz = kalman(C, tag, atr, c)
        for s in (2.0, 4.0, 8.0): S[f"Kalman c{c} Steigung-z>{s} mit"] = np.where(sz > s, 1, np.where(sz < -s, -1, 0)); S[f"Kalman c{c} Steigung-z>{s} gegen"] = np.where(sz > s, -1, np.where(sz < -s, 1, 0))
    pe = perm_entropie(C, tag, 30); pe = np.nan_to_num(pe, nan=1.0)
    for q in (0.05, 0.15):
        s = np.nanquantile(pe[pe < 1], q); S[f"Entropie unteres {int(q * 100)}% mit 5-Min"] = np.where((pe < s) & (abs(z5) > 0.5), np.sign(z5), 0)
        S[f"Entropie unteres {int(q * 100)}% gegen 5-Min"] = np.where((pe < s) & (abs(z5) > 0.5), -np.sign(z5), 0)
    rz, an = zyklus(C, tag)
    for s in (0.3, 0.45, 0.6): S[f"Fourier-Welle Anteil>{s}"] = np.where(an > s, rz, 0)
    return S, atr
def signale_lernen(B, atr):
    C, DL, V, tod = B["C"], B["DL"], B["V"], B["tod"]; tag = B["tag"].astype(np.int64); a = np.where(atr > 0, atr, np.nan)
    r1 = (C - np.r_[C[0], C[:-1]]) / a; r1[np.r_[True, tag[1:] != tag[:-1]]] = np.nan
    lag = lambda x, k: np.r_[np.full(k, np.nan), x[:-k]] if k else x
    X30 = np.column_stack([lag(r1, k) for k in range(30)]); same = np.r_[np.zeros(30, bool), tag[30:] == tag[:-30]]
    dn = DL / np.maximum(V, 1); X = np.column_stack([X30, np.column_stack([lag(dn, k) for k in range(10)]), V / np.maximum(rolling_tag(V, 60, "mean", tag), 1), tod]).astype(np.float32)
    fw = np.full(len(C), np.nan); fw[:-11] = (C[11:] - C[1:-10]) / a[:-11]; fw[np.r_[tag[11:] != tag[:-11], np.ones(11, bool)]] = np.nan
    ok = same & np.isfinite(X).all(axis=1) & np.isfinite(fw)
    monat = np.array([os.path.basename(DATEN[k])[:7] for k in range(len(DATEN))])[tag]; mon = sorted(set(monat))
    knn = np.full(len(C), np.nan); mlp = np.full(len(C), np.nan); rng = np.random.default_rng(0)
    for mi in range(3, len(mon)):
        tr = np.flatnonzero(ok & np.isin(monat, mon[:mi])); te = np.flatnonzero(ok & (monat == mon[mi]))
        sub = rng.choice(tr, min(len(tr), 60000), replace=False)
        kn = KNeighborsRegressor(n_neighbors=50, n_jobs=3).fit(X[sub, :20], fw[sub]); knn[te] = kn.predict(X[te, :20])
        sc = StandardScaler().fit(X[tr]); y = (fw[tr] > 0).astype(int)
        nn = MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=30, early_stopping=True, random_state=0, alpha=1e-3).fit(sc.transform(X[tr]), y)
        mlp[te] = nn.predict_proba(sc.transform(X[te]))[:, 1] - 0.5
    S = {}
    for q in (0.7, 0.9, 0.97):
        s = np.nanquantile(abs(knn), q); S[f"kNN-Analog oberste {int(round((1 - q) * 100))}%"] = np.where(abs(np.nan_to_num(knn)) > s, np.sign(np.nan_to_num(knn)), 0)
        s = np.nanquantile(abs(mlp), q); S[f"Neuronales Netz oberste {int(round((1 - q) * 100))}%"] = np.where(abs(np.nan_to_num(mlp)) > s, np.sign(np.nan_to_num(mlp)), 0)
    return S, monat, mon
def bewerten(B, S, atr, name, wf=None):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64)
    sess = {"alle": np.ones(len(C), bool), "Asien+London": tod < 570, "NY": (tod >= 570) & (tod < 960)}; rows = []
    if wf is None:
        tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]
    else:
        monat, mon = wf; tage = np.unique(tag[np.isin(monat, mon[3:])]); g0 = tage[0]; g1 = tage[len(tage) // 2]; g2 = tage[-1] + 1; nT = len(tage)
    n1 = np.sum(tage < g1) if wf is None else np.sum(tage < g1); n2 = np.sum((tage >= g1) & (tage < g2))
    for (sn_, sg), (ssn, sv), (sa, za, tm) in itertools.product(S.items(), sess.items(), AUS2):
        s = np.where(sv, sg, 0).astype(np.int64); r, t = sim2(O, H, L, C, tag, s, atr * sa, atr * za, tm, TK, 0.5); v = r * 2.0
        if wf is not None: keep = t >= g0; v = v[keep]; t = t[keep]
        a1 = v[t < g1]; a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
        if len(a1) < 0.3 * n1: continue
        rows.append((sn_, ssn, sa, za, tm, len(a1) / n1, (a1 > 0).mean(), pf(a1), pf(a2), pf(a3) if wf is None else np.nan, len(a2) / max(n2, 1), a2.sum() / max(n2, 1)))
    R = pd.DataFrame(rows, columns=["Signal", "Sitzung", "Stop_ATR", "Ziel_ATR", "Zeit", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T2_Tag", "USD2_Tag"])
    if wf is None:
        f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
        print(f"  {name}: {len(R)} Varianten (>= 0,3/Tag) | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
              + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, PF3>=4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    else:
        f = R[(R.PF1 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
        print(f"  {name}: {len(R)} Varianten | bester PF Apr-Jun {R.PF1.max():.2f} | PF Apr-Jun >= 1,1: {len(f)}"
              + (f" | Jul-Sep Top 20: Median PF {top.PF2.median():.2f}, bester {top.PF2.max():.2f}, Anteil > 1 {(top.PF2 > 1).mean():.0%}, >=4: {(top.PF2 >= 4).sum()}" if len(top) else ""), flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); B0 = balken()
    for name, B in (("ECHT", B0), ("ZUFALL (Kerzen je Tag gemischt)", mischen(B0, np.random.default_rng(433)))):
        print(f"\n##### {name} #####", flush=True)
        S, atr = signale_regeln(B); R, top = bewerten(B, S, atr, f"{name} A-D Regeln")
        if name == "ECHT": R.to_csv("nacht/r433_regeln.csv", index=False); print(top.round(2).to_string(index=False), flush=True)
        S2, monat, mon = signale_lernen(B, atr); R2, top2 = bewerten(B, S2, atr, f"{name} E-F kNN/Netz", (monat, mon))
        if name == "ECHT": R2.to_csv("nacht/r433_lernen.csv", index=False); print(top2.round(2).to_string(index=False), flush=True)
