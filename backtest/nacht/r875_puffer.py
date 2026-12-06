# r875 (Rechnung, keine Auswahl): Puffer 2,5/5/7,5/10 % fuer EIN 100K-Konto, korrigierter Plan ohne BTC-TREND (r868b). Aufruf: cd backtest/nacht && python3 r875_puffer.py
import numpy as np, pandas as pd
s9 = open("r869c_risiko.py").read(); exec(s9[:s9.index("V = [")]); LOG.clear()
src_k = s9[s9.index("def konto("):s9.index("def lauf(")].replace("PUF = 0.10 * S", "PUF = PUFP * S")
for von, bis, nm in (("2021-01-01", "2026-12-31", "NORMAL 2021-26"), ("2025-01-01", "2026-12-31", "STARK 2025-26")):
    q(f"\n{nm} (EIN 100K-Konto, Scaling an, aktuelle Bots ohne BTC-TREND):")
    for PUFP in (0.025, 0.05, 0.075, 0.10):
        exec(src_k)                                                                    # konto() mit diesem Puffer
        E = lauf(von, bis, "C0")
        q(f"  Puffer {PUFP:5.1%}: 1. Auszahlung Monat {E.erste.median():4.0f} (10 %: {E.erste.quantile(0.1):.0f} | 90 %: {E.erste.quantile(0.9):.0f}) | J1 {E.j1.median():5,.0f} J2 {E.j2.median():6,.0f} $/Mon | "
          f"4 J. Summe {E.summe.median():8,.0f} $ ({E.summe.median() / 48:6,.0f}/Mon) | Konto verloren {(E.verl > 0).mean():4.0%}")
open("r875_log.txt", "w").write("\n".join(LOG) + "\n")
