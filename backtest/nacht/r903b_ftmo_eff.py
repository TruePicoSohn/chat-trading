# r903b (Rechnung): FTMO-Wirkung, ORB mit EFF-Filter (r901/r902) statt bzw. neben A1; Kern-A mit A1. EIN 100K-Konto, Plan ohne BTC-TREND. Aufruf: cd backtest/nacht && python3 r903b_ftmo_eff.py
import numpy as np, pandas as pd
src = open("r896b_gewichte.py").read(); exec(src[:src.index("for hi, lo in")]); LOG.clear()
EF = pd.read_parquet("r902_orb_eff.parquet")
def w_orb(art, hi, lo):
    if art == "A1": return adaptiv_w(Ro, b_o, hi, lo)
    if art == "EFF": return adaptiv_w(EF.R, EF.EFF, hi, lo).reindex(Ro.index).fillna(1.0)
    return pd.Series(1.0, index=Ro.index)
for art, hi, lo in (("-", 1.0, 1.0), ("A1", 1.25, 0.75), ("EFF", 1.25, 0.75), ("EFF", 1.5, 0.5), ("EFF", 1.0, 0.5), ("EFF", 1.25, 0.5)):
    wo, wk = w_orb(art, hi, lo), (adaptiv_w(KA.R, KA.b, 1.25, 0.75) if art != "-" else pd.Series(1.0, index=KA.index))
    y = T.y + (Ro * wo * 250).reindex(dt).fillna(0) + l20 + ((wk - 1) * KA.R * 224).reindex(dt).fillna(0)
    globals()["Y"] = y.rename("y"); x = y[y.index >= "2021-01-01"]; e = x.cumsum()
    r = [f"ORB-Filter {art:3s} {hi}/{lo} (KA A1 {'1,25/0,75' if art != '-' else 'aus'}): {x.groupby(x.index.to_period('M')).sum().mean():+,.0f} $/Mon, Rueckgang {(e - e.cummax()).min():+,.0f}"]
    for von, bis, zn in (("2021-01-01", "2026-12-31", "normal"), ("2025-01-01", "2026-12-31", "stark")):
        E = lauf(von, bis, "C0", n=1500); r.append(f"{zn}: 4 J. {E.summe.median() / 48:6,.0f} $/Mon, Verlust {(E.verl > 0).mean():3.0%}")
    q(" | ".join(r))
open("r903b_log.txt", "w").write("\n".join(LOG) + "\n")
