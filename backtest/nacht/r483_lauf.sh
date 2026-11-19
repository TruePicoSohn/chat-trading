#!/bin/bash
cd "$(dirname "$0")/.."
for a in XAG EUR BTC XPT; do python3 nacht/r483_indikatoren_ticks.py $a > nacht/r483_$a.log 2>&1; done
echo FERTIG > daten/r483_fertig.txt
