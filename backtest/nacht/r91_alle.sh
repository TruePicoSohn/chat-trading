#!/bin/bash
cd /home/user/chat-trading/backtest
run() { python nacht/r91.py $1 > nacht/r91_$1.log 2>&1; }
runz() { ZUFALL=1 python nacht/r91.py $1 > nacht/r91_$1_zufall.log 2>&1; }
run MGC & run MNQ & wait
run ES & run MCL & wait
runz MGC & runz MNQ & wait
runz ES & runz MCL & wait
echo ALLE_FERTIG
