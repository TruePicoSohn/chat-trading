# r577: Haelt der einzige 16-Jahre-Ueberlebende (Malaysian-SnR-Tagesdurchbruch) auf ANDEREN Maerkten? (Ziel: mehr Trades fuer MFFU, haertester Aussertest)
# Regel UNVERAENDERT aus r568/r575: erste Beruehrung eines frischen MSNR-Tageslevels 09:30-15:00 NY, Durchbruch (= Gegenrichtung der Limit-Fuellung am Level),
#   Stop sf x ATR14 (RTH-Tagesspanne, nur Vortage), Ziel rr x R, raus 15:55. Varianten sf {0,15; 0,3} x rr {2; 3}. Gepruefte Maschine ict_lib.sim.
# Maerkte (HistData-CFD 1 Min, voruebergehend geladen, danach geloescht): Nasdaq-CFD (KALIBRIERUNG: muss dem NQ-Future nahe kommen), S&P 500 (-> MES),
#   Gold (-> MGC), Rohoel WTI (-> MCL). Referenz: NQ-Future 2010-18 + MNQ 2019-26 (wie bisher).
# Kosten je Runde = echter Micro-Kontrakt heute (2,48 $ Gebuehr + 2 Ticks): MNQ 1,74 Pkt | MES 0,996 Pkt | MGC 0,448 $ | MCL 0,0448 $, als Anteil am Kurs 2026
#   und je Jahr kursproportional. Preise werden mit 0,25/Tick skaliert, damit die Limit-Fuellung "1 Tick durch" in jedem Markt genau 1 echter Tick ist.
#   R-Grenzen: 0,02 % .. 3 % vom Kurs (die obere Grenze greift praktisch nie; beim NQ entspricht das der bisherigen Untergrenze 4 Pkt bei 20.000).
# Ergebnisse je Trade in Basispunkten des Kurses (gleiches Gewicht fuer jedes Jahr). Haelften: bis 2018 | ab 2019.
# VORAB-URTEIL je Markt: bestaetigt, wenn der Median-PF der 4 Varianten (Durchbruch) in BEIDEN Haelften >= 1,10 ist und N >= 100 je Haelfte.
#   Kalibrierung gilt als bestanden, wenn der Nasdaq-CFD in beiden Haelften innerhalb +-0,15 PF des NQ-Futures liegt.
# Teil 2 (nur wenn mind. ein Nicht-Nasdaq-Markt bestaetigt): Mehrmarkt-Buendel (MNQ + bestaetigte Maerkte, Variante 0,3 ATR / 2R) durch den MFFU-Simulator (r575).
import sys, time, warnings, itertools, os; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import ict_lib as I
exec(open("nacht/r568_level_durchbruch.py").read().split('if __name__ == "__main__":')[0])
HD = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/histdata/"
MAERKTE = [("Nasdaq-CFD (Kalibrierung)", "NSXUSD", 0.25, 1.74, 2.0), ("S&P 500 -> MES", "SPXUSD", 0.25, 0.996, 5.0),
           ("Gold -> MGC", "XAUUSD", 0.10, 0.448, 10.0), ("Rohoel WTI -> MCL", "WTIUSD", 0.01, 0.0448, 100.0)]
VARIANTEN = list(itertools.product((0.15, 0.3), (2.0, 3.0)))

def skaliert(sym, tick):
    K = pd.read_parquet(HD + f"{sym}_1m.parquet"); k = 0.25 / tick
    for c in "ohlc": K[c] = K[c] * k
    p = HD + f"{sym}_skal.parquet"; K.to_parquet(p); return p, k

def laeufe(D, ev, frac, jahre=None, mit_trades=False):
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); E_ = np.array(ev["L4"], float); E_ = E_[np.argsort(E_[:, 0], kind="stable")]
    ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64); a = E_[:, 3]; erg = {}
    for sf, rr in VARIANTEN:
        x = {0: [], 1: []}; yy = []; tr = []
        for y in sorted(set(J[ei])):
            if jahre and not (jahre[0] <= y <= jahre[1]): continue
            m = J[ei] == y; P = kurs[y]; lo, hi = 2e-4 * P, 0.03 * P; R = np.clip(sf * a[m], lo, hi)
            out, fi, ex = I.sim(ei[m], ro[m], np.zeros(m.sum(), np.int64), lv[m], lv[m] - ro[m] * R, np.full(m.sum(), rr), ei[m] + 1,
                                D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], frac * P, 955, lo, hi)
            for v in (0, 1):
                ok = (fi >= 0) & ~np.isnan(out[:, v]); x[v].append(out[ok, v] / P * 1e4)
                if v == 1: yy.append(np.full(ok.sum(), y))
            if mit_trades and (sf, rr) == (0.3, 2.0):
                ok = (fi >= 0) & ~np.isnan(out[:, 1]); lvm, rom, Om = lv[m][ok], ro[m][ok], D["O"][fi[ok]]
                gap = ((rom == 1) & (Om <= lvm - I.TICK)) | ((rom == -1) & (Om >= lvm + I.TICK)); e = np.where(gap, Om, lvm)
                Ra = (e - (lvm - rom * R[ok])) * rom; Ra = np.where(Ra > 0, Ra, R[ok])
                tr.append(pd.DataFrame({"tag": D["TAG"][fi[ok]], "mi": D["MI"][fi[ok]], "R": out[ok, 1] / Ra, "Ranteil": Ra / P}))
        erg[(sf, rr)] = (np.concatenate(x[0]), np.concatenate(x[1]), np.concatenate(yy), pd.concat(tr) if tr else None)
    return erg

def tabelle(name, erg):
    z = []
    for (sf, rr), (bo, du, yy, _) in erg.items():
        for hn, hm in (("bis 2018", yy <= 2018), ("ab 2019", yy >= 2019)):
            z.append({"Markt": name, "Stop": sf, "Ziel": rr, "Haelfte": hn, "N": int(hm.sum()), "PF Durchbruch": round(pf(du[hm]), 2), "PF Abpraller": round(pf(bo[hm]), 2)})
    return pd.DataFrame(z)

if __name__ == "__main__":
    t0 = time.time(); pd.set_option("display.width", 220); T = []; ERG = {}
    # Referenz NQ-Future (Kosten 1,74 Pkt bei 20.000 -> Anteil 8,7e-5, wie bisher kursproportional)
    Dn, evn = ereignisse("daten/nq_1m_db.parquet"); Dm, evm = ereignisse("daten/mnq_1m_db.parquet")
    en = laeufe(Dn, evn, 1.74 / 20000, (2010, 2018))
    # MNQ ab 2019: feste 1,74 Pkt und R-Grenzen 4..150 Pkt wie im bisherigen Protokoll; Ergebnis in bp des Jahreskurses
    J = Dm["JAHR"]; kursm = pd.Series(Dm["CROH"]).groupby(J).median(); em = {}
    E_ = np.array(evm["L4"], float); E_ = E_[np.argsort(E_[:, 0], kind="stable")]; ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64); a = E_[:, 3]
    for sf, rr in VARIANTEN:
        x = {0: [], 1: []}; yy = []
        for y in range(2019, 2027):
            m = J[ei] == y
            if m.sum() == 0: continue
            P = kursm[y]; R = np.clip(sf * a[m], 4.0, 150.0)
            out, fi, ex = I.sim(ei[m], ro[m], np.zeros(m.sum(), np.int64), lv[m], lv[m] - ro[m] * R, np.full(m.sum(), rr), ei[m] + 1,
                                Dm["O"], Dm["H"], Dm["L"], Dm["C"], Dm["MI"], Dm["TAG"], 1.74, 955, 4.0, 150.0)
            for v in (0, 1):
                ok = (fi >= 0) & ~np.isnan(out[:, v]); x[v].append(out[ok, v] / P * 1e4)
                if v == 1: yy.append(np.full(ok.sum(), y))
        b0 = en[(sf, rr)]; em[(sf, rr)] = (np.r_[b0[0], np.concatenate(x[0])], np.r_[b0[1], np.concatenate(x[1])], np.r_[b0[2], np.concatenate(yy)], None)
    ERG["NQ-Future (Referenz)"] = em; T.append(tabelle("NQ-Future (Referenz)", em)); del Dn, Dm
    for name, sym, tick, kost, dollar in MAERKTE:
        if not os.path.exists(HD + f"{sym}_1m.parquet"): print(f"{name}: keine Daten"); continue
        p, k = skaliert(sym, tick); D, ev = ereignisse(p); kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median()
        frac = kost * k / kurs[kurs.index.max()]; print(f"{name}: Daten {D['JAHR'].min()}-{D['JAHR'].max()}, Kurs 2026 {kurs[kurs.index.max()] / k:.2f}, Kosten {1e4 * frac:.2f} bp/Runde, "
                                                          f"L4-Ereignisse {len(ev['L4'])} ({time.time() - t0:.0f}s)", flush=True)
        ERG[name] = laeufe(D, ev, frac); T.append(tabelle(name, ERG[name])); del D
    T = pd.concat(T); T.to_csv("nacht/r577_msnr_maerkte.csv", index=False)
    print("\nAlle Varianten:"); print(T.to_string(index=False))
    M = T.groupby(["Markt", "Haelfte"], sort=False).agg(**{"Median-PF Durchbruch": ("PF Durchbruch", "median"), "Median-PF Abpraller": ("PF Abpraller", "median"), "N min": ("N", "min")})
    print("\nMedian der 4 Varianten:"); print(M.to_string())
    ref = M.loc["NQ-Future (Referenz)"]["Median-PF Durchbruch"]
    if "Nasdaq-CFD (Kalibrierung)" in M.index.get_level_values(0):
        cfd = M.loc["Nasdaq-CFD (Kalibrierung)"]["Median-PF Durchbruch"]; kal = (abs(cfd - ref) <= 0.15).all()
        print(f"\nKALIBRIERUNG Nasdaq-CFD vs NQ-Future: {cfd.round(2).to_dict()} vs {ref.round(2).to_dict()} -> {'BESTANDEN' if kal else 'NICHT bestanden (CFD-Daten fuer diese Regel unzuverlaessig)'}")
    bestaetigt = []
    for name, *_ in MAERKTE[1:]:
        if name not in M.index.get_level_values(0): continue
        X = M.loc[name]; ok = (X["Median-PF Durchbruch"] >= 1.10).all() and (X["N min"] >= 100).all()
        print(f"VORAB-URTEIL {name}: {'BESTAETIGT' if ok else 'nicht bestaetigt'} ({X['Median-PF Durchbruch'].round(2).to_dict()})"); bestaetigt += [name] if ok else []
    for name in ERG:
        bo, du, yy, _ = ERG[name][(0.3, 2.0)]
        print(f"  Jahre {name} (0,3 ATR / 2R): " + " ".join(f"{y}:{pf(du[yy == y]):.2f}" for y in sorted(set(yy))))
    print(f"Laufzeit {time.time() - t0:.0f}s")
