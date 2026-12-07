# r966 (Realitaets-Check): Filter an den ECHTEN MT5-Trades des Nutzers 2026 (Vantage NAS100, mt5_berichte/2026-12-06_ORB_trades_je_teil.csv):
# ORB nach Pfad-Effizienz 09:30-09:34, Kern A nach Vor-Eroeffnung 09:00->09:30 (beides aus HistData-NAS100-CFD). Aufruf: cd backtest/nacht && python3 r966_mt5_echt.py
import numpy as np, pandas as pd
s39 = open("r939_jahre.py").read(); exec(s39[s39.index("s95 = open"):s39.index("C_ = pd.DataFrame")])
o9 = K.o[K.m == 540]; o9.index = o9.index.normalize(); o93 = K.o[K.m == 570]; o93.index = o93.index.normalize()
o9, o93 = o9[~o9.index.duplicated()], o93[~o93.index.duplicated()]; a1 = np.sign(o93 - o9)
T = pd.read_csv("../mt5_berichte/2026-12-06_ORB_trades_je_teil.csv", parse_dates=["ein", "aus"]); T["tag"] = T.ein.dt.normalize()
O = T[T.teil == "ORB"].copy(); O["b"] = er.reindex(O.tag).values > 1; O = O[er.reindex(O.tag).notna().values]
A = T[(T.teil == "Kern") & T.kom_ein.str.startswith("Kern A")].copy(); A["b"] = (a1.reindex(A.tag).values == A.d); A = A[a1.reindex(A.tag).notna().values]
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
L = []
for nm, D, lab in (("ORB", O, "leichte Eroeffnung"), ("Kern A", A, "Vor-Eroeffnung bestaetigt")):
    j, n = D.gew[D.b], D.gew[~D.b]
    w = np.where(D.b, 1.25, 0.5 if nm == "ORB" else 0.75)
    L.append(f"r966 {nm}: {len(D)} echte Trades | {lab}: {j.mean():+,.0f} $ je Trade (n {len(j)}, PF {pf(j):.2f}) | sonst {n.mean():+,.0f} $ (n {len(n)}, PF {pf(n):.2f}) | Summe {D.gew.sum():+,.0f} $ -> mit EA-Gewichten {(D.gew * w).sum():+,.0f} $")
print("\n".join(L)); open("r966_log.txt", "w").write("\n".join(L) + "\n")
# Zusatz: Kern B ab 09:35 nach Pfad-Effizienz (Filter im EA aus) und R9/V3 nach leichter Eroeffnung (nur Beschreibung)
Bt = T[(T.teil == "Kern") & T.kom_ein.str.startswith("Kern B")].copy(); Bt = Bt[(Bt.ein.dt.hour * 60 + Bt.ein.dt.minute) >= 16 * 60 + 35]
Bt = Bt[er.reindex(Bt.tag).notna().values]; Bt["b"] = er.reindex(Bt.tag).values > 1
V = T[T.teil == "V3"].copy(); V = V[er.reindex(V.tag).notna().values]; V["b"] = er.reindex(V.tag).values > 1
for nm, D in (("Kern B ab 09:35", Bt), ("V3", V)):
    L.append(f"r966 {nm}: {len(D)} echte Trades | leichte Eroeffnung {D.gew[D.b].mean():+,.0f} $ (n {D.b.sum()}) | sonst {D.gew[~D.b].mean():+,.0f} $ (n {(~D.b).sum()})")
print("\n".join(L[-2:])); open("r966_log.txt", "w").write("\n".join(L) + "\n")
