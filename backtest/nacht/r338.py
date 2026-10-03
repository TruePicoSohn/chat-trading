# Runde 338 (Zyklus 29): beste EVAL-Aufstellung, wenn Funded = L1 P1 C1 B1 W1 N1 I1 (Ergebnis r325b). Eval-Varianten mit ganzen Kontrakten.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r325b.py").read(); exec(src.split("def pfad3")[0])          # ARR, PV, TV, TAGE, D, N
EXTRA = {"L2 P2 C1 B1 W1 N1 I1 + P3": dict(L=(2, 0, 0), P=(3, 0, 0), C=1, B=1, W=1, N3=1, I=1), "L3 P3 C1 B1 W1 N1 I1": dict(L=(3, 0, 0), P=(3, 0, 0), C=1, B=1, W=1, N3=1, I=1),
         "L2 P2 C2 B2 W1 N1 I1": dict(L=(2, 0, 0), P=(2, 0, 0), C=2, B=2, W=1, N3=1, I=1)}
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
for nm, pl in EXTRA.items(): pp, tt, _ = baue(pl, True); ARR[nm] = (pp, tt)
exec(open("nacht/r285.py").read().split("R = [pfad")[0])
FUND = ARR["L1 P1 C1 B1 W1 N1 I1"]
def pfad4(s, ev):
    PE, TE = ARR[ev]; n = s; ev_vers = 0; geb = 0.0
    while True:
        ev_vers += 1; geb += 150; bal = peak = 0.0; tage = 0; maxtag = 0.0; ok = False
        while n < N:
            if bal + TE[n] <= peak - 2000: n += 1; break
            bal += PE[n]; peak = max(peak, bal); n += 1
            if PE[n - 1] != 0: tage += 1; maxtag = max(maxtag, PE[n - 1])
            if bal >= 3000 and tage >= 2 and maxtag <= 0.5 * bal: ok = True; break
        if ok or n >= N: break
    if not ok: return None
    e0 = n; pf_, tf_ = FUND; bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []
    while n < N and len(aus) < 5:
        grenze = min(peak - 2000, 100.0)
        if bal + tf_[n] <= grenze: n += 1; break
        bal += pf_[n]; zyk += pf_[n]; peak = max(peak, bal); gt += pf_[n] >= 150; n += 1
        if gt >= 5 and zyk > 0 and 0.5 * bal >= 500:
            b_ = min(0.5 * bal, 2000.0); aus.append((n - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
    return dict(start=s, ende_eval=e0, versuche=ev_vers, geb=geb, aus=aus)
rows = []
for ev in ARR:
    R = [pfad4(s, ev) for s in range(N - 20)]; R = [r for r in R if r is not None and TAGE[r["start"]] <= "2025-12-31"]
    netto = np.array([sum(b for _, b in r["aus"]) - r["geb"] for r in R]); erste = [(D[r["aus"][0][0]] - D[r["start"]]).days / 7 for r in R if r["aus"]]
    evw = [(D[r["ende_eval"] - 1] - D[r["start"]]).days / 7 for r in R]
    jahre = {y: np.median([sum(b for _, b in r["aus"]) - r["geb"] for r in R if TAGE[r["start"]][:4] == y]) for y in ("2022", "2023", "2024", "2025")}
    rows.append(dict(Eval=ev, Eval_Wochen=round(np.median(evw), 1), Evals=round(np.mean([r["versuche"] for r in R]), 2), erste_Ausz=f"{len(erste) / len(R):.0%}", Wochen_bis_Geld=round(np.median(erste), 1),
                     Netto_Med=round(np.median(netto)), Netto_Mittel=round(netto.mean()), Netto_25=round(np.percentile(netto, 25)), **{f"Med_{y}": round(v) for y, v in jahre.items()}))
    print(rows[-1], flush=True)
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False)); pd.DataFrame(rows).to_csv("nacht/r338_eval.csv", index=False)
