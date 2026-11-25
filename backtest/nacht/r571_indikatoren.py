# r571: Indikator-Bibliothek EINZELN, gepruefte Maschine (ict_lib v2), 16-Jahre-Protokoll:
#   NQ 2010-2018 (Kosten + R-Grenzen kursproportional zum ROHkurs) | MNQ 2019-2022 | MNQ 2023-2026 (1,74 Pkt), Gegenrichtung als Kontrolle.
# Signale am Schluss einer 5- oder 15-Min-Kerze (nur abgeschlossene Kerzen), Einstieg Markt zur naechsten Minute, nur 09:45-15:00 NY, raus spaetestens 15:55.
# Stop = 1 x ATR14 (Kerzen der gleichen Zeitebene), Ziel 1R / 2R / 15:55.
# VORAB FESTGELEGT: bestanden, wenn PF >= 1,10 in ALLEN drei Zeitraeumen und N >= 100 je Zeitraum. Kalibrierung: Anzahl bestandener "mit" vs. "gegen".
# Danach (r572, Regeln hier festgelegt): jeder Bestandene + Tagestrend-Filter (Schluss > SMA20 Tag nur long / < nur short) und + Malaysian-SnR-Tages-Storyline;
# Buendel = alle Bestandenen + Malaysian-SnR-Tagesdurchbruch gleichgewichtet (Tagessummen), Kennzahlen je Zeitraum.
import sys, os, itertools, time; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
import ict_lib as I
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

@numba.njit
def supertrend(h, l, c, atr, mult):
    n = len(c); d = np.zeros(n); ub = np.zeros(n); lb = np.zeros(n)
    for i in range(1, n):
        m = (h[i] + l[i]) / 2; bu = m + mult * atr[i]; bl = m - mult * atr[i]
        ub[i] = bu if (bu < ub[i - 1] or c[i - 1] > ub[i - 1]) else ub[i - 1]
        lb[i] = bl if (bl > lb[i - 1] or c[i - 1] < lb[i - 1]) else lb[i - 1]
        if d[i - 1] <= 0: d[i] = 1 if c[i] > ub[i - 1] else -1
        else: d[i] = -1 if c[i] < lb[i - 1] else 1
    return d

@numba.njit
def psar(h, l, af0=0.02, afmax=0.2):
    n = len(h); d = np.zeros(n); sar = l[0]; ep = h[0]; af = af0; up = True
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i >= 2 else l[i - 1])
            if l[i] < sar: up = False; sar = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, afmax)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i >= 2 else h[i - 1])
            if h[i] > sar: up = True; sar = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, afmax)
        d[i] = 1 if up else -1
    return d

@numba.njit
def roll_mad(x, n):
    """Mittlere absolute Abweichung vom Fenstermittel (wie CCI-Definition), Fenster n inkl. aktueller Kerze."""
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        m = 0.0
        for k in range(i - n + 1, i + 1): m += x[k]
        m /= n; a = 0.0
        for k in range(i - n + 1, i + 1): a += abs(x[k] - m)
        out[i] = a / n
    return out

def kreuz_auf(x, lvl): return (x > lvl) & (np.r_[np.nan, x[:-1]] <= lvl)
def kreuz_ab(x, lvl): return (x < lvl) & (np.r_[np.nan, x[:-1]] >= lvl)
def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = pd.Series(np.maximum(d, 0)).ewm(alpha=1 / n, adjust=False).mean(); dn = pd.Series(np.maximum(-d, 0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 - 100 / (1 + up / dn.replace(0, np.nan))).to_numpy()

def signale(o, h, l, c, v, mi_end, tag):
    """Richtung je Kerze (+1/-1/0) fuer alle Indikatoren, nur aus Daten bis Kerzenschluss."""
    S = {}; s = pd.Series(c); pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc)); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    r14 = rsi(c, 14); S["RSI14 30/70"] = np.where(kreuz_auf(r14, 30), 1, np.where(kreuz_ab(r14, 70), -1, 0))
    r2 = rsi(c, 2); S["RSI2 10/90"] = np.where(kreuz_ab(r2, 10), 1, np.where(kreuz_auf(r2, 90), -1, 0))
    macd = s.ewm(span=12, adjust=False).mean() - s.ewm(span=26, adjust=False).mean(); sig = macd.ewm(span=9, adjust=False).mean(); x = (macd - sig).to_numpy()
    S["MACD-Kreuz"] = np.where(kreuz_auf(x, 0), 1, np.where(kreuz_ab(x, 0), -1, 0))
    m20 = s.rolling(20).mean().to_numpy(); sd20 = s.rolling(20).std().to_numpy()
    S["Bollinger-Fade"] = np.where(kreuz_ab(c - (m20 - 2 * sd20), 0), 1, np.where(kreuz_auf(c - (m20 + 2 * sd20), 0), -1, 0))
    e20 = s.ewm(span=20, adjust=False).mean().to_numpy()
    S["Keltner-Ausbruch"] = np.where(kreuz_auf(c - (e20 + 1.5 * atr), 0), 1, np.where(kreuz_ab(c - (e20 - 1.5 * atr), 0), -1, 0))
    hh = pd.Series(h).rolling(20).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(20).min().shift(1).to_numpy()
    S["Donchian20"] = np.where(kreuz_auf(c - hh, 0), 1, np.where(kreuz_ab(c - ll, 0), -1, 0))
    st = supertrend(h, l, c, atr, 3.0); S["Supertrend 10/3"] = np.where((st == 1) & (np.r_[0, st[:-1]] == -1), 1, np.where((st == -1) & (np.r_[0, st[:-1]] == 1), -1, 0))
    k14 = 100 * (c - pd.Series(l).rolling(14).min().to_numpy()) / (pd.Series(h).rolling(14).max().to_numpy() - pd.Series(l).rolling(14).min().to_numpy() + 1e-9)
    ks = pd.Series(k14).rolling(3).mean().to_numpy(); ds = pd.Series(ks).rolling(3).mean().to_numpy()
    S["Stochastik 14/3"] = np.where(kreuz_auf(ks - ds, 0) & (ks < 20), 1, np.where(kreuz_ab(ks - ds, 0) & (ks > 80), -1, 0))
    tp = (h + l + c) / 3; tps = pd.Series(tp); md = roll_mad(tp.astype(np.float64), 20)
    cci = (tp - tps.rolling(20).mean().to_numpy()) / (0.015 * md + 1e-9)
    S["CCI20 100"] = np.where(kreuz_auf(cci, -100), 1, np.where(kreuz_ab(cci, 100), -1, 0))
    upm = np.r_[0, np.diff(h)]; dnm = np.r_[0, -np.diff(l)]; pdm = np.where((upm > dnm) & (upm > 0), upm, 0); ndm = np.where((dnm > upm) & (dnm > 0), dnm, 0)
    tr14 = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean(); pdi = 100 * pd.Series(pdm).ewm(alpha=1 / 14, adjust=False).mean() / tr14; ndi = 100 * pd.Series(ndm).ewm(alpha=1 / 14, adjust=False).mean() / tr14
    adx = (100 * (pdi - ndi).abs() / (pdi + ndi + 1e-9)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy(); dd = (pdi - ndi).to_numpy()
    S["ADX>25 DI-Kreuz"] = np.where(kreuz_auf(dd, 0) & (adx > 25), 1, np.where(kreuz_ab(dd, 0) & (adx > 25), -1, 0))
    x = (s.ewm(span=9, adjust=False).mean() - s.ewm(span=21, adjust=False).mean()).to_numpy(); S["EMA 9/21"] = np.where(kreuz_auf(x, 0), 1, np.where(kreuz_ab(x, 0), -1, 0))
    # VWAP der Hauptsitzung (Neustart je Tag ab 09:30)
    rth = mi_end >= 570; g = pd.Series(np.where(rth, tag, -1))
    pv = pd.Series(np.where(rth, tp * v, 0.0)).groupby(g).cumsum().to_numpy(); vv = pd.Series(np.where(rth, v, 0.0)).groupby(g).cumsum().to_numpy()
    vw = np.where(rth & (vv > 0), pv / np.maximum(vv, 1e-9), np.nan); ab = c - vw
    S["VWAP-Kreuz"] = np.where(kreuz_auf(ab, 0), 1, np.where(kreuz_ab(ab, 0), -1, 0))
    sda = pd.Series(ab).groupby(g).transform(lambda a: a.expanding(10).std().shift(1)).to_numpy()
    S["VWAP 2-Sigma-Fade"] = np.where(kreuz_ab(ab + 2 * sda, 0), 1, np.where(kreuz_auf(ab - 2 * sda, 0), -1, 0))
    ps = psar(h, l); S["Parabolic SAR"] = np.where((ps == 1) & (np.r_[0, ps[:-1]] == -1), 1, np.where((ps == -1) & (np.r_[0, ps[:-1]] == 1), -1, 0))
    wr = -100 * (pd.Series(h).rolling(14).max().to_numpy() - c) / (pd.Series(h).rolling(14).max().to_numpy() - pd.Series(l).rolling(14).min().to_numpy() + 1e-9)
    S["Williams %R"] = np.where(kreuz_auf(wr, -80), 1, np.where(kreuz_ab(wr, -20), -1, 0))
    roc = c - np.r_[np.full(10, np.nan), c[:-10]]; S["Momentum 10"] = np.where(kreuz_auf(roc, 0), 1, np.where(kreuz_ab(roc, 0), -1, 0))
    rg = h - l; nr7 = rg <= pd.Series(rg).rolling(7).min().to_numpy(); ib = (h < np.r_[np.inf, h[:-1]]) & (l > np.r_[-np.inf, l[:-1]])
    for name, maske, ref_h, ref_l in (("NR7-Ausbruch", nr7, h, l), ("Inside-Bar-Ausbruch", ib, np.r_[h[0], h[:-1]], np.r_[l[0], l[:-1]])):
        sg = np.zeros(len(c)); mh = np.nan; ml = np.nan; gueltig = 0
        for i in range(len(c)):
            if gueltig > 0:
                if c[i] > mh: sg[i] = 1; gueltig = 0
                elif c[i] < ml: sg[i] = -1; gueltig = 0
                else: gueltig -= 1
            if maske[i]: mh, ml, gueltig = ref_h[i], ref_l[i], 3
        S[name] = sg
    hc = (o + h + l + c) / 4; ho = np.zeros(len(c)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(c)): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    col = np.sign(hc - ho); S["Heikin-Ashi-Wechsel"] = np.where((col == 1) & (np.r_[0, col[:-1]] == -1), 1, np.where((col == -1) & (np.r_[0, col[:-1]] == 1), -1, 0))
    ten = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()).to_numpy() / 2; kij = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()).to_numpy() / 2
    S["Ichimoku TK-Kreuz"] = np.where(kreuz_auf(ten - kij, 0), 1, np.where(kreuz_ab(ten - kij, 0), -1, 0))
    return S, atr

def daten(pfad):
    D = I.lade_daten(pfad); R = pd.read_parquet(pfad, columns=["v", "c"]); D["V"] = R.v.to_numpy(np.float64); D["CROH"] = R.c.to_numpy(np.float64)
    TF = {}
    for tf in (5, 15):
        o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); v = np.add.reduceat(D["V"], i0)
        S, atr = signale(o, h, l, c, v, D["MI"][i1], D["TAG"][i1]); TF[tf] = (S, atr, c, i0, i1)
    return D, TF

def setups(D, TF, tf, name, rr):
    S, atr, c, i0, i1 = TF[tf]; sg = S[name]; mi = D["MI"][i1]; wt = D["WT"][i1]
    k = np.flatnonzero((sg != 0) & (mi >= 585) & (mi < 900) & (wt < 5) & np.isfinite(atr) & (i1 + 1 < len(D["O"])))
    d = sg[k].astype(np.int64); P = (i1[k] + 1).astype(np.int64); stop = c[k] - d * atr[k]
    return (P, d, np.ones(len(k), np.int64), np.zeros(len(k)), stop, np.full(len(k), rr), P + 1)

def lauf(D, su, jahre, skal):
    J = D["JAHR"]; kurs = pd.Series(D["CROH"]).groupby(J).median(); res = {0: [], 1: []}; tage = {0: [], 1: []}
    for y in range(jahre[0], jahre[1] + 1):
        m = J[np.minimum(su[0], len(J) - 1)] == y
        if m.sum() == 0: continue
        f = kurs[y] / 20000.0 if skal else 1.0
        out, fi, ex = I.sim(*(x[m] for x in su), D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74 * f, 955, 4.0 * f, 150.0 * f)
        for v in (0, 1):
            ok = (fi >= 0) & ~np.isnan(out[:, v]); res[v].append(out[ok, v] / f); tage[v].append(D["TAG"][fi[ok]])
    return {v: (np.concatenate(res[v]) if res[v] else np.array([]), np.concatenate(tage[v]) if tage[v] else np.array([])) for v in (0, 1)}

ZEITRAEUME = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
if __name__ == "__main__":
    t0 = time.time()
    DS = {"nq": daten("daten/nq_1m_db.parquet"), "mnq": daten("daten/mnq_1m_db.parquet")}; print(f"Indikatoren berechnet ({time.time() - t0:.0f}s)", flush=True)
    namen = list(DS["mnq"][1][5][0].keys()); zeilen = []
    for name, tf, rr in itertools.product(namen, (5, 15), (1.0, 2.0, 0.0)):
        z = {"Indikator": name, "TF": f"{tf}m", "Ziel": f"{rr:g}R" if rr else "15:55"}
        for zr, key, jahre, skal in ZEITRAEUME:
            D, TF = DS[key]; r = lauf(D, setups(D, TF, tf, name, rr), jahre, skal)
            for v, vn in ((0, "mit"), (1, "gegen")):
                x = r[v][0]; z[f"{vn} N {zr}"] = len(x); z[f"{vn} PF {zr}"] = round(pf(x), 2) if len(x) else np.nan
        zeilen.append(z)
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r571_indikatoren.csv", index=False)
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
    for vn in ("mit", "gegen"):
        pfc = [f"{vn} PF {zr}" for zr, *_ in ZEITRAEUME]; nc = [f"{vn} N {zr}" for zr, *_ in ZEITRAEUME]
        ok = (R[pfc] >= 1.10).all(axis=1) & (R[nc] >= 100).all(axis=1)
        print(f"\n{vn}: bestanden (PF >= 1,10 in allen drei Zeitraeumen, N >= 100): {ok.sum()} von {len(R)}")
        if ok.sum(): print(R.loc[ok, ["Indikator", "TF", "Ziel"] + pfc + nc].to_string(index=False))
    print("\nMedian-PF je Indikator (mit) je Zeitraum:")
    print(R.groupby("Indikator")[[f"mit PF {zr}" for zr, *_ in ZEITRAEUME]].median().round(2).to_string())
    print("\nMedian-PF je Indikator (gegen) je Zeitraum:")
    print(R.groupby("Indikator")[[f"gegen PF {zr}" for zr, *_ in ZEITRAEUME]].median().round(2).to_string())
    print(f"Laufzeit {time.time() - t0:.0f}s")
