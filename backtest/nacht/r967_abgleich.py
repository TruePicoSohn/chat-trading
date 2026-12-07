# r967 (Diagnose zu r966): gleiche Tage - echte MT5-ORB-Trades 2026 vs CFD-Simulation (r895): stimmen Richtung/Ergebnis, und wirkt der Filter in der Simulation an genau diesen Tagen?
# Aufruf: cd backtest/nacht && python3 r967_abgleich.py
import numpy as np, pandas as pd
s66 = open("r966_mt5_echt.py").read(); exec(s66[:s66.index("pf = lambda")])
S = pd.DataFrame(Z["ORB"]).set_index("tag").sort_index(); S = S[S.index.year == 2026]
O2 = O.set_index("tag"); j = O2.index.intersection(S.index)
gleich = (np.sign(O2.d.reindex(j)) == S.d.reindex(j)).mean()
L = [f"r967 - echte ORB-Tage 2026: {len(O2)} | Sim-ORB-Tage 2026: {len(S)} | gemeinsam {len(j)} | gleiche Richtung {gleich:.0%} | Korr Ergebnis (echt $ vs Sim R) {O2.gew.reindex(j).corr(S.R.reindex(j)):+.2f}",
     f"  Sim an den gemeinsamen Tagen: leicht {S.R.reindex(j)[O2.b.reindex(j).values].mean():+.3f} R vs sonst {S.R.reindex(j)[~O2.b.reindex(j).values].mean():+.3f} R",
     f"  echt an den gemeinsamen Tagen: leicht {O2.gew.reindex(j)[O2.b.reindex(j).values].mean():+,.0f} $ vs sonst {O2.gew.reindex(j)[~O2.b.reindex(j).values].mean():+,.0f} $",
     f"  Sim-Tage 2026 ohne echten Trade: {len(S.index.difference(O2.index))}, echte ohne Sim: {len(O2.index.difference(S.index))}"]
print("\n".join(L)); open("r967_log.txt", "w").write("\n".join(L) + "\n")
# Zusatz: echte $ in R umrechnen (Risiko 0,25 % vom Konto; Konto = 100.000 + Summe aller vorher geschlossenen Trades aller Teile)
Ta = T.sort_values("aus"); Ta["eq"] = 100000 + Ta.gew.cumsum().shift(1).fillna(0); eq = Ta.set_index("ein").eq
O2["Rreal"] = O2.gew.values / (0.0025 * np.interp(O.ein.astype("int64"), Ta.aus.astype("int64"), 100000 + Ta.gew.cumsum().values))
L.append(f"  echt in R (Risiko 0,25 % vom laufenden Konto): leicht {O2.Rreal[O2.b].mean():+.3f} R (n {O2.b.sum()}) vs sonst {O2.Rreal[~O2.b].mean():+.3f} R (n {(~O2.b).sum()})")
print(L[-1]); open("r967_log.txt", "w").write("\n".join(L) + "\n")
