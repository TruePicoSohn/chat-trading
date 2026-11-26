# r630 Selbsttest: synthetische Ticks -> Grid-Stufe, Durchschnitt, Ziel, Kommission und Equity-Boden genau nachgerechnet.
import sys; sys.argv = ["x"]; import numpy as np
src = open("nacht/r630_gold_grid.py").read().rsplit('if __name__ == "__main__":', 1)[0]; g = {"__name__": "t"}; exec(src, g)
# Synthetik: Kerze 0 (Signal long), Kerze 1 Einstieg; Bid 100 -> 98.3 -> 101.4 ; Spread 0.2
bid = np.array([100.0, 100.0, 99.0, 98.3, 99.5, 101.3, 101.4, 101.4]); ask = bid + 0.2
ts = np.array([0, 60000, 61000, 62000, 63000, 64000, 65000, 66000], np.int64) + 10**12
neu = np.array([0, 1, 0, 0, 0, 0, 0, 0], np.int64); sigL = np.array([True, False]); sigS = np.array([False, False])
LOG, TAGE, BOD, bal, mxL, mxS = g["simuliere"](ts, bid, ask, neu, sigL, sigS, 0, 10000.0, 8000.0, 1.0, 1.0, 1.5, 2.0, 2, 100.0, 0.06, 0.0, 0.0, True, True, True)
print(LOG, bal)
# erwartet: Einstieg Ask 100.2, Stufe 2 bei Ask 98.5 (<= 98.7), Schnitt 99.35, Ziel Bid >= 101.35 -> bei 101.4: 2*101.4 - 198.7 = 4.1 - 0.12 = 3.98
assert len(LOG) == 1 and abs(LOG[0, 4] - 3.98) < 1e-9 and LOG[0, 2] == 2, "Selbsttest Grid"
# Boden: Short bei 100 (Bid), Kurs steigt stark -> Equity <= Boden
bid2 = np.array([100.0, 100.0, 101.6, 1100.0, 1101.0]); ask2 = bid2 + 0.2; ts2 = np.array([0, 60000, 61000, 62000, 63000], np.int64) + 10**12
LOG2, _, BOD2, bal2, _, _ = g["simuliere"](ts2, bid2, ask2, np.array([0, 1, 0, 0, 0], np.int64), np.array([False, False]), np.array([True, False]), 0, 10000.0, 8000.0, 1.0, 1.0, 1.5, 2.0, 2, 100.0, 0.06, 0.0, 0.0, True, True, False)
print(LOG2, BOD2, bal2); assert len(BOD2) == 1 and abs(bal2 - (10000 - 2000.8 - 0.12)) < 1e-6, "Selbsttest Boden"
print("SELBSTTEST ok")
