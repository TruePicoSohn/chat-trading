# r608: KOMPLETT ANDERS (2) - Handel um die 8:30-Wirtschaftsdaten (Arbeitsmarkt, Inflation, Erzeugerpreise, Einzelhandel ...), nur MNQ 2021-heute.
# Kein Kalender noetig: ein Datentag wird LIVE erkannt, wenn das Volumen der 8:30-Minute >= S x Mittel der Minuten 8:00-8:29 desselben Morgens ist (um 8:31 bekannt).
# Reaktion = Schluss der Minute 8:30+m-1 minus Eroeffnung 8:30 (m Minuten). Einstieg zur Eroeffnung der Minute 8:30+m, MIT oder GEGEN die Reaktion; Ausstieg zur
# Eroeffnung 9:30 / 10:00 / 15:55; Schutz-Stop 0,5 x ATR(14 RTH-Spannen) ab Einstieg. Kosten STRENGER als sonst: 2,74 Pkt je Trade (breiter Spread nach Nachrichten).
# 3 MNQ. VORAB festgelegt (vor jedem Ergebnis):
#   Raster S in {5, 10} x m in {1, 5, 15} x Ausstieg in {9:30, 10:00, 15:55} x Richtung in {mit, gegen} = 36 Varianten.
#   ENTWICKLUNG 2021-23: Kandidat, wenn N >= 60, PF >= 1,20, PF >= 1,0 in JEDEM der Jahre 2021/2022/2023 UND alle Nachbarn (ein Schritt in S oder m, gleicher
#   Ausstieg und Richtung) PF >= 1,05. Wahl = hoechster PF unter den Kandidaten; sonst KEIN Test.
#   TEST 2024-26 einmal: BESTANDEN, wenn PF >= 1,15 UND N >= 30 UND in >= 2 von 3 Jahren Gewinn.
#   Pruefung vorab (kein Ergebnis): Erkennung bekannter Datentage (NFP/CPI) und Anzahl erkannter Tage je Jahr.
import sys, json, itertools, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
TZ = "America/New_York"; KOST = 2.74; QTY = 3; M0 = 480; NM = 480; STOP_ATR = 0.5
SS = (5, 10); MS = (1, 5, 15); AUS = {"9:30": 570, "10:00": 600, "15:55": 955}; RI = ("mit", "gegen")

def lade():
    K = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "v", "o_adj", "h_adj", "l_adj", "c_adj"]).sort_values("t").reset_index(drop=True)
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert(TZ); m = (ny >= pd.Timestamp("2021-01-01", tz=TZ)).to_numpy(); K = K[m].reset_index(drop=True); ny = ny[m].reset_index(drop=True)
    mi = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); dat = ny.dt.tz_localize(None).dt.normalize().to_numpy(); wt = ny.dt.weekday.to_numpy()
    rth = (mi >= 570) & (mi < 960) & (wt < 5); tage = np.unique(dat[rth]); di = pd.Index(tage); nD = len(tage)
    sel = (mi >= M0) & (mi < M0 + NM) & (wt < 5) & np.isin(dat, tage); id_, ik = di.get_indexer(dat[sel]), mi[sel] - M0
    def mat(col):
        Z = np.full((nD, NM), np.nan); Z[id_, ik] = K[col].to_numpy()[sel]; return Z
    O, H, L, C = (mat(c) for c in ("o_adj", "h_adj", "l_adj", "c_adj")); V = np.nan_to_num(mat("v")); echt = ~np.isnan(C)
    C2 = pd.DataFrame(C).ffill(axis=1).to_numpy(); prevC = np.c_[np.full(nD, np.nan), C2[:, :-1]]
    O2 = pd.DataFrame(np.where(np.isnan(O), prevC, O)).bfill(axis=1).to_numpy(); C2 = np.where(np.isnan(C2), O2, C2)
    H2 = np.where(np.isnan(H), np.maximum(O2, C2), H); L2 = np.where(np.isnan(L), np.minimum(O2, C2), L)
    r0, r1 = 570 - M0, 960 - M0; rng = pd.Series(H2[:, r0:r1].max(1) - L2[:, r0:r1].min(1)); atr = rng.rolling(14, min_periods=14).mean().shift(1).to_numpy()
    return dict(tage=tage, O=O2, H=H2, L=L2, C=C2, V=V, echt=echt, atr=atr, jahr=pd.DatetimeIndex(tage).year.to_numpy())

def erkennung(M):
    k30 = 510 - M0; vor = M["V"][:, k30 - 30:k30].mean(1); ratio = np.where(vor > 0, M["V"][:, k30] / np.where(vor > 0, vor, 1), np.nan)
    voll = M["echt"][:, k30 - 30:k30].sum(1) >= 20                                           # Morgen hatte Handel (sonst kein Vergleich)
    return np.where(voll, ratio, np.nan)

def trades(M, ratio, S, m, aus, ri):
    k30 = 510 - M0; ke = k30 + m; kx = AUS[aus] - M0; O, H, L, C, atr = M["O"], M["H"], M["L"], M["C"], M["atr"]; z = []
    for d in np.flatnonzero((ratio >= S) & np.isfinite(atr)):
        if not M["echt"][d, 570 - M0:575 - M0].any(): continue                               # Tag ohne regulaere Sitzung (z. B. Feiertag) -> kein Handel
        R = C[d, ke - 1] - O[d, k30]
        if R == 0: continue
        r = int(np.sign(R)) * (1 if ri == "mit" else -1); e = O[d, ke]; sl = e - r * STOP_ATR * atr[d]; px = O[d, kx]
        for k in range(ke, kx):
            if k > ke and ((r == 1 and O[d, k] <= sl) or (r == -1 and O[d, k] >= sl)): px = O[d, k]; break
            if (r == 1 and L[d, k] <= sl) or (r == -1 and H[d, k] >= sl): px = sl; break
        z.append(dict(tag=d, jahr=M["jahr"][d], pkt=r * (px - e) - KOST))
    T = pd.DataFrame(z, columns=["tag", "jahr", "pkt"]); T["usd"] = T.pkt * 2 * QTY; return T

def kennz(T, jahre):
    T = T[T.jahr.between(*jahre)]; u = T.usd; pf = u[u > 0].sum() / max(-u[u < 0].sum(), 1e-9)
    out = {"N": len(T), "PF": round(pf, 3), "$ je Trade": round(u.mean(), 1) if len(T) else np.nan, "Treffer %": round(100 * (u > 0).mean(), 1) if len(T) else np.nan, "$ gesamt": round(u.sum())}
    for j in range(jahre[0], jahre[1] + 1):
        g = T.usd[T.jahr == j]; out[f"PF {j}"] = round(g[g > 0].sum() / max(-g[g < 0].sum(), 1e-9), 2) if len(g) else np.nan; out[f"$ {j}"] = round(g.sum())
    return out

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "pruefung"; pd.set_option("display.width", 260); pd.set_option("display.max_rows", 100)
    M = lade(); ratio = erkennung(M); tg = pd.DatetimeIndex(M["tage"])
    if modus == "pruefung":
        bekannt = ["2021-11-10", "2022-01-07", "2022-06-10", "2022-07-13", "2022-09-13", "2022-11-10", "2023-01-12", "2023-02-03", "2024-04-10", "2025-04-04", "2026-01-09"]
        for b in bekannt:
            i = np.flatnonzero(tg == pd.Timestamp(b)); print(b, "Verhaeltnis 8:30 =", round(float(ratio[i[0]]), 1) if len(i) else "kein Handelstag")
        for S in SS: print(f"S = {S}: erkannte Tage je Jahr:", pd.Series(M["jahr"][ratio >= S]).value_counts().sort_index().to_dict())
        print("Median-Verhaeltnis an allen Tagen:", round(float(np.nanmedian(ratio)), 2))
    if modus == "entwicklung":
        z = []
        for S, m, aus, ri in itertools.product(SS, MS, AUS, RI): z.append(dict(S=S, m=m, Ausstieg=aus, Richtung=ri, **kennz(trades(M, ratio, S, m, aus, ri), (2021, 2023))))
        R = pd.DataFrame(z); ok = []
        for i, r in R.iterrows():
            nb = R[(R.Ausstieg == r.Ausstieg) & (R.Richtung == r.Richtung) & (((R.S != r.S) & (R.m == r.m)) | ((R.S == r.S) & (abs(R.m.map(MS.index) - MS.index(r.m)) == 1)))]
            ok.append(r.N >= 60 and r.PF >= 1.20 and all(r[f"PF {j}"] >= 1.0 for j in (2021, 2022, 2023)) and (nb.PF >= 1.05).all())
        R["Kandidat"] = ok; print(R.to_string(index=False)); R.to_csv("nacht/r608_entwicklung.csv", index=False)
        K_ = R[R.Kandidat].sort_values("PF", ascending=False)
        if len(K_):
            w = K_.iloc[0]; json.dump({"erstellt": "VOR dem Blick auf 2024-2026", "S": int(w.S), "m": int(w.m), "Ausstieg": w.Ausstieg, "Richtung": w.Richtung,
                                      "Entwicklung": {k: (float(w[k]) if not isinstance(w[k], str) else w[k]) for k in ("N", "PF", "PF 2021", "PF 2022", "PF 2023")},
                                      "Urteil": "BESTANDEN, wenn 2024-26 PF >= 1,15 UND N >= 30 UND in >= 2 von 3 Jahren Gewinn"}, open("nacht/r608_vorab.json", "w"), indent=1, ensure_ascii=False)
            print("VORAB festgeschrieben:", dict(w[["S", "m", "Ausstieg", "Richtung", "N", "PF"]]))
        else: print("KEIN Kandidat -> kein Test")
    if modus == "test":
        V = json.load(open("nacht/r608_vorab.json")); T = trades(M, ratio, V["S"], V["m"], V["Ausstieg"], V["Richtung"]); K_ = kennz(T, (2024, 2026)); print("Test 2024-26:", K_)
        jg = sum(int(K_[f"$ {j}"] > 0) for j in (2024, 2025, 2026)); ok = K_["PF"] >= 1.15 and K_["N"] >= 30 and jg >= 2
        print(f"VORAB-URTEIL: {'BESTANDEN' if ok else 'NICHT bestanden'} (Gewinnjahre {jg}/3)"); pd.DataFrame([K_]).to_csv("nacht/r608_test.csv", index=False)
