# r749b: wie r749, plus "MLL-Schutz" wie im neuen NorthTrader-Bot: ein Trade wird NICHT genommen, wenn sein volles Stop-Risiko das Konto
# unter (Verlustgrenze + 150 $ Puffer) bringen koennte. (Im Bot: Feld "Abstand zur Verlustgrenze heute".)
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; src = open("nacht/r749_lucid_50k_flex.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("VAR = [")], g)
KC, KB, V2m, VB, plan = g["KC"], g["KB"], g["V2m"], g["VB"], g["plan"]
ZIEL, MLL, LOCK, TAGMIN, CAP, PREIS, PUF = 3000.0, 2000.0, 2100.0, 150.0, 2000.0, 175.0, 150.0
def lauf(te, tf, pess, schutz):
    ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0; nz = 0
    st = dict(evals=1, platzt=0, ausz=0, usd=0.0, erste=None, skip=0)
    for i in range(len(te)):
        tg = te[i] if ph == "eval" else tf[i]; tp = 0.0; bruch = False
        for u, rk in tg:
            if schutz and bal - rk < mll + PUF: st["skip"] += 1; continue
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
                if nz >= 5: st["evals"] += 1; ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0
    st["netto"] = st["usd"] - st["evals"] * PREIS; return st
VAR = [("Eval 3+Gold 1+1 | Funded gleich", (3, 1, 1), (3, 1, 1)), ("Eval 3+Gold 1+1 | Funded 2+Gold 1", (3, 1, 1), (2, 1, 0)), ("Eval 2+Gold 1 | Funded 2+Gold 1", (2, 1, 0), (2, 1, 0))]
rng = np.random.default_rng(7492); tn = 504; NP = 2000; rows = []
for basis, kal, V in (("C 2021-26", KC, V2m), ("B Ticks 2J", KB, VB)):
    starts = [rng.integers(0, len(kal) - 20, int(np.ceil(tn / 20))) for _ in range(NP)]
    for nm, e, f in VAR:
        te = plan(kal, V, *e); tf = plan(kal, V, *f)
        for schutz in (False, True):
            for pess in (True, False):
                R = [lauf([te[a + i] for a in s for i in range(20)][:tn], [tf[a + i] for a in s for i in range(20)][:tn], pess, schutz) for s in starts]
                net = np.array([r["netto"] for r in R]); er = np.array([r["erste"] if r["erste"] is not None else 9999 for r in R])
                rows.append(dict(Basis=basis, Aufstellung=nm, Schutz="ja" if schutz else "nein", Rechnung="streng" if pess else "mild", Median_Monat=np.median(net) / 24,
                                 P5=np.quantile(net, .05) / 24, P95=np.quantile(net, .95) / 24, Auszahlungen_2J=np.median([r["ausz"] for r in R]),
                                 Evals_2J=np.median([r["evals"] for r in R]), erste_Wochen=np.median(er[er < 9999]) / 5, Trades_ausgelassen=np.median([r["skip"] for r in R])))
pd.set_option("display.width", 250); D = pd.DataFrame(rows); print(D.round(1).to_string(index=False)); D.to_csv("nacht/r749b_lucid_schutz.csv", index=False)
