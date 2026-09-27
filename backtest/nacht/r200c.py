# Runde 200c: Warum Ticks 2026 (PF ~1,1) und 5-J-Kerzen (PF ~0,88) beim Macro-Setup auseinanderliegen?
# (a) gleiche Tage 2026, gleiche Signale, aber Ausfuehrung auf 1m-Kerzen aus denselben Ticks -> Ausfuehrungs-Effekt
# (b) 5 Jahre Kerzen fuer die auf Ticks besten Varianten (Breaker LB30, SB Ziel Liq)
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools, markt
from r200 import kerzen, ausf, macro_baer, sb_baer, gesp, MACROS, SBW, hm, ROLL
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
Z = np.load("nacht/r200_sek.npz"); T26 = [d for d in sorted(Z.files) if d not in ROLL]
S26 = {d: Z[d] for d in T26}
M26 = {}
for d in T26:
    st, o, h, l, c = kerzen(S26[d], 1); M26[d] = np.stack([st.astype(float), o, h, l, c])
def macro(Sd, Xd, tage, tf, LB, typen, zR, grace=0):
    u = []
    for dt in tage:
        K = kerzen(Sd[dt], tf)
        for a, b in MACROS:
            for dr, KK in ((-1, K), (1, gesp(K))):
                for typ, t0, sh, sz in macro_baer(*KK, hm(a), hm(b), tf, grace, LB):
                    if typen not in ("beide", typ): continue
                    r = ausf(Xd[dt], t0, dr, -sh if dr > 0 else sh, zR=zR)
                    if r: u.append((dt, r[0]))
    return u
def sb(Sd, Xd, tage, tf, eart, ziel, fenster):
    u = []
    for dt in tage:
        K = kerzen(Sd[dt], tf)
        for a, b in fenster:
            for dr, KK in ((-1, K), (1, gesp(K))):
                f = -1 if dr > 0 else 1
                for t0, k_, c_, stp, liq in sb_baer(*KK, hm(a), hm(b), tf):
                    r = ausf(Xd[dt], t0, dr, f * stp, zR=2.0 if ziel == "Liq" else float(ziel), ziel=f * liq if ziel == "Liq" else None,
                             limit=f * (k_ if eart == "Kante" else c_), t_cancel=hm(b), t_end=hm(925) if a == 300 else hm(1614))
                    if r: u.append((dt, r[0]))
    return u
def z(name, u):
    v = np.array([x[1] for x in u]); j = np.array([x[0][:4] for x in u])
    return f"{name:58s} N {len(v):5d} PF {pf(v):.2f} Summe {v.sum():+8,.0f} $ | " + " ".join(f"{y}:{pf(v[j == y]):.2f}" for y in sorted(set(j)))
print("(a) 2026 gleiche Signale: Ausfuehrung Sekunden vs. 1m-Kerzen")
for tf, LB, typen in ((1, 60, "beide"), (1, 30, "Breaker"), (1, 120, "beide"), (3, 60, "beide")):
    print(z(f"Macro tf{tf} LB{LB} {typen} 1:2  SEKUNDEN", macro(S26, S26, T26, tf, LB, typen, 2.0)))
    print(z(f"Macro tf{tf} LB{LB} {typen} 1:2  1m-KERZEN", macro(M26, M26, T26, tf, LB, typen, 2.0)))
print(z("SB tf1 Kante Ziel Liq  SEKUNDEN", sb(S26, S26, T26, 1, "Kante", "Liq", SBW)))
print(z("SB tf1 Kante Ziel Liq  1m-KERZEN", sb(M26, M26, T26, 1, "Kante", "Liq", SBW)))
d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-10-01").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
d["s"] = (ny.dt.hour * 3600 + ny.dt.minute * 60).to_numpy(np.float64); d = d[d.s < hm(1615)]
B = {dt: np.stack([g.s.to_numpy(), g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()]) for dt, g in d.groupby("dt") if len(g) > 600}
TB = sorted(B)
print("\n(b) 5 Jahre 1m-Kerzen 2021-2025 fuer die Tick-Besten")
for LB, typen, zR in ((30, "Breaker", 2.0), (30, "Breaker", 1.0), (30, "beide", 2.0), (120, "Breaker", 2.0)):
    print(z(f"Macro tf1 LB{LB} {typen} 1:{zR:g}", macro(B, B, TB, 1, LB, typen, zR)))
print(z("Macro tf3 LB120 IFVG Stop-zone -> (siehe Tick) nicht auf Kerzen sinnvoll (Stop 17 Pkt)", []) if False else "")
for eart in ("Kante", "Mitte"):
    print(z(f"SilverBullet 10-11/14-15 tf1 {eart} Ziel Liq", sb(B, B, TB, 1, eart, "Liq", SBW[1:])))
