# r670b: Diagnose zu r670 vs. r667 - haengt der V2-Vorteil 2010-2024 an der Kurs-Umrechnung (Stop-Obergrenze 150 Pkt, Kostenanteil)?
# F5 und V2, 3 MNQ, eine Position, Tagessperre 600, 06/2010-11/2024. NUR Beschreibung.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m7 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m7)
m39 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m39)
g7, lade, ENDE, f5_tage = m7["g"], m7["lade"], m7["ENDE"], m39["f5_tage"]
def kand(D, ae, jahre, ref, rmax_heute=150.0, kosten_heute=1.74):
    """ref=None -> keine Umrechnung (f=1). Sonst f = Jahres-Median / ref; Stop-Grenze und Kosten auf Niveau ref."""
    g7.update({k: D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "WT")}); g7["TK"] = 0.0; g7["KOM"] = 0.0
    kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); tj = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first(); out = []
    for y in range(jahre[0], jahre[1] + 1):
        f = 1.0 if ref is None else kurs[y] / ref; P = dict(g7["BASIS"], **ae); P["rMax"] = rmax_heute * f
        T = g7["kandidaten"](P); T = T[(T.tag.map(tj) == y) & (T.tag <= ENDE)].copy(); T["pkt"] = (T.pkt - kosten_heute * f) / f; T["R"] = T.R / f; out.append(T)
    kal = np.array(sorted(set(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if jahre[0] <= tj.get(t, 0) <= jahre[1] and t <= ENDE)))
    return pd.concat(out), kal
DS = {"nq": lade("daten/nq_1m_db.parquet"), "mnq": lade("daten/mnq_1m_db.parquet")}
REF26 = float(pd.Series(DS["mnq"]["CROH"])[DS["mnq"]["JAHR"] == 2026].median())
sh = lambda y: y.mean() / y.std() * np.sqrt(252)
FASS = (("(a) wie r667: NQ auf 20.000, MNQ 2019-24 unveraendert", 20000.0, None, 150.0),
        ("(b) alles auf Kurs 2026 (r670)", REF26, REF26, 150.0),
        ("(c) alles auf Kurs 2026, OHNE Stop-Obergrenze", REF26, REF26, 1e9),
        ("(d) alles auf 20.000", 20000.0, 20000.0, 150.0),
        ("(e) alles auf Kurs 2026, Obergrenze 250 Pkt", REF26, REF26, 250.0))
for nm, ref_nq, ref_mnq, rmax in FASS:
    erg = {}
    for bot, ae in (("F5", m7["F5"]), ("V2", dict(m7["F5"], aRange=True, aZiel=2.0))):
        T1, k1 = kand(DS["nq"], ae, (2010, 2018), ref_nq, rmax); T2, k2 = kand(DS["mnq"], ae, (2019, 2024), ref_mnq, rmax)
        T = pd.concat([T1, T2]); kal = np.r_[k1, k2]; y = np.array([sum(u for u, _ in x) for x in f5_tage(T, 3, kal)])
        nA = int((T.bot == "A").sum()); erg[bot] = (sh(y), y.sum() / (len(y) / 21), nA)
    print(f"{nm}: F5 Sharpe {erg['F5'][0]:.2f} ({erg['F5'][1]:+.0f} $/Monat, A-Kandidaten {erg['F5'][2]}) | V2 Sharpe {erg['V2'][0]:.2f} ({erg['V2'][1]:+.0f} $/Monat, A-Kandidaten {erg['V2'][2]})", flush=True)
