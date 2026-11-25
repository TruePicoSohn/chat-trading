# r589: Bots kombinieren (Nutzer 25.11.: "was denkst du, wenn man die besten Bots kombiniert? mehr Trades, mehr Gewinn"). 16 Jahre, STRENGE Kosten (1,74 Pkt),
# je 1 MNQ, NQ 2010-18 kursproportional auf 20.000 skaliert. Stroeme (alle aus geprueftem Code):
#   V3 Noise-Area (robust, r587) | MSNR-Tagesdurchbruch 0,3 ATR 2R (einziger eigener 16-J.-Ueberlebender) | VB 85 (nur 2023-26 stark) |
#   FVG-Kante 10m Ziel MSNR-4h (knapp nicht robust, r578b) | V1 5-Min-ORB (laesst nach)
# Gemessen: Tages-PnL je Strom, Korrelationen, Sharpe/Jahr einzeln und kombiniert (gleiche Kontrakte / gleiches Risiko), je Zeitraum; MFFU Builder 50K fuer die besten Mischungen.
import sys, time, itertools, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g5 = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g5)
g75 = {"__name__": "modul"}; exec(open("nacht/r575_mffu_2k.py").read().rsplit('if __name__ == "__main__":', 1)[0], g75)
g81 = {"__name__": "modul"}; exec(open("nacht/r581_mffu_fvg.py").read().rsplit('if __name__ == "__main__":', 1)[0], g81)
konto, EPOCHE = g75["konto"], g75["EPOCHE"]

def pine_strom(fn, DS, DB):
    T = []
    for key, jahre in (("nq", (2010, 2018)), ("mnq", (2019, 2026))):
        D = DS[key]; kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median()
        for y in range(jahre[0], jahre[1] + 1):
            f = kurs[y] / 20000.0 if key == "nq" else 1.0
            T += [(e["tag"], e["pnl_streng"] / f) for e in fn(D, g5["Ausfuehrung"](D, "min", f), (y, y), key, DB)]
    return pd.DataFrame(T, columns=["tag", "pkt"])

if __name__ == "__main__":
    t0 = time.time(); DS = {k: g5["laden"](p) for k, p in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}
    DB = {k: g5["tagesbalken"](D) for k, D in DS.items()}; ST = {}
    ST["V3 Noise-Area"] = pine_strom(lambda D, X, j, k, DB: g5["v3_noise"](D, X, j), DS, DB)
    ST["VB 85"] = pine_strom(lambda D, X, j, k, DB: g5["vb85"](D, X, DB[k], j), DS, DB)
    ST["V1 ORB"] = pine_strom(lambda D, X, j, k, DB: g5["v1_orb"](D, X, j, (pd.Series(D["CROH"]).groupby(D["JAHR"]).median()[j[0]] / 20000.0 if k == "nq" else 1.0)), DS, DB)
    m = pd.concat([g75["strom_msnr"]("daten/nq_1m_db.parquet", (2010, 2018), True, 0.3), g75["strom_msnr"]("daten/mnq_1m_db.parquet", (2019, 2026), False, 0.3)])
    ST["MSNR-Durchbruch"] = pd.DataFrame({"tag": m.tag, "pkt": m.R * m.Req})
    fv = []
    for pfad, jahre, skal in (("daten/nq_1m_db.parquet", (2010, 2018), True), ("daten/mnq_1m_db.parquet", (2019, 2026), False)):
        D, LV = g81["g78"]["laden"](pfad); S = g81["g78"]["setups_alle"](D, LV, 0.1, 12); fv.append(g81["strom_fvg"](D, S, "A1 FVG 10m Kante Ziel MSNR-4h", jahre, skal)); del D, LV, S
    fv = pd.concat(fv); ST["FVG 10m MSNR-4h"] = pd.DataFrame({"tag": fv.tag, "pkt": fv.R * fv.Req})
    Dn, Dm = DS["nq"], DS["mnq"]
    kal = np.array(sorted(set([int(t) for t in np.unique(Dn["TAG"][(Dn["JAHR"] <= 2018) & (Dn["MI"] == 600)])] + [int(t) for t in np.unique(Dm["TAG"][(Dm["JAHR"] >= 2019) & (Dm["MI"] == 600)])])))
    jahr = (EPOCHE + pd.to_timedelta(kal, unit="D")).year.to_numpy()
    P = pd.DataFrame({nm: X.groupby("tag").pkt.sum().reindex(kal, fill_value=0.0).to_numpy() * 2.0 for nm, X in ST.items()}, index=kal)   # $ je Tag, 1 MNQ
    print(f"Stroeme fertig ({time.time() - t0:.0f}s)\n")
    sh = lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan
    zr = {"2010-18": jahr <= 2018, "2019-22": (jahr >= 2019) & (jahr <= 2022), "2023-26": jahr >= 2023}
    E = pd.DataFrame({nm: {"Trades/Jahr": round(len(ST[nm]) / (len(kal) / 252)), "$/Jahr je MNQ": round(P[nm].mean() * 252), **{f"Sharpe {k}": round(sh(P[nm][v]), 2) for k, v in zr.items()},
                           "Sharpe gesamt": round(sh(P[nm]), 2), "schlechtester Tag $": round(P[nm].min()), "max. Rueckgang $": round((P[nm].cumsum() - P[nm].cumsum().cummax()).min())} for nm in P}).T
    pd.set_option("display.width", 250); print("EINZELN (je 1 MNQ, strenge Kosten):"); print(E.to_string())
    print("\nKORRELATION der Tagesergebnisse:"); print(P.corr().round(2).to_string())
    zeilen = []; kombis = []
    namen = list(P.columns)
    for r in range(2, len(namen) + 1):
        for c in itertools.combinations(namen, r): kombis.append(c)
    for c in kombis:
        X = P[list(c)]; w = 1 / X.std(); w = w / w.sum() * len(c)          # gleiches Risiko (Kehrwert der Tages-Streuung), Summe = Anzahl
        for art, y in (("gleiche Kontrakte", X.sum(axis=1)), ("gleiches Risiko", (X * w).sum(axis=1))):
            zeilen.append({"Mischung": " + ".join(c), "Gewichtung": art, "Anzahl": len(c), **{f"Sharpe {k}": round(sh(y[v]), 2) for k, v in zr.items()}, "Sharpe gesamt": round(sh(y), 2),
                           "$/Jahr": round(y.mean() * 252), "max. Rueckgang $": round((y.cumsum() - y.cumsum().cummax()).min())})
    K = pd.DataFrame(zeilen).sort_values("Sharpe gesamt", ascending=False); K.to_csv("nacht/r589_kombinationen.csv", index=False)
    print("\nBESTE MISCHUNGEN (nach Sharpe gesamt):"); print(K.head(12).to_string(index=False))
    print("\nNur die beiden ROBUSTEN (V3 + MSNR-Durchbruch):"); print(K[K.Mischung.isin(["V3 Noise-Area + MSNR-Durchbruch"])].to_string(index=False))
    # MFFU fuer: V3 allein, V3 + MSNR (robust), beste Mischung - Skalierung k (Kontrakte je Strom = k x Gewicht, gerundet, mind. 1)
    starts = [np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m_:02d}-01") - EPOCHE).days)[0] for y in range(2010, 2026) for m_ in range(1, 13)
              if pd.Timestamp("2010-08-01") <= pd.Timestamp(f"{y}-{m_:02d}-01") <= pd.Timestamp("2025-11-01")]
    beste = K.iloc[0].Mischung.split(" + "); mf = []
    for nm_m, c in (("V3 allein", ["V3 Noise-Area"]), ("V3 + MSNR (robust)", ["V3 Noise-Area", "MSNR-Durchbruch"]), (f"beste: {' + '.join(beste)}", beste)):
        for k in (1, 2, 3, 4, 6):
            tr = {}
            for nm in c:
                for t, p in zip(ST[nm].tag, ST[nm].pkt): tr.setdefault(int(t), []).append((p * k, 1.0))       # k MNQ je Strom
            for t in tr: tr[t] = sorted(tr[t], key=lambda z: 0)
            M, NJ = [], []
            for s in starts:
                ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=12) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
                mon, ev, anz, erste = konto(kal, tr, s, i1, 2.0)
                monate = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=q)).strftime("%Y-%m") for q in range(12)]
                aus = np.array([mon.get(q, [0, 0])[0] for q in monate]); geb = np.array([mon.get(q, [0, 0])[1] for q in monate]); M.append(aus); NJ.append(aus.sum() - geb.sum())
            M = np.array(M); NJ = np.array(NJ)
            mf.append({"Mischung": nm_m, "MNQ je Strom": k, "Monate >= 2.000 $ %": round(100 * (M >= 2000).mean(), 1), "Monate mit Auszahlung %": round(100 * (M > 0).mean(), 1),
                       "Netto/Jahr Median $": round(np.median(NJ)), "Netto/Jahr 25 %": round(np.percentile(NJ, 25)), "Netto/Jahr 75 %": round(np.percentile(NJ, 75))})
    Mf = pd.DataFrame(mf); Mf.to_csv("nacht/r589_mffu.csv", index=False); print("\nMFFU Builder 50K (Start jeden Monat 2010-2025, je 12 Monate):"); print(Mf.to_string(index=False))
    print(f"Laufzeit {time.time() - t0:.0f}s")
