#!/bin/bash
# Kostenlose Tardis.dev-Tage (jeweils der 1. des Monats): Binance-Futures-Orderbuch (25 Stufen) + Quotes. Aufruf: bash nacht/dl_tardis_frei.sh XAUUSDT 2026-01 2026-11
S=${1:-XAUUSDT}; von=${2:-2026-01}; bis=${3:-2026-11}; Z="$(dirname "$0")/../daten/tardis_$S"; mkdir -p "$Z"
m=$von
while [[ "$m" < "$bis" || "$m" == "$bis" ]]; do
  for typ in book_snapshot_25 quotes; do
    f="$Z/${typ}_${m}-01.csv.gz"; [ -s "$f" ] && continue
    curl -s -f -L -m 1800 -o "$f" "https://datasets.tardis.dev/v1/binance-futures/$typ/${m//-//}/01/$S.csv.gz" || rm -f "$f"
    echo "$typ $m $(du -h "$f" 2>/dev/null | cut -f1)"
  done
  m=$(date -d "$m-01 + 1 month" +%Y-%m)
done
echo fertig
