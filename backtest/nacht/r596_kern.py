# r596: Robuste Kerne verbessern statt neue Signale (Lektion 172). V3 Noise-Area (16 J. robust, 54/54 Nachbarn) und MSNR-Durchbruch (eigener 16-J.-Ueberlebender).
# VORAB festgelegt: (1) V3-ENSEMBLE = Mittel der Tages-Ergebnisse aller 54 Nachbar-Varianten aus r587 (gleiches Gesamtrisiko wie 1 Variante);
# (2) VOLATILITAETS-STEUERUNG: Tagesgewicht w = clip(Median ATR14 der 250 Tage davor / ATR14 Vortag, 0,5, 2,0) - nur Vergangenheit;
# (3) Mischung V3 + MSNR, Gewichte nach gleichem Risiko, geschaetzt NUR auf NQ 2010-18 und dann fest.
# URTEIL: eine Aenderung gilt als Verbesserung nur, wenn die Sharpe/Jahr in ALLEN drei Zeitraeumen (NQ 2010-18, MNQ 2019-22, MNQ 2023-26) hoeher ist.
# Danach MFFU Builder 50K (Regeln r575, 70 $ einmalig je Versuch wie r590) fuer die Mischung alt vs. neu, Start jeden Monat 2010-08..2024-11, je 24 Monate.
import sys, time, itertools, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g7 = {"__name__": "modul"}; exec(open("nacht/r587_v3_noise_nachbarn.py").read().rsplit('if __name__ == "__main__":', 1)[0], g7)
g75 = {"__name__": "modul"}; exec(open("nacht/r575_mffu_2k.py").read().rsplit('if __name__ == "__main__":', 1)[0], g75)
EPOCHE = g75["EPOCHE"]; laden, Ausfuehrung, v3_var, tagesbalken = g7["laden"], g7["Ausfuehrung"], g7["v3_var"], g7["tagesbalken"]
sh = lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else np.nan

def konto2_bauen():
    ksrc = open("nacht/r575_mffu_2k.py").read(); i_def = ksrc.index("def konto("); ksrc = ksrc[i_def:ksrc.index('if __name__ == "__main__":', i_def)]
    for a, b in (("def konto(kal, tr, i0, i1, risiko, preis=107.0):", "def konto2(kal, tr, i0, i1, risiko, preis=70.0):"),
                 ("naechste_gebuehr = kal[i0] + 30", "naechste_gebuehr = kal[i0] + 10**9"), ("naechste_gebuehr = t + 30", "naechste_gebuehr = t + 10**9")):
        assert ksrc.count(a) == 1; ksrc = ksrc.replace(a, b)
    g = dict(g75); exec(ksrc, g); return g["konto2"]

if __name__ == "__main__":
    t0 = time.time(); DS = {k: laden(p) for k, p in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}
    Dn, Dm = DS["nq"], DS["mnq"]
    kal = np.array(sorted(set([int(t) for t in np.unique(Dn["TAG"][(Dn["JAHR"] <= 2018) & (Dn["MI"] == 600)])] + [int(t) for t in np.unique(Dm["TAG"][(Dm["JAHR"] >= 2019) & (Dm["MI"] == 600)])])))
    jahr = (EPOCHE + pd.to_timedelta(kal, unit="D")).year.to_numpy(); zr = {"NQ 2010-18": jahr <= 2018, "MNQ 2019-22": (jahr >= 2019) & (jahr <= 2022), "MNQ 2023-26": jahr >= 2023}
    # ATR (normiert wie die Punkte: NQ / f) je Handelstag, Gewicht w
    atr = {}
    for key, (y0, y1) in (("nq", (2010, 2018)), ("mnq", (2019, 2026))):
        D = DS[key]; DB = tagesbalken(D); kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median()
        for ts, a in DB.atr14_v.items():
            y = (EPOCHE + pd.Timedelta(days=int(ts))).year
            if y0 <= y <= y1 and np.isfinite(a): atr[int(ts)] = a / (kurs[y] / 20000.0 if key == "nq" else 1.0)
    A = pd.Series(atr).reindex(kal); ref = A.rolling(250, min_periods=60).median().shift(1); W = (ref / A).clip(0.5, 2.0).fillna(1.0).to_numpy()
    # V3: 54 Varianten -> Tages-Punkte
    V = {}
    for lb, mult, vt, takt in itertools.product((10, 14, 20), (0.8, 1.0, 1.2), (True, False), (15, 30, 60)):
        T = []
        for key, (y0, y1) in (("nq", (2010, 2018)), ("mnq", (2019, 2026))):
            D = DS[key]; kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median()
            for y in range(y0, y1 + 1):
                f = kurs[y] / 20000.0 if key == "nq" else 1.0
                T += [(e["tag"], e["pnl_streng"] / f) for e in v3_var(D, Ausfuehrung(D, "min", f), (y, y), lb, mult, vt, takt)]
        V[(lb, mult, vt, takt)] = pd.DataFrame(T, columns=["tag", "pkt"]).groupby("tag").pkt.sum().reindex(kal, fill_value=0.0).to_numpy()
    print(f"V3-Varianten fertig ({time.time() - t0:.0f}s)", flush=True)
    v3 = V[(14, 1.0, True, 30)]; v3e = np.mean(list(V.values()), axis=0)
    m = pd.concat([g75["strom_msnr"]("daten/nq_1m_db.parquet", (2010, 2018), True, 0.3), g75["strom_msnr"]("daten/mnq_1m_db.parquet", (2019, 2026), False, 0.3)])
    ms = pd.DataFrame({"tag": m.tag, "pkt": m.R * m.Req}).groupby("tag").pkt.sum().reindex(kal, fill_value=0.0).to_numpy()
    S = {"V3 (Original)": v3, "V3-Ensemble (54)": v3e, "V3 + Vol-Steuerung": v3 * W, "V3-Ensemble + Vol-Steuerung": v3e * W, "MSNR": ms, "MSNR + Vol-Steuerung": ms * W}
    trn = zr["NQ 2010-18"]
    for nm_a, nm_b, lbl in (("V3 (Original)", "MSNR", "Mischung alt: V3 + MSNR"), ("V3-Ensemble + Vol-Steuerung", "MSNR + Vol-Steuerung", "Mischung neu: V3-Ens.+Vol + MSNR+Vol")):
        a, b = S[nm_a], S[nm_b]; wa, wb = 1 / a[trn].std(), 1 / b[trn].std(); s_ = (wa + wb) / 2; wa, wb = wa / s_, wb / s_      # gleiches Risiko, nur 2010-18
        S[lbl] = wa * a + wb * b; print(f"{lbl}: Gewichte (nur 2010-18 geschaetzt) {nm_a} {wa:.2f} / {nm_b} {wb:.2f}")
    R = pd.DataFrame({nm: {**{f"Sharpe {k}": round(sh(x[v]), 2) for k, v in zr.items()}, "Sharpe gesamt": round(sh(x), 2), "$/Jahr je Einheit": round(x.mean() * 252 * 2),
                           "max. Rueckgang $": round(((x.cumsum() - np.maximum.accumulate(x.cumsum())).min()) * 2), "schlechtester Tag $": round(x.min() * 2)} for nm, x in S.items()}).T
    pd.set_option("display.width", 250); print(R.to_string())
    for neu, alt in (("V3-Ensemble (54)", "V3 (Original)"), ("V3 + Vol-Steuerung", "V3 (Original)"), ("V3-Ensemble + Vol-Steuerung", "V3 (Original)"),
                     ("MSNR + Vol-Steuerung", "MSNR"), ("Mischung neu: V3-Ens.+Vol + MSNR+Vol", "Mischung alt: V3 + MSNR")):
        bes = all(R.at[neu, f"Sharpe {k}"] > R.at[alt, f"Sharpe {k}"] for k in zr); print(f"  {neu} vs {alt}: {'VERBESSERUNG (alle 3 Zeitraeume)' if bes else 'keine Verbesserung in allen 3'}")
    R.to_csv("nacht/r596_kern.csv")
    # MFFU Builder 50K, 70 $ einmalig je Versuch: Mischung alt vs neu, Kontrakte = k x Gewicht (Tagesgewicht gerundet)
    konto2 = konto2_bauen(); starts = [np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m_:02d}-01") - EPOCHE).days)[0] for y in range(2010, 2025) for m_ in range(1, 13)
                                        if pd.Timestamp("2010-08-01") <= pd.Timestamp(f"{y}-{m_:02d}-01") <= pd.Timestamp("2024-11-01")]
    zeilen = []
    for lbl in ("Mischung alt: V3 + MSNR", "Mischung neu: V3-Ens.+Vol + MSNR+Vol"):
        x = S[lbl]
        for k in (2, 3, 4, 6):
            tr = {int(t): [(float(x[i] * k), 1.0)] for i, t in enumerate(kal) if x[i] != 0}
            NET, MP = [], []
            for s in starts:
                ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=24) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
                mon, ev, anz, erste = konto2(kal, tr, s, i1, 2.0)
                mm = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=q)).strftime("%Y-%m") for q in range(24)]
                aus = np.array([mon.get(q, [0, 0])[0] for q in mm]); geb = sum(v[1] for v in mon.values()); NET.append(aus.sum() - geb); MP.append((aus > 0).mean())
            NET = np.array(NET); zeilen.append({"Mischung": lbl, "k": k, "Netto 24 Mon. Median $": round(np.median(NET)), "25 %": round(np.percentile(NET, 25)),
                                                "schlechteste 5 %": round(np.percentile(NET, 5)), "Verlust-Faelle %": round(100 * (NET < 0).mean()), "Monate mit Auszahlung %": round(100 * np.mean(MP))})
    M = pd.DataFrame(zeilen); print("\nMFFU Builder 50K (70 $ einmalig je Versuch, 24 Monate):"); print(M.to_string(index=False)); M.to_csv("nacht/r596_mffu.csv", index=False)
    print(f"Laufzeit {time.time() - t0:.0f}s")
