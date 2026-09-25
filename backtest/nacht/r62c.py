# Runde 62c: groessere Pakete (C/D aus r62b) mit kleinerem Risiko je Bot - bleibt das Konto sicher und kommt mehr raus?
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r62b.py").read(); src = src[:src.index("pol = POL")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
PO = {"15 % / 8 % (bisher)": POL["dynamisch 15 % / 8 %"], "10 % / 6 %": dict(eval=dyn(0.10, 60, 300), fund=dyn(0.06, 60, 220)),
      "8 % / 5 %": dict(eval=dyn(0.08, 50, 250), fund=dyn(0.05, 50, 180)), "6 % / 4 %": dict(eval=dyn(0.06, 50, 200), fund=dyn(0.04, 50, 150))}
rows = []
for name, bots in (("A bisher 17", ALT), ("C bisher + neue Zeiten", {**ALT, **ZUSATZ}), ("D ersetzt + neue Zeiten", {**ERSATZ, **ZUSATZ})):
    T_ = [einzeln([x for k in bots if k[0] == m for x in bots[k]]).assign(m=m) for m in set(k[0] for k in bots)]
    TR = pd.concat(T_); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    D25 = [x for x in DAYS if x[0] >= pd.Timestamp("2025-01-01")]
    for pn, pol in PO.items():
        if name.startswith("A") and pn != "15 % / 8 % (bisher)": continue
        for firma in ("Lucid", "MFFU"):
            ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, firma) for s in ss]; st = np.array([r[0] for r in res])
            erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]; ev_n, ev = kette(D25, pol, firma)
            rows.append(dict(paket=name, risiko=pn, firma=firma, bestanden_5j=(st == "bestanden").mean(), geplatzt_5j=(st == "geplatzt").mean(),
                             erste_ausz_tag=np.median(erste) if erste else np.nan, ausgezahlt_5j=np.mean([sum(b for _, b in r[1]) for r in res]),
                             ab25_evals=ev_n, ab25_payouts=len(ev), ab25_usd=sum(b for _, b in ev)))
        print(name, pn, flush=True)
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:,.0f}" if abs(v) >= 100 else f"{v:.2f}"))
