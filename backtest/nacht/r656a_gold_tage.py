# r656a: Gold-Tagesreihen fuer die Kombination mit F5 (GNF Stop 0,5 ATR, GNF-ORB 08:35/Gegenseite), MGC-Kosten 0,42 $/oz; historisch und auf heute skaliert. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s = open("nacht/r655_monte_carlo_lots.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s)
if __name__ == "__main__":
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, [20 * 3600, 30000, 30900, 31800, 43200, 59100, 60900]); T = T[WT_TAG[T.d.values] < 5].reset_index(drop=True)
    ATR_HEUTE = float(T.ATRv.values[-1]); kost = 0.42; z = []
    for sn, X in (("GNF", gnf(T, 0.5)), ("ORB", orb(T, "k30900", "Gegenseite"))):
        for rw in X.itertuples():
            tag_abs = int(T.d.values[rw.zeile]) + int(d0)
            z.append(dict(tag=tag_abs, strat=sn, pnl_hist=rw.brutto - kost, risk_hist=rw.risiko + kost,
                          pnl_heute=rw.brutto / rw.atr * ATR_HEUTE - kost, risk_heute=rw.risiko / rw.atr * ATR_HEUTE + kost))
    alle = pd.DataFrame({"tag": T.d.values + int(d0)})
    pd.DataFrame(z).to_csv("nacht/r656_gold_trades.csv", index=False); alle.to_csv("nacht/r656_gold_kalender.csv", index=False)
    print(f"Gold-Trades {len(z)}, Kalender {len(alle)} Tage, ATR heute {ATR_HEUTE:.1f}")
