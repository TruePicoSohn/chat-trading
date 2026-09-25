# Runde 84: neue Einstiege/Filter aus "Ultimate Day Trading Checklist" (Market Traders 2025).
# einstiege(d, tick) -> {Name: (j_minute, richtung, stop_abstand)}; filter_(d) -> {Name: bool/Richtung je Minute}. Kein Blick in die Zukunft:
# Signale erst nach Schluss der HTF-Kerze (bib.auf_minute), Pivots erst nach P Kerzen bestaetigt.
import numpy as np, pandas as pd, bib, chart

def _atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).rolling(n).mean().to_numpy()

def einstiege(d, tick, tfs=(5, 15)):
    S = {}; N = len(d); tcl = d.t.to_numpy() + 60; nm1 = d.nymin.to_numpy()
    tg = d[nm1 < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); vor = tg.shift()
    asia = d[(nm1 >= 1080) | (nm1 < 120)].groupby("tag").agg(H=("h", "max"), L=("l", "min"))
    ny = d[(nm1 >= 570) & (nm1 < 585)].groupby("tag").agg(H=("h", "max"), L=("l", "min"))
    for tfm in tfs:
        k = d.assign(tz=d.t + 60) if tfm == 1 else bib.kerzen(d, tfm); o, h, l, c = (k[x].to_numpy() for x in "ohlc"); nm = k.nymin.to_numpy(); tz = k.tz.to_numpy(); n = len(k)
        tag = d.tag.to_numpy()[np.searchsorted(d.t.to_numpy(), k.t.to_numpy())]; A = _atr(h, l, c)
        def emit(name, jj, dr, st):
            jj = np.array(jj, int); dr = np.array(dr, int); st = np.array(st, float)
            if len(jj) == 0: return
            jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N; S[f"{name} {tfm}m"] = (jm[ok], dr[ok], st[ok])
        # 1) Ausbruch + Ruecktest: Schluss jenseits Level, dann Ruecklauf an das Level (Docht beruehrt +/- 0,15 ATR), Schluss wieder jenseits -> Einstieg
        for lvn, (LH, LL, von, bis) in {"Vortag": (vor.H, vor.L, 180, 900), "Asien": (asia.H, asia.L, 120, 900), "NY 15m": (ny.H, ny.L, 585, 900)}.items():
            lh = pd.Series(tag).map(LH).to_numpy(); ll = pd.Series(tag).map(LL).to_numpy(); jj, dr, st = [], [], []
            zust = 0; start = -1; ex = -1; tg_alt = None
            for i in range(n):
                if tag[i] != tg_alt: tg_alt = tag[i]; zust = 0; fertig = False
                if fertig or not (von <= nm[i] < bis) or np.isnan(lh[i]) or np.isnan(A[i]): continue
                if zust == 0:
                    if c[i] > lh[i]: zust, start = 1, i
                    elif c[i] < ll[i]: zust, start = -1, i
                elif zust == 1:
                    if c[i] < lh[i] - 0.5 * A[i] or i - start > 24: zust = 0
                    elif l[i] <= lh[i] + 0.15 * A[i] and i > start and c[i] > lh[i] and c[i] > o[i]:
                        jj.append(i); dr.append(1); st.append(c[i] - min(l[i], lh[i]) + 0.1 * A[i] + tick); fertig = True
                elif zust == -1:
                    if c[i] > ll[i] + 0.5 * A[i] or i - start > 24: zust = 0
                    elif h[i] >= ll[i] - 0.15 * A[i] and i > start and c[i] < ll[i] and c[i] < o[i]:
                        jj.append(i); dr.append(-1); st.append(max(h[i], ll[i]) - c[i] + 0.1 * A[i] + tick); fertig = True
            emit(f"Bruch+Ruecktest {lvn}", jj, dr, st)
        # 2) Gegen-Trendlinien-Bruch: Trend = Schluss ueber/unter EMA50 und EMA50 steigend/fallend; Ruecksetzer mit 2 fallenden Pivot-Hochs -> Bruch der Linie
        e50 = bib.ema(c, 50); sl50 = np.r_[np.zeros(5), e50[5:] - e50[:-5]]; P = 2; ph, pl = chart.pivots(h, l, P); jj, dr, st = [], [], []
        for arr_, d_ in ((ph, 1), (pl, -1)):
            for q in range(1, len(arr_)):
                b1, b2 = arr_[q - 1], arr_[q]
                if not (3 <= b2 - b1 <= 20): continue
                if d_ == 1 and not (h[b2] < h[b1]): continue
                if d_ == -1 and not (l[b2] > l[b1]): continue
                s_ = ((h[b2] - h[b1]) if d_ == 1 else (l[b2] - l[b1])) / (b2 - b1); base = h[b1] if d_ == 1 else l[b1]
                for i in range(b2 + P, min(b2 + P + 12, n)):
                    lin = base + s_ * (i - b1)
                    if not (180 <= nm[i] < 900) or np.isnan(A[i]): break
                    if d_ == 1 and c[i] > lin:
                        if c[i] > e50[i] and sl50[i] > 0: jj.append(i); dr.append(1); st.append(c[i] - l[b1:i + 1].min() + tick)
                        break
                    if d_ == -1 and c[i] < lin:
                        if c[i] < e50[i] and sl50[i] < 0: jj.append(i); dr.append(-1); st.append(h[b1:i + 1].max() - c[i] + tick)
                        break
        emit("Gegen-Trendlinie", jj, dr, st)
        # 3) EMA9/50-Kreuz + Stoch-RSI (14,14,3) war in den letzten 5 Kerzen < 20 (long) / > 80 (short); Stop = 10-Kerzen-Extrem
        e9 = bib.ema(c, 9); r = pd.Series(bib.rsi(c, 14)); srsi = ((r - r.rolling(14).min()) / (r.rolling(14).max() - r.rolling(14).min()) * 100).rolling(3).mean().to_numpy()
        lo5 = pd.Series(srsi).rolling(5).min().to_numpy(); hi5 = pd.Series(srsi).rolling(5).max().to_numpy()
        up = (e9 > e50) & (np.r_[False, e9[:-1] <= e50[:-1]]) & (lo5 < 20); dn = (e9 < e50) & (np.r_[False, e9[:-1] >= e50[:-1]]) & (hi5 > 80)
        zz = (nm >= 180) & (nm < 900); jj = np.flatnonzero((up | dn) & zz); drr = np.where(up[jj], 1, -1)
        L10 = pd.Series(l).rolling(10).min().to_numpy(); H10 = pd.Series(h).rolling(10).max().to_numpy()
        emit("EMA9/50-Kreuz + StochRSI", jj, drr, np.where(drr == 1, c[jj] - L10[jj], H10[jj] - c[jj]) + tick)
    # 4) Gap-Fade mit Entscheidungskerze (5m): Luecke 09:30-Eroeffnung vs. 16:00-Schluss >= 0,15 x Tagesspanne-Schnitt;
    #    erste 5m-Kerze 09:30-11:00 in Gegenrichtung mit Koerper >= 60 % der Spanne -> Einstieg, Stop = Tagesextrem seit 09:30
    k = bib.kerzen(d, 5); o, h, l, c = (k[x].to_numpy() for x in "ohlc"); nm = k.nymin.to_numpy(); tz = k.tz.to_numpy()
    tag = d.tag.to_numpy()[np.searchsorted(d.t.to_numpy(), k.t.to_numpy())]
    cl16 = d[nm1 == 959].drop_duplicates("tag").set_index("tag").c.shift(); rng = (tg.H - tg.L).rolling(14).mean().shift()
    jj, dr, st = [], [], []
    df = pd.DataFrame({"i": np.arange(len(k)), "tag": tag, "nm": nm})
    for tg_, g in df[(df.nm >= 570) & (df.nm < 660)].groupby("tag"):
        ii = g.i.to_numpy()
        if tg_ not in cl16.index or np.isnan(cl16.get(tg_, np.nan)) or np.isnan(rng.get(tg_, np.nan)): continue
        gap = o[ii[0]] - cl16[tg_]
        if abs(gap) < 0.15 * rng[tg_]: continue
        want = -int(np.sign(gap))
        for x in ii:
            body = c[x] - o[x]; sp = h[x] - l[x]
            if sp > 0 and np.sign(body) == want and abs(body) >= 0.6 * sp:
                if want == 1 and c[x] >= cl16[tg_]: break
                if want == -1 and c[x] <= cl16[tg_]: break
                ex = l[ii[0]:x + 1].min() if want == 1 else h[ii[0]:x + 1].max()
                jj.append(x); dr.append(want); st.append(abs(c[x] - ex)); break
    jm = bib.auf_minute(tcl, tz[np.array(jj, int)]); ok = jm < N
    S["Gap-Fade Entscheidungskerze 5m"] = (jm[ok], np.array(dr, int)[ok], np.array(st, float)[ok] + tick)
    return S

def filter_(d):
    # bool-Filter und Richtungsfilter je Minute
    v = d.v.to_numpy().astype(float); nm = d.nymin.to_numpy(); c = d.c.to_numpy()
    v5 = pd.Series(v).rolling(5).sum().to_numpy(); v100 = pd.Series(v).rolling(100).mean().to_numpy() * 5
    B = {"Volumen-Spitze (5 min >= 1,5x Schnitt)": v5 >= 1.5 * v100}
    tg = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last")); vor = tg.shift(); atrd = (tg.H - tg.L).rolling(14).mean().shift()
    vh = d.tag.map(vor.H).to_numpy(); vl = d.tag.map(vor.L).to_numpy(); vc = d.tag.map(vor.C).to_numpy(); ad = d.tag.map(atrd).to_numpy()
    B["nahe Vortag-Hoch/Tief/Schluss (0,1 ATR)"] = np.nanmin(np.abs(np.vstack([c - vh, c - vl, c - vc])), axis=0) <= 0.1 * ad
    sma20 = tg.C.rolling(20).mean(); tr_ = np.sign(tg.C - sma20).shift()
    R = {"Tagestrend (Vortag ueber/unter 20-Tage-Schnitt)": d.tag.map(tr_).fillna(0).to_numpy()}
    return B, R
