"""Strategien aus 'The Complete Guide to Trading' (CFI), gleiche Pruefung wie buch.py."""
import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc")
import numpy as np, pandas as pd, itertools, lib
from markt import SPEC
from buch import Markt, GRENZE, pf, FEE
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
def s_macd(k, a=12, b=26, s=9):
    c = k["c"].to_numpy(); m = ema(c, a) - ema(c, b); return np.sign(m - ema(m, s))
def s_2ema(k, a, b): c = k["c"].to_numpy(); return np.sign(ema(c, a) - ema(c, b))
def s_2sma(k, a, b): c = k["c"]; return np.sign((c.rolling(a).mean() - c.rolling(b).mean()).to_numpy())
def adx(k, n=14):
    h, l, c = k["h"], k["l"], k["c"]
    up = h.diff(); dn = -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum(h - l, np.maximum((h - c.shift()).abs(), (l - c.shift()).abs()))
    atr_ = pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean()
    pdi = 100 * pd.Series(pdm).ewm(alpha=1 / n, adjust=False).mean() / atr_
    mdi = 100 * pd.Series(mdm).ewm(alpha=1 / n, adjust=False).mean() / atr_
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    return dx.ewm(alpha=1 / n, adjust=False).mean().to_numpy(), pdi.to_numpy(), mdi.to_numpy()
def s_adx(k, schwelle):
    a, p, m = adx(k); return np.where(a > schwelle, np.sign(p - m), 0)
STRAT = {
    "MACD 12/26/9":        [dict(f=s_macd)],
    "Golden Cross 50/200": [dict(f=s_2sma, a=50, b=200)],
    "EMA 5/13 (5-8-13)":   [dict(f=s_2ema, a=5, b=13)],
    "ADX-Strategie":       [dict(f=s_adx, schwelle=s) for s in (20, 25)],
}
def pinbar(k, tick, schritte=3, abstand=1.0, ziel="ema"):
    """Pin Bar nach CFI: Kurs mind. `abstand` ATR von EMA10 und EMA21 entfernt, davor `schritte`
    Kerzen in eine Richtung, Docht >= 2x Koerper, Gegendocht <= 0.25 Spanne.
    Einstieg zum Schluss, Stop hinter dem Docht, Ziel = Abstand zur EMA10 (oder R-Vielfaches)."""
    o, h, l, c = (k[x].to_numpy() for x in "ohlc"); tc = k["tc"].to_numpy(); tag = k["tag"].to_numpy()
    e10, e21 = ema(c, 10), ema(c, 21); a = k["atr"].to_numpy(); rows = []
    for i in range(schritte + 1, len(k)):
        if tag[i] != tag[i - schritte] or np.isnan(a[i]): continue
        body = abs(c[i] - o[i]); sp = h[i] - l[i]
        if sp <= 0: continue
        unten = min(o[i], c[i]) - l[i]; oben = h[i] - max(o[i], c[i])
        runter = all(c[j] < o[j] for j in range(i - schritte, i)); rauf = all(c[j] > o[j] for j in range(i - schritte, i))
        d = 0
        if unten >= 2 * body and oben <= 0.25 * sp and runter and c[i] < min(e10[i], e21[i]) - abstand * a[i]: d = 1
        if oben >= 2 * body and unten <= 0.25 * sp and rauf and c[i] > max(e10[i], e21[i]) + abstand * a[i]: d = -1
        if d == 0: continue
        stopP = (c[i] - l[i] + tick) if d == 1 else (h[i] - c[i] + tick)
        if stopP < 5 * tick: continue
        zielP = abs(e10[i] - c[i]) if ziel == "ema" else float(ziel) * stopP
        rows.append((tc[i], d, 0, 0.0, stopP, zielP, 0))
    return pd.DataFrame(rows, columns=["t", "dir", "typ", "px", "stop", "ziel", "bis"])
if __name__ == "__main__":
    M = {m: Markt(m) for m in SPEC}; print("geladen", flush=True)
    rows = []
    for fam, varianten in STRAT.items():
        for par, n in itertools.product(varianten, (15, 30, 60)):
            for m, mk in M.items():
                kw = {x: y for x, y in par.items() if x != "f"}; pos = par["f"](mk.K[n], **kw)
                for richtung in ("beide", "nurLong"):
                    p2 = np.where(pos > 0, pos, 0) if richtung == "nurLong" else pos
                    tr = mk.handel(n, p2)
                    if tr.empty: continue
                    ist = tr[tr.t < GRENZE]; oos = tr[tr.t >= GRENZE]
                    rows.append(dict(fam=fam, par=str(kw), tf=n, markt=m, richtung=richtung, n=len(tr), proMon=len(tr) / 60,
                                     pf_is=pf(ist.R.to_numpy()), pf_oos=pf(oos.R.to_numpy()), sumR_oos=oos.R.sum(), wr=(tr.R > 0).mean()))
        print(fam, len(rows), flush=True)
    # Pin Bar (Stop/Ziel-Handel ueber die Minuten-Engine)
    for m, mk in M.items():
        k5 = lib.kerzen(mk.d, 5); k5["atr"] = lib.atr(k5, 14)
        SA = (mk.t.astype(np.int64), mk.o, mk.d["h"].to_numpy(), mk.d["l"].to_numpy(), mk.c, mk.nym.astype(np.int64))
        for schr, ab, zl in itertools.product((3, 5), (0.5, 1.0), ("ema", 1.0, 2.0)):
            a = pinbar(k5, mk.tick, schr, ab, zl)
            tr = lib.backtest(SA, a, tick=mk.tick, pv=mk.pv, fee=FEE)
            if tr.empty: continue
            ist = tr[tr.t < GRENZE]; oos = tr[tr.t >= GRENZE]
            rows.append(dict(fam="Pin Bar 5m", par=str(dict(schritte=schr, abstand=ab, ziel=zl)), tf=5, markt=m, richtung="beide",
                             n=len(tr), proMon=len(tr) / 60, pf_is=pf(ist.R.to_numpy()), pf_oos=pf(oos.R.to_numpy()),
                             sumR_oos=oos.R.sum(), wr=(tr.R > 0).mean()))
    print("Pin Bar", len(rows), flush=True)
    pd.DataFrame(rows).to_pickle(lib.HIER + "guide_ergeb.pkl"); print("FERTIG")
