# Runde 506a: Alle Varianten aus r493 (ICT r481, Indikatoren r483, Malaysian SnR r484; 1/2/3R; Kosten 0,35 $) fuer ein HistData-Tick-Jahr erzeugen.
# Aufruf: python nacht/r506_varianten_jahr.py XAUH23  -> daten/hf/r493_trades_XAUH23.parquet
import sys
sys.path.insert(0, "nacht")
import r481_ict_grid
r481_ict_grid.KOSTEN[sys.argv[1]] = 0.35
import r493_walkforward as w
w.KOSTEN[sys.argv[1]] = 0.35
T = w.erzeuge(sys.argv[1]); print(sys.argv[1], T["var"].nunique(), "Varianten", len(T), "Trades", flush=True)
