# r607: KOMPLETT ANDERS - ein Lernmodell statt einer ausgedachten Regel (Nutzer 25.11.: "versuch mal was komplett anders zu machen"). Nur MNQ 2021-heute.
# Gradient-Boosting (sklearn HistGradientBoostingRegressor, feste Einstellungen) lernt aus ~25 Merkmalen, die NUR die Vergangenheit kennen, die Bewegung der
# naechsten H Minuten (in ATR). Einstieg zur Eroeffnung der Minute k (Entscheidung nach Schluss k-1), Ausstieg zur Eroeffnung der Minute k+H (spaetestens 15:55),
# Kosten streng 1,74 Pkt je Trade, 3 MNQ, Entscheidungen 09:45 .. 15:55-H im Abstand H (nie zwei Positionen gleichzeitig).
# VORAB festgelegt (vor jedem Ergebnis):
#   Raster: H in {15, 30, 60} x Auswahl in {alle Zeitpunkte nach Vorzeichen, obere/untere 20 %, obere/untere 10 %} (Schwellen = Quantile der Vorhersagen der
#   20 Handelstage DAVOR; long nur bei Vorhersage > 0, short nur bei < 0).
#   ENTWICKLUNG: Falte 1 trainiert 2021 -> prueft 2022, Falte 2 trainiert 2021-22 -> prueft 2023. Kandidat = hoechste mittlere Sharpe unter den Einstellungen mit
#   PF >= 1,05 UND Sharpe > 0 in BEIDEN Pruefjahren; sonst KEIN Kandidat und KEIN Test.
#   TEST (einmal): jaehrlich neu trainiert nur mit den Jahren davor (2021-23 -> 2024, 2021-24 -> 2025, 2021-25 -> 2026).
#   URTEIL: BESTANDEN, wenn 2024-26 PF >= 1,10 UND Sharpe >= 0,5 UND in >= 2 von 3 Jahren Gewinn.
#   Gegenproben: (a) Merkmale/Ziel fuer 300 Zufallsstichproben langsam aus den Rohminuten nachgerechnet, (b) Modell mit zufaellig vertauschten Zielen (muss scheitern),
#   (c) "immer long" zu denselben Zeitpunkten (zeigt, wie viel nur der Aufwaertstrend ausmacht).
import sys, json, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
KOST = 1.74; QTY = 3; NM = 390; K0 = 15; KE = 385; HS = (15, 30, 60); QS = (None, 0.20, 0.10); TZ = "America/New_York"
MODELL = dict(loss="squared_error", learning_rate=0.05, max_iter=300, max_depth=3, min_samples_leaf=500, l2_regularization=1.0, random_state=0)
MERKM = ["r5", "r15", "r30", "r60", "r_offen", "luecke", "vwap", "d_vh", "d_vt", "d_vs", "d_oh", "d_ot", "spanne", "pos", "seit_hoch", "seit_tief", "rv30",
         "vol15", "vol_tag", "minute", "wtag", "vortag", "r5tage", "atr_ratio"]

def lade():
    K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "v", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t").reset_index(drop=True)
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert(TZ); m = (ny >= pd.Timestamp("2021-01-01", tz=TZ)).to_numpy()
    K = K[m].reset_index(drop=True); ny = ny[m].reset_index(drop=True)
    mi = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); dat = ny.dt.tz_localize(None).dt.normalize().to_numpy(); wt = ny.dt.weekday.to_numpy()
    rth = (mi >= 570) & (mi < 960) & (wt < 5); tage = np.unique(dat[rth]); di = pd.Index(tage); nD = len(tage)
    id_, ik = di.get_indexer(dat[rth]), mi[rth] - 570
    def mat(col):
        M = np.full((nD, NM), np.nan); M[id_, ik] = K[col].to_numpy()[rth]; return M
    O, H, L, C = (mat(c) for c in ("o_adj", "h_adj", "l_adj", "c_adj")); V = np.nan_to_num(mat("v")); echt = ~np.isnan(C)
    C2 = pd.DataFrame(C).ffill(axis=1).to_numpy(); prevC = np.c_[np.full(nD, np.nan), C2[:, :-1]]
    O2 = np.where(np.isnan(O), prevC, O); O2 = pd.DataFrame(O2).bfill(axis=1).to_numpy(); C2 = np.where(np.isnan(C2), O2, C2)   # fuehrende Luecken: erstes O
    H2 = np.where(np.isnan(H), np.maximum(O2, C2), H); L2 = np.where(np.isnan(L), np.minimum(O2, C2), L)
    # Overnight-Fenster: nach 16:00 des vorigen RTH-Tages bis vor 09:30 heute (alle Minuten, auch Sonntagabend)
    t = K.t.to_numpy(); ts = lambda d, hh, mm: int(pd.Timestamp(d).replace(hour=hh, minute=mm).tz_localize(TZ).timestamp())
    onh = np.full(nD, np.nan); onl = np.full(nD, np.nan); hA = K.h_adj.to_numpy(); lA = K.l_adj.to_numpy()
    for d in range(1, nD):
        a, b = np.searchsorted(t, ts(tage[d - 1], 16, 0)), np.searchsorted(t, ts(tage[d], 9, 30))
        if b > a: onh[d] = hA[a:b].max(); onl[d] = lA[a:b].min()
    return dict(K=K, mi=mi, dat=dat, t=t, tage=tage, O=O2, H=H2, L=L2, C=C2, V=V, echt=echt, onh=onh, onl=onl)

def tageswerte(M):
    rng = M["H"].max(1) - M["L"].min(1); s = pd.Series(rng)
    atr = s.rolling(14, min_periods=14).mean().shift(1).to_numpy(); atr60 = s.rolling(60, min_periods=20).mean().shift(1).to_numpy()
    sch = M["C"][:, -1]; vh = np.r_[np.nan, M["H"].max(1)[:-1]]; vt = np.r_[np.nan, M["L"].min(1)[:-1]]; vs = np.r_[np.nan, sch[:-1]]
    vvs = np.r_[np.nan, vs[:-1]]; s5 = pd.Series(sch).shift(5).to_numpy()
    return dict(atr=atr, atr60=atr60, vh=vh, vt=vt, vs=vs, vvs=vvs, s5=s5)

def matrizen(M):
    O, H, L, C, V = M["O"], M["H"], M["L"], M["C"], M["V"]; nD = len(O); ar = np.arange(NM)
    tp = (H + L + C) / 3; cpv = np.cumsum(tp * V, 1); cv = np.cumsum(V, 1)
    rh = np.maximum.accumulate(H, 1); rl = np.minimum.accumulate(L, 1)
    ah = np.maximum.accumulate(np.where(H >= rh, ar, -1), 1); al = np.maximum.accumulate(np.where(L <= rl, ar, -1), 1)
    r1 = np.diff(np.c_[O[:, :1], C], axis=1); s1 = np.cumsum(r1, 1); s2 = np.cumsum(r1 ** 2, 1)
    cv0 = np.c_[np.zeros(nD), cv]                                                            # cv0[:, k] = Volumen der Minuten 0..k-1
    v15 = np.stack([cv0[:, k] - cv0[:, max(k - 15, 0)] for k in range(NM)], 1)
    v15m = pd.DataFrame(v15).rolling(20, min_periods=10).mean().shift(1).to_numpy(); cvm = pd.DataFrame(cv0[:, :NM]).rolling(20, min_periods=10).mean().shift(1).to_numpy()
    return dict(cpv=cpv, cv=cv, rh=rh, rl=rl, ah=ah, al=al, s1=s1, s2=s2, v15=v15, v15m=v15m, cv0=cv0[:, :NM], cvm=cvm)

def merkmale(M, T, X, d, k):
    """d, k: Arrays (Tag, Minute der Entscheidung). Nur Werte bis Minute k-1 bzw. Vortage."""
    C, O = M["C"], M["O"]; a = T["atr"][d]; c = C[d, k - 1]; km = k - 1
    back = lambda n: np.where(k - 1 - n >= 0, C[d, np.maximum(k - 1 - n, 0)], np.nan)
    w = np.minimum(k, 30); i0 = k - 1 - w
    s1a = X["s1"][d, km] - np.where(i0 >= 0, X["s1"][d, np.maximum(i0, 0)], 0); s2a = X["s2"][d, km] - np.where(i0 >= 0, X["s2"][d, np.maximum(i0, 0)], 0)
    rv = np.sqrt(np.maximum(s2a / w - (s1a / w) ** 2, 0) * 30)
    sp = X["rh"][d, km] - X["rl"][d, km]
    F = dict(r5=(c - back(5)) / a, r15=(c - back(15)) / a, r30=(c - back(30)) / a, r60=(c - back(60)) / a, r_offen=(c - O[d, 0]) / a,
             luecke=(O[d, 0] - T["vs"][d]) / a, vwap=(c - X["cpv"][d, km] / np.maximum(X["cv"][d, km], 1)) / a,
             d_vh=(c - T["vh"][d]) / a, d_vt=(c - T["vt"][d]) / a, d_vs=(c - T["vs"][d]) / a, d_oh=(c - M["onh"][d]) / a, d_ot=(c - M["onl"][d]) / a,
             spanne=sp / a, pos=np.where(sp > 0, (c - X["rl"][d, km]) / np.where(sp > 0, sp, 1), 0.5), seit_hoch=(km - X["ah"][d, km]) / k, seit_tief=(km - X["al"][d, km]) / k,
             rv30=rv / a, vol15=X["v15"][d, k] / X["v15m"][d, k], vol_tag=X["cv0"][d, k] / X["cvm"][d, k], minute=k.astype(float),
             wtag=pd.DatetimeIndex(M["tage"][d]).weekday.to_numpy().astype(float), vortag=(T["vs"][d] - T["vvs"][d]) / a, r5tage=(c - T["s5"][d]) / a,
             atr_ratio=a / T["atr60"][d])
    return pd.DataFrame(F)[MERKM]

def stichproben(M, T, X, H, schritt, jahre):
    """Alle (Tag, Minute) in den Jahren; Ziel = Bewegung Eroeffnung k -> Eroeffnung min(k+H, 15:55) in Pkt und ATR. Markt muss in k-5..k-1 gehandelt haben."""
    jahr = pd.DatetimeIndex(M["tage"]).year.to_numpy(); ok_d = np.flatnonzero(np.isin(jahr, jahre) & np.isfinite(T["atr"]) & np.isfinite(T["vs"]))
    ks = np.arange(K0, KE - H + 1, schritt); d = np.repeat(ok_d, len(ks)); k = np.tile(ks, len(ok_d))
    offen = np.stack([M["echt"][d, k - j] for j in range(1, 6)], 1).any(1); d, k = d[offen], k[offen]
    x = np.minimum(k + H, KE); pkt = M["O"][d, x] - M["O"][d, k]
    S = merkmale(M, T, X, d, k); S["tag"] = d; S["k"] = k; S["pkt"] = pkt; S["y"] = np.clip(pkt / T["atr"][d], -1, 1); S["jahr"] = jahr[d]
    return S.reset_index(drop=True)

def trainiere(S, mische=False, seed=0):
    y = S.y.to_numpy().copy()
    if mische: y = np.random.default_rng(seed).permutation(y)
    return HistGradientBoostingRegressor(**MODELL).fit(S[MERKM].to_numpy(), y)

def handeln(P, q):
    """P: Handelszeitpunkte mit Vorhersage 'p' (inkl. 20 Vortage zum Aufwaermen, Spalte 'warm'). Schwellen aus den 20 Handelstagen DAVOR."""
    P = P.sort_values(["tag", "k"]).reset_index(drop=True); P["r"] = 0
    if q is None: P["r"] = np.sign(P.p).astype(int)
    else:
        tage = np.unique(P.tag); grp = {t: g.index.to_numpy() for t, g in P.groupby("tag")}; p = P.p.to_numpy(); r = np.zeros(len(P), int)
        for i, t in enumerate(tage):
            if i < 20: continue
            alt = p[np.concatenate([grp[u] for u in tage[i - 20:i]])]; hi, lo = np.quantile(alt, 1 - q), np.quantile(alt, q); ii = grp[t]
            r[ii] = np.where((p[ii] >= hi) & (p[ii] > 0), 1, np.where((p[ii] <= lo) & (p[ii] < 0), -1, 0))
        P["r"] = r
    P = P[~P.warm]; P["usd"] = np.where(P.r != 0, (P.r * P.pkt - KOST) * 2 * QTY, 0.0); return P

def kennz(P, M):
    tr = P[P.r != 0]; y = P.groupby("tag").usd.sum(); jahr = pd.DatetimeIndex(M["tage"][y.index.to_numpy()]).year
    pfv = tr.usd[tr.usd > 0].sum() / max(-tr.usd[tr.usd < 0].sum(), 1e-9); out = {"Trades": len(tr), "Trades/Tag": round(len(tr) / max(len(y), 1), 2), "PF": round(pfv, 3),
        "Sharpe": round(y.mean() / y.std() * np.sqrt(252), 2) if y.std() > 0 else np.nan, "$/Monat": round(y.sum() / (len(y) / 21.0)),
        "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min()), "Trefferquote %": round(100 * (tr.r * tr.pkt > 0).mean(), 1) if len(tr) else np.nan}
    for j in sorted(set(jahr)): out[f"$ {j}"] = round(y[jahr == j].sum())
    return out, y

def vorhersage(M, T, X, H, train_j, test_j, mische=False):
    S = stichproben(M, T, X, H, 5, train_j); mod = trainiere(S, mische)
    P = stichproben(M, T, X, H, H, test_j); W = stichproben(M, T, X, H, H, [max(train_j)])
    W = W[W.tag.isin(np.unique(W.tag)[-20:])].copy(); W["warm"] = True; P["warm"] = False; P = pd.concat([W, P], ignore_index=True)
    P["p"] = mod.predict(P[MERKM].to_numpy()); return P

def selbsttest(M, T, X, n=300):
    """Merkmale + Ziel fuer Zufallsstichproben langsam aus den ROH-Minuten (K) nachrechnen."""
    K, mi, dat, t = M["K"], M["mi"], M["dat"], M["t"]; rng = np.random.default_rng(1); S = stichproben(M, T, X, 30, 5, [2021, 2022, 2023, 2024, 2025, 2026])
    S = S.iloc[rng.choice(len(S), n, replace=False)]; tage = M["tage"]; fehler = 0
    rohtage = {}
    def roh(d):
        if d not in rohtage: m = (dat == tage[d]) & (mi >= 570) & (mi < 960); rohtage[d] = (K[m], mi[m] - 570)
        return rohtage[d]
    for s in S.itertuples():
        d, k = s.tag, s.k; R, kk = roh(d); vor = R[kk < k]; kv = kk[kk < k]
        atr = np.mean([roh(u)[0].h_adj.max() - roh(u)[0].l_adj.min() for u in range(d - 14, d)])
        c = vor.c_adj.iloc[-1]; c15 = vor.c_adj[kv <= k - 16].iloc[-1] if (kv <= k - 16).any() else np.nan
        tp = (vor.h_adj + vor.l_adj + vor.c_adj) / 3; vw = (tp * vor.v).sum() / max(vor.v.sum(), 1)
        P0 = roh(d - 1)[0]; a, b = np.searchsorted(t, int(pd.Timestamp(tage[d - 1]).replace(hour=16).tz_localize(TZ).timestamp())), np.searchsorted(t, int(pd.Timestamp(tage[d]).replace(hour=9, minute=30).tz_localize(TZ).timestamp()))
        oh = K.h_adj.iloc[a:b].max()
        def kurs_eroeff(m):
            if (kk == m).any(): return R.o_adj[kk == m].iloc[0]
            return R.c_adj[kk < m].iloc[-1]
        x = min(k + 30, KE); ziel = kurs_eroeff(x) - kurs_eroeff(k)
        soll = dict(r15=(c - c15) / atr, vwap=(c - vw) / atr, d_vh=(c - P0.h_adj.max()) / atr, d_oh=(c - oh) / atr, pkt=ziel)
        for kx, v in soll.items():
            if not (np.isclose(getattr(s, kx), v, atol=1e-6) or (np.isnan(v) and np.isnan(getattr(s, kx)))): fehler += 1; print("ABWEICHUNG", kx, d, k, getattr(s, kx), v) if fehler < 10 else None
    print(f"SELBSTTEST: {n} Stichproben x 5 Groessen, Abweichungen: {fehler}"); return fehler

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "entwicklung"; pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    M = lade(); T = tageswerte(M); X = matrizen(M); print("Tage:", len(M["tage"]), M["tage"][0], M["tage"][-1], flush=True)
    if modus == "entwicklung":
        assert selbsttest(M, T, X) == 0, "Selbsttest fehlgeschlagen"
        zeilen = []
        for H in HS:
            for fn, tr_j, va_j in (("F1", [2021], [2022]), ("F2", [2021, 2022], [2023])):
                P = vorhersage(M, T, X, H, tr_j, va_j)
                for q in QS:
                    k_, _ = kennz(handeln(P, q), M); zeilen.append(dict(H=H, Auswahl="alle" if q is None else f"{int(q * 100)} %", Falte=fn, Pruefjahr=va_j[0], **k_))
                BL = P[~P.warm].copy(); BL["r"] = 1; BL["usd"] = (BL.pkt - KOST) * 2 * QTY; k_, _ = kennz(BL, M)
                zeilen.append(dict(H=H, Auswahl="immer long (Vergleich)", Falte=fn, Pruefjahr=va_j[0], **k_)); print("H", H, fn, "fertig", flush=True)
        R = pd.DataFrame(zeilen); print(R.drop(columns=[c for c in R.columns if c.startswith("$ 20")]).to_string(index=False)); R.to_csv("nacht/r607_entwicklung.csv", index=False)
        E = R[R.Auswahl != "immer long (Vergleich)"].pivot_table(index=["H", "Auswahl"], columns="Falte", values=["PF", "Sharpe"])
        E["ok"] = (E[("PF", "F1")] >= 1.05) & (E[("PF", "F2")] >= 1.05) & (E[("Sharpe", "F1")] > 0) & (E[("Sharpe", "F2")] > 0)
        E["Sharpe Mittel"] = (E[("Sharpe", "F1")] + E[("Sharpe", "F2")]) / 2; print(E.to_string())
        kand = E[E.ok].sort_values("Sharpe Mittel", ascending=False)
        if len(kand):
            H, aw = kand.index[0]; q = None if aw == "alle" else int(aw.split()[0]) / 100
            Pm = vorhersage(M, T, X, H, [2021, 2022], [2023], mische=True); k_, _ = kennz(handeln(Pm, q), M); print("\nGEGENPROBE vertauschte Ziele (F2):", k_)
            json.dump({"erstellt": "VOR dem Blick auf 2024-2026", "H": int(H), "Auswahl": aw, "q": q, "Entwicklung": {f"{a} {b}": float(v) for (a, b), v in kand.iloc[0][["PF", "Sharpe"]].items()},
                       "Gegenprobe vertauschte Ziele F2": k_, "Urteil": "BESTANDEN, wenn 2024-26 PF >= 1,10 UND Sharpe >= 0,5 UND in >= 2 von 3 Jahren Gewinn"},
                      open("nacht/r607_vorab.json", "w"), indent=1, ensure_ascii=False, default=float)
            print("VORAB festgeschrieben: H =", H, "Auswahl", aw)
        else: print("KEIN Kandidat (keine Einstellung mit PF >= 1,05 und Sharpe > 0 in beiden Pruefjahren) -> kein Test")
    if modus == "test":
        V = json.load(open("nacht/r607_vorab.json")); H, q = V["H"], V["q"]; teile = []
        for Y in (2024, 2025, 2026):
            P = vorhersage(M, T, X, H, list(range(2021, Y)), [Y]); teile.append(handeln(P, q)); print(Y, "fertig", flush=True)
        P = pd.concat(teile); K_, y = kennz(P, M); print("\nLernmodell 2024-26:", K_)
        BL = P.copy(); BL["r"] = 1; BL["usd"] = (BL.pkt - KOST) * 2 * QTY; print("immer long zu denselben Zeitpunkten:", kennz(BL, M)[0])
        jg = sum(int(K_[f"$ {j}"] > 0) for j in (2024, 2025, 2026)); ok = K_["PF"] >= 1.10 and K_["Sharpe"] >= 0.5 and jg >= 2
        print(f"\nVORAB-URTEIL: {'BESTANDEN' if ok else 'NICHT bestanden'} (Gewinnjahre {jg}/3)")
        # Zusammenhang mit Fassung 5 (Tages-$)
        g6 = {"__name__": "modul"}; exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0], g6)
        F5 = g6["g2"]["regeln"](g6["kandidaten"](g6["BASIS"], 2024, 2026), g6["BASIS"]).groupby("tag").usd.sum()
        tag_nr = ((pd.DatetimeIndex(M["tage"][y.index.to_numpy()]) - pd.Timestamp("2000-01-01")).days).to_numpy(); y2 = pd.Series(y.values, index=tag_nr)
        f5 = F5.reindex(tag_nr, fill_value=0.0); print("Korrelation Tages-$ mit Fassung 5:", round(np.corrcoef(y2.values, f5.values)[0, 1], 3))
        zs = y2 + f5; print("Fassung 5 allein Sharpe:", round(f5.mean() / f5.std() * np.sqrt(252), 2), "| zusammen Sharpe:", round(zs.mean() / zs.std() * np.sqrt(252), 2),
                           "$/Monat zusammen:", round(zs.sum() / (len(zs) / 21.0)))
        pd.DataFrame([dict(Variante="Lernmodell", **K_)]).to_csv("nacht/r607_test.csv", index=False)
