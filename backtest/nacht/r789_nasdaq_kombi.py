#!/usr/bin/env python3
# r789 (beschreibend, Nutzerfrage): Nasdaq-V2-Bot (FTMO-Plan 1,25 %, Tagesergebnisse 2021-26) + IBS-Regeln D01 und D06 (NAS100-CFD, Kosten 1,5 Pkt + 0,02 %/Tag)
# auf FTMO 100K. IBS-Groesse als Anteil des Kontos (Nennwert), Tagesergebnis = Bewertung zum Tagesschluss 16:00 NY.
import numpy as np, pandas as pd, r788_katalog as KAT
from r788_lib import *
from r788_lib import _trades
LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
M = lade("MNQ"); B = M["tag"]; c = B.c; dat = B.datum; FN = {k[0]: k for k in KAT.K}
T = pd.read_excel("../berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx", sheet_name="Tagesergebnisse", parse_dates=["Datum"]).set_index("Datum")
V2 = T.Nasdaq
def ibs_tage(sid, anteil, konto=100000.0):
    pos = FN[sid][4](B); E, X, _ = _trades(np.asarray(pos, float), c)
    tag = pd.Series(0.0, index=dat); tr = []
    for e, x in zip(E, X):
        nenn = anteil * konto; stueck = nenn / c[e]
        for i in range(e + 1, x + 1): tag.iloc[i] += stueck * (c[i] - c[i - 1]) - nenn * 0.0002 * (dat[i] - dat[i - 1]).days
        tag.iloc[e] -= stueck * 0.75; tag.iloc[x] -= stueck * 0.75                       # halber Spread beim Ein- und Ausstieg
        tr.append(stueck * (c[x] - c[e]) - stueck * 1.5 - nenn * 0.0002 * (dat[x] - dat[e]).days)
    return tag, np.array(tr), pd.Series([dat[e] for e in E])
def kenn(tag, nm, trades=None):
    tag = tag[(tag.index >= "2021-01-04") & (tag.index <= "2026-11-23")]
    mon = tag.groupby(tag.index.to_period("M")).sum(); eq = tag.cumsum(); dd = (eq.cummax() - eq).max()
    pf_t = (trades[trades > 0].sum() / -trades[trades < 0].sum()) if trades is not None and len(trades) else np.nan
    pf_d = tag[tag > 0].sum() / -tag[tag < 0].sum()
    p(f"  {nm:44s} | {mon.mean():+8,.0f} $/Monat | Monate plus {100 * (mon > 0).mean():3.0f} % | PF Tage {pf_d:.2f}" + (f" Trades {pf_t:.2f}" if pf_t == pf_t else "") +
      f" | max. Rueckgang {dd:7,.0f} $ | schlechtester Tag {tag.min():+7,.0f} $ | Tage < -5.000 $: {int((tag < -5000).sum())}")
    return tag
p("r789 - Nasdaq-V2 + IBS D01 + IBS D06 auf FTMO 100K, 2021-01 bis 2026-11 (gleicher Zeitraum wie der FTMO-Plan), ohne Zinseszins")
p("\n== einzeln")
v2 = kenn(V2.reindex(pd.DatetimeIndex(sorted(set(V2.index) | set(dat[dat >= "2021-01-04"])))).fillna(0), "Nasdaq-V2 (1,25 % je Trade, wie Plan)")
ERG = {}
for anteil in (0.25, 0.5, 1.0):
    for sid in ("D01", "D06"):
        tg, tr, ed = ibs_tage(sid, anteil); m = (ed >= "2021-01-04").values
        ERG[(sid, anteil)] = kenn(tg, f"{sid} mit {int(anteil * 100)} % des Kontos als Nennwert", tr[m])
p("\n== zusammen (V2 + D01 + D06)")
for anteil in (0.25, 0.5, 1.0):
    alle = pd.concat([v2, ERG[("D01", anteil)], ERG[("D06", anteil)]], axis=1).fillna(0).sum(axis=1)
    kenn(alle, f"V2 + D01 + D06 je {int(anteil * 100)} %")
    kor = pd.concat([v2, ERG[("D01", anteil)] + ERG[("D06", anteil)]], axis=1).fillna(0); kor = kor[kor.index >= "2021-01-04"]
    if anteil == 0.5: p(f"     Korrelation V2 <-> IBS (Tage): {kor.corr().iloc[0, 1]:+.2f}")
p("\n== IBS allein ueber den ganzen Zeitraum 2010-2026 (je 50 %, zum Vergleich, inkl. 2020)")
for sid in ("D01", "D06"):
    tg, tr, ed = ibs_tage(sid, 0.5); mon = tg.groupby(tg.index.to_period("M")).sum(); eq = tg.cumsum()
    p(f"  {sid}: {mon.mean():+,.0f} $/Monat | PF Trades {tr[tr > 0].sum() / -tr[tr < 0].sum():.2f} | max. Rueckgang {(eq.cummax() - eq).max():,.0f} $ | schlechtester Tag {tg.min():+,.0f} $ ({tg.idxmin().date()}) | schlechtester Trade {tr.min():+,.0f} $")
open("r789_log.txt", "w").write("\n".join(LOG) + "\n")
