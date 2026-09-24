# Trend (Gold Fib+Korb 30m) + Optionsverkauf (synthetisch) als Portfolio
import numpy as np, pandas as pd, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("fibkorb.py").read())
    import optionen as op
trendR = t2.assign(tag=pd.to_datetime(t2.t1, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()).groupby("tag").R.sum()
tage = op.S.index
trend = trendR.reindex(tage, fill_value=0.0)
OPT = {"Iron Fly 7T": (7, 0, 0.15, 0.25, 0, 7), "Iron Condor 30T 20/5": (30, 0.20, 0.05, 0.5, 0, 7), "Strangle 30T bis Verfall": (30, 0.20, 0, 0, 0, 7)}
def dd(s): e = s.cumsum(); return (e.cummax() - e).max()
rows = []
for nm, par in OPT.items():
    _, pt = op.lauf(*par); pt = pt.reindex(tage, fill_value=0.0)
    for risk, kt in [(100, 0), (0, 1), (100, 1), (100, 2), (50, 1)]:
        s = trend * risk + pt * kt
        if s.abs().sum() == 0: continue
        m = s.resample("ME").sum()
        rows.append(dict(option=nm, trend_risiko=risk, opt_kontrakte=kt, usd_mon=s.sum() / 60, maxDD=dd(s), R_DD=s.sum() / dd(s),
                         mon_plus=(m > 0).mean(), schlechtester_monat=m.min(),
                         **{str(j): s[s.index.year == j].sum() for j in range(2021, 2027)}))
    mt = trend.resample("ME").sum(); mo = pt.resample("ME").sum()
    print(nm, "Korrelation Monate Trend/Option:", round(mt.corr(mo), 2))
e = pd.DataFrame(rows).drop_duplicates(subset=["trend_risiko", "opt_kontrakte", "usd_mon"])
pd.set_option("display.width", 250); print(e.round(2).to_string(index=False))
