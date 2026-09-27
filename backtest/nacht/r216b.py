# Runde 216b (150K-Konto): Kombi mit NACHKAUF IM GEWINN (r215) auf EINEM Lucid-Konto: P (ORB Pro) und L (London-ORB) je Basis q0 + Nachkauf qa ab +X Pkt
# (gemeinsamer urspruenglicher Stop), C (ORB 10:00, 2R) wie bisher. Netting: Gegen-Signal ausgelassen, gleiche Richtung aufstocken.
# Tages-Tief = echter schlechtester Zwischenstand je Trade (fuer Lucid-Trailing). Auswahl nur 2021-25, Test 2026.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, bib, itertools
T, PV, FEE = 0.25, 2.0, 2.48
d = markt.lade("MNQ").reset_index(drop=True); tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
d = d[(d.dt >= "2021-10-22") & (d.mi < 1000)]
G = {k: (g.mi.to_numpy(), g.o.to_numpy(), g.h.to_numpy(), g.l.to_numpy(), g.c.to_numpy(), g.tt.to_numpy()) for k, g in d.groupby("dt")}
TAGE = sorted(k for k, v in G.items() if ((v[0] >= 570) & (v[0] < 960)).sum() > 300)
def sig_orb(box, tf, win, tmin):
    out = {}
    for dt in TAGE:
        mi, o, h, l, c, tr = G[dt]; bx = (mi >= box[0]) & (mi < box[1])
        if bx.sum() < 0.8 * (box[1] - box[0]): continue
        bH, bL = h[bx].max(), l[bx].min()
        for k in np.flatnonzero((mi >= box[1]) & (mi < min(box[1] + win, 959))):
            if ((mi[k] - box[1] + 1) % tf) != 0: continue
            dr = 1 if c[k] > bH else -1 if c[k] < bL else 0
            if dr == 0: continue
            if abs(tr[k]) >= tmin and k + 1 < len(mi) and mi[k + 1] < 960: out[dt] = (k + 1, dr, bH, bL, c[k])
            break
    return out
def pfad(dt, i, dr, stop_abst, q0, qa, X, ziel_R=0.0, ende=960):
    """liefert (usd, schlechtester Zwischenstand usd, Ausstiegsminute)"""
    mi, o, h, l, c, _ = G[dt]; e0 = o[i] + dr * T; sl = e0 - dr * stop_abst; tp = e0 + dr * ziel_R * stop_abst
    pos = [(e0, q0)]; nach = False; kosten = q0 * FEE; worst = 0.0
    wert = lambda px: sum((px - e) * dr * q for e, q in pos) * PV - kosten
    for j in range(i, len(mi)):
        if mi[j] >= ende: x = o[j] - dr * T; return wert(x), min(worst, wert(x)), mi[j]
        adv = l[j] if dr == 1 else h[j]
        if (dr == 1 and l[j] <= sl) or (dr == -1 and h[j] >= sl):
            x = (min(o[j], sl) if dr == 1 else max(o[j], sl)) - dr * T; return wert(x), min(worst, wert(x)), mi[j]
        worst = min(worst, wert(adv))
        if ziel_R > 0 and j > i and ((dr == 1 and h[j] >= tp + T) or (dr == -1 and l[j] <= tp - T)): return wert(tp), worst, mi[j]
        if not nach and qa > 0 and ((h[j] - e0) if dr == 1 else (e0 - l[j])) >= X and j + 1 < len(mi) and mi[j + 1] < ende:
            pos.append((o[j + 1] + dr * T, qa)); nach = True; kosten += qa * FEE
    x = c[-1] - dr * T; return wert(x), min(worst, wert(x)), mi[-1]
SP = sig_orb((555, 570), 5, 400, 0); SL = sig_orb((180, 195), 5, 60, 3); SC = sig_orb((600, 630), 1, 120, 3)
def trades(s, sig, q0, qa, X, art):
    out = []
    for dt, (i, dr, bH, bL, cl) in sig.items():
        mi = G[dt][0]
        if art == "C":
            dist = (cl - bL if dr == 1 else bH - cl) + 2 * T
            if not (4 <= dist <= 150) or mi[i - 1] >= 945: continue
            u, w, ax = pfad(dt, i, dr, dist, q0, 0, 0, ziel_R=2.0, ende=970)
        else: u, w, ax = pfad(dt, i, dr, 30.0, q0, qa, X)
        out.append((s, dt, int(mi[i]), int(ax), dr, u, -w))
    return out
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
def konto(TR):
    p = dict.fromkeys(TAGE, 0.0); tief = dict.fromkeys(TAGE, 0.0)
    for dt, g in TR.groupby("dt"):
        offen = []
        for r in g.itertuples():
            offen = [o_ for o_ in offen if o_[1] > r.ein]
            if any(o_[0] != r.dr for o_ in offen): continue
            offen.append((r.dr, r.aus)); p[dt] += r.usd; tief[dt] -= r.mae
    return np.array([p[t] for t in TAGE]), np.array([tief[t] for t in TAGE])
def lucid(p, tief, idx, ziel=3000, dd=2000, gtag=150, cap=2000):
    out = []
    for s in idx:
        bal = peak = 0.0; n = s; ok = None
        while n < len(p):
            if bal + tief[n] <= peak - dd: ok = False; break
            bal += p[n]; peak = max(peak, bal); n += 1
            if bal >= ziel: ok = True; break
        if not ok: out.append((0, n - s, 0.0, 1)); continue
        tp_ = n - s; bal = peak = 0.0; gt = 0; aus = 0.0; na = 0; pl = 0
        for m in range(n, min(n + 250, len(p))):
            if bal + tief[m] <= min(peak - dd, 100.0): pl = 1; break
            bal += p[m]; peak = max(peak, bal); gt += p[m] >= gtag
            if gt >= 5 and bal > 0:
                b_ = min(0.5 * bal, cap); aus += 0.9 * b_; bal -= b_; gt = 0; na += 1
                if na >= 5: break
        out.append((1, tp_, aus, pl))
    X_ = np.array(out, float); e = X_[:, 0] == 1
    return X_[:, 0].mean(), (np.median(X_[e, 1]) if e.any() else np.nan), X_[:, 2].mean(), (X_[e, 3].mean() if e.any() else np.nan)
TA = np.array(TAGE); lern = TA < "2026-01-01"; test = ~lern
starts = [i for i in range(len(TAGE)) if (i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]) and TAGE[i] <= "2024-12-31"]
cache = {}
def T_(s, sig, q0, qa, X, art):
    k = (s, q0, qa, X)
    if k not in cache: cache[k] = trades(s, sig, q0, qa, X, art)
    return cache[k]
rows = []
for (pq0, pqa, pX), cq, (lq0, lqa, lX) in itertools.product(
        [(2, 0, 0), (3, 0, 0), (4, 0, 0), (5, 0, 0), (1, 2, 45), (2, 2, 45), (2, 3, 45), (2, 4, 45), (3, 3, 45)], (0, 1, 2, 3),
        [(0, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 0), (1, 2, 45), (2, 2, 45), (2, 3, 45)]):
    TR = T_("P", SP, pq0, pqa, pX, "P") + (T_("C", SC, cq, 0, 0, "C") if cq else []) + (T_("L", SL, lq0, lqa, lX, "L") if lq0 else [])
    TR = pd.DataFrame(TR, columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"])
    p, t = konto(TR); a = lucid(p, t, starts, 9000, 4500, 250, 3000); eq = np.cumsum(p[lern])
    rows.append(dict(P=f"{pq0}" + (f"+{pqa}@{pX}" if pqa else ""), C=cq, L=(f"{lq0}" + (f"+{lqa}@{lX}" if lqa else "")) if lq0 else "0",
                     PF_21_25=round(pf(p[lern][p[lern] != 0]), 2), Summe_21_25=round(p[lern].sum()), MaxDD_21_25=round((eq - np.maximum.accumulate(eq)).min()),
                     Eval=round(a[0], 2), Tage=a[1], Ausz_je_Versuch=round(a[2]), Funded_geplatzt=round(a[3], 2),
                     PF_2026=round(pf(p[test][p[test] != 0]), 2), Summe_2026=round(p[test].sum())))
R = pd.DataFrame(rows).sort_values("Ausz_je_Versuch", ascending=False); R.to_csv("nacht/r216b_kombis_150K.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
print(f"{len(R)} Kombinationen (Lucid 150K: Ziel 9.000, DD 4.500, Gewinntag 250, max 3.000), Rang nach 2021-25 Auszahlung je Eval-Versuch:"); print(R.head(15).to_string(index=False))
print("\nReferenzen:"); print(R[((R.P == "2") & (R.C == 1) & (R.L == "2")) | ((R.P == "4") & (R.C == 0) & (R.L == "0"))].to_string(index=False))
R["Gewinn/DD"] = (R.Summe_21_25 / -R.MaxDD_21_25).round(1)
print("\nBeste nach Gewinn/Rueckgang 2021-25:"); print(R.sort_values("Gewinn/DD", ascending=False).head(8).to_string(index=False))
