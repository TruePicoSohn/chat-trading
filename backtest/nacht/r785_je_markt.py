#!/usr/bin/env python3
# r785: beste Regel je Markt - genau nach r785_vorab.json (Commit 6cb5d43). Aufruf aus chat-trading/.
# KORREKTUR Lauf 3: Devisen-Kosten = Pips x Pipgroesse / Kurs ZUM EINSTIEG (Lauf 2 rechnete mit dem heutigen Kurs -> fruehe Jahre zu billig).
# EINZIGE ABWEICHUNG (nach Lauf 1, siehe r785_log_lauf1_FEHLER_datenluecken.txt): Varianten ohne Kursdaten im Pruefzeitraum (< 30 Trades) sind nicht waehlbar.
import os, glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
rng = np.random.default_rng(785); LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf
def tw(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else -np.inf
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
def lade(sym):
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/btc/histdata/{sym}_1m/*.parquet"))
    d = pd.concat([pd.read_parquet(f, columns=["t", "o", "c"]) for f in fs]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    return d.t.values.astype(np.int64), d.o.values.astype(float), d.c.values.astype(float)
FX = {"EURJPY": 1.8, "GBPJPY": 2.8, "AUDJPY": 1.8, "CADJPY": 2.3, "CHFJPY": 2.8, "NZDJPY": 2.8, "USDJPY": 1.3, "EURUSD": 1.1,
      "GBPUSD": 1.3, "AUDUSD": 1.2, "USDCAD": 1.5, "USDCHF": 1.5, "NZDUSD": 1.6, "EURGBP": 1.5, "EURCHF": 1.8, "EURAUD": 2.3, "EURCAD": 2.3,
      "GBPAUD": 2.8, "GBPCAD": 2.8, "GBPCHF": 2.8, "AUDCAD": 2.1, "AUDNZD": 2.3, "AUDCHF": 2.3, "NZDCAD": 2.8}
IDX = {"NSXUSD": ("America/New_York", 9, 30, 16, 0, 0.01), "SPXUSD": ("America/New_York", 9, 30, 16, 0, 0.01), "GRXEUR": ("Europe/Berlin", 9, 0, 17, 30, 0.008),
       "FRXEUR": ("Europe/Paris", 9, 0, 17, 30, 0.015), "UKXGBP": ("Europe/London", 8, 0, 16, 30, 0.015), "JPXJPY": ("Asia/Tokyo", 9, 0, 15, 0, 0.03),
       "AUXAUD": ("Australia/Sydney", 10, 0, 16, 0, 0.03), "HKXHKD": ("Asia/Hong_Kong", 9, 30, 16, 0, 0.04)}
SONST = {"UDXUSD": 0.03, "XAGUSD": 0.10, "WTIUSD": 0.05, "BCOUSD": 0.05}            # % je Runde
TAGE = pd.bdate_range("2013-01-02", "2026-10-30")
ERG, BESTE = [], []

def familie_A(t, c, kost_rel):
    def px(ts):
        i = np.searchsorted(t + 60, ts, "right") - 1; i2 = np.maximum(i, 0)
        return np.where((i >= 0) & (ts - (t[i2] + 60) <= 600), c[i2], np.nan)
    t0 = sek(TAGE.tz_localize("UTC")); P = np.column_stack([px(t0 + h * 3600) for h in range(32)])
    out = {}
    for S in range(24):
        for L in (1, 2, 4):
            for H in (1, 2, 4):
                a, b, e = P[:, S], P[:, S + L], P[:, S + L + H]
                s_ = np.sign(b - a); mv = (e - b) / b; ok = np.isfinite(s_) & np.isfinite(mv) & (s_ != 0)
                for modus, fk in (("mit", 1), ("gegen", -1)):
                    r = np.full(len(TAGE), np.nan); r[ok] = fk * s_[ok] * mv[ok] - kost_rel(b[ok])
                    out[f"A S{S:02d} L{L} H{H} {modus}"] = (pd.Series(r, index=TAGE).dropna(), 200)
    return out

def tagesreihe(t, o, c, tz=None, oh=None, om=None, ch=17, cm=0):
    def px(ts):
        i = np.searchsorted(t + 60, ts, "right") - 1; i2 = np.maximum(i, 0)
        return np.where((i >= 0) & (ts - (t[i2] + 60) <= 600), c[i2], np.nan)
    def po(ts):
        i = np.searchsorted(t, ts); i2 = np.minimum(i, len(t) - 1)
        return np.where((i < len(t)) & (t[i2] - ts < 300), o[i2], np.nan)
    tzz = tz or "America/New_York"
    zs = sek(pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=ch, minute=cm) for d in TAGE]).tz_localize(tzz, ambiguous="NaT", nonexistent="NaT"))
    C = pd.Series(px(zs), index=TAGE)
    O = None
    if oh is not None:
        zo = sek(pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=oh, minute=om) for d in TAGE]).tz_localize(tzz, ambiguous="NaT", nonexistent="NaT"))
        O = pd.Series(po(zo), index=TAGE)
    return C, O

def familie_B(C, O, kost, swap):
    ok = C.notna() & O.notna(); C, O = C[ok], O[ok]
    nacht = (O.shift(-1) / C - 1).dropna(); tag = (C / O - 1); kN = kost(C.reindex(nacht.index).values); kT = kost(O.values)
    n_naechte = pd.Series((pd.Series(nacht.index).shift(-1) - pd.Series(nacht.index)).dt.days.values, index=nacht.index).fillna(1)
    return {"B Nacht long": (nacht - kN - swap * n_naechte, 200), "B Nacht short": (-nacht - kN - swap * n_naechte, 200),
            "B Tag long": (tag - kT, 200), "B Tag short": (-tag - kT, 200)}

def familie_C(C, kost, swap):
    C = C.dropna(); idx = C.index; ym = idx.year * 100 + idx.month
    pos = pd.Series(np.arange(len(C)), index=idx); letzte = pos.groupby(ym).max().values; out = {}
    for k in (1, 2, 3):
        for m in (1, 2, 3):
            r = []
            for L_ in letzte:
                a, b = L_ - k, L_ + m
                if a < 0 or b >= len(C): continue
                naechte = (idx[b] - idx[a]).days
                r.append((idx[a], C.iloc[b] / C.iloc[a] - 1, naechte, kost(C.iloc[a])))
            R = pd.DataFrame(r, columns=["d", "r", "n", "k"]).set_index("d")
            out[f"C ab T-{k} bis +{m} long"] = (R.r - R.k - swap * R.n, 40); out[f"C ab T-{k} bis +{m} short"] = (-R.r - R.k - swap * R.n, 40)
    return out

def rsi2(C):
    d = C.diff(); up = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def familie_D(C, kost, swap):
    C = C.dropna(); R = rsi2(C).values; v = C.values; sma = C.rolling(200).mean().values; idx = C.index; out = {}
    for lo, hi in ((5, 95), (10, 90), (15, 85)):
        for filt in (False, True):
            tr = []; i = 200
            while i < len(v) - 1:
                d_ = 0
                if R[i] < lo and (not filt or v[i] > sma[i]): d_ = 1
                elif R[i] > hi and (not filt or v[i] < sma[i]): d_ = -1
                if d_ == 0: i += 1; continue
                j = i + 1
                while j < len(v) - 1 and j - i < 5 and not ((d_ > 0 and R[j] > 50) or (d_ < 0 and R[j] < 50)): j += 1
                tr.append((idx[i], d_ * (v[j] / v[i] - 1) - kost(v[i]) - swap * (idx[j] - idx[i]).days)); i = j + 1
            T = pd.DataFrame(tr, columns=["d", "r"]).set_index("d").r
            out[f"D RSI2 {lo}/{hi}{' SMA200' if filt else ''}"] = (T, 40)
    return out

def familie_E(C, kost, swap):
    C = C.dropna(); v = C.values; idx = C.index; out = {}
    for N in (20, 55, 100):
        hi = C.rolling(N).max().shift(1).values; lo = C.rolling(N).min().shift(1).values
        hx = C.rolling(N // 2).max().shift(1).values; lx = C.rolling(N // 2).min().shift(1).values
        tr = []; posi = 0; ein = None; ie = None
        for i in range(N, len(v)):
            if posi == 1 and v[i] < lx[i] or posi == -1 and v[i] > hx[i]:
                tr.append((idx[ie], posi * (v[i] / ein - 1) - kost(ein) - swap * (idx[i] - idx[ie]).days)); posi = 0
            if posi == 0:
                if v[i] > hi[i]: posi, ein, ie = 1, v[i], i
                elif v[i] < lo[i]: posi, ein, ie = -1, v[i], i
        out[f"E Donchian {N}"] = (pd.DataFrame(tr, columns=["d", "r"]).set_index("d").r if tr else pd.Series(dtype=float), 20)
    return out

def auswerten(sym, varianten):
    rows = []
    for nm, (r, mind) in varianten.items():
        r = r.dropna(); L, P = r[r.index.year <= 2019], r[r.index.year >= 2020]
        rows.append(dict(markt=sym, familie=nm[0], variante=nm, n_L=len(L), pf_L=pf(L), t_L=tw(L), n_P=len(P), pf_P=pf(P), schnitt_P=P.mean() if len(P) else np.nan,
                         ok_L=len(L) >= mind and pf(L) > 1 and len(P) >= 30))   # Korrektur nach Lauf 1: nur Varianten mit Kursdaten im Pruefzeitraum (Datenluecken HistData)
    T = pd.DataFrame(rows)
    for fam, g in T[T.ok_L].groupby("familie"):
        BESTE.append(g.sort_values("t_L", ascending=False).iloc[0].to_dict())
    k = T[T.ok_L].sort_values("t_L", ascending=False)
    if k.empty: p(f"  {sym}: keine Variante mit Lern-PF > 1"); return
    w = k.iloc[0]; r = varianten[w.variante][0].dropna(); P = r[r.index.year >= 2020].values
    # Zufallsrichtung: Vorzeichen der Brutto-Bewegung zufaellig drehen -> Kosten bleiben; Naeherung: r_brutto = r + kost_tr
    zm = np.array([(np.where(rng.random(len(P)) < .5, 1, -1) * (P + KT[sym]) - KT[sym]).mean() for _ in range(2000)])
    pz = (np.sum(zm >= P.mean()) + 1) / 2001
    ok = pf(P) > 1.2 and P.mean() > 0 and len(P) >= 30 and pz < 0.05 / 35
    p(f"  {sym:7s}: gewaehlt [{w.variante}] Lernen n={w.n_L} PF {w.pf_L:.2f} t {w.t_L:.1f} | PRUEFEN n={len(P)} PF {pf(P):.2f} Schnitt {100 * P.mean():+.4f} % p {pz:.4f} -> {'BESTANDEN' if ok else 'nein'}")
    ERG.append((sym, w.variante, ok, pf(P), len(P)))

KT = {}
p("r785 - beste Regel je Markt (Vorab 6cb5d43). Lernen 2013-19 Auswahl, Pruefen 2020-26 einmal; Bonferroni 0,05/35")
for sym in list(FX) + list(IDX) + list(SONST):
    t, o, c = lade(sym)
    if sym in FX:
        pip = 0.01 if sym.endswith("JPY") else 0.0001; kost = (lambda x, a=FX[sym] * pip: a / np.asarray(x, float)); swap = 0.00005
        C, O = tagesreihe(t, o, c)
    elif sym in IDX:
        tz, oh, om, ch, cm, kp = IDX[sym]; kost = (lambda x, a=kp / 100: a + 0 * np.asarray(x, float)); swap = 0.0002
        C, O = tagesreihe(t, o, c, tz, oh, om, ch, cm)
    else:
        kost = (lambda x, a=SONST[sym] / 100: a + 0 * np.asarray(x, float)); swap = 0.0002 if sym != "UDXUSD" else 0.00005
        C, O = tagesreihe(t, o, c)
    KT[sym] = float(np.nanmean(kost(C.dropna().values[C.dropna().index.year >= 2020])))   # mittlere Kosten im Pruefzeitraum (fuer die Zufallsrichtung)
    V = familie_A(t, c, kost)
    if sym in IDX: V.update(familie_B(C, O, kost, swap))
    V.update(familie_C(C, kost, swap)); V.update(familie_D(C, kost, swap)); V.update(familie_E(C, kost, swap))
    auswerten(sym, V)
p("\n=============== ERGEBNIS r785: " + f"{sum(e[2] for e in ERG)} von {len(ERG)} Maerkten bestanden" + (": " + ", ".join(f"{e[0]} [{e[1]}]" for e in ERG if e[2]) if any(e[2] for e in ERG) else ""))
fam = pd.DataFrame(ERG, columns=["markt", "variante", "ok", "pf_P", "n_P"]); p("  gewaehlte Familien: " + fam.variante.str[0].value_counts().to_dict().__repr__())
p(f"  Pruef-PF der gewaehlten Varianten: Median {fam.pf_P.median():.2f}, > 1 bei {int((fam.pf_P > 1).sum())} von {len(fam)}")
pd.DataFrame(BESTE).to_csv("backtest/nacht/r785_beste_je_familie.csv", index=False)
open("backtest/nacht/r785_log.txt", "w").write("\n".join(LOG) + "\n")
