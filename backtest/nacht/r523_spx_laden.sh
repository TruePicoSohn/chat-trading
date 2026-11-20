#!/bin/bash
# SPXUSD-Ticks jahresweise laden -> 1-s-Balken SPH<jj> -> Zip loeschen (Plattenplatz). Aufruf aus backtest/.
for j in 2017 2018 2019 2020 2021 2022 2023 2024 2025 2026; do
  bis=${j}12; [ $j = 2026 ] && bis=202610
  python3 nacht/dl_histdata_ticks.py spxusd ${j}01 $bis > daten/dl_hd_spx_$j.log 2>&1
  python3 nacht/r505_histdata_sekunden.py spxusd_$j SPH${j:2:2} 2>&1 | tail -1
  rm -f daten/histdata_ticks/zip/spxusd_${j}_*.zip
done
