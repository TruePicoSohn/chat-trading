# r563b: LuxAlgo ICT Concepts - NEU gerechnet mit der geprueften Maschine nacht/ict_lib.py (v2, Testprogramm nacht/test_ict_lib.py: 0 Fehler).
# Unterschiede zu r563 (v1): Limit erst 1 Tick durch, Kerzenpfad fuer mit/gegen identisch, Modell A nur aktive FVG, OB/Breaker als Ereignislisten,
# kein Uebernacht-Ausstieg, Luecken ueber den Stop wie real. Sonst gleiche Modelle/Raster/Kosten (1,74 Pkt) wie r563.
import sys, os, itertools, time; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
import ict_lib as I
t0 = time.time()
D = I.lade_daten(os.environ.get("DATEN", "daten/mnq_1m_db.parquet")); O, H, L, C, MI, MIL, TAG, WT, JAHR = (D[k] for k in ("O", "H", "L", "C", "MI", "MIL", "TAG", "WT", "JAHR"))
KOST = 1.74
TF = {tf: I.tf_kerzen(D, tf) for tf in (1, 5)}
OBJ = {tf: I.lux(*TF[tf][:4]) for tf in (1, 5)}
ORB = {}
for n_or in (5, 15, 30):
    m = (MI >= 570) & (MI < 570 + n_or) & (WT < 5)
    g = pd.DataFrame({"t": TAG[m], "h": H[m], "l": L[m]}).groupby("t").agg(h=("h", "max"), l=("l", "min"), n=("h", "size"))
    g = g[g.n >= 0.8 * n_or]; ORB[n_or] = {int(t): (r.h, r.l) for t, r in zip(g.index, g.itertuples())}
SITZ = {"NY-KZ 07-09": lambda mi, mil: (mi >= 420) & (mi < 540), "London-KZ 07-10 LDN": lambda mi, mil: (mil >= 420) & (mil < 600),
        "NY 09:30-12": lambda mi, mil: (mi >= 570) & (mi < 720), "alle 02-15 NY": lambda mi, mil: (mi >= 120) & (mi < 900)}

def setups(modell, tf, sitz, stopart, rr, extra):
    o, h, l, c, i0, i1 = TF[tf]
    (mss, zz_lo, zz_hi, fu_t, fu_b, fd_t, fd_b, au_t, au_b, au_k, ad_t, ad_b, ad_k, ifu_t, ifu_b, ifd_t, ifd_b, ev_k, ev_art, ev_t, ev_b) = OBJ[tf]
    mi_b = MI[i1]; mil_b = MIL[i1]; wt = WT[i1]
    ok_s = (SITZ[sitz](mi_b, mil_b) & (wt < 5)) if sitz else np.ones(len(c), bool)
    P, Dd, T, E, S = [], [], [], [], []
    gueltig = 30 * tf
    def add(k, d, typ, e, s):
        if i1[k] + 1 < len(O): P.append(i1[k] + 1); Dd.append(d); T.append(typ); E.append(e); S.append(s)
    if modell == "A":
        arm = 0; arm_bis = -1; arm_ab = -1
        for k in range(len(c)):
            if mss[k] != 0: arm = mss[k]; arm_ab = k - 10; arm_bis = k + 30
            if arm != 0 and k <= arm_bis and ok_s[k]:
                if arm == 1 and au_k[k] >= arm_ab:
                    add(k, 1, 0, au_t[k], (au_b[k] if stopart == "fvg" else zz_lo[k]) - 0.5); arm = 0
                elif arm == -1 and ad_k[k] >= arm_ab:
                    add(k, -1, 0, ad_b[k], (ad_t[k] if stopart == "fvg" else zz_hi[k]) + 0.5); arm = 0
    elif modell == "B":
        for k in np.flatnonzero(np.isfinite(ifu_t) & ok_s): add(k, 1, 0 if extra == "retest" else 1, ifu_t[k], (ifu_b[k] if stopart == "fvg" else zz_lo[k]) - 0.5)
        for k in np.flatnonzero(np.isfinite(ifd_t) & ok_s): add(k, -1, 0 if extra == "retest" else 1, ifd_b[k], (ifd_t[k] if stopart == "fvg" else zz_hi[k]) + 0.5)
    elif modell in ("C", "D"):
        n_or = extra; orb = ORB[n_or]; tagk = TAG[i1]
        tg, st0 = np.unique(tagk, return_index=True); st1 = np.r_[st0[1:], len(tagk)]
        for td, a_, b_ in zip(tg, st0, st1):
            if td not in orb: continue
            ks = np.arange(a_, b_); orh, orl = orb[td]; mid = (orh + orl) / 2; d = 0; kb = -1
            for k in ks:
                if MI[i0[k]] < 570 + n_or: continue
                if mi_b[k] >= 690: break
                if c[k] > orh: d = 1; kb = k; break
                if c[k] < orl: d = -1; kb = k; break
            if d == 0: continue
            if modell == "D":
                add(kb, d, 1, 0.0, ((orl if stopart == "gegen" else mid) - 0.5) if d == 1 else ((orh if stopart == "gegen" else mid) + 0.5)); continue
            for k in ks[ks >= kb]:
                if mi_b[k] >= 720: break
                if d == 1 and np.isfinite(fu_t[k]): add(k, 1, 0, fu_t[k], (fu_b[k] if stopart == "fvg" else mid) - 0.5); break
                if d == -1 and np.isfinite(fd_t[k]): add(k, -1, 0, fd_b[k], (fd_t[k] if stopart == "fvg" else mid) + 0.5); break
    elif modell in ("E", "F"):
        art_l, art_s = (1, -1) if modell == "E" else (2, -2)
        for k, a, t_, b_ in zip(ev_k, ev_art, ev_t, ev_b):
            if not ok_s[k]: continue
            if a == art_l: add(k, 1, 0, t_, (b_ if stopart == "fvg" else zz_lo[k]) - 0.5)
            elif a == art_s: add(k, -1, 0, b_, (t_ if stopart == "fvg" else zz_hi[k]) + 0.5)
    if not P: return None
    P = np.array(P, np.int64); o_ = np.argsort(P, kind="stable")
    return (P[o_], np.array(Dd, np.int64)[o_], np.array(T, np.int64)[o_], np.array(E, float)[o_], np.array(S, float)[o_],
            np.full(len(P), float(rr)), (P + gueltig)[o_])

def run(su):
    out, fi, ex = I.sim(*su, O, H, L, C, MI, TAG, KOST)
    return out, fi
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
if __name__ == "__main__":
    GRID = []
    for tf, sz, st, rr in itertools.product((1, 5), SITZ, ("fvg", "swing"), (1.0, 2.0, 3.0)):
        GRID += [("A", tf, sz, st, rr, None), ("E", tf, sz, st, rr, None), ("F", tf, sz, st, rr, None), ("B", tf, sz, st, rr, "retest"), ("B", tf, sz, st, rr, "markt")]
    for tf, n_or, st, rr in itertools.product((1, 5), (5, 15, 30), ("fvg", "mitte"), (1.0, 2.0, 3.0)): GRID.append(("C", tf, None, st, rr, n_or))
    for n_or, st, rr in itertools.product((5, 15, 30), ("gegen", "mitte"), (1.0, 2.0, 3.0, 0.0)): GRID.append(("D", 1, None, st, rr, n_or))
    zeilen = []
    for (m, tf, sz, st, rr, ex) in GRID:
        su = setups(m, tf, sz, st, rr, ex)
        if su is None: continue
        out, fi = run(su); ok = fi >= 0; jj = JAHR[fi[ok]]
        for v, vn in ((0, "mit"), (1, "gegen")):
            x = out[ok, v]; mm = ~np.isnan(x); x, j_ = x[mm], jj[mm]
            if len(x) < 40: continue
            zeilen.append({"Modell": m, "TF": f"{tf}m", "Sitzung": sz or f"ORB {ex}m", "Stop": st, "Ziel": f"{rr:g}R" if rr else "15:55", "Einstieg": ex if m == "B" else "",
                           "Richtung": vn, "N": len(x), "N/J": round(len(x) / 6.8), "Pkt/Trade": round(x.mean(), 2), "PF": round(pf(x), 2),
                           "PF 20-23": round(pf(x[j_ <= 2023]), 2), "PF 24-26": round(pf(x[j_ >= 2024]), 2), "$ 24-26": round(2 * x[j_ >= 2024].sum()),
                           "Jahre+": int(sum(x[j_ == y].sum() > 0 for y in range(2020, 2027)))})
    R = pd.DataFrame(zeilen); R.to_csv(f"nacht/r563b_luxalgo_ict_v2_{os.environ.get('DSNAME', 'echt')}.csv", index=False)
    print(f"{len(GRID)} Varianten in {time.time() - t0:.0f}s")
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
    for vn in ("mit", "gegen"):
        X = R[R.Richtung == vn]; b = (X["PF 20-23"] >= 1.1) & (X["PF 24-26"] >= 1.1) & (X.N >= 100)
        print(f"{vn:6s}: {len(X)} Varianten | beide Haelften PF >= 1,1 (N >= 100): {b.sum()} ({100 * b.mean():.1f} %) | Median-PF {X.PF.median():.2f}")
    V1 = pd.read_csv("nacht/r563_luxalgo_ict.csv")
    print("\nMedian-PF je Modell: v2 (mit | gegen) und v1 (mit | gegen)")
    g2 = R.groupby(["Modell", "Richtung"]).PF.median().unstack(); g1 = V1.groupby(["Modell", "Richtung"]).PF.median().unstack()
    print(pd.concat({"v2": g2, "v1": g1}, axis=1).round(2).to_string())
    print("\nAuswahl-Test je Modell (v2): bestes nach PF 2020-23 (N >= 100) -> 2024-26")
    for m in sorted(R.Modell.unique()):
        for vn in ("mit", "gegen"):
            X = R[(R.Modell == m) & (R.Richtung == vn) & (R.N >= 100)]
            if X.empty: continue
            b = X.sort_values("PF 20-23", ascending=False).iloc[0]
            print(f"  {m} {vn:5s}: {b.TF} {b.Sitzung} Stop {b.Stop} Ziel {b.Ziel} {b.Einstieg} | PF 20-23 {b['PF 20-23']:.2f} -> 24-26 {b['PF 24-26']:.2f} ({b['$ 24-26']:+,} $), N/J {b['N/J']}")
    print("\nBreaker (F) 5m v2 vs v1 (PF mit | gegen):")
    k = ["Modell", "TF", "Sitzung", "Stop", "Ziel", "Richtung"]
    m2 = R[(R.Modell == "F") & (R.TF == "5m")].set_index(k).PF; m1 = V1[(V1.Modell == "F") & (V1.TF == "5m")].set_index(k).PF
    print(pd.concat({"v2": m2, "v1": m1}, axis=1).unstack("Richtung").round(2).to_string())
    print("\nBeste 20 (mit, nach schwaecherer Haelfte):")
    X = R[(R.Richtung == "mit") & (R.N >= 100)].assign(minPF=lambda d: d[["PF 20-23", "PF 24-26"]].min(axis=1)).sort_values("minPF", ascending=False)
    print(X.head(20).drop(columns=["Richtung"]).to_string(index=False))
