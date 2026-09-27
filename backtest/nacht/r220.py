# Runde 220: Tages-IFVG -> 1m-LTF-IFVG-Einstieg (r219-Bester), Einzeltrades exportieren und 2026 auf ECHTEN TICKS (Sekunden) nachrechnen.
# Nur RTH-Einstiege (Sekunden-Cache deckt 00:00-16:15). Gleicher Einstieg/Stop/Ziel, Ausfuehrung auf Sekunden statt Minuten.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r219.py").read().split("ALTER = {")[0]; exec(src)
from r200 import ausf, hm
ALTER = {1440: 30 * 1440}
idx, end, h, l, c = htf(1440)
zs, zd, zlo, zhi = [], [], [], []
for i in range(2, len(idx)):
    s = end[i]
    if s >= len(O): continue
    if l[i] > h[i - 2]: zs.append(s); zd.append(1); zlo.append(h[i - 2]); zhi.append(l[i])
    if h[i] < l[i - 2]: zs.append(s); zd.append(-1); zlo.append(h[i]); zhi.append(l[i - 2])
ifv = []
for s, dd, lo, hi in zip(zs, zd, zlo, zhi):
    seg = C[s:min(s + ALTER[1440], len(C))]; br = np.flatnonzero(seg < lo) if dd == 1 else np.flatnonzero(seg > hi)
    if len(br): ifv.append((s + br[0] + 1, -dd, lo, hi))
I = pd.DataFrame(ifv, columns=["s", "d", "lo", "hi"]); I = I[I.s < len(O)]
li, le, lo_, lh, ll, lc, m2k = ltf_arrays(1)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for zr, zn in ((0.0, "16:00"), (2.0, "2R"), (3.0, "3R")):
    out, ein = zonen_lauf(O, H, L, C, MI, I.s.to_numpy(np.int64), I.d.to_numpy(np.int64), I.lo.to_numpy(), I.hi.to_numpy(), ALTER[1440], 2, li, le, lo_, lh, ll, lc, m2k, 1, zr)
    ok = ein >= 0; E = I[ok].copy(); E["ein"] = ein[ok]; E["usd"] = out[ok, 0]; E = E.dropna(subset=["usd"])
    E["dt"] = DT[E.ein]; E["mi"] = MI[E.ein]
    # Stop wie in zonen_lauf: Extrem seit Tipp -> hier aus 1m nachrechnen (Tipp = erste Minute ab s mit Beruehrung)
    rows = []
    Z = np.load("nacht/r200_sek.npz")
    for r in E.itertuples():
        if r.dt < "2026-01-01" or r.dt not in Z.files: continue
        dr = int(r.d); tap = next(j for j in range(r.s, len(O)) if (dr == 1 and L[j] <= r.hi) or (dr == -1 and H[j] >= r.lo))
        ext = (L[tap:r.ein].min() if dr == 1 else H[tap:r.ein].max()); sl = ext - dr * 0.5; e = O[r.ein] + dr * 0.25; dist = abs(e - sl)
        S = Z[r.dt]; SS = S if dr > 0 else np.stack([S[0], -S[1], -S[3], -S[2], -S[4]])
        t0 = int(r.mi) * 60; i0 = np.searchsorted(SS[0], t0)
        if i0 >= len(SS[0]): continue
        e_t = SS[1][i0] + 0.25
        res = ausf(SS, t0, 1, e_t - dist, zR=zr if zr else 0, ziel=None if zr else 1e12, t_end=hm(1600))
        rows.append((r.dt, r.usd, res[0] if res else np.nan, dist))
    X = pd.DataFrame(rows, columns=["dt", "usd_kerze", "usd_tick", "stop_pkt"]).dropna()
    alle = E.usd.to_numpy(); j = E.dt.str[:4].to_numpy()
    print(f"Tages-IFVG 1m-IFVG RTH Ziel {zn}: 5J N {len(alle)} PF {pf(alle):.2f} Summe {alle.sum():+,.0f} $ | je Jahr " + " ".join(f"{y}:{pf(alle[j == y]):.2f}" for y in sorted(set(j))))
    print(f"   2026 Kerzen vs. Ticks (gleiche Trades, N {len(X)}): Kerzen PF {pf(X.usd_kerze.to_numpy()):.2f} ({X.usd_kerze.sum():+,.0f} $) | Ticks PF {pf(X.usd_tick.to_numpy()):.2f} ({X.usd_tick.sum():+,.0f} $) | Stop Median {X.stop_pkt.median():.1f} Pkt")
    E.to_csv(f"nacht/r220_trades_{zn.replace(':', '')}.csv", index=False)
