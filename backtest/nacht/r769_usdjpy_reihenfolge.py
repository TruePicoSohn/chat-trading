#!/usr/bin/env python3
# r769: Korrektur zu r765b - USDJPY (00:55-02:55 UTC) kommt chronologisch VOR Gold (08:20 NY), Nasdaq (09:30) und BTC (11:00) am selben FTMO-Tag.
# r765/r765b haengten ihn hinten an -> strenge Pruefung zu pessimistisch. Hier: USDJPY zuerst, nur Monatsletzter, Gold 1.250 / Nasdaq 1.250 / BTC 625.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; s = open("nacht/r765_mehr_gold_usdjpy.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("rows = []")], g)
gold1, nas1, btc1, uME, mc, stL, stP, ftmo_p, KAL, iP, kombi_alt = (g[k] for k in ("gold1", "nas1", "btc1", "uME", "mc", "stL", "stP", "ftmo_p", "KAL", "iP", "kombi"))
def kombi(RU, zuerst=True):
    out = []
    for gg, n, b, j in zip(gold1, nas1, btc1, uME):
        uj = [(u * RU, r * RU) for u, r in j]; rest = [(u * 1250, r * 1250) for u, r in gg] + [(u * 1250, r * 1250) for u, r in n] + [(u * 625, r * 625) for u, r in b]
        out.append(uj + rest if zuerst else rest + uj)
    return out
assert kombi(1500, False) == kombi_alt(1250, 1500, uME)          # Kontrolle: "hinten" = alte Rechnung
LOG = []
def p(*a):
    s_ = " ".join(str(x) for x in a); print(s_, flush=True); LOG.append(s_)
p("USDJPY nur Monatsletzter, Reihenfolge im Tag: zuerst (richtig) vs. hinten (r765b). FTMO 100K streng, 2.000 Pfade je Block.")
p("Risiko  Reihenf.  Med_2021_23 geplatzt  Med_2024_26  P5_24_26 geplatzt  echt_ab_2024")
for RU in (0, 1500, 2000, 2500, 3000, 3500, 4000, 5000):
    for zu in ((True, False) if RU in (2500, 3000) else (True,)):
        tg = kombi(RU, zu); mA, pA, gA = mc(tg, stL); mP, pP, gP = mc(tg, stP)
        ist = ftmo_p(tg[iP[0]:], list(KAL[iP[0]:]), True, 10000); mon = (KAL[-1] - KAL[iP[0]]) / 30.44
        p(f"{RU:6d}  {'zuerst' if zu else 'hinten':8s} {mA:9.0f} {gA:8.1f}   {mP:9.0f} {pP:8.0f} {gP:8.1f}   {ist['netto'] / mon:9.0f}")
open("nacht/r769_log.txt", "w").write("\n".join(LOG) + "\n")
