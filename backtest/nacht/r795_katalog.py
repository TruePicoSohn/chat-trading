# r795_katalog: 200 NEUE Intraday-Strategien fuer Futures (MNQ, Micro-Gold), alle spaetestens zum Sitzungsende flat.
# Schwerpunkt Zeit/Sitzung/Tagesstruktur (Eroeffnungsspanne, VWAP, Luecken, Overnight-/Vorboersen-Spanne, Vortageslevel,
# erste/letzte Stunde, Wochentag/Monat, Kerzenmuster an Tagesextremen). Die 66 klassischen Indikator-Strategien aus r788 (I01-I66)
# und die 12 Tages-Stop-Regeln (T01-T12) werden hier NICHT wiederholt. Quellen-Kuerzel: CR = Crabel, LW = L. Williams,
# RAS = L. Raschke, ZAR = Zarattini/Aziz, GHLZ = Gao/Han/Li/Zhou (Market Intraday Momentum), QS = Quantified Strategies,
# DAL = Dalton (Market Profile/IB), TV = TradingView-Klassiker, AL = allgemeine Daytrading-Literatur, FU = Futures-Foren.
import numpy as np, pandas as pd
import r788_lib as L8

SITZ = {"MNQ": (570, 960), "GOLD": (500, 990)}
K = []
def reg(i, name, q, tf="5"):
    def deco(f): K.append((i, name, q, tf, f)); return f
    return deco

# ------------------------------------------------------------------ Kontext
class X_:
    pass

def baue_bars(voll, markt, tf):
    a, b = SITZ[markt]
    V = voll.sort_values("t").reset_index(drop=True)
    S = V[(V.mi >= a) & (V.mi < b)].copy()
    S["day"] = pd.factorize(S.datum)[0]
    if tf == "15":
        S["g"] = (S.mi - a) // 15
        G = S.groupby(["day", "g"], sort=True)
        S = pd.DataFrame({"t": G.t.first(), "o": G.o.first(), "h": G.h.max(), "l": G.l.min(), "c": G.c.last(), "v": G.v.sum(),
                          "datum": G.datum.first()}).reset_index()
        S["mi"] = a + S.g * 15
    n_tag = S.groupby("day").size()
    gut = n_tag[n_tag >= (60 // int(tf))].index
    S = S[S.day.isin(gut)].reset_index(drop=True)
    S["day"] = pd.factorize(S.datum)[0]
    return S, V

def kontext(voll, markt, tf):
    S, V = baue_bars(voll, markt, tf); a, b = SITZ[markt]; bar = int(tf)
    X = X_(); X.markt = markt; X.bar = bar; X.L = b - a; X.n = len(S)
    for k_ in "ohlcv": setattr(X, k_, S[k_].values.astype(float))
    X.O, X.H, X.C, X.V = (pd.Series(getattr(X, k_)) for k_ in "ohcv"); X.L_ = pd.Series(X.l)
    X.day = S.day.values; X.datum = pd.DatetimeIndex(S.datum.values); X.mi = S.mi.values; X.t = S.t.values
    g = S.groupby("day")
    X.k = g.cumcount().values; X.te = X.mi + bar - a
    X.first = X.k == 0; X.last = np.r_[X.day[1:] != X.day[:-1], True]
    X.dO = g.o.transform("first").values
    X.dHr = g.h.cummax().values; X.dLr = g.l.cummin().values
    X.dHp = pd.Series(X.dHr).groupby(X.day).shift(1).values; X.dLp = pd.Series(X.dLr).groupby(X.day).shift(1).values
    tp = (X.h + X.l + X.c) / 3; vv = np.where(X.v > 0, X.v, 1.0)
    cpv = pd.Series(tp * vv).groupby(X.day).cumsum().values; cv = pd.Series(vv).groupby(X.day).cumsum().values
    cp2 = pd.Series(vv * tp * tp).groupby(X.day).cumsum().values
    X.vwap = cpv / cv; X.vsd = np.sqrt(np.maximum(cp2 / cv - X.vwap ** 2, 0)) + 1e-9
    # Tageswerte (aus den Sitzungskerzen) -> Vortage
    D = pd.DataFrame({"O": g.o.first(), "H": g.h.max(), "L": g.l.min(), "C": g.c.last(), "V": g.v.sum(), "fv": g.v.first(),
                      "VW": pd.Series(cpv / cv).groupby(X.day).last(), "datum": g.datum.first()})
    D["R"] = D.H - D.L
    c60 = pd.Series(np.where(X.te <= X.L - 60, X.c, np.nan)).groupby(X.day).last()
    D["lh"] = D.C / c60 - 1                                                  # Rendite der letzten 60 Min
    P = pd.DataFrame({"pH": D.H.shift(1), "pL": D.L.shift(1), "pC": D.C.shift(1), "pO": D.O.shift(1), "pVW": D.VW.shift(1),
                      "atr": D.R.rolling(14).mean().shift(1),
                      "stretch": np.minimum(D.H - D.O, D.O - D.L).rolling(10).mean().shift(1),
                      "nr4": (D.R == D.R.rolling(4).min()).shift(1), "nr7": (D.R == D.R.rolling(7).min()).shift(1),
                      "pIBS": ((D.C - D.L) / D.R.replace(0, np.nan)).shift(1),
                      "dn2": ((D.C < D.C.shift(1)) & (D.C.shift(1) < D.C.shift(2))).shift(1),
                      "up2": ((D.C > D.C.shift(1)) & (D.C.shift(1) > D.C.shift(2))).shift(1),
                      "pRet": (D.C / D.C.shift(1) - 1).shift(1), "pRng": (D.R / D.R.rolling(14).mean().shift(1)).shift(1),
                      "volreg": (D.R.rolling(5).mean() / D.R.rolling(20).mean()).shift(1),
                      "fbV20": D.fv.rolling(20).mean().shift(1), "fv": D.fv, "plh": D.lh.shift(1)})
    for c_ in P.columns: setattr(X, c_, P[c_].values[X.day].astype(float))
    X.pR = X.pH - X.pL; X.gap = X.dO - X.pC
    X.dow = X.datum.weekday.values
    dd = D.datum; per = pd.DatetimeIndex(dd).to_period("M")
    tdm = pd.Series(1, index=D.index).groupby(per.values).cumsum(); tdr = pd.Series(1, index=D.index)[::-1].groupby(per.values[::-1]).cumsum()[::-1]
    X.tdm = tdm.values[X.day]; X.tdr = tdr.values[X.day]
    # Overnight (zwischen zwei Sitzungen) und Vorboerse (90 Min vor Sitzungsbeginn) aus allen Kerzen
    t_all = V.t.values; h_all = V.h.values; l_all = V.l.values
    t0 = g.t.first().values; t1 = g.t.last().values
    onH = np.full(len(t0), np.nan); onL = np.full(len(t0), np.nan); pmH = onH.copy(); pmL = onH.copy()
    i0 = np.searchsorted(t_all, np.r_[t0[0] - 86400, t1[:-1]], side="right"); i1 = np.searchsorted(t_all, t0, side="left")
    j0 = np.searchsorted(t_all, t0 - 90 * 60, side="left")
    for d in range(len(t0)):
        if i1[d] > i0[d]: onH[d] = h_all[i0[d]:i1[d]].max(); onL[d] = l_all[i0[d]:i1[d]].min()
        if i1[d] > j0[d]: pmH[d] = h_all[j0[d]:i1[d]].max(); pmL[d] = l_all[j0[d]:i1[d]].min()
    X.onH, X.onL, X.pmH, X.pmL = onH[X.day], onL[X.day], pmH[X.day], pmL[X.day]
    X.ret0 = X.c / X.dO - 1
    X.batr = L8.atr(Bx(X), 14).values
    return X

class Bx:                                                                   # Adapter fuer r788-Indikatoren
    def __init__(s, X):
        s.O, s.H, s.L, s.C, s.V = X.O, X.H, X.L_, X.C, X.V; s.o, s.h, s.l, s.c, s.v = X.o, X.h, X.l, X.c, X.v

# ------------------------------------------------------------------ Hilfen
def spec(X, **kw):
    n = X.n; z = np.zeros(n, bool); nan = np.full(n, np.nan)
    d = dict(le=z, se=z, bE=nan, sE=nan, bL=nan, sL=nan, lx=z, sx=z, stL=nan, stS=nan, tpL=nan, tpS=nan, tx=z, maxtag=99)
    d.update(kw)
    for k_ in ("le", "se", "lx", "sx", "tx"): d[k_] = np.nan_to_num(np.asarray(d[k_], dtype=float), nan=0.0) != 0
    for k_ in ("bE", "sE", "bL", "sL", "stL", "stS", "tpL", "tpS"): d[k_] = np.asarray(d[k_], dtype=float) * np.ones(n)
    return d
def A(x): return np.asarray(x, dtype=float)
def nach(x, n=1): return pd.Series(A(x)).shift(n).values
def tagnach(X, x, n=1): return pd.Series(A(x)).groupby(X.day).shift(n).values
def bei(X, T):                                                              # erste Kerze des Tages mit Kerzenende >= T Min nach Sitzungsbeginn
    m = X.te >= T; pm = np.r_[False, m[:-1]] & ~X.first; return m & ~pm
def ab(X, T): return X.te >= T
def wert_bei(X, arr, T):                                                    # Wert der Kerze bei T, danach fortgeschrieben (vorher NaN)
    s = pd.Series(np.where(bei(X, T), A(arr), np.nan)).groupby(X.day).ffill().values; return s
def orw(X, N):                                                              # Eroeffnungsspanne der ersten N Minuten, gueltig ab danach
    inn = X.te <= N
    H = pd.Series(np.where(inn, X.h, np.nan)).groupby(X.day).transform("max").values
    Lw = pd.Series(np.where(inn, X.l, np.nan)).groupby(X.day).transform("min").values
    ok = X.te > N; return np.where(ok, H, np.nan), np.where(ok, Lw, np.nan)
def fenster_hl(X, T0, T1):                                                  # Hoch/Tief der Kerzen mit Ende in (T0, T1], gueltig ab T1
    inn = (X.te > T0) & (X.te <= T1)
    H = pd.Series(np.where(inn, X.h, np.nan)).groupby(X.day).transform("max").values
    Lw = pd.Series(np.where(inn, X.l, np.nan)).groupby(X.day).transform("min").values
    ok = X.te > T1; return np.where(ok, H, np.nan), np.where(ok, Lw, np.nan)
def zeitaus(X, T): return bei(X, T)
def einmal_tag(X, sig):                                                     # nur das erste Signal je Tag
    s = A(sig) > 0; c = pd.Series(s.astype(int)).groupby(X.day).cumsum().values; return s & (c == 1)
def nbars(X, mins): return max(1, int(round(mins / X.bar)))
def halte(X, sig_l, sig_s, mins):                                           # Markt-Einstieg, Ausstieg nach mins Minuten (oder Sitzungsende)
    nb = nbars(X, mins); return dict(le=sig_l, se=sig_s, hold=nb)

# ------------------------------------------------------------------ A-D: Eroeffnungsspannen-Ausbruch (ORB)
for j, N in enumerate((5, 15, 30, 60)):
    for s_, stopname in ((0, "ohne Stop"), (1, "Stop Gegenseite")):
        def f(X, N=N, s_=s_):
            H, Lw = orw(X, N)
            return spec(X, bE=H, sE=Lw, stL=Lw if s_ else np.nan, stS=H if s_ else np.nan, maxtag=1)
        reg(f"O{2 * j + s_ + 1:02d}", f"ORB {N} Min Ausbruch, {stopname}, raus Sitzungsende", "CR")(f)
for j, N in enumerate((15, 30)):
    for m_ in (1, 2):
        def f(X, N=N, m_=m_):
            H, Lw = orw(X, N); R = H - Lw
            return spec(X, bE=H, sE=Lw, stL=Lw, stS=H, tpL=H + m_ * R, tpS=Lw - m_ * R, maxtag=1)
        reg(f"O{9 + 2 * j + m_ - 1:02d}", f"ORB {N} Min, Stop Gegenseite, Ziel {m_}x Spanne", "AL")(f)
for j, N in enumerate((15, 30)):
    def f(X, N=N):
        H, Lw = orw(X, N); return spec(X, bE=np.where(X.gap > 0, H, np.nan), sE=np.where(X.gap < 0, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
    reg(f"O{13 + j:02d}", f"ORB {N} Min nur in Lueckenrichtung", "FU")(f)
    def f(X, N=N):
        H, Lw = orw(X, N); return spec(X, bE=np.where(X.gap < 0, H, np.nan), sE=np.where(X.gap > 0, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
    reg(f"O{15 + j:02d}", f"ORB {N} Min nur gegen die Luecke", "FU")(f)
for j, (nm, cond) in enumerate((("NR4-Vortag", lambda X: X.nr4 > 0), ("NR7-Vortag", lambda X: X.nr7 > 0),
                                ("Vortag schmal (< 0,7 ATR)", lambda X: X.pRng < 0.7), ("Vortag breit (> 1,3 ATR)", lambda X: X.pRng > 1.3))):
    def f(X, cond=cond):
        H, Lw = orw(X, 30); c = cond(X); return spec(X, bE=np.where(c, H, np.nan), sE=np.where(c, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
    reg(f"O{17 + j:02d}", f"ORB 30 Min nach {nm}", "CR")(f)

# ------------------------------------------------------------------ E: ORB-Fehlausbruch (Fade)
for j, N in enumerate((15, 30, 60)):
    for t_, zn in ((0, "raus Sitzungsende"), (1, "Ziel Spannenmitte")):
        def f(X, N=N, t_=t_):
            H, Lw = orw(X, N); M = (H + Lw) / 2
            war_h = pd.Series(X.h > H).groupby(X.day).cummax().values; war_l = pd.Series(X.l < Lw).groupby(X.day).cummax().values
            se = war_h & (X.c < H) & (nach(X.c) >= H); le = war_l & (X.c > Lw) & (nach(X.c) <= Lw)
            return spec(X, le=le, se=se, stL=X.dLr, stS=X.dHr, tpL=M if t_ else np.nan, tpS=M if t_ else np.nan, maxtag=1)
        reg(f"E{2 * j + t_ + 1:02d}", f"ORB {N} Min Fehlausbruch zurueck in die Spanne -> Gegenrichtung, {zn}", "RAS")(f)

# ------------------------------------------------------------------ F-H: Luecken
for j, gk in enumerate((0.1, 0.25, 0.5)):
    for t_, zn in ((1, "Ziel Vortagesschluss"), (0, "raus Sitzungsende")):
        def f(X, gk=gk, t_=t_):
            g_ = X.gap / X.atr; e = X.first
            return spec(X, le=e & (g_ < -gk), se=e & (g_ > gk), tpL=X.pC if t_ else np.nan, tpS=X.pC if t_ else np.nan,
                        stL=X.dO - X.atr * 0.5, stS=X.dO + X.atr * 0.5, maxtag=1)
        reg(f"G{2 * j + (1 - t_) + 1:02d}", f"Luecke > {gk} ATR schliessen (Fade nach 1. Kerze), {zn}, Stop 0,5 ATR", "QS")(f)
for j, gk in enumerate((0.25, 0.5, 1.0)):
    def f(X, gk=gk):
        g_ = X.gap / X.atr; e = X.first; return spec(X, le=e & (g_ > gk), se=e & (g_ < -gk), maxtag=1)
    reg(f"G{7 + j:02d}", f"Luecke > {gk} ATR folgen (Gap and Go), raus Sitzungsende", "AL")(f)
@reg("G10", "Luecke + 1. Kerze in Lueckenrichtung -> folgen", "AL")
def _(X): e = X.first; up = X.c > X.o; return spec(X, le=e & (X.gap > 0) & up, se=e & (X.gap < 0) & ~up, maxtag=1)
@reg("G11", "Luecke + 1. Kerze gegen die Luecke -> Luecke schliessen", "AL")
def _(X): e = X.first; up = X.c > X.o; return spec(X, le=e & (X.gap < 0) & up, se=e & (X.gap > 0) & ~up, tpL=X.pC, tpS=X.pC, maxtag=1)
@reg("G12", "Luecke bis 1. Stunde geschlossen -> in Schliessrichtung weiter bis Schluss", "FU")
def _(X):
    zu_up = (X.gap > 0) & (X.dLr <= X.pC); zu_dn = (X.gap < 0) & (X.dHr >= X.pC); e = X.te <= 60
    return spec(X, le=einmal_tag(X, zu_dn & e), se=einmal_tag(X, zu_up & e), maxtag=1)
@reg("G13", "Luecke um 11 Uhr (90 Min) noch offen -> in Lueckenrichtung bis Schluss", "FU")
def _(X):
    b = bei(X, 90); offen_up = (X.gap > 0) & (X.dLr > X.pC); offen_dn = (X.gap < 0) & (X.dHr < X.pC)
    return spec(X, le=b & offen_up, se=b & offen_dn, maxtag=1)

# ------------------------------------------------------------------ I-J: VWAP
for j, kk in enumerate((1.0, 1.5, 2.0, 2.5)):
    def f(X, kk=kk):
        lo = X.vwap - kk * X.vsd; hi = X.vwap + kk * X.vsd; ok = X.te > 30
        return spec(X, le=ok & (X.c < lo), se=ok & (X.c > hi), lx=X.c >= X.vwap, sx=X.c <= X.vwap)
    reg(f"V{j + 1:02d}", f"VWAP-Band {kk} Sigma Rueckkehr zum VWAP", "AL")(f)
for j, kk in enumerate((1.5, 2.0)):
    def f(X, kk=kk):
        lo = X.vwap - kk * X.vsd; hi = X.vwap + kk * X.vsd; tr = X.c > X.dO; ok = X.te > 30
        return spec(X, le=ok & (X.c < lo) & tr, se=ok & (X.c > hi) & ~tr, lx=X.c >= X.vwap, sx=X.c <= X.vwap)
    reg(f"V{5 + j:02d}", f"VWAP-Band {kk} Sigma Rueckkehr nur mit Tagestrend (ueber/unter Eroeffnung)", "AL")(f)
for j, kk in enumerate((1.5, 2.0)):
    def f(X, kk=kk):
        lo = X.vwap - kk * X.vsd; hi = X.vwap + kk * X.vsd; ok = X.te > 90
        return spec(X, le=ok & (X.c < lo), se=ok & (X.c > hi), lx=X.c >= X.vwap, sx=X.c <= X.vwap)
    reg(f"V{7 + j:02d}", f"VWAP-Band {kk} Sigma Rueckkehr erst nach 90 Min", "AL")(f)
@reg("V09", "VWAP-Kreuz folgen (ab 30 Min), raus beim Gegenkreuz", "TV")
def _(X):
    ok = X.te > 30; up = (X.c > X.vwap) & (nach(X.c) <= nach(X.vwap)); dn = (X.c < X.vwap) & (nach(X.c) >= nach(X.vwap))
    return spec(X, le=ok & up & ~X.first, se=ok & dn & ~X.first, lx=dn, sx=up)
@reg("V10", "Erstes VWAP-Kreuz nach 60 Min folgen, raus Sitzungsende", "TV")
def _(X):
    ok = X.te > 60; up = (X.c > X.vwap) & (nach(X.c) <= nach(X.vwap)) & ~X.first; dn = (X.c < X.vwap) & (nach(X.c) >= nach(X.vwap)) & ~X.first
    return spec(X, le=ok & up, se=ok & dn, maxtag=1)
@reg("V11", "Ueber VWAP und VWAP steigend (6 Kerzen) -> long, raus unter VWAP", "TV")
def _(X):
    s = X.vwap - tagnach(X, X.vwap, nbars(X, 30)); ok = X.te > 30
    return spec(X, le=ok & (X.c > X.vwap) & (s > 0), se=ok & (X.c < X.vwap) & (s < 0), lx=X.c < X.vwap, sx=X.c > X.vwap)
@reg("V12", "Nach 60 Min ueber VWAP + VWAP hoeher als bei 30 Min -> long bis Schluss (Spiegel short)", "TV")
def _(X):
    b = bei(X, 60); v30 = wert_bei(X, X.vwap, 30)
    return spec(X, le=b & (X.c > X.vwap) & (X.vwap > v30), se=b & (X.c < X.vwap) & (X.vwap < v30), maxtag=1)
@reg("V13", "Beruehrung VWAP +-2 Sigma und Schluss wieder innerhalb -> zum VWAP", "AL")
def _(X):
    lo = X.vwap - 2 * X.vsd; hi = X.vwap + 2 * X.vsd; ok = X.te > 30
    return spec(X, le=ok & (X.l < lo) & (X.c > lo), se=ok & (X.h > hi) & (X.c < hi), lx=X.c >= X.vwap, sx=X.c <= X.vwap)
@reg("V14", "Schluss ueber VWAP + 1 Sigma mit Schwung -> folgen, raus unter VWAP", "AL")
def _(X):
    hi = X.vwap + X.vsd; lo = X.vwap - X.vsd; ok = X.te > 30
    return spec(X, le=ok & (X.c > hi) & (nach(X.c) <= nach(hi)), se=ok & (X.c < lo) & (nach(X.c) >= nach(lo)), lx=X.c < X.vwap, sx=X.c > X.vwap)
@reg("V15", "Kreuz durch den VORTAGES-VWAP folgen, raus Sitzungsende", "FU")
def _(X):
    up = (X.c > X.pVW) & (nach(X.c) <= X.pVW) & ~X.first; dn = (X.c < X.pVW) & (nach(X.c) >= X.pVW) & ~X.first
    return spec(X, le=up, se=dn, maxtag=1)

# ------------------------------------------------------------------ K-M: Tagesabschnitte (Gao et al. u. a.)
def m_wins(X, T0, T1, sig, fade=False):
    s = np.sign(np.nan_to_num(sig)); s = -s if fade else s; b = bei(X, T0); return spec(X, le=b & (s > 0), se=b & (s < 0), tx=bei(X, T1), maxtag=1)
@reg("K01", "Erste 30 Min Richtung -> letzte 30 Min handeln", "GHLZ")
def _(X): return m_wins(X, X.L - 30, X.L, wert_bei(X, X.ret0, 30))
@reg("K02", "Luecke + erste 30 Min Richtung -> letzte 30 Min handeln", "GHLZ")
def _(X): return m_wins(X, X.L - 30, X.L, wert_bei(X, X.c / X.pC - 1, 30))
@reg("K03", "Erste 60 Min Richtung -> letzte 60 Min handeln", "GHLZ")
def _(X): return m_wins(X, X.L - 60, X.L, wert_bei(X, X.ret0, 60))
@reg("K04", "Vorletzte 30 Min Richtung -> letzte 30 Min handeln", "GHLZ")
def _(X):
    r = wert_bei(X, X.c, X.L - 30) / wert_bei(X, X.c, X.L - 60) - 1; return m_wins(X, X.L - 30, X.L, r)
@reg("K05", "Erste 30 Min > 0,25 ATR -> letzte 30 Min in diese Richtung", "GHLZ")
def _(X): r = wert_bei(X, X.c - X.dO, 30); return m_wins(X, X.L - 30, X.L, np.where(np.abs(r) > 0.25 * X.atr, r, 0))
@reg("K06", "Erste 30 Min Richtung -> letzte 30 Min GEGEN", "GHLZ")
def _(X): return m_wins(X, X.L - 30, X.L, wert_bei(X, X.ret0, 30), fade=True)
@reg("K07", "Vormittag (bis Mitte der Sitzung) folgen -> Nachmittag in diese Richtung", "AL")
def _(X): T = X.L // 2; return m_wins(X, T, X.L, wert_bei(X, X.ret0, T))
@reg("K08", "Vormittag -> Nachmittag GEGEN", "AL")
def _(X): T = X.L // 2; return m_wins(X, T, X.L, wert_bei(X, X.ret0, T), fade=True)
for j, xa in enumerate((0.5, 0.8)):
    def f(X, xa=xa):
        T0 = int(X.L * 0.4); T1 = int(X.L * 0.7); r = wert_bei(X, X.c - X.dO, T0)
        return m_wins(X, T0, T1, np.where(np.abs(r) > xa * X.atr, r, 0), fade=True)
    reg(f"K{9 + j:02d}", f"Mittagsumkehr: Vormittagsbewegung > {xa} ATR -> 40-70 % der Sitzung dagegen", "AL")(f)
for j in range(6):
    def f(X, j=j):
        T0 = int(X.L * j / 6); T1 = int(X.L * (j + 1) / 6)
        b = bei(X, T0) if j > 0 else X.first
        return spec(X, le=b, tx=bei(X, T1), maxtag=1)
    reg(f"K{11 + j:02d}", f"Tageszeit-Block {j + 1}/6 long (Zeitfenster-Effekt)", "QS")(f)
for j, wd in enumerate(("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag")):
    def f(X, j=j): return spec(X, le=X.first & (X.dow == j), maxtag=1)
    reg(f"K{17 + j:02d}", f"{wd}: long von der 1. Kerze bis Schluss", "QS")(f)
@reg("K22", "Letzter Handelstag des Monats: long Sitzung", "QS")
def _(X): return spec(X, le=X.first & (X.tdr == 1), maxtag=1)
@reg("K23", "Erste 2 Handelstage des Monats: long Sitzung", "QS")
def _(X): return spec(X, le=X.first & (X.tdm <= 2), maxtag=1)
@reg("K24", "Monatsmitte (Handelstag 9-13): short Sitzung", "QS")
def _(X): return spec(X, se=X.first & (X.tdm >= 9) & (X.tdm <= 13), maxtag=1)

# ------------------------------------------------------------------ Q-T: Vortageslevel, Overnight, Vorboerse
@reg("P01", "Erste Beruehrung Vortageshoch/-tief: Gegenhandel (Limit), Stop 0,3 ATR, raus Schluss", "AL")
def _(X):
    ok = X.dO < X.pH; ok2 = X.dO > X.pL
    return spec(X, sL=np.where(ok, X.pH, np.nan), bL=np.where(ok2, X.pL, np.nan), stS=X.pH + 0.3 * X.atr, stL=X.pL - 0.3 * X.atr, maxtag=1)
@reg("P02", "Erste Beruehrung Vortageshoch/-tief: Gegenhandel ohne Stop, Ziel Vortagesmitte", "AL")
def _(X):
    m = (X.pH + X.pL) / 2; ok = X.dO < X.pH; ok2 = X.dO > X.pL
    return spec(X, sL=np.where(ok, X.pH, np.nan), bL=np.where(ok2, X.pL, np.nan), tpS=m, tpL=m, maxtag=1)
@reg("P03", "Ausbruch ueber Vortageshoch, Ruecktest von oben -> long (Spiegel short)", "AL")
def _(X):
    war = pd.Series(X.c > X.pH).groupby(X.day).cummax().values; warl = pd.Series(X.c < X.pL).groupby(X.day).cummax().values
    return spec(X, bL=np.where(tagnach(X, war) > 0, X.pH, np.nan), sL=np.where(tagnach(X, warl) > 0, X.pL, np.nan),
                stL=X.pH - 0.3 * X.atr, stS=X.pL + 0.3 * X.atr, maxtag=1)
@reg("P04", "Eroeffnung innerhalb Vortag, Bruch nach 60 Min -> folgen bis Schluss", "AL")
def _(X):
    inn = (X.dO < X.pH) & (X.dO > X.pL); ok = X.te > 60
    return spec(X, bE=np.where(inn & ok, X.pH, np.nan), sE=np.where(inn & ok, X.pL, np.nan), maxtag=1)
for j, xa in enumerate((0.5, 1.0)):
    def f(X, xa=xa):
        ok = X.te <= X.L // 2; up = ok & (X.c > X.pC + xa * X.atr); dn = ok & (X.c < X.pC - xa * X.atr)
        return spec(X, le=einmal_tag(X, dn), se=einmal_tag(X, up), tpL=X.pC, tpS=X.pC, maxtag=1)
    reg(f"P{5 + j:02d}", f"Vortagesschluss als Magnet: > {xa} ATR entfernt (Vormittag) -> zurueck", "FU")(f)
@reg("P07", "Overnight-Hoch/-Tief-Ausbruch in der Sitzung, Stop Overnight-Mitte", "FU")
def _(X): m = (X.onH + X.onL) / 2; return spec(X, bE=X.onH, sE=X.onL, stL=m, stS=m, maxtag=1)
@reg("P08", "Overnight-Hoch/-Tief-Ausbruch ohne Stop, raus Schluss", "FU")
def _(X): return spec(X, bE=X.onH, sE=X.onL, maxtag=1)
@reg("P09", "Overnight-Extrem durchbrochen und zurueck -> Gegenrichtung", "FU")
def _(X):
    se = (pd.Series(X.h > X.onH).groupby(X.day).cummax().values) & (X.c < X.onH) & (nach(X.c) >= X.onH)
    le = (pd.Series(X.l < X.onL).groupby(X.day).cummax().values) & (X.c > X.onL) & (nach(X.c) <= X.onL)
    return spec(X, le=le, se=se, stL=X.dLr, stS=X.dHr, maxtag=1)
@reg("P10", "Eroeffnung ausserhalb der Overnight-Spanne -> folgen", "FU")
def _(X): e = X.first; return spec(X, le=e & (X.c > X.onH), se=e & (X.c < X.onL), maxtag=1)
@reg("P11", "Vorboersen-Spanne (90 Min) Ausbruch, raus Schluss", "FU")
def _(X): return spec(X, bE=X.pmH, sE=X.pmL, maxtag=1)
@reg("P12", "Vorboersen-Spanne Fehlausbruch -> Gegenrichtung", "FU")
def _(X):
    se = (pd.Series(X.h > X.pmH).groupby(X.day).cummax().values) & (X.c < X.pmH) & (nach(X.c) >= X.pmH)
    le = (pd.Series(X.l < X.pmL).groupby(X.day).cummax().values) & (X.c > X.pmL) & (nach(X.c) <= X.pmL)
    return spec(X, le=le, se=se, stL=X.dLr, stS=X.dHr, maxtag=1)
@reg("P13", "Overnight-Spanne schmal (< 0,3 ATR) -> ORB 30 folgen", "FU")
def _(X):
    c = (X.onH - X.onL) < 0.3 * X.atr; H, Lw = orw(X, 30); return spec(X, bE=np.where(c, H, np.nan), sE=np.where(c, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("P14", "Overnight-Spanne breit (> 0,6 ATR) -> ORB 30 Fehlausbruch handeln", "FU")
def _(X):
    c = (X.onH - X.onL) > 0.6 * X.atr; H, Lw = orw(X, 30)
    se = c & pd.Series(X.h > H).groupby(X.day).cummax().values & (X.c < H) & (nach(X.c) >= H)
    le = c & pd.Series(X.l < Lw).groupby(X.day).cummax().values & (X.c > Lw) & (nach(X.c) <= Lw)
    return spec(X, le=le, se=se, stL=X.dLr, stS=X.dHr, maxtag=1)
@reg("P15", "Eroeffnung am Overnight-Hoch/-Tief (innerhalb 0,1 ATR) -> Gegenrichtung", "FU")
def _(X):
    e = X.first; return spec(X, se=e & (np.abs(X.dO - X.onH) < 0.1 * X.atr), le=e & (np.abs(X.dO - X.onL) < 0.1 * X.atr), maxtag=1)

# ------------------------------------------------------------------ U: Initial Balance (erste 60 Min, Dalton)
@reg("U01", "IB-Ausbruch, Ziel 1x IB-Breite, Stop IB-Mitte", "DAL")
def _(X): H, Lw = orw(X, 60); R = H - Lw; m = (H + Lw) / 2; return spec(X, bE=H, sE=Lw, tpL=H + R, tpS=Lw - R, stL=m, stS=m, maxtag=1)
@reg("U02", "IB-Ausbruch erst nach 90 Min Sitzung, raus Schluss", "DAL")
def _(X): H, Lw = orw(X, 60); ok = X.te > 90; return spec(X, bE=np.where(ok, H, np.nan), sE=np.where(ok, Lw, np.nan), maxtag=1)
@reg("U03", "IB-Fehlausbruch -> zurueck zur IB-Mitte", "DAL")
def _(X):
    H, Lw = orw(X, 60); m = (H + Lw) / 2
    se = pd.Series(X.h > H).groupby(X.day).cummax().values & (X.c < H) & (nach(X.c) >= H)
    le = pd.Series(X.l < Lw).groupby(X.day).cummax().values & (X.c > Lw) & (nach(X.c) <= Lw)
    return spec(X, le=le, se=se, tpL=m, tpS=m, stL=X.dLr, stS=X.dHr, maxtag=1)
@reg("U04", "Schmale IB (< 0,3 ATR) -> Ausbruch folgen", "DAL")
def _(X): H, Lw = orw(X, 60); c = (H - Lw) < 0.3 * X.atr; return spec(X, bE=np.where(c, H, np.nan), sE=np.where(c, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("U05", "Breite IB (> 0,6 ATR) -> Ausbruch dagegen (Limit am IB-Extrem)", "DAL")
def _(X): H, Lw = orw(X, 60); c = (H - Lw) > 0.6 * X.atr; return spec(X, sL=np.where(c, H, np.nan), bL=np.where(c, Lw, np.nan), stS=H + 0.3 * X.atr, stL=Lw - 0.3 * X.atr, maxtag=1)

# ------------------------------------------------------------------ V-Z: Eroeffnungsschwung, Crabel, Williams, grosse Bewegung
for j, xa in enumerate((0.15, 0.3)):
    def f(X, xa=xa): e = X.first; b = X.c - X.o; return spec(X, le=e & (b > xa * X.atr), se=e & (b < -xa * X.atr), maxtag=1)
    reg(f"Z{j + 1:02d}", f"Eroeffnungsschwung: 1. Kerze Koerper > {xa} ATR -> folgen bis Schluss", "AL")(f)
    def f(X, xa=xa): e = X.first; b = X.c - X.o; return spec(X, le=e & (b < -xa * X.atr), se=e & (b > xa * X.atr), maxtag=1)
    reg(f"Z{j + 3:02d}", f"Eroeffnungsschwung: 1. Kerze Koerper > {xa} ATR -> dagegen bis Schluss", "AL")(f)
@reg("Z05", "Erste 15 Min Richtung -> 15-60 Min folgen", "AL")
def _(X): return m_wins(X, 15, 60, wert_bei(X, X.ret0, 15))
@reg("Z06", "Erste 15 Min Richtung -> 15-60 Min dagegen", "AL")
def _(X): return m_wins(X, 15, 60, wert_bei(X, X.ret0, 15), fade=True)
@reg("Z07", "Crabel Stretch: Stop-Einstieg Eroeffnung +- Stretch(10)", "CR")
def _(X): return spec(X, bE=X.dO + X.stretch, sE=X.dO - X.stretch, stL=X.dO, stS=X.dO, maxtag=1)
@reg("Z08", "Crabel Stretch x2: Stop-Einstieg Eroeffnung +- 2 Stretch", "CR")
def _(X): return spec(X, bE=X.dO + 2 * X.stretch, sE=X.dO - 2 * X.stretch, stL=X.dO, stS=X.dO, maxtag=1)
@reg("Z09", "Crabel Stretch Gegenhandel: Limit Eroeffnung +- 1,5 Stretch, Ziel Eroeffnung", "CR")
def _(X): return spec(X, sL=X.dO + 1.5 * X.stretch, bL=X.dO - 1.5 * X.stretch, tpS=X.dO, tpL=X.dO, stS=X.dO + 3 * X.stretch, stL=X.dO - 3 * X.stretch, maxtag=1)
for j, kk in enumerate((0.25, 0.4)):
    def f(X, kk=kk): return spec(X, bE=X.dO + kk * X.pR, sE=X.dO - kk * X.pR, maxtag=1)
    reg(f"Z{10 + j:02d}", f"Williams-Ausbruch Eroeffnung +- {kk} x Vortagesspanne (intraday)", "LW")(f)
for j, xa in enumerate((0.5, 0.75, 1.0)):
    def f(X, xa=xa):
        ok = X.te <= X.L // 2; mv = X.c - X.dO; return spec(X, le=einmal_tag(X, ok & (mv < -xa * X.atr)), se=einmal_tag(X, ok & (mv > xa * X.atr)), maxtag=1)
    reg(f"Z{12 + j:02d}", f"Bewegung seit Eroeffnung > {xa} ATR (Vormittag) -> dagegen bis Schluss", "QS")(f)
    def f(X, xa=xa):
        ok = X.te <= X.L // 2; mv = X.c - X.dO; return spec(X, le=einmal_tag(X, ok & (mv > xa * X.atr)), se=einmal_tag(X, ok & (mv < -xa * X.atr)), maxtag=1)
    reg(f"Z{15 + j:02d}", f"Bewegung seit Eroeffnung > {xa} ATR (Vormittag) -> folgen bis Schluss", "QS")(f)

# ------------------------------------------------------------------ AA-AE: Kerzenfolgen, Volumen, Muster (5 Min)
def folge(X, n):
    up = X.c > X.o; dn = X.c < X.o; u = pd.Series(up.astype(float)).rolling(n).sum().values == n; d = pd.Series(dn.astype(float)).rolling(n).sum().values == n
    ok = X.k >= n - 1; return u & ok, d & ok
for j, n in enumerate((3, 4, 5)):
    def f(X, n=n): u, d = folge(X, n); return spec(X, le=d, se=u, **{"tx": np.zeros(X.n)}) | {"hold": nbars(X, 30)}
    reg(f"C{j + 1:02d}", f"{n} gleichfarbige 5-Min-Kerzen -> dagegen, 30 Min halten", "AL")(f)
    def f(X, n=n): u, d = folge(X, n); return spec(X, le=u, se=d) | {"hold": nbars(X, 30)}
    reg(f"C{j + 4:02d}", f"{n} gleichfarbige 5-Min-Kerzen -> folgen, 30 Min halten", "AL")(f)
def vspitze(X, f_=3.0): va = pd.Series(X.v).rolling(20).mean().values; return (X.v > f_ * va) & (X.k > 0)
@reg("C07", "Volumenspitze (> 3x Schnitt) -> Kerzenrichtung folgen, 30 Min", "AL")
def _(X): s = vspitze(X); return spec(X, le=s & (X.c > X.o), se=s & (X.c < X.o)) | {"hold": nbars(X, 30)}
@reg("C08", "Volumenspitze -> gegen die Kerzenrichtung, 30 Min", "AL")
def _(X): s = vspitze(X); return spec(X, le=s & (X.c < X.o), se=s & (X.c > X.o)) | {"hold": nbars(X, 30)}
@reg("C09", "Volumenspitze am Tagestief mit Schluss oben -> long (Spiegel short), 60 Min", "AL")
def _(X):
    s = vspitze(X, 2.5); rng = (X.h - X.l) + 1e-9; pos = (X.c - X.l) / rng
    return spec(X, le=s & (X.l <= X.dLr) & (pos > 0.6), se=s & (X.h >= X.dHr) & (pos < 0.4)) | {"hold": nbars(X, 60)}
@reg("C10", "Volumenspitze ausserhalb der Eroeffnungsstunde -> folgen bis Schluss", "AL")
def _(X): s = vspitze(X) & (X.te > 60); return spec(X, le=s & (X.c > X.o), se=s & (X.c < X.o), maxtag=1)
@reg("C11", "Spannenausdehnung (TR > 2,5x Kerzen-ATR) -> dagegen, 30 Min", "AL")
def _(X):
    tr = X.h - X.l; s = (tr > 2.5 * nach(X.batr)) & (X.k > 0); return spec(X, le=s & (X.c < X.o), se=s & (X.c > X.o)) | {"hold": nbars(X, 30)}
@reg("C12", "Spannenausdehnung (TR > 2,5x Kerzen-ATR) -> folgen, 30 Min", "AL")
def _(X):
    tr = X.h - X.l; s = (tr > 2.5 * nach(X.batr)) & (X.k > 0); return spec(X, le=s & (X.c > X.o), se=s & (X.c < X.o)) | {"hold": nbars(X, 30)}
@reg("C13", "Hammer am Tagestief / Sternschnuppe am Tageshoch -> Umkehr, 30 Min", "AL")
def _(X):
    b = np.abs(X.c - X.o); r = X.h - X.l + 1e-9; ul = np.minimum(X.o, X.c) - X.l; uh = X.h - np.maximum(X.o, X.c)
    ham = (ul > 2 * b) & (uh < 0.3 * r) & (X.l <= X.dLr) & (X.k > 2); stn = (uh > 2 * b) & (ul < 0.3 * r) & (X.h >= X.dHr) & (X.k > 2)
    return spec(X, le=ham, se=stn) | {"hold": nbars(X, 30)}
@reg("C14", "Engulfing am Tagesextrem -> Umkehr, 30 Min", "AL")
def _(X):
    po, pc = nach(X.o), nach(X.c)
    up = (pc < po) & (X.c > X.o) & (X.o <= pc) & (X.c >= po) & (np.minimum(X.l, nach(X.l)) <= X.dLr)
    dn = (pc > po) & (X.c < X.o) & (X.o >= pc) & (X.c <= po) & (np.maximum(X.h, nach(X.h)) >= X.dHr)
    return spec(X, le=up & (X.k > 2), se=dn & (X.k > 2)) | {"hold": nbars(X, 30)}
@reg("C15", "Drei-Kerzen-Umkehr (2 rote, dann gruene ueber Hoch der Vorkerze) am Tagestief", "AL")
def _(X):
    r1 = nach(X.c) < nach(X.o); r2 = nach(X.c, 2) < nach(X.o, 2); up = r1 & r2 & (X.c > nach(X.h)) & (nach(X.l) <= nach(X.dLr))
    g1 = nach(X.c) > nach(X.o); g2 = nach(X.c, 2) > nach(X.o, 2); dn = g1 & g2 & (X.c < nach(X.l)) & (nach(X.h) >= nach(X.dHr))
    return spec(X, le=up & (X.k > 3), se=dn & (X.k > 3)) | {"hold": nbars(X, 45)}

# ------------------------------------------------------------------ 15-Min-Muster und Indikator-KOMBINATIONEN mit Sitzungsbezug
@reg("M01", "Inside-Bar-Ausbruch (15 Min) nur in VWAP-Richtung, raus Schluss", "AL", "15")
def _(X):
    ins = (X.h < nach(X.h)) & (X.l > nach(X.l)); ib = tagnach(X, ins) > 0
    vo = tagnach(X, X.c > X.vwap) > 0; vu = tagnach(X, X.c < X.vwap) > 0
    return spec(X, bE=np.where(ib & vo, nach(X.h), np.nan), sE=np.where(ib & vu, nach(X.l), np.nan), stL=nach(X.l), stS=nach(X.h))
@reg("M02", "NR4-Kerze (15 Min) Ausbruch, 60 Min halten", "CR", "15")
def _(X):
    r = X.h - X.l; nr = (r == pd.Series(r).rolling(4).min().values) & (X.k >= 3); ok = tagnach(X, nr) > 0
    return spec(X, bE=np.where(ok, nach(X.h), np.nan), sE=np.where(ok, nach(X.l), np.nan), stL=nach(X.l), stS=nach(X.h)) | {"hold": nbars(X, 60)}
@reg("M03", "Aussenstab-Umkehr (15 Min) am Tagesextrem", "AL", "15")
def _(X):
    aus = (X.h > nach(X.h)) & (X.l < nach(X.l))
    return spec(X, le=aus & (X.c > nach(X.h)) & (X.l <= X.dLr), se=aus & (X.c < nach(X.l)) & (X.h >= X.dHr)) | {"hold": nbars(X, 60)}
@reg("M04", "Morgen-/Abendstern (15 Min) am Tagesextrem", "AL", "15")
def _(X):
    b = np.abs(X.c - X.o); b1, b2 = nach(b), nach(b, 2); r2d = nach(X.c, 2) < nach(X.o, 2); r2u = nach(X.c, 2) > nach(X.o, 2)
    up = r2d & (b1 < 0.3 * b2) & (X.c > X.o) & (X.c > (nach(X.o, 2) + nach(X.c, 2)) / 2) & (nach(X.l) <= nach(X.dLr))
    dn = r2u & (b1 < 0.3 * b2) & (X.c < X.o) & (X.c < (nach(X.o, 2) + nach(X.c, 2)) / 2) & (nach(X.h) >= nach(X.dHr))
    return spec(X, le=up & (X.k > 2), se=dn & (X.k > 2)) | {"hold": nbars(X, 60)}
@reg("M05", "RSI2 (5 Min) < 10 im Aufwaertstag (ueber VWAP) long / > 90 unter VWAP short, raus RSI 50", "CON")
def _(X): r = L8.rsi(X.C, 2).values; return spec(X, le=(r < 10) & (X.c > X.vwap) & (X.k > 2), se=(r > 90) & (X.c < X.vwap) & (X.k > 2), lx=r > 50, sx=r < 50)
@reg("M06", "RSI2 (5 Min) < 5 / > 95 mit VWAP-Filter, raus RSI 60/40", "CON")
def _(X): r = L8.rsi(X.C, 2).values; return spec(X, le=(r < 5) & (X.c > X.vwap) & (X.k > 2), se=(r > 95) & (X.c < X.vwap) & (X.k > 2), lx=r > 60, sx=r < 40)
@reg("M07", "RSI7 (15 Min) < 25 + gruene Umkehrkerze -> long (Spiegel short), raus RSI 50", "AL", "15")
def _(X): r = L8.rsi(X.C, 7).values; return spec(X, le=(nach(r) < 25) & (X.c > X.o) & (X.c > nach(X.h)), se=(nach(r) > 75) & (X.c < X.o) & (X.c < nach(X.l)), lx=r > 50, sx=r < 50)
@reg("M08", "Bollinger-Rueckkehr (15 Min) nur bei ADX < 20 (Seitwaertsphase)", "AL", "15")
def _(X):
    lo, m, hi = L8.bb(X.C); p_, m_, a = L8.dmi(Bx(X)); ok = (a < 20).values
    return spec(X, le=ok & (X.c < lo.values), se=ok & (X.c > hi.values), lx=X.c > m.values, sx=X.c < m.values)
@reg("M09", "Bollinger-Squeeze-Ausbruch (15 Min) mit steigendem ADX", "AL", "15")
def _(X):
    lo, m, hi = L8.bb(X.C); bw = ((hi - lo) / m).values; sq = bw < pd.Series(bw).rolling(40).quantile(0.2).values
    p_, m_, a = L8.dmi(Bx(X)); ar = (a > a.shift(1)).values
    sq1 = nach(sq) > 0
    return spec(X, le=sq1 & (X.c > hi.values) & ar, se=sq1 & (X.c < lo.values) & ar, lx=X.c < m.values, sx=X.c > m.values)
@reg("M10", "Raschke Holy Grail (15 Min): ADX > 30, Ruecksetzer an EMA20 -> Trendrichtung", "RAS", "15")
def _(X):
    e = L8.ema(X.C, 20).values; p_, m_, a = L8.dmi(Bx(X)); a = a.values; up = (p_ > m_).values
    le = (a > 30) & up & (X.l <= e) & (X.c > e); se = (a > 30) & ~up & (X.h >= e) & (X.c < e)
    return spec(X, le=le, se=se, stL=X.l, stS=X.h) | {"hold": nbars(X, 90)}
@reg("M11", "Raschke Holy Grail (5 Min)", "RAS")
def _(X):
    e = L8.ema(X.C, 20).values; p_, m_, a = L8.dmi(Bx(X)); a = a.values; up = (p_ > m_).values
    le = (a > 30) & up & (X.l <= e) & (X.c > e); se = (a > 30) & ~up & (X.h >= e) & (X.c < e)
    return spec(X, le=le, se=se, stL=X.l, stS=X.h) | {"hold": nbars(X, 45)}
@reg("M12", "MACD-Nulllinienkreuz (15 Min) erst nach 60 Min Sitzung", "TV", "15")
def _(X):
    m, s = L8.macd(X.C); m = m.values; ok = X.te > 60
    return spec(X, le=ok & (m > 0) & (nach(m) <= 0), se=ok & (m < 0) & (nach(m) >= 0), lx=m < 0, sx=m > 0)
@reg("M13", "Supertrend (5 Min, 7/2) nur in VWAP-Richtung", "TV")
def _(X):
    st = L8.supertrend(Bx(X), 7, 2).values
    return spec(X, le=(st > 0) & (nach(st) <= 0) & (X.c > X.vwap), se=(st < 0) & (nach(st) >= 0) & (X.c < X.vwap), lx=st < 0, sx=st > 0)
@reg("M14", "Donchian-12-Ausbruch (15 Min) erst nach 60 Min", "TV", "15")
def _(X):
    hh = pd.Series(X.h).rolling(12).max().shift(1).values; ll = pd.Series(X.l).rolling(12).min().shift(1).values; ok = X.te > 60
    return spec(X, le=ok & (X.c > hh), se=ok & (X.c < ll), maxtag=2)
@reg("M15", "Turtle Soup intraday (5 Min): neues 20-Kerzen-Tief und Schluss wieder darueber -> long (Spiegel)", "RAS")
def _(X):
    ll = pd.Series(X.l).rolling(20).min().shift(1).values; hh = pd.Series(X.h).rolling(20).max().shift(1).values
    return spec(X, le=(X.l < ll) & (X.c > ll) & (X.k > 3), se=(X.h > hh) & (X.c < hh) & (X.k > 3), stL=X.l, stS=X.h) | {"hold": nbars(X, 45)}
@reg("M16", "Turtle Soup intraday (15 Min)", "RAS", "15")
def _(X):
    ll = pd.Series(X.l).rolling(20).min().shift(1).values; hh = pd.Series(X.h).rolling(20).max().shift(1).values
    return spec(X, le=(X.l < ll) & (X.c > ll) & (X.k > 1), se=(X.h > hh) & (X.c < hh) & (X.k > 1), stL=X.l, stS=X.h) | {"hold": nbars(X, 90)}
@reg("M17", "Keltner (5 Min, 2 ATR) beruehrt + RSI14 < 30 / > 70 -> zur Mitte", "AL")
def _(X):
    lo, m, hi = L8.kelt(Bx(X), 20, 2); r = L8.rsi(X.C, 14).values
    return spec(X, le=(X.l < lo.values) & (r < 30), se=(X.h > hi.values) & (r > 70), lx=X.c > m.values, sx=X.c < m.values)
@reg("M18", "Keltner-Ausbruch (5 Min) mit Volumen > 1,5x Schnitt", "AL")
def _(X):
    lo, m, hi = L8.kelt(Bx(X), 20, 1.5); va = pd.Series(X.v).rolling(20).mean().values; vo = X.v > 1.5 * va
    return spec(X, le=(X.c > hi.values) & vo, se=(X.c < lo.values) & vo, lx=X.c < m.values, sx=X.c > m.values)
@reg("M19", "Stochastik-RSI (15 Min) Kreuz in VWAP-Richtung", "TV", "15")
def _(X):
    r = L8.rsi(X.C, 14); sr = ((r - r.rolling(14).min()) / (r.rolling(14).max() - r.rolling(14).min())).values
    k_ = pd.Series(sr).rolling(3).mean().values; d_ = pd.Series(k_).rolling(3).mean().values
    return spec(X, le=(k_ > d_) & (nach(k_) <= nach(d_)) & (k_ < 0.2) & (X.c > X.vwap), se=(k_ < d_) & (nach(k_) >= nach(d_)) & (k_ > 0.8) & (X.c < X.vwap)) | {"hold": nbars(X, 60)}
@reg("M20", "CCI20 (5 Min) > 200 / < -200 -> dagegen, raus CCI 0", "TV")
def _(X): x = L8.cci(Bx(X), 20).values; return spec(X, le=x < -200, se=x > 200, lx=x > 0, sx=x < 0)
@reg("M21", "Z-Wert 60 Kerzen (5 Min) +-2,5 -> dagegen, raus 0", "AL")
def _(X): x = L8.z(X.C, 60).values; return spec(X, le=x < -2.5, se=x > 2.5, lx=x > 0, sx=x < 0)
@reg("M22", "Z-Wert 60 Kerzen +-1,5 nur mit Tagestrend (Ruecksetzer kaufen)", "AL")
def _(X): x = L8.z(X.C, 60).values; tr = X.c > X.dO; return spec(X, le=(x < -1.5) & tr, se=(x > 1.5) & ~tr, lx=x > 0, sx=x < 0)
@reg("M23", "Regressionskanal (15 Min, 20) unteres 2-Sigma-Band bei steigender Steigung -> long (Spiegel)", "TV", "15")
def _(X):
    s = L8.linslope(X.C, 20).values; m = L8.sma(X.C, 20).values; sd = X.C.rolling(20).std().values
    return spec(X, le=(s > 0) & (X.c < m - 2 * sd), se=(s < 0) & (X.c > m + 2 * sd), lx=X.c > m, sx=X.c < m)
@reg("M24", "Heikin-Ashi (15 Min): 2 gleiche Farben nach Wechsel -> folgen, raus Farbwechsel", "TV", "15")
def _(X):
    ha = L8.heikin(Bx(X)).values; le = (ha > 0) & (nach(ha) > 0) & (nach(ha, 2) <= 0); se = (ha < 0) & (nach(ha) < 0) & (nach(ha, 2) >= 0)
    return spec(X, le=le, se=se, lx=ha < 0, sx=ha > 0)
@reg("M25", "Hoehere Hochs + hoehere Tiefs (3 x 15 Min) -> folgen, 60 Min", "AL", "15")
def _(X):
    hh = (X.h > nach(X.h)) & (nach(X.h) > nach(X.h, 2)) & (X.l > nach(X.l)) & (nach(X.l) > nach(X.l, 2))
    ll = (X.h < nach(X.h)) & (nach(X.h) < nach(X.h, 2)) & (X.l < nach(X.l)) & (nach(X.l) < nach(X.l, 2))
    return spec(X, le=hh & (X.k > 2), se=ll & (X.k > 2)) | {"hold": nbars(X, 60)}

# ------------------------------------------------------------------ Tagesstruktur-Kombinationen
@reg("S01", "Eroeffnung ueber Vortageshoch -> long bis Schluss (Spiegel)", "AL")
def _(X): e = X.first; return spec(X, le=e & (X.dO > X.pH), se=e & (X.dO < X.pL), maxtag=1)
@reg("S02", "Eroeffnung ueber Vortageshoch -> Gegenhandel bis Schluss (Spiegel)", "AL")
def _(X): e = X.first; return spec(X, se=e & (X.dO > X.pH), le=e & (X.dO < X.pL), maxtag=1)
@reg("S03", "Eroeffnung in der Vortagesmitte (mittlere 50 %) -> ORB-30-Fehlausbruch handeln", "DAL")
def _(X):
    c = np.abs(X.dO - (X.pH + X.pL) / 2) < 0.25 * X.pR; H, Lw = orw(X, 30)
    se = c & pd.Series(X.h > H).groupby(X.day).cummax().values & (X.c < H) & (nach(X.c) >= H)
    le = c & pd.Series(X.l < Lw).groupby(X.day).cummax().values & (X.c > Lw) & (nach(X.c) <= Lw)
    return spec(X, le=le, se=se, stL=X.dLr, stS=X.dHr, maxtag=1)
@reg("S04", "Vortag starker Schluss (IBS > 0,8) -> long Sitzung", "QS")
def _(X): return spec(X, le=X.first & (X.pIBS > 0.8), maxtag=1)
@reg("S05", "Vortag schwacher Schluss (IBS < 0,2) -> long Sitzung (Intraday-IBS)", "QS")
def _(X): return spec(X, le=X.first & (X.pIBS < 0.2), maxtag=1)
@reg("S06", "Vortag schwacher Schluss (IBS < 0,2) -> long erst nach 30 Min, wenn ueber Eroeffnung", "QS")
def _(X): b = bei(X, 30); return spec(X, le=b & (X.pIBS < 0.2) & (X.c > X.dO), maxtag=1)
@reg("S07", "Vortag breite Spanne (> 1,5 ATR) -> Sitzung gegen Vortagesrichtung", "AL")
def _(X):
    c = (X.pRng > 1.5) & X.first; return spec(X, le=c & (X.pC < X.pO), se=c & (X.pC > X.pO), maxtag=1)
@reg("S08", "Zwei Abwaertstage -> long Sitzung", "QS")
def _(X): return spec(X, le=X.first & (X.dn2 > 0), maxtag=1)
@reg("S09", "Zwei Aufwaertstage -> short Sitzung", "QS")
def _(X): return spec(X, se=X.first & (X.up2 > 0), maxtag=1)
@reg("S10", "Montag gegen die Freitagsrichtung (Sitzung)", "QS")
def _(X): c = X.first & (X.dow == 0); return spec(X, le=c & (X.pRet < 0), se=c & (X.pRet > 0), maxtag=1)
@reg("S11", "Freitag letzte 3 Stunden long", "QS")
def _(X): return spec(X, le=bei(X, X.L - 180) & (X.dow == 4), maxtag=1)
@reg("S12", "Ruhige Phase (ATR5/ATR20 < 0,8) -> ORB 30 folgen", "CR")
def _(X): c = X.volreg < 0.8; H, Lw = orw(X, 30); return spec(X, bE=np.where(c, H, np.nan), sE=np.where(c, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("S13", "Unruhige Phase (ATR5/ATR20 > 1,2) -> ORB-30-Fehlausbruch handeln", "CR")
def _(X):
    c = X.volreg > 1.2; H, Lw = orw(X, 30)
    se = c & pd.Series(X.h > H).groupby(X.day).cummax().values & (X.c < H) & (nach(X.c) >= H)
    le = c & pd.Series(X.l < Lw).groupby(X.day).cummax().values & (X.c > Lw) & (nach(X.c) <= Lw)
    return spec(X, le=le, se=se, stL=X.dLr, stS=X.dHr, maxtag=1)
@reg("S14", "Spaeter Ausbruch: neues Tageshoch/-tief nach 70 % der Sitzung -> folgen bis Schluss", "AL")
def _(X):
    ok = X.te > 0.7 * X.L; return spec(X, bE=np.where(ok, X.dHp, np.nan), sE=np.where(ok, X.dLp, np.nan), maxtag=1)
@reg("S15", "Spaeter Ausbruch dagegen (Limit am Tagesextrem nach 70 % der Sitzung)", "AL")
def _(X):
    ok = X.te > 0.7 * X.L; return spec(X, sL=np.where(ok, X.dHp, np.nan), bL=np.where(ok, X.dLp, np.nan), stS=X.dHp + 0.2 * X.atr, stL=X.dLp - 0.2 * X.atr, maxtag=1)
@reg("S16", "Mittagsspanne (40-60 % der Sitzung) Ausbruch -> folgen bis Schluss", "AL")
def _(X): H, Lw = fenster_hl(X, int(0.4 * X.L), int(0.6 * X.L)); return spec(X, bE=H, sE=Lw, maxtag=1)
@reg("S17", "Mittagsspanne Ausbruch -> dagegen (Limit), Ziel Mitte", "AL")
def _(X):
    H, Lw = fenster_hl(X, int(0.4 * X.L), int(0.6 * X.L)); m = (H + Lw) / 2
    return spec(X, sL=H, bL=Lw, tpS=m, tpL=m, stS=H + 0.25 * X.atr, stL=Lw - 0.25 * X.atr, maxtag=1)
@reg("S18", "Letzte Stunde: weit vom VWAP (> 1 Sigma) -> zurueck Richtung VWAP bis Schluss", "AL")
def _(X): b = bei(X, X.L - 60); return spec(X, le=b & (X.c < X.vwap - X.vsd), se=b & (X.c > X.vwap + X.vsd), maxtag=1)
@reg("S19", "Letzte Stunde: Tagesrichtung (seit Eroeffnung) folgen", "GHLZ")
def _(X): b = bei(X, X.L - 60); return spec(X, le=b & (X.c > X.dO), se=b & (X.c < X.dO), maxtag=1)
@reg("S20", "Erste 5-Min-Kerze dagegen, Stop Kerzenextrem, 30 Min", "AL")
def _(X): e = X.first; return spec(X, le=e & (X.c < X.o), se=e & (X.c > X.o), stL=X.l, stS=X.h, maxtag=1) | {"hold": nbars(X, 30)}
@reg("S21", "Erste 15-Min-Kerze dagegen, Stop Kerzenextrem, 60 Min", "AL", "15")
def _(X): e = X.first; return spec(X, le=e & (X.c < X.o), se=e & (X.c > X.o), stL=X.l, stS=X.h, maxtag=1) | {"hold": nbars(X, 60)}
def pivots(X): P = (X.pH + X.pL + X.pC) / 3; return P, 2 * P - X.pL, 2 * P - X.pH
@reg("S22", "Klassische Pivots: Abpraller an S1/R1 (Limit), Ziel P", "PIV")
def _(X): P, R1, S1 = pivots(X); return spec(X, bL=S1, sL=R1, tpL=P, tpS=P, stL=S1 - 0.3 * X.atr, stS=R1 + 0.3 * X.atr, maxtag=1)
@reg("S23", "Klassische Pivots: Ausbruch durch R1/S1 folgen", "PIV")
def _(X): P, R1, S1 = pivots(X); return spec(X, bE=np.where(X.dO < R1, R1, np.nan), sE=np.where(X.dO > S1, S1, np.nan), stL=P, stS=P, maxtag=1)
@reg("S24", "Klassische Pivots: Kreuz durch P nach 30 Min folgen", "PIV")
def _(X):
    P, R1, S1 = pivots(X); ok = X.te > 30; up = (X.c > P) & (nach(X.c) <= P) & ~X.first; dn = (X.c < P) & (nach(X.c) >= P) & ~X.first
    return spec(X, le=ok & up, se=ok & dn, tpL=R1, tpS=S1, maxtag=1)
@reg("S25", "Klassische Pivots: Eroeffnung ueber P -> Ruecksetzer an P kaufen (Spiegel)", "PIV")
def _(X): P, R1, S1 = pivots(X); return spec(X, bL=np.where(X.dO > P, P, np.nan), sL=np.where(X.dO < P, P, np.nan), tpL=R1, tpS=S1, stL=P - 0.3 * X.atr, stS=P + 0.3 * X.atr, maxtag=1)
@reg("S26", "ORB-30-Ausbruch, dann Ruecktest der Spannengrenze -> Einstieg in Ausbruchsrichtung", "AL")
def _(X):
    H, Lw = orw(X, 30); wa = pd.Series(X.c > H).groupby(X.day).cummax().values; wb = pd.Series(X.c < Lw).groupby(X.day).cummax().values
    return spec(X, bL=np.where(tagnach(X, wa) > 0, H, np.nan), sL=np.where(tagnach(X, wb) > 0, Lw, np.nan), stL=(H + Lw) / 2, stS=(H + Lw) / 2, maxtag=1)
@reg("S27", "Effizienz der 1. Stunde > 0,6 (gerichtet) -> folgen bis Schluss", "AL")
def _(X):
    b = bei(X, 60); net = np.abs(X.c - X.dO); weg = pd.Series(np.abs(X.c - nach(X.c))).groupby(X.day).cumsum().values
    er = np.where(weg > 0, net / weg, 0); return spec(X, le=b & (er > 0.6) & (X.c > X.dO), se=b & (er > 0.6) & (X.c < X.dO), maxtag=1)
@reg("S28", "Effizienz der 1. Stunde < 0,3 (chaotisch) -> IB-Extreme handeln (Limit)", "AL")
def _(X):
    net = np.abs(X.c - X.dO); weg = pd.Series(np.abs(X.c - nach(X.c))).groupby(X.day).cumsum().values; er = wert_bei(X, np.where(weg > 0, net / weg, 1), 60)
    H, Lw = orw(X, 60); c = er < 0.3; return spec(X, sL=np.where(c, H, np.nan), bL=np.where(c, Lw, np.nan), tpS=(H + Lw) / 2, tpL=(H + Lw) / 2, stS=H + 0.3 * X.atr, stL=Lw - 0.3 * X.atr, maxtag=1)
@reg("S29", "ADX (15 Min) > 25 nach 60 Min -> Tagesrichtung folgen bis Schluss", "AL", "15")
def _(X):
    p_, m_, a = L8.dmi(Bx(X)); b = bei(X, 60); return spec(X, le=b & (a.values > 25) & (X.c > X.dO), se=b & (a.values > 25) & (X.c < X.dO), maxtag=1)
@reg("S30", "Erste Kerze mit hohem Volumen (> 1,5x Schnitt der Erstkerzen) -> Richtung folgen", "FU")
def _(X): e = X.first & (X.fv > 1.5 * X.fbV20); return spec(X, le=e & (X.c > X.o), se=e & (X.c < X.o), maxtag=1)
@reg("S31", "Erste Kerze mit wenig Volumen (< 0,7x) -> Richtung dagegen", "FU")
def _(X): e = X.first & (X.fv < 0.7 * X.fbV20); return spec(X, le=e & (X.c < X.o), se=e & (X.c > X.o), maxtag=1)
@reg("S32", "Nach 30 Min ueber Vortageshoch -> long bis Schluss (Spiegel)", "AL")
def _(X): b = bei(X, 30); return spec(X, le=b & (X.c > X.pH), se=b & (X.c < X.pL), maxtag=1)
@reg("S33", "Noise Area (Zarattini): Grenzen = Eroeffnung +- Schnitt-Abstand je Uhrzeit (14 T.), raus Grenze", "ZAR")
def _(X): return noise(X, False)
@reg("S34", "Noise Area mit VWAP-Nachziehstop", "ZAR")
def _(X): return noise(X, True)
def noise(X, vw):
    am = np.abs(X.c / X.dO - 1); dfp = pd.DataFrame({"d": X.day, "k": X.k, "a": am}).pivot(index="d", columns="k", values="a")
    sig = dfp.rolling(14, min_periods=10).mean().shift(1); s = sig.stack().reindex(pd.MultiIndex.from_arrays([X.day, X.k])).values
    up = X.dO * (1 + s); dn = X.dO * (1 - s); ok = (X.k >= 1)
    if vw:
        return spec(X, le=ok & (X.c > up), se=ok & (X.c < dn), lx=X.c < np.maximum(up, X.vwap), sx=X.c > np.minimum(dn, X.vwap))
    return spec(X, le=ok & (X.c > up), se=ok & (X.c < dn), lx=X.c < up, sx=X.c > dn)
@reg("S35", "Letzte Stunde des Vortags positiv -> erste Stunde heute long (Spiegel)", "GHLZ")
def _(X): e = X.first; return spec(X, le=e & (X.plh > 0), se=e & (X.plh < 0), tx=bei(X, 60), maxtag=1)
@reg("S36", "Letzte Stunde des Vortags -> erste Stunde heute GEGEN", "GHLZ")
def _(X): e = X.first; return spec(X, le=e & (X.plh < 0), se=e & (X.plh > 0), tx=bei(X, 60), maxtag=1)
@reg("S37", "Neues Tageshoch + 0,2 ATR ueber altem Hoch -> long mit Chandelier-Stop (Spiegel)", "AL")
def _(X):
    hc = pd.Series(X.c).groupby(X.day).cummax().shift(1).values; lc = pd.Series(X.c).groupby(X.day).cummin().shift(1).values; ok = X.k > 3
    le = ok & (X.c > hc + 0.2 * X.atr); se = ok & (X.c < lc - 0.2 * X.atr)
    return spec(X, le=einmal_tag(X, le), se=einmal_tag(X, se), stL=X.c - 3 * X.batr, stS=X.c + 3 * X.batr, maxtag=1)
@reg("S38", "Doppeltop/-boden am Tagesextrem (2. Test nach >= 30 Min, Schluss zurueck) -> Umkehr", "AL")
def _(X):
    hp = X.dHp; lp = X.dLp; tH = pd.Series(np.where(X.h >= X.dHr, X.te, np.nan)).groupby(X.day).ffill().shift(1).values
    tL = pd.Series(np.where(X.l <= X.dLr, X.te, np.nan)).groupby(X.day).ffill().shift(1).values
    se = (X.h >= hp - 0.05 * X.atr) & (X.c < hp - 0.1 * X.atr) & (X.te - tH >= 30) & (X.k > 6)
    le = (X.l <= lp + 0.05 * X.atr) & (X.c > lp + 0.1 * X.atr) & (X.te - tL >= 30) & (X.k > 6)
    return spec(X, le=le, se=se, stL=lp - 0.1 * X.atr, stS=hp + 0.1 * X.atr, maxtag=1)
@reg("S39", "Trendtag: um 90 Min im oberen 10 % der Tagesspanne und Spanne > 0,5 ATR -> long bis Schluss (Spiegel)", "DAL")
def _(X):
    b = bei(X, 90); r = X.dHr - X.dLr; pos = (X.c - X.dLr) / np.where(r > 0, r, np.nan); c = r > 0.5 * X.atr
    return spec(X, le=b & c & (pos > 0.9), se=b & c & (pos < 0.1), maxtag=1)
@reg("S40", "Ausgleichstag: zur Sitzungsmitte nahe Spannenmitte -> Extreme gegenhandeln (Limit)", "DAL")
def _(X):
    T = X.L // 2; r = X.dHr - X.dLr; pos = (X.c - X.dLr) / np.where(r > 0, r, np.nan); pm = wert_bei(X, pos, T); c = (pm > 0.35) & (pm < 0.65) & (X.te > T)
    return spec(X, sL=np.where(c, X.dHp, np.nan), bL=np.where(c, X.dLp, np.nan), tpS=(X.dHp + X.dLp) / 2, tpL=(X.dHp + X.dLp) / 2,
                stS=X.dHp + 0.2 * X.atr, stL=X.dLp - 0.2 * X.atr, maxtag=1)
@reg("S41", "Auf-/Ab-Volumen der 1. Stunde (Vorzeichen x Volumen) > +-30 % -> folgen", "FU")
def _(X):
    sv = np.sign(X.c - X.o) * X.v; cs = pd.Series(sv).groupby(X.day).cumsum().values; cv = pd.Series(X.v).groupby(X.day).cumsum().values
    q = np.where(cv > 0, cs / cv, 0); b = bei(X, 60); return spec(X, le=b & (q > 0.3), se=b & (q < -0.3), maxtag=1)
@reg("S42", "Schlussposition der 1. Stunde (IBS 60 Min) < 0,2 -> long Rest des Tages (Spiegel)", "QS")
def _(X):
    b = bei(X, 60); r = X.dHr - X.dLr; pos = (X.c - X.dLr) / np.where(r > 0, r, np.nan); return spec(X, le=b & (pos < 0.2), se=b & (pos > 0.8), maxtag=1)
@reg("S43", "Schlussposition der 1. Stunde < 0,2 -> short Rest des Tages (folgen, Spiegel)", "QS")
def _(X):
    b = bei(X, 60); r = X.dHr - X.dLr; pos = (X.c - X.dLr) / np.where(r > 0, r, np.nan); return spec(X, se=b & (pos < 0.2), le=b & (pos > 0.8), maxtag=1)
@reg("S44", "Mittag: Spanne bis zur Sitzungsmitte < 0,4 ATR -> Ausbruch der Vormittagsspanne folgen", "AL")
def _(X):
    T = X.L // 2; r = wert_bei(X, X.dHr - X.dLr, T); c = r < 0.4 * X.atr; ok = X.te > T
    return spec(X, bE=np.where(c & ok, wert_bei(X, X.dHr, T), np.nan), sE=np.where(c & ok, wert_bei(X, X.dLr, T), np.nan), maxtag=1)
@reg("S45", "Freitag letzte Stunde short", "QS")
def _(X): return spec(X, se=bei(X, X.L - 60) & (X.dow == 4), maxtag=1)
@reg("S46", "Montag: ORB 30 Ausbruch", "QS")
def _(X): c = X.dow == 0; H, Lw = orw(X, 30); return spec(X, bE=np.where(c, H, np.nan), sE=np.where(c, Lw, np.nan), stL=Lw, stS=H, maxtag=1)
@reg("S47", "Donnerstag/Freitag: ORB-30-Fehlausbruch", "QS")
def _(X):
    c = np.isin(X.dow, [3, 4]); H, Lw = orw(X, 30)
    se = c & pd.Series(X.h > H).groupby(X.day).cummax().values & (X.c < H) & (nach(X.c) >= H)
    le = c & pd.Series(X.l < Lw).groupby(X.day).cummax().values & (X.c > Lw) & (nach(X.c) <= Lw)
    return spec(X, le=le, se=se, stL=X.dLr, stS=X.dHr, maxtag=1)
@reg("S48", "Eroeffnung > 0,5 ATR ueber/unter Vortagesschluss UND ausserhalb Vortagesspanne -> folgen", "AL")
def _(X): e = X.first; g_ = X.gap / X.atr; return spec(X, le=e & (g_ > 0.5) & (X.dO > X.pH), se=e & (g_ < -0.5) & (X.dO < X.pL), maxtag=1)
@reg("S49", "Eroeffnung > 0,5 ATR Luecke, aber innerhalb Vortagesspanne -> schliessen", "AL")
def _(X):
    e = X.first; g_ = X.gap / X.atr; inn = (X.dO < X.pH) & (X.dO > X.pL)
    return spec(X, se=e & (g_ > 0.5) & inn, le=e & (g_ < -0.5) & inn, tpL=X.pC, tpS=X.pC, maxtag=1)
@reg("S50", "1-Stunden-Hoch gebrochen und Tag ueber VWAP -> long bis Schluss (Spiegel)", "AL")
def _(X):
    H, Lw = orw(X, 60); vo = tagnach(X, X.c > X.vwap) > 0; vu = tagnach(X, X.c < X.vwap) > 0
    return spec(X, bE=np.where(vo, H, np.nan), sE=np.where(vu, Lw, np.nan), maxtag=1)

# ------------------------------------------------------------------ genau 200: fuenf Doppelungen innerhalb dieses Katalogs entfernt (vor dem Lauf)
WEG = {"M11", "M16", "S21", "S45", "S47"}      # Holy Grail 5 Min (= M10 auf 15 Min), Turtle Soup 15 Min (= M15), 1. 15-Min-Kerze (= S20), Freitag letzte Stunde (~ S11), Do/Fr-Fehlausbruch (~ E-Familie)
K[:] = [k for k in K if k[0] not in WEG]
print("Katalog:", len(K), "Strategien")
assert len(K) == 200, len(K)
assert len({k[0] for k in K}) == 200
