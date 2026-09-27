# Runde 200: Instagram-Setups auf echten MNQ-Ticks 2026 (Sekunden-Ausfuehrung), mechanisch nachgebaut.
#  (1) "One Setup for life" (Kollege): ICT-Macro-Fenster, Liquidity Sweep eines bestaetigten Swing-Hochs/-Tiefs im Fenster,
#      danach 1. Einstieg IFVG (Schluss unter das Tief der letzten bullischen FVG des Anstiegs) bzw. 2. Einstieg Breaker
#      (Schluss unter das Tief vor dem Sweep-Anstieg), Einstieg Eroeffnung naechste Kerze, Stop ueber Sweep-Hoch (oder ueber Inversionszone), Ziel 1:2.
#  (2) Silver Bullet (Reel): Fenster 03-04, 10-11, 14-15 NY. Sweep des Hochs/Tiefs der 60 Min vor dem Fenster (ab 30 Min vorher),
#      MSS (Schluss hinter letztes Swing-Gegenstueck), erste FVG danach im Fenster, Limit an FVG-Kante oder -Mitte, Stop hinter Sweep-Extrem.
#  Ausfuehrung: Markt = erste Sekunde nach Kerzenschluss +1 Tick; Limit nur wenn 1 Tick durchgehandelt; Stop zuerst (auch in der Einstiegssekunde),
#  Stop-Fuellung -1 Tick (Luecke -> Eroeffnung); Ziel nur wenn 1 Tick durchgehandelt; Zeitausstieg 16:14 (03-04-Fenster: 09:25). Kosten 2,48 $/Kontrakt.
import numpy as np, pandas as pd, itertools, os, sys
T = 0.25; PV = 2.0; FEE = 2.48; BIG = 10 ** 9
ROLL = {"2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-06-15", "2026-06-16", "2026-09-14", "2026-09-15", "2026-09-16"}
hm = lambda x: (x // 100) * 3600 + (x % 100) * 60
MACROS = [(750, 810), (850, 910), (950, 1010), (1050, 1110), (1150, 1210), (1320, 1340), (1450, 1510), (1515, 1545), (1550, 1610)]
SBW = [(300, 400), (1000, 1100), (1400, 1500)]

def kerzen(S, tf):
    s = S[0]; b = (s // (tf * 60)).astype(np.int64); idx = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    return (b[idx] * tf * 60, S[1][idx], np.maximum.reduceat(S[2], idx), np.minimum.reduceat(S[3], idx), S[4][np.r_[idx[1:] - 1, len(s) - 1]])

def ausf(S, t0, dr, stop, zR=2.0, ziel=None, limit=None, t_cancel=None, t_end=hm(1614)):
    s, o, h, l, c = S[0], S[1], S[2], S[3], S[4]
    i0 = np.searchsorted(s, t0)
    if i0 >= len(s) or s[i0] >= t_end: return None
    iend = np.searchsorted(s, t_end)
    if limit is None:
        e = o[i0] + dr * T; k0 = i0
    else:
        e = limit; ic = min(np.searchsorted(s, t_cancel), iend)
        if ic <= i0: return None
        R = abs(e - stop); tg = ziel if ziel is not None else e + dr * zR * R
        f = np.flatnonzero(l[i0:ic] <= e - T if dr > 0 else h[i0:ic] >= e + T)
        w = np.flatnonzero(h[i0:ic] >= tg if dr > 0 else l[i0:ic] <= tg)     # Ziel vor Fuellung erreicht -> Auftrag streichen
        if not len(f) or (len(w) and w[0] < f[0]): return None
        k0 = i0 + f[0]
    if dr * (e - stop) <= 0: return None
    R = abs(e - stop); tg = ziel if ziel is not None else e + dr * zR * R
    if dr * (tg - e) <= 0: return None
    hs, ls = h[k0:iend], l[k0:iend]
    sh = np.flatnonzero(ls <= stop if dr > 0 else hs >= stop)
    th = np.flatnonzero(hs >= tg + T if dr > 0 else ls <= tg - T); th = th[th > 0]
    ks = sh[0] if len(sh) else BIG; kt = th[0] if len(th) else BIG
    if ks < BIG and ks <= kt: k = k0 + ks; x = (min(o[k], stop) - T) if dr > 0 else (max(o[k], stop) + T); g = "S"
    elif kt < BIG: x = tg; g = "Z"
    else: x = (o[iend] if iend < len(s) else c[-1]) - dr * T; g = "Zeit"
    return (x - e) * dr * PV - FEE, R, g

def swings_hoch(h):
    n = len(h); j = np.arange(2, n - 2)
    ok = (h[j] > h[j - 1]) & (h[j] > h[j - 2]) & (h[j] >= h[j + 1]) & (h[j] >= h[j + 2])
    return j[ok]

def macro_baer(st, o, h, l, c, ws, we, tf, grace, LB):
    # bearische Variante (Sweep ueber ein Hoch); bullisch ueber gespiegelte Preise
    out = []; sw = swings_hoch(h)
    for k in np.flatnonzero((st >= ws) & (st < we)):
        cj = sw[(sw + 2 < k) & (st[sw] >= st[k] - LB * 60)]
        if not len(cj): continue
        js = cj[np.argmax(h[cj])]; lev = h[js]
        if not (h[k] > lev and (k - js < 2 or h[js + 1:k].max() <= lev)): continue
        if k - js < 2: return out
        ib = js + 1 + np.argmin(l[js + 1:k]); brk = l[ib]
        fv = [m for m in range(ib + 2, k + 1) if l[m] > h[m - 2]]
        zb, zt = (h[fv[-1] - 2], l[fv[-1]]) if fv else (None, None)
        hi = h[k]; ifvg = zb is not None; bre = True
        for n in range(k + 1, len(st)):
            if st[n] + tf * 60 > we + grace * 60: break
            hi = max(hi, h[n]); t0 = st[n] + tf * 60
            if ifvg and c[n] < zb: out.append(("IFVG", t0, hi + T, zt + T)); ifvg = False
            if bre and c[n] < brk: out.append(("Breaker", t0, hi + T, hi + T)); bre = False
            if not ifvg and not bre: break
        return out
    return out

def sb_baer(st, o, h, l, c, ws, we, tf):
    vor = (st >= ws - 3600) & (st < ws)
    if not vor.any(): return []
    lev = h[vor].max(); n = len(st)
    lo_sw = np.array([j for j in range(2, n - 2) if l[j] < l[j - 1] and l[j] < l[j - 2] and l[j] <= l[j + 1] and l[j] <= l[j + 2]], dtype=int)
    for k in np.flatnonzero((st >= ws - 1800) & (st < we)):
        if h[k] <= lev: continue
        hi = h[k]; cj = lo_sw[lo_sw + 2 <= k]
        mss = l[cj[-1]] if len(cj) else l[max(0, k - 5):k].min()
        n0 = None
        for m in range(k + 1, n):
            if st[m] >= we: break
            hi = max(hi, h[m])
            if c[m] < mss: n0 = m; break
        if n0 is None: return []
        for m in range(max(n0, 2), n):
            if st[m] + tf * 60 > we: return []
            hi = max(hi, h[m])
            if h[m] < l[m - 2]: return [(st[m] + tf * 60, h[m], (h[m] + l[m - 2]) / 2, hi + T, l[vor].min())]
        return []
    return []

def gesp(K):  # Spiegelung: bullisch = bearisch auf negierten Preisen
    st, o, h, l, c = K; return (st, -o, -l, -h, -c)

def auswert(tr, name):
    if not len(tr): return None
    u = np.array([x[1] for x in tr]); dts = np.array([x[0] for x in tr])
    pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
    h1 = u[dts < "2026-06-01"]; h2 = u[dts >= "2026-06-01"]
    return dict(Variante=name, N=len(u), Treffer=f"{(u > 0).mean():.0%}", PF=round(pf(u), 2), Summe=round(u.sum()), Schnitt=round(u.mean(), 1),
                PF_JanMai=round(pf(h1), 2) if len(h1) else np.nan, PF_JunSep=round(pf(h2), 2) if len(h2) else np.nan,
                Risiko_Pkt=round(np.mean([x[2] for x in tr]), 1))

if __name__ == "__main__":
    Z = np.load("nacht/r200_sek.npz"); TAGE = [d for d in sorted(Z.files) if d not in ROLL]
    print(f"{len(TAGE)} Handelstage 2026 (ohne Rollwechsel), {TAGE[0]} .. {TAGE[-1]}\n")
    Sd = {d: Z[d] for d in TAGE}
    rows = []; proFenster = {}
    # ---------------- (1) Macro-Setup des Kollegen
    for tf, grace, LB in itertools.product((1, 3), (0, 10), (30, 60, 120)):
        sig = []
        for d in TAGE:
            S = Sd[d]; K = kerzen(S, tf)
            for (a, b) in MACROS:
                for dr, KK in ((-1, K), (1, gesp(K))):
                    for typ, t0, s_hoch, s_zone in macro_baer(*KK, hm(a), hm(b), tf, grace, LB):
                        sig.append((d, a, dr, typ, t0, -s_hoch if dr > 0 else s_hoch, -s_zone if dr > 0 else s_zone))
        for zR, stopart, typen in itertools.product((1.0, 2.0, 3.0), ("hoch", "zone"), ("IFVG", "Breaker", "beide")):
            if stopart == "zone" and typen != "IFVG": continue
            tr = []
            for d, a, dr, typ, t0, sh, sz in sig:
                if typen != "beide" and typ != typen: continue
                r = ausf(Sd[d], t0, dr, sh if stopart == "hoch" else sz, zR=zR)
                if r: tr.append((d, r[0], r[1], a, typ))
            name = f"Macro tf{tf} Nachlauf{grace} LB{LB} {typen} Stop-{stopart} 1:{zR:g}"
            a_ = auswert(tr, name)
            if a_: rows.append(a_); proFenster[name] = tr
    # ---------------- (2) Silver Bullet
    for tf in (1, 3, 5):
        sig = []; plain = []
        for d in TAGE:
            S = Sd[d]; K = kerzen(S, tf); st, o, h, l, c = K
            for (a, b) in SBW:
                ws, we = hm(a), hm(b)
                for dr, KK in ((-1, K), (1, gesp(K))):
                    for t0, kante, ce, stp, liq in sb_baer(*KK, ws, we, tf):
                        f = -1 if dr > 0 else 1
                        sig.append((d, a, dr, t0, f * kante, f * ce, f * stp, f * liq))
                m = np.flatnonzero((st + tf * 60 >= ws) & (st + tf * 60 <= we) & (np.arange(len(st)) >= 2))
                for i in m:
                    if l[i] > h[i - 2]: plain.append((d, a, 1, st[i] + tf * 60, l[i], l[i - 2] - T)); break
                    if h[i] < l[i - 2]: plain.append((d, a, -1, st[i] + tf * 60, h[i], h[i - 2] + T)); break
        for eart, ziel in itertools.product(("Kante", "Mitte"), ("1", "2", "3", "Liq")):
            tr = []
            for d, a, dr, t0, kante, ce, stp, liq in sig:
                lim = kante if eart == "Kante" else ce
                r = ausf(Sd[d], t0, dr, stp, zR=float(ziel) if ziel != "Liq" else 2.0, ziel=liq if ziel == "Liq" else None,
                         limit=lim, t_cancel=hm([400, 1100, 1500][[300, 1000, 1400].index(a)]), t_end=hm(925) if a == 300 else hm(1614))
                if r: tr.append((d, r[0], r[1], a, "SB"))
            name = f"SilverBullet tf{tf} Limit-{eart} Ziel {ziel if ziel == 'Liq' else '1:' + ziel}"
            a_ = auswert(tr, name)
            if a_: rows.append(a_); proFenster[name] = tr
        for zR in (1.0, 2.0, 3.0):
            tr = []
            for d, a, dr, t0, lim, stp in plain:
                r = ausf(Sd[d], t0, dr, stp, zR=zR, limit=lim, t_cancel=hm([400, 1100, 1500][[300, 1000, 1400].index(a)]), t_end=hm(925) if a == 300 else hm(1614))
                if r: tr.append((d, r[0], r[1], a, "SBplain"))
            name = f"SB-einfach (erste FVG) tf{tf} 1:{zR:g}"
            a_ = auswert(tr, name)
            if a_: rows.append(a_); proFenster[name] = tr
    R = pd.DataFrame(rows); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    R.to_csv("nacht/r200_varianten.csv", index=False)
    print(f"{len(R)} Varianten. Varianten mit PF > 1: {(R.PF > 1).mean():.0%} | beide Haelften > 1: {((R.PF_JanMai > 1) & (R.PF_JunSep > 1)).mean():.0%}\n")
    print("=== Kollege 'One Setup for life', Standard wie im Bild (IFVG + Breaker, Stop ueber Sweep-Hoch, 1:2):")
    print(R[R.Variante.str.contains(r"Macro .* beide Stop-hoch 1:2$")].to_string(index=False))
    print("\n=== Silver Bullet (Reel), Ziel 1:2:")
    print(R[R.Variante.str.contains("SilverBullet") & R.Variante.str.endswith("1:2")].to_string(index=False))
    print("\n=== Beste 15 aller Varianten nach PF (min. 40 Trades):")
    print(R[R.N >= 40].sort_values("PF", ascending=False).head(15).to_string(index=False))
    print("\n=== Schlechteste 5:")
    print(R[R.N >= 40].sort_values("PF").head(5).to_string(index=False))
    # pro Fenster fuer die Standardvariante des Kollegen
    for name in ["Macro tf1 Nachlauf0 LB60 beide Stop-hoch 1:2", "Macro tf3 Nachlauf0 LB60 beide Stop-hoch 1:2", "SilverBullet tf1 Limit-Kante Ziel 1:2"]:
        tr = proFenster.get(name, [])
        if not tr: continue
        df = pd.DataFrame(tr, columns=["dt", "usd", "R", "fenster", "typ"])
        g = df.groupby(["fenster", "typ"]).usd.agg(N="count", Summe="sum", PF=lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)).round(2)
        print(f"\n--- {name} je Fenster/Einstieg:\n{g.to_string()}")
    import pickle; pickle.dump(proFenster, open("nacht/r200_trades.pkl", "wb"))
