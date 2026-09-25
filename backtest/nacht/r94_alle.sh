#!/bin/bash
cd /home/user/chat-trading/backtest
for m in MGC MNQ ES; do python nacht/r94.py $m > nacht/r94_$m.log 2>&1 & done; wait
for m in MCL BTC; do python nacht/r94.py $m > nacht/r94_$m.log 2>&1 & done; wait
echo ALLE_FERTIG
