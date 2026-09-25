# Runde 67e: neues Paket (bisher 17 + 9 neue, r67d) - Auszahlungen je Monat (1 Konto nach dem anderen, ganzer Zeitraum), Vergleich mit bisher.
import sys, io, contextlib, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r67d.py").read(); src = src[:src.index("SEL = {m: [] for m in")] if "SEL = {m: [] for m in" in src else src[:src.index("us = {k: NEU[k]")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
src = open("nacht/r67d.py").read(); exec(src[src.index("us = {k: NEU[k]"):src.index("ERG = {}")])
ERG = pickle.load(open("nacht/r67d.pkl", "rb")); S_, L_ = ERG[False]
B = basis_arrays(False); cid = {}
for m_ in B: CAND.append(als_cand(m_, B[m_])); cid[m_] = len(CAND) - 1
def paket(nneu):
    ids = {m_: [cid[m_]] + v[1:1 + sum(1 for r in L_.head(nneu).itertuples() if r.m == m_)] for m_, v in S_.items()}
    return pd.concat([symbol_tag(v, True).assign(m=m_) for m_, v in ids.items()])
pol = POL["dynamisch 15 % / 8 %"]
for name, n_ in (("bisher 17 Bots", 0), ("bisher + 9 neue (26 Bots)", 9)):
    TR = paket(n_); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx); grp = {d: g for d, g in TR.groupby("tag")}
    D = [(d, grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3))) for d in tage_idx]
    for firma in ("Lucid", "MFFU"):
        ev_n, ev = kette(D, pol, firma)
        mon = pd.Series([b for _, b in ev], index=[D[k][0].to_period("M") for k, _ in ev]).groupby(level=0).sum()
        alle = pd.period_range(D[0][0].to_period("M"), D[-1][0].to_period("M"), freq="M"); mon = mon.reindex(alle, fill_value=0)
        ab = mon.iloc[4:]
        print(f"{name:26s} {firma:5s} | Konten gekauft {ev_n} | Payouts {len(ev)} | gesamt {sum(b for _, b in ev):,.0f} $ | Monate mit Payout {(ab > 0).sum()}/{len(ab)} "
              f"| Ø je Monat {ab.mean():,.0f} $ | Median {ab.median():,.0f} $ | je Payout Ø {np.mean([b for _, b in ev]):,.0f} $")
        if n_ and firma == "Lucid":
            for j in sorted({p.year for p in mon.index}): print("   ", j, " ".join(f"{p.month:02d}:{v:,.0f}" for p, v in mon.items() if p.year == j))
