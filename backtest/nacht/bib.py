# Gemeinsame Bibliothek fuer Runde 75/76 ("alles mit allem"): Einstiege, Filter und Konfluenz je Minute, auf rueckwaerts angepassten Daten.
# signale(m) -> d, S {name: (j, dir, stop)}  (j = 1m-Index der Signalkerze; Einstieg zur Eroeffnung der naechsten Minute)
# filter_minute(m, d, S) -> {name: Array je Minute} (Richtungsfilter: +1/-1/0 je Minute bzw. bool)
import sys, pickle, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from trend5 import trend_minute
_src = open("nacht/r54.py").read(); exec(_src[_src.index("def signale"):_src.index("rows = []")].replace("def signale", "def ifvg_sig"))
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
def rsi(c, n=14):
    dd = np.diff(c, prepend=c[0]); u = pd.Series(np.maximum(dd, 0)).ewm(alpha=1 / n, adjust=False).mean(); w = pd.Series(np.maximum(-dd, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + u / w.replace(0, np.nan))).to_numpy()
def kerzen(d, tfm):
    k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), nymin=("nymin", "first")).reset_index(drop=True)
    k["tz"] = (k.t // (60 * tfm) * 60 * tfm + 60 * tfm).astype(np.int64); return k
def auf_minute(tcl, tz):     # Index der 1m-Kerze, deren Schluss >= tz (Signal erst nach Kerzenschluss)
    return np.searchsorted(tcl, tz, side="left")
def htf_wert(tcl, tz, wert):  # Wert der letzten fertigen HTF-Kerze je Minute
    ix = np.searchsorted(tz, tcl, side="right") - 1; return np.where(ix >= 0, wert[np.maximum(ix, 0)], np.nan)

def signale(m):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    t, o, h, l, c = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); nm = d.nymin.to_numpy(); tcl = t + 60; tag = d.tag.to_numpy(); N = len(c)
    S = {}
    # --- Eroeffnungsspannen (erster 1m-Schluss ausserhalb innerhalb 60 min, Stop andere Seite + 2 Ticks)
    for nmx, (s0, n) in {"ORB Asien 18:00 60m": (1080, 60), "ORB Asien 20:00 30m": (1200, 30), "ORB London 03:00 15m": (180, 15), "ORB London 03:00 30m": (180, 30),
                         "ORB COMEX 08:20 15m": (500, 15), "ORB NYSE 09:30 5m": (570, 5), "ORB NYSE 09:30 15m": (570, 15), "ORB US 10:00 15m": (600, 15)}.items():
        a = scalp.orb(d, tick, s0, n, 1, fenster=60); j = auf_minute(tcl, a.t.to_numpy()); S[nmx] = (j, a.dir.to_numpy().astype(int), a.stop.to_numpy())
    # --- Tageswerte
    tg = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); vor = tg.shift()
    vH = d.tag.map(vor.H).to_numpy(); vL = d.tag.map(vor.L).to_numpy(); atrd = d.tag.map((tg.H - tg.L).rolling(14).mean().shift()).to_numpy()
    x = d[(nm < 840) & ((d.c > vH) | (d.c < vL))].groupby("tag").head(1); j = x.index.to_numpy(); dr = np.where(c[j] > vH[j], 1, -1)
    S["Crabel Vortagesspanne"] = (j, dr, np.where(dr == 1, c[j] - vL[j], vH[j] - c[j]) + 2 * tick)
    s0, s1 = {"MGC": (500, 810), "MCL": (540, 870), "ES": (570, 960), "MNQ": (570, 960), "BTC": (570, 960), "BTCK": (570, 960), "MGCD": (500, 810), "MCLD": (540, 870), "ESD": (570, 960), "MNQD": (570, 960), "MGCX": (500, 810), "MCLX": (540, 870), "ESX": (570, 960), "MNQX": (570, 960)}[m]
    rth = d[(nm >= s0) & (nm < s1)]; g = rth.groupby("tag").agg(O=("o", "first"), H=("h", "max"), L=("l", "min"))
    O = d.tag.map(g.O).to_numpy(); SS = d.tag.map(np.minimum(g.H - g.O, g.O - g.L).rolling(10).mean().shift()).to_numpy()
    x = d[(nm >= s0) & (nm < s1 - 60) & ((d.c > O + SS) | (d.c < O - SS))].groupby("tag").head(1); j = x.index.to_numpy(); dr = np.where(c[j] > O[j], 1, -1)
    S["Stretch"] = (j, dr, np.abs(c[j] - O[j]) + 2 * tick)
    for zt in (600, 630, 660):
        x = d[nm == zt - 1].drop_duplicates("tag"); j = x.index.to_numpy(); mv = c[j] - O[j]; ok = np.abs(mv) >= 0.25 * atrd[j]
        S[f"Open-Drive {zt // 60}:{zt % 60:02d}"] = (j[ok], np.sign(mv[ok]).astype(int), np.abs(c[j[ok]] - O[j[ok]]) + 2 * tick)
    # --- IFVG 1m / 5m / 15m
    for tfm in (1, 5, 15):
        k = d if tfm == 1 else kerzen(d, tfm)
        s = np.array(ifvg_sig(*(k[x_].to_numpy() for x_ in "ohlc"), 3, False)); jk = s[:, 0].astype(int)
        j = jk if tfm == 1 else auf_minute(tcl, k.tz.to_numpy()[jk]); ok = j < N
        S[f"IFVG {tfm}m"] = (j[ok], s[ok, 1].astype(int), np.abs(k.c.to_numpy()[jk][ok] - s[ok, 2]) + tick)
    # --- 1m-Muster (Donchian, VWAP-/EMA-Ruecksetzer, Stop-Run-Fade, Innenkerze 5m)
    zeit = (nm >= 180) & (nm < 900)
    hh = pd.Series(h).rolling(30).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(30).min().shift(1).to_numpy()
    l15 = pd.Series(l).rolling(15).min().to_numpy(); h15 = pd.Series(h).rolling(15).max().to_numpy()
    lo = zeit & (c > hh) & (np.r_[np.nan, c[:-1]] <= np.r_[np.nan, hh[:-1]]); sh = zeit & (c < ll) & (np.r_[np.nan, c[:-1]] >= np.r_[np.nan, ll[:-1]])
    j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); S["Donchian 30 (1m)"] = (j, dr, np.where(dr == 1, c[j] - l15[j], h15[j] - c[j]) + 2 * tick)
    pvv = (d.h + d.l + d.c) / 3 * d.v; vw = (pvv.groupby(d.tag).cumsum() / d.v.groupby(d.tag).cumsum().replace(0, np.nan)).to_numpy()
    l5 = pd.Series(l).rolling(5).min().to_numpy(); h5 = pd.Series(h).rolling(5).max().to_numpy()
    lo = zeit & (l <= vw) & (c > vw) & (c > o) & (np.r_[[np.nan] * 5, c[:-5]] > np.r_[[np.nan] * 5, vw[:-5]]); sh = zeit & (h >= vw) & (c < vw) & (c < o) & (np.r_[[np.nan] * 5, c[:-5]] < np.r_[[np.nan] * 5, vw[:-5]])
    j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); S["VWAP-Ruecksetzer"] = (j, dr, np.where(dr == 1, c[j] - l5[j], h5[j] - c[j]) + 2 * tick)
    e20 = ema(c, 20); e50 = ema(c, 50)
    lo = zeit & (e20 > e50) & (l <= e20) & (c > e20) & (c > o); sh = zeit & (e20 < e50) & (h >= e20) & (c < e20) & (c < o)
    j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); S["EMA20-Ruecksetzer"] = (j, dr, np.where(dr == 1, c[j] - l5[j], h5[j] - c[j]) + 2 * tick)
    sS = zeit & (h >= hh + tick) & (c < hh); sL = zeit & (l <= ll - tick) & (c > ll)
    j = np.flatnonzero(sS | sL); dr = np.where(sL[j], 1, -1); S["Stop-Run-Fade 30"] = (j, dr, np.where(dr == 1, c[j] - l[j], h[j] - c[j]) + 2 * tick)
    k5 = kerzen(d, 5); ins = ((k5.h < k5.h.shift()) & (k5.l > k5.l.shift())).to_numpy()
    mH = np.r_[np.nan, np.where(ins, k5.h.shift().to_numpy(), np.nan)[:-1]]; mL = np.r_[np.nan, np.where(ins, k5.l.shift().to_numpy(), np.nan)[:-1]]
    b = (d.t // 300).to_numpy(); bi = np.searchsorted(k5.t.to_numpy() // 300, b); H_ = mH[bi]; L_ = mL[bi]
    lo = zeit & (c > H_); sh = zeit & (c < L_); j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); fst = ~pd.Series(b[j]).duplicated().to_numpy()
    S["Innenkerze 5m"] = (j[fst], dr[fst], (np.where(dr == 1, c[j] - L_[j], H_[j] - c[j]) + 2 * tick)[fst])
    # --- Indikator-Signale auf 15m / 60m
    for tfm in (15, 60):
        k = kerzen(d, tfm); kc, kh, kl, ko = (k[x_].to_numpy() for x_ in ("c", "h", "l", "o")); tz = k.tz.to_numpy(); zz = (k.nymin.to_numpy() >= 180) & (k.nymin.to_numpy() < 900)
        pc = np.r_[kc[0], kc[:-1]]; atr = pd.Series(np.maximum(kh - kl, np.maximum(abs(kh - pc), abs(kl - pc)))).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        mid = pd.Series(kc).rolling(20).mean().to_numpy(); sd = pd.Series(kc).rolling(20).std().to_numpy(); ub = mid + 2 * sd; lb = mid - 2 * sd
        bw = (ub - lb) / mid; sq = np.r_[False, (bw <= pd.Series(bw).rolling(120).quantile(0.1).to_numpy())[:-1]]
        def add(nme, sL_, sS_, stp):
            sL_ = np.nan_to_num(sL_).astype(bool) & zz; sS_ = np.nan_to_num(sS_).astype(bool) & zz; jj = np.flatnonzero(sL_ | sS_)
            if len(jj) < 30: return
            jm = auf_minute(tcl, tz[jj]); ok = jm < N; S[nme] = (jm[ok], np.where(sL_[jj], 1, -1)[ok], stp[jj][ok])
        add(f"BB-Squeeze {tfm}m", sq & (kc > ub), sq & (kc < lb), atr)
        e50k = ema(kc, 50)
        add(f"BB im Trend {tfm}m", (kc > e50k) & (np.r_[np.nan, kl[:-1]] <= np.r_[np.nan, lb[:-1]]) & (kc > lb) & (kc > ko),
            (kc < e50k) & (np.r_[np.nan, kh[:-1]] >= np.r_[np.nan, ub[:-1]]) & (kc < ub) & (kc < ko), atr)
        ll14 = pd.Series(kl).rolling(14).min().to_numpy(); hh14 = pd.Series(kh).rolling(14).max().to_numpy()
        K_ = pd.Series(100 * (kc - ll14) / np.where(hh14 - ll14 > 0, hh14 - ll14, np.nan)).rolling(3).mean().to_numpy(); D_ = pd.Series(K_).rolling(3).mean().to_numpy()
        pK = np.r_[np.nan, K_[:-1]]; pD = np.r_[np.nan, D_[:-1]]
        add(f"Stochastik {tfm}m", (K_ > D_) & (pK <= pD) & (K_ < 20), (K_ < D_) & (pK >= pD) & (K_ > 80), atr)
        mh = ema(kc, 12) - ema(kc, 26); sig = ema(mh, 9); pm = np.r_[np.nan, (mh - sig)[:-1]]
        add(f"MACD-Kreuz {tfm}m", (mh - sig > 0) & (pm <= 0) & (mh < 0), (mh - sig < 0) & (pm >= 0) & (mh > 0), atr)
        # Little Rizzy (vereinfacht): 2 fallende Pivot-Hochs, Einstieg Schluss unter BB-Mitte, Ziel-Info ignoriert (Ausstieg ueber Ausstiegs-Regel)
        P = 2; ph = [i for i in range(P, len(kc) - P) if kh[i] == kh[i - P:i + P + 1].max()]; pl = [i for i in range(P, len(kc) - P) if kl[i] == kl[i - P:i + P + 1].min()]
        sL_ = np.zeros(len(kc), bool); sS_ = np.zeros(len(kc), bool); stp = np.full(len(kc), np.nan)
        for pivs, dd_ in ((ph, -1), (pl, 1)):
            for a_, b_ in zip(pivs[:-1], pivs[1:]):
                if not (3 <= b_ - a_ <= 40): continue
                if (dd_ == -1 and not kh[b_] < kh[a_]) or (dd_ == 1 and not kl[b_] > kl[a_]): continue
                for jj in range(b_ + P, min(b_ + P + 20, len(kc))):
                    if (dd_ == -1 and kh[jj] > kh[b_]) or (dd_ == 1 and kl[jj] < kl[b_]): break
                    if (dd_ == -1 and kc[jj] < mid[jj]) or (dd_ == 1 and kc[jj] > mid[jj]):
                        (sS_ if dd_ == -1 else sL_)[jj] = True; stp[jj] = (kh[b_] - kc[jj] if dd_ == -1 else kc[jj] - kl[b_]) + 2 * tick; break
        add(f"Little Rizzy {tfm}m", sL_, sS_, stp)
    # --- ICT (Asien 18-02 / London 02-05) und PO3 Midnight Open
    asia = d[(nm >= 1080) | (nm < 120)].groupby("tag").agg(AO=("o", "first"), AC=("c", "last"), AH=("h", "max"), AL=("l", "min"))
    lon = d[(nm >= 120) & (nm < 300)].groupby("tag").agg(LH=("h", "max"), LL=("l", "min"), LC=("c", "last"))
    X = asia.join(lon, how="inner"); A_ = (tg.H - tg.L).rolling(14).mean().shift().reindex(X.index)
    ar = X.AH - X.AL; lr = X.LH - X.LL; oben = X.LH > X.AH; unten = X.LL < X.AL; expA = (ar >= 0.4 * A_) & ((X.AC - X.AO).abs() >= 0.6 * ar)
    kl_ = pd.Series("sonst", index=X.index); kl_[expA & (lr <= 0.6 * ar)] = "Asien-Expansion"; kl_[~expA & (oben ^ unten)] = "London-Manipulation"
    kl_[~expA & (oben ^ unten) & (np.where(oben, X.LC - X.AH, X.AL - X.LC) >= 0.2 * A_)] = "London-Expansion"; kl_[oben & unten] = "Search & Destroy"
    KL = d.tag.map(kl_).fillna("sonst").to_numpy(); LH_ = d.tag.map(X.LH).to_numpy(); LL_ = d.tag.map(X.LL).to_numpy(); AL_ = d.tag.map(X.AL).to_numpy()
    ADIR = d.tag.map(np.sign(X.AC - X.AO)).fillna(0).to_numpy()
    w = (nm >= 480) & (nm < 660) & (KL == "Asien-Expansion")
    lo = w & (ADIR == 1) & (c > LH_); sh = w & (ADIR == -1) & (c < LL_); x = pd.Series(np.flatnonzero(lo | sh)); x = x[~pd.Series(tag[x]).duplicated().to_numpy()].to_numpy()
    dr = np.where(lo[x], 1, -1); S["ICT Fortsetzung (Asien-Exp.)"] = (x, dr, np.where(dr == 1, c[x] - LL_[x], LH_[x] - c[x]) + 2 * tick)
    w = (nm >= 570) & (nm < 690) & (KL == "London-Manipulation"); rev = np.where(LL_ < AL_, 1, -1); mid_ = (LH_ + LL_) / 2
    cond = w & (((rev == 1) & (c > mid_)) | ((rev == -1) & (c < mid_))); x = pd.Series(np.flatnonzero(cond)); x = x[~pd.Series(tag[x]).duplicated().to_numpy()].to_numpy()
    dr = rev[x]; S["ICT Umkehr (London-Manip.)"] = (x, dr, np.where(dr == 1, c[x] - LL_[x], LH_[x] - c[x]) + 2 * tick)
    MO = d.tag.map(d[nm == 0].drop_duplicates("tag").set_index("tag").o).to_numpy()
    kk = pd.DataFrame({"tag": tag, "h": np.where(nm < 1080, h, np.nan), "l": np.where(nm < 1080, l, np.nan)})
    lo_since = kk.groupby("tag").l.cummin().to_numpy(); hi_since = kk.groupby("tag").h.cummax().to_numpy()
    w = (nm >= 510) & (nm < 660); pc1 = np.r_[np.nan, c[:-1]]
    lo = w & (lo_since < MO - 2 * tick) & (c > MO) & (pc1 <= MO); sh = w & (hi_since > MO + 2 * tick) & (c < MO) & (pc1 >= MO)
    x = pd.Series(np.flatnonzero(lo | sh)); x = x[~pd.Series(tag[x]).duplicated().to_numpy()].to_numpy(); dr = np.where(lo[x], 1, -1)
    S["PO3 Midnight Open"] = (x, dr, np.where(dr == 1, c[x] - lo_since[x], hi_since[x] - c[x]) + tick)
    # Nur verwenden, wenn zum Zeitpunkt bekannt: Asien-Richtung ab 02:00, Tagestyp ab 05:00, Midnight Open ab 00:00 (jeweils bis 18:00)
    ADIR = np.where((nm >= 120) & (nm < 1080), ADIR, 0); KL = np.where((nm >= 300) & (nm < 1080), KL, "unbekannt"); MO = np.where(nm < 1080, MO, np.nan)
    ctx = dict(KL=KL, ADIR=ADIR, vw=vw, MO=MO, atrd=atrd, vH=vH, vL=vL)
    return d, S, ctx

def filter_minute(m, d, S, ctx):
    tick, pv = markt.SPEC[m]; t, o, h, l, c = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); nm = d.nymin.to_numpy(); tcl = t + 60; tag = d.tag.to_numpy()
    tt = trend_minute(m).reindex(tcl).fillna(0).to_numpy()
    tg = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); r = tg.H - tg.L; ins = (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())
    DF = {"ruhiger Vortag": (r == r.rolling(7).min()) | ins, "Vortag unter Schnitt": (r < r.rolling(10).mean()) | ins, "Vortag NR4": (r == r.rolling(4).min()) | ins,
          "Volatil (ATR > 60-Tage-Median)": r.rolling(14).mean() > r.rolling(14).mean().rolling(60).median()}
    DF = {k_: d.tag.map(v_.shift().fillna(False).astype(bool)).fillna(False).to_numpy().astype(bool) for k_, v_ in DF.items()}
    R = {}   # Richtungsfilter: Array je Minute mit +1/-1 (Signal nur, wenn gleich seiner Richtung)
    R["Trend >= 2 (Wert)"] = tt; R["Trend >= 3 (Wert)"] = tt
    for tfm, n_, art in ((15, 20, "EMA"), (60, 20, "EMA"), (240, 50, "SMA")):
        k = kerzen(d, tfm); kc = k.c.to_numpy(); ma = ema(kc, n_) if art == "EMA" else pd.Series(kc).rolling(n_).mean().to_numpy()
        R[f"{tfm}m-{art}{n_}"] = htf_wert(tcl, k.tz.to_numpy(), np.sign(kc - ma))
    R["VWAP-Seite"] = np.sign(c - ctx["vw"]); cl16 = d[nm == 959].drop_duplicates("tag").set_index("tag").c
    R["Vortagesschluss-Seite"] = np.sign(c - d.tag.map(cl16.shift()).to_numpy()); R["Tagesoeffnung-18:00-Seite"] = np.sign(c - d.tag.map(d.groupby("tag").o.first()).to_numpy())
    R["Midnight-Open-Seite"] = np.sign(c - ctx["MO"]); R["Asien-Richtung"] = ctx["ADIR"]
    kk = pd.DataFrame({"tag": tag, "h": h, "l": l}); dhi = kk.groupby("tag").h.cummax().to_numpy(); dlo = kk.groupby("tag").l.cummin().to_numpy()
    R["Discount/Premium (gegen Tagesmitte)"] = -np.sign(c - (dhi + dlo) / 2)
    k15 = kerzen(d, 15); mid15 = pd.Series(k15.c).rolling(20).mean().to_numpy(); R["15m-BB-Mitte-Seite"] = htf_wert(tcl, k15.tz.to_numpy(), np.sign(k15.c.to_numpy() - mid15))
    k60 = kerzen(d, 60); r60 = htf_wert(tcl, k60.tz.to_numpy(), rsi(k60.c.to_numpy()))
    B = dict(DF)   # bool-Filter
    B["ICT-Filter (NY nicht an LonExp/S&D)"] = ~(np.isin(ctx["KL"], ["London-Expansion", "Search & Destroy"]) & (nm >= 480) & (nm < 970))
    B["nur Tage London-Manipulation"] = ctx["KL"] == "London-Manipulation"
    B["Killzone London 02-05"] = (nm >= 120) & (nm < 300); B["Killzone NY 08:30-11:00"] = (nm >= 510) & (nm < 660); B["NY Nachmittag 13:30-15:30"] = (nm >= 810) & (nm < 930)
    wd = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York").dayofweek.to_numpy(); B["nicht Montag/Freitag"] = (wd >= 1) & (wd <= 3)
    return R, B, r60, tt

def konfluenz(S, N, fenster=30):
    # je Familie: Richtung des letzten Signals innerhalb der letzten 'fenster' Minuten (sonst 0), je Minute
    K = {}
    for sn, (j, dr, st) in S.items():
        a = np.zeros(N); last = np.full(N, -10 ** 9)
        o_ = np.argsort(j); jj = np.asarray(j)[o_]; dd = np.asarray(dr)[o_]
        idx = np.full(N, -1); idx[jj] = np.arange(len(jj)); idx = pd.Series(np.where(idx >= 0, idx, np.nan)).ffill().to_numpy()
        ok = ~np.isnan(idx); ii = np.where(ok, idx, 0).astype(int)
        a = np.where(ok & (np.arange(N) - jj[ii] <= fenster) & (np.arange(N) - jj[ii] >= 0), dd[ii], 0)
        K[sn] = a
    return K
