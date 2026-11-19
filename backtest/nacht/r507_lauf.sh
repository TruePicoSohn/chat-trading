#!/bin/bash
# alle Bot/Markt-Kombinationen wie r468 auf HistData-Ticks 2023-2025, nacheinander (Speicher)
cd "$(dirname "$0")/.."
for job in "david XAU:H4,EUR:H1 H1" "david XAU H1" "david XAU H4" "david XAG H1" "david XAG H4" "david EUR H1" "david EUR H4" \
           "haupt XAU H1" "haupt XAG H1" "haupt EUR H1" "haupt XAU,XAG H1" "divergenz XAU,XAG H1" "divergenz XAU,XAG H4"; do
  timeout 3000 python3 nacht/r507_bots_2023_2025.py $job 2>&1 | tail -1
done
