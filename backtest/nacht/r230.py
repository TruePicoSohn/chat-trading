# Runde 230: SCALPING auf Sekunden (echte MNQ-Ticks 2026, RTH 09:31-15:55), Haltedauer Sekunden.
# Signale (Entscheidung am Ende von Sekunde t, Einstieg Eroeffnung t+1 +1 Tick): MOM Schub N s >= X Pkt | OFI Kaeufer-/Verkaeufer-Ungleichgewicht N s |
#   BRK Ausbruch aus Hoch/Tief der letzten N s | K1M 1m-Kerze mit grossem Koerper (beim Minutenschluss) | RND runde Zahl (50/100) erstmals erreicht |
#   VWAP Abstand zum Sitzungs-VWAP >= d Pkt.  Richtung mit / gegen / Muenzwurf.
# Ausstieg: nach H Sekunden (5/10/30/60) oder Ziel/Stop in Ticks (max 120 s). Keine Ueberlappung. Kosten 2,48 $ + 1 Tick je Seite.
# Lernen Jan-Mai 2026 | Test Jun-Sep 2026. Ausgabe auch "brutto" (Punkte je Trade vor Kosten und Schlupf).
import numpy as np, pandas as pd, numba, itertools
Z = np.load("nacht/r230_sek.npz"); TAGE = sorted(Z.files)
@numba.njit
def sim(o, h, l, c, sig, H, tp, sl, rng_seed, modus):
    np.random.seed(rng_seed); n = len(c); t = 60; res = []
    while t < n - 130:
        dr = sig[t]
        if dr == 0 or t < 60 or t > n - 300: t += 1; continue
        if modus == 1: dr = -dr
        elif modus == 2: dr = 1 if np.random.random() < 0.5 else -1
        e_mid = o[t + 1]; e = e_mid + dr * 0.25
        if tp == 0:
            x_mid = c[t + H]; x = x_mid - dr * 0.25; ende = t + H
        else:
            x = 0.0; x_mid = 0.0; ende = t + 120
            for j in range(t + 1, t + 121):
                if (dr == 1 and l[j] <= e - sl * 0.25) or (dr == -1 and h[j] >= e + sl * 0.25):
                    x_mid = e - dr * sl * 0.25; x = x_mid - dr * 0.25; ende = j; break
                if (dr == 1 and h[j] >= e + (tp + 1) * 0.25) or (dr == -1 and l[j] <= e - (tp + 1) * 0.25):
                    x_mid = e + dr * tp * 0.25; x = x_mid; ende = j; break
            if ende == t + 120: x_mid = c[ende]; x = x_mid - dr * 0.25
        res.append(((x_mid - e_mid) * dr, (x - e) * dr * 2.0 - 2.48))
        t = ende + 1
    return res
def signale(D):
    o, h, l, c, vb, vs = D; n = len(c); S = {}
    for N, X in ((5, 3), (5, 5), (5, 8), (10, 5), (10, 8), (10, 12), (30, 8), (30, 12), (30, 20)):
        r = np.r_[np.zeros(N), c[N:] - c[:-N]]; S[f"MOM {N}s >= {X} Pkt"] = np.where(np.abs(r) >= X, np.sign(r), 0).astype(np.int64)
    dl = vb - vs; tot = vb + vs
    for N, k in ((5, 0.5), (10, 0.5), (10, 0.7), (30, 0.4), (30, 0.6), (60, 0.4)):
        cd = np.cumsum(dl); ct = np.cumsum(tot); dN = cd - np.r_[np.zeros(N), cd[:-N]]; tN = ct - np.r_[np.zeros(N), ct[:-N]]
        med = np.median(tN[tN > 0]) if (tN > 0).any() else 1
        S[f"OFI {N}s Ungleichgewicht >= {k}"] = np.where((tN >= med) & (np.abs(dN) >= k * tN), np.sign(dN), 0).astype(np.int64)
    for N in (30, 60, 120, 300):
        hi = pd.Series(h).rolling(N).max().shift(1).to_numpy(); lo = pd.Series(l).rolling(N).min().shift(1).to_numpy()
        S[f"BRK {N}s Hoch/Tief"] = np.where(c > hi, 1, np.where(c < lo, -1, 0)).astype(np.int64)
    sec = np.arange(n); mc = ((sec + 1) % 60 == 0)
    mo = pd.Series(o).groupby(sec // 60).transform("first").to_numpy()
    for X in (5, 10, 15):
        b = c - mo; S[f"K1M Koerper >= {X} Pkt"] = np.where(mc & (np.abs(b) >= X), np.sign(b), 0).astype(np.int64)
    for R in (50, 100):
        lvl = np.floor(c / R); prev = np.r_[lvl[0], lvl[:-1]]; x = np.where(lvl > prev, 1, np.where(lvl < prev, -1, 0))
        S[f"RND {R}er erreicht"] = x.astype(np.int64)
    tp_ = (h + l + c) / 3; vw = np.cumsum(tp_ * tot) / np.maximum(np.cumsum(tot), 1)
    for dd in (20, 40, 60):
        dev = c - vw; S[f"VWAP Abstand >= {dd} Pkt"] = np.where(np.abs(dev) >= dd, np.sign(dev), 0).astype(np.int64)
    return S
EX = [("H", 5, 0, 0), ("H", 10, 0, 0), ("H", 30, 0, 0), ("H", 60, 0, 0), ("B", 0, 4, 4), ("B", 0, 8, 8), ("B", 0, 4, 8), ("B", 0, 8, 4), ("B", 0, 16, 16)]
agg = {}
for di, dt in enumerate(TAGE):
    D = Z[dt]; S = signale(D); p_ = 0 if dt < "2026-06-01" else 1
    for sn, sig in S.items():
        for (art, H, tp, sl), (mi, rn) in itertools.product(EX, enumerate(("mit", "gegen", "zufall"))):
            en = f"{H}s" if art == "H" else f"Ziel {tp}/Stop {sl} Ticks"
            r = sim(D[0], D[1], D[2], D[3], sig, H if art == "H" else 0, tp, sl, di * 7 + mi, mi)
            if r:
                a = np.array(r); key = (sn, en, rn, p_)
                v = agg.get(key, np.zeros(5)); v += np.array([len(a), a[:, 0].sum(), a[:, 1].sum(), a[:, 1][a[:, 1] > 0].sum(), -a[:, 1][a[:, 1] < 0].sum()]); agg[key] = v
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []
for (sn, en, rn) in {k[:3] for k in agg}:
    r = dict(Signal=sn, Ausstieg=en, Richtung=rn)
    for p_, nm in ((0, "Jan-Mai"), (1, "Jun-Sep")):
        v = agg.get((sn, en, rn, p_), np.array([1e-9, 0, 0, 0, 1e-9]))
        r[f"N {nm}"] = int(v[0]); r[f"Brutto Pkt/Trade {nm}"] = round(v[1] / v[0], 3); r[f"Netto $/Trade {nm}"] = round(v[2] / v[0], 2); r[f"PF {nm}"] = round(v[3] / max(v[4], 1e-9), 2); r[f"$ {nm}"] = round(v[2])
    rows.append(r)
R = pd.DataFrame(rows).sort_values("Netto $/Trade Jan-Mai", ascending=False); R.to_csv("nacht/r230_scalping.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 100)
for rn in ("mit", "gegen", "zufall"):
    X = R[R.Richtung == rn]
    print(f"{rn:6s}: {len(X)} Varianten | Netto > 0 in beiden Haelften: {((X['Netto $/Trade Jan-Mai'] > 0) & (X['Netto $/Trade Jun-Sep'] > 0)).sum()} | "
          f"Brutto > 1 Pkt (deckt Kosten) in beiden: {((X['Brutto Pkt/Trade Jan-Mai'] > 1) & (X['Brutto Pkt/Trade Jun-Sep'] > 1)).sum()} | Median Brutto {X['Brutto Pkt/Trade Jan-Mai'].median():.2f} Pkt")
print("\nBeste 20 nach Netto je Trade (Jan-Mai), dazu Jun-Sep:"); print(R[R.Richtung != "zufall"].head(20).to_string(index=False))
print("\nBeste 5 Muenzwurf:"); print(R[R.Richtung == "zufall"].head(5).to_string(index=False))
