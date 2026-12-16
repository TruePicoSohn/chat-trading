# Baut daten/<name>_1m_db.parquet (Hauptkontrakt + Rueckwaerts-Anpassung) aus den Jahresdateien im Datenrepo, gleiche Logik wie db_minuten.py.
# Aufruf: cd backtest && python3 nacht/db_minuten_aus_repo.py MNQ   (bzw. NQ)
import sys, glob, numpy as np, pandas as pd
name = sys.argv[1]
df = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/btc/databento/{name}_1m/{name}_1m_*.parquet"))], ignore_index=True)
df["sym"] = df.sym.astype(str)
src = open("nacht/db_minuten.py").read(); exec(src[src.index("ny = pd.to_datetime(df.t"):])
