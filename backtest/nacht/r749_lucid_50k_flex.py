# r749: LucidFlex 50K (Regeln support.lucidtrading.com, gelesen 29.11.2026): Ziel 3.000 $, MLL 2.000 $ EOD-nachziehend, sperrt bei 50.100 $ sobald Schluss >= 52.100 $,
# Eval-Konsistenz 40 %, Funded: 5 Tage >= 150 $ je Zyklus, Auszahlung 50 % vom Gewinn bis 2.000 $, mind. 500 $, 90 %, Antrag setzt MLL auf 50.100 $, max. 5 Auszahlungen
# (danach Wechsel auf Live - hier vorsichtig als neue Eval gerechnet), flat 16:45, Bots erlaubt, max. 4 Minis / 40 Micros. Eval-Preis angenommen 175 $ (Seite nicht lesbar).
# Bots: Kern-Bot V2 (MNQ, eine Position, Tagessperre 600 $ x n/3) + Gold-Nacht-Fortsetzung GNF (MGC, Ausstieg 16:25, kein Halten ueber 16:45).
# Grundlage C = MNQ-Minuten 01/2021-11/2026 + Gold; B = MNQ-Ticks 11/2024-11/2026 + Gold. Monte-Carlo 24 Monate aus 20-Tage-Bloecken, 2.000 Pfade.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m83 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r683_mc_mnq_gold.py").read().split('\nif __name__ == "__main__":', 1)[0], m83)
mnq_tage, kombi = m83["mnq_tage"], m83["kombi"]
G = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag").set_index("tag")
m6 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
m67 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
Dmin = m67["lade"]("daten/mnq_1m_db.parquet")
V2m, tj = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
KC = np.array(sorted(set(int(t) for t in np.unique(Dmin["TAG"][Dmin["MI"] == 600]) if 2021 <= tj.get(t, 0) <= 2026)))
KB = np.asarray(m6["KAL"]); VB = m6["kandidaten2"](m6["P5"], a_rangestop=2.0)
def plan(kal, V, mnq, neu, alt): return kombi(kal, mnq_tage(V, mnq, kal), G, neu, alt)
ZIEL, MLL, LOCK, TAGMIN, CAP, PREIS = 3000.0, 2000.0, 2100.0, 150.0, 2000.0, 175.0
def lauf(te, tf, pess):
    ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0; nz = 0
    st = dict(evals=1, platzt=0, ausz=0, usd=0.0, erste=None)
    for i in range(len(te)):
        tg = te[i] if ph == "eval" else tf[i]; tp = 0.0; bruch = False
        for u, rk in tg:
            if (pess and bal - rk < mll) or bal + u < mll: bruch = True; break
            bal += u; tp += u
        if bruch:
            st["platzt"] += 1; st["evals"] += 1; ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0; continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - MLL)
            if peak >= LOCK: mll = 100.0; lock = True
        if ph == "eval":
            if tg: maxtag = max(maxtag, tp)
            if bal >= ZIEL and maxtag <= 0.4 * bal:
                ph = "funded"; bal = peak = 0.0; mll = -MLL; lock = False; zt = 0; zstart = 0.0; nz = 0
        else:
            if tp >= TAGMIN: zt += 1
            if zt >= 5 and bal - zstart > 0 and 0.5 * bal >= 500.0:
                b = min(0.5 * bal, CAP); bal -= b; st["ausz"] += 1; st["usd"] += 0.9 * b; mll = 100.0; lock = True; zt = 0; zstart = bal; nz += 1
                if st["erste"] is None: st["erste"] = i
                if nz >= 5: st["evals"] += 1; ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0   # 5 Auszahlungen -> (vorsichtig) neue Eval
    st["netto"] = st["usd"] - st["evals"] * PREIS; return st
VAR = [("Eval 3 MNQ + Gold 1+1 | Funded gleich", (3, 1, 1), (3, 1, 1)),
       ("Eval 3 MNQ + Gold 1+1 | Funded 2 MNQ + Gold 1", (3, 1, 1), (2, 1, 0)),
       ("Eval 3 MNQ + Gold 1+1 | Funded 1 MNQ + Gold 1", (3, 1, 1), (1, 1, 0)),
       ("Eval 2 MNQ + Gold 1 | Funded 2 MNQ + Gold 1", (2, 1, 0), (2, 1, 0)),
       ("nur Nasdaq: Eval 3 | Funded 2", (3, 0, 0), (2, 0, 0))]
rng = np.random.default_rng(749); tn = 504; NP = 2000
rows = []
for basis, kal, V in (("C 2021-2026 Minuten", KC, V2m), ("B 2 Jahre Ticks", KB, VB)):
    starts = [rng.integers(0, len(kal) - 20, int(np.ceil(tn / 20))) for _ in range(NP)]
    for nm, e, f in VAR:
        te = plan(kal, V, *e); tf = plan(kal, V, *f)
        for pess in (True, False):
            R = [lauf([te[a + i] for a in s for i in range(20)][:tn], [tf[a + i] for a in s for i in range(20)][:tn], pess) for s in starts]
            net = np.array([r["netto"] for r in R]); erste = np.array([r["erste"] if r["erste"] is not None else 9999 for r in R])
            ist = lauf(te, tf, pess); mon = len(kal) / 21.0
            rows.append(dict(Basis=basis, Aufstellung=nm, Rechnung="streng" if pess else "mild", Median_Monat=np.median(net) / 24, P5=np.quantile(net, .05) / 24, P95=np.quantile(net, .95) / 24,
                             Auszahlungen_2J=np.median([r["ausz"] for r in R]), Evals_2J=np.median([r["evals"] for r in R]), erste_Auszahlung_Wochen=np.median(erste[erste < 9999]) / 5,
                             ohne_Auszahlung=100 * np.mean(erste == 9999), Verlust=100 * np.mean(net < 0), IST_Monat=ist["netto"] / mon, IST_Auszahlungen=ist["ausz"], IST_Evals=ist["evals"]))
        print(rows[-2]["Basis"], nm, round(rows[-2]["Median_Monat"]), round(rows[-1]["Median_Monat"]), flush=True)
pd.set_option("display.width", 280); D = pd.DataFrame(rows); print(); print(D.round(1).to_string(index=False)); D.to_csv("nacht/r749_lucid_50k.csv", index=False)
