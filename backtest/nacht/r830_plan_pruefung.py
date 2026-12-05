# r830 (Pruefung, keine Auswahl): FTMO-100K-Gesamtplan mit richtiger Tagesgrenze. Nasdaq-EA (Kern 1, V3 1, Rueckkauf 5 %) + Gold/BTC/USDJPY (r770-Groessen).
# Gold haelt Longs ueber den FTMO-Tageswechsel (bis 02:00 NY): vorsichtig zaehlt der Gold-Verlust des Vortags am Folgetag noch einmal (Stop begrenzt ihn auf <= 1,25 %).
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r830_plan_pruefung.py
import numpy as np, pandas as pd
src = open("r828_carry.py").read(); exec(src[:src.index('q("r828 - FTMO')]); LOG.clear()
tbr = tb.reindex(alle_idx).fillna(0); q("r830 - Spalten tag_bot:", list(tbr.columns))
gold = tbr["Gold"]; cGold = gold.shift(1).fillna(0).clip(upper=0)
nas = Kern + V3 + 0.5 * r9a; crN = 0.5 * cR9
q(f"  Gold-Tagesergebnis schlimmster {gold.min():+,.0f} $ | vorsichtiger Gold-Offenbetrag schlimmster {cGold.min():+,.0f} $")
for nm, y, cr in (("nur Nasdaq-EA", nas, crN), ("Nasdaq-EA + Gold/BTC/USDJPY (Gold ohne Offenbetrag)", nas + rest, crN),
                  ("Nasdaq-EA + Gold/BTC/USDJPY (Gold-Offenbetrag vorsichtig)", nas + rest, crN + cGold),
                  ("dito, V3 x0,65 (Cash-CFD-Kosten)", Kern + 0.65 * V3 + 0.5 * r9a + rest, crN + cGold)):
    druck(zeile(nm, y, cr))
for b in [c for c in tbr.columns if c != "Nasdaq"]:
    x = tbr[b]; q(f"  {b:8s} allein: {x.groupby(x.index.to_period('M')).sum().mean():+6,.0f} $/Monat | PF Tage {x[x > 0].sum() / -x[x < 0].sum():.2f} | schlimmster Tag {x.min():+,.0f}")
open("r830_log.txt", "w").write("\n".join(LOG) + "\n")
q("\n  USDJPY mit 2 % statt 3 % Risiko (Gold-Offenbetrag vorsichtig):")
rest2 = tbr["Gold"] + tbr["BTC"] + tbr["USDJPY"] * 2 / 3
druck(zeile("Nasdaq-EA + Gold/BTC + USDJPY 2 %", nas + rest2, crN + cGold))
druck(zeile("dito, V3 x0,65", Kern + 0.65 * V3 + 0.5 * r9a + rest2, crN + cGold))
dl = nas + rest + crN + cGold; t = dl.idxmin(); q(f"  schlimmster Tag (USDJPY 3 %): {t.date()} | Nasdaq {nas[t]:+,.0f} Offen-R9 {crN[t]:+,.0f} Gold {tbr['Gold'][t]:+,.0f} Gold-Offen {cGold[t]:+,.0f} BTC {tbr['BTC'][t]:+,.0f} USDJPY {tbr['USDJPY'][t]:+,.0f}")
open("r830_log.txt", "w").write("\n".join(LOG) + "\n")
