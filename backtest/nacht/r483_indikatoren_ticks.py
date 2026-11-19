# Runde 483: Bekannte Indikatoren als Einstieg auf echten Ticks (1-s-Ausfuehrung wie r481): EMA9/21-Kreuz, RSI-Ruecklauf (35/65), Bollinger-Umkehr
# und -Ausbruch, Supertrend-Wechsel, MACD-Kreuz, Donchian-20-Ausbruch, VWAP-Rueckeroberung, Asien-Range-Ausbruch (London), Eroeffnungsspannen
# London 03:00 / COMEX 08:20 / NY 09:30 (15 Min), Vortageshoch/-tief-Ausbruch. Filter: Killzone x EMA200-Trend x ADX>20.
# Stop 1,5 ATR(14) der Kerze, Ziel 1/2/3R, flat 16:50 NY, Einstieg Markt (Schluss der ersten Sekunde nach Kerzenschluss).
# Pruefung: PF Lernen (2/3) und Test (1/3) > 1,1, dann Zufallsrichtung 100x (p <= 0,05).
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen
from r481_ict_grid import ausfuehren, flat_zeit, KOSTEN

def indikatoren(k):
    o, h, l, c = (k[x].to_numpy(np.float64) for x in "ohlc"); S = pd.Series; cs = S(c)
    tr = np.maximum(h, np.roll(c, 1)) - np.minimum(l, np.roll(c, 1)); atr = S(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    ema = lambda n: cs.ewm(span=n, adjust=False).mean().to_numpy()
    e9, e21, e200 = ema(9), ema(21), ema(200)
    d = cs.diff(); g = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); v = (-d).clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); rsi = (100 - 100 / (1 + g / v)).to_numpy()
    m20 = cs.rolling(20).mean().to_numpy(); sd = cs.rolling(20).std().to_numpy(); bo, bu = m20 + 2 * sd, m20 - 2 * sd
    macd = ema(12) - ema(26); sig = S(macd).ewm(span=9, adjust=False).mean().to_numpy()
    up_m = S(h).diff(); dn_m = -S(l).diff(); pdm = np.where((up_m > dn_m) & (up_m > 0), up_m, 0); mdm = np.where((dn_m > up_m) & (dn_m > 0), dn_m, 0)
    pdi = 100 * S(pdm).ewm(alpha=1 / 14, adjust=False).mean() / (S(tr).ewm(alpha=1 / 14, adjust=False).mean() + 1e-12)
    mdi = 100 * S(mdm).ewm(alpha=1 / 14, adjust=False).mean() / (S(tr).ewm(alpha=1 / 14, adjust=False).mean() + 1e-12)
    adx = (100 * (pdi - mdi).abs() / (pdi + mdi + 1e-12)).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
    # Supertrend 10/3
    a10 = S(tr).ewm(alpha=1 / 10, adjust=False).mean().to_numpy(); hl2 = (h + l) / 2; ob, ub = hl2 + 3 * a10, hl2 - 3 * a10
    st = np.ones(len(c)); fu, fl = ob.copy(), ub.copy()
    for i in range(1, len(c)):
        fu[i] = ob[i] if (ob[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]; fl[i] = ub[i] if (ub[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        st[i] = 1 if c[i] > fu[i - 1] else (-1 if c[i] < fl[i - 1] else st[i - 1])
    dh, dl = S(h).rolling(20).max().shift(1).to_numpy(), S(l).rolling(20).min().shift(1).to_numpy()
    ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
    tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()      # Handelstag ab 18:00 NY
    tp = (h + l + c) / 3; vol = (k.vb + k.vs).to_numpy() + 1e-9
    vwap = (S(tp * vol).groupby(tag).cumsum() / S(vol).groupby(tag).cumsum()).to_numpy()
    def spanne(von, bis):   # Hoch/Tief einer Zeitspanne des Handelstages, gueltig ab ihrem Ende
        m = (mi >= von) & (mi < bis) if von < bis else ((mi >= von) | (mi < bis))
        hh = S(np.where(m, h, np.nan)).groupby(tag).cummax(); ll = S(np.where(m, l, np.nan)).groupby(tag).cummin()
        hh = hh.groupby(tag).ffill().to_numpy(); ll = ll.groupby(tag).ffill().to_numpy()
        fertig = ~m & S(m).groupby(tag).cumsum().gt(0).to_numpy()
        return np.where(fertig, hh, np.nan), np.where(fertig, ll, np.nan)
    asia = spanne(1200, 0); lon = spanne(180, 195); comex = spanne(500, 515); nyo = spanne(570, 585)
    dfh = pd.DataFrame({"h": h, "l": l, "tag": tag}).groupby("tag").agg(H=("h", "max"), L=("l", "min")).shift(1)
    vh = pd.Series(tag).map(dfh.H).to_numpy(); vl = pd.Series(tag).map(dfh.L).to_numpy()
    kz = {"alle": np.ones(len(c), bool), "Asien": mi >= 1200, "LondonOpen": (mi >= 120) & (mi < 300), "NY": (mi >= 420) & (mi < 690)}
    x = lambda a, b: (a > b) & (np.roll(a, 1) <= np.roll(b, 1))
    E = {"EMA9/21": np.where(x(e9, e21), 1, np.where(x(e21, e9), -1, 0)),
         "RSI-Ruecklauf": np.where(x(rsi, np.full(len(c), 35.0)), 1, np.where(x(np.full(len(c), 65.0), rsi), -1, 0)),
         "BB-Umkehr": np.where(x(c, bu), 1, np.where(x(bo, c), -1, 0)), "BB-Ausbruch": np.where(x(c, bo), 1, np.where(x(bu, c), -1, 0)),
         "Supertrend": np.where((st == 1) & (np.roll(st, 1) == -1), 1, np.where((st == -1) & (np.roll(st, 1) == 1), -1, 0)),
         "MACD": np.where(x(macd, sig), 1, np.where(x(sig, macd), -1, 0)), "Donchian20": np.where(c > dh, 1, np.where(c < dl, -1, 0)),
         "VWAP": np.where(x(c, vwap), 1, np.where(x(vwap, c), -1, 0)),
         "AsienRange": np.where(x(c, asia[0]), 1, np.where(x(asia[1], c), -1, 0)), "LondonORB": np.where(x(c, lon[0]), 1, np.where(x(lon[1], c), -1, 0)),
         "ComexORB": np.where(x(c, comex[0]), 1, np.where(x(comex[1], c), -1, 0)), "NYORB": np.where(x(c, nyo[0]), 1, np.where(x(nyo[1], c), -1, 0)),
         "Vortag": np.where(x(c, vh), 1, np.where(x(vl, c), -1, 0))}
    return E, dict(c=c, atr=atr, e200=e200, adx=adx, kz=kz, t=k.index.to_numpy())

pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
if __name__ == "__main__":
    asset = sys.argv[1]; s0, c1, hi, lo, *_ = raster(asset); kosten = KOSTEN[asset]; rng = np.random.default_rng(483); zeilen = []
    for tf in (5, 15):
        k = kerzen(asset, tf); E, I = indikatoren(k); n = len(I["c"])
        for name, sgn in E.items():
            for kz in ("alle", "Asien", "LondonOpen", "NY"):
                for trend in (False, True):
                    for adxf in (False, True):
                        m = (sgn != 0) & I["kz"][kz] & np.isfinite(I["atr"]); m[:210] = False
                        if trend: m &= ((sgn == 1) & (I["c"] > I["e200"])) | ((sgn == -1) & (I["c"] < I["e200"]))
                        if adxf: m &= I["adx"] > 20
                        idx = np.flatnonzero(m)
                        if len(idx) < 30: continue
                        d = sgn[idx].astype(np.int64); ref = I["c"][idx]; stop = ref - d * 1.5 * I["atr"][idx]; sec = (I["t"][idx] + tf * 60).astype(np.int64); flat = flat_zeit(sec)
                        for rr in (1.0, 2.0, 3.0):
                            R, te = ausfuehren(s0, c1, hi, lo, sec, d, np.zeros(len(idx), np.int64), ref, stop, np.full(len(idx), rr), sec, flat, kosten)
                            ok = np.isfinite(R); r = R[ok]; tt = te[ok]
                            if len(r) < 30: continue
                            L = tt < np.quantile(tt, 2 / 3); p = np.nan
                            if pf(r[L]) > 1.1 and pf(r[~L]) > 1.1:
                                zp = []
                                for _ in range(100):
                                    dz = rng.choice([-1, 1], len(idx)).astype(np.int64)
                                    Rz, _t = ausfuehren(s0, c1, hi, lo, sec, dz, np.zeros(len(idx), np.int64), ref, ref - dz * 1.5 * I["atr"][idx], np.full(len(idx), rr), sec, flat, kosten)
                                    rz = Rz[np.isfinite(Rz)]; zp.append(pf(rz) if len(rz) else 0)
                                p = (np.sum(np.array(zp) >= pf(r)) + 1) / 101
                            woche = pd.Series(r, index=pd.to_datetime(tt, unit="s")).resample("W").sum()
                            zeilen.append({"asset": asset, "tf": tf, "einstieg": name, "kz": kz, "trend": trend, "adx": adxf, "rr": rr, "n": len(r),
                                           "je_Woche": len(r) / max(1, len(woche)), "WR": (r > 0).mean(), "PF": pf(r), "PF_L": pf(r[L]), "PF_T": pf(r[~L]),
                                           "R": r.sum(), "Wochen_plus": (woche > 0).mean(), "p_zufall": p})
        print(asset, tf, "fertig", flush=True)
    e = pd.DataFrame(zeilen); e.to_csv(f"nacht/r483_{asset}.csv", index=False)
    g = e[(e.PF_L > 1.1) & (e.PF_T > 1.1) & (e.p_zufall <= 0.05)]
    print(f"{asset}: {len(e)} Varianten | bestanden: {len(g)} | Median PF {e.PF.median():.2f}")
    print(g.sort_values("PF", ascending=False).head(20).round(2).to_string(index=False))
