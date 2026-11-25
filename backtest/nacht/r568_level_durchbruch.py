# r568: Ist "Durchbruch durch ein frisches Level" ein allgemeines Prinzip? Erste Beruehrung je Level (09:30-15:00 NY), Abpraller (Limit am Level, Fuellung 1 Tick
# durch) vs. Durchbruch (= Gegenrichtung zum gleichen Zeitpunkt/Kurs). Stop 0,15/0,3 x ATR (14-Tage-RTH-Spanne), Ziel 2R/3R, raus 15:55, gepruefte Maschine (ict_lib v2).
# Level: L1 Vortages-RTH-Hoch/Tief | L2 Vorwochen-Hoch/Tief (frisch = seit Wochenende unberuehrt) | L3 Nachtsitzung-Hoch/Tief (18:00-09:29) |
#        L4 Malaysian SnR Tag (fresh A/V) | L5 Malaysian SnR Woche (fresh A/V). Level, durch die schon eroeffnet wurde, zaehlen nicht.
# Zeitraeume: NQ 2010-2018 (Kosten + R-Grenzen kursproportional zum ROHkurs) | MNQ 2019-2022 | MNQ 2023-2026 (1,74 Pkt).
# VORAB FESTGELEGTES URTEIL: Prinzip bestaetigt, wenn bei >= 3 der 5 Level-Arten der Median-PF des Durchbruchs in ALLEN drei Zeitraeumen >= 1,10 ist.
import sys, os, itertools, time; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
import ict_lib as I
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

def ereignisse(pfad):
    D = I.lade_daten(pfad); D["CROH"] = pd.read_parquet(pfad, columns=["c"]).c.to_numpy(np.float64)
    O, H, L, C, MI, TAG, WT = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT"))
    rth = (MI >= 570) & (MI < 960) & (WT < 5); idx = np.flatnonzero(rth)
    u, st = np.unique(TAG[idx], return_index=True); en = np.r_[st[1:], len(idx)]
    tage = [(int(t_), idx[a:b]) for t_, a, b in zip(u, st, en) if b - a >= 300]
    rng = np.array([H[ii].max() - L[ii].min() for _, ii in tage]); atr = pd.Series(rng).rolling(14).mean().shift(1).to_numpy()
    ev = {k: [] for k in ("L1", "L2", "L3", "L4", "L5")}              # (Minute, Level, Rolle +1 Unterst./-1 Widerst., ATR)
    def erste_beruehrung(art, ii, lv, rolle, a):
        fen = ii[(MI[ii] >= 570) & (MI[ii] < 900)]
        if len(fen) == 0: return
        if (rolle == -1 and O[fen[0]] >= lv) or (rolle == 1 and O[fen[0]] <= lv): return          # schon durch eroeffnet
        hit = np.flatnonzero(H[fen] >= lv) if rolle == -1 else np.flatnonzero(L[fen] <= lv)
        if len(hit): ev[art].append((fen[hit[0]], lv, rolle, a))
    wochen_hl = {}
    for k in range(15, len(tage)):
        t_, ii = tage[k]; a = atr[k]
        if not np.isfinite(a): continue
        _, iv = tage[k - 1]
        erste_beruehrung("L1", ii, H[iv].max(), -1, a); erste_beruehrung("L1", ii, L[iv].min(), 1, a)
        # L3 Nachtsitzung: alle Minuten zwischen Ende Vortag-RTH und 09:30 heute
        nacht = np.arange(iv[-1] + 1, ii[0])
        if len(nacht) > 30: erste_beruehrung("L3", ii, H[nacht].max(), -1, a); erste_beruehrung("L3", ii, L[nacht].min(), 1, a)
        # L2 Vorwoche: Woche = Kalenderwoche des NY-Tages
        wk = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=t_)).isocalendar()
        wk_key = (wk[0], wk[1])
        if wk_key not in wochen_hl:
            vor = [(tt, jj) for tt, jj in tage[max(0, k - 10):k] if ((pd.Timestamp("2000-01-01") + pd.Timedelta(days=tt)).isocalendar()[:2]) != wk_key]
            if vor:
                letzte_wk = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=vor[-1][0])).isocalendar()[:2]
                jj = np.concatenate([j_ for tt, j_ in vor if (pd.Timestamp("2000-01-01") + pd.Timedelta(days=tt)).isocalendar()[:2] == letzte_wk])
                wochen_hl[wk_key] = (H[jj].max(), L[jj].min(), jj[-1])
        if wk_key in wochen_hl:
            wh, wl, wend = wochen_hl[wk_key]; seit = np.arange(wend + 1, ii[0])
            if len(seit) == 0 or H[seit].max() < wh: erste_beruehrung("L2", ii, wh, -1, a)
            if len(seit) == 0 or L[seit].min() > wl: erste_beruehrung("L2", ii, wl, 1, a)
    atr_min = np.full(len(C), np.nan)
    for k in range(15, len(tage)): atr_min[tage[k][1]] = atr[k]
    for art, tfm in (("L4", 1440), ("L5", 7 * 1440)):
        o, h, l, c, i0h, endh, atr_h = I.htf_kerzen(D, tfm); e_i, e_lv, e_ro, e_art, e_atr = I.msnr(o, h, l, c, endh, atr_h, H, L, C, 120)[:5]
        m = (e_art == 0) & (MI[e_i] >= 570) & (MI[e_i] < 900) & (WT[e_i] < 5) & np.isfinite(atr_min[e_i])
        ev[art] = list(zip(e_i[m], e_lv[m], e_ro[m], atr_min[e_i[m]]))
    return D, ev

def auswerten(D, ev, jahre, skaliert):
    JAHR = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(JAHR).median(); erg = []
    for art in ev:
        E_ = np.array(ev[art], dtype=float)
        if len(E_) == 0: continue
        o_ = np.argsort(E_[:, 0], kind="stable"); E_ = E_[o_]
        ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64); a = E_[:, 3]
        for sf, rr in itertools.product((0.15, 0.3), (2.0, 3.0)):
            res = {0: [], 1: []}
            for (y0, y1) in jahre:
                for y in range(y0, y1 + 1):
                    m = JAHR[ei] == y
                    if m.sum() == 0: continue
                    f = kurs[y] / 20000.0 if skaliert else 1.0
                    R = np.clip(sf * a[m], 4 * f, 150 * f)
                    out, fi, ex = I.sim(ei[m], ro[m], np.zeros(m.sum(), np.int64), lv[m], lv[m] - ro[m] * R, np.full(m.sum(), rr), ei[m] + 1,
                                        D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
                    for v in (0, 1):
                        x = out[fi >= 0, v]; res[v].append(x[~np.isnan(x)] / f)
            for v, name in ((0, "Abpraller"), (1, "Durchbruch")):
                x = np.concatenate(res[v]) if res[v] else np.array([])
                erg.append({"Level": art, "Stop": sf, "Ziel": rr, "Art": name, "N": len(x), "PF": round(pf(x), 2) if len(x) else np.nan})
    return pd.DataFrame(erg)

if __name__ == "__main__":
    t0 = time.time()
    Dn, evn = ereignisse("daten/nq_1m_db.parquet"); Dm, evm = ereignisse("daten/mnq_1m_db.parquet")
    print("Ereignisse NQ:", {k: len(v) for k, v in evn.items()}, "| MNQ:", {k: len(v) for k, v in evm.items()}, f"({time.time() - t0:.0f}s)", flush=True)
    A = auswerten(Dn, {k: [e for e in v if Dn["JAHR"][e[0]] <= 2018] for k, v in evn.items()}, [(2010, 2018)], True).assign(Zeitraum="NQ 2010-18")
    B = auswerten(Dm, evm, [(2019, 2022)], False).assign(Zeitraum="MNQ 2019-22")
    Cc = auswerten(Dm, evm, [(2023, 2026)], False).assign(Zeitraum="MNQ 2023-26")
    R = pd.concat([A, B, Cc]); R.to_csv("nacht/r568_level_durchbruch.csv", index=False)
    T = R.pivot_table(index=["Level", "Art", "Stop", "Ziel"], columns="Zeitraum", values="PF")[["NQ 2010-18", "MNQ 2019-22", "MNQ 2023-26"]]
    Nn = R.pivot_table(index=["Level", "Art", "Stop", "Ziel"], columns="Zeitraum", values="N")[["NQ 2010-18", "MNQ 2019-22", "MNQ 2023-26"]]
    pd.set_option("display.width", 220); print(T.round(2).to_string()); print("\nN je Zeitraum (Mittel je Level/Art):"); print(Nn.groupby(level=[0, 1]).mean().round(0).to_string())
    M = T.groupby(level=["Level", "Art"]).median()
    print("\nMedian-PF je Level-Art:"); print(M.round(2).to_string())
    ok = M.xs("Durchbruch", level="Art"); bestanden = (ok >= 1.10).all(axis=1)
    print(f"\nDurchbruch in ALLEN drei Zeitraeumen Median-PF >= 1,10: {list(bestanden[bestanden].index)} -> {bestanden.sum()} von {len(bestanden)} Level-Arten -> "
          f"{'PRINZIP BESTAETIGT' if bestanden.sum() >= 3 else 'Prinzip NICHT bestaetigt'}")
    print(f"Laufzeit {time.time() - t0:.0f}s")
