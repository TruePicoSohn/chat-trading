# Runde 233: NEUE Indikatoren/Strategien aus der Recherche (nicht in der Bibliothek), MNQ 1m 10/2021-09/2026, Signal-Zeitrahmen 5/15/60m.
# RSI2-Connors, UT-Bot, QQE, WaveTrend, SSL, Schaff-Trend-Cycle, Fisher, Elder-Impulse, Chandelier, ADX/DMI, Awesome-Osz., Alligator+Fraktal, TRIX,
# VWAP-z-Score-Fade, Regressionskanal, Camarilla H3/L3-Fade & H4/L4-Ausbruch, klass. Pivots, SMT-Divergenz ES/NQ.
# Signal am Kerzenschluss -> Einstieg naechste 1m-Eroeffnung +1 Tick. Stop 1,0 / 2,0 x ATR14(tf); Ziel 1R/2R/16:00. Sitzung RTH/London/24h.
# Richtung mit/gegen/Muenzwurf. Lernen 21-23 | Pruefen 24-25 | Test 2026. Jedes Signal einzeln (wie Bibliothek r207).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, itertools, time
def lade(sym):
    d = markt.lade(sym).reset_index(drop=True)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy(); return d[d.dt >= "2021-08-01"].reset_index(drop=True)
d = lade("MNQ"); es = lade("ES")
O, H, L, C, V = (d[c].to_numpy(np.float64) for c in "ohlcv"); MI = d.mi.to_numpy(np.int64); DT = d.dt.to_numpy(); TS = d.t.to_numpy(np.int64)
PER = np.where(DT < "2024-01-01", 0, np.where(DT < "2026-01-01", 1, 2))
@numba.njit
def aus(O, H, L, MI, i, dr, sl, tp):
    e = O[i] + dr * 0.25
    if dr * (e - sl) <= 0: return np.nan
    for j in range(i, len(O)):
        if MI[j] >= 960 and (j == i or MI[j - 1] < 960): return ((O[j] - dr * 0.25) - e) * dr * 2.0 - 2.48
        if (dr == 1 and L[j] <= sl) or (dr == -1 and H[j] >= sl): return ((min(O[j], sl) if dr == 1 else max(O[j], sl)) - dr * 0.25 - e) * dr * 2.0 - 2.48
        if tp > 0 and j > i and ((dr == 1 and H[j] >= tp + 0.25) or (dr == -1 and L[j] <= tp - 0.25)): return (tp - e) * dr * 2.0 - 2.48
    return np.nan
def kerzen(df, tf):
    k = df.t // (tf * 60); g = df.groupby(k)
    K = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "v": g.v.sum(), "t_end": g.t.last() + 60, "dt": g.dt.last(), "mi": g.mi.last()})
    return K.reset_index(drop=True)
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
sma = lambda x, n: pd.Series(x).rolling(n).mean().to_numpy()
def rsi(c, n):
    dlt = np.diff(c, prepend=c[0]); up = pd.Series(np.clip(dlt, 0, None)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.clip(-dlt, 0, None)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, 1e-9))).to_numpy()
def atr(h, l, c, n=14):
    tr = np.maximum.reduce([h - l, np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]])]); return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
def kreuz(a, b): return np.where((a > b) & (np.r_[a[0], a[:-1]] <= np.r_[b[0], b[:-1]]), 1, np.where((a < b) & (np.r_[a[0], a[:-1]] >= np.r_[b[0], b[:-1]]), -1, 0))
def flip(state): s = np.r_[state[0], state[:-1]]; return np.where((state == 1) & (s != 1), 1, np.where((state == -1) & (s != -1), -1, 0))
def signale(K, ES=None):
    o, h, l, c, v = (K[x].to_numpy() for x in "ohlcv"); S = {}; A = atr(h, l, c)
    r2 = rsi(c, 2); e200 = ema(c, 200); S["RSI2-Connors 10/90 mit EMA200"] = np.where((r2 < 10) & (c > e200), 1, np.where((r2 > 90) & (c < e200), -1, 0))
    S["RSI2-Connors 5/95 ohne Filter"] = np.where(r2 < 5, 1, np.where(r2 > 95, -1, 0))
    for key, n in ((1, 10), (2, 10)):                                   # UT Bot
        st = np.zeros(len(c)); a = key * A
        for i in range(1, len(c)):
            p = st[i - 1]
            if c[i] > p and c[i - 1] > p: st[i] = max(p, c[i] - a[i])
            elif c[i] < p and c[i - 1] < p: st[i] = min(p, c[i] + a[i])
            else: st[i] = c[i] - a[i] if c[i] > p else c[i] + a[i]
        S[f"UT-Bot Key{key}"] = kreuz(c, st)
    rs = ema(rsi(c, 14), 5); dar = ema(ema(np.abs(np.diff(rs, prepend=rs[0])), 27), 27) * 4.236
    tr = np.zeros(len(c)); tr[0] = rs[0]
    for i in range(1, len(c)):
        up, dn = rs[i] - dar[i], rs[i] + dar[i]; p = tr[i - 1]
        tr[i] = max(p, up) if rs[i] > p and rs[i - 1] > p else min(p, dn) if rs[i] < p and rs[i - 1] < p else (up if rs[i] > p else dn)
    S["QQE Kreuz"] = kreuz(rs, tr)
    ap = (h + l + c) / 3; esa = ema(ap, 10); dd = ema(np.abs(ap - esa), 10); ci = (ap - esa) / (0.015 * np.maximum(dd, 1e-9)); wt1 = ema(ci, 21); wt2 = sma(wt1, 4)
    x = kreuz(wt1, wt2); S["WaveTrend Kreuz in Extremzone"] = np.where((x == 1) & (wt1 < -53), 1, np.where((x == -1) & (wt1 > 53), -1, 0))
    sh, sl_ = sma(h, 10), sma(l, 10); hl = np.where(c > sh, 1, np.where(c < sl_, -1, 0)); hl = pd.Series(hl).replace(0, np.nan).ffill().fillna(0).to_numpy(); S["SSL-Channel Wechsel"] = flip(hl)
    m = ema(c, 23) - ema(c, 50); st1 = pd.Series(m); lo, hi = st1.rolling(10).min(), st1.rolling(10).max(); f1 = ((st1 - lo) / (hi - lo).replace(0, np.nan) * 100).ffill().fillna(50).ewm(alpha=0.5).mean()
    lo2, hi2 = f1.rolling(10).min(), f1.rolling(10).max(); stc = ((f1 - lo2) / (hi2 - lo2).replace(0, np.nan) * 100).ffill().fillna(50).ewm(alpha=0.5).mean().to_numpy()
    S["Schaff-Trend-Cycle 25/75"] = np.where(kreuz(stc, np.full(len(c), 25.0)) == 1, 1, np.where(kreuz(stc, np.full(len(c), 75.0)) == -1, -1, 0))
    mid = (h + l) / 2; mx, mn = pd.Series(mid).rolling(10).max().to_numpy(), pd.Series(mid).rolling(10).min().to_numpy(); val = np.zeros(len(c)); fi = np.zeros(len(c))
    for i in range(1, len(c)):
        r = (mid[i] - mn[i]) / (mx[i] - mn[i]) - 0.5 if mx[i] > mn[i] else 0; val[i] = np.clip(0.66 * r + 0.67 * val[i - 1], -0.999, 0.999); fi[i] = 0.5 * np.log((1 + val[i]) / (1 - val[i])) + 0.5 * fi[i - 1]
    S["Fisher-Transform Kreuz"] = kreuz(fi, np.r_[fi[0], fi[:-1]])
    e13 = ema(c, 13); mh = (ema(c, 12) - ema(c, 26)); mh = mh - ema(mh, 9); imp = np.where((np.diff(e13, prepend=e13[0]) > 0) & (np.diff(mh, prepend=mh[0]) > 0), 1, np.where((np.diff(e13, prepend=e13[0]) < 0) & (np.diff(mh, prepend=mh[0]) < 0), -1, 0))
    S["Elder-Impulse Wechsel"] = np.where((imp == 1) & (np.r_[0, imp[:-1]] != 1), 1, np.where((imp == -1) & (np.r_[0, imp[:-1]] != -1), -1, 0))
    hh = pd.Series(h).rolling(22).max().to_numpy(); ll = pd.Series(l).rolling(22).min().to_numpy(); ls_, ss_ = hh - 3 * A, ll + 3 * A
    stt = np.zeros(len(c))
    for i in range(1, len(c)): stt[i] = 1 if c[i] > ss_[i - 1] else -1 if c[i] < ls_[i - 1] else stt[i - 1]
    S["Chandelier-Exit Wechsel"] = flip(stt)
    up_ = np.r_[0, np.diff(h)]; dn_ = np.r_[0, -np.diff(l)]; pdm = np.where((up_ > dn_) & (up_ > 0), up_, 0.0); ndm = np.where((dn_ > up_) & (dn_ > 0), dn_, 0.0)
    pdi = 100 * ema(pdm, 27) / np.maximum(A, 1e-9); ndi = 100 * ema(ndm, 27) / np.maximum(A, 1e-9); adx = ema(100 * np.abs(pdi - ndi) / np.maximum(pdi + ndi, 1e-9), 27)
    x = kreuz(pdi, ndi); S["DMI-Kreuz mit ADX>20"] = np.where(adx > 20, x, 0)
    ao = sma(mid, 5) - sma(mid, 34); S["Awesome-Osz. Nulllinie"] = kreuz(ao, np.zeros(len(c)))
    jaw, teeth, lips = sma(mid, 13), sma(mid, 8), sma(mid, 5)
    fu = (h > np.r_[h[1:], 0]) & (h > np.r_[h[2:], 0, 0]) & (h > np.r_[0, h[:-1]]) & (h > np.r_[0, 0, h[:-2]]); fd = (l < np.r_[l[1:], 1e18]) & (l < np.r_[l[2:], 1e18, 1e18]) & (l < np.r_[1e18, l[:-1]]) & (l < np.r_[1e18, 1e18, l[:-2]])
    fuh = pd.Series(np.where(np.r_[False, False, fu[:-2]], np.r_[0, 0, h[:-2]], np.nan)).ffill().to_numpy(); fdl = pd.Series(np.where(np.r_[False, False, fd[:-2]], np.r_[0, 0, l[:-2]], np.nan)).ffill().to_numpy()
    S["Alligator + Fraktal-Ausbruch"] = np.where((c > fuh) & (np.r_[c[0], c[:-1]] <= fuh) & (lips > teeth) & (teeth > jaw), 1, np.where((c < fdl) & (np.r_[c[0], c[:-1]] >= fdl) & (lips < teeth) & (teeth < jaw), -1, 0))
    tx = ema(ema(ema(np.log(c), 15), 15), 15); trix = np.diff(tx, prepend=tx[0]); S["TRIX Kreuz Signal"] = kreuz(trix, ema(trix, 9))
    x_ = np.arange(20); lr_sl = pd.Series(c).rolling(20).apply(lambda y: np.polyfit(x_, y, 1)[0], raw=True).to_numpy(); S["Regressions-Steigung Wechsel"] = kreuz(lr_sl, np.zeros(len(c)))
    # VWAP-z-Score (Sitzung = NY-Datum)
    dtk = K.dt.to_numpy(); tp = (h + l + c) / 3; df_ = pd.DataFrame({"d": dtk, "pv": tp * v, "v": v, "tp": tp})
    vw = (df_.groupby("d").pv.cumsum() / df_.groupby("d").v.cumsum().replace(0, np.nan)).to_numpy(); dev = c - vw; sd = pd.Series(dev).rolling(50).std().to_numpy()
    z = dev / np.maximum(sd, 1e-9); S["VWAP-z-Score > 2 Fade"] = np.where((z > 2) & (np.r_[0, z[:-1]] <= 2), -1, np.where((z < -2) & (np.r_[0, z[:-1]] >= -2), 1, 0))
    if ES is not None:                                                   # SMT: NQ neues 20-Kerzen-Hoch, ES nicht -> short (und umgekehrt)
        eh = ES.h.reindex(K.index).to_numpy(); el = ES.l.reindex(K.index).to_numpy()
        nqh = h > pd.Series(h).rolling(20).max().shift(1).to_numpy(); esh = eh > pd.Series(eh).rolling(20).max().shift(1).to_numpy()
        nql = l < pd.Series(l).rolling(20).min().shift(1).to_numpy(); esl = el < pd.Series(el).rolling(20).min().shift(1).to_numpy()
        S["SMT-Divergenz ES/NQ"] = np.where(nqh & ~esh, -1, np.where(nql & ~esl, 1, 0))
    return {k: np.nan_to_num(v_).astype(np.int64) for k, v_ in S.items()}, A
def pivots():
    rth = (MI >= 570) & (MI < 960); g = pd.DataFrame({"d": DT[rth], "h": H[rth], "l": L[rth], "c": C[rth]}).groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    pv = g.shift(1); rg = pv.h - pv.l
    return pd.DataFrame({"H3": pv.c + rg * 1.1 / 4, "L3": pv.c - rg * 1.1 / 4, "H4": pv.c + rg * 1.1 / 2, "L4": pv.c - rg * 1.1 / 2, "PP": (pv.h + pv.l + pv.c) / 3,
                         "R1": 2 * (pv.h + pv.l + pv.c) / 3 - pv.l, "S1": 2 * (pv.h + pv.l + pv.c) / 3 - pv.h})
PV = pivots()
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rows = []; rng = np.random.default_rng(3); t0 = time.time()
for tf in (5, 15, 60):
    K = kerzen(d, tf); KE = kerzen(es, tf); KE.index = KE.t_end.map(dict(zip(K.t_end, K.index))) if False else KE.index
    KE = KE.set_index(KE.t_end).reindex(K.t_end).reset_index(drop=True)
    S, A = signale(K, KE)
    # Pivots auf tf-Kerzen: Camarilla H3/L3-Fade (Kerze beruehrt H3 und schliesst darunter), H4/L4-Ausbruch, Pivot R1/S1-Ausbruch
    P_ = PV.reindex(K.dt).to_numpy(); c_, h_, l_ = K.c.to_numpy(), K.h.to_numpy(), K.l.to_numpy(); pc = np.r_[c_[0], c_[:-1]]
    S["Camarilla H3/L3-Fade"] = np.where((h_ >= P_[:, 0]) & (c_ < P_[:, 0]), -1, np.where((l_ <= P_[:, 1]) & (c_ > P_[:, 1]), 1, 0))
    S["Camarilla H4/L4-Ausbruch"] = np.where((c_ > P_[:, 2]) & (pc <= P_[:, 2]), 1, np.where((c_ < P_[:, 3]) & (pc >= P_[:, 3]), -1, 0))
    S["Pivot R1/S1-Ausbruch"] = np.where((c_ > P_[:, 5]) & (pc <= P_[:, 5]), 1, np.where((c_ < P_[:, 6]) & (pc >= P_[:, 6]), -1, 0))
    S["Pivot PP-Kreuz"] = np.where((c_ > P_[:, 4]) & (pc <= P_[:, 4]), 1, np.where((c_ < P_[:, 4]) & (pc >= P_[:, 4]), -1, 0))
    iex = np.searchsorted(TS, K.t_end.to_numpy()); kmi = K.mi.to_numpy()
    for sn, sig in S.items():
        idx = np.flatnonzero(sig != 0)
        idx = idx[(iex[idx] < len(O) - 1)]
        for sitz in ("RTH", "London", "24h"):
            m = kmi[idx]; ok = (m >= 570) & (m < 930) if sitz == "RTH" else (m >= 120) & (m < 570) if sitz == "London" else (m < 930) | (m >= 1080)
            jj = idx[ok]
            if len(jj) < 80: continue
            coin = rng.random(len(jj)) < 0.5
            for sm, zn in itertools.product((1.0, 2.0), ("1R", "2R", "16:00")):
                res = {"mit": [], "gegen": [], "zufall": []}; per = []
                for q, j in enumerate(jj):
                    i = iex[j]; dr = int(sig[j]); e = O[i] + dr * 0.25; dist = sm * A[j]
                    if not (3 <= dist <= 200) or MI[i] >= 955 and MI[i] < 1080: continue
                    zr = {"1R": 1, "2R": 2}.get(zn, 0)
                    a = aus(O, H, L, MI, i, dr, e - dr * dist, e + dr * zr * dist if zr else 0.0); b = aus(O, H, L, MI, i, -dr, e + dr * dist, e - dr * zr * dist if zr else 0.0)
                    if a != a or b != b: continue
                    res["mit"].append(a); res["gegen"].append(b); res["zufall"].append(a if coin[q] else b); per.append(PER[i])
                per = np.array(per)
                for rn, v_ in res.items():
                    v_ = np.array(v_); r = dict(Indikator=sn, TF=f"{tf}m", Sitzung=sitz, Stop=f"{sm:g} ATR", Ziel=zn, Richtung=rn)
                    for p_, nm in enumerate(("21-23", "24-25", "2026")): w = v_[per == p_]; r[f"N {nm}"] = len(w); r[f"PF {nm}"] = round(pf(w), 2) if len(w) else np.nan
                    rows.append(r)
    print(f"tf {tf} fertig {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r233_indikatoren.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
R["ok"] = (R["N 21-23"] >= 60) & (R["PF 21-23"] >= 1.15) & (R["N 24-25"] >= 40) & (R["PF 24-25"] >= 1.1) & (R["N 2026"] >= 15) & (R["PF 2026"] >= 1.05)
for rn in ("mit", "gegen", "zufall"): X = R[R.Richtung == rn]; print(f"{rn:7s}: {len(X)} | bestehen alle drei: {X.ok.sum()} | Median-PF {X['PF 21-23'].median():.2f}/{X['PF 24-25'].median():.2f}/{X['PF 2026'].median():.2f}")
F = R.groupby(["Indikator", "Richtung"]).ok.mean().unstack(); F["Vorsprung mit"] = F["mit"] - F["zufall"]; F["Vorsprung gegen"] = F["gegen"] - F["zufall"]
print("\nJe Indikator: Anteil bestanden (mit / gegen / Zufall):"); print(F.sort_values("Vorsprung mit", ascending=False).round(3).to_string())
print("\nBestehen alle drei (echt), sortiert:"); X = R[R.ok & (R.Richtung != "zufall")]; X = X.assign(m=X[["PF 21-23", "PF 24-25", "PF 2026"]].min(axis=1))
print(X.sort_values("m", ascending=False).head(30).drop(columns="ok").to_string(index=False))
