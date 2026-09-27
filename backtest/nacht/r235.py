# Runde 235: NEWS-Tage (FOMC 2021-26, CPI 2025-26, NFP ~ 1. Freitag) je Baustein auf MNQ - Journal-Protokoll:
# Regel "an News-Tagen aussetzen" bzw. "nur News-Tage" wird auf 2021-23 gelernt, auf 2024-25 und 2026 geprueft.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r232.py").read(); exec(src.rsplit("lern_st = [", 1)[0])
FOMC = set("2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16".split())
CPI = set("2025-01-15 2025-02-12 2025-03-12 2025-04-10 2025-05-13 2025-06-11 2025-07-15 2025-08-12 2025-09-11 2025-10-24 2025-12-18 2026-01-13 2026-02-13 2026-03-11 2026-04-10 2026-05-12 2026-06-10 2026-07-14 2026-08-12 2026-09-11".split())
NFP = {str(x.date()) for x in pd.date_range("2021-01-01", "2026-12-31", freq="WOM-1FRI")}
TA = np.array(TAGE); nw = np.array([t in FOMC or t in CPI or t in NFP for t in TA]); fo = np.array([t in FOMC for t in TA])
per = np.where(TA < "2024-01-01", 0, np.where(TA < "2026-01-01", 1, 2))
BAU = {}
for s, q in (("P", (1, 0, 0)), ("C", 1), ("L", (1, 0, 0)), ("B", 1), ("I", 1), ("M", 1)):
    BAU[s] = serie({s: q, "HG": 0})[0]
for s in ("R", "W", "N3"): BAU[s] = NEU[s]
for s in ("VP", "POC", "LW", "NA", "HG", "K"): BAU[s] = ADDA[s]
pf = lambda v: v[v != 0][v[v != 0] > 0].sum() / max(-v[v != 0][v[v != 0] < 0].sum(), 1e-9) if (v != 0).any() else np.nan
rows = []
for s, p in BAU.items():
    r = dict(Baustein=s)
    for p_, nm in enumerate(("21-23", "24-25", "2026")):
        r[f"News {nm}"] = round(pf(p[(per == p_) & nw]), 2); r[f"ohne {nm}"] = round(pf(p[(per == p_) & ~nw]), 2); r[f"FOMC {nm}"] = round(pf(p[(per == p_) & fo]), 2)
    gel = p[(per == 0) & nw].sum() < 0 and pf(p[(per == 0) & nw]) < 0.85
    best = gel and p[(per == 1) & nw].sum() < 0
    r["Lektion 'News aussetzen' gelernt"] = gel; r["bestaetigt 24-25"] = best; r["2026 News-Summe"] = round(p[(per == 2) & nw].sum()); rows.append(r)
R = pd.DataFrame(rows); pd.set_option("display.width", 260); print(R.to_string(index=False)); R.to_csv("nacht/r235_news.csv", index=False)
print(f"\nNews-Tage: {nw.sum()} von {len(TA)}")
