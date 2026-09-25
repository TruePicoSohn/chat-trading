# Runde 67f: neues 26-Bot-Paket - verschiedene Risiko-Regeln (auch hoeher als bisher, und Eval hoch / Funded niedrig).
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r67e.py").read(); src = src[:src.index("pol = POL")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
fix = lambda r: (lambda bal, room: r)
PO = {"dyn 15/8 % (bisher)": POL["dynamisch 15 % / 8 %"], "dyn 20/10 %": dict(eval=dyn(0.20, 100, 500), fund=dyn(0.10, 100, 350)),
      "dyn 25/12 %": dict(eval=dyn(0.25, 100, 600), fund=dyn(0.12, 100, 400)), "dyn 30/15 %": dict(eval=dyn(0.30, 150, 700), fund=dyn(0.15, 100, 500)),
      "Eval dyn 25 % / Funded dyn 8 %": dict(eval=dyn(0.25, 100, 600), fund=dyn(0.08, 100, 300)),
      "fest 200": dict(eval=fix(200), fund=fix(200)), "fest 300": dict(eval=fix(300), fund=fix(300)), "fest 400 Eval / 200 Funded": dict(eval=fix(400), fund=fix(200))}
for name, n_ in (("bisher 17 Bots", 0), ("26 Bots", 9)):
    TR = paket(n_); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    for pn, pol in PO.items():
        if n_ == 0 and pn not in ("dyn 15/8 % (bisher)", "dyn 25/12 %", "Eval dyn 25 % / Funded dyn 8 %"): continue
        for firma in ("Lucid", "MFFU"):
            ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, firma) for s in ss]; st = np.array([r[0] for r in res])
            erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]
            ev_n, ev = kette(DAYS, pol, firma); mon = pd.Series([b for _, b in ev], index=[DAYS[k][0].to_period("M") for k, _ in ev]).groupby(level=0).sum()
            alle = pd.period_range(DAYS[0][0].to_period("M"), DAYS[-1][0].to_period("M"), freq="M"); mon = mon.reindex(alle, fill_value=0).iloc[4:]
            print(f"{name:15s} {pn:30s} {firma:5s} | bestanden {(st == 'bestanden').mean():.0%} geplatzt {(st == 'geplatzt').mean():.0%} | 1. Ausz. Tag {np.median(erste) if erste else float('nan'):.0f} "
                  f"| Ø je Konto (12 Mon.) {np.mean([sum(b for _, b in r[1]) for r in res]):,.0f} $ | 1 Konto 2021-26: {ev_n} gekauft, {sum(b for _, b in ev):,.0f} $, Monate mit Payout {(mon > 0).sum()}/{len(mon)}", flush=True)
