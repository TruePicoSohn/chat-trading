"""Monatliche R je Strategie-Variante und Markt, dann:
 (1) pro Markt beste Variante nach 2021-2023, gepruefte 2024-2026
 (2) Rotation: jeden Monat die Varianten mit dem besten Ergebnis der letzten L Monate handeln."""
import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc")
import numpy as np, pandas as pd, itertools, lib, buch, guide
from markt import SPEC
M = {m: buch.Markt(m) for m in SPEC}; print("geladen", flush=True)
monat = {}   # (markt, name) -> Series Monat -> sumR ; plus Anzahl
def add(m, name, tr):
    if tr.empty: return
    mo = pd.to_datetime(tr["t"], unit="s").dt.to_period("M")
    monat[(m, name)] = (tr.groupby(mo)["R"].sum(), tr.groupby(mo)["R"].size())
for quelle in (buch.STRAT, guide.STRAT):
    for fam, varianten in quelle.items():
        for par, n in itertools.product(varianten, (15, 30, 60)):
            for m, mk in M.items():
                f = par["f"]; kw = {a: b for a, b in par.items() if a != "f"}
                pos = buch.s_pivot(mk.K[n], mk.tagHLC) if f == "pivot" else f(mk.K[n], **kw)
                for ri in ("beide", "nurLong", "nurShort"):
                    p2 = np.where(pos > 0, pos, 0) if ri == "nurLong" else np.where(pos < 0, pos, 0) if ri == "nurShort" else pos
                    add(m, f"{fam} {kw} {n}m {ri}", mk.handel(n, p2))
    print("Quelle fertig", len(monat), flush=True)
# Stop/Ziel-Strategien (Fibonacci, Kopf-Schulter, Ausbruch) aus markt.py
for (m, name), tr in pd.read_pickle(lib.HIER + "markt_trades.pkl").items():
    add(m, name, tr)
pd.to_pickle(monat, lib.HIER + "monat.pkl"); print("FERTIG", len(monat))
