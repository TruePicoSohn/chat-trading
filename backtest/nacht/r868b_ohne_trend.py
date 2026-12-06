# r868b (Korrektur): Gesamtplan OHNE BTC-TREND bzw. TREND 10 % Nennwert (nach Marktwert), EIN Konto. Aufruf: cd backtest/nacht && python3 r868b_ohne_trend.py
import numpy as np, pandas as pd
src = open("r865_10k_ziel.py").read(); exec(src[:src.index('q("r865 - Wie')]); LOG.clear()
src_k = src[src.index("def konto("):src.index("def lauf(")].replace("if cum >= PUF + 0.02 * S0", "PUF = puf_pct * S\n        if cum >= PUF + 0.02 * S0"); exec(src_k)
tm = pd.read_parquet("r868_plan_tage.parquet").trend_mtm.reindex(dt).fillna(0)
for nm, y in (("OHNE TREND", T.y + orb + l20), ("TREND 10 %", T.y + orb + l20 + 0.5 * tm)):
    Y = y.rename("y"); x = Y[Y.index >= "2021-01-01"]; e = x.cumsum(); C2 = C[C.index >= "2021-01-01"]
    q(f"\n{nm}: {x.groupby(x.index.to_period('M')).sum().mean():+,.0f} $/Monat je 100K | groesster Rueckgang {(e - e.cummax()).min():+,.0f} | schlimmster Tag inkl. offen {(x + C2.clip(upper=0)).min():+,.0f}")
    for von, bis, zn in (("2021-01-01", "2026-12-31", "NORMAL 21-26"), ("2025-01-01", "2026-12-31", "STARK 25-26")):
        for S0 in (100000, 200000):
            for sc in (False, True):
                E, mm = lauf(von, bis, S0, sc, 1.0, n=1000)
                q(f"  {zn} {S0 / 1000:4.0f}K Scaling {'ja  ' if sc else 'nein'} | Gewinn {mm * S0 / 1e5:+7,.0f} $/Mon | Auszahlung/Monat J1 {E.j1.median():6,.0f} J2 {E.j2.median():6,.0f} "
                  f"J3 {E.j3.median():6,.0f} J4 {E.j4.median():6,.0f} | 10K ab Monat {E.m10k.median():4.0f} ({E.m10k.notna().mean():4.0%}) | Konto verloren {(E.verl > 0).mean():4.0%}")
open("r868b_log.txt", "w").write("\n".join(LOG) + "\n")
