# r985: US500-ORB (r930b, ER-Tage) + VIX-Sprung-Regel im FTMO-100K-Plan. Vorab r985_vorab.json. Aufruf: cd backtest/nacht && python3 r985_us500_vix.py
import numpy as np, pandas as pd
s45 = open("r945_bremse.py").read(); exec(s45[:s45.index("R = {}")]); LOG.clear()          # Y (Endfassung), dt, C, konto(), lauf()
F = pd.read_csv("../daten/fred_VIXCLS.csv", index_col=0, parse_dates=True, na_values=".").iloc[:, 0].dropna()
spr = (F.pct_change() > 0.10).rename("spr").reset_index().rename(columns={"observation_date": "dt"})
spx = pd.read_parquet("r930b_orb_er.parquet")["SPXUSD"].dropna(); spx.index = pd.DatetimeIndex(spx.index)
fl = pd.merge_asof(pd.DataFrame({"dt": spx.index.normalize()}), spr.sort_values("dt"), on="dt", allow_exact_matches=False).spr.fillna(False).astype(bool).to_numpy()
q(f"r985 - US500-ORB {len(spx)} Trades, an VIX-Sprung-Folgetagen {fl.sum()} ({spx[fl].mean():+.3f} R vs sonst {spx[~fl].mean():+.3f} R)")
Y0 = Y.copy(); c = C[dt >= "2021-01-01"]; ERG = {}
VAR = {"E0": Y0}
for risk in (0.05, 0.10):
    VAR[f"U{int(risk * 100):02d}"] = Y0 + (spx * risk * 1000).reindex(dt).fillna(0)
    VAR[f"U{int(risk * 100):02d}V"] = Y0 + (spx.where(~fl, 0.0) * risk * 1000).reindex(dt).fillna(0)
for nm, yy in VAR.items():
    globals()["Y"] = yy.rename("y"); B = lauf("2021-01-01", "2026-12-31", "C0", n=1500)
    x = yy[dt >= "2021-01-01"]; mon = x.index.to_period("M"); ms = mon.unique(); E = []
    for k in range(len(ms) - 24 + 1):
        sel = (mon >= ms[k]) & (mon < ms[k] + 24); mo = np.array([(p - ms[k]).n for p in mon[sel]])
        az, geb, verl = konto(x[sel].values, c[sel].values, mo, "C0"); E.append(dict(summe=sum(b for _, b in az), verl=verl))
    E = pd.DataFrame(E); ERG[nm] = (E.summe.median(), int((E.verl > 0).sum()), B.summe.median() / 48, (B.verl > 0).mean())
    q(f"{nm:5s}: echt 48 Starts Verluste {ERG[nm][1]}/48, 24 M Median {ERG[nm][0]:,.0f} $, schlechtester {E.summe.min():,.0f} $ | Bootstrap {ERG[nm][2]:,.0f} $/Mon, Verlust {ERG[nm][3]:.0%}")
a = ERG["E0"]
for nm in VAR:
    if nm == "E0": continue
    b = ERG[nm]; ok = b[0] > a[0] and b[1] <= a[1] and b[3] <= a[3] and b[2] >= a[2]
    q(f"  {nm}: {'BESTANDEN' if ok else 'nicht bestanden'}")
open("r985_log.txt", "w").write("\n".join(LOG) + "\n")
