#!/usr/bin/env python3
# r794 (beschreibend, Nutzerfrage "9-Regel-Bot mit Kern-Bot in eine MQ5"): Nasdaq-V2 (FTMO-Plan 1,25 %) + alle 9 Rueckkauf-Regeln
# je 10 % von 100.000 (feste Basis) auf FTMO 100K, 2021-01 bis 2026-11. Methode wie r789 (Tagesbewertung 16:00 NY, CFD-Kosten).
exec(open("r789_nasdaq_kombi.py").read().split('p("r789 -')[0])
REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
p("r794 - Nasdaq-V2 + 9 Rueckkauf-Regeln auf FTMO 100K, 2021-01 bis 2026-11, ohne Zinseszins")
v2 = kenn(V2.reindex(pd.DatetimeIndex(sorted(set(V2.index) | set(dat[dat >= "2021-01-04"])))).fillna(0), "Nasdaq-V2 allein (1,25 % je Trade)")
for anteil in (0.10, 0.05):
    teile = [ibs_tage(s, anteil)[0] for s in REG]
    r9 = pd.concat(teile, axis=1).fillna(0).sum(axis=1)
    kenn(r9, f"9 Regeln je {int(anteil * 100)} % allein")
    alle = pd.concat([v2, r9], axis=1).fillna(0).sum(axis=1)
    t = kenn(alle, f"V2 + 9 Regeln je {int(anteil * 100)} %")
    p(f"     schlechteste 3 Tage: " + ", ".join(f"{d.date()} {v:+,.0f} $" for d, v in t.nsmallest(3).items()))
open("r794_log.txt", "w").write("\n".join(LOG) + "\n")
