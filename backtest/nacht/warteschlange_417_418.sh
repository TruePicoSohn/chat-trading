#!/bin/sh
# nacheinander (Speicher): erst r418, dann r417-Zufallstest mit 2 Prozessen
cd /home/user/chat-trading/backtest
echo "START $(date -u +%H:%M) UTC (Warteschlange)" >> nacht/r418.log
timeout 20000 nice -n 2 python nacht/r418_ausstieg_limit.py >> nacht/r418.log 2>&1; echo FERTIG $? >> nacht/r418.log
echo "NEUSTART $(date -u +%H:%M) UTC (haengende Prozesse beendet, 2 Prozesse)" >> nacht/r417.log
timeout 40000 nice -n 2 python nacht/r417_wf_zufall.py >> nacht/r417.log 2>&1; echo FERTIG $? >> nacht/r417.log
