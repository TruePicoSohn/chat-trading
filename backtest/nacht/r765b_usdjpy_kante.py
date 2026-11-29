# r765b: wo genau liegt die Kante beim USDJPY-Risiko (Gotobi, Gold 1.250, Nasdaq 1.250, BTC 625)? Gleiche Rechnung wie r765.
import sys, io, contextlib
s = open("nacht/r765_mehr_gold_usdjpy.py").read()
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("rows = []")], g)
kombi, mc, uGO, uME, stL, stP, ftmo_p, KAL, iP = (g[k] for k in ("kombi", "mc", "uGO", "uME", "stL", "stP", "ftmo_p", "KAL", "iP"))
print("Tage   USDJPY_R  Med_2021_23 geplatzt  Med_2024_26  P5   geplatzt  echt_ab_2024")
for nm, uj in (("Gotobi", uGO), ("ME", uME)):
    for RU in (0, 1000, 1500, 2000, 2250, 2500, 2750):
        tg = kombi(1250, RU, uj); mA, pA, gA = mc(tg, stL); mP, pP, gP = mc(tg, stP)
        ist = ftmo_p(tg[iP[0]:], list(KAL[iP[0]:]), True, 10000); mon = (KAL[-1] - KAL[iP[0]]) / 30.44
        print(f"{nm:6s} {RU:6d}   {mA:9.0f} {gA:8.1f}   {mP:9.0f} {pP:6.0f} {gP:8.1f}   {ist['netto'] / mon:9.0f}", flush=True)
