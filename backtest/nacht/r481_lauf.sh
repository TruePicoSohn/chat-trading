#!/bin/bash
cd "$(dirname "$0")/.."
for a in XAG XPT EUR BTC; do python3 nacht/r481_ict_grid.py $a > nacht/r481_$a.log 2>&1; done
echo FERTIG > nacht/r481_fertig.txt
