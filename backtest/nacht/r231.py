# Runde 231: ORDER BLOCKS (ICT/SMC) auf 15m/1h/4h/Tag mit Einstieg auf 1m/5m. MNQ 1m 10/2021-09/2026.
# Bullischer OB = letzte Abwaertskerze vor einer Bewegung, die innerhalb von 5 Kerzen mit Schluss ueber das hoechste Hoch der 10 Kerzen davor bricht (BOS).
# Zone = Hoch/Tief der OB-Kerze (Variante: nur Koerper). Aktiv ab Schluss der BOS-Kerze, erster Ruecktest. Einstiege wie r219 (Limit/LTF-MSS/LTF-IFVG),
# Ziel 2R/3R/16:00, RTH oder 24h, mit/gegen. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools, time
exec(open("nacht/r219.py").read().split("ALTER = {")[0])
ALTER = {15: 1440, 60: 3 * 1440, 240: 10 * 1440, 1440: 30 * 1440}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []; LTF = {tf: ltf_arrays(tf) for tf in (1, 5)}
for htfm in (15, 60, 240, 1440):
    idx, end, h, l, c = htf(htfm); o = O[idx]
    for koerper in (False, True):
        zs, zd, zlo, zhi = [], [], [], []
        for i in range(11, len(idx) - 6):
            for dr in (1, -1):
                if (dr == 1 and not c[i] < o[i]) or (dr == -1 and not c[i] > o[i]): continue
                ref = h[i - 10:i + 1].max() if dr == 1 else l[i - 10:i + 1].min()
                for k in range(i + 1, i + 6):
                    if (dr == 1 and c[k] > ref) or (dr == -1 and c[k] < ref):
                        lo_, hi_ = (min(o[i], c[i]), max(o[i], c[i])) if koerper else (l[i], h[i])
                        s = end[k]
                        if s < len(O): zs.append(s); zd.append(dr); zlo.append(lo_); zhi.append(hi_)
                        break
                    if (dr == 1 and c[k] < o[i]) or (dr == -1 and c[k] > o[i]): break
        Z_ = pd.DataFrame(dict(s=zs, d=zd, lo=zlo, hi=zhi)).drop_duplicates()
        for modus, ltf, rth, zr in itertools.product((0, 1, 2), (1, 5), (1, 0), (2.0, 3.0, 0.0)):
            if modus == 0 and ltf == 5: continue
            li, le, lo_, lh, ll, lc, m2k = LTF[ltf]
            out, ein = zonen_lauf(O, H, L, C, MI, Z_.s.to_numpy(np.int64), Z_.d.to_numpy(np.int64), Z_.lo.to_numpy(), Z_.hi.to_numpy(), ALTER[htfm], modus, li, le, lo_, lh, ll, lc, m2k, rth, zr)
            ok = ein >= 0
            for ri, rn in ((0, "mit"), (1, "gegen")):
                v = out[ok, ri]; p_ = PER[ein[ok]]; m = ~np.isnan(v); v, p_ = v[m], p_[m]
                if len(v) < 30: continue
                r = dict(HTF={15: "15m", 60: "1h", 240: "4h", 1440: "Tag"}[htfm], Zone="Koerper" if koerper else "Docht", Einstieg=["Limit Kante", "LTF-MSS", "LTF-IFVG"][modus],
                         LTF=f"{ltf}m", Sitzung="RTH" if rth else "24h", Ziel=f"{zr:g}R" if zr else "16:00", Richtung=rn)
                for pp, nm in enumerate(("21-23", "24-25", "2026")):
                    w = v[p_ == pp]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan
                rows.append(r)
        print(f"{htfm}m {'Koerper' if koerper else 'Docht'}: {len(Z_)} OBs", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r231_orderblocks.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
for rn in ("mit", "gegen"):
    X = R[R.Richtung == rn]; a = (X["N 21-23"] >= 60) & (X["PF 21-23"] >= 1.15); b = a & (X["PF 24-25"] >= 1.1); c_ = b & (X["N 2026"] >= 15) & (X["PF 2026"] >= 1.05)
    print(f"{rn:6s}: {len(X)} | Lernen: {a.sum()} | +Pruefen: {b.sum()} | +Test: {c_.sum()} | Median-PF {X['PF 21-23'].median():.2f}/{X['PF 24-25'].median():.2f}/{X['PF 2026'].median():.2f}")
print(R[R.Richtung == "mit"].groupby(["HTF", "Einstieg"])[["PF 21-23", "PF 24-25", "PF 2026"]].median().round(2).to_string())
X = R[(R["N 21-23"] >= 60) & (R["PF 21-23"] >= 1.15) & (R["PF 24-25"] >= 1.1) & (R["N 2026"] >= 15) & (R["PF 2026"] >= 1.05)]
print("\nBestehen alle drei:"); print(X.sort_values("PF 24-25", ascending=False).head(25).to_string(index=False))
