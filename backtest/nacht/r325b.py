# Runde 325b: Umsetzbare (ganzzahlige) Funded-Groessen. Eval = voller Plan (L2 P2 C1 B1 W1 N1 I1). Funded = Variante V (oder Polster-Umschaltung: voll ab Polster X, sonst V).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])          # zuerst Bausteine bauen (r285 ueberschreibt danach den Namen pfad)
VAR = {"voll L2 P2 C1 B1 W1 N1 I1": dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1), "L1 P1 C1 B1 W1 N1 I1": dict(L=(1, 0, 0), P=(1, 0, 0), C=1, B=1, W=1, N3=1, I=1),
       "L1 P1 C1 W1": dict(L=(1, 0, 0), P=(1, 0, 0), C=1, W=1), "L1 P1 W1": dict(L=(1, 0, 0), P=(1, 0, 0), W=1), "P1 W1": dict(P=(1, 0, 0), W=1),
       "P1 W1 C1 B1": dict(P=(1, 0, 0), W=1, C=1, B=1), "L1 P1": dict(L=(1, 0, 0), P=(1, 0, 0)), "P2 W1": dict(P=(2, 0, 0), W=1)}
ARR = {}
for nm, pl in VAR.items():
    pp, tt, _ = baue(pl, True); ARR[nm] = (pp, tt)
    s_ = pd.Series(pp); print(f"{nm:28s} Summe {pp.sum():+9,.0f} $  Sharpe {s_.mean() / s_.std() * np.sqrt(252):.2f}  schlechtestes Tal {tt.min():,.0f} $", flush=True)
exec(open("nacht/r285.py").read().split("R = [pfad")[0]); PV, TV = p.copy(), t.copy()
def pfad3(s, fund, umschalt=None):
    n = s; ev_vers = 0; geb = 0.0
    while True:
        ev_vers += 1; geb += 150; bal = peak = 0.0; tage = 0; maxtag = 0.0; ok = False
        while n < N:
            if bal + TV[n] <= peak - 2000: n += 1; break
            bal += PV[n]; peak = max(peak, bal); n += 1
            if PV[n - 1] != 0: tage += 1; maxtag = max(maxtag, PV[n - 1])
            if bal >= 3000 and tage >= 2 and maxtag <= 0.5 * bal: ok = True; break
        if ok or n >= N: break
    if not ok: return None
    pf_, tf_ = ARR[fund]; bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []; platzt = None
    while n < N and len(aus) < 5:
        grenze = min(peak - 2000, 100.0)
        if umschalt is not None and bal - grenze >= umschalt: pp, tt = PV[n], TV[n]
        else: pp, tt = pf_[n], tf_[n]
        if bal + tt <= grenze: platzt = n; n += 1; break
        bal += pp; zyk += pp; peak = max(peak, bal); gt += pp >= 150; n += 1
        if gt >= 5 and zyk > 0 and 0.5 * bal >= 500:
            b_ = min(0.5 * bal, 2000.0); aus.append((n - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
    return dict(start=s, versuche=ev_vers, geb=geb, aus=aus, platzt=platzt, funded_start=None)
rows = []
for fund in VAR:
    for um in (None, 1200, 2000):
        if fund.startswith("voll") and um is not None: continue
        R = [pfad3(s, fund, um) for s in range(N - 20)]; R = [r for r in R if r is not None and TAGE[r["start"]] <= "2025-12-31"]
        erste_ = [(D[r["aus"][0][0]] - D[r["start"]]).days / 7 for r in R if r["aus"]]; netto = np.array([sum(b for _, b in r["aus"]) - r["geb"] for r in R])
        dauer = [(D[r["aus"][-1][0]] - D[r["start"]]).days / 7 for r in R if r["aus"]]
        rows.append(dict(Funded=fund, Umschaltung=("voll ab Polster %d $" % um) if um else "-", erste_Ausz=f"{len(erste_) / len(R):.0%}", Wochen_bis_Geld=round(np.median(erste_), 1),
                         Auszahl=round(np.mean([len(r["aus"]) for r in R]), 2), geplatzt=f"{np.mean([r['platzt'] is not None for r in R]):.0%}",
                         Netto_Med=round(np.median(netto)), Netto_Mittel=round(netto.mean()), Netto_25=round(np.percentile(netto, 25)), Wochen_bis_letzte=round(np.median(dauer), 1)))
pd.set_option("display.width", 230); X_ = pd.DataFrame(rows); print(X_.to_string(index=False)); X_.to_csv("nacht/r325b_funded.csv", index=False)
print("\nJe Startjahr (Netto Median / Anteil erste Auszahlung):")
for fund in ("voll L2 P2 C1 B1 W1 N1 I1", "L1 P1 C1 B1 W1 N1 I1", "P1 W1 C1 B1", "L1 P1"):
    R = [pfad3(s, fund, None) for s in range(N - 20)]; R = [r for r in R if r is not None and TAGE[r["start"]] <= "2025-12-31"]
    zeile = []
    for y in ("2021", "2022", "2023", "2024", "2025"):
        g = [r for r in R if TAGE[r["start"]][:4] == y]; net = [sum(b for _, b in r["aus"]) - r["geb"] for r in g]
        zeile.append(f"{y}: {np.median(net):6,.0f} $ / {np.mean([len(r['aus']) > 0 for r in g]):.0%}")
    print(f"  {fund:28s} " + " | ".join(zeile))
