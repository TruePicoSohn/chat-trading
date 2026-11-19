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
| Nasdaq-100-CFD / Gold / Silber Kurs-Ticks (Dukascopy, Bid/Ask) | `daten/duka_ticks_<SYM>/` | `python3 nacht/dl_duka_ticks.py 2026-01-01 2026-11-17 USATECHIDXUSD XAUUSD XAGUSD` | Stunden (Server bremst) |

Hinweise:
- Dukascopy liefert Broker-Kurse (Bid/Ask), keine Börsen-Trades: Ersatz für MNQ/MGC/SI, nicht identisch
  (keine Futures-Basis, andere Handelszeiten, kein Aggressor). Für Renko und Kursverlauf brauchbar, für Orderflow nicht.
- Binance-Gold/Silber sind Krypto-Perpetuals auf Gold/Silber (24/7), ebenfalls nicht dieselben Kontrakte wie COMEX.

## Kostenpflichtig (Databento, Schlüssel als Umgebungsvariable DBK, nie ins Repo)

| Daten | Befehl |
|---|---|
| Echte MNQ-/MGC-/MBT-Ticks (CME) | `python3 nacht/dbn_ticks.py kosten VON BIS` (Kostenschätzung), dann `... laden VON BIS`; Symbol über `DBSYM`, z. B. `DBSYM=MGC.v.0` |
| 5 Jahre 1-Minuten-Kerzen MNQ/ES/MGC/MCL | früher als Databento-Batch geladen (`build1m.py`), müsste neu bestellt werden |

Nur `mnq_1m_delta.parquet` (MNQ 1-Minute mit Kauf-/Verkaufsvolumen, 09/2025–09/2026, 09:14–16:14 NY) liegt im Repo.
