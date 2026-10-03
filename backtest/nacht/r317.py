# Runde 317 (Nacht-Zyklus 14): QUERSCHNITT UEBER MAERKTE - die Bibliotheken der Nacht (r304 Buch-Setups, r308 ICT, r310 Kalender, r314 Brooks) auf Gold (MGC) und S&P (MES/ES),
# mit richtigen Kosten (MGC 0,45 Pkt, ES als MES 1,0 Pkt). Frage: Was traegt auf MEHREREN Maerkten (MNQ-Ergebnisse aus r304/r308/r310/r314)?
# r308-ICT braucht fuer SMT einen Partner: MGC -> MNQ (Notloesung), ES -> MNQ.
import sys, importlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
ns = {}; exec(open("nacht/r304.py").read().split("FILTER = {}")[0], ns)
r308 = importlib.import_module("r308"); r310 = importlib.import_module("r310"); r314 = importlib.import_module("r314")
_orig = matrizen
def setups(X):
    T = {}
    for nm, fn in (("Buch", ns["setups"]), ("ICT", r308.setups), ("Kalender", r310.setups), ("Brooks", r314.setups)):
        try:
            if nm == "ICT":
                r308.matrizen = lambda mk, raster=None: _orig("MNQ" if mk in ("ES", "ETH") else mk, raster)   # SMT-Partner = MNQ
            T.update({f"{nm}: {k}": v for k, v in fn(X).items()})
        except Exception as ex: print("  Fehler", nm, ex)
    return T
if __name__ == "__main__":
    lauf("r317", ("MGC", "ES"), setups, seed=317, paare=False)
