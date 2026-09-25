# Runde 55: "Golden Vector Trend Orchestrator" (Supertrend 14/3,5 + EMA200 + ADX 14 >= 25 + DI) - Einstieg bei neuem Signal, Ausstieg bei Supertrend-Wechsel
import sys, numpy as np, pandas as pd; sys.path.insert(0, ".")
import markt, scalp
def rma(x, n): return pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
def lauf(k, tick, pv, flat, fac=3.5, n=14, ema_n=200, adx_t=25):
    o, h, l, c = (k[x].to_numpy() for x in "ohlc"); N = len(c)
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))); atr = rma(tr, n)
    hl2 = (h + l) / 2; up = hl2 - fac * atr; dn = hl2 + fac * atr
    fu = up.copy(); fd = dn.copy(); dirn = np.ones(N)          # -1 = bullisch (wie Pine)
    for i in range(1, N):
        fu[i] = up[i] if (up[i] > fu[i - 1] or c[i - 1] < fu[i - 1]) else fu[i - 1]
        fd[i] = dn[i] if (dn[i] < fd[i - 1] or c[i - 1] > fd[i - 1]) else fd[i - 1]
        if dirn[i - 1] == 1: dirn[i] = -1 if c[i] > fd[i - 1] else 1
        else: dirn[i] = 1 if c[i] < fu[i - 1] else -1
    ema = pd.Series(c).ewm(span=ema_n, adjust=False).mean().to_numpy()
    upm = h - np.r_[h[0], h[:-1]]; dnm = np.r_[l[0], l[:-1]] - l
    pdm = np.where((upm > dnm) & (upm > 0), upm, 0); mdm = np.where((dnm > upm) & (dnm > 0), dnm, 0)
    trr = rma(tr, n); pdi = 100 * rma(pdm, n) / trr; mdi = 100 * rma(mdm, n) / trr
    adx = rma(100 * abs(pdi - mdi) / np.maximum(pdi + mdi, 1e-9), n)
    lc = (dirn == -1) & (c > ema) & (adx >= adx_t) & (pdi > mdi); sc = (dirn == 1) & (c < ema) & (adx >= adx_t) & (mdi > pdi)
    lt = lc & ~np.r_[False, lc[:-1]]; st = sc & ~np.r_[False, sc[:-1]]
    nym = k.nymin.to_numpy(); pos = 0; ein = 0.0; R = []; T = []
    for i in range(200, N - 1):
        gesp = flat and (nym[i] >= 970 and nym[i] < 1080)
        if pos != 0:
            aus = (pos == 1 and dirn[i] == 1) or (pos == -1 and dirn[i] == -1) or gesp
            if aus:
                px = o[i + 1] - pos * tick; R.append((px - ein) * pos * pv - 1.24); T.append(k.t.iloc[i]); pos = 0
        if pos == 0 and not gesp:
            if lt[i]: pos = 1; ein = o[i + 1] + tick
            elif st[i]: pos = -1; ein = o[i + 1] - tick
    return np.array(R), pd.to_datetime(np.array(T), unit="s").year
rows = []
for m in ("MGC", "MNQ", "ES"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m)
    for tfm in (5, 15, 60, 240):
        k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
        ny = pd.to_datetime(k.t, unit="s", utc=True).dt.tz_convert("America/New_York"); k["nymin"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
        for flat in (False, True):
            R, y = lauf(k, tick, pv, flat)
            if len(R) < 10: continue
            rows.append(dict(m=m, tf=f"{tfm}m", tagesschluss=flat, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), usd_je_kt=R.sum(),
                             pf_21_23=scalp.pf(R[y <= 2023]), pf_24_26=scalp.pf(R[y >= 2024])))
    print(m, flush=True)
pd.set_option("display.width", 250); print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
