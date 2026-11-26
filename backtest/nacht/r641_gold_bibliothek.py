# r641: Gold XAUUSD - Bibliothek aller Indikatoren/Strategien einzeln, mit Filtern, kombiniert, als Paket. Vorab: nacht/r641_vorab.json (Commit b7e8709). NUR TICKS.
# Kerzen 5m/15m/1h/4h aus der Mitte des 5-s-Rasters (r633); Signal am Kerzenschluss, Einstieg erste 5-s-Zeile der naechsten Kerze (Ask/Bid), Stop/Ziel/Gegensignal/16:55 auf dem
# 5-s-Raster mit echtem Bid/Ask. Intraday (prop-tauglich): kein Einstieg nach 16:25 NY, flat 16:55. Eine Position je Variante. 10 Unzen. Muenzwurf-Kontrolle.
import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
exec(open("nacht/r633_gold_raster.py").read().split('if __name__ == "__main__":')[0])
t, q, n_ = lade(); BO, BH, BL, BC, AO, AH, AL, AC = (q[:, k].astype(np.float64) for k in range(8))
MO, MH, ML, MC = (BO + AO) / 2, (BH + AH) / 2, (BL + AL) / 2, (BC + AC) / 2
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
TSR = ((sod - 18 * 3600) % 86400).astype(np.int64); NYH = ny.hour.to_numpy()
DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64)
d0 = DAYR.min(); DAYR = DAYR - d0; nd = DAYR.max() + 1
JAHR_TAG = pd.to_datetime(np.arange(nd) + d0, unit="D", origin="2000-01-01").year.to_numpy()
FLAT = np.full(nd, -1, np.int64); LETZTE = np.full(nd, -1, np.int64)
ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]; de = np.r_[ds[1:], len(DAYR)]
for a, b in zip(ds, de):
    k = a + np.searchsorted(TSR[a:b], 82500); FLAT[DAYR[a]] = k if k < b else b - 1; LETZTE[DAYR[a]] = b - 1
OZ = 10.0; EIN_SPAET = 80700                                                                          # 16:25 NY (Sekunden seit 18:00)
print(f"5-s-Zeilen {len(t):,}, Handelstage {nd}", flush=True)

def kerzen(m):
    k = t // (m * 60); st = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; en = np.r_[st[1:], len(k)]
    return dict(first=st, o=MO[st], h=np.maximum.reduceat(MH, st), l=np.minimum.reduceat(ML, st), c=MC[en - 1], nyh=NYH[en - 1])

# ---------------- Indikatoren ----------------
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
sma = lambda x, n: pd.Series(x).rolling(n).mean().to_numpy()
def rma(x, n):
    return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return rma(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), n)
def rsi(c, n):
    d = np.diff(c, prepend=c[0]); return 100 - 100 / (1 + rma(np.maximum(d, 0), n) / np.maximum(rma(np.maximum(-d, 0), n), 1e-12))
def adx_di(h, l, c, n=14):
    up = np.diff(h, prepend=h[0]); dn = -np.diff(l, prepend=l[0]); pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    a = atr(h, l, c, n); pdi = 100 * rma(pdm, n) / np.maximum(a, 1e-12); mdi = 100 * rma(mdm, n) / np.maximum(a, 1e-12)
    dx = 100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-12); return rma(dx, n), pdi, mdi

@numba.njit
def supertrend(h, l, c, a, mult):
    n = len(c); d = np.ones(n); up = (h + l) / 2 - mult * a; dn = (h + l) / 2 + mult * a; fu = up.copy(); fd = dn.copy()
    for i in range(1, n):
        fu[i] = max(up[i], fu[i - 1]) if c[i - 1] > fu[i - 1] else up[i]
        fd[i] = min(dn[i], fd[i - 1]) if c[i - 1] < fd[i - 1] else dn[i]
        d[i] = 1 if c[i] > fd[i - 1] else (-1 if c[i] < fu[i - 1] else d[i - 1])
    return d

@numba.njit
def psar(h, l, af0, afmax):
    n = len(h); d = np.ones(n); sar = l[0]; ep = h[0]; af = af0; cur = 1
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if cur == 1:
            if l[i] < sar: cur = -1; sar = ep; ep = l[i]; af = af0
            elif h[i] > ep: ep = h[i]; af = min(af + af0, afmax)
        else:
            if h[i] > sar: cur = 1; sar = ep; ep = h[i]; af = af0
            elif l[i] < ep: ep = l[i]; af = min(af + af0, afmax)
        d[i] = cur
    return d

@numba.njit
def ha_dir(o, h, l, c):
    n = len(c); hc = (o + h + l + c) / 4; ho = np.empty(n); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, n): ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    return np.sign(hc - ho)

@numba.njit
def roll_mad(x, n):
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]; m = w.mean(); out[i] = np.abs(w - m).mean()
    return out

def kreuz(a, b):
    """+1 wenn a b von unten kreuzt, -1 von oben."""
    s = np.sign(a - b); p = np.r_[0, s[:-1]]; return np.where((s > 0) & (p <= 0), 1, np.where((s < 0) & (p >= 0), -1, 0))

def zustand(d):
    p = np.r_[d[0], d[:-1]]; return np.where((d > 0) & (p <= 0), 1, np.where((d < 0) & (p >= 0), -1, 0))

def signale(K):
    o, h, l, c = K["o"], K["h"], K["l"], K["c"]; a = atr(h, l, c); S = {}; nan0 = lambda x: np.nan_to_num(x, nan=0.0)
    e = {n: ema(c, n) for n in (9, 20, 21, 50, 200)}
    S["EMA-Kreuz 9/21"] = kreuz(e[9], e[21]); S["EMA-Kreuz 20/50"] = kreuz(e[20], e[50]); S["EMA-Kreuz 50/200"] = kreuz(e[50], e[200])
    S["Kurs x EMA50"] = kreuz(c, e[50]); S["Kurs x EMA200"] = kreuz(c, e[200])
    m = ema(c, 12) - ema(c, 26); S["MACD-Kreuz"] = kreuz(m, ema(m, 9))
    S["Supertrend 10/3"] = zustand(supertrend(h, l, c, atr(h, l, c, 10), 3.0))
    for n in (20, 55):
        hh_, ll_ = pd.Series(h).rolling(n).max().shift(1).to_numpy(), pd.Series(l).rolling(n).min().shift(1).to_numpy()
        S[f"Donchian {n}"] = np.where(c > hh_, 1, np.where(c < ll_, -1, 0)) * (zustand(np.where(c > hh_, 1, np.where(c < ll_, -1, 0))) != 0)
    tk = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()) / 2; kj = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26).to_numpy(); sb = ((pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2).shift(26).to_numpy()
    top, bot = np.fmax(sa, sb), np.fmin(sa, sb); S["Ichimoku Wolke"] = np.where(kreuz(c, nan0(top)) == 1, 1, np.where(kreuz(c, nan0(bot)) == -1, -1, 0))
    ax, pdi, mdi = adx_di(h, l, c); S["DI-Kreuz ADX>20"] = kreuz(pdi, mdi) * (ax > 20)
    S["Parabolic SAR"] = zustand(psar(h, l, 0.02, 0.2))
    hi_i = pd.Series(h).rolling(26).apply(np.argmax, raw=True).to_numpy(); lo_i = pd.Series(l).rolling(26).apply(np.argmin, raw=True).to_numpy()
    S["Aroon 25"] = kreuz(nan0(hi_i), nan0(lo_i))
    S["Heikin-Ashi"] = zustand(ha_dir(o, h, l, c))
    r14, r2 = rsi(c, 14), rsi(c, 2)
    S["RSI14 30/70 Umkehr"] = np.where(kreuz(r14, np.full_like(r14, 30)) == 1, 1, np.where(kreuz(r14, np.full_like(r14, 70)) == -1, -1, 0))
    S["RSI2 10/90 Umkehr"] = np.where((r2 < 10) & (np.r_[50, r2[:-1]] >= 10), 1, np.where((r2 > 90) & (np.r_[50, r2[:-1]] <= 90), -1, 0))
    mb = sma(c, 20); sd = pd.Series(c).rolling(20).std().to_numpy(); ub, lb = mb + 2 * sd, mb - 2 * sd
    S["Bollinger Umkehr"] = np.where(kreuz(c, nan0(lb)) == 1, 1, np.where(kreuz(c, nan0(ub)) == -1, -1, 0))
    S["Bollinger Ausbruch"] = np.where(kreuz(c, nan0(ub)) == 1, 1, np.where(kreuz(c, nan0(lb)) == -1, -1, 0))
    ll14, hh14 = pd.Series(l).rolling(14).min().to_numpy(), pd.Series(h).rolling(14).max().to_numpy(); rk = 100 * (c - ll14) / np.maximum(hh14 - ll14, 1e-12)
    k_ = sma(rk, 3); d_ = sma(k_, 3); x = kreuz(nan0(k_), nan0(d_)); S["Stochastik 20/80"] = np.where((x == 1) & (k_ < 20), 1, np.where((x == -1) & (k_ > 80), -1, 0))
    tp = (h + l + c) / 3; cci = (tp - sma(tp, 20)) / (0.015 * np.maximum(roll_mad(tp, 20), 1e-12))
    S["CCI +/-100 Umkehr"] = np.where(kreuz(nan0(cci), np.full_like(cci, -100)) == 1, 1, np.where(kreuz(nan0(cci), np.full_like(cci, 100)) == -1, -1, 0))
    wr = -100 * (hh14 - c) / np.maximum(hh14 - ll14, 1e-12)
    S["Williams %R Umkehr"] = np.where(kreuz(nan0(wr), np.full_like(wr, -80)) == 1, 1, np.where(kreuz(nan0(wr), np.full_like(wr, -20)) == -1, -1, 0))
    z = (c - mb) / np.maximum(sd, 1e-12); S["z-Score Umkehr"] = np.where(kreuz(nan0(z), np.full_like(z, -2)) == 1, 1, np.where(kreuz(nan0(z), np.full_like(z, 2)) == -1, -1, 0))
    a10 = atr(h, l, c, 10); ke = e[20]; S["Keltner Ausbruch"] = np.where(kreuz(c, ke + 1.5 * a10) == 1, 1, np.where(kreuz(c, ke - 1.5 * a10) == -1, -1, 0))
    bw = (ub - lb) / np.maximum(mb, 1e-12); sq = bw < pd.Series(bw).rolling(120).quantile(0.2).to_numpy(); sqp = np.r_[False, sq[:-1]]
    S["Squeeze-Ausbruch"] = np.where(sqp & (S["Bollinger Ausbruch"] != 0), S["Bollinger Ausbruch"], 0)
    rg = h - l; nr7 = rg <= pd.Series(rg).rolling(7).min().to_numpy(); p_nr7 = np.r_[False, nr7[:-1]]; ph, pl = np.r_[h[0], h[:-1]], np.r_[l[0], l[:-1]]
    S["NR7-Ausbruch"] = np.where(p_nr7 & (c > ph), 1, np.where(p_nr7 & (c < pl), -1, 0))
    inside = (h <= ph) & (l >= pl); p_in = np.r_[False, inside[:-1]]; pph, ppl = np.r_[h[:2], h[:-2]], np.r_[l[:2], l[:-2]]
    S["Inside-Bar-Ausbruch"] = np.where(p_in & (c > ph), 1, np.where(p_in & (c < pl), -1, 0))
    po, pc = np.r_[o[0], o[:-1]], np.r_[c[0], c[:-1]]
    S["Engulfing"] = np.where((c > o) & (pc < po) & (c >= po) & (o <= pc), 1, np.where((c < o) & (pc > po) & (c <= po) & (o >= pc), -1, 0))
    body = abs(c - o); uw = h - np.maximum(c, o); lw = np.minimum(c, o) - l; pos = (c - l) / np.maximum(h - l, 1e-12)
    S["Pinbar"] = np.where((lw >= 2 * body) & (pos > 2 / 3) & (h > l), 1, np.where((uw >= 2 * body) & (pos < 1 / 3) & (h > l), -1, 0))
    S["KOMBI RSI2-Ruecksetzer im Trend"] = np.where((S["RSI2 10/90 Umkehr"] == 1) & (c > e[200]), 1, np.where((S["RSI2 10/90 Umkehr"] == -1) & (c < e[200]), -1, 0))
    S["KOMBI Donchian20 + ADX>25"] = S["Donchian 20"] * (ax > 25)
    S["KOMBI Squeeze im Trend"] = np.where((S["Squeeze-Ausbruch"] == 1) & (c > e[200]), 1, np.where((S["Squeeze-Ausbruch"] == -1) & (c < e[200]), -1, 0))
    F = {"keiner": (np.ones(len(c), bool), np.ones(len(c), bool)), "Trend EMA200": (c > e[200], c < e[200]), "ADX>25": (ax > 25, ax > 25),
         "Sitzung 03-12": ((K["nyh"] >= 3) & (K["nyh"] < 12), (K["nyh"] >= 3) & (K["nyh"] < 12))}
    return S, F, a

@numba.njit
def sim(ev_bar, ev_dir, ev_atr, opp_bar, first, nbar, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, modus, sm, tm, ein_spaet):
    n = len(ev_bar); out_row = np.empty(n, np.int64); out_pnl = np.empty(n); m = 0; frei = -1
    for k in range(n):
        b = ev_bar[k]
        if b + 1 >= nbar: continue
        r0 = first[b + 1]
        if r0 <= frei or TSR[r0] > ein_spaet: continue
        fr = FLAT[DAYR[r0]]
        if r0 >= fr: continue
        s = ev_dir[k]; a = ev_atr[k]
        if not (a > 0): continue
        e = AO[r0] if s == 1 else BO[r0]; stop = e - s * sm * a; tp = e + s * tm * a if tm > 0 else np.nan
        ende = fr
        if modus == 2 and opp_bar[k] >= 0 and opp_bar[k] + 1 < nbar:
            ro = first[opp_bar[k] + 1]
            if ro < ende: ende = ro
        x = np.nan; rx = ende
        for r in range(r0, ende):
            if s == 1:
                if BL[r] <= stop: x = BO[r] if (r > r0 and BO[r] <= stop) else stop; rx = r; break
                if tm > 0 and BH[r] >= tp: x = tp; rx = r; break
            else:
                if AH[r] >= stop: x = AO[r] if (r > r0 and AO[r] >= stop) else stop; rx = r; break
                if tm > 0 and AL[r] <= tp: x = tp; rx = r; break
        if x != x: x = BO[ende] if s == 1 else AO[ende]
        out_row[m] = r0; out_pnl[m] = s * (x - e); m += 1; frei = rx
    return out_row[:m], out_pnl[:m]

def ereignisse(sig, mask_l, mask_s, a):
    eb = np.flatnonzero(((sig == 1) & mask_l) | ((sig == -1) & mask_s)); ed = sig[eb].astype(np.int64)
    lb, sb = eb[ed == 1], eb[ed == -1]; opp = np.full(len(eb), -1, np.int64)
    for arr, sel in ((sb, ed == 1), (lb, ed == -1)):
        if len(arr): j = np.searchsorted(arr, eb[sel], side="right"); opp[sel] = np.where(j < len(arr), arr[np.minimum(j, len(arr) - 1)], -1)
    return eb.astype(np.int64), ed, a[eb], opp

def bewerte(rows, pnl):
    jahr = JAHR_TAG[DAYR[rows]]; usd = pnl * OZ; r = {}
    for nm, j0, j1 in (("E", 2021, 2023), ("T", 2024, 2026)):
        mk = (jahr >= j0) & (jahr <= j1); x = usd[mk]; xs = (pnl[mk] - 0.2) * OZ
        r[f"{nm}_N"] = int(mk.sum()); r[f"{nm}_PF"] = round(x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9), 3) if mk.sum() else np.nan
        r[f"{nm}_usd"] = round(x.sum()); r[f"{nm}_PFstress"] = round(xs[xs > 0].sum() / max(-xs[xs < 0].sum(), 1e-9), 3) if mk.sum() else np.nan
    r["Jahre_plus"] = int(sum(usd[jahr == j].sum() > 0 for j in range(2021, 2027))); return r

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_colwidth", 60)
    zeilen = []; TR = {}; rng = np.random.default_rng(41)
    for tfn, m in (("5m", 5), ("15m", 15), ("1h", 60), ("4h", 240)):
        K = kerzen(m); S, F, a = signale(K); nb = len(K["c"]); print(f"{tfn}: {nb:,} Kerzen, {len(S)} Signale", flush=True)
        quellen = list(S.items()) + [(f"MUENZE {s_}", np.where(rng.random(nb) < 0.02, np.where(rng.random(nb) < 0.5, 1, -1), 0)) for s_ in range(25)]
        for snm, sig in quellen:
            for fnm, (ml, ms) in F.items():
                eb, ed, ea, opp = ereignisse(sig, ml, ms, a)
                for xnm, mod, sm, tm in (("X1 1/2 ATR", 1, 1.0, 2.0), ("X2 1,5 ATR + Gegensignal", 2, 1.5, 0.0)):
                    rows, pnl = sim(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, sm, tm, EIN_SPAET)
                    z = dict(TF=tfn, Signal=snm, Filter=fnm, Ausstieg=xnm, muenze=snm.startswith("MUENZE"), **bewerte(rows, pnl)); zeilen.append(z)
                    if not z["muenze"]: TR[(tfn, snm, fnm, xnm)] = (rows, pnl)
        print(f"  {tfn} fertig ({len(zeilen)} Varianten)", flush=True)
    E = pd.DataFrame(zeilen); E.to_csv("nacht/r641_raster.csv", index=False)
    E["dev_ok"] = (E.E_PF >= 1.2) & (E.E_N >= 100) & (E.E_PFstress > 1)
    E["voll"] = E.dev_ok & (E.T_PF >= 1.15) & (E.T_N >= 100) & (E.T_PFstress > 1) & (E.Jahre_plus >= 4) & (E.E_PF >= 1.15)
    for mu, nm in ((False, "ECHT"), (True, "MUENZE")):
        X = E[E.muenze == mu]; D = X[X.dev_ok]
        print(f"\n{nm}: {len(X)} Varianten | Entwicklung bestanden {len(D)} ({100 * len(D) / len(X):.1f} %) | davon Test-PF Median {D.T_PF.median():.2f}, "
              f"Test-PF >= 1,15: {(D.T_PF >= 1.15).sum()} | VOLL bestanden: {X.voll.sum()} ({100 * X.voll.mean():.2f} %)", flush=True)
    R = E[~E.muenze]
    print("\nEntwicklung bestanden je Zeitebene (echt / Muenze %):", {tf: f"{100 * R[R.TF == tf].dev_ok.mean():.1f} / {100 * E[E.muenze & (E.TF == tf)].dev_ok.mean():.1f}" for tf in ("5m", "15m", "1h", "4h")})
    top = R[R.E_N >= 100].sort_values("E_PF", ascending=False).head(10)
    print("\nTop 10 der Entwicklung (nach PF, N >= 100) - Test nur zur Information:")
    print(top[["TF", "Signal", "Filter", "Ausstieg", "E_N", "E_PF", "E_usd", "T_N", "T_PF", "T_usd", "Jahre_plus"]].to_string(index=False))
    rows = np.concatenate([TR[tuple(r[["TF", "Signal", "Filter", "Ausstieg"]])][0] for _, r in top.iterrows()]); pnl = np.concatenate([TR[tuple(r[["TF", "Signal", "Filter", "Ausstieg"]])][1] for _, r in top.iterrows()])
    pk = bewerte(rows, pnl); print(f"\nTOP-10-PAKET (gleichgewichtet, je 10 oz): Entwicklung PF {pk['E_PF']} ({pk['E_usd']:+,} $), TEST PF {pk['T_PF']} ({pk['T_usd']:+,} $), Jahre plus {pk['Jahre_plus']}/6")
    V = R[R.voll]; print(f"\nVOLL bestanden (echt): {len(V)}"); print(V[["TF", "Signal", "Filter", "Ausstieg", "E_N", "E_PF", "T_N", "T_PF", "E_usd", "T_usd", "Jahre_plus"]].to_string(index=False))
    mz = E[E.muenze]; print(f"Muenze voll bestanden: {mz.voll.sum()} von {len(mz)} -> erwartete Zufallstreffer bei {len(R)} echten Varianten: {mz.voll.mean() * len(R):.1f}")
    urteil = (len(V) > max(3, 2 * mz.voll.mean() * len(R))) or (pk["T_PF"] >= 1.15)
    print(f"\nURTEIL: {'Gold-Baustein gefunden' if urteil else 'kein Gold-Baustein (nicht besser als Zufall)'}")
