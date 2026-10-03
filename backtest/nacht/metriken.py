# Standard-Kennzahlen fuer alle Auswertungen (Nutzerwunsch): Zeitraum, Trades, Trades je Tag, Winrate, Profitfaktor, Durchschnitt je Trade, PnL je Tag,
# laengste Gewinn- und Verlustserie (Trades), bester/schlechtester Tag, laengste Serie Plus-Tage / Minus-Tage und groesstes Einkommen in einer Plus-Tage-Serie, max. Rueckgang. Eingabe: Trade-Ergebnisse in zeitlicher Reihenfolge ($) und das Datum je Trade.
import numpy as np, pandas as pd
def serie(v, gewinn=True):
    best = cur = 0
    for x in v:
        cur = cur + 1 if ((x > 0) if gewinn else (x <= 0)) else 0; best = max(best, cur)
    return best
def tagesserien(t):
    t = np.asarray(t, float); bp = bm = cp = cm = 0; best_sum = cur_sum = 0.0
    for x in t:
        if x > 0: cp += 1; cur_sum += x; cm = 0
        elif x < 0: cm += 1; cp = 0; cur_sum = 0.0
        else: continue                                      # Tag ohne Trade unterbricht keine Serie
        bp = max(bp, cp); bm = max(bm, cm); best_sum = max(best_sum, cur_sum)
    return bp, bm, best_sum
def kennzahlen(v, datum, alle_tage=None, name=None):
    v = np.asarray(v, float); datum = pd.Series(pd.to_datetime(datum)).reset_index(drop=True)
    tage = pd.Series(v).groupby(datum.dt.normalize()).sum()
    if alle_tage is not None: tage = tage.reindex(pd.to_datetime(alle_tage)).fillna(0)
    nt = len(tage) if alle_tage is not None else max(len(tage), 1); eq = tage.cumsum()
    z = {} if name is None else {"Strategie": name}
    z.update(Zeitraum=f"{datum.min():%Y-%m} bis {datum.max():%Y-%m}" if len(v) else "-", Trades=len(v), Trades_je_Tag=round(len(v) / nt, 2),
             Winrate=f"{(v > 0).mean():.0%}" if len(v) else "-", Profitfaktor=round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2),
             Schnitt_je_Trade=round(v.mean(), 1) if len(v) else 0, PnL_je_Tag=round(tage.sum() / nt, 1),
             max_Gewinnserie=serie(v, True), max_Verlustserie=serie(v, False), bester_Tag=round(tage.max()), schlechtester_Tag=round(tage.min()))
    bp, bm, bs = tagesserien(tage.to_numpy())
    z.update(max_Plus_Tage_Serie=bp, max_Einkommen_Serie=round(bs), max_Minus_Tage_Serie=bm, max_Rueckgang=round((eq - eq.cummax()).min()))
    return z
