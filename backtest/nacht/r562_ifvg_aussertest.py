# r562: ECHTER AUSSERTEST des ICT-Bausteins I (r219/r220: Tages-IFVG -> 1m-IFVG-Einstieg, RTH, raus 16:00 / 2R / 3R).
# Gefunden auf echtem MNQ 08/2021-09/2026. Hier: Nasdaq-100-1-Min (HistData, Ersatz) 01/2020-10/2026 -> 01/2020-07/2021 = NIE gesehen.
# Gleiche Rechenmaschine (zonen_lauf/exit_sim aus r219, Kosten 2,48 $ + 1 Tick je Seite, 2 $/Pkt), dazu "gegen" als Kontrolle.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r219.py").read().split("ALTER = {")[0]
src = src.replace('d = markt.lade("MNQ").reset_index(drop=True)',
                  'd = pd.read_parquet("daten/nq_1m_hd.parquet").reset_index(); d["t"] = (d.zeit_utc - pd.Timestamp(0)) // pd.Timedelta("1s"); d = d[["t","o","h","l","c"]]')
src = src.replace('d = d[d.dt >= "2021-08-01"].reset_index(drop=True)', 'd = d.reset_index(drop=True)')
exec(src)
ALTER = {1440: 30 * 1440}
idx, end, h, l, c = htf(1440)
zs, zd, zlo, zhi = [], [], [], []
for i in range(2, len(idx)):
    s = end[i]
    if s >= len(O): continue
    if l[i] > h[i - 2]: zs.append(s); zd.append(1); zlo.append(h[i - 2]); zhi.append(l[i])
    if h[i] < l[i - 2]: zs.append(s); zd.append(-1); zlo.append(h[i]); zhi.append(l[i - 2])
Z = pd.DataFrame(dict(s=zs, d=zd, lo=zlo, hi=zhi))
ifv = []
for r in Z.itertuples():
    seg = C[r.s:min(r.s + ALTER[1440], len(C))]; br = np.flatnonzero(seg < r.lo) if r.d == 1 else np.flatnonzero(seg > r.hi)
    if len(br): ifv.append((r.s + br[0] + 1, -r.d, r.lo, r.hi))
I = pd.DataFrame(ifv, columns=["s", "d", "lo", "hi"]); I = I[I.s < len(O)]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print(f"Tageszonen: FVG {len(Z)}, IFVG {len(I)}")
for art, ZZ in (("IFVG (Baustein I)", I), ("FVG (Kontrolle: frische Zone)", Z)):
    for modus, mname in ((2, "1m-IFVG-Einstieg"), (1, "1m-MSS-Einstieg"), (0, "Limit Kante")):
        li, le, lo_, lh, ll, lc, m2k = ltf_arrays(1)
        for zr, zn in ((0.0, "16:00"), (2.0, "2R"), (3.0, "3R")):
            out, ein = zonen_lauf(O, H, L, C, MI, ZZ.s.to_numpy(np.int64), ZZ.d.to_numpy(np.int64), ZZ.lo.to_numpy(), ZZ.hi.to_numpy(),
                                  ALTER[1440], modus, li, le, lo_, lh, ll, lc, m2k, 1, zr)
            ok = ein >= 0; j = JAHR[ein[ok]]; dts = DT[ein[ok]]
            for ri, rn in ((0, "mit"), (1, "gegen")):
                v = out[ok, ri]; m = ~np.isnan(v); vv, jj, dd = v[m], j[m], dts[m]
                aus = dd < "2021-08-01"; innen = ~aus
                print(f"{art:30s} {mname:17s} Ziel {zn:5s} {rn:5s} | AUSSERTEST 01/20-07/21: N {aus.sum():3d} PF {pf(vv[aus]):.2f} {vv[aus].sum():+7,.0f} $ "
                      f"| bekannt 08/21-10/26: N {innen.sum():3d} PF {pf(vv[innen]):.2f} {vv[innen].sum():+7,.0f} $ | je Jahr " +
                      " ".join(f"{y % 100}:{pf(vv[jj == y]):.2f}" for y in sorted(set(jj))))

# ---- Abgleich mit den Original-Trades (echter MNQ, r220_trades_1600.csv): gleiche Tage/Richtung?
alt = pd.read_csv("nacht/r220_trades_1600.csv")
li, le, lo_, lh, ll, lc, m2k = ltf_arrays(1)
out, ein = zonen_lauf(O, H, L, C, MI, I.s.to_numpy(np.int64), I.d.to_numpy(np.int64), I.lo.to_numpy(), I.hi.to_numpy(), ALTER[1440], 2, li, le, lo_, lh, ll, lc, m2k, 1, 0.0)
ok = (ein >= 0) & ~np.isnan(out[:, 0]); neu = pd.DataFrame({"dt": DT[ein[ok]], "d": I.d.to_numpy()[ok], "usd": out[ok, 0]})
neu = neu[(neu.dt >= alt.dt.min()) & (neu.dt <= alt.dt.max())]
a = set(zip(alt.dt, alt.d)); b = set(zip(neu.dt, neu.d)); gem = a & b
print(f"\nAbgleich 1m-IFVG 16:00, {alt.dt.min()}..{alt.dt.max()}: Original (echter MNQ) {len(a)} Trades, Ersatz {len(b)} Trades, gleicher Tag+Richtung {len(gem)}")
ma = alt.set_index(["dt", "d"]).usd; mb = neu.groupby(["dt", "d"]).usd.sum()
g = list(gem)
if g:
    x, y = ma.groupby(level=[0, 1]).sum().loc[g], mb.loc[g]
    print(f"  auf gemeinsamen Trades: Original PF {pf(x.to_numpy()):.2f} ({x.sum():+,.0f} $), Ersatz PF {pf(y.to_numpy()):.2f} ({y.sum():+,.0f} $), Vorzeichen gleich {100*(np.sign(x.to_numpy()) == np.sign(y.to_numpy())).mean():.0f} %")
nur_a = ma.groupby(level=[0, 1]).sum().drop(index=g, errors="ignore"); print(f"  nur im Original: {len(nur_a)} Trades, PF {pf(nur_a.to_numpy()):.2f} ({nur_a.sum():+,.0f} $)")
