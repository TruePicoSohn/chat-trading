import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r14.py").read().split("\nrows = []\nfor risiko")[0])
t = pd.concat([usd(gold, 10.0, 500, "min1", 10), usd(MCL, 100.0, 500, "min1", 10)]); t = t[t.q > 0].sort_values("datum")
r = t.R.to_numpy(); s = m = sw = mw = 0
for v in r:
    s = s + 1 if v < 0 else 0; m = max(m, s); sw = sw + 1 if v > 0 else 0; mw = max(mw, sw)
mon = t.groupby(t.datum.dt.to_period("M")).R.sum(); y = t.groupby(t.datum.dt.year).R.sum(); eq = t.R.cumsum()
print("Paket 500$ | Trades", len(t), "| laengste Verlustserie", m, "| laengste Gewinnserie", mw, "| Monate im Plus", round((mon > 0).mean(), 2),
      "| schlechtester Monat", round(mon.min()), "| bester Monat", round(mon.max()), "| max DD", round((eq.cummax() - eq).max()))
print("Jahre:", {k: round(v) for k, v in y.items()}, "| Monate < -1000$:", int((mon < -1000).sum()))
