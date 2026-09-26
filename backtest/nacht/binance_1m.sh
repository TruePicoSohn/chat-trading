#!/bin/bash
# Laedt BTCUSDT-1m-Klines (mit Taker-Kaufvolumen) von data.binance.vision (oeffentlich, kostenlos), 2019-01 bis 2026-08.
S=${SYM:-BTCUSDT}; mkdir -p "$(dirname "$0")/../daten/binance_1m_$S"; cd "$(dirname "$0")/../daten/binance_1m_$S" 2>/dev/null || cd "$(dirname "$0")/../daten/binance_1m"
for y in 2019 2020 2021 2022 2023 2024 2025 2026; do for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  f="$S-1m-$y-$m.zip"; [ -f "$f" ] && continue
  curl -s -f -m 120 -O "https://data.binance.vision/data/spot/monthly/klines/$S/1m/$f" || rm -f "$f"
done; done; ls | wc -l
