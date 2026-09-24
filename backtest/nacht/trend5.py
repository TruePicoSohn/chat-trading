# Symmetrischer 5-Signal-Trend (wie Korb) fuer beliebigen Markt, Wert je Minute (letzte fertige 60m-Kerze)
import sys; sys.path.insert(0, "."); import numpy as np, pandas as pd, lib, buch, guide, neu
def trend_minute(m):
    mk = buch.Markt(m); k = mk.K[60]; kh = lib.kerzen(mk.d, 240); c = k["c"].to_numpy()
    sig = [np.sign(buch.sma(c, 50) - buch.sma(c, 200)), np.sign(buch.sma(c, 10) - buch.sma(c, 50)),
           buch.s_kanal(k, 50, "ausbruch"), guide.s_macd(k), neu.mit_htf_trend(neu.ensemble(k, 4), k, kh)]
    s = np.nan_to_num(np.vstack(sig)).sum(0); i = mk.idx[60]
    return pd.Series(np.where(i >= 0, s[np.clip(i, 0, None)], 0.0), index=mk.d.t.to_numpy() + 60)   # Index = Schlusszeit der Minute
