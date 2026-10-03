# Runde 328b: Lucid-Test "Fuehrungs-Filter" (MNQ seit 18:00 in Trade-Richtung staerker als ES, Kerze die zur Einstiegszeit schliesst) auf Plan-Bausteinen C / P+C / alle.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r328.py").read(); exec(src.split("pf = lambda v:")[0])          # TR, RS (korrigiert)
TRf = TR.copy(); TRf["fuehrt"] = np.sign(np.nan_to_num(RS["seit 18:00"])) == TRf.dr
kx = konto_ex
exec(open("nacht/r285.py").read().split("R = [pfad")[0])                          # pfad (Lucid), TAGE, D, N; p/t = voller Plan
def p_t(maske):
    rows = [(r.s, r.dt, r.ein, r.aus, r.dr, r.usd, r.mae) for r, m in zip(TRf.itertuples(), maske) if m]
    pp, tt, _ = kx(rows); return pp, tt
P0, T0 = p.copy(), t.copy()
def lucid(pp, tt, name):
    global p, t
    p, t = pp, tt; R = [pfad(s) for s in range(N - 20)]; R = [r for r in R if r is not None and TAGE[r["start"]] <= "2025-12-31"]
    erste_ = [(D[r["aus"][0][0]] - D[r["start"]]).days / 7 for r in R if r["aus"]]; netto = np.array([sum(b for _, b in r["aus"]) - r["geb"] for r in R])
    s_ = pd.Series(pp); print(f"  {name:38s} Summe {pp.sum():+9,.0f} $ Sharpe {s_.mean() / s_.std() * np.sqrt(252):.2f} | erste Auszahlung {len(erste_) / len(R):.0%} | Wochen {np.median(erste_):4.1f} | "
                              f"Evals {np.mean([r['versuche'] for r in R]):.2f} | Auszahlungen {np.mean([len(r['aus']) for r in R]):.2f} | Netto Median {np.median(netto):6,.0f} $ Mittel {netto.mean():6,.0f} $ 25 % {np.percentile(netto, 25):6,.0f} $", flush=True)
alle = np.ones(len(TRf), bool)
pp, tt = p_t(alle); lucid(pp, tt, "Plan (aus Trade-Liste)")
for nm, ziel in (("Filter nur C", {"C"}), ("Filter P + C", {"P", "C"}), ("Filter P + C + B", {"P", "C", "B"}), ("Filter alle Bausteine", set(TRf.s.unique()))):
    m = ~TRf.s.isin(ziel).to_numpy() | TRf.fuehrt.to_numpy(); pp, tt = p_t(m); lucid(pp, tt, nm)
