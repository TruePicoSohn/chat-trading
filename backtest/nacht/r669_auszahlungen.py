# r669: Nutzer: "auf welche Kontogroesse ist das?" + "wie lange es zur Auszahlung immer gebraucht hat und wie viele Auszahlungen jeden Monat".
# LucidFlex-Lauf (Regeln exakt wie r639 lauf) mit Ereignis-Protokoll, Tick-Zeit 2024-11-25..2026-11-24: V2 (F6) + GNF je Kontogroesse, F5 + GNF zum Vergleich. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
KOST = 0.42

def lauf_log(tage, K, pess, kal):
    """identisch zu r639 lauf, zusaetzlich Ereignisse (Datum, Art, Betrag)."""
    ph = "eval"; bal = peak = 0.0; mll = -K["mll"]; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0
    st = dict(evals=1, platzt=0, bestanden=0, ausz=0, ausz_usd=0.0); ev = [(kal[0], "Eval-Start", 0.0)]
    for n_, tg in enumerate(tage):
        tp = 0.0; bruch = False
        for u, rk in tg:
            if pess and bal - rk < mll: bruch = True; break
            bal += u; tp += u
            if bal < mll: bruch = True; break
        if bruch:
            ev.append((kal[n_], "geplatzt (" + ph + ")", bal)); st["platzt"] += 1; st["evals"] += 1
            ph = "eval"; bal = peak = 0.0; mll = -K["mll"]; lock = False; maxtag = 0.0
            if n_ + 1 < len(kal): ev.append((kal[n_ + 1], "Eval-Start", 0.0))
            continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - K["mll"])
            if peak >= K["lock"]: mll = 100.0; lock = True
        if ph == "eval":
            if tg: maxtag = max(maxtag, tp)
            if bal >= K["ziel"] and maxtag <= 0.4 * bal:
                st["bestanden"] += 1; ev.append((kal[n_], "Eval bestanden", bal)); ph = "funded"; bal = peak = 0.0; mll = -K["mll"]; lock = False; zt = 0; zstart = 0.0
        else:
            if tp >= K["tag_min"]: zt += 1
            if zt >= 5 and bal - zstart > 0 and 0.5 * bal >= 500.0:
                b = min(0.5 * bal, K["cap"]); bal -= b; st["ausz"] += 1; st["ausz_usd"] += 0.9 * b; ev.append((kal[n_], "Auszahlung", 0.9 * b))
                mll = 100.0; lock = True; zt = 0; zstart = bal
    st["gebuehren"] = st["evals"] * K["preis"]; st["netto"] = st["ausz_usd"] - st["gebuehren"]; return st, ev

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
    zeiten = [72000, 30000, 59100, 60900]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    atrv = T.ATRv.values; a = T.a.values; k0, k1, kx = T.k72000.values, T.k30000.values, T.k59100.values
    r = np.where((k0 > a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & np.isfinite(r) & (np.abs(r) > 0.75 * atrv); i = np.flatnonzero(ok)
    pnl = np.zeros(len(T)); risk = np.zeros(len(T))
    pnl[i] = handel(k1[i].astype(np.int64), kx[i].astype(np.int64), np.sign(r[i]).astype(np.int64), np.nan_to_num(atrv[i]) * 0.5, MO, MH, ML) - KOST; risk[i] = 0.5 * atrv[i] + KOST
    pos = {int(t): n for n, t in enumerate(T.d.values + d0)}
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    m39 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
    KAL = m6["KAL"]; f5_tage, lauf, GR = m39["f5_tage"], m39["lauf"], m39["GROESSEN"]
    CAND = {"F5": m6["kandidaten2"](m6["P5"]), "V2": m6["kandidaten2"](m6["P5"], a_rangestop=2.0)}
    DAT = [pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(d)) for d in KAL]
    def tage(bot, mnq, mgc):
        M = f5_tage(CAND[bot], mnq, KAL); out = []
        for n_, d in enumerate(KAL):
            L = list(M[n_]); q = pos.get(int(d))
            if q is not None and ok[q]: L.append((pnl[q] * 10 * mgc, risk[q] * 10 * mgc))
            out.append(L)
        return out
    SETUPS = [("50K", "V2", 3, 1), ("100K", "V2", 4, 2), ("150K", "V2", 7, 2), ("150K", "F5", 7, 2)]
    zus = []; alle_ev = []
    for gr, bot, mnq, mgc in SETUPS:
        K = GR[gr]; tg = tage(bot, mnq, mgc)
        for pess in (True, False):
            st, ev = lauf_log(tg, K, pess, DAT); ref = lauf(tg, K, pess)
            assert abs(st["netto"] - ref["netto"]) < 1e-6 and st["platzt"] == ref["platzt"] and st["ausz"] == ref["ausz"], "Selbsttest gegen r639 lauf fehlgeschlagen"
            name = f"{gr} {bot} {mnq} MNQ + GNF {mgc} MGC ({'voller Stop' if pess else 'Trade-Ende'})"
            E = pd.DataFrame(ev, columns=["datum", "art", "betrag"]); E["setup"] = name; alle_ev.append(E)
            # Dauer: Eval-Start -> bestanden; bestanden -> 1. Auszahlung; Abstand zwischen Auszahlungen (Handelstage und Kalendertage)
            idx = {d: n for n, d in enumerate(DAT)}; ev_d = [(idx[d], d, a_) for d, a_, _ in ev]
            evals, erst, abst = [], [], []; start = None; fund = None; letzte = None
            for n_, d, a_ in ev_d:
                if a_ == "Eval-Start": start = (n_, d); fund = None; letzte = None
                elif a_ == "Eval bestanden": evals.append((n_ - start[0] + 1, (d - start[1]).days)); fund = (n_, d); letzte = None
                elif a_.startswith("geplatzt") and fund is None and start is not None: evals.append((None, (d - start[1]).days))
                elif a_ == "Auszahlung":
                    if letzte is None: erst.append((n_ - fund[0], (d - fund[1]).days))
                    else: abst.append((n_ - letzte[0], (d - letzte[1]).days))
                    letzte = (n_, d)
            ok_ev = [x for x in evals if x[0] is not None]
            A = E[E.art == "Auszahlung"]; mon = A.groupby(A.datum.dt.to_period("M")).betrag.agg(["count", "sum"])
            alle_m = pd.period_range(DAT[0], DAT[-1], freq="M"); mon = mon.reindex(alle_m, fill_value=0)
            zus.append(dict(Setup=name, Netto_2J=round(st["netto"]), Auszahlungen=st["ausz"], Ausgezahlt=round(st["ausz_usd"]), Evals=st["evals"], geplatzt=st["platzt"],
                            Eval_bestanden=st["bestanden"], Eval_Dauer_Handelstage_Median=(int(np.median([x[0] for x in ok_ev])) if ok_ev else None),
                            Eval_Dauer_Kalendertage=[x[1] for x in ok_ev], bis_1_Auszahlung_Handelstage=[x[0] for x in erst],
                            Abstand_Auszahlungen_Handelstage_Median=(int(np.median([x[0] for x in abst])) if abst else None),
                            Abstand_Kalendertage_Median=(int(np.median([x[1] for x in abst])) if abst else None),
                            Monate_mit_Auszahlung=f"{int((mon['count'] > 0).sum())}/{len(mon)}", je_Monat_Anzahl=mon["count"].tolist(), je_Monat_USD=[round(v) for v in mon["sum"]]))
    Z = pd.DataFrame(zus)
    for _, z in Z.iterrows():
        print(f"\n=== {z.Setup} ===")
        print(f"  Netto 2 Jahre {z.Netto_2J:+,} $ | {z.Auszahlungen} Auszahlungen, ausgezahlt {z.Ausgezahlt:,} $ | Evals {z.Evals} (bestanden {z.Eval_bestanden}), geplatzt {z.geplatzt}")
        print(f"  Eval bis bestanden: Median {z.Eval_Dauer_Handelstage_Median} Handelstage; Kalendertage je Eval {z.Eval_Dauer_Kalendertage}")
        print(f"  Vom Bestehen bis zur 1. Auszahlung (Handelstage): {z.bis_1_Auszahlung_Handelstage}")
        print(f"  Abstand zwischen Auszahlungen: Median {z.Abstand_Auszahlungen_Handelstage_Median} Handelstage / {z.Abstand_Kalendertage_Median} Kalendertage")
        print(f"  Monate mit Auszahlung {z.Monate_mit_Auszahlung}; je Monat Anzahl {z.je_Monat_Anzahl}")
        print(f"  je Monat $ {z.je_Monat_USD}")
    Z.to_csv("nacht/r669_zusammenfassung.csv", index=False); pd.concat(alle_ev).to_csv("nacht/r669_ereignisse.csv", index=False)
    print("\nMonate:", [str(p) for p in pd.period_range(DAT[0], DAT[-1], freq="M")])
