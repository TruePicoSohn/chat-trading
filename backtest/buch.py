"""Strategien aus '151 Trading Strategies' (Kakushadze & Serur), uebertragen auf einzelne Futures.
Positionsbasiert: Signal auf Kerzenschluss, Ausfuehrung zur Eroeffnung der naechsten Minute,
taeglich flat ab 16:10 New York bis 18:00. 1 R = ATR(14) der Signal-Zeitebene beim Einstieg."""
import sys; sys.path.insert(0, "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc")
import numpy as np, pandas as pd, itertools, lib
from markt import SPEC, lade
FEE = 1.24; FLAT = 16 * 60 + 10
GRENZE = int(pd.Timestamp("2024-01-01", tz="UTC").timestamp())

def sma(x, n): return pd.Series(x).rolling(n).mean().to_numpy()

class Markt:
    def __init__(s, m):
        s.m = m; s.tick, s.pv = SPEC[m]
        d = lade(m); s.d = d
        s.t = d["t"].to_numpy(); s.o = d["o"].to_numpy(); s.c = d["c"].to_numpy(); s.nym = d["nymin"].to_numpy()
        s.frei = ~((s.nym >= FLAT) & (s.nym < 18 * 60))
        s.K = {}; s.idx = {}
        for n in (15, 30, 60):
            k = lib.kerzen(d, n); k["atr"] = lib.atr(k, 14); s.K[n] = k
            s.idx[n] = np.searchsorted(k["tc"].to_numpy(), s.t, side="right") - 1   # letzte geschlossene Kerze
        # Tageswerte fuer Pivot/IBS (Vortag)
        g = d.groupby("tag"); s.tagHLC = pd.DataFrame({"h": g["h"].max(), "l": g["l"].min(), "c": g["c"].last()})

    def handel(s, n, pos_tf):
        """pos_tf: gewuenschte Position je n-Kerze (gilt ab Kerzenschluss). Rueckgabe: Trades (t, dir, R, usd)."""
        k = s.K[n]; i = s.idx[n]
        p = np.where(i >= 0, np.nan_to_num(pos_tf)[np.clip(i, 0, None)], 0).astype(int)
        p = np.where(s.frei, p, 0)
        # Positionswechsel an Minute j: Ausfuehrung zur Eroeffnung von Minute j
        wechsel = np.flatnonzero(np.diff(np.concatenate([[0], p])) != 0)
        atr_k = k["atr"].to_numpy()
        rows = []; offen = None
        for j in wechsel:
            if offen is not None:
                j0, d0 = offen
                aus = s.o[j] - d0 * s.tick
                pts = (aus - (s.o[j0] + d0 * s.tick)) * d0
                a = atr_k[i[j0]] if i[j0] >= 0 else np.nan
                if a and not np.isnan(a) and a > 0:
                    usd = pts * s.pv - FEE
                    rows.append((s.t[j0], d0, (usd / s.pv) / a, usd))
                offen = None
            if p[j] != 0: offen = (j, p[j])
        return pd.DataFrame(rows, columns=["t", "dir", "R", "usd"])

# ------------------------------------------------------------------ Signale je Strategie (auf n-Kerzen)
def s_ma(k, T):            c = k["c"].to_numpy(); m = sma(c, T); return np.sign(c - m)
def s_2ma(k, T1, T2):      c = k["c"].to_numpy(); return np.sign(sma(c, T1) - sma(c, T2))
def s_3ma(k, T1, T2, T3):
    c = k["c"].to_numpy(); a, b, d = sma(c, T1), sma(c, T2), sma(c, T3)
    pos = np.zeros(len(c)); cur = 0
    for i in range(len(c)):
        if np.isnan(d[i]): continue
        if cur == 0:
            cur = 1 if a[i] > b[i] > d[i] else -1 if a[i] < b[i] < d[i] else 0
        elif cur == 1 and a[i] <= b[i]: cur = 0
        elif cur == -1 and a[i] >= b[i]: cur = 0
        pos[i] = cur
    return pos
def s_pivot(k, tagHLC):
    v = tagHLC.shift(1)                                 # Vortag
    C = (v["h"] + v["l"] + v["c"]) / 3; R = 2 * C - v["l"]; S = 2 * C - v["h"]
    tg = k["tag"]; c = k["c"].to_numpy(); Cc = C.reindex(tg).to_numpy(); Rc = R.reindex(tg).to_numpy(); Sc = S.reindex(tg).to_numpy()
    pos = np.zeros(len(c)); cur = 0; tag = tg.to_numpy()
    for i in range(len(c)):
        if i and tag[i] != tag[i - 1]: cur = 0
        if np.isnan(Cc[i]): continue
        if cur == 1 and c[i] >= Rc[i]: cur = 0
        elif cur == -1 and c[i] <= Sc[i]: cur = 0
        elif cur == 0 and c[i] > Cc[i] and c[i] < Rc[i]: cur = 1
        elif cur == 0 and c[i] < Cc[i] and c[i] > Sc[i]: cur = -1
        elif cur == 1 and c[i] < Cc[i]: cur = -1 if c[i] > Sc[i] else 0
        elif cur == -1 and c[i] > Cc[i]: cur = 1 if c[i] < Rc[i] else 0
        pos[i] = cur
    return pos
def s_kanal(k, T, modus):
    c = k["c"]; hi = c.shift(1).rolling(T).max().to_numpy(); lo = c.shift(1).rolling(T).min().to_numpy(); c = c.to_numpy()
    pos = np.zeros(len(c)); cur = 0
    for i in range(len(c)):
        if np.isnan(hi[i]): continue
        if c[i] <= lo[i]: cur = 1 if modus == "rueckkehr" else -1
        elif c[i] >= hi[i]: cur = -1 if modus == "rueckkehr" else 1
        pos[i] = cur
    return pos
def s_ibs(k, unten, oben):
    h, l, c = k["h"].to_numpy(), k["l"].to_numpy(), k["c"].to_numpy()
    ibs = np.where(h > l, (c - l) / np.where(h > l, h - l, 1), 0.5)
    return np.where(ibs < unten, 1, np.where(ibs > oben, -1, 0))
def s_tsmom(k, N):          c = k["c"]; return np.sign((c / c.shift(N) - 1).to_numpy())

STRAT = {
    "3.11 Preis vs MA":     [dict(f=s_ma, T=T) for T in (10, 20, 50, 100)],
    "3.12 Zwei MA":         [dict(f=s_2ma, T1=a, T2=b) for a, b in ((5, 20), (10, 30), (10, 50), (20, 100))],
    "3.13 Drei MA":         [dict(f=s_3ma, T1=a, T2=b, T3=c) for a, b, c in ((3, 10, 21), (5, 20, 50), (10, 30, 100))],
    "3.14 Pivot":           [dict(f="pivot")],
    "3.15 Kanal Rueckkehr": [dict(f=s_kanal, T=T, modus="rueckkehr") for T in (10, 20, 50)],
    "3.15 Kanal Ausbruch":  [dict(f=s_kanal, T=T, modus="ausbruch") for T in (10, 20, 50)],
    "4.4 IBS":              [dict(f=s_ibs, unten=u, oben=1 - u) for u in (0.1, 0.2, 0.3)],
    "10.4 Zeitreihen-Momentum": [dict(f=s_tsmom, N=N) for N in (4, 8, 16, 32)],
}
def pf(r): return r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf

if __name__ == "__main__":
    M = {m: Markt(m) for m in SPEC}; print("geladen", flush=True)
    rows = []
    for fam, varianten in STRAT.items():
        for par, n in itertools.product(varianten, (15, 30, 60)):
            for m, mk in M.items():
                k = mk.K[n]
                f = par["f"]; kw = {a: b for a, b in par.items() if a != "f"}
                pos = s_pivot(k, mk.tagHLC) if f == "pivot" else f(k, **kw)
                for richtung in ("beide", "nurLong"):
                    p2 = np.where(pos > 0, pos, 0) if richtung == "nurLong" else pos
                    tr = mk.handel(n, p2)
                    if tr.empty: continue
                    ist = tr[tr.t < GRENZE]; oos = tr[tr.t >= GRENZE]
                    rows.append(dict(fam=fam, par=str(kw), tf=n, markt=m, richtung=richtung, n=len(tr), proMon=len(tr) / 60,
                                     pf_is=pf(ist.R.to_numpy()), pf_oos=pf(oos.R.to_numpy()), sumR_oos=oos.R.sum(),
                                     wr=(tr.R > 0).mean()))
        print(fam, len(rows), flush=True)
    pd.DataFrame(rows).to_pickle(lib.HIER + "buch_ergeb.pkl"); print("FERTIG")
