#!/bin/bash
cd /home/user/chat-trading/backtest
for ep in alt neu; do
  for z in "" zufall; do
    for m in MGC MNQ ES MCL; do python nacht/r115.py $m $ep $z > nacht/r115_${m}_${ep}${z:+_$z}.log 2>&1 & done; wait
  done
done
echo ALLE_FERTIG
