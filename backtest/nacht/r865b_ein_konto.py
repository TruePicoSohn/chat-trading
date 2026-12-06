# r865b: EIN FTMO-Swing-Konto (100K oder 200K = groesstes Einzelkonto), Risiko x1,0/x1,15/x1,3, Puffer 10 % der AKTUELLEN Groesse (auch nach Scaling).
# Aufruf: cd backtest/nacht && python3 r865b_ein_konto.py
src = open("r865_10k_ziel.py").read(); exec(src[:src.index('q("r865 - Wie')]); LOG.clear()
src_k = src[src.index("def konto("):src.index("def lauf(")].replace("PUF = puf_pct * S0", "PUF = puf_pct * S0").replace(
    "if cum >= PUF + 0.02 * S0", "PUF = puf_pct * S\n        if cum >= PUF + 0.02 * S0")
exec(src_k)
q("r865b - EIN Konto: 10.000 $/Monat? (aktueller Gesamtplan, FTMO-Kosten, Puffer 10 % der aktuellen Groesse, 1.500 Pfade x 48 Monate)")
for nm, von, bis in (("NORMAL wie 2021-2026", "2021-01-01", "2026-12-31"), ("STARK wie 2025-2026", "2025-01-01", "2026-12-31")):
    q(f"\n{nm}:")
    for S0 in (100000, 200000):
        for risiko in (1.0, 1.15, 1.3):
            for sc in (False, True):
                E, mm = lauf(von, bis, S0, sc, risiko)
                q(f"  {S0 / 1000:4.0f}K Risiko x{risiko:.2f} Scaling {'ja  ' if sc else 'nein'} | Gewinn {mm * S0 / 1e5:+7,.0f} $/Mon | Auszahlung/Monat J1 {E.j1.median():6,.0f} J2 {E.j2.median():6,.0f} "
                  f"J3 {E.j3.median():6,.0f} J4 {E.j4.median():6,.0f} | 10K ab Monat {E.m10k.median():4.0f} ({E.m10k.notna().mean():4.0%}) | Konto verloren {(E.verl > 0).mean():4.0%}"
                  + (f" | Groesse Ende {E.S.median() / 1000:,.0f}K" if sc else ""))
open("r865b_log.txt", "w").write("\n".join(LOG) + "\n")
