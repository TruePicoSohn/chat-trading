#!/bin/sh
# nacheinander, damit der Speicher reicht (vorher OOM bei 4 parallelen Laeufen)
while kill -0 8003 2>/dev/null; do sleep 30; done
for r in r387 r387c r387d r387e r388; do
  timeout 20000 nice -n 5 python nacht/$r.py > nacht/$r.log 2>&1; echo FERTIG $? >> nacht/$r.log
done
