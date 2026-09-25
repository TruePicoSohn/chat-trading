# Runde 64: EINE Strategie allein im Prop-Konto - feste Ziele (2R/3R) vs. individuelle SL/TP (13 Ausstiege aus r63), verschiedene Risiken.
import sys, io, contextlib, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r61.py").read(); src = src[:src.index("ROH = {}")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
import scalp
TRS = pickle.load(open("nacht/r64_tr.pkl", "rb"))
fix = lambda r: (lambda bal, room: r)
PO = {"fest 200": dict(eval=fix(200), fund=fix(200)), "fest 300": dict(eval=fix(300), fund=fix(300)), "fest 500": dict(eval=fix(500), fund=fix(500)),
      "dyn 20/12 %": dict(eval=dyn(0.20, 100, 500), fund=dyn(0.12, 100, 400)), "dyn 30/15 %": dict(eval=dyn(0.30, 150, 700), fund=dyn(0.15, 100, 500))}
rows = []
basen = sorted({k[:4] for k in TRS})
for b in basen:
    ex = {k[4]: v for k, v in TRS.items() if k[:4] == b}
    for en, tr in ex.items():
        TR = tr.assign(m=b[0]); TR["tag"] = datum(TR.t_aus); TR["pv"] = PVx[b[0]]; grp = {d: g for d, g in TR.groupby("tag")}
        DAYS = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
        D25 = [x for x in DAYS if x[0] >= pd.Timestamp("2025-01-01")]
        R = tr.R.to_numpy(); a = tr.t_aus < T25
        for pn, pol in PO.items():
            ss = range(0, len(DAYS) - 500, 5); res = [konto_ev(s, pol, "Lucid") for s in ss]; st = np.array([r[0] for r in res])
            erste = [r[1][0][0] - s for s, r in zip(ss, res) if r[1]]; ev_n, ev = kette(D25, pol, "Lucid")
            rows.append(dict(strategie=f"{b[0]} {b[1]} {b[2]} {b[3]}", ausstieg=en, fest=en in ("3R (bisher)", "2R"), n=len(R), tr_mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R),
                             R_21_24=R[a.to_numpy()].sum(), risiko=pn, bestanden=(st == "bestanden").mean(), geplatzt=(st == "geplatzt").mean(), zeit=(st == "Zeit").mean(),
                             erste_ausz_tag=np.median(erste) if erste else np.nan, ausgezahlt=np.mean([sum(x for _, x in r[1]) for r in res]), ab25_evals=ev_n, ab25_usd=sum(x for _, x in ev)))
    print(b, flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r64.pkl")
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200); F = lambda v: f"{v:,.0f}" if abs(v) >= 100 else f"{v:.2f}"
# je Strategie: bester fester Ausstieg vs. bester individueller (Auswahl des Ausstiegs nach R 2021-24), jeweils beste Risiko-Regel nach Ø ausgezahlt
out = []
for s_, g in e.groupby("strategie"):
    for fest in (True, False):
        h = g[g.fest == fest]
        if h.empty: continue
        en = h.groupby("ausstieg").R_21_24.first().idxmax(); z = h[h.ausstieg == en].sort_values("ausgezahlt", ascending=False).iloc[0]
        out.append(z)
print(pd.DataFrame(out)[["strategie", "ausstieg", "tr_mon", "wr", "pf", "risiko", "bestanden", "geplatzt", "zeit", "erste_ausz_tag", "ausgezahlt", "ab25_evals", "ab25_usd"]].to_string(index=False, float_format=F))
