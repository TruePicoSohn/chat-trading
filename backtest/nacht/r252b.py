# Runde 252b: PRUEFUNG 2 - Abschneide-Test (Vorgriff): Signale auf Daten bis zum Stichtag muessen identisch sein mit den Signalen auf allen Daten.
import subprocess, os, pandas as pd, numpy as np, sys
sys.path.insert(0, "."); import markt
N = len(markt.lade("MNQ")); cuts = [int(N * f) for f in (0.3, 0.55, 0.8)] + [N]
for c in cuts: subprocess.run([sys.executable, "nacht/r252.py"], env=dict(os.environ, CUT=str(c)), check=True, stdout=subprocess.DEVNULL)
voll = pd.read_pickle(f"nacht/r252_cut_{N}.pkl")
for c in cuts[:-1]:
    teil = pd.read_pickle(f"nacht/r252_cut_{c}.pkl"); fehler = 0; n = 0
    for k in voll:
        a = [x for x in voll[k] if x[0] < c - 1500]; b = [x for x in teil[k] if x[0] < c - 1500]     # Signale deutlich vor dem Stichtag (I-Zonen brauchen Vorlauf)
        n += len(a); fehler += sum(1 for x, y in zip(a, b) if not (x[0] == y[0] and x[1] == y[1] and np.allclose([v for v in x[2:] if v == v], [v for v in y[2:] if v == v]))) + abs(len(a) - len(b))
    print(f"Stichtag bei Zeile {c:,}: {n} Signale davor, Abweichungen: {fehler}")
for c in cuts: os.remove(f"nacht/r252_cut_{c}.pkl")
