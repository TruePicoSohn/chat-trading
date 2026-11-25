# r606: Kern-Bot Fassung 5 verbessern - NUR 2021 bis heute (Nutzer 25.11.: "ab 2021 testen, bis heute, die anderen Zeiten erst wenn ich sage; mehr Jahre, um es besser zu machen").
# Daten: MNQ-Minuten (Databento, rueckgerechnet) 2021-01 .. 2026-11. Kosten streng 1,74 Pkt je Trade, 3 MNQ je Bot, Regeln wie Pine (gleiche Richtung, Tagessperre nach
# GESCHLOSSENEN Verlusten). ENTWICKLUNG 2021-2023 (bei der Strategie-Auswahl nie benutzt), TEST 2024-2026 einmal nach Vorab-Festlegung (r606_vorab.json).
# Huerde Entwicklung je Aenderung: Sharpe UND PF 2021-23 hoeher als Basis UND Sharpe in >= 2 von 3 Jahren hoeher UND (bei Parameter-Aenderungen) mind. ein Nachbarwert
# derselben Familie erfuellt die ersten zwei Bedingungen ebenfalls. Gewinner werden kombiniert (pro Familie der beste). Test-Urteil: Kombination VERBESSERT, wenn Sharpe UND
# PF 2024-26 hoeher UND Sharpe in >= 2 von 3 Testjahren hoeher.
import sys, json, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g4 = {"__name__": "modul"}; exec(open("nacht/r604c_16jahre.py").read().rsplit('if __name__ == "__main__":', 1)[0], g4)
g2 = g4["g"]; pf = g2["pf"]; pfad = g2["pfad"]
D = g4["lade"]("daten/mnq_1m_db.parquet"); O, H, L, C, MI, TAG, WT, JA = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT", "JAHR"))
KOST = 1.74

def ausstieg(j_ein, e, d, sl, tp, j_ende, pfad_ein=None, be_R=None, trail_R=None):
    """Pfad O -> naeheres Extrem -> anderes -> C; ohne Schlupf (Kosten pauschal 1,74 Pkt); optional Break-even ab +1R bzw. nachgezogener Stop (Abstand trail_R ab +1R)."""
    be_an = False; best = e; R0 = abs(e - sl)
    for k in range(j_ein, j_ende + 1):
        if k == j_ende: return (O[k] - e) * d, k
        if k == j_ein and pfad_ein is not None: pp = pfad_ein
        else:
            pp = pfad(O[k], H[k], L[k], C[k])
            if k > j_ein:
                if (d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl): return (O[k] - e) * d, k
                if not np.isnan(tp) and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): return (O[k] - e) * d, k
        a = pp[0]
        for b in pp[1:]:
            if d == 1:
                if b < a and b <= sl: return (sl - e), k
                if not np.isnan(tp) and b > a and b >= tp: return (tp - e), k
            else:
                if b > a and b >= sl: return (e - sl), k
                if not np.isnan(tp) and b < a and b <= tp: return (e - tp), k
            if (b - best) * d > 0: best = b
            if be_R is not None and not be_an and (b - e) * d >= R0: be_an = True; sl = e if (e - sl) * d > 0 else sl
            if trail_R is not None and (best - e) * d >= R0:
                neu = best - d * trail_R * R0
                if (neu - sl) * d > 0: sl = neu
            a = b
    return np.nan, j_ende

BASIS = dict(aK=0.15, aMin=15, aStop=0.25, aZiel=2.0, bStop=0.3, bZiel=2.0, bBis=720, ausMin=955, be=False, trail=None, trend=False, rMax=150.0,
             risiko=None, qty=3, eine=False, limit=600.0, maxT=3, onLevel=False)

def kandidaten(P, j0=2021, j1=2026):
    tr = []; spannen = []; schluss = []; vor = None; abend = None; u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]; atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        on_ii = np.r_[abend if abend is not None else np.array([], int), ii[MI[ii] < 570]]
        if len(r) and WT[a] < 5 and np.isfinite(atr) and vor is not None and j0 <= JA[r[0]] <= j1:
            trend = np.sign(schluss[-1] - np.mean(schluss[-20:])) if len(schluss) >= 20 else 0
            ex = ii[MI[ii] == P["ausMin"]]; ende = int(ex[0]) if len(ex) else int(r[-1])
            ja = ii[MI[ii] == 570 + P["aMin"] - 1]
            if len(ja) and MI[r[0]] == 570 and ja[0] + 1 < ende:
                j = int(ja[0]); mv = C[j] - O[r[0]]
                if abs(mv) > P["aK"] * atr:
                    d = int(np.sign(mv)); R = P["aStop"] * atr
                    if 4 <= R <= P["rMax"] and (not P["trend"] or trend == d):
                        sl = C[j] - d * R; tp = C[j] + d * P["aZiel"] * R if P["aZiel"] > 0 else np.nan; e = O[j + 1]
                        p, kx = ausstieg(j + 1, e, d, sl, tp, ende, be_R=(1 if P["be"] else None), trail_R=P["trail"])
                        tr.append(dict(tag=tag, bot="A", d=d, j_ein=j + 1, j_aus=kx, pkt=p - KOST, R=abs(e - sl)))
            vorher = ii[MI[ii] == 569]; fen = ii[(MI[ii] >= 570) & (MI[ii] < P["bBis"])]; RB = min(max(P["bStop"] * atr, 4), P["rMax"])
            lv_liste = [(vor[0], 1, "B"), (vor[1], -1, "B")]
            if P["onLevel"] and len(on_ii) > 30: lv_liste += [(H[on_ii].max(), 1, "BO"), (L[on_ii].min(), -1, "BO")]
            for lv, d, nm in lv_liste:
                if P["trend"] and trend != d: continue
                if len(vorher) and ((d == 1 and C[vorher[0]] >= lv) or (d == -1 and C[vorher[0]] <= lv)): continue
                hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                if len(hit) == 0: continue
                k = int(hit[0]); se = lv
                if (d == 1 and H[k] < se + 0.25) or (d == -1 and L[k] > se - 0.25): continue
                pp = pfad(O[k], H[k], L[k], C[k])
                if (d == 1 and O[k] >= se) or (d == -1 and O[k] <= se): e0 = O[k]; pe = list(pp)
                else:
                    q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= se) or (d == -1 and pp[q] <= se)); e0 = se; pe = [se] + list(pp[q:])
                if k >= ende: continue
                sl = se - d * RB; tp = se + d * P["bZiel"] * RB if P["bZiel"] > 0 else np.nan
                p, kx = ausstieg(k, e0, d, sl, tp, ende, pfad_ein=pe, be_R=(1 if P["be"] else None), trail_R=P["trail"])
                tr.append(dict(tag=tag, bot=nm, d=d, j_ein=k, j_aus=kx, pkt=p - KOST, R=abs(e0 - sl)))
        if len(r): spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min()); schluss.append(C[r[-1]])
        abend = ii[MI[ii] >= 1080]
    return pd.DataFrame(tr).dropna()

def kennz(T, P, jahre):
    X = g2["regeln"](T, P); tj = pd.Series(JA, index=TAG).groupby(level=0).first()
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if jahre[0] <= tj.get(t, 0) <= jahre[1]))); y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0)
    yj = pd.Series(kal).map(tj).to_numpy(); out = {"Trades": len(X), "PF": round(pf(X.usd.values), 3), "Sharpe": round(y.mean() / y.std() * np.sqrt(252), 3),
                                                   "$/Monat": round(y.sum() / (len(kal) / 21.0)), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min())}
    for j in range(jahre[0], jahre[1] + 1):
        z = y[yj == j]; out[f"Sharpe {j}"] = round(z.mean() / z.std() * np.sqrt(252), 2) if z.std() > 0 else np.nan
    return out

FAM = {"A-Schwelle": [("A Schwelle 0,10", dict(aK=0.10)), ("A Schwelle 0,20", dict(aK=0.20)), ("A Schwelle 0,25", dict(aK=0.25))],
       "A-Fenster": [("A Fenster 10 Min", dict(aMin=10)), ("A Fenster 20 Min", dict(aMin=20))],
       "A-Stop": [("A Stop 0,20", dict(aStop=0.20)), ("A Stop 0,30", dict(aStop=0.30))],
       "B-Stop": [("B Stop 0,25", dict(bStop=0.25)), ("B Stop 0,35", dict(bStop=0.35)), ("B Stop 0,40", dict(bStop=0.40))],
       "Ziel": [("Ziel 1,5R", dict(aZiel=1.5, bZiel=1.5)), ("Ziel 2,5R", dict(aZiel=2.5, bZiel=2.5)), ("Ziel 3R", dict(aZiel=3.0, bZiel=3.0))],
       "Zeitausstieg": [("Ausstieg 13:00", dict(ausMin=780)), ("Ausstieg 14:00", dict(ausMin=840)), ("Ausstieg 15:00", dict(ausMin=900))],
       "Break-even": [("Break-even ab +1R", dict(be=True))],
       "Nachziehen": [("Stop nachziehen 1R ab +1R", dict(trail=1.0)), ("Stop nachziehen 1,5R ab +1R", dict(trail=1.5))],
       "B-Fenster": [("B bis 11:00", dict(bBis=660)), ("B bis 13:00", dict(bBis=780))],
       "Tagessperre": [("Sperre 400 $", dict(limit=400.0)), ("Sperre 800 $", dict(limit=800.0))],
       "Trend": [("Trendfilter 20 Tage", dict(trend=True))],
       "Overnight-Level": [("B auch Overnight-Hoch/-Tief", dict(onLevel=True))],
       "Groesse": [("Risiko 600 $ je Trade", dict(risiko=600.0, rMax=400.0))]}

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "entwicklung"; pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    if modus == "entwicklung":
        JR = (2021, 2023); B0 = kennz(kandidaten(BASIS, *JR), BASIS, JR); print("BASIS Fassung 5, 2021-23:", B0); zeilen = [dict(Familie="-", Aenderung="Basis Fassung 5", **B0)]
        for fam, liste in FAM.items():
            for nm, ae in liste:
                P = dict(BASIS, **ae); K = kennz(kandidaten(P, *JR), P, JR); zeilen.append(dict(Familie=fam, Aenderung=nm, **K)); print(nm, "fertig", flush=True)
        R = pd.DataFrame(zeilen)
        R["besser gesamt"] = (R.Sharpe > B0["Sharpe"]) & (R.PF > B0["PF"])
        R["Jahre besser"] = sum((R[f"Sharpe {j}"] > B0[f"Sharpe {j}"]).astype(int) for j in range(2021, 2024))
        R["Nachbar ok"] = [((R.Familie == f) & (R.Aenderung != a) & R["besser gesamt"]).any() or len(FAM.get(f, [1])) == 1 for f, a in zip(R.Familie, R.Aenderung)]
        R["VERBESSERUNG"] = R["besser gesamt"] & (R["Jahre besser"] >= 2) & R["Nachbar ok"]; R.loc[0, "VERBESSERUNG"] = False
        print(R.to_string(index=False)); R.to_csv("nacht/r606_entwicklung.csv", index=False)
        gew = R[R.VERBESSERUNG].sort_values("Sharpe", ascending=False).drop_duplicates("Familie")
        ae = {}
        for nm in gew.Aenderung: ae.update(dict(next(x for l in FAM.values() for x in l if x[0] == nm)[1]))
        if len(gew):
            P = dict(BASIS, **ae); K = kennz(kandidaten(P, *JR), P, JR); print("\nKOMBINATION (Entwicklung):", list(gew.Aenderung), K)
        json.dump({"erstellt": "VOR dem Blick auf 2024-2026", "gewinner": list(gew.Aenderung), "aenderungen": ae, "basis_entwicklung": B0,
                   "urteil": "VERBESSERT, wenn Sharpe UND PF 2024-26 hoeher als Basis UND Sharpe in >= 2 von 3 Testjahren hoeher"}, open("nacht/r606_vorab.json", "w"), indent=1, ensure_ascii=False, default=float)
        print("VORAB festgeschrieben:", list(gew.Aenderung), ae)
    if modus == "test":
        V = json.load(open("nacht/r606_vorab.json")); JR = (2024, 2026)
        P = dict(BASIS, **V["aenderungen"]); B = kennz(kandidaten(BASIS, *JR), BASIS, JR); K = kennz(kandidaten(P, *JR), P, JR)
        R = pd.DataFrame([dict(Variante="Basis Fassung 5", **B), dict(Variante="Kombination " + " + ".join(V["gewinner"]), **K)]); print(R.to_string(index=False))
        jb = sum(int(K[f"Sharpe {j}"] > B[f"Sharpe {j}"]) for j in range(2024, 2027)); ok = K["Sharpe"] > B["Sharpe"] and K["PF"] > B["PF"] and jb >= 2
        print(f"\nVORAB-URTEIL Test 2024-26: {'VERBESSERT' if ok else 'NICHT verbessert'} (Testjahre besser: {jb}/3)"); R.to_csv("nacht/r606_test.csv", index=False)
