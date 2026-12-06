# r896b (Rechnung): Gewichts-Varianten des adaptiven Filters in der FTMO-Simulation (bestaetigt / nicht bestaetigt, wenn Filter aktiv).
# Aufruf: cd backtest/nacht && python3 r896b_gewichte.py
import numpy as np, pandas as pd
src = open("r896_ftmo_wirkung.py").read(); exec(src[:src.index("Ro = O.R")])
def adaptiv_w(R, b, hi, lo, n=250):
    w = np.ones(len(R)); r, b = R.values, b.values.astype(bool)
    for i in range(n, len(R)):
        rr, bb = r[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any() and rr[bb].mean() - rr[~bb].mean() > 0: w[i] = hi if b[i] else lo
    return pd.Series(w, index=R.index)
Ro = O.R; c944 = K.c[mi == 584]; c944.index = c944.index.normalize(); N = pd.read_parquet("r849_nasdaq.parquet")["KA|Basis"].dropna()
KA = pd.DataFrame({"R": N}); KA["d"] = np.sign((c944 - o930).reindex(KA.index)); KA["b"] = np.sign((o930 - o900).reindex(KA.index)) == KA.d; KA = KA.dropna(); KA = KA[KA.d != 0]
b_o = A1.fillna(False).astype(bool); orb05 = (Ro * 250).reindex(dt).fillna(0)
for hi, lo in ((1.0, 1.0), (1.5, 0.5), (1.25, 0.75), (1.0, 0.5), (1.0, 0.0)):
    wo, wk = adaptiv_w(Ro, b_o, hi, lo), adaptiv_w(KA.R, KA.b, hi, lo)
    y = T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
    globals()["Y"] = y.rename("y"); x = y[y.index >= "2021-01-01"]; e = x.cumsum(); r = [f"Gewicht {hi}/{lo}: {x.groupby(x.index.to_period('M')).sum().mean():+,.0f} $/Mon, Rueckgang {(e - e.cummax()).min():+,.0f}"]
    for von, bis, zn in (("2021-01-01", "2026-12-31", "normal"), ("2025-01-01", "2026-12-31", "stark")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: 4 J. {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
open("r896b_log.txt", "w").write("\n".join(LOG) + "\n")
