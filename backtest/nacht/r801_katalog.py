# r801_katalog: 200 NEUE MNQ-Strategien (Nutzer 30.11.2026: "such nach neue 200 Strategien und teste die auf MNQ").
# Nicht wiederholt: r788 (D/T/I/Z, 200 Internet-Strategien) und r795 (O/E/G/V/K/P/U/Z/C/M/S, 200 Intraday-Strategien).
# Neu: Globex-Nacht (Asien/London/08:30-Daten, Lucid-tauglich: flat vor 16:45), Termin-Tage (FOMC, 1. Freitag, Optionsverfall,
# Feiertage, Monats-/Quartalsende), Wochen-/Monatslevel und -Pivots, Volumenprofil (POC/Value Area), runde Marken (echte Kurse),
# Mikrostruktur (Absorption, Klimax, Fallen), Eroeffnungs-Typen (Dalton), Fibonacci, Tageskontext, Mehrfach-Zeitrahmen-Kombis,
# Divergenzen, Ichimoku, verankerter VWAP, CPR. Alle Positionen spaetestens zum Sitzungsende flat (RTH 16:00, Globex 16:45).
# Quellen-Kuerzel: DAL Dalton (Mind over Markets), LM Lucca/Moench (Pre-FOMC-Drift), CR Crabel, BR Al Brooks, EL Elder,
# QS Quantified Strategies, AL allgemeine Daytrading-Literatur, FU Futures-Foren, TV TradingView-Klassiker, KA Kaufman.
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as swv
import r788_lib as L8
import r795_katalog as K5
from r795_katalog import spec, A, nach, tagnach, bei, wert_bei, orw, fenster_hl, einmal_tag, nbars

K5.SITZ["MNQG"] = (0, 1365)                                                 # Globex-Handelstag 18:00-16:45 NY (Minuten seit 18:00)
SP = L8.SP
CTX = {}
K = []
BIG = 1e12

def reg(i, name, q, tf="5", fr=""):
    def deco(f): K.append((i, name, q, tf, f, fr)); return f
    return deco

# ------------------------------------------------------------------ Kerzen (5/15/30/60 Min RTH, Globex 5 Min)
def baue_bars(voll, markt, tf):
    a, b = K5.SITZ[markt]; k = int(tf)
    V = voll.sort_values("t").reset_index(drop=True)
    S = V[(V.mi >= a) & (V.mi < b)].copy()
    S["day"] = pd.factorize(S.datum)[0]
    if k > 5:
        S["g"] = (S.mi - a) // k
        G = S.groupby(["day", "g"], sort=True)
        S = pd.DataFrame({"t": G.t.first(), "o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last(), "v": G.v.sum(),
                          "datum": G.datum.first(), "off": G.off.last()}).reset_index()
        S["mi"] = a + S.g * k
    n_tag = S.groupby("day").size()
    gut = n_tag[n_tag >= max(1, 60 // k)].index
    S = S[S.day.isin(gut)].reset_index(drop=True)
    S["day"] = pd.factorize(S.datum)[0]
    return S, V
K5.baue_bars = baue_bars

def kontexte(voll):
    off = pd.read_parquet(SP + "r801_nq_offset.parquet")
    voll = voll.merge(off, on="t", how="left"); voll["off"] = voll.off.ffill().fillna(0.0)
    C = {}
    for tf in ("5", "15", "30", "60"):
        X = K5.kontext(voll, "MNQ", tf); C[tf] = X
    G = voll.copy(); G["datum"] = G.datum + pd.to_timedelta((G.mi.values >= 1080).astype(int), unit="D"); G["mi"] = (G.mi.values - 1080) % 1440
    C["G5"] = K5.kontext(G, "MNQG", "5")
    for tf, X in C.items():                                               # Rueckrechnungs-Abstand je Kerze (echter Kurs = Kurs - off)
        S, _ = baue_bars(voll if tf != "G5" else G, "MNQ" if tf != "G5" else "MNQG", tf[-2:] if tf != "G5" else "5")
        X.off = S.off.values.astype(float)
    return C

# ------------------------------------------------------------------ Hilfen
def gm(hhmm): h, m = divmod(hhmm, 100); return (h * 60 + m - 1080) % 1440   # Globex: Minuten seit 18:00
def rm(hhmm): h, m = divmod(hhmm, 100); return h * 60 + m - 570            # RTH: Minuten seit 09:30

def tage(X):
    if not hasattr(X, "_D"):
        g = pd.DataFrame({"day": X.day, "o": X.o, "h": X.h, "l": X.l, "c": X.c, "v": X.v}).groupby("day")
        D = pd.DataFrame({"O": g.o.first(), "H": g.h.max(), "L": g.l.min(), "C": g.c.last(), "V": g.v.sum()})
        D["datum"] = pd.DatetimeIndex(pd.Series(X.datum).groupby(X.day).first().values)
        X._D = D
    return X._D
def hl_bis(X, N):                                                           # Hoch/Tief der Kerzen mit Ende <= N, gueltig ab Kerzenende >= N
    inn = X.te <= N
    H = pd.Series(np.where(inn, X.h, np.nan)).groupby(X.day).transform("max").values
    Lw = pd.Series(np.where(inn, X.l, np.nan)).groupby(X.day).transform("min").values
    ok = X.te >= N; return np.where(ok, H, np.nan), np.where(ok, Lw, np.nan)
def hl_fenster_bis(X, T0, T1):
    inn = (X.te > T0) & (X.te <= T1)
    H = pd.Series(np.where(inn, X.h, np.nan)).groupby(X.day).transform("max").values
    Lw = pd.Series(np.where(inn, X.l, np.nan)).groupby(X.day).transform("min").values
    ok = X.te >= T1; return np.where(ok, H, np.nan), np.where(ok, Lw, np.nan)
def ueber_sma(X, n):                                                        # 1 = Vortagesschluss ueber SMA(n), 0 = darunter, NaN = zu wenig Daten
    D = tage(X); m = D.C.rolling(n).mean(); u = np.where(m.isna(), np.nan, (D.C > m).astype(float))
    return zb(X, pd.Series(u).shift(1).values)
def zb(X, tag): return np.asarray(tag, dtype=float)[X.day]                  # Tageswert -> Kerzen
def zbb(X, tag): return np.asarray(tag, dtype=bool)[X.day]
def eroeff(X, lm, sm):                                                      # Markt zur Eroeffnung der 1. Kerze (Limit-Trick)
    f = X.first; lm = np.asarray(lm, bool); sm = np.asarray(sm, bool)
    return dict(bL=np.where(f & lm, BIG, np.nan), sL=np.where(f & sm & ~lm, -BIG, np.nan))
def sitzung(X, lm, sm, **kw): return spec(X, **eroeff(X, lm, sm), maxtag=1, **kw)
def block(X, t0, t1, lm, sm, **kw):
    e = bei(X, t0); return spec(X, le=e & np.asarray(lm, bool), se=e & np.asarray(sm, bool), tx=bei(X, t1), maxtag=1, **kw)
def kreuz_auf(x, lvl): return (A(x) > A(lvl)) & (nach(x) <= nach(lvl))
def kreuz_ab(x, lvl): return (A(x) < A(lvl)) & (nach(x) >= nach(lvl))
def lauf(X, cond):                                                          # Laenge der aktuellen Serie (im Tag)
    c = np.asarray(cond, bool).astype(int); g = (pd.Series(c) != pd.Series(c).shift()).cumsum().values
    r = pd.Series(c).groupby([X.day, g]).cumsum().values; return np.where(c > 0, r, 0)
def tagmax(X, cond): return pd.Series(np.asarray(cond, bool)).groupby(X.day).cummax().values
def roll(x, n, f="mean"): return getattr(pd.Series(A(x)).rolling(n, min_periods=n), f)().values
def map_tf(Xs, arr, Xd):                                                    # Wert der letzten FERTIGEN Kerze von Xs je Kerze von Xd
    se = Xs.t + Xs.bar * 60; de = Xd.t + Xd.bar * 60
    idx = np.searchsorted(se, de, side="right") - 1
    out = np.full(Xd.n, np.nan); ok = idx >= 0; out[ok] = A(arr)[idx[ok]]; return out
def nach_datum(Xs_tag, Xd):                                                 # Tageswerte (Series mit Datumsindex) -> Kerzen von Xd
    return Xs_tag.reindex(Xd.datum).values.astype(float)

FOMC = pd.DatetimeIndex(sorted({pd.Timestamp(x.strip()) for x in open("fomc_termine.txt") if x.strip() and not x.startswith("#")}))

def kal(X):
    if hasattr(X, "_kal"): return X._kal
    D = tage(X); d = pd.DatetimeIndex(D.datum); dd = d.values.astype("datetime64[D]"); n = len(d)
    nxt = np.r_[dd[1:], dd[-1] + 1]; prv = np.r_[dd[0] - 1, dd[:-1]]
    k = pd.DataFrame(index=D.index)
    vf = np.busday_count(dd, nxt) > 1; vf[-1] = False; nf = np.busday_count(prv, dd) > 1; nf[0] = False
    k["vorfei"] = vf; k["nachfei"] = nf
    k["fomc"] = d.isin(FOMC); k["vorfomc"] = pd.DatetimeIndex(nxt).isin(FOMC); k["nachfomc"] = pd.DatetimeIndex(prv).isin(FOMC)
    k.iloc[-1, k.columns.get_loc("vorfomc")] = False; k.iloc[0, k.columns.get_loc("nachfomc")] = False
    wd = d.weekday.values; dm = d.day.values
    k["opex"] = (wd == 4) & (dm >= 15) & (dm <= 21); k["nfp"] = (wd == 4) & (dm <= 7)
    k["quad"] = k.opex & d.month.isin([3, 6, 9, 12])
    me = pd.DatetimeIndex(nxt).month != d.month; me[-1] = False; ma = pd.DatetimeIndex(prv).month != d.month; ma[0] = False
    k["mende"] = me; k["manf"] = ma; k["qende"] = me & d.month.isin([3, 6, 9, 12])
    k["nachopex"] = np.r_[False, k.opex.values[:-1]]
    w = d.to_period("W-FRI"); ow = pd.Series(k.opex.values).groupby(w.values).transform("max").values.astype(bool)
    wl = pd.Series(ow, index=w).groupby(level=0).first(); k["opexwoche"] = ow
    k["nachopexwoche"] = pd.Series(wl.shift(1).reindex(w).values).fillna(False).values.astype(bool)
    k["wd"] = wd; k["monat"] = d.month.values; k["tag"] = dm
    X._kal = k; return k

def wochen(X):                                                              # Vorwoche/Vormonat, Wochen-/Monatseroeffnung, Montags-Spanne
    if hasattr(X, "_W"): return X._W
    D = tage(X); d = pd.DatetimeIndex(D.datum); w = d.to_period("W-FRI"); m = d.to_period("M")
    W = D.groupby(w.values).agg(H=("H", "max"), L=("L", "min"), C=("C", "last"), O=("O", "first"))
    M = D.groupby(m.values).agg(H=("H", "max"), L=("L", "min"), C=("C", "last"), O=("O", "first"))
    pW, pM, ppW = W.shift(1), M.shift(1), W.shift(2)
    r = pd.DataFrame(index=D.index)
    for c_ in ("H", "L", "C"):
        r["pw" + c_] = pW[c_].reindex(w).values; r["pm" + c_] = pM[c_].reindex(m).values
    r["ppwH"] = ppW.H.reindex(w).values; r["ppwL"] = ppW.L.reindex(w).values
    r["wO"] = W.O.reindex(w).values; r["mO"] = M.O.reindex(m).values
    erst = ~pd.Series(w.values).duplicated().values
    r["moH"] = pd.Series(np.where(erst, D.H.values, np.nan)).groupby(w.values).transform("first").values
    r["moL"] = pd.Series(np.where(erst, D.L.values, np.nan)).groupby(w.values).transform("first").values
    r.loc[erst, ["moH", "moL"]] = np.nan                                    # am Montag selbst noch unbekannt
    r["erst"] = erst; r["wk"] = pd.factorize(w)[0]
    X._W = r; return r

def profil_tag(tp, v, bs):
    b = np.floor(tp / bs).astype(np.int64); u, inv = np.unique(b, return_inverse=True); vol = np.bincount(inv, weights=v)
    ip = int(vol.argmax()); lo = hi = ip; acc = vol[ip]; tot = vol.sum()
    while acc < 0.7 * tot and (lo > 0 or hi < len(u) - 1):
        dn = vol[lo - 1] if lo > 0 else -1.0; up = vol[hi + 1] if hi < len(u) - 1 else -1.0
        if up >= dn: hi += 1; acc += vol[hi]
        else: lo -= 1; acc += vol[lo]
    return (u[ip] + 0.5) * bs, (u[hi] + 1) * bs, u[lo] * bs
def profil(X):                                                              # POC/VAH/VAL je Tag (heute komplett) + entwickelnder POC 10:30/11:00
    if hasattr(X, "_P"): return X._P
    D = tage(X); nD = len(D); tp = (X.h + X.l + X.c) / 3; v = np.where(X.v > 0, X.v, 1.0)
    st = np.r_[0, np.nonzero(np.diff(X.day))[0] + 1]; en = np.r_[st[1:], X.n]
    out = np.full((nD, 5), np.nan)
    for d in range(nD):
        s, e = st[d], en[d]; a = X.atr[s]
        bs = a / 40 if a == a and a > 0 else (X.h[s:e].max() - X.l[s:e].min()) / 40
        if not bs > 0: continue
        out[d, :3] = profil_tag(tp[s:e], v[s:e], bs)
        for j, T in enumerate((60, 90)):
            m = X.te[s:e] <= T
            if m.sum() >= 3: out[d, 3 + j] = profil_tag(tp[s:e][m], v[s:e][m], bs)[0]
    P = pd.DataFrame(out, columns=["POC", "VAH", "VAL", "dP60", "dP90"], index=D.index)
    X._P = P; return P

def ichi(B):
    t = (L8.hh(B.H, 9) + L8.ll(B.L, 9)) / 2; k = (L8.hh(B.H, 26) + L8.ll(B.L, 26)) / 2
    a = ((t + k) / 2).shift(26); b = ((L8.hh(B.H, 52) + L8.ll(B.L, 52)) / 2).shift(26)
    return t.values, k.values, a.values, b.values
def divergenz(X, osc, n=20, m=5):
    lo, hi, o = X.l, X.h, A(osc); N = X.n; bull = np.zeros(N, bool); bear = np.zeros(N, bool)
    if N > n + 1:
        idx = np.arange(n, N); W = swv(lo, n - m)[idx - n]; am = W.argmin(axis=1) + idx - n
        bull[idx] = (lo[idx] < lo[am]) & (o[idx] > o[am])
        W = swv(hi, n - m)[idx - n]; aM = W.argmax(axis=1) + idx - n
        bear[idx] = (hi[idx] > hi[aM]) & (o[idx] < o[aM])
    return bull, bear
def avwap(X, anker):                                                        # verankerter VWAP ab Kerze anker[i] (Index je Kerze)
    tp = (X.h + X.l + X.c) / 3; v = np.where(X.v > 0, X.v, 1.0)
    CS = np.r_[0.0, np.cumsum(tp * v)]; CV = np.r_[0.0, np.cumsum(v)]; a = np.asarray(anker)
    ok = a >= 0; out = np.full(X.n, np.nan); i = np.arange(X.n)
    out[ok] = (CS[i[ok] + 1] - CS[a[ok]]) / (CV[i[ok] + 1] - CV[a[ok]]); return out
def Bx(X): return K5.Bx(X)
def vol20(X): return roll(X.v, 20)
def rng20(X): return roll(X.h - X.l, 20)

# =================================================================== N: Globex-Nacht (Kontext G5, Kosten 1,5 Pkt)
BLOECKE = [(1800, 2000), (2000, 0), (0, 200), (200, 400), (400, 600), (600, 800), (800, 830), (830, 930)]
for j, (a_, b_) in enumerate(BLOECKE):
    def f(X, a_=a_, b_=b_):
        t0, t1 = gm(a_), gm(b_)
        if t0 == 0: return spec(X, **eroeff(X, np.ones(X.n, bool), np.zeros(X.n, bool)), tx=bei(X, t1), maxtag=1)
        return block(X, t0, t1, np.ones(X.n, bool), np.zeros(X.n, bool))
    reg(f"N{j + 1:02d}", f"Nacht-Zeitblock {a_:04d}-{b_:04d} NY long", "QS", "G5", "Sitzungs-Eroeffnungen (r576)" if j in (0, 3) else "")(f)

def rth_tag():
    X5 = CTX["5"]; D = tage(X5); s = pd.Series(D.C.values, index=D.datum); return D, s
def nacht_bed(X):                                                           # RTH-Vortag je Globex-Tag
    D, sC = rth_tag(); r = (sC / sC.shift(1) - 1)
    return nach_datum(r.shift(1), X)
@reg("N09", "Nacht-Drift: long 18:00 -> 09:30", "QS", "G5", "Ueber-Nacht-Halten (r724)")
def _(X): return spec(X, **eroeff(X, np.ones(X.n, bool), np.zeros(X.n, bool)), tx=bei(X, gm(930)), maxtag=1)
for j, (nm, fn) in enumerate((("nach RTH-Minustag", lambda r: r < 0), ("nach RTH-Plustag", lambda r: r > 0), ("nach RTH-Tag < -1 %", lambda r: r < -0.01))):
    def f(X, fn=fn):
        r = nacht_bed(X); return spec(X, **eroeff(X, fn(np.nan_to_num(r, nan=0.0)) & ~np.isnan(r), np.zeros(X.n, bool)), tx=bei(X, gm(930)), maxtag=1)
    reg(f"N{10 + j:02d}", f"Nacht-Drift {nm}: long 18:00 -> 09:30", "QS", "G5")(f)
@reg("N13", "Wochenend-Nacht: Sonntag 18:00 -> Montag 09:30 long", "QS", "G5")
def _(X): mo = X.datum.weekday.values == 0; return spec(X, **eroeff(X, mo, np.zeros(X.n, bool)), tx=bei(X, gm(930)), maxtag=1)
for j, (a_, b_) in enumerate(((200, 300), (300, 400))):
    def mk(art, a_=a_, b_=b_):
        def f(X):
            H, Lw = fenster_hl(X, gm(a_), gm(b_)); ok = X.te < gm(930); H = np.where(ok, H, np.nan); Lw = np.where(ok, Lw, np.nan); M = (H + Lw) / 2; R = H - Lw
            if art == 0: return spec(X, bE=H, sE=Lw, tx=bei(X, gm(930)), maxtag=1)
            if art == 1: return spec(X, bE=H, sE=Lw, stL=Lw, stS=H, tx=bei(X, gm(930)), maxtag=1)
            return spec(X, sL=H, bL=Lw, stS=H + 0.5 * R, stL=Lw - 0.5 * R, tpS=M, tpL=M, tx=bei(X, gm(930)), maxtag=1)
        return f
    for k_, nm in enumerate(("folgen ohne Stop", "folgen, Stop Gegenseite", "dagegen (Limit), Ziel Mitte")):
        reg(f"N{14 + 3 * j + k_:02d}", f"London-Spanne {a_:04d}-{b_:04d} Ausbruch {nm}, raus 09:30", "FU", "G5", "Sitzungs-Eroeffnungen (r576)")(mk(k_))
def asien(X):
    H, Lw = fenster_hl(X, 0, gm(200)); ok = X.te < gm(930); return np.where(ok, H, np.nan), np.where(ok, Lw, np.nan)
@reg("N20", "Asien-Spanne (18:00-02:00) Ausbruch folgen, Stop Mitte, raus 09:30", "FU", "G5", "Sitzungs-Eroeffnungen (r576)")
def _(X): H, Lw = asien(X); M = (H + Lw) / 2; return spec(X, bE=H, sE=Lw, stL=M, stS=M, tx=bei(X, gm(930)), maxtag=1)
@reg("N21", "Asien-Spanne Ausbruch dagegen (Limit), Ziel Mitte, Stop 0,5 Spanne", "FU", "G5")
def _(X): H, Lw = asien(X); M = (H + Lw) / 2; R = H - Lw; return spec(X, sL=H, bL=Lw, stS=H + 0.5 * R, stL=Lw - 0.5 * R, tpS=M, tpL=M, tx=bei(X, gm(930)), maxtag=1)
@reg("N22", "Schmale Asien-Spanne (< 0,25 ATR) -> Ausbruch folgen bis 11:00", "FU", "G5")
def _(X):
    H, Lw = fenster_hl(X, 0, gm(200)); ok = ((H - Lw) < 0.25 * X.atr) & (X.te < gm(1100))
    return spec(X, bE=np.where(ok, H, np.nan), sE=np.where(ok, Lw, np.nan), stL=Lw, stS=H, tx=bei(X, gm(1100)), maxtag=1)
@reg("N23", "Asien-Spanne Ausbruch folgen, Ziel 1x Spanne, Stop Gegenseite", "FU", "G5")
def _(X): H, Lw = asien(X); R = H - Lw; return spec(X, bE=H, sE=Lw, stL=Lw, stS=H, tpL=H + R, tpS=Lw - R, tx=bei(X, gm(930)), maxtag=1)
def k830(X):
    s = bei(X, gm(835)); return s, s & (X.c > X.o), s & (X.c < X.o)
for j, (t1, nm) in enumerate(((930, "09:30"), (1030, "10:30"), (1600, "16:00"))):
    def f(X, t1=t1): s, u, d = k830(X); return spec(X, le=u, se=d, tx=bei(X, gm(t1)), maxtag=1)
    reg(f"N{24 + j:02d}", f"08:30-Daten-Kerze folgen bis {nm}", "FU", "G5")(f)
@reg("N27", "08:30-Daten-Kerze dagegen bis 09:30", "FU", "G5")
def _(X): s, u, d = k830(X); return spec(X, le=d, se=u, tx=bei(X, gm(930)), maxtag=1)
@reg("N28", "08:30-Daten-Kerze > 0,1 ATR folgen bis 09:30", "FU", "G5")
def _(X): s, u, d = k830(X); g = (X.h - X.l) > 0.1 * X.atr; return spec(X, le=u & g, se=d & g, tx=bei(X, gm(930)), maxtag=1)
@reg("N29", "08:30-Kerze am 1. Freitag (Arbeitsmarktbericht-Ersatz) folgen bis 09:30", "FU", "G5", "NFP (r1/r201)")
def _(X):
    s, u, d = k830(X); fr = (X.datum.weekday.values == 4) & (X.datum.day.values <= 7)
    return spec(X, le=u & fr, se=d & fr, tx=bei(X, gm(930)), maxtag=1)
@reg("N30", "09:30 ueber/unter Globex-VWAP (seit 18:00) -> folgen bis 10:30", "AL", "G5")
def _(X): s = bei(X, gm(930)); return spec(X, le=s & (X.c > X.vwap), se=s & (X.c < X.vwap), tx=bei(X, gm(1030)), maxtag=1)
@reg("N31", "09:30 ueber/unter Globex-VWAP -> dagegen bis 10:30", "AL", "G5")
def _(X): s = bei(X, gm(930)); return spec(X, le=s & (X.c < X.vwap), se=s & (X.c > X.vwap), tx=bei(X, gm(1030)), maxtag=1)
def sonntag(X):
    mo = X.datum.weekday.values == 0; pc = zb(X, tage(X).C.shift(1).values); gap = X.dO - pc
    return mo & X.first, gap, pc
@reg("N32", "Sonntags-Luecke (> 0,1 ATR) folgen bis 02:00", "FU", "G5")
def _(X): e, gap, pc = sonntag(X); g = np.abs(gap) > 0.1 * X.atr; return spec(X, le=e & g & (gap > 0), se=e & g & (gap < 0), tx=bei(X, gm(200)), maxtag=1)
@reg("N33", "Sonntags-Luecke (> 0,1 ATR) schliessen, Ziel Freitagsschluss, raus 02:00", "FU", "G5")
def _(X): e, gap, pc = sonntag(X); g = np.abs(gap) > 0.1 * X.atr; return spec(X, le=e & g & (gap < 0), se=e & g & (gap > 0), tpL=pc, tpS=pc, tx=bei(X, gm(200)), maxtag=1)
def letzte_rth_stunde(X): return wert_bei(X, X.c, gm(1600)) - wert_bei(X, X.c, gm(1500))
@reg("N34", "Nach RTH-Schluss 16:00-16:40: Richtung der letzten RTH-Stunde folgen", "AL", "G5")
def _(X): s = bei(X, gm(1600)); r = letzte_rth_stunde(X); return spec(X, le=s & (r > 0), se=s & (r < 0), maxtag=1)
@reg("N35", "Nach RTH-Schluss 16:00-16:40: gegen die letzte RTH-Stunde", "AL", "G5")
def _(X): s = bei(X, gm(1600)); r = letzte_rth_stunde(X); return spec(X, le=s & (r < 0), se=s & (r > 0), maxtag=1)
@reg("N36", "Overnight-Mitte (18:00-09:30) als Magnet: 09:30 > 0,5 ATR entfernt -> zurueck, raus 12:00", "DAL", "G5")
def _(X):
    H, Lw = fenster_hl(X, 0, gm(930)); M = (H + Lw) / 2; s = bei(X, gm(935))
    return spec(X, le=s & (X.c < M - 0.5 * X.atr), se=s & (X.c > M + 0.5 * X.atr), tpL=M, tpS=M, tx=bei(X, gm(1200)), maxtag=1)
@reg("N37", "London-Eroeffnung 03:00-03:30 Richtung folgen bis 09:30", "FU", "G5", "Sitzungs-Eroeffnungen (r576)")
def _(X):
    s = bei(X, gm(330)); r = X.c - wert_bei(X, X.c, gm(300)); return spec(X, le=s & (r > 0), se=s & (r < 0), tx=bei(X, gm(930)), maxtag=1)

# =================================================================== E: Termin-Tage (RTH 5 Min)
def kb(X, name): return zbb(X, kal(X)[name].values)
@reg("E01", "FOMC-Tag: long Eroeffnung -> 14:00 (Pre-FOMC-Drift)", "LM", "5", "FOMC (r668)")
def _(X): f = kb(X, "fomc"); return spec(X, **eroeff(X, f, np.zeros(X.n, bool)), tx=bei(X, rm(1400)), maxtag=1)
@reg("E02", "Vortag FOMC: long 14:00 -> Schluss", "LM", "5", "FOMC (r668)")
def _(X): return block(X, rm(1400), 10 ** 6, kb(X, "vorfomc"), np.zeros(X.n, bool))
def fomc_k(X, T):
    f = kb(X, "fomc"); s = bei(X, T) & f; r = X.c - wert_bei(X, X.c, rm(1400)); return s, r
for j, (T, nm, mit) in enumerate(((rm(1405), "14:00-Kerze", 1), (rm(1405), "14:00-Kerze", -1), (rm(1430), "14:00-14:30", 1), (rm(1430), "14:00-14:30", -1))):
    def f(X, T=T, mit=mit): s, r = fomc_k(X, T); return spec(X, le=s & (mit * r > 0), se=s & (mit * r < 0), maxtag=1)
    reg(f"E{3 + j:02d}", f"FOMC: {nm} {'folgen' if mit > 0 else 'dagegen'} bis Schluss", "FU", "5", "FOMC (r668)")(f)
def fomc_nachmittag(X):
    D = tage(X); f = kal(X).fomc.values
    p14 = pd.Series(np.where(bei(X, rm(1400)), X.c, np.nan)).groupby(X.day).max().reindex(D.index).values
    r = np.where(f, D.C.values - p14, np.nan); return zb(X, pd.Series(r).shift(1).values)
@reg("E07", "Tag nach FOMC: Richtung des FOMC-Nachmittags folgen (Sitzung)", "FU", "5", "FOMC (r668)")
def _(X): r = fomc_nachmittag(X); return sitzung(X, r > 0, r < 0)
@reg("E08", "Tag nach FOMC: gegen den FOMC-Nachmittag (Sitzung)", "FU", "5", "FOMC (r668)")
def _(X): r = fomc_nachmittag(X); return sitzung(X, r < 0, r > 0)
@reg("E09", "FOMC-Tag: ORB 30 folgen, Stop Gegenseite, raus 13:55", "FU", "5", "FOMC (r668)")
def _(X):
    H, Lw = orw(X, 30); f = kb(X, "fomc") & (X.te < rm(1355)); return spec(X, bE=np.where(f, H, np.nan), sE=np.where(f, Lw, np.nan), stL=Lw, stS=H, tx=bei(X, rm(1355)), maxtag=1)
@reg("E10", "FOMC-Tag ab 14:30: VWAP-2-Sigma-Rueckkehr", "AL", "5", "FOMC (r668)")
def _(X):
    f = kb(X, "fomc") & (X.te > rm(1430)) & ~X.first; u = nach(X.vwap + 2 * X.vsd); d = nach(X.vwap - 2 * X.vsd)
    return spec(X, sL=np.where(f, u, np.nan), bL=np.where(f, d, np.nan), tpS=X.vwap, tpL=X.vwap, maxtag=1)
@reg("E11", "FOMC-Tag: Spanne 14:00-14:30 Ausbruch folgen, Stop Gegenseite", "FU", "5", "FOMC (r668)")
def _(X):
    H, Lw = fenster_hl(X, rm(1400), rm(1430)); f = kb(X, "fomc"); return spec(X, bE=np.where(f, H, np.nan), sE=np.where(f, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("E12", "1. Freitag (Arbeitsmarktbericht-Ersatz): ORB 30 folgen, Stop Gegenseite", "FU", "5", "NFP (r1/r201)")
def _(X): H, Lw = orw(X, 30); f = kb(X, "nfp"); return spec(X, bE=np.where(f, H, np.nan), sE=np.where(f, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("E13", "1. Freitag: erste 30 Min dagegen bis Schluss", "FU", "5", "NFP (r1/r201)")
def _(X): s = bei(X, 30) & kb(X, "nfp"); r = X.c - X.dO; return spec(X, le=s & (r < 0), se=s & (r > 0), maxtag=1)
@reg("E14", "1. Freitag: long Sitzung", "QS", "5")
def _(X): return sitzung(X, kb(X, "nfp"), np.zeros(X.n, bool))
@reg("E15", "Optionsverfall-Freitag: long Sitzung", "QS", "5")
def _(X): return sitzung(X, kb(X, "opex"), np.zeros(X.n, bool))
@reg("E16", "Optionsverfall-Freitag: VWAP-1,5-Sigma-Rueckkehr (Pinning)", "FU", "5")
def _(X):
    f = kb(X, "opex") & (X.te > 30) & ~X.first; u = nach(X.vwap + 1.5 * X.vsd); d = nach(X.vwap - 1.5 * X.vsd)
    return spec(X, sL=np.where(f, u, np.nan), bL=np.where(f, d, np.nan), tpS=X.vwap, tpL=X.vwap, maxtag=2)
@reg("E17", "Optionsverfall-Freitag: ORB-30-Rand dagegen (Limit), Ziel Mitte", "FU", "5")
def _(X):
    H, Lw = orw(X, 30); f = kb(X, "opex"); M = (H + Lw) / 2; R = H - Lw
    return spec(X, sL=np.where(f, H, np.nan), bL=np.where(f, Lw, np.nan), stS=H + 0.5 * R, stL=Lw - 0.5 * R, tpS=M, tpL=M, maxtag=1)
@reg("E18", "Montag nach Optionsverfall: long Sitzung", "QS", "5")
def _(X): return sitzung(X, kb(X, "nachopex"), np.zeros(X.n, bool))
@reg("E19", "Hexensabbat (Quartals-Verfall): letzte Stunde gegen die Tagesrichtung", "FU", "5")
def _(X): s = bei(X, rm(1500)) & kb(X, "quad"); r = X.c - X.dO; return spec(X, le=s & (r < 0), se=s & (r > 0), maxtag=1)
@reg("E20", "Verfallswoche: long Sitzung (Mo-Fr)", "QS", "5")
def _(X): return sitzung(X, kb(X, "opexwoche"), np.zeros(X.n, bool))
@reg("E21", "Woche nach Verfall: short Sitzung (Mo-Fr)", "QS", "5")
def _(X): return sitzung(X, np.zeros(X.n, bool), kb(X, "nachopexwoche"))
@reg("E22", "Vor Feiertag: long Sitzung", "QS", "5")
def _(X): return sitzung(X, kb(X, "vorfei"), np.zeros(X.n, bool))
@reg("E23", "Vor Feiertag: long ab 12:00 bis Schluss", "QS", "5")
def _(X): return block(X, rm(1200), 10 ** 6, kb(X, "vorfei"), np.zeros(X.n, bool))
@reg("E24", "Nach Feiertag: long Sitzung", "QS", "5")
def _(X): return sitzung(X, kb(X, "nachfei"), np.zeros(X.n, bool))
@reg("E25", "Nach Feiertag: ORB 30 folgen, Stop Gegenseite", "AL", "5")
def _(X): H, Lw = orw(X, 30); f = kb(X, "nachfei"); return spec(X, bE=np.where(f, H, np.nan), sE=np.where(f, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("E26", "Monatsletzter: letzte Stunde Tagesrichtung folgen", "FU", "5")
def _(X): s = bei(X, rm(1500)) & kb(X, "mende"); r = X.c - X.dO; return spec(X, le=s & (r > 0), se=s & (r < 0), maxtag=1)
@reg("E27", "Monatsletzter: letzte Stunde gegen die Tagesrichtung", "FU", "5")
def _(X): s = bei(X, rm(1500)) & kb(X, "mende"); r = X.c - X.dO; return spec(X, le=s & (r < 0), se=s & (r > 0), maxtag=1)
@reg("E28", "Monatserster: long Eroeffnung -> 11:00", "QS", "5", "Monatswechsel (r795 K23)")
def _(X): f = kb(X, "manf"); return spec(X, **eroeff(X, f, np.zeros(X.n, bool)), tx=bei(X, rm(1100)), maxtag=1)
@reg("E29", "Quartalsende: long Sitzung", "QS", "5")
def _(X): return sitzung(X, kb(X, "qende"), np.zeros(X.n, bool))

# =================================================================== W: Wochen-/Monatslevel (RTH 5 Min)
def wb(X, c_): return zb(X, wochen(X)[c_].values)
def fade_lvl(X, H, Lw, st=0.3, tp=None, ab_=0):
    ok = X.te > ab_; sL = np.where((X.dO < H) & ok, H, np.nan); bL = np.where((X.dO > Lw) & ok, Lw, np.nan)
    kw = dict(sL=sL, bL=bL, stS=H + st * X.atr, stL=Lw - st * X.atr, maxtag=1)
    if tp is not None: kw.update(tpS=tp, tpL=tp)
    return spec(X, **kw)
def folge_lvl(X, H, Lw, st=0.3, stL=None, stS=None, ab_=0):
    ok = X.te > ab_; bE = np.where((X.dO < H) & ok, H, np.nan); sE = np.where((X.dO > Lw) & ok, Lw, np.nan)
    return spec(X, bE=bE, sE=sE, stL=H - st * X.atr if stL is None else stL, stS=Lw + st * X.atr if stS is None else stS, maxtag=1)
@reg("W01", "Vorwochen-Hoch/-Tief erste Beruehrung dagegen, Stop 0,3 ATR", "AL")
def _(X): return fade_lvl(X, wb(X, "pwH"), wb(X, "pwL"))
@reg("W02", "Vorwochen-Hoch/-Tief Ausbruch folgen, Stop 0,3 ATR", "AL")
def _(X): return folge_lvl(X, wb(X, "pwH"), wb(X, "pwL"))
@reg("W03", "Vormonats-Hoch/-Tief erste Beruehrung dagegen, Stop 0,3 ATR", "AL")
def _(X): return fade_lvl(X, wb(X, "pmH"), wb(X, "pmL"))
@reg("W04", "Vormonats-Hoch/-Tief Ausbruch folgen, Stop 0,3 ATR", "AL")
def _(X): return folge_lvl(X, wb(X, "pmH"), wb(X, "pmL"))
def magnet(X, lvl, xa, rueck=True, bis=None):
    ok = X.te <= (X.L // 2 if bis is None else bis); up = ok & (X.c > lvl + xa * X.atr); dn = ok & (X.c < lvl - xa * X.atr)
    if rueck: return spec(X, le=einmal_tag(X, dn), se=einmal_tag(X, up), tpL=lvl, tpS=lvl, maxtag=1)
    return spec(X, le=einmal_tag(X, up), se=einmal_tag(X, dn), maxtag=1)
@reg("W05", "Wocheneroeffnung als Magnet: > 1 ATR entfernt (Vormittag) -> zurueck", "FU")
def _(X): return magnet(X, wb(X, "wO"), 1.0)
@reg("W06", "Wocheneroeffnung: > 1 ATR entfernt (Vormittag) -> folgen bis Schluss", "FU")
def _(X): return magnet(X, wb(X, "wO"), 1.0, rueck=False)
@reg("W07", "Montags-Spanne Ausbruch (Di-Fr) folgen, Stop Mitte", "FU")
def _(X): H, Lw = wb(X, "moH"), wb(X, "moL"); M = (H + Lw) / 2; return folge_lvl(X, H, Lw, stL=M, stS=M)
@reg("W08", "Montags-Spanne (Di-Fr) Rand dagegen, Ziel Mitte", "FU")
def _(X): H, Lw = wb(X, "moH"), wb(X, "moL"); return fade_lvl(X, H, Lw, tp=(H + Lw) / 2)
@reg("W09", "Vorwochen-Schluss als Magnet: > 0,75 ATR entfernt -> zurueck", "FU")
def _(X): return magnet(X, wb(X, "pwC"), 0.75)
@reg("W10", "Monatseroeffnung als Magnet: > 1,5 ATR entfernt -> zurueck", "FU")
def _(X): return magnet(X, wb(X, "mO"), 1.5)
@reg("W11", "Innenwoche (Vorwoche innerhalb Vor-Vorwoche) -> Ausbruch Vorwochen-Spanne folgen", "CR")
def _(X):
    inn = (wb(X, "pwH") < wb(X, "ppwH")) & (wb(X, "pwL") > wb(X, "ppwL")); H = np.where(inn, wb(X, "pwH"), np.nan); Lw = np.where(inn, wb(X, "pwL"), np.nan)
    return folge_lvl(X, H, Lw, st=0.5)
def tag_hl(X, n):
    D = tage(X); return zb(X, D.H.rolling(n).max().shift(1).values), zb(X, D.L.rolling(n).min().shift(1).values)
@reg("W12", "2-Tage-Hoch/-Tief Ausbruch folgen, Stop 0,3 ATR", "AL")
def _(X): H, Lw = tag_hl(X, 2); return folge_lvl(X, H, Lw)
@reg("W13", "2-Tage-Hoch/-Tief erste Beruehrung dagegen, Stop 0,3 ATR", "AL")
def _(X): H, Lw = tag_hl(X, 2); return fade_lvl(X, H, Lw)
@reg("W14", "20-Tage-Hoch/-Tief Ausbruch intraday folgen, Stop 0,5 ATR", "AL")
def _(X): H, Lw = tag_hl(X, 20); return folge_lvl(X, H, Lw, st=0.5)
@reg("W15", "20-Tage-Hoch/-Tief erste Beruehrung dagegen, Stop 0,3 ATR", "AL")
def _(X): H, Lw = tag_hl(X, 20); return fade_lvl(X, H, Lw)
@reg("W16", "Vortageshoch = Vorwochenhoch (+-0,1 ATR) -> erste Beruehrung dagegen", "FU")
def _(X):
    zH = np.abs(X.pH - wb(X, "pwH")) < 0.1 * X.atr; zL = np.abs(X.pL - wb(X, "pwL")) < 0.1 * X.atr
    return fade_lvl(X, np.where(zH, X.pH, np.nan), np.where(zL, X.pL, np.nan))
def wpiv(X, pre):
    H, Lw, C = wb(X, pre + "H"), wb(X, pre + "L"), wb(X, pre + "C"); P = (H + Lw + C) / 3; return P, 2 * P - Lw, 2 * P - H
@reg("W17", "Wochen-Pivot R1/S1 Abpraller (Limit), Ziel P", "TV")
def _(X): P, R1, S1 = wpiv(X, "pw"); return fade_lvl(X, R1, S1, tp=P)
@reg("W18", "Wochen-Pivot P-Kreuz nach 30 Min folgen bis Schluss", "TV")
def _(X): P, R1, S1 = wpiv(X, "pw"); ok = (X.te > 30) & ~X.first; return spec(X, le=einmal_tag(X, ok & kreuz_auf(X.c, P)), se=einmal_tag(X, ok & kreuz_ab(X.c, P)), maxtag=1)
@reg("W19", "Monats-Pivot R1/S1 Abpraller (Limit), Ziel P", "TV")
def _(X): P, R1, S1 = wpiv(X, "pm"); return fade_lvl(X, R1, S1, tp=P)
@reg("W20", "Di-Fr: Ausbruch der Spanne der ersten Montagsstunde folgen, Stop Mitte", "FU")
def _(X):
    W = wochen(X); H1 = pd.Series(np.where(X.te <= 60, X.h, np.nan)).groupby(X.day).max().values; L1 = pd.Series(np.where(X.te <= 60, X.l, np.nan)).groupby(X.day).min().values
    mh = pd.Series(np.where(W.erst.values, H1, np.nan)).groupby(W.wk.values).transform("first").values
    ml = pd.Series(np.where(W.erst.values, L1, np.nan)).groupby(W.wk.values).transform("first").values
    mh = mh.copy(); ml = ml.copy(); mh[W.erst.values] = np.nan; ml[W.erst.values] = np.nan; H, Lw = zb(X, mh), zb(X, ml); M = (H + Lw) / 2
    return folge_lvl(X, H, Lw, stL=M, stS=M)

# =================================================================== V: Volumenprofil (RTH 5 Min)
def vp(X):
    P = profil(X); pp = P.shift(1); p2 = P.shift(2)
    return zb(X, pp.POC.values), zb(X, pp.VAH.values), zb(X, pp.VAL.values), zb(X, p2.POC.values), zb(X, p2.VAH.values), zb(X, p2.VAL.values)
def regel80(X, n):
    poc, vah, val, *_ = vp(X); inn = (X.c < vah) & (X.c > val); r = lauf(X, inn)
    se = einmal_tag(X, (X.dO > vah) & (r >= n)); le = einmal_tag(X, (X.dO < val) & (r >= n))
    return spec(X, le=le, se=se, tpL=vah, tpS=val, stL=val - 0.25 * X.atr, stS=vah + 0.25 * X.atr, maxtag=1)
@reg("V01", "80-%-Regel: Eroeffnung ausserhalb Vortages-Value-Area, 30 Min wieder drin -> andere Seite", "DAL", "5", "Value Area (r699)")
def _(X): return regel80(X, 6)
@reg("V02", "80-%-Regel schnell: 1 Schluss wieder in der Value Area -> andere Seite", "DAL", "5", "Value Area (r699)")
def _(X): return regel80(X, 1)
@reg("V03", "Eroeffnung in der Value Area: VAH/VAL erste Beruehrung dagegen, Ziel POC", "DAL", "5", "Value Area (r699)")
def _(X):
    poc, vah, val, *_ = vp(X); inn = (X.dO < vah) & (X.dO > val)
    return fade_lvl(X, np.where(inn, vah, np.nan), np.where(inn, val, np.nan), tp=poc)
@reg("V04", "Eroeffnung ausserhalb VA und 60 Min ausserhalb (Akzeptanz) -> folgen bis Schluss", "DAL", "5", "Value Area (r699)")
def _(X):
    poc, vah, val, *_ = vp(X); s = bei(X, 60)
    H60, L60 = hl_bis(X, 60)
    return spec(X, le=s & (X.dO > vah) & (L60 > vah), se=s & (X.dO < val) & (H60 < val), maxtag=1)
@reg("V05", "Vortages-POC als Magnet: > 0,75 ATR entfernt (Vormittag) -> zurueck", "DAL")
def _(X): poc, *_ = vp(X); return magnet(X, poc, 0.75)
@reg("V06", "Unberuehrter POC (Vor-Vortag, gestern nicht gehandelt) innerhalb 1 ATR -> hin, Stop 0,5 ATR", "DAL")
def _(X):
    poc, vah, val, poc2, *_ = vp(X); nackt = (X.pL > poc2) | (X.pH < poc2); nah = np.abs(X.dO - poc2) < X.atr
    lm = nackt & nah & (poc2 > X.dO); sm = nackt & nah & (poc2 < X.dO)
    return sitzung(X, lm, sm, tpL=poc2, tpS=poc2, stL=X.dO - 0.5 * X.atr, stS=X.dO + 0.5 * X.atr)
@reg("V07", "VAH/VAL-Ausbruch folgen, Stop 0,3 ATR", "DAL", "5", "Value Area (r699)")
def _(X): poc, vah, val, *_ = vp(X); return folge_lvl(X, vah + 0.05 * X.atr, val - 0.05 * X.atr)
@reg("V08", "POC-Lage: POC im oberen/unteren Drittel der Vortagesspanne -> long/short Sitzung", "DAL")
def _(X): poc, *_ = vp(X); q = (poc - X.pL) / (X.pH - X.pL); return sitzung(X, q > 2 / 3, q < 1 / 3)
@reg("V09", "11:00 ueber entwickeltem POC und POC steigend (10:30 -> 11:00) -> folgen bis Schluss", "DAL")
def _(X):
    P = profil(X); d60, d90 = zb(X, P.dP60.values), zb(X, P.dP90.values); s = bei(X, 90)
    return spec(X, le=s & (X.c > d90) & (d90 > d60), se=s & (X.c < d90) & (d90 < d60), maxtag=1)
@reg("V10", "Schmale Vortages-Value-Area (< 0,3 ATR) -> ORB 30 folgen", "DAL")
def _(X):
    poc, vah, val, *_ = vp(X); H, Lw = orw(X, 30); ok = (vah - val) < 0.3 * X.atr
    return spec(X, bE=np.where(ok, H, np.nan), sE=np.where(ok, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("V11", "Balance (VA ueberlappt Vor-Vortages-VA > 50 %, Eroeffnung drin) -> VA-Raender dagegen, Ziel POC", "DAL")
def _(X):
    poc, vah, val, poc2, vah2, val2 = vp(X); ov = (np.minimum(vah, vah2) - np.maximum(val, val2)) / (vah - val)
    ok = (ov > 0.5) & (X.dO < vah) & (X.dO > val)
    return fade_lvl(X, np.where(ok, vah, np.nan), np.where(ok, val, np.nan), tp=poc)
@reg("V12", "Schwaches Vortageshoch/-tief (>= 2 Kerzen am Extrem) -> heute dorthin, Stop 0,5 ATR", "DAL")
def _(X):
    D = tage(X); hd, ld = zb(X, D.H.values), zb(X, D.L.values)
    nh = pd.Series((X.h >= hd - 0.02 * X.atr).astype(int)).groupby(X.day).sum().values
    nl = pd.Series((X.l <= ld + 0.02 * X.atr).astype(int)).groupby(X.day).sum().values
    ph = zb(X, pd.Series(nh).shift(1).values) >= 2; pl = zb(X, pd.Series(nl).shift(1).values) >= 2
    lm = ph & ~pl & (X.dO < X.pH); sm = pl & ~ph & (X.dO > X.pL)
    return sitzung(X, lm, sm, tpL=X.pH, tpS=X.pL, stL=X.dO - 0.5 * X.atr, stS=X.dO + 0.5 * X.atr)

# =================================================================== R: runde Marken (echte Kurse, RTH 5 Min)
def runde(X, R, folgen):
    pc = nach(X.c) - nach(X.off); off = X.off
    up = np.ceil(pc / R) * R; dn = np.floor(pc / R) * R; ok = (X.te > 15) & ~X.first & (up != dn)
    up = np.where(ok, up + off, np.nan); dn = np.where(ok, dn + off, np.nan); a = X.atr
    if not folgen: return spec(X, sL=up, bL=dn, stS=up + 0.15 * a, stL=dn - 0.15 * a, tpS=up - 0.3 * a, tpL=dn + 0.3 * a, maxtag=2)
    return spec(X, bE=up + 0.1 * a, sE=dn - 0.1 * a, stL=up - 0.15 * a, stS=dn + 0.15 * a, tpL=up + 0.5 * a, tpS=dn - 0.5 * a, maxtag=2)
for j, (R, fo) in enumerate(((100, 0), (100, 1), (250, 0), (250, 1), (500, 0), (500, 1), (1000, 0))):
    def f(X, R=R, fo=fo): return runde(X, R, fo)
    reg(f"R{j + 1:02d}", f"Runde {R}er-Marke (echter Kurs) {'Durchbruch folgen' if fo else 'Beruehrung dagegen'}, Stop 0,15 ATR", "FU")(f)

# =================================================================== M: Mikrostruktur (5/15 Min)
def nachfolgend(X, arr, n):                                                 # Wert ab der Folgekerze fuer n Kerzen (im Tag)
    s = pd.Series(tagnach(X, arr)); return s.groupby(X.day).ffill(limit=n - 1).values
@reg("M01", "Absorptionskerze (Vol > 1,5x, Spanne < 0,8x) -> Ausbruch folgen, 30 Min", "AL")
def _(X):
    ab_ = (X.v > 1.5 * vol20(X)) & ((X.h - X.l) < 0.8 * rng20(X)); H = nachfolgend(X, np.where(ab_, X.h, np.nan), 6); Lw = nachfolgend(X, np.where(ab_, X.l, np.nan), 6)
    return spec(X, bE=H, sE=Lw, maxtag=3) | {"hold": nbars(X, 30)}
@reg("M02", "Absorptionskerze -> Ausbruch dagegen (Limit), 30 Min", "AL")
def _(X):
    ab_ = (X.v > 1.5 * vol20(X)) & ((X.h - X.l) < 0.8 * rng20(X)); H = nachfolgend(X, np.where(ab_, X.h, np.nan), 6); Lw = nachfolgend(X, np.where(ab_, X.l, np.nan), 6)
    r = rng20(X); return spec(X, sL=H, bL=Lw, stS=H + r, stL=Lw - r, maxtag=3) | {"hold": nbars(X, 30)}
@reg("M03", "Volumen trocknet im Ruecksetzer aus (Trend ueber VWAP) -> folgen, 60 Min", "BR")
def _(X):
    up = (X.c > X.vwap) & (X.vwap > nach(X.vwap, 6)); dn = (X.c < X.vwap) & (X.vwap < nach(X.vwap, 6))
    v1, v2 = nach(X.v), nach(X.v, 2); c1, c2 = nach(X.c), nach(X.c, 2); vt = (X.v < v1) & (v1 < v2) & (X.k >= 3)
    return spec(X, le=up & vt & (X.c < c1) & (c1 < c2), se=dn & vt & (X.c > c1) & (c1 > c2), maxtag=3) | {"hold": nbars(X, 60)}
@reg("M04", "Klimax: Spanne und Volumen im oberen 1 % am neuen Tagesextrem -> dagegen, 30 Min", "AL")
def _(X):
    q_r = pd.Series(X.h - X.l).rolling(500, min_periods=200).quantile(0.99).shift(1).values; q_v = pd.Series(X.v).rolling(500, min_periods=200).quantile(0.99).shift(1).values
    k_ = ((X.h - X.l) > q_r) & (X.v > q_v)
    return spec(X, le=k_ & (X.l <= X.dLr) & ~X.first, se=k_ & (X.h >= X.dHr) & ~X.first, maxtag=2) | {"hold": nbars(X, 30)}
@reg("M05", "NR7-Kerze (5 Min) Ausbruch folgen, 30 Min", "CR")
def _(X):
    r = X.h - X.l; nr = (r <= roll(r, 7, "min")) & (X.k >= 6); H = nachfolgend(X, np.where(nr, X.h, np.nan), 3); Lw = nachfolgend(X, np.where(nr, X.l, np.nan), 3)
    return spec(X, bE=H, sE=Lw, maxtag=3) | {"hold": nbars(X, 30)}
def serie15(X, n=6):
    up = np.ones(X.n, bool); dn = np.ones(X.n, bool)
    for i in range(n): up &= nach(X.c, i) > nach(X.c, i + 1); dn &= nach(X.c, i) < nach(X.c, i + 1)
    return up & (X.k >= n), dn & (X.k >= n)
@reg("M06", "6 hoehere/tiefere Schluesse (15 Min) -> folgen, 60 Min", "AL", "15")
def _(X): u, d = serie15(X); return spec(X, le=u, se=d, maxtag=2) | {"hold": nbars(X, 60)}
@reg("M07", "6 hoehere/tiefere Schluesse (15 Min) -> dagegen, 60 Min", "AL", "15")
def _(X): u, d = serie15(X); return spec(X, le=d, se=u, maxtag=2) | {"hold": nbars(X, 60)}
@reg("M08", "Pin-Bar (15 Min) an VWAP +-1 Sigma -> Umkehr, 60 Min", "AL", "15")
def _(X):
    r = X.h - X.l + 1e-9; body = np.abs(X.c - X.o); uw = X.h - np.maximum(X.c, X.o); lw = np.minimum(X.c, X.o) - X.l
    lp = (lw > 2 * body) & (lw > 0.6 * r) & (X.l <= X.vwap - X.vsd) & (X.c > X.vwap - X.vsd)
    sp = (uw > 2 * body) & (uw > 0.6 * r) & (X.h >= X.vwap + X.vsd) & (X.c < X.vwap + X.vsd)
    return spec(X, le=lp & ~X.first, se=sp & ~X.first, maxtag=2) | {"hold": nbars(X, 60)}
@reg("M09", "Drei-Kerzen-Spiel (grosse Kerze + 2 Innenkerzen) -> Ausbruch in Richtung der grossen Kerze, 30 Min", "AL")
def _(X):
    h2, l2, o2, c2 = nach(X.h, 2), nach(X.l, 2), nach(X.o, 2), nach(X.c, 2); big = (h2 - l2) > 2 * nach(rng20(X), 2)
    inn = (X.h <= h2) & (X.l >= l2) & (nach(X.h) <= h2) & (nach(X.l) >= l2) & (X.k >= 2) & big
    H = nachfolgend(X, np.where(inn & (c2 > o2), h2, np.nan), 3); Lw = nachfolgend(X, np.where(inn & (c2 < o2), l2, np.nan), 3)
    return spec(X, bE=H, sE=Lw, maxtag=3) | {"hold": nbars(X, 30)}
@reg("M10", "Falle: 30-Min-Hoch um < 0,1 ATR ueberschritten, Schluss wieder darunter -> dagegen, Stop Kerzenextrem, 60 Min", "BR")
def _(X):
    hh = roll(nach(X.h), 6, "max"); ll_ = roll(nach(X.l), 6, "min"); ok = X.k >= 6
    se = ok & (X.h > hh) & (X.h < hh + 0.1 * X.atr) & (X.c < hh); le = ok & (X.l < ll_) & (X.l > ll_ - 0.1 * X.atr) & (X.c > ll_)
    return spec(X, le=le, se=se, stL=X.l, stS=X.h, maxtag=3) | {"hold": nbars(X, 60)}

# =================================================================== O: Eroeffnungs-Typen (RTH 5 Min)
@reg("O01", "Eroeffnung am Extrem der ersten 30 Min (+ Schluss obere Haelfte) -> folgen bis Schluss", "DAL")
def _(X):
    H, Lw = hl_bis(X, 30); R = H - Lw; s = bei(X, 30) & (R > 0)
    return spec(X, le=s & (X.dO - Lw <= 0.1 * R) & (X.c > (H + Lw) / 2), se=s & (H - X.dO <= 0.1 * R) & (X.c < (H + Lw) / 2), maxtag=1)
@reg("O02", "Open Drive: erste 30 Min nie zurueck zur Eroeffnung und > 0,3 ATR -> folgen bis Schluss", "DAL")
def _(X):
    H, Lw = hl_fenster_bis(X, 5, 30); s = bei(X, 30)
    return spec(X, le=s & (Lw > X.dO) & (X.c > X.dO + 0.3 * X.atr), se=s & (H < X.dO) & (X.c < X.dO - 0.3 * X.atr), maxtag=1)
@reg("O03", "Open Test Drive: 15 Min eine Seite testen (> 0,1 ATR), durch die Eroeffnung drehen -> folgen", "DAL")
def _(X):
    H, Lw = hl_bis(X, 15); s = bei(X, 15)
    return spec(X, le=s & (X.dO - Lw > 0.1 * X.atr) & (X.c > X.dO), se=s & (H - X.dO > 0.1 * X.atr) & (X.c < X.dO), maxtag=1)
@reg("O04", "Open Rejection Reverse: 15 Min > 0,2 ATR, um 30 Min jenseits der Eroeffnung -> folgen", "DAL")
def _(X):
    c15 = wert_bei(X, X.c, 15); s = bei(X, 30)
    return spec(X, le=s & (c15 < X.dO - 0.2 * X.atr) & (X.c > X.dO), se=s & (c15 > X.dO + 0.2 * X.atr) & (X.c < X.dO), maxtag=1)
def vorboerse(X):
    G = CTX["G5"]; pm = wert_bei(G, G.c, gm(925)) - wert_bei(G, G.c, gm(800))
    s = pd.Series(pm).groupby(G.day).last(); s.index = tage(G).datum.values; return nach_datum(s, X)
@reg("O05", "Vorboersen-Richtung (08:00-09:25 > 0,2 ATR) -> erste Stunde folgen", "FU")
def _(X): pm = vorboerse(X); return spec(X, **eroeff(X, pm > 0.2 * X.atr, pm < -0.2 * X.atr), tx=bei(X, 60), maxtag=1)
@reg("O06", "Vorboersen-Richtung (> 0,2 ATR) -> erste Stunde dagegen", "FU")
def _(X): pm = vorboerse(X); return spec(X, **eroeff(X, pm < -0.2 * X.atr, pm > 0.2 * X.atr), tx=bei(X, 60), maxtag=1)
@reg("O07", "ORB 30 mit VWAP-Filter und Volumen der Ausbruchskerze > 1,5x -> folgen, Stop Gegenseite", "AL", "5", "ORB (r537/r668)")
def _(X):
    H, Lw = orw(X, 30); vv = X.v > 1.5 * vol20(X)
    le = einmal_tag(X, (X.c > H) & (X.c > X.vwap) & vv); se = einmal_tag(X, (X.c < Lw) & (X.c < X.vwap) & vv)
    return spec(X, le=le, se=se, stL=Lw, stS=H, maxtag=1)
for j, (zl, nm) in enumerate(((1, "Ziel 1R"), (2, "Ziel 2R"), (0, "ohne Stop bis Schluss"))):
    def f(X, zl=zl):
        H, Lw = orw(X, 10); R = H - Lw
        if zl == 0: return spec(X, bE=H, sE=Lw, maxtag=1)
        return spec(X, bE=H, sE=Lw, stL=Lw, stS=H, tpL=H + zl * R, tpS=Lw - zl * R, maxtag=1)
    reg(f"O{8 + j:02d}", f"ORB 10 Min Ausbruch, {nm}" + (", Stop Gegenseite" if zl else ""), "CR", "5", "ORB (r537/r668)")(f)
for j, N in enumerate((45, 90)):
    def f(X, N=N): H, Lw = orw(X, N); return spec(X, bE=H, sE=Lw, stL=Lw, stS=H, maxtag=1)
    reg(f"O{11 + j:02d}", f"ORB {N} Min Ausbruch, Stop Gegenseite, raus Schluss", "CR", "5", "ORB (r537/r668)")(f)
@reg("O13", "ORB 15 mit VWAP-Nachziehstop (raus beim Schluss jenseits VWAP)", "ZAR", "5", "ORB (r537/r668)")
def _(X): H, Lw = orw(X, 15); return spec(X, bE=H, sE=Lw, stL=Lw, stS=H, lx=X.c < X.vwap, sx=X.c > X.vwap, maxtag=1)
@reg("O14", "ORB 30 Ausbruch, dann Ruecksetzer zur Spannenmitte (Limit) -> in Ausbruchsrichtung", "AL", "5", "ORB (r537/r668)")
def _(X):
    H, Lw = orw(X, 30); M = (H + Lw) / 2; wu = tagnach(X, tagmax(X, X.c > H)) > 0; wd = tagnach(X, tagmax(X, X.c < Lw)) > 0
    return spec(X, bL=np.where(wu & ~wd, M, np.nan), sL=np.where(wd & ~wu, M, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("O15", "Eroeffnungs-Ruecktest: nach > 0,3 ATR weg (60 Min) zurueck zur Eroeffnung -> alte Richtung", "AL")
def _(X):
    wu = tagnach(X, tagmax(X, (X.h - X.dO > 0.3 * X.atr) & (X.te <= 60))) > 0; wd = tagnach(X, tagmax(X, (X.dO - X.l > 0.3 * X.atr) & (X.te <= 60))) > 0
    ok = X.te <= 120
    return spec(X, bL=np.where(wu & ~wd & ok, X.dO, np.nan), sL=np.where(wd & ~wu & ok, X.dO, np.nan), stL=X.dO - 0.3 * X.atr, stS=X.dO + 0.3 * X.atr, maxtag=1)
@reg("O16", "Halbe Luecke: Luecke > 0,3 ATR, in 30 Min zur Haelfte zu, dann wieder in Lueckenrichtung -> folgen", "FU")
def _(X):
    g = X.gap; H, Lw = hl_bis(X, 30); s = bei(X, 30); half = X.dO - 0.5 * g
    le = s & (g > 0.3 * X.atr) & (Lw <= half) & (X.c > half); se = s & (g < -0.3 * X.atr) & (H >= half) & (X.c < half)
    return spec(X, le=le, se=se, stL=X.pC, stS=X.pC, maxtag=1)
@reg("O17", "Overnight-Inventar: Overnight-Mitte > 0,2 ATR ueber Vortagesschluss -> erste 30 Min dagegen", "DAL")
def _(X): m = (X.onH + X.onL) / 2; return spec(X, **eroeff(X, m < X.pC - 0.2 * X.atr, m > X.pC + 0.2 * X.atr), tx=bei(X, 30), maxtag=1)
@reg("O18", "Spike & Channel: erste 15 Min > 0,4 ATR -> folgen bis Schluss, Stop Eroeffnung", "BR")
def _(X): s = bei(X, 15); r = X.c - X.dO; return spec(X, le=s & (r > 0.4 * X.atr), se=s & (r < -0.4 * X.atr), stL=X.dO, stS=X.dO, maxtag=1)

# =================================================================== F: Fibonacci / Swing
def impuls(X, T, fib, nachT=None):
    H, Lw = orw(X, T); R = H - Lw; cT = wert_bei(X, X.c, T); ok = (R > 0.3 * X.atr) & (X.te > (T if nachT is None else nachT))
    up = ok & (cT >= Lw + 0.8 * R); dn = ok & (cT <= H - 0.8 * R)
    return spec(X, bL=np.where(up, H - fib * R, np.nan), sL=np.where(dn, Lw + fib * R, np.nan), stL=H - 0.786 * R, stS=Lw + 0.786 * R, tpL=H, tpS=Lw, maxtag=1)
for j, fb in enumerate((0.5, 0.618, 0.382)):
    def f(X, fb=fb): return impuls(X, 60, fb)
    reg(f"F{j + 1:02d}", f"Impuls 09:30-10:30 -> Ruecksetzer {fb * 100:.1f} % (Limit), Stop 78,6 %, Ziel Impulsextrem", "AL")(f)
@reg("F04", "Impuls der ersten 2 Stunden -> Ruecksetzer 50 % nach 11:30", "AL")
def _(X): return impuls(X, 120, 0.5)
@reg("F05", "ORB 60 Ausbruch, Ziel 1,272-Erweiterung, Stop Gegenseite", "AL", "5", "ORB (r537/r668)")
def _(X): H, Lw = orw(X, 60); R = H - Lw; return spec(X, bE=H, sE=Lw, stL=Lw, stS=H, tpL=Lw + 1.272 * R, tpS=H - 1.272 * R, maxtag=1)
@reg("F06", "Fraktal-Ausbruch (15 Min) nur in VWAP-Richtung, raus Schluss", "TV", "15", "Fraktal (r788 I16)")
def _(X):
    h2 = nach(X.h, 2); fu = (h2 > nach(X.h, 4)) & (h2 > nach(X.h, 3)) & (h2 > nach(X.h)) & (h2 > X.h) & (X.k >= 4)
    l2 = nach(X.l, 2); fd = (l2 < nach(X.l, 4)) & (l2 < nach(X.l, 3)) & (l2 < nach(X.l)) & (l2 < X.l) & (X.k >= 4)
    H = pd.Series(tagnach(X, np.where(fu, h2, np.nan))).groupby(X.day).ffill().values; Lw = pd.Series(tagnach(X, np.where(fd, l2, np.nan))).groupby(X.day).ffill().values
    ou = nach(X.c) > nach(X.vwap); od = nach(X.c) < nach(X.vwap)
    return spec(X, bE=np.where(ou & ~X.first, H, np.nan), sE=np.where(od & ~X.first, Lw, np.nan), maxtag=1)

# =================================================================== T: Tageskontext (RTH)
@reg("T01", "Europa-Schluss 11:30: Vormittag > 0,5 ATR -> dagegen 11:30-13:30", "FU")
def _(X): r = X.c - X.dO; return block(X, rm(1130), rm(1330), r < -0.5 * X.atr, r > 0.5 * X.atr)
@reg("T02", "10:00-Umkehr: 09:30-10:00 > 0,3 ATR -> dagegen 10:00-10:30", "FU")
def _(X): r = X.c - X.dO; return block(X, 30, 60, r < -0.3 * X.atr, r > 0.3 * X.atr)
@reg("T03", "Bewegung 13:30-14:30 folgen bis 15:30", "AL")
def _(X): r = X.c - wert_bei(X, X.c, rm(1330)); return block(X, rm(1430), rm(1530), r > 0, r < 0)
D_ = lambda X: tage(X)
def tagw(X, s): return zb(X, s.shift(1).values)                             # Tages-Series (heute komplett) -> gestern je Kerze
@reg("T04", "Vortag IBS < 0,2 und Luecke abwaerts -> long Sitzung", "QS", "5", "IBS (r788)")
def _(X): return sitzung(X, (X.pIBS < 0.2) & (X.gap < 0), np.zeros(X.n, bool))
@reg("T05", "Vortag < -1,5 % und Eroeffnung tiefer -> long ab 10:00 bis Schluss", "QS")
def _(X): return block(X, 30, 10 ** 6, (X.pRet < -0.015) & (X.gap < 0), np.zeros(X.n, bool))
@reg("T06", "3 Minustage + Eroeffnung unter Vortagestief -> nach 30 Min long, wenn ueber Eroeffnung", "QS")
def _(X):
    D = tage(X); dn3 = (D.C < D.C.shift(1)) & (D.C.shift(1) < D.C.shift(2)) & (D.C.shift(2) < D.C.shift(3))
    return block(X, 30, 10 ** 6, zbb(X, dn3.shift(1).fillna(False).values) & (X.dO < X.pL) & (X.c > X.dO), np.zeros(X.n, bool))
@reg("T07", "Vortag Schluss ueber 5-Tage-Hoch -> heute ORB 30 nur long", "CR")
def _(X):
    D = tage(X); b = D.C > D.H.rolling(5).max().shift(1); H, Lw = orw(X, 30)
    return spec(X, bE=np.where(zbb(X, b.shift(1).fillna(False).values), H, np.nan), stL=Lw, maxtag=1)
@reg("T08", "SMA200-Filter: ORB 30 nur in Richtung des Langfristtrends", "AL", "5", "ORB (r537/r668)")
def _(X):
    up = ueber_sma(X, 200); H, Lw = orw(X, 30)
    return spec(X, bE=np.where(up == 1, H, np.nan), sE=np.where(up == 0, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("T09", "Ueber SMA20: erster Ruecksetzer zum VWAP nach 10:30 -> long, Stop 0,3 ATR (Spiegel)", "AL")
def _(X):
    up = ueber_sma(X, 20); ok = (X.te > 60) & (nach(X.c) > nach(X.vwap)) & ~X.first; ok2 = (X.te > 60) & (nach(X.c) < nach(X.vwap)) & ~X.first
    return spec(X, bL=np.where((up == 1) & ok, nach(X.vwap), np.nan), sL=np.where((up == 0) & ok2, nach(X.vwap), np.nan), stL=X.vwap - 0.3 * X.atr, stS=X.vwap + 0.3 * X.atr, maxtag=1)
@reg("T10", "Abstand zur SMA10 > 2 ATR -> Eroeffnung dagegen bis Schluss", "QS")
def _(X):
    D = tage(X); m = zb(X, D.C.rolling(10).mean().shift(1).values); return sitzung(X, X.dO < m - 2 * X.atr, X.dO > m + 2 * X.atr)
@reg("T11", "Vortag Spanne > 2 ATR mit Schluss am Extrem -> erste Stunde folgen", "AL")
def _(X):
    w = X.pR > 2 * X.atr; return spec(X, **eroeff(X, w & (X.pIBS > 0.8), w & (X.pIBS < 0.2)), tx=bei(X, 60), maxtag=1)
@reg("T12", "Vola-Kontraktion (ATR5 < 0,6 ATR50) -> ORB 15 folgen, Ziel 3R", "CR")
def _(X):
    D = tage(X); R = D.H - D.L; k = zbb(X, ((R.rolling(5).mean() < 0.6 * R.rolling(50).mean()).shift(1)).fillna(False).values); H, Lw = orw(X, 15); RR = H - Lw
    return spec(X, bE=np.where(k, H, np.nan), sE=np.where(k, Lw, np.nan), stL=Lw, stS=H, tpL=H + 3 * RR, tpS=Lw - 3 * RR, maxtag=1)
@reg("T13", "ID/NR7 (Vortag Innentag und NR7) -> ORB 15 folgen bis Schluss", "CR", "5", "NR7 (r795 O18)")
def _(X):
    D = tage(X); R = D.H - D.L; idnr = (D.H < D.H.shift(1)) & (D.L > D.L.shift(1)) & (R == R.rolling(7).min()); H, Lw = orw(X, 15); k = zbb(X, idnr.shift(1).fillna(False).values)
    return spec(X, bE=np.where(k, H, np.nan), sE=np.where(k, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("T14", "Zwei Innentage in Folge -> ORB 30 folgen", "CR")
def _(X):
    D = tage(X); i1 = (D.H < D.H.shift(1)) & (D.L > D.L.shift(1)); ii = i1 & i1.shift(1).fillna(False); H, Lw = orw(X, 30); k = zbb(X, ii.shift(1).fillna(False).values)
    return spec(X, bE=np.where(k, H, np.nan), sE=np.where(k, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("T15", "Vortag IBS > 0,9 und Luecke aufwaerts -> erste Stunde dagegen (Spiegel)", "QS", "5", "IBS (r788)")
def _(X): return spec(X, **eroeff(X, (X.pIBS < 0.1) & (X.gap < 0), (X.pIBS > 0.9) & (X.gap > 0)), tx=bei(X, 60), maxtag=1)
@reg("T16", "Vortag IBS < 0,1 und Luecke abwaerts -> erste Stunde long", "QS", "5", "IBS (r788)")
def _(X): return spec(X, **eroeff(X, (X.pIBS < 0.1) & (X.gap < 0), np.zeros(X.n, bool)), tx=bei(X, 60), maxtag=1)
@reg("T17", "5-Tage-Rendite < -2 Sigma (60 Tage) -> long Sitzung", "QS", "5", "r788 D40")
def _(X):
    D = tage(X); r5 = D.C / D.C.shift(5) - 1; z_ = (r5 - r5.rolling(60).mean()) / r5.rolling(60).std(); return sitzung(X, zb(X, z_.shift(1).values) < -2, np.zeros(X.n, bool))
@reg("T18", "Tagesspanne bis 12:00 > 1,2 ATR -> weitere Ausdehnung nach 12:00 dagegen (Limit), Stop 0,3 ATR", "AL")
def _(X):
    ok = (X.te > rm(1200)) & ((wert_bei(X, X.dHr, rm(1200)) - wert_bei(X, X.dLr, rm(1200))) > 1.2 * X.atr)
    H = np.where(ok, X.dHp + 0.1 * X.atr, np.nan); Lw = np.where(ok, X.dLp - 0.1 * X.atr, np.nan)
    return spec(X, sL=H, bL=Lw, stS=H + 0.3 * X.atr, stL=Lw - 0.3 * X.atr, maxtag=1)
@reg("T19", "Tagestief in den ersten 30 Min und um 11:00 ueber Eroeffnung -> long bis Schluss (Spiegel)", "AL")
def _(X):
    H30, L30 = orw(X, 30); s = bei(X, 90)
    return spec(X, le=s & (X.dLr >= L30) & (X.c > X.dO), se=s & (X.dHr <= H30) & (X.c < X.dO), maxtag=1)
@reg("T20", "Nach 14:00 neues Tagesextrem ohne Fortsetzung (30 Min spaeter wieder drin) -> dagegen bis Schluss", "BR")
def _(X):
    n6 = 6; nh = (X.h > X.dHp) & (X.te > rm(1400)); nl = (X.l < X.dLp) & (X.te > rm(1400))
    hv = nach(np.where(nh, X.dHp, np.nan), n6); lv = nach(np.where(nl, X.dLp, np.nan), n6); same = nach(X.day, n6) == X.day
    se = same & (hv == hv) & (X.c < hv) & (X.dHr <= nach(X.dHr, n6)); le = same & (lv == lv) & (X.c > lv) & (X.dLr >= nach(X.dLr, n6))
    return spec(X, le=einmal_tag(X, le), se=einmal_tag(X, se), maxtag=1)
@reg("T21", "15:00 jenseits VWAP +-2 Sigma -> folgen bis Schluss", "AL")
def _(X): s = bei(X, rm(1500)); return spec(X, le=s & (X.c > X.vwap + 2 * X.vsd), se=s & (X.c < X.vwap - 2 * X.vsd), maxtag=1)
@reg("T22", "Overnight-Extrem = Vortagesextrem (+-0,1 ATR) -> erste Beruehrung dagegen", "FU")
def _(X):
    zH = np.abs(X.onH - X.pH) < 0.1 * X.atr; zL = np.abs(X.onL - X.pL) < 0.1 * X.atr; H = np.maximum(X.onH, X.pH); Lw = np.minimum(X.onL, X.pL)
    return fade_lvl(X, np.where(zH, H, np.nan), np.where(zL, Lw, np.nan))
@reg("T23", "Eroeffnung ueber/unter Vortages-VWAP -> erste Beruehrung des Vortages-VWAP mit dem Trend (Limit)", "AL", "5", "Vortages-VWAP (r795 V15)")
def _(X):
    return spec(X, bL=np.where(X.dO > X.pVW, X.pVW, np.nan), sL=np.where(X.dO < X.pVW, X.pVW, np.nan), stL=X.pVW - 0.3 * X.atr, stS=X.pVW + 0.3 * X.atr, maxtag=1)
@reg("T24", "Eroeffnung am Rand der Vortagesspanne (+-0,1 ATR) -> dagegen bis Schluss", "FU")
def _(X): return sitzung(X, np.abs(X.dO - X.pL) < 0.1 * X.atr, np.abs(X.dO - X.pH) < 0.1 * X.atr)
@reg("T25", "Vortagesmitte erste Beruehrung am Vormittag -> Abpraller (Limit), Stop 0,3 ATR", "AL")
def _(X):
    m = (X.pH + X.pL) / 2; ok = X.te <= X.L // 2
    return spec(X, bL=np.where((X.dO > m) & ok, m, np.nan), sL=np.where((X.dO < m) & ok, m, np.nan), stL=m - 0.3 * X.atr, stS=m + 0.3 * X.atr, maxtag=1)
def letzte_std_vortag(X):
    H = pd.Series(np.where(X.te > X.L - 60, X.h, np.nan)).groupby(X.day).max(); Lw = pd.Series(np.where(X.te > X.L - 60, X.l, np.nan)).groupby(X.day).min()
    return zb(X, H.shift(1).values), zb(X, Lw.shift(1).values)
@reg("T26", "Ausbruch aus der Spanne der letzten Vortagsstunde folgen, Stop 0,3 ATR", "FU")
def _(X): H, Lw = letzte_std_vortag(X); return folge_lvl(X, H, Lw)
@reg("T27", "Spanne der letzten Vortagsstunde: Rand dagegen (Limit), Stop 0,3 ATR", "FU")
def _(X): H, Lw = letzte_std_vortag(X); return fade_lvl(X, H, Lw)
@reg("T28", "Vortag Schluss ueber/unter VWAP -> erste Stunde folgen", "AL")
def _(X): return spec(X, **eroeff(X, X.pC > X.pVW, X.pC < X.pVW), tx=bei(X, 60), maxtag=1)
@reg("T29", "Initial Balance auf 2x ausgedehnt -> dagegen (Limit), Ziel IB-Rand", "DAL", "5", "IB (r795 U)")
def _(X):
    H, Lw = orw(X, 60); R = H - Lw
    return spec(X, sL=H + R, bL=Lw - R, tpS=H, tpL=Lw, stS=H + 1.5 * R, stL=Lw - 1.5 * R, maxtag=1)
@reg("T30", "Montag abwaerts -> Dienstag long Sitzung (Turnaround Tuesday intraday)", "QS", "5", "r788 D03")
def _(X): di = X.datum.weekday.values == 1; return sitzung(X, di & (X.pRet < 0), np.zeros(X.n, bool))
@reg("T31", "Freitag ab 13:00 gegen die Wochenrichtung", "QS")
def _(X):
    fr = X.datum.weekday.values == 4; wo = wb(X, "wO"); s = fr & bei(X, rm(1300))
    return spec(X, le=s & (X.c < wo), se=s & (X.c > wo), maxtag=1)
def erste_stunde_vol(X):
    v1 = pd.Series(np.where(X.te <= 60, X.v, 0.0)).groupby(X.day).sum(); s = v1 / v1.rolling(20).mean().shift(1); return zb(X, s.values)
@reg("T32", "Volumen der ersten Stunde > 1,5x (20 Tage) -> Richtung der ersten Stunde folgen bis Schluss", "AL")
def _(X): q = erste_stunde_vol(X); s = bei(X, 60); r = X.c - X.dO; return spec(X, le=s & (q > 1.5) & (r > 0), se=s & (q > 1.5) & (r < 0), maxtag=1)
@reg("T33", "Volumen der ersten Stunde < 0,7x -> gegen die erste Stunde bis Schluss", "AL")
def _(X): q = erste_stunde_vol(X); s = bei(X, 60); r = X.c - X.dO; return spec(X, le=s & (q < 0.7) & (r < 0), se=s & (q < 0.7) & (r > 0), maxtag=1)
@reg("T34", "Relatives Volumen um 11:00 > 1,5 -> Tagesrichtung folgen bis Schluss", "AL")
def _(X):
    v = pd.Series(np.where(X.te <= 90, X.v, 0.0)).groupby(X.day).sum(); q = zb(X, (v / v.rolling(20).mean().shift(1)).values); s = bei(X, 90); r = X.c - X.dO
    return spec(X, le=s & (q > 1.5) & (r > 0), se=s & (q > 1.5) & (r < 0), maxtag=1)
@reg("T35", "Spanne der ersten Stunde > 0,7 ATR -> ab 10:30 dagegen bis Schluss (Erschoepfung)", "AL")
def _(X): H, Lw = hl_bis(X, 60); s = bei(X, 60); r = X.c - X.dO; w = (H - Lw) > 0.7 * X.atr; return spec(X, le=s & w & (r < 0), se=s & w & (r > 0), maxtag=1)
@reg("T36", "Zwei 30-Min-Kerzen gleicher Richtung -> naechste 30 Min folgen", "AL", "30")
def _(X): u = (X.c > X.o) & (nach(X.c) > nach(X.o)) & (X.k >= 1); d = (X.c < X.o) & (nach(X.c) < nach(X.o)) & (X.k >= 1); return spec(X, le=u, se=d, maxtag=4) | {"hold": 1}
@reg("T37", "Zwei 30-Min-Kerzen gleicher Richtung -> naechste 30 Min dagegen", "AL", "30")
def _(X): u = (X.c > X.o) & (nach(X.c) > nach(X.o)) & (X.k >= 1); d = (X.c < X.o) & (nach(X.c) < nach(X.o)) & (X.k >= 1); return spec(X, le=d, se=u, maxtag=4) | {"hold": 1}
@reg("T38", "60-Min-Kerze schliesst im aeusseren 10 % -> naechste Stunde folgen", "AL", "60")
def _(X): r = X.h - X.l + 1e-9; q = (X.c - X.l) / r; return spec(X, le=q > 0.9, se=q < 0.1, maxtag=3) | {"hold": 1}
@reg("T39", "60-Min-Kerze schliesst im aeusseren 10 % -> naechste Stunde dagegen", "AL", "60")
def _(X): r = X.h - X.l + 1e-9; q = (X.c - X.l) / r; return spec(X, le=q < 0.1, se=q > 0.9, maxtag=3) | {"hold": 1}
@reg("T40", "Winterhalbjahr (Nov-Apr): long Sitzung", "QS", "5", "Halloween (r788 D106)")
def _(X): m = X.datum.month.values; return sitzung(X, (m >= 11) | (m <= 4), np.zeros(X.n, bool))
@reg("T41", "Sommerhalbjahr (Mai-Okt): short Sitzung", "QS")
def _(X): m = X.datum.month.values; return sitzung(X, np.zeros(X.n, bool), (m >= 5) & (m <= 10))
@reg("T42", "Dezember 2. Haelfte: long Sitzung", "QS", "5", "Santa-Rally (r788 D107)")
def _(X): return sitzung(X, (X.datum.month.values == 12) & (X.datum.day.values >= 15), np.zeros(X.n, bool))
@reg("T43", "Doppel-Luecke (heute und gestern in dieselbe Richtung > 0,2 ATR) -> folgen Sitzung", "FU")
def _(X):
    D = tage(X); g = D.O - D.C.shift(1); pg = zb(X, g.shift(1).values); a = X.atr
    return sitzung(X, (X.gap > 0.2 * a) & (pg > 0.2 * a), (X.gap < -0.2 * a) & (pg < -0.2 * a))

# =================================================================== I: Mehrfach-Zeitrahmen, Divergenz, Ichimoku, AVWAP, Pivots
@reg("I01", "Elder Triple Screen: 60-Min-MACD-Histogramm steigend + 15-Min-Stoch < 30 -> long, 60 Min (Spiegel)", "EL", "15")
def _(X):
    X60 = CTX["60"]; m, s = L8.macd(Bx(X60).C); h = (m - s).values; up = map_tf(X60, (h > nach(h)).astype(float), X); K_, _ = L8.stoch(Bx(X)); K_ = K_.values
    return spec(X, le=(up == 1) & (K_ < 30), se=(up == 0) & (K_ > 70), maxtag=2) | {"hold": nbars(X, 60)}
@reg("I02", "Elder Triple Screen wie I01, aber bis Schluss halten", "EL", "15")
def _(X):
    X60 = CTX["60"]; m, s = L8.macd(Bx(X60).C); h = (m - s).values; up = map_tf(X60, (h > nach(h)).astype(float), X); K_, _ = L8.stoch(Bx(X)); K_ = K_.values
    return spec(X, le=(up == 1) & (K_ < 30), se=(up == 0) & (K_ > 70), maxtag=1)
@reg("I03", "60-Min-Supertrend-Richtung + 5-Min-Donchian-10-Ausbruch, 60 Min", "TV")
def _(X):
    X60 = CTX["60"]; st = map_tf(X60, L8.supertrend(Bx(X60)).values, X); H = roll(nach(X.h), 10, "max"); Lw = roll(nach(X.l), 10, "min")
    return spec(X, bE=np.where(st == 1, H, np.nan), sE=np.where(st == -1, Lw, np.nan), maxtag=2) | {"hold": nbars(X, 60)}
@reg("I04", "Tagestrend (ueber SMA50) + 15-Min-MACD-Kreuz in Trendrichtung -> bis Schluss", "AL", "15")
def _(X):
    up = ueber_sma(X, 50); m, s = L8.macd(Bx(X).C)
    return spec(X, le=(up == 1) & kreuz_auf(m.values, s.values) & ~X.first, se=(up == 0) & kreuz_ab(m.values, s.values) & ~X.first, maxtag=1)
@reg("I05", "60-Min-Heikin-Ashi-Farbe + 5-Min-HA-Farbwechsel in diese Richtung, 30 Min", "TV")
def _(X):
    X60 = CTX["60"]; h60 = map_tf(X60, L8.heikin(Bx(X60)).values, X); h5 = L8.heikin(Bx(X)).values; w = h5 != nach(h5)
    return spec(X, le=(h60 == 1) & (h5 == 1) & w, se=(h60 == -1) & (h5 == -1) & w, maxtag=3) | {"hold": nbars(X, 30)}
@reg("I06", "RSI14-Divergenz (30 Min) -> Umkehr, 60 Min", "AL", "30")
def _(X): b, s = divergenz(X, L8.rsi(Bx(X).C, 14).values, 20, 4); return spec(X, le=b, se=s, maxtag=2) | {"hold": 2}
@reg("I07", "MACD-Divergenz (15 Min) -> Umkehr, 60 Min", "AL", "15")
def _(X): m, _ = L8.macd(Bx(X).C); b, s = divergenz(X, m.values, 20, 4); return spec(X, le=b, se=s, maxtag=2) | {"hold": nbars(X, 60)}
@reg("I08", "Stochastik-Divergenz (5 Min) am Tagesextrem -> Umkehr, 30 Min", "AL")
def _(X):
    K_, _ = L8.stoch(Bx(X)); b, s = divergenz(X, K_.values, 24, 6)
    return spec(X, le=b & (X.l <= X.dLr) & ~X.first, se=s & (X.h >= X.dHr) & ~X.first, maxtag=2) | {"hold": nbars(X, 30)}
@reg("I09", "Ichimoku (15 Min): Tenkan/Kijun-Kreuz ueber/unter der Wolke -> folgen, 60 Min", "TV", "15")
def _(X):
    t, k, a, b = ichi(Bx(X)); top = np.maximum(a, b); bot = np.minimum(a, b)
    return spec(X, le=kreuz_auf(t, k) & (X.c > top), se=kreuz_ab(t, k) & (X.c < bot), maxtag=2) | {"hold": nbars(X, 60)}
@reg("I10", "Ichimoku (60 Min): Tenkan/Kijun-Kreuz -> folgen bis Schluss", "TV", "60")
def _(X): t, k, a, b = ichi(Bx(X)); return spec(X, le=kreuz_auf(t, k), se=kreuz_ab(t, k), maxtag=1)
@reg("I11", "Ichimoku (15 Min): Wolkenausbruch -> folgen bis Schluss", "TV", "15")
def _(X): t, k, a, b = ichi(Bx(X)); top = np.maximum(a, b); bot = np.minimum(a, b); return spec(X, le=kreuz_auf(X.c, top), se=kreuz_ab(X.c, bot), maxtag=1)
@reg("I12", "Kaufman-Effizienz (15 Min, 10) > 0,5 -> Richtung folgen, 60 Min", "KA", "15")
def _(X):
    ch = X.c - nach(X.c, 10); vol_ = roll(np.abs(np.diff(np.r_[np.nan, X.c])), 10, "sum"); er = np.abs(ch) / vol_
    return spec(X, le=(er > 0.5) & (ch > 0) & (X.k >= 2), se=(er > 0.5) & (ch < 0) & (X.k >= 2), maxtag=2) | {"hold": nbars(X, 60)}
def anker_vortag(X):
    st = np.r_[0, np.nonzero(np.diff(X.day))[0] + 1]; en = np.r_[st[1:], X.n]; aH = np.full(len(st), -1); aL = np.full(len(st), -1)
    for d in range(1, len(st)):
        s, e = st[d - 1], en[d - 1]; aH[d] = s + int(np.argmax(X.h[s:e])); aL[d] = s + int(np.argmin(X.l[s:e]))
    return avwap(X, aH[X.day]), avwap(X, aL[X.day])
@reg("I13", "Verankerter VWAP vom Vortageshoch/-tief: Kreuz folgen bis Schluss", "AL")
def _(X):
    vH, vL = anker_vortag(X); ok = (X.te > 15) & ~X.first
    return spec(X, le=einmal_tag(X, ok & kreuz_auf(X.c, vH)), se=einmal_tag(X, ok & kreuz_ab(X.c, vL)), maxtag=1)
@reg("I14", "Verankerter VWAP vom Vortageshoch/-tief: Beruehrung dagegen (Limit), 60 Min", "AL")
def _(X):
    vH, vL = anker_vortag(X); h1, l1 = nach(vH), nach(vL); ok = ~X.first
    return spec(X, sL=np.where(ok & (nach(X.c) < h1), h1, np.nan), bL=np.where(ok & (nach(X.c) > l1), l1, np.nan), stS=h1 + 0.2 * X.atr, stL=l1 - 0.2 * X.atr, maxtag=2) | {"hold": nbars(X, 60)}
@reg("I15", "Verankerter VWAP von der Wocheneroeffnung: Kreuz folgen bis Schluss", "AL")
def _(X):
    W = wochen(X); st = np.r_[0, np.nonzero(np.diff(X.day))[0] + 1]; wk = W.wk.values
    first_day = pd.Series(np.arange(len(st))).groupby(wk).transform("first").values; a = st[first_day][X.day]
    v = avwap(X, a); ok = ~X.first & (X.te > 15)
    return spec(X, le=einmal_tag(X, ok & kreuz_auf(X.c, v)), se=einmal_tag(X, ok & kreuz_ab(X.c, v)), maxtag=1)
@reg("I16", "Fibonacci-Pivot R1/S1 (0,382) Abpraller (Limit), Ziel P", "TV", "5", "Pivots (r795 S22)")
def _(X): P = (X.pH + X.pL + X.pC) / 3; R = X.pH - X.pL; return fade_lvl(X, P + 0.382 * R, P - 0.382 * R, tp=P)
def cpr(X):
    P = (X.pH + X.pL + X.pC) / 3; BC = (X.pH + X.pL) / 2; TC = 2 * P - BC; return P, np.maximum(BC, TC), np.minimum(BC, TC)
@reg("I17", "Schmale CPR (< 0,15 ATR) -> ORB 30 folgen (Trendtag)", "TV")
def _(X):
    P, T, B = cpr(X); ok = (T - B) < 0.15 * X.atr; H, Lw = orw(X, 30)
    return spec(X, bE=np.where(ok, H, np.nan), sE=np.where(ok, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("I18", "Eroeffnung ueber/unter der CPR -> folgen Sitzung", "TV")
def _(X): P, T, B = cpr(X); return sitzung(X, X.dO > T, X.dO < B)
