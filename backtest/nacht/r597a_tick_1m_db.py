# r597a: Minuten-Datei REIN AUS TICKS im Format von mnq_1m_db (t, o, h, l, c, v, inst, *_adj) -> daten/tick_1m_db.parquet.
# Nutzer 25.11.: "teste neue und alte Strategien/Indikatoren nur auf 2 Jahren Tickdaten, nicht mehr auf anderen, bis ich wieder ja sage".
# Einzige Nicht-Tick-Angabe: fester Rueckrechnungs-Abstand je Kontrakt (Rollwechsel), da die Tick-Dateien nur den Frontkontrakt enthalten.
import numpy as np, pandas as pd
K = pd.read_parquet("daten/tick_1m.parquet"); M = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["c", "c_adj", "inst"])
off = (M.c_adj - M.c).groupby(M.inst).median(); K["off"] = K.inst.map(off)
assert K.off.notna().all(), "Kontrakt ohne Rueckrechnungs-Abstand"
for c in "ohlc": K[c + "_adj"] = K[c] + K.off
K = K.sort_values("t").drop_duplicates("t").reset_index(drop=True)
K[["t", "o", "h", "l", "c", "v", "inst", "o_adj", "h_adj", "l_adj", "c_adj"]].to_parquet("daten/tick_1m_db.parquet")
print(len(K), "Minuten,", pd.to_datetime(K.t.min(), unit="s"), "bis", pd.to_datetime(K.t.max(), unit="s"))
