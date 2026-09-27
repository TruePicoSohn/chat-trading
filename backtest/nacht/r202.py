# Runde 202: "4H PO3" aus YouTube-Video (Lucid-Payouts, "kein Verlusttag in 3 Monaten"), mechanisch:
#  1) Neue 4H-Kerze 10:00 NY (Variante 14:00). Richtung (Bias) = Farbe der vorherigen 4H-Kerze (06:00-10:00) | Varianten: beide Richtungen, gegen Bias.
#  2) Naechste ungefuellte 15m-FVG in Bias-Richtung unter (Long) dem Kurs um 10:00 (gebildet vor 10:00, seit 00:00); keine 15m -> 5m (Variante).
#  3) Manipulation: 1m-Tief tippt in die FVG (= neues Tief der 4H-Kerze). Variante: Abbruch, wenn 1m-Schluss unter FVG-Unterkante.
#  4) Orderflow-Bestaetigung: nach dem Tipp neue bullische 1m-FVG; Kurs tippt hinein und schliesst wieder ueber ihre Oberkante (respektiert,
#     kein Schluss unter Unterkante) -> Einstieg Eroeffnung naechste Minute.
#  5) Stop = Tief der 4H-Kerze -1 Tick; Ziel 0,5R / 1R / 2R / Akkumulations-Hoch (Hoch der 4H-Kerze bis zum Einstieg). Einstiege bis 12:00, raus 14:00.
#  Short = gespiegelt. Ausfuehrung wie r200 (Sekunden bei Ticks; 1m-Kerzen bei 5 Jahren, Stop zuerst).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, itertools, markt
from r200 import kerzen, ausf, hm, T, ROLL
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
sp = lambda S: np.stack([S[0], -S[1], -S[3], -S[2], -S[4]])

def setup_long(S, k0, einBis, fallback5, abbruch):
    st1, o1, h1, l1, c1 = kerzen(S, 1)
    i10 = np.searchsorted(st1, k0)
    if i10 >= len(st1) or i10 < 5 or st1[i10] != k0: return None
    p10 = o1[i10]
    zone = None
    for tf in ((15, 5) if fallback5 else (15,)):
        st, o, h, l, c = kerzen(S, tf); best = None
        for m in range(2, len(st)):
            if st[m] + tf * 60 > k0: break
            if l[m] > h[m - 2] and l[m] < p10:
                nach = (st1 >= st[m] + tf * 60) & (st1 < k0)
                if nach.any() and l1[nach].min() <= l[m]: continue          # schon angetippt -> gefuellt
                if best is None or l[m] > best[1]: best = (h[m - 2], l[m])
        if best: zone = best; break
    if zone is None: return None
    zb, zt = zone; lo4 = hi4 = None; tap = None; fvgs = []
    for n in range(i10, len(st1)):
        if st1[n] + 60 > einBis: return None
        lo4 = l1[n] if lo4 is None else min(lo4, l1[n]); hi4 = h1[n] if hi4 is None else max(hi4, h1[n])
        if tap is None:
            if l1[n] <= zt: tap = n
            continue
        if abbruch and c1[n] < zb: return None
        if n - 2 >= tap and l1[n] > h1[n - 2]: fvgs.append([h1[n - 2], l1[n], False, n]); continue
        for f in list(fvgs):
            if c1[n] < f[0]: fvgs.remove(f); continue
            if l1[n] <= f[1]: f[2] = True
            if f[2] and c1[n] > f[1] and n > f[3]:
                return st1[n] + 60, lo4 - T, hi4
    return None

def lauf(Sd, tage, kerze=1000, bias="vorher", zart="1", fb=True, ab=False, einBis=1200, raus=1400):
    u = []
    k0 = hm(kerze); kv = k0 - 4 * 3600
    for dt in tage:
        S = Sd[dt]
        w = (S[0] >= kv) & (S[0] < k0)
        if w.sum() < 50: continue
        farbe = np.sign(S[4][w][-1] - S[1][w][0])
        richt = {"vorher": [farbe], "gegen": [-farbe], "beide": [1, -1]}[bias]
        for dr in richt:
            if dr == 0: continue
            SS = S if dr > 0 else sp(S)
            r = setup_long(SS, k0, hm(einBis), fb, ab)
            if r is None: continue
            t0, stop, akk = r
            res = ausf(SS, t0, 1, stop, zR=float(zart) if zart != "Akk" else 1.0, ziel=akk if zart == "Akk" else None, t_end=hm(raus))
            if res: u.append((dt, res[0], res[2]))
    return u

def txt(u, jahre=True):
    if not u: return "keine Trades"
    v = np.array([x[1] for x in u]); j = np.array([x[0][:4] for x in u])
    s = f"N {len(v):4d} Treffer {(v > 0).mean():4.0%} PF {pf(v):.2f} Summe {v.sum():+8,.0f} $ Schnitt {v.mean():+6.1f}"
    return s + (" | " + " ".join(f"{y}:{pf(v[j == y]):.2f}" for y in sorted(set(j))) if jahre else "")

if __name__ == "__main__":
    Z = np.load("nacht/r200_sek.npz"); T26 = [d for d in sorted(Z.files) if d not in ROLL]; S26 = {d: Z[d] for d in T26}
    d = markt.lade("MNQ"); d = d[(d.t >= pd.Timestamp("2021-10-01").timestamp()) & (d.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
    d["s"] = (ny.dt.hour * 3600 + ny.dt.minute * 60).to_numpy(np.float64); d = d[d.s < hm(1615)]
    B = {dt: np.stack([g.s.to_numpy(), g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy()]) for dt, g in d.groupby("dt") if len(g) > 600}
    TB = sorted(B)
    print(f"Ticks 2026: {len(T26)} Tage | Kerzen: {len(TB)} Tage {TB[0]}..{TB[-1]}\n")
    print("=== Standard wie im Video (10:00-Kerze, Bias = vorherige 4H-Kerze, 15m->5m-FVG, Stop 4H-Tief, raus 14:00):")
    for z in ("0.5", "1", "2", "Akk"):
        print(f"Ziel {z:>3s}{'R' if z != 'Akk' else '  '} | Ticks 2026 {txt(lauf(S26, T26, zart=z), False)}")
        print(f"         | 5J Kerzen  {txt(lauf(B, TB, zart=z))}")
    print("\n=== Varianten (Ziel 1R):")
    for name, kw in [("Bias beide Richtungen", dict(bias="beide")), ("Bias GEGEN (Kontrolle)", dict(bias="gegen")),
                     ("nur 15m-FVG (kein 5m)", dict(fb=False)), ("Abbruch bei Schluss unter FVG", dict(ab=True)),
                     ("Einstieg bis 11:00", dict(einBis=1100)), ("Einstieg bis 13:30", dict(einBis=1330)), ("raus 16:00", dict(raus=1600)),
                     ("14:00-Kerze (Einstieg bis 15:30, raus 16:00)", dict(kerze=1400, einBis=1530, raus=1600))]:
        print(f"{name:45s} | Ticks 2026 {txt(lauf(S26, T26, zart='1', **kw), False)}")
        print(f"{'':45s} | 5J Kerzen  {txt(lauf(B, TB, zart='1', **kw))}")
    # Gewinntage-Logik aus dem Video: 0,5R fuer "150-$-Tage"
    print("\n=== Gewinntag-Quote vs. Erwartungswert (5J Kerzen, je Kontrakt):")
    for z in ("0.5", "1", "2"):
        u = lauf(B, TB, zart=z); v = np.array([x[1] for x in u])
        print(f"Ziel {z}R: Gewinn-Trades {(v > 0).mean():.0%} | Ø Gewinn {v[v > 0].mean():+.0f} $ | Ø Verlust {v[v < 0].mean():+.0f} $ | Ø je Trade {v.mean():+.1f} $")
