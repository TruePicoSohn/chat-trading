#!/bin/bash
# Alle Tests der Runde 468 nacheinander; Ergebnis je Zeile als JSON in nacht/r468.log
cd "$(dirname "$0")/.." ; L=nacht/r468.log; : > $L
python3 nacht/r468_mt5_bots_ticks.py haupt XAU:H1,XAG:H1,XPT:H1 H1 >> $L 2>/dev/null
python3 nacht/r468_mt5_bots_ticks.py david XAU:H4,EUR:H1 H1 >> $L 2>/dev/null
python3 nacht/r468_mt5_bots_ticks.py divergenz XAU,XAG H4 >> $L 2>/dev/null
python3 nacht/r468_mt5_bots_ticks.py divergenz XAU,XAG H1 >> $L 2>/dev/null
for bot in haupt david; do for a in XAU XAG XPT EUR BTC; do for tf in H1 H4; do
  python3 nacht/r468_mt5_bots_ticks.py $bot $a $tf >> $L 2>/dev/null
done; done; done
echo FERTIG >> $L
