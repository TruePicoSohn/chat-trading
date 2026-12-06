# r909: Volumen-Schock als Risikobremse (Plan halbieren). Vorab r909_vorab.json. Aufruf: cd backtest/nacht && python3 r909_schockbremse.py
import numpy as np, pandas as pd
src = open("r903b_ftmo_eff.py").read(); exec(src[:src.index("for art, hi, lo in")]); LOG.clear()
wo, wk = w_orb("EFF", 1.25, 0.5), adaptiv_w(KA.R, KA.b, 1.25, 0.75)
Y0 = T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
sN = (mi >= 1080) | (mi < 480); tN = (K.index[sN] + pd.Timedelta(hours=6)).normalize(); VN = K[sN].groupby(tN).v.sum()
VN = VN[VN.index.day_of_week < 5]; rv = VN / VN.rolling(20, min_periods=15).mean().shift(1)
x = (Y0 + C)[dt >= "2021-01-01"]; r_ = rv.reindex(x.index)
for th in (1.5, 2.0, 2.5):
    s = r_ > th; q(f"Schwelle {th}: {s.sum()} Schocktage 2021-26 | Plan-Tag Mittel Schock {x[s].mean():+,.0f} (Std {x[s].std():,.0f}, schlechtester {x[s].min():+,.0f}) | normal {x[~s].mean():+,.0f} (Std {x[~s].std():,.0f}, schlechtester {x[~s].min():+,.0f})")
q(f"  schlechteste 5 Plan-Tage und ihr Nacht-Volumen relativ: " + " | ".join(f"{d.date()} {v:+,.0f} (RV {r_.get(d, np.nan):.1f})" for d, v in x.nsmallest(5).items()))
ER = {}
for th in (None, 1.5, 2.0, 2.5):
    f = pd.Series(1.0, index=dt) if th is None else pd.Series(np.where(rv.reindex(dt).fillna(0) > th, 0.5, 1.0), index=dt)
    globals()["Y"] = (Y0 * f).rename("y"); Cs = C.copy(); globals()["C"] = C * f
    r = [f"{'ohne Bremse' if th is None else f'Bremse > {th}'}:"]
    for von, bis, zn in (("2021-01-01", "2026-12-31", "normal"), ("2025-01-01", "2026-12-31", "stark")):
        E = lauf(von, bis, "C0", n=1500); ER[(th, zn)] = E; r.append(f"{zn}: {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    globals()["C"] = Cs; q(" | ".join(r))
a, b = ER[(None, "normal")], ER[(2.0, "normal")]
ok = (a.verl > 0).mean() - (b.verl > 0).mean() >= 0.02 and b.summe.median() >= 0.95 * a.summe.median()
q(f"  -> Schwelle 2,0: {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r909_log.txt", "w").write("\n".join(LOG) + "\n")
