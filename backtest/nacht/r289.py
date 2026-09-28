# Runde 289: Support/Resistance als ZIEL fuer den P-Baustein (ORB Pro 09:15-09:30, 2 Kt., Stop 30 Pkt, sonst kein Ziel bis 16:00).
# Ausloeser: Nutzer-Chart 28.09.2026 (Short lief +320 Pkt ins Plus, kam zurueck zum Stop). Frage: am naechsten S/R-Level Gewinn mitnehmen?
# Levels (nur Wissen vor dem Einstieg): Vortag RTH Hoch/Tief/Schluss, Uebernacht (18:00-09:30) Hoch/Tief, 60m-Swings (Pivot 5/5, letzte 10 Tage), runde 100er.
# Varianten: kein Ziel (Basis) | ganz raus am 1. Level (Mindestabstand 10/30/60 Pkt) | halb raus am Level, Rest laeuft | ganz raus am 2. Level.
# Konservativ: Ziel nur bei Durchhandeln (1 Tick), Stop vor Ziel in derselben Minute. Kosten 2,48 $ je Kontrakt-Runde + 1 Tick bei Stop/Schluss. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
TICK, PV = 0.25, 2.0
d = markt.lade("MNQ").reset_index(drop=True); ts = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
NM = (ts.dt.hour * 60 + ts.dt.minute).to_numpy(); TAG = d.tag.to_numpy(); O, H, L, C = (d[x].to_numpy() for x in "ohlc"); N = len(d)
tage = pd.unique(TAG); start = {t: i for t, i in zip(*np.unique(TAG, return_index=True))}
# 60m-Kerzen fuer Swings
h60 = d.assign(k=d.t // 3600).groupby("k").agg(h=("h", "max"), l=("l", "min"), last=("t", "last")); ph, pl, pe = h60.h.to_numpy(), h60.l.to_numpy(), h60["last"].to_numpy()
sw = []
for j in range(5, len(h60) - 5):
    if ph[j] == ph[j - 5:j + 6].max(): sw.append((pe[j + 5] + 60, ph[j]))
    if pl[j] == pl[j - 5:j + 6].min(): sw.append((pe[j + 5] + 60, pl[j]))
sw = pd.DataFrame(sw, columns=["bekannt", "p"]).sort_values("bekannt"); SWT, SWP = sw.bekannt.to_numpy(), sw.p.to_numpy()
T = d.t.to_numpy(); rows = []; vorher = None
for t in tages if False else tages if False else tage:
    i0 = start[t]; idx = np.arange(i0, start.get(t + 1, N)) if (t + 1) in start else np.flatnonzero(TAG == t)
    nm = NM[idx]; rth = idx[(nm >= 570) & (nm < 960)]
    if len(rth) < 300: vorher = None; continue
    box = idx[(nm >= 555) & (nm < 570)]; over = idx[(nm >= 1080) | (nm < 570)]
    if len(box) < 10 or vorher is None: vorher = (H[rth].max(), L[rth].min(), C[rth[-1]]); continue
    bh, bl = H[box].max(), L[box].min(); e = -1
    for i in rth:
        if NM[i] % 5 == 4 and 574 <= NM[i] < 955:
            if C[i] > bh: e, dd = i + 1, 1; break
            if C[i] < bl: e, dd = i + 1, -1; break
    lv = [vorher[0], vorher[1], vorher[2], H[over].max(), L[over].min()]
    if e > 0:
        k0 = np.searchsorted(SWT, T[e], side="right"); lv += list(SWP[max(0, k0 - 60):k0])
        px = O[e] + dd * TICK; lv += [np.floor(px / 100) * 100 + 100 * q for q in range(-6, 7)]
        rows.append((str(ts.iloc[e])[:10], e, dd, px, np.array(lv)))
    vorher = (H[rth].max(), L[rth].min(), C[rth[-1]])
def lauf(art, mind):
    out = []
    for dt, e, dd, px, lv in rows:
        st = px - dd * 30; ziele = np.sort((lv - px) * dd); ziele = ziele[ziele >= mind]
        z1 = px + dd * ziele[0] if len(ziele) and art != "keins" else np.nan
        if art == "2. Level": z1 = px + dd * ziele[1] if len(ziele) > 1 else np.nan
        q_rest = 2; gew = 0.0; k = e; t0 = TAG[e]; halb = False
        while True:
            if (dd == 1 and L[k] <= st) or (dd == -1 and H[k] >= st): gew += q_rest * (dd * ((st if k == e else (min(O[k], st) if dd == 1 else max(O[k], st))) - dd * TICK - px)); break
            if z1 == z1 and k > e and not halb and ((dd == 1 and H[k] >= z1 + TICK) or (dd == -1 and L[k] <= z1 - TICK)):
                if art == "halb": gew += 1 * dd * (z1 - px); q_rest = 1; halb = True
                else: gew += 2 * dd * (z1 - px); q_rest = 0; break
            if k + 1 >= N or TAG[k + 1] != t0 or NM[k + 1] >= 960: gew += q_rest * (dd * (C[k] - dd * TICK - px)); break
            k += 1
        out.append((dt, gew * PV - 2 * 2.48))
    return pd.DataFrame(out, columns=["dt", "usd"])
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print(f"{len(rows)} P-Trades\nVariante | PF 21-23 | PF 24-25 | PF 2026 | Summe 5 J. | Treffer | max. Rueckgang")
for art, mind in (("keins", 0), ("1. Level", 10), ("1. Level", 30), ("1. Level", 60), ("halb", 10), ("halb", 30), ("halb", 60), ("2. Level", 10), ("2. Level", 30)):
    X = lauf(art, mind); v = X.usd; eq = v.cumsum()
    s = [pf(v[(X.dt < "2024")].to_numpy()), pf(v[(X.dt >= "2024") & (X.dt < "2026")].to_numpy()), pf(v[X.dt >= "2026"].to_numpy())]
    print(f"  {art:9s} ab {mind:2d} Pkt | {s[0]:.2f} | {s[1]:.2f} | {s[2]:.2f} | {v.sum():+9,.0f} $ | {(v > 0).mean():.0%} | {(eq - eq.cummax()).min():8,.0f} $")
