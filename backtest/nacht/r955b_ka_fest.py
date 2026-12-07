# r955b (Diagnose zum EA-Startzustand): Kern-A x Vor-Eroeffnung (A1) feste Gewichte 1,25/0,75 gegen adaptiv, je Jahr; Futures (KA|Basis) + CFD (r895). Aufruf: cd backtest/nacht && python3 r955b_ka_fest.py
import numpy as np, pandas as pd
s55 = open("r955_fest_vs_adaptiv.py").read(); exec(s55[:s55.index("F = pd.read_parquet")])
s93 = open("r893_kern_adaptiv.py").read(); exec(s93[:s93.index("R, b = KA.R")]); Kf = pd.DataFrame({"R": KA.R, "b": KA.best.astype(bool)})
s95 = open("r895_cfd.py").read(); exec(s95[:s95.index("out = []")]); Kc = pd.DataFrame(Z["KA"]).set_index("tag").sort_index()[["R", "b"]]; Kc["b"] = Kc.b.astype(bool)
for nm, D in (("Futures", Kf), ("CFD", Kc)):
    wa = adaptiv_w(D.R, D.b, 1.25, 0.75); wf = np.where(D.b, 1.25, 0.75)
    j = pd.DataFrame({"basis": D.R, "adaptiv": D.R * wa, "fest": D.R * wf}).groupby(D.index.year).sum()
    q(f"KA {nm}: Summe R je Jahr (Basis / adaptiv / fest): " + " ".join(f"{y}:{r.basis:+.0f}/{r.adaptiv:+.0f}/{r.fest:+.0f}" for y, r in j.iterrows()))
    q(f"  Jahre fest < Basis: {(j.fest < j.basis).sum()}/{len(j)} | Sharpe Basis {sh(D.R):.3f} adaptiv {sh(D.R * wa):.3f} fest {sh(D.R * wf):.3f} | schlechtestes Jahr fest-Basis {(j.fest - j.basis).min():+.0f} R")
open("r955b_log.txt", "w").write("\n".join(LOG) + "\n")
