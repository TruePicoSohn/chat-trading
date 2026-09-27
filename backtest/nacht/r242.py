# Runde 242: Lucid-Flex-Drawdown genau nachgeprueft (Hilfe-Center 09/2026) - Empfindlichkeit der Geschaefts-Simulation.
# Regeln: MLL 2000 $ unter dem HOECHSTEN TAGESSCHLUSS; steigt nur mit Tagesschluessen; sperrt bei 50.100 $ sobald ein Schluss > 52.100 $;
# Auszahlungsantrag setzt MLL auf 50.100 $; Reset (nur Eval) 90 $ stellt alles auf Anfang (Saldo, MLL, Tage).
# Offene Frage: Bruch schon INTRADAY bei Beruehrung (bisherige Annahme, streng) oder nur am Tagesschluss (locker)? -> beide rechnen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
p, t, _ = baue(PL["Sitzungsplan ohne R + I1"], True)
def zeige(nm, tt, P_):
    X = np.array([geschaeft(p, tt, p, tt, s, 250, P_) for s in test_st]); a = X[:, 1]
    print(f"  {nm:52s} Netto/12M {X[:, 0].mean():7,.0f} $ | Median Tage bis 1. Auszahlung {np.median(a):.0f} | <=60 T {(a <= 60).mean():.0%} | nie {(a == 999).mean():.0%}")
print("Sitzungsplan ohne R + I1, News-Regel an, 50K, Konto-Starts 2024-10..2026-03 (TEST):")
for fee in (150, 90):
    P_ = dict(PAR["50K"]); P_["fee"] = fee
    zeige(f"Bruch intraday (streng)   Eval/Reset {fee} $", t, P_)
    zeige(f"Bruch nur Tagesschluss (locker) Eval/Reset {fee} $", np.minimum(p, 0), P_)
eq = np.cumsum(p); print(f"\nTage mit intraday-Tief schlechter als Tagesschluss um >500 $: {(t < p - 500).sum()} von {len(p)}")
