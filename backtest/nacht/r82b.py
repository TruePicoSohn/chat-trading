# Runde 82b: Walk-Forward-Auswertung der Misch-Masch-Kandidaten (r82) wie r80: gierige Aufnahme zum 17er-Grundpaket nur nach 2021-2023,
# Bewertung 2024-09/2026. Aufruf: python nacht/r82b.py echt|zufall
import sys
art = sys.argv[1]; muster = "nacht/r82_*_zufall_tr.pkl" if art == "zufall" else "nacht/r82_[A-Z]*[A-Z]_tr.pkl"
src = open("nacht/r80.py").read().replace('"nacht/r75_*_day_wf_tr.pkl"', repr(muster))
print("== Kandidaten:", art, muster); exec(src)
