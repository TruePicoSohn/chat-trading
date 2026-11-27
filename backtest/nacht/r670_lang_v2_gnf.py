# r670: Nutzer: "und wie waren sie auf aelteren 1-Min-Daten?" - Beschreibung (kein Urteil): V2 (F6) bzw. F5 + Gold GNF-0,75 von 06/2010 bis 11/2024,
# MNQ-Teil aus NQ-Minuten 2010-18 / MNQ-Minuten 2019-24 (wie r667), Gold aus HistData-Ticks (korrigierte Zeiten). ALLES auf heutiges Kursniveau umgerechnet
# (Bewegungen x Kurs 2026 / Kurs damals; Kosten 1,74 Pkt bzw. 0,42 $/oz auf heutigem Niveau). Je Jahr + LucidFlex 150K (7 MNQ + 2 MGC, r639-Regeln).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/gold_lader_korr.py").read())
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("pf_ = lambda"):s50.rindex('if __name__ == "__main__":')])
m7 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m7)
m39 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
g7, lade, ENDE = m7["g"], m7["lade"], m7["ENDE"]; f5_tage, lauf_ref, K150 = m39["f5_tage"], m39["lauf"], m39["GROESSEN"]["150K"]
src69 = open("nacht/r669_auszahlungen.py").read(); exec(src69[src69.index("def lauf_log"):src69.index('\nif __name__ == "__main__":')])

def kandidaten_norm(D, ae, jahre, REF):
    """wie r604c/r667 trades(), aber JEDES Jahr auf das Kursniveau REF umgerechnet."""
    g7.update({k: D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")}); g7["TK"] = 0.0; g7["KOM"] = 0.0
    kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); tag_jahr = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first(); out = []
    for y in range(jahre[0], jahre[1] + 1):
        f = kurs[y] / REF; P = dict(g7["BASIS"], **ae); P["rMax"] = 150.0 * f
        T = g7["kandidaten"](P); T = T[(T.tag.map(tag_jahr) == y) & (T.tag <= ENDE)].copy(); T["pkt"] = (T.pkt - 1.74 * f) / f; T["R"] = T.R / f; out.append(T)
    kal = np.array(sorted(set(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if jahre[0] <= tag_jahr.get(t, 0) <= jahre[1] and t <= ENDE)))
    return pd.concat(out), kal

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    DS = {"nq": lade("daten/nq_1m_db.parquet"), "mnq": lade("daten/mnq_1m_db.parquet")}
    REF = float(pd.Series(DS["mnq"]["CROH"])[DS["mnq"]["JAHR"] == 2026].median()); print(f"MNQ-Kursniveau 2026 (Median): {REF:,.0f}")
    CAND = {}
    for bot, ae in (("F5", m7["F5"]), ("V2", dict(m7["F5"], aRange=True, aZiel=2.0))):
        T1, k1 = kandidaten_norm(DS["nq"], ae, (2010, 2018), REF); T2, k2 = kandidaten_norm(DS["mnq"], ae, (2019, 2024), REF)
        CAND[bot] = pd.concat([T1, T2]); KAL = np.r_[k1, k2]
    DAT = [pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(d)) for d in KAL]; JAHR = np.array([d.year for d in DAT])
    print(f"Handelstage {len(KAL)} ({DAT[0].date()} .. {DAT[-1].date()})", flush=True)
    # Gold GNF-0,75, auf Goldpreis 2026 umgerechnet
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [72000, 30000, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    gj = JAHR_TAG[T.d.values]; preis = pd.Series(MC[T.k30000.values.clip(0)]).groupby(gj).median(); GREF = float(preis[2026]); fg = (preis.reindex(gj).values / GREF)
    atrv = T.ATRv.values; a = T.a.values; k0, k1_, kx = T.k72000.values, T.k30000.values, T.k59100.values
    r = np.where((k0 > a) & (k1_ > k0), MC[np.maximum(k1_ - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
    ok = (k1_ > a) & (kx > k1_) & np.isfinite(atrv) & np.isfinite(r) & (np.abs(r) > 0.75 * atrv); i = np.flatnonzero(ok)
    brutto = np.zeros(len(T)); brutto[i] = handel(k1_[i].astype(np.int64), kx[i].astype(np.int64), np.sign(r[i]).astype(np.int64), np.nan_to_num(atrv[i]) * 0.5, MO, MH, ML)
    gpnl = np.where(ok, brutto / fg - 0.42, 0.0); grisk = np.where(ok, 0.5 * atrv / fg + 0.42, 0.0)
    pos = {int(t): n for n, t in enumerate(T.d.values + d0)}; print(f"Gold-Kursniveau 2026: {GREF:,.0f} $/oz", flush=True)
    def tage(bot, mnq, mgc):
        M = f5_tage(CAND[bot], mnq, KAL) if mnq else [[] for _ in KAL]; out = []
        for n_, d in enumerate(KAL):
            L = list(M[n_]); q = pos.get(int(d))
            if mgc and q is not None and ok[q]: L.append((gpnl[q] * 10 * mgc, grisk[q] * 10 * mgc))
            out.append(L)
        return out
    sh = lambda y: y.mean() / y.std() * np.sqrt(252); dd = lambda y: (np.maximum.accumulate(np.r_[0, np.cumsum(y)])[1:] - np.cumsum(y)).max()
    def kennz(nm, tg):
        tr = np.array([u for x in tg for u, _ in x]); y = np.array([sum(u for u, _ in x) for x in tg]); m = pd.Series(y, index=pd.DatetimeIndex(DAT)).resample("ME").sum()
        return dict(Teil=nm, Trades=len(tr), Treffer=round(100 * (tr > 0).mean(), 1), PF=round(pf_(tr), 2), Sharpe=round(sh(y), 2), Summe=round(y.sum()),
                    je_Monat=round(m.mean()), Monate_plus=f"{int((m > 0).sum())}/{len(m)}", schlechtester_Monat=round(m.min()), Rueckgang=round(dd(y))), y
    print("\n(1) Kennzahlen 06/2010-11/2024, heutiges Kursniveau:")
    rows = []; Y = {}
    for nm, bot, mnq, mgc in (("V2 allein (7 MNQ)", "V2", 7, 0), ("F5 allein (7 MNQ)", "F5", 7, 0), ("GNF allein (2 MGC)", "V2", 0, 2),
                              ("V2 + GNF (150K-Setup)", "V2", 7, 2), ("F5 + GNF", "F5", 7, 2), ("V2 allein (3 MNQ)", "V2", 3, 0), ("GNF allein (1 MGC)", "V2", 0, 1)):
        kz, y = kennz(nm, tage(bot, mnq, mgc)); rows.append(kz); Y[nm] = y
    print(pd.DataFrame(rows).to_string(index=False))
    J = pd.DataFrame({nm: pd.Series(Y[nm]).groupby(JAHR).sum() for nm in ("V2 allein (7 MNQ)", "GNF allein (2 MGC)", "V2 + GNF (150K-Setup)", "F5 + GNF")}).round(0)
    print("\n(2) Je Jahr ($, heutiges Kursniveau):\n" + J.to_string()); J.to_csv("nacht/r670_jahre.csv")
    print(f"   Jahre im Plus: " + ", ".join(f"{c}: {int((J[c] > 0).sum())}/{len(J)}" for c in J.columns))
    print("\n(3) LucidFlex 150K chronologisch 06/2010-11/2024:")
    for nm, bot in (("V2 + GNF", "V2"), ("F5 + GNF", "F5")):
        tg = tage(bot, 7, 2)
        for pess in (True, False):
            st, ev = lauf_log(tg, K150, pess, DAT); ref = lauf_ref(tg, K150, pess); assert abs(st["netto"] - ref["netto"]) < 1e-6
            E = pd.DataFrame(ev, columns=["datum", "art", "betrag"]); A = E[E.art == "Auszahlung"]
            mon = A.groupby(A.datum.dt.to_period("M")).size().reindex(pd.period_range(DAT[0], DAT[-1], freq="M"), fill_value=0)
            luecke = max((len(list(gr)) for v, gr in __import__("itertools").groupby(mon.values > 0) if not v), default=0)
            jahr_a = A.groupby(A.datum.dt.year).size().reindex(range(2010, 2025), fill_value=0)
            print(f"  {nm} ({'voller Stop' if pess else 'Trade-Ende'}): netto {st['netto']:+,.0f} $ | {st['ausz']} Auszahlungen ({st['ausz_usd']:,.0f} $) | Evals {st['evals']} "
                  f"(bestanden {st['bestanden']}), geplatzt {st['platzt']} | Monate mit Auszahlung {int((mon > 0).sum())}/{len(mon)}, laengste Pause {luecke} Monate")
            print(f"     Auszahlungen je Jahr: {jahr_a.to_dict()}")
