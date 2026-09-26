# Runde 115: neue Indikator-Einstiege (nur Kursdaten, damit auf beiden Epochen testbar), je 5m/15m/60m/4h:
# Turtle 20/55 (Donchian-Ausbruch), Williams %R (Umkehr -80/-20), Parabolic SAR (Wechsel), Heikin-Ashi (Farbwechsel nach 3 gleichen),
# TTM-Squeeze (BB innerhalb Keltner -> Ausloesung in Momentum-Richtung), Hull-MA 20 (Richtungswechsel), KAMA 10 (Kreuz), Aroon 25 (Kreuz),
# Vortex 14 (Kreuz), ROC 10 (Nulllinie mit EMA-Trend). Stop = 10-Kerzen-Extrem bzw. ATR. Signale erst nach Kerzenschluss.
import numpy as np, pandas as pd, bib
def _atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return pd.Series(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
def _wma(x, n):
    w = np.arange(1, n + 1); return pd.Series(x).rolling(n).apply(lambda a: np.dot(a, w) / w.sum(), raw=True).to_numpy()
def _psar(h, l, af0=0.02, afm=0.2):
    n = len(h); ps = np.zeros(n); up = True; af = af0; ep = h[0]; ps[0] = l[0]; tr = np.ones(n, int)
    for i in range(1, n):
        ps[i] = ps[i - 1] + af * (ep - ps[i - 1])
        if up:
            ps[i] = min(ps[i], l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < ps[i]: up = False; ps[i] = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, afm)
        else:
            ps[i] = max(ps[i], h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > ps[i]: up = True; ps[i] = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, afm)
        tr[i] = 1 if up else -1
    return tr, ps
def indikatoren2(d, tick, tfs=(5, 15, 60, 240)):
    S = {}; N = len(d); tcl = d.t.to_numpy() + 60
    for tfm in tfs:
        k = bib.kerzen(d, tfm); o, h, l, c = (k[x].to_numpy().astype(float) for x in "ohlc"); nm = k.nymin.to_numpy(); tz = k.tz.to_numpy().astype(np.int64)
        zz = (nm >= 180) & (nm < 900); A = _atr(h, l, c); L10 = pd.Series(l).rolling(10).min().to_numpy(); H10 = pd.Series(h).rolling(10).max().to_numpy()
        TF = f"{tfm}m" if tfm < 240 else "4h"
        def emit(name, mask, dr, st=None):
            j = np.flatnonzero(mask & zz); dr = np.asarray(dr)[j].astype(int)
            s_ = (np.where(dr == 1, c[j] - L10[j], H10[j] - c[j]) if st is None else np.asarray(st)[j]); ok = np.isfinite(s_) & (s_ > 0)
            j, dr, s_ = j[ok], dr[ok], s_[ok]; jm = bib.auf_minute(tcl, tz[j]); ok = jm < N; S[f"{name} {TF}"] = (jm[ok], dr[ok], s_[ok] + tick)
        for n_ in (20, 55):
            hh = pd.Series(h).rolling(n_).max().shift().to_numpy(); ll = pd.Series(l).rolling(n_).min().shift().to_numpy()
            lo = (c > hh) & ~np.r_[False, c[:-1] > hh[:-1]]; sh = (c < ll) & ~np.r_[False, c[:-1] < ll[:-1]]
            emit(f"Turtle {n_}", lo | sh, np.where(lo, 1, -1), 2 * A)
        hh = pd.Series(h).rolling(14).max().to_numpy(); ll = pd.Series(l).rolling(14).min().to_numpy(); wr = -100 * (hh - c) / np.maximum(hh - ll, 1e-9); pw = np.r_[np.nan, wr[:-1]]
        lo = (pw < -80) & (wr >= -80); sh = (pw > -20) & (wr <= -20); emit("Williams %R Umkehr", lo | sh, np.where(lo, 1, -1))
        tr, ps = _psar(h, l); ch = np.r_[False, tr[1:] != tr[:-1]]; emit("Parabolic SAR Wechsel", ch, tr, np.abs(c - ps))
        hc = (o + h + l + c) / 4; ho = np.zeros(len(c)); ho[0] = (o[0] + c[0]) / 2
        for i in range(1, len(c)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
        farbe = np.sign(hc - ho); f3 = pd.Series(farbe).rolling(3).sum().shift().to_numpy()
        lo = (farbe > 0) & (f3 == -3); sh = (farbe < 0) & (f3 == 3); emit("Heikin-Ashi Wechsel", lo | sh, np.where(lo, 1, -1))
        m20 = pd.Series(c).rolling(20).mean().to_numpy(); sd20 = pd.Series(c).rolling(20).std().to_numpy(); kc = 1.5 * A
        sq = ((m20 + 2 * sd20) < (m20 + kc)) & ((m20 - 2 * sd20) > (m20 - kc)); los = np.r_[False, sq[:-1] & ~sq[1:]]
        mom = c - pd.Series((pd.Series(h).rolling(20).max() + pd.Series(l).rolling(20).min()) / 2 + m20).to_numpy() / 2
        emit("TTM-Squeeze Ausloesung", los & (mom != 0), np.sign(mom))
        hma = _wma(2 * _wma(c, 10) - _wma(c, 20), 4); hr = np.sign(np.r_[0, np.diff(hma)]); ch = np.r_[False, (hr[1:] != hr[:-1]) & (hr[1:] != 0)]
        emit("Hull-MA 20 Wechsel", ch, hr)
        er = np.abs(c - np.r_[np.full(10, np.nan), c[:-10]]) / pd.Series(np.abs(np.diff(c, prepend=c[0]))).rolling(10).sum().to_numpy()
        sc = (np.nan_to_num(er) * (2 / 3 - 2 / 31) + 2 / 31) ** 2; kama = np.zeros(len(c)); kama[0] = c[0]
        for i in range(1, len(c)): kama[i] = kama[i - 1] + sc[i] * (c[i] - kama[i - 1])
        s = np.sign(c - kama); ch = np.r_[False, (s[1:] != s[:-1]) & (s[1:] != 0)]; emit("KAMA 10 Kreuz", ch, s)
        au = pd.Series(h).rolling(26).apply(np.argmax, raw=True).to_numpy() / 25 * 100; ad = pd.Series(l).rolling(26).apply(np.argmin, raw=True).to_numpy() / 25 * 100
        s = np.sign(au - ad); ch = np.r_[False, (s[1:] != s[:-1]) & (s[1:] != 0)]; emit("Aroon 25 Kreuz", ch, s)
        vmp = pd.Series(np.abs(h - np.r_[l[0], l[:-1]])).rolling(14).sum(); vmm = pd.Series(np.abs(l - np.r_[h[0], h[:-1]])).rolling(14).sum()
        trs = pd.Series(np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))).rolling(14).sum()
        s = np.sign((vmp / trs - vmm / trs).to_numpy()); ch = np.r_[False, (s[1:] != s[:-1]) & (s[1:] != 0)]; emit("Vortex 14 Kreuz", ch, s)
        roc = c / np.r_[np.full(10, np.nan), c[:-10]] - 1; e50 = bib.ema(c, 50); s = np.sign(roc); ch = np.r_[False, (s[1:] != s[:-1]) & (s[1:] != 0)] & (s == np.sign(c - e50))
        emit("ROC 10 mit EMA50-Trend", ch, s)
    return S
