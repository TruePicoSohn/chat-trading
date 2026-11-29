# Daten wiederherstellen

Die Rohdaten liegen NICHT im Repo (zu gross, GitHub-Grenze 100 MB je Datei). Der Container ist nur vorübergehend:
nach einem Neustart sind sie weg. Die kostenlosen Quellen lassen sich jederzeit mit diesen Befehlen neu laden
(aus dem Ordner `backtest/`, vorher `python3 -m pip install pandas pyarrow`).

## Kostenlos, ohne Schlüssel

| Daten | Ordner | Befehl | Dauer |
|---|---|---|---|
| BTCUSDT Spot-Ticks (Binance aggTrades, mit Käufer/Verkäufer) | `daten/ticks_BTCUSDT/` | `python3 nacht/dl_binance_ticks.py 2026-03-01 2026-11-17` | ~20 Min |
| Gold-Perpetual XAUUSDT (Binance, ab 11.12.2025) | `daten/ticks_XAUUSDT_um/` | `python3 nacht/dl_binance_ticks.py 2025-12-11 2026-11-18 XAUUSDT um` | ~10 Min |
| Silber-Perpetual XAGUSDT (Binance, ab 07.01.2026) | `daten/ticks_XAGUSDT_um/` | `python3 nacht/dl_binance_ticks.py 2026-01-07 2026-11-18 XAGUSDT um` | ~5 Min |
| BTCUSDT 1-Minuten-Kerzen 2019–2026 (Binance) | `daten/binance_1m_BTCUSDT/` | `bash nacht/binance_1m.sh` | ~2 Min |
| Rohoel-Perpetual CLUSDT (Binance, ab 04/2026) | `daten/ticks_CLUSDT_um/` | `python3 nacht/dl_binance_ticks.py 2026-04-01 2026-11-18 CLUSDT um` (Brent: BZUSDT) | ~3 Min |
| **HistData-TICKS (Bid/Ask, ms)**: Gold `xauusd` ab 2013, Silber `xagusd`, Nasdaq-100 `nsxusd` ab 2017, S&P 500 `spxusd`, Rohoel `wtiusd` (nur bis 11/2023), EURUSD/GBPUSD/USDJPY | `daten/histdata_ticks/zip/` | `python3 nacht/dl_histdata_ticks.py xauusd 201301 202610` (SYM VON_JJJJMM BIS_JJJJMM) | ~5 s je Monat |
| 1-s-Balken aus HistData-Ticks (fuer alle Nacht-Tests r505-r527) | `daten/hf/<NAME>_1s.parquet` | `python3 nacht/r505_histdata_sekunden.py xauusd_2024 XAUH24` (Namen: XAUH13..XAUH26, NQH17..NQH26, SPH17..SPH26, OIL17..OIL23, XAGH23..25) | ~1-2 Min je Jahr |
| Tickordner fuer MT5-Bot-Tests (r507) | `daten/ticks_XAUUSD_hd<PERIODE>/` | `python3 nacht/r507_histdata_tickordner.py "xauusd_201[345]" daten/ticks_XAUUSD_hd1315` | ~2 Min |
| Nasdaq-100-CFD / Gold / Silber Kurs-Ticks (Dukascopy, Bid/Ask) | `daten/duka_ticks_<SYM>/` | `python3 nacht/dl_duka_ticks.py 2026-01-01 2026-11-17 USATECHIDXUSD XAUUSD XAGUSD` | Stunden (Server bremst) |
| **Nasdaq-100 1-Minuten-OHLC 2020–2026** (Ersatz fuer MNQ, aus HistData-Ticks) | `daten/nq_1m_hd.parquet` | aus dem Datenrepo: `TruePicoSohn/BTC/histdata/NAS100_1m/NAS100_1m_<Jahr>.parquet` zusammenfuegen, oder neu: `python3 nacht/r560_nq_minuten.py` (braucht `daten/hf/NQH20..26_1s.parquet`) | ~1 Min |
| **HistData 1-Minuten-Kerzen (M1, Bid) fuer weitere FTMO-Maerkte 2013-2026** (r784): Yen-Kreuze EURJPY GBPJPY AUDJPY CADJPY CHFJPY NZDJPY, Majors GBPUSD AUDUSD USDCAD USDCHF NZDUSD, Crosses EURGBP EURCHF EURAUD EURCAD GBPAUD GBPCAD GBPCHF AUDCAD AUDNZD AUDCHF NZDCAD, Indizes NSXUSD SPXUSD GRXEUR FRXEUR UKXGBP JPXJPY AUXAUD HKXHKD UDXUSD (ETXEUR nur 2013-19), Kontrolle USDJPY. Zeit wie Ticks korrigiert (gegen Tick-Minuten geprueft: Versatz 0) | `/home/user/btc/histdata_m1/<SYM>_1m/<SYM>_1m_<Jahr>.parquet` (Sicherung: Repo `TruePicoSohn/FTMO-Daten`, sobald angelegt) | `python3 nacht/r784a_hd_m1_laden.py eurjpy gbpjpy ...` (Liste und Pruefsummen: `nacht/r784_daten_liste.csv`) | ~3-4 Min je Markt |

Hinweise:
- HistData-Ticks sind Broker-Kurse (Bid/Ask-Mitte), keine Boersen-Trades; Pruefung r520: auf 2026 gleichgerichtet mit Binance bzw. MNQ-Future.
  Zeitstempel = New-York-Ortszeit (Tagespause 17-18 Uhr auch im Sommer geprueft). Einige Gold-Monate 2023 haben fehlende Stunden.
- Dukascopy liefert Broker-Kurse (Bid/Ask), keine Börsen-Trades: Ersatz für MNQ/MGC/SI, nicht identisch
  (keine Futures-Basis, andere Handelszeiten, kein Aggressor). Für Renko und Kursverlauf brauchbar, für Orderflow nicht.
- Binance-Gold/Silber sind Krypto-Perpetuals auf Gold/Silber (24/7), ebenfalls nicht dieselben Kontrakte wie COMEX.

## Bereits gekauft und gesichert (Datenrepo TruePicoSohn/BTC, Ordner databento/)

| Daten | Datenrepo | lokal herstellen |
|---|---|---|
| Echte MNQ-Minuten 2019-05..2026-11, alle Kontrakte | `databento/MNQ_1m/MNQ_1m_<Jahr>.parquet` | Jahre zusammenfuegen -> wie `nacht/db_minuten.py` (Hauptkontrakt + Rueckwaerts-Anpassung) -> `daten/mnq_1m_db.parquet` |
| E-mini NQ Minuten 2010-06..2026-11 (Hauptkontrakt) | `databento/NQ_1m/NQ_1m_<Jahr>.parquet` | dito -> `daten/nq_1m_db.parquet` |
| Echte MNQ-Ticks (jeder Trade, Aggressor-Seite), ganze Sitzung | `databento/MNQ_trades/<Jahr>/<Tag>.parquet`, lesen mit `lesen.py` | 137 von 625 Tagen (Rest nach Konto-Entsperrung: `nacht/db_ticks.py GLBX-20261125-XA8CYG8EJE`) |

## Kostenpflichtig (Databento, Schlüssel als Umgebungsvariable DBK, nie ins Repo)

| Daten | Befehl |
|---|---|
| Echte MNQ-/MGC-/MBT-Ticks (CME) | `python3 nacht/dbn_ticks.py kosten VON BIS` (Kostenschätzung), dann `... laden VON BIS`; Symbol über `DBSYM`, z. B. `DBSYM=MGC.v.0` |
| 5 Jahre 1-Minuten-Kerzen MNQ/ES/MGC/MCL | früher als Databento-Batch geladen (`build1m.py`), müsste neu bestellt werden |

Nur `mnq_1m_delta.parquet` (MNQ 1-Minute mit Kauf-/Verkaufsvolumen, 09/2025–09/2026, 09:14–16:14 NY) liegt im Repo.
