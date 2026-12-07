# r955 (Diagnose zum EA-Startzustand): ORB-Pfad-Effizienz mit FESTEN Gewichten 1,25/0,5 (wie der EA auf einem neuen Konto, bis 250 eigene Trades) gegen adaptiv, je Jahr; Futures + CFD.
# Aufruf: cd backtest/nacht && python3 r955_fest_vs_adaptiv.py
import glob, numpy as np, pandas as pd
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
sh = lambda x: x.mean() / x.std()
def adaptiv_w(R, b, hi, lo, n=250):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = hi if b[i] else lo
    return w
F = pd.read_parquet("r924_orb_er.parquet")
s39 = open("r939_jahre.py").read(); exec(s39[s39.index("s95 = open"):s39.index("for nm, D in")])
for nm, D in (("Futures", F), ("CFD", C_)):
    wa = adaptiv_w(D.R, D.ER, 1.25, 0.5); wf = np.where(D.ER, 1.25, 0.5); base = D.R
    ga, gf = D.R * wa, D.R * wf
    j = pd.DataFrame({"basis": base, "adaptiv": ga, "fest": gf}).groupby(D.index.year).sum()
    q(f"{nm}: Summe R je Jahr (Basis / adaptiv / fest): " + " ".join(f"{y}:{r.basis:+.0f}/{r.adaptiv:+.0f}/{r.fest:+.0f}" for y, r in j.iterrows()))
    q(f"  Jahre fest < Basis: {(j.fest < j.basis).sum()}/{len(j)} | Sharpe gesamt Basis {sh(base):.3f} adaptiv {sh(ga):.3f} fest {sh(gf):.3f} | schlechtestes Jahr fest-Basis {(j.fest - j.basis).min():+.0f} R")
open("r955_log.txt", "w").write("\n".join(LOG) + "\n")
