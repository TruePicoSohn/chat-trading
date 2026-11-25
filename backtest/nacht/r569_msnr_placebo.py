# r569: Placebo-Kontrolle fuer den einzigen 16-Jahre-Ueberlebenden (Malaysian SnR Tag, Durchbruch bei erster Beruehrung, r565b/r568 L4).
# Frage: Liegt die Kante am LEVEL - oder funktioniert "Stop-Einstieg + 2R/3R" bei jedem Kurs?
# v1-FEHLER (eigener): Placebo nur an Tagen mit spaeterer echter Beruehrung -> Zukunftswissen (Kurs laeuft sicher weiter bis zum echten Level) -> Placebo aufgeblaeht.
# v2: Placebo an JEDEM RTH-Tag: je Seite ein Zufalls-Level, Entfernung zur 09:30-Eroeffnung (in ATR) zufaellig aus der Verteilung der echten Level-Entfernungen
#     (ermittelt ueber ALLE echten Level beim Tagesbeginn ist nicht noetig: Verteilung der echten Ereignis-Entfernungen reicht als Massstab, gezogen unabhaengig vom Tag).
import sys, itertools; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
import ict_lib as I
exec(open("nacht/r568_level_durchbruch.py").read().split('if __name__ == "__main__":')[0])
def tag_infos(D, jahre):
    O, MI, TAG, WT, H, L = D["O"], D["MI"], D["TAG"], D["WT"], D["H"], D["L"]
    idx = np.flatnonzero((MI >= 570) & (MI < 900) & (WT < 5)); u, st = np.unique(TAG[idx], return_index=True); en = np.r_[st[1:], len(idx)]
    tage = [(t_, idx[a:b]) for t_, a, b in zip(u, st, en) if b - a >= 300 and jahre[0] <= D["JAHR"][idx[a]] <= jahre[1]]
    return tage
def placebo_ev(D, tage, atr_tag, dist_atr, seed):
    O, H, L = D["O"], D["H"], D["L"]; rng = np.random.default_rng(seed); out = []
    for t_, fen in tage:
        a = atr_tag.get(t_)
        if a is None or not np.isfinite(a): continue
        o0 = O[fen[0]]
        for ro in (-1, 1):                                                           # -1 Widerstand ueber, +1 Unterstuetzung unter der Eroeffnung
            lv = o0 - ro * rng.choice(dist_atr) * a
            hit = np.flatnonzero(H[fen] >= lv) if ro == -1 else np.flatnonzero(L[fen] <= lv)
            if len(hit): out.append((fen[hit[0]], lv, ro, a))
    return out
zeilen = []
for name, pfad, jahre, skal in (("NQ 2010-18", "daten/nq_1m_db.parquet", (2010, 2018), True), ("MNQ 2019-26", "daten/mnq_1m_db.parquet", (2019, 2026), False)):
    D, ev = ereignisse(pfad); e4 = [e for e in ev["L4"] if jahre[0] <= D["JAHR"][e[0]] <= jahre[1]]
    echt = auswerten(D, {"L4": e4}, [jahre], skal); echt = echt[echt.Art == "Durchbruch"].set_index(["Stop", "Ziel"]).PF
    tage = tag_infos(D, jahre); atr_tag = {}
    for e in e4: atr_tag[D["TAG"][e[0]]] = e[3]
    rngs = pd.Series({t_: D["H"][f].max() - D["L"][f].min() for t_, f in tage}); atr_all = rngs.rolling(14).mean().shift(1)
    atr_tag = {t_: v for t_, v in atr_all.items()}
    o_tag = {D["TAG"][f[0]]: D["O"][f[0]] for _, f in tage}
    dist_atr = np.array([abs(e[1] - o_tag.get(D["TAG"][e[0]], np.nan)) / e[3] for e in e4]); dist_atr = dist_atr[np.isfinite(dist_atr) & (dist_atr > 0)]
    print(name, "echte Entfernungen (ATR): Median", round(np.median(dist_atr), 2), "| Ereignisse echt", len(e4), flush=True)
    pl = []; n_pl = []
    for seed in range(30):
        pe = placebo_ev(D, tage, atr_tag, dist_atr, seed); n_pl.append(len(pe))
        p = auswerten(D, {"L4": pe}, [jahre], skal); pl.append(p[p.Art == "Durchbruch"].set_index(["Stop", "Ziel"]).PF)
    print(name, "Placebo-Ereignisse je Lauf (Mittel)", int(np.mean(n_pl)), flush=True)
    P = pd.concat(pl, axis=1)
    for k in echt.index:
        zeilen.append({"Zeitraum": name, "Stop": k[0], "Ziel": k[1], "PF echt": echt[k], "PF Placebo Median": round(P.loc[k].median(), 2),
                       "Placebo 90%": round(P.loc[k].quantile(0.9), 2), "Rang echt %": round(100 * (P.loc[k] < echt[k]).mean())})
    print(name, "fertig", flush=True)
pd.set_option("display.width", 200); R = pd.DataFrame(zeilen); print(R.to_string(index=False)); R.to_csv("nacht/r569_msnr_placebo.csv", index=False)
