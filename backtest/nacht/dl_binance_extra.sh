# Funding-Raten (monatlich) und Long/Short-Metriken (taeglich) BTCUSDT-Perp von data.binance.vision
cd "$(dirname "$0")/../daten"
for y in 2019 2020 2021 2022 2023 2024 2025 2026; do for m in 01 02 03 04 05 06 07 08 09 10 11 12; do
  f=BTCUSDT-fundingRate-$y-$m.zip; [ -f binance_funding/$f ] || curl -s -f -o binance_funding/$f https://data.binance.vision/data/futures/um/monthly/fundingRate/BTCUSDT/$f; done; done
d=2021-12-01
while [ "$d" != "2026-09-27" ]; do
  f=BTCUSDT-metrics-$d.zip; [ -f binance_metrics/$f ] || curl -s -f -o binance_metrics/$f https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/$f &
  [ $(jobs -r | wc -l) -ge 16 ] && wait -n
  d=$(date -d "$d + 1 day" +%F)
done; wait
echo fertig $(ls binance_funding | wc -l) $(ls binance_metrics | wc -l)
