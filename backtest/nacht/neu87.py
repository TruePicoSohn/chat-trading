# Runde 87: BTC-Einstiege aus dem Internet (r86) im Format {Name: (j, richtung, stop_abstand)} fuer die Alles-mit-allem-Suche, plus Filter.
# Einstieg im Simulator am Open von j+1; nach der CME-Pause (18:00) ist j die 18:00-Kerze (Einstieg 18:01).
import numpy as np, pandas as pd

def einstiege(d):
    N = len(d); c = d.c.to_numpy(); o = d.o.to_numpy(); nm = d.nymin.to_numpy(); tag = d.tag.to_numpy(); t = d.t.to_numpy()
    wd = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York").dayofweek.to_numpy()
    x = pd.DataFrame({"i": np.arange(N), "tag": tag, "nm": nm, "o": o, "c": c})
    S = {}
    abend = x[x.nm >= 1080].groupby("tag").i.first().to_numpy()
    S["Abend-Long 18:00"] = (abend, np.ones(len(abend), int), c[abend] * 0.015)
    mo = abend[wd[abend] == 6]; S["Monday-Asia-Open Long"] = (mo, np.ones(len(mo), int), c[mo] * 0.03)
    def erste(minute): return x[(x.nm >= minute) & (x.nm < 1080)].groupby("tag").first()
    a, b, e = erste(570), erste(600), erste(930); ab = x[x.nm >= 1080].groupby("tag").first()
    q = pd.DataFrame({"o930": a.o, "o1000": b.o, "o1530": e.o, "i1530": e.i, "o1800": ab.o}).dropna()
    for nme, sig in (("Intraday-Momentum 09:30-10:00", np.sign(q.o1000 - q.o930)), ("Intraday-Momentum Tag", np.sign(q.o1530 - q.o1800))):
        ok = sig != 0; j = (q.i1530[ok] - 1).astype(int).to_numpy(); S[nme] = (j, sig[ok].astype(int).to_numpy(), c[j] * 0.01)
    tg = d.groupby("tag").agg(H=("h", "max"), L=("l", "min")); hh = d.tag.map(tg.H.rolling(10).max().shift()).to_numpy(); ll = d.tag.map(tg.L.rolling(10).min().shift()).to_numpy()
    zz = (nm >= 180) & (nm < 900)
    for nme, sel, dr_ in (("MAX10 Ausbruch", zz & (c > hh), 1), ("MIN10 Bruch Short", zz & (c < ll), -1), ("MIN10 Bruch Long", zz & (c < ll), 1)):
        j = pd.Series(np.flatnonzero(sel)); j = j.groupby(tag[j]).first().to_numpy(); S[nme] = (j, np.full(len(j), dr_), c[j] * 0.015)
    fr = x[(wd == 4) & (nm < 1020)].groupby("tag").last(); so = x[(wd == 6) & (nm >= 1080)].groupby("tag").first(); L_ = []
    for tg_, r in so.iterrows():
        prev = fr[fr.index < tg_]
        if len(prev):
            fc = prev.c.iloc[-1]; gap = r.o - fc
            if abs(gap) >= 0.005 * fc: L_.append((int(r.i), -int(np.sign(gap)), abs(gap)))
    L_ = np.array(L_).reshape(-1, 3)
    if len(L_): S["CME-Gap-Fill"] = (L_[:, 0].astype(int), L_[:, 1].astype(int), L_[:, 2])
    return S

def filter_(d):
    t = d.t.to_numpy(); c = d.c.to_numpy()
    wd_tag = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York")
    tagwd = pd.Series((wd_tag + pd.Timedelta(hours=6)).dayofweek, index=d.index).to_numpy()     # Wochentag des Handelstags
    tg = d.groupby("tag").agg(H=("h", "max")); hh = d.tag.map(tg.H.rolling(10).max().shift()).to_numpy()
    return {"nur Montag (Handelstag)": tagwd == 0, "Bullenphase (Kurs >= 97 % des 10-Tage-Hochs)": c >= 0.97 * hh}

# ---- Indikatoren (1m bis 4h): Supertrend, Ichimoku, MFI, Fibonacci 61,8 %, CCI, Keltner; Filter ADX, OBV, Ichimoku-Wolke, Supertrend 60m
import bib
def _atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
def _supertrend(h, l, c, n=10, f=3.0):
    a = _atr(h, l, c, n); hl2 = (h + l) / 2; up = hl2 - f * a; dn = hl2 + f * a; st = np.zeros(len(c)); tr = np.ones(len(c), int)
    fu, fd = up.copy(), dn.copy()
    for i in range(1, len(c)):
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]; fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        tr[i] = 1 if c[i] > fd[i - 1] else (-1 if c[i] < fu[i - 1] else tr[i - 1]); st[i] = fu[i] if tr[i] == 1 else fd[i]
    return tr, st
def _adx(h, l, c, n=14):
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]; pdm = np.where((up > dn) & (up > 0), up, 0); mdm = np.where((dn > up) & (dn > 0), dn, 0)
    a = _atr(h, l, c, n); sm = lambda x: pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    pdi = 100 * sm(pdm) / a; mdi = 100 * sm(mdm) / a; dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9); return sm(dx)
from numpy.lib.stride_tricks import sliding_window_view as _swv
def _roll(x, n, f):
    r = np.full(len(x), np.nan); r[n - 1:] = f(_swv(x, n), axis=1); return r
def indikatoren(d, tick, tfs=(1, 5, 15, 30, 60, 240)):
    S = {}; N = len(d); tcl = d.t.to_numpy() + 60
    for tfm in tfs:
        k = d.assign(tz=d.t + 60) if tfm == 1 else bib.kerzen(d, tfm); o, h, l, c, v = (k[x].to_numpy().astype(float) for x in "ohlcv"); nm = k.nymin.to_numpy(); tz = k.tz.to_numpy().astype(np.int64); zz = (nm >= 180) & (nm < 900)
        A = _atr(h, l, c)
        def emit(name, jj, dr, st):
            jj = np.asarray(jj, int); ok = zz[jj] & np.isfinite(st) & (st > 0); jj, dr, st = jj[ok], np.asarray(dr, int)[ok], np.asarray(st, float)[ok]
            jm = bib.auf_minute(tcl, tz[jj]); ok = jm < N; S[f"{name} {tfm}m"] = (jm[ok], dr[ok], st[ok] + tick)
        tr, st = _supertrend(h, l, c); j = np.flatnonzero(np.r_[False, tr[1:] != tr[:-1]]); emit("Supertrend-Wechsel", j, tr[j], abs(c[j] - st[j]))
        ten = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()).to_numpy() / 2; kij = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()).to_numpy() / 2
        s = np.sign(ten - kij); j = np.flatnonzero(np.r_[False, (s[1:] != s[:-1]) & (s[1:] != 0)]); emit("Ichimoku TK-Kreuz", j, s[j], np.maximum(abs(c[j] - kij[j]), A[j]))
        tp = (h + l + c) / 3; mf = tp * v; pos = pd.Series(np.where(np.r_[0, np.diff(tp)] > 0, mf, 0)).rolling(14).sum(); neg = pd.Series(np.where(np.r_[0, np.diff(tp)] < 0, mf, 0)).rolling(14).sum()
        mfi = (100 - 100 / (1 + pos / neg.replace(0, np.nan))).to_numpy(); pm = np.r_[np.nan, mfi[:-1]]
        lo = (pm < 20) & (mfi >= 20); sh = (pm > 80) & (mfi <= 80); j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1)
        L10 = pd.Series(l).rolling(10).min().to_numpy(); H10 = pd.Series(h).rolling(10).max().to_numpy(); emit("MFI-Umkehr 20/80", j, dr, np.where(dr == 1, c[j] - L10[j], H10[j] - c[j]))
        W = _swv(tp, 20); md = np.full(len(tp), np.nan); md[19:] = np.mean(np.abs(W - W.mean(axis=1, keepdims=True)), axis=1); cci = (tp - pd.Series(tp).rolling(20).mean().to_numpy()) / (0.015 * md); pc_ = np.r_[np.nan, cci[:-1]]
        lo = (pc_ < 100) & (cci >= 100); sh = (pc_ > -100) & (cci <= -100); j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); emit("CCI +-100 Momentum", j, dr, np.where(dr == 1, c[j] - L10[j], H10[j] - c[j]))
        e20 = bib.ema(c, 20); ku = e20 + 2 * A; kd = e20 - 2 * A; lo = (c > ku) & (np.r_[True, c[:-1] <= ku[:-1]]); sh = (c < kd) & (np.r_[True, c[:-1] >= kd[:-1]])
        j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); emit("Keltner-Ausbruch", j, dr, abs(c[j] - e20[j]))
        # Fibonacci: Impuls = 20-Kerzen-Spanne >= 4 ATR mit Hoch nach Tief (auf) bzw. Tief nach Hoch (ab); Ruecklauf beruehrt 61,8 %, Schluss wieder in Impulsrichtung
        H20 = pd.Series(h).rolling(20).max().to_numpy(); L20 = pd.Series(l).rolling(20).min().to_numpy()
        ih = _roll(h, 20, np.argmax); il = _roll(l, 20, np.argmin)
        auf = (H20 - L20 >= 4 * A) & (ih > il); ab = (H20 - L20 >= 4 * A) & (ih < il)
        f618u = H20 - 0.618 * (H20 - L20); f786u = H20 - 0.786 * (H20 - L20); f618d = L20 + 0.618 * (H20 - L20); f786d = L20 + 0.786 * (H20 - L20)
        lo = auf & (l <= f618u) & (l > f786u) & (c > f618u) & (c > o); sh = ab & (h >= f618d) & (h < f786d) & (c < f618d) & (c < o)
        j = np.flatnonzero(lo | sh); dr = np.where(lo[j], 1, -1); emit("Fibonacci 61,8 %", j, dr, np.where(dr == 1, c[j] - f786u[j], f786d[j] - c[j]))
    return S
def indikator_filter(d, tfs=(15, 60, 240)):
  B, R = {}, {}; tcl = d.t.to_numpy() + 60
  for tf in tfs:
    k = bib.kerzen(d, tf); o, h, l, c, v = (k[x].to_numpy().astype(float) for x in "ohlcv"); tz = k.tz.to_numpy(); L = f"{tf}m" if tf < 240 else "4h"
    B[f"ADX {L} >= 25 (Trend stark)"] = bib.htf_wert(tcl, tz, _adx(h, l, c)) >= 25
    obv = np.cumsum(np.sign(np.r_[0, np.diff(c)]) * v); R[f"OBV-Trend {L}"] = bib.htf_wert(tcl, tz, np.sign(obv - bib.ema(obv, 20)))
    sa = ((pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()) / 2 + (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()) / 2) / 2
    sb = (pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2; top = np.maximum(sa.shift(26), sb.shift(26)).to_numpy(); bot = np.minimum(sa.shift(26), sb.shift(26)).to_numpy()
    R[f"Ichimoku-Wolke {L}"] = bib.htf_wert(tcl, tz, np.where(c > top, 1, np.where(c < bot, -1, 0)))
    R[f"Supertrend {L}"] = bib.htf_wert(tcl, tz, _supertrend(h, l, c)[0].astype(float))
  return B, R

# ---- Volumenprofil je Handelstag aus 1m-Kerzen (Volumen gleichmaessig auf Preisstufen Tief..Hoch verteilt), Stufe = bin $; gilt fuer den FOLGETAG
def profil(d, bin_=25.0):
    lo = np.floor(d.l.to_numpy() / bin_).astype(np.int64); hi = np.floor(d.h.to_numpy() / bin_).astype(np.int64); n = hi - lo + 1
    rep = np.repeat(np.arange(len(d)), n); px = np.repeat(lo, n) + (np.arange(len(rep)) - np.repeat(np.cumsum(n) - n, n))
    vp = pd.DataFrame({"tag": d.tag.to_numpy()[rep], "p": px, "q": np.repeat(d.v.to_numpy() / n, n)}).groupby(["tag", "p"]).q.sum()
    rows = {}
    for tg, s in vp.groupby(level=0):
        s = s.droplevel(0).sort_index(); p = s.index.to_numpy(); q = s.to_numpy(); ip = int(np.argmax(q)); a, b = ip, ip; tot = q.sum(); cur = q[ip]
        while cur < 0.7 * tot:
            nu = q[b + 1] if b + 1 < len(q) else -1; nd = q[a - 1] if a > 0 else -1
            if nu >= nd: b += 1; cur += nu
            else: a -= 1; cur += nd
        rows[tg] = ((p[ip] + 0.5) * bin_, (p[b] + 1) * bin_, p[a] * bin_)
    L = pd.DataFrame.from_dict(rows, orient="index", columns=["poc", "vah", "val"]).sort_index()
    return L.shift(1)   # Werte des Vortags
def volumenprofil(d, tick, bin_=25.0):
    L = profil(d, bin_); poc = d.tag.map(L.poc).to_numpy(); vah = d.tag.map(L.vah).to_numpy(); val = d.tag.map(L.val).to_numpy()
    N = len(d); tcl = d.t.to_numpy() + 60; o1 = d.groupby("tag").o.transform("first").to_numpy()
    k = bib.kerzen(d, 5); c = k.c.to_numpy(); h = k.h.to_numpy(); l = k.l.to_numpy(); nm = k.nymin.to_numpy(); tz = k.tz.to_numpy()
    ik = np.searchsorted(d.t.to_numpy(), k.t.to_numpy()); P, H_, L_, O_ = poc[ik], vah[ik], val[ik], o1[ik]; tag = d.tag.to_numpy()[ik]
    zz = (nm >= 180) & (nm < 900); S = {}
    def erst(mask):
        j = pd.Series(np.flatnonzero(mask & zz & np.isfinite(P))); return j.groupby(tag[j]).first().to_numpy() if len(j) else np.array([], int)
    def emit(name, j, dr, st):
        jm = bib.auf_minute(tcl, tz[j]); ok = (jm < N) & (st > 0); S[name] = (jm[ok], np.asarray(dr, int)[ok], np.asarray(st, float)[ok] + tick)
    ext_h = pd.Series(h).groupby(tag).cummax().to_numpy(); ext_l = pd.Series(l).groupby(tag).cummin().to_numpy()
    # 80-%-Regel: Eroeffnung ausserhalb der Vortags-VA, 5m-Schluss zurueck in der VA -> Richtung andere VA-Seite
    j = erst((O_ > H_) & (c < H_) & (c > L_)); emit("VP 80%-Regel von oben", j, np.full(len(j), -1), ext_h[j] - c[j])
    j = erst((O_ < L_) & (c > L_) & (c < H_)); emit("VP 80%-Regel von unten", j, np.full(len(j), 1), c[j] - ext_l[j])
    # VA-Ausbruch: Eroeffnung in der VA, erster 5m-Schluss ausserhalb -> Ausbruchsrichtung, Stop = POC
    ins = (O_ <= H_) & (O_ >= L_); j = erst(ins & ((c > H_) | (c < L_))); dr = np.where(c[j] > H_[j], 1, -1); emit("VP VA-Ausbruch", j, dr, abs(c[j] - P[j]))
    # POC-Abpraller: erster Docht an den Vortags-POC, Schluss wieder auf der Ausgangsseite
    lo = (O_ > P) & (l <= P) & (c > P); sh = (O_ < P) & (h >= P) & (c < P); j = erst(lo | sh); dr = np.where(lo[j], 1, -1)
    emit("VP POC-Abpraller", j, dr, np.maximum(abs(c[j] - P[j]), 0.002 * c[j]))
    R = {"VP Eroeffnung ueber/unter VA": np.where(o1 > vah, 1, np.where(o1 < val, -1, 0)), "VP Kurs-Seite POC": np.sign(d.c.to_numpy() - poc)}
    B = {"VP Eroeffnung in der VA": (o1 <= vah) & (o1 >= val)}
    return S, R, B

# ---- Footprint-Naeherung aus Binance-Taker-Kaufvolumen je Minute: Delta = Kauf - Verkauf (Aggressoren), CVD, Ungleichgewicht
import lib as _lib
def _delta(d):
    x = pd.read_parquet(_lib.HIER + "m1_BTC_delta.parquet").set_index("t")
    b = x.buy.reindex(d.t.to_numpy()).fillna(0).to_numpy().astype(float); s = x.sell.reindex(d.t.to_numpy()).fillna(0).to_numpy().astype(float); return b, s
def footprint(d, tick, tfs=(1, 5, 15, 30, 60, 240)):
    b1, s1 = _delta(d); dd = d.assign(buy=b1, sell=s1); S = {}; N = len(d); tcl = d.t.to_numpy() + 60
    for tfm in tfs:
        if tfm == 1: k = dd.assign(tz=dd.t + 60)
        else:
            g = dd.t // (60 * tfm); k = dd.groupby(g).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), buy=("buy", "sum"), sell=("sell", "sum"), nymin=("nymin", "first")).reset_index(drop=True)
            k["tz"] = (k.t // (60 * tfm) * 60 * tfm + 60 * tfm).astype(np.int64)
        o, h, l, c = (k[x].to_numpy().astype(float) for x in "ohlc"); bu = k.buy.to_numpy(); se = k.sell.to_numpy(); vol = bu + se; de = bu - se
        nm = k.nymin.to_numpy(); tz = k.tz.to_numpy().astype(np.int64); zz = (nm >= 180) & (nm < 900); A = _atr(h, l, c); cvd = np.cumsum(de)
        H20 = pd.Series(h).rolling(20).max().shift().to_numpy(); L20 = pd.Series(l).rolling(20).min().shift().to_numpy(); V20 = pd.Series(vol).rolling(20).mean().shift().to_numpy()
        cvdH = pd.Series(cvd).rolling(20).max().shift().to_numpy(); cvdL = pd.Series(cvd).rolling(20).min().shift().to_numpy(); rat = bu / np.maximum(vol, 1)
        def emit(name, mask, dr, st):
            j = np.flatnonzero(mask & zz); dr = np.asarray(dr)[j]; st = np.asarray(st, float)[j]; ok = np.isfinite(st) & (st > 0); j, dr, st = j[ok], dr[ok], st[ok]
            jm = bib.auf_minute(tcl, tz[j]); ok = jm < N; S[f"FP {name} {tfm}m" if tfm < 240 else f"FP {name} 4h"] = (jm[ok], dr[ok].astype(int), st[ok] + tick)
        # Delta-Divergenz: neues 20-Kerzen-Hoch, CVD aber unter seinem 20-Kerzen-Hoch und Kerzen-Delta negativ -> Short (gespiegelt Long)
        sh = (h > H20) & (cvd < cvdH) & (de < 0); lo = (l < L20) & (cvd > cvdL) & (de > 0)
        emit("Delta-Divergenz", sh | lo, np.where(lo, 1, -1), np.where(lo, c - l, h - c) + 0.2 * A)
        # Absorption: Volumen >= 2x Schnitt, Spanne <= 0,6 ATR, am 20-Kerzen-Extrem -> Gegenrichtung (Delta zeigt die absorbierte Seite)
        ab = (vol >= 2 * V20) & ((h - l) <= 0.6 * A); lo = ab & (l <= L20) & (de < 0); sh = ab & (h >= H20) & (de > 0)
        emit("Absorption", lo | sh, np.where(lo, 1, -1), np.where(lo, c - l, h - c) + 0.3 * A)
        # gestapelte Ungleichgewichte: 3 Kerzen in Folge Kaufanteil >= 60 % (bzw. <= 40 %), erste Kerze der Serie
        up3 = pd.Series(rat >= 0.6).rolling(3).sum().to_numpy() == 3; dn3 = pd.Series(rat <= 0.4).rolling(3).sum().to_numpy() == 3
        up3 &= ~np.r_[False, up3[:-1]]; dn3 &= ~np.r_[False, dn3[:-1]]; L3 = pd.Series(l).rolling(3).min().to_numpy(); H3 = pd.Series(h).rolling(3).max().to_numpy()
        emit("Ungleichgewicht x3", up3 | dn3, np.where(up3, 1, -1), np.where(up3, c - L3, H3 - c))
        # Ausbruch mit Delta-Bestaetigung: Schluss ueber 20-Kerzen-Hoch mit Kaufanteil >= 55 % und Volumen >= 1,5x
        lo = (c > H20) & (rat >= 0.55) & (vol >= 1.5 * V20); sh = (c < L20) & (rat <= 0.45) & (vol >= 1.5 * V20)
        emit("Ausbruch + Delta", lo | sh, np.where(lo, 1, -1), np.where(lo, c - L20, H20 - c) * 0.5 + 0.2 * A)
    # Filter je Minute
    cvd1 = np.cumsum(b1 - s1); R = {"FP CVD-Trend (1m-CVD ueber EMA 240)": np.sign(cvd1 - bib.ema(cvd1, 240)), "FP Delta letzte 5 min": np.sign(pd.Series(b1 - s1).rolling(5).sum().to_numpy())}
    tz60 = (d.t // 3600 * 3600 + 3600).to_numpy(); g = pd.Series(b1 - s1).groupby(d.t.to_numpy() // 3600).sum(); cvd60 = np.cumsum(g.to_numpy())
    R["FP CVD-Trend 60m"] = bib.htf_wert(tcl, (g.index.to_numpy() * 3600 + 3600).astype(np.int64), np.sign(cvd60 - bib.ema(cvd60, 20)))
    return S, R
