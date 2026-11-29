#!/usr/bin/env python3
# r784: weitere FTMO-Maerkte - genau nach r784_vorab.json (Commit 1d8d6f5). Aufruf aus chat-trading/: python3 backtest/nacht/r784_ftmo_maerkte.py [F1 F2 F3]
import sys, os, glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
rng = np.random.default_rng(784); LOG = []; NZ = 1000
FAM = sys.argv[1:] or ["F1", "F2", "F3"]
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
def lade(sym):
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym.upper()}_1m/*.parquet"))
    if len(fs) < 10: return None
    return pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("t").sort_values("t").reset_index(drop=True)
def oeffnung(d):
    t, o = d.t.values.astype(np.int64), d.o.values
    def f(ts):
        i = np.searchsorted(t, ts); i2 = np.minimum(i, len(t) - 1)
        return np.where((i < len(t)) & (t[i2] - ts < 300), o[i2], np.nan)
    return f
ERG = []

# =============================================================== F1 Yen-Kreuze am Monatsletzten
if "F1" in FAM:
    U = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob("backtest/daten/hd_usdjpy_*_1m.parquet"))]).sort_values("t").drop_duplicates("t")
    pU = oeffnung(U); del U
    tage = pd.bdate_range("2013-01-02", "2026-10-31")
    fz = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC")); da = ~np.isnan(pU(fz)); tage, fz = tage[da], fz[da]
    me = pd.Series(tage).groupby([tage.year, tage.month]).transform("max").values == tage.values
    got = set(tage[me])
    for y in range(2013, 2027):
        for m in range(1, 13):
            for dd in (5, 10, 15, 20, 25, 30):
                try: x = pd.Timestamp(y, m, dd)
                except ValueError: continue
                while x.weekday() >= 5: x -= pd.Timedelta(days=1)
                got.add(x)
    gt = np.array([x in got for x in tage])
    jahr = tage.year.values
    uj = pd.Series((pU(fz) - pU(fz + 7200) - 0.010) / pU(fz), index=tage)
    KO1 = {"EURJPY": 1.8, "GBPJPY": 2.8, "AUDJPY": 1.8, "CADJPY": 2.3, "CHFJPY": 2.8, "NZDJPY": 2.8}
    p("=============== F1 Yen-Kreuze: SHORT 00:55 -> 02:55 UTC am Monatsletzten (Regel des USDJPY-Bots, unveraendert)")
    KORB = {}
    for sym, kp in KO1.items():
        d = lade(sym)
        if d is None: p(f"  {sym}: keine Daten"); continue
        f = oeffnung(d); kost = kp * 0.01
        def ret(a0): return (f(a0) - f(a0 + 7200) - kost) / f(a0)
        r = ret(fz); rm = r[me]; jm = jahr[me]
        zm = []
        while len(zm) < NZ:
            dd = int(rng.integers(-720, 721))
            if abs(dd) < 300: continue
            rr = ret(fz[me] + dd * 60); rr = rr[np.isfinite(rr)]
            if len(rr) > 0.8 * np.isfinite(rm).sum(): zm.append(rr.mean())
        pz = (np.sum(np.array(zm) >= np.nanmean(rm)) + 1) / (NZ + 1)
        a, b = pf(rm[jm <= 2019]), pf(rm[jm >= 2020])
        ok = pf(rm) > 1.3 and a > 1 and b > 1 and pz < 0.05
        rg = r[gt]
        p(f"  {sym}: n={np.isfinite(rm).sum()} Schnitt {100 * np.nanmean(rm):+.4f} % PF {pf(rm):.2f} | 2013-19 {a:.2f} | 2020-26 {b:.2f} | Kontrolle p {pz:.3f} | "
          f"(Gotobi: n={np.isfinite(rg).sum()} PF {pf(rg):.2f}) -> {'BESTANDEN' if ok else 'nein'}")
        ERG.append(("F1", sym, ok)); KORB[sym] = pd.Series(rm, index=tage[me])
    if KORB:
        K = pd.DataFrame(KORB); kb = K.mean(axis=1, skipna=True)
        p(f"  Yen-Korb (Mittel): PF {pf(kb):.2f} | 2013-19 {pf(kb[kb.index.year <= 2019]):.2f} | 2020-26 {pf(kb[kb.index.year >= 2020]):.2f}")
        j = pd.concat([kb.rename("korb"), uj[me].rename("usdjpy")], axis=1).dropna()
        p(f"  Korrelation Korb <-> USDJPY-Trade: {j.corr().iloc[0, 1]:+.2f}; Korrelationen einzeln: " + " | ".join(f"{c} {K[c].corr(uj[me]):+.2f}" for c in K))

# =============================================================== Sitzungs-Motor (F2/F3)
def sitzung(d, tz, oh, om, ch, cm, kost_preis, mitB=True, bmin=150, imp=15):
    z = pd.to_datetime(d.t.values, unit="s", utc=True).tz_convert(tz)
    mi = (z.hour * 60 + z.minute).values; o_, c_ = oh * 60 + om, ch * 60 + cm
    m = (mi >= o_) & (mi < c_)
    dat = z.tz_localize(None).normalize().values[m]; mi = mi[m]
    O, H, L, C = d.o.values[m], d.h.values[m], d.l.values[m], d.c.values[m]
    u, st = np.unique(dat, return_index=True); en = np.r_[st[1:], len(dat)]
    rngs, rows = [], []; prevH = prevL = np.nan
    for k in range(len(u)):
        s0, s1 = st[k], en[k]; mm = mi[s0:s1]
        if len(mm) < 0.6 * (c_ - o_) or mm[0] != o_:
            continue
        o, h, l, c = O[s0:s1], H[s0:s1], L[s0:s1], C[s0:s1]
        atr = np.mean(rngs[-14:]) if len(rngs) >= 10 else np.nan
        ende = np.searchsorted(mm, c_ - 5)                       # Ausstieg zur Eroeffnung dieser Kerze
        if np.isfinite(atr) and ende < len(mm):
            kand = []
            i14 = np.searchsorted(mm, o_ + imp, "right") - 1; i15 = np.searchsorted(mm, o_ + imp)
            if mm[i14] >= o_ + imp - 3 and i15 < ende:
                mv = c[i14] - o[0]
                if abs(mv) > 0.15 * atr: kand.append((i15, "A", np.sign(mv), o[i15], 0.25 * atr, True))
            if mitB and np.isfinite(prevH):
                ib = np.searchsorted(mm, o_ + bmin)
                if o[0] < prevH:
                    w = np.nonzero(h[:ib] > prevH)[0]
                    if len(w) and w[0] < ende: kand.append((w[0], "B", 1.0, max(prevH, o[w[0]]), 0.3 * atr, w[0] == 0 or o[w[0]] > prevH))
                if o[0] > prevL:
                    w = np.nonzero(l[:ib] < prevL)[0]
                    if len(w) and w[0] < ende: kand.append((w[0], "B", -1.0, min(prevL, o[w[0]]), 0.3 * atr, w[0] == 0 or o[w[0]] < prevL))
            kand.sort(key=lambda x: x[0]); frei = -1; sperre = False
            for (ie, typ, dr, E, sd, an_open) in kand:
                if sperre or ie <= frei: continue
                res = []
                for d_ in (dr, -dr):
                    stp, zl = E - d_ * sd, E + d_ * 2 * sd
                    hs = (l[ie:ende] <= stp) if d_ > 0 else (h[ie:ende] >= stp)
                    ht = (h[ie:ende] >= zl) if d_ > 0 else (l[ie:ende] <= zl)
                    if not an_open: ht = ht.copy(); ht[0] = False      # Einstieg mitten in der Kerze: Ziel erst ab der naechsten
                    js = np.argmax(hs) if hs.any() else 10 ** 9; jt = np.argmax(ht) if ht.any() else 10 ** 9
                    if js == 10 ** 9 and jt == 10 ** 9: R, ix = d_ * (o[ende] - E) / sd, ende
                    elif js <= jt: R, ix = -1.0, ie + js
                    else: R, ix = 2.0, ie + jt
                    res.append((R - kost_preis(E) / sd, ix))
                rows.append((pd.Timestamp(u[k]), typ, dr, res[0][0], res[1][0])); frei = res[0][1]
                if res[0][0] < -0.5: sperre = True
        rngs.append(h.max() - l.min()); prevH, prevL = h.max(), l.min()
    return pd.DataFrame(rows, columns=["dat", "typ", "dir", "R", "R_gegen"])

def bewerte(fam, sym, T):
    if len(T) == 0: p(f"  {sym}: keine Trades"); return
    y = T.dat.dt.year; L, P = T[y <= 2019], T[y >= 2020]
    if len(P) < 30 or len(L) < 30: p(f"  {sym}: zu wenig Trades (L {len(L)}, P {len(P)})"); return
    ist = P.R.mean(); a, b = P.R.values, P.R_gegen.values
    zm = np.array([np.where(rng.random(len(a)) < .5, a, b).mean() for _ in range(2000)]); pz = (np.sum(zm >= ist) + 1) / 2001
    ok = pf(L.R) > 1.2 and pf(P.R) > 1.2 and pz < 0.05
    jahre = T.dat.dt.year.nunique()
    p(f"  {sym}: {len(T) / jahre:.0f} Trades/Jahr | Lernen n={len(L)} {L.R.mean():+.3f} R PF {pf(L.R):.2f} | Pruefen n={len(P)} {P.R.mean():+.3f} R PF {pf(P.R):.2f} | "
      f"A PF {pf(T[T.typ == 'A'].R):.2f} B PF {pf(T[T.typ == 'B'].R):.2f} | Zufallsrichtung p {pz:.3f} -> {'BESTANDEN' if ok else 'nein'}")
    ERG.append((fam, sym, ok)); T.assign(fam=fam, sym=sym).to_csv(SAMMEL, mode="a", header=not os.path.exists(SAMMEL), index=False)

def zeitprobe(d, tz, oh, om):
    z = pd.to_datetime(d.t.values, unit="s", utc=True).tz_convert(tz); mi = (z.hour * 60 + z.minute).values; mo = z.month.values
    ab = np.abs(d.c.values - d.o.values) / d.o.values; o_ = oh * 60 + om; out = []
    for nm, mk in (("Sommer", (mo >= 6) & (mo <= 8)), ("Winter", (mo == 12) | (mo <= 2))):
        s = pd.Series(ab[mk]).groupby(mi[mk]).mean().reindex(range(o_ - 75, o_ + 76)); out.append(f"{nm} Spitze bei {int(s.idxmax()) - o_:+d} Min")
    return ", ".join(out)

SAMMEL = f"backtest/nacht/r784_trades_{chr(95).join(FAM)}.csv"
if ("F2" in FAM or "F3" in FAM) and os.path.exists(SAMMEL): os.remove(SAMMEL)
if "F2" in FAM:
    p("\n=============== F2 Index-Eroeffnung je Boerse (Nasdaq-Kern A+B, skalenfrei; NSXUSD = Kontrolle)")
    IDX = {"NSXUSD": ("America/New_York", 9, 30, 16, 0, 0.01), "SPXUSD": ("America/New_York", 9, 30, 16, 0, 0.01),
           "GRXEUR": ("Europe/Berlin", 9, 0, 17, 30, 0.008), "FRXEUR": ("Europe/Paris", 9, 0, 17, 30, 0.015), "ETXEUR": ("Europe/Berlin", 9, 0, 17, 30, 0.03),
           "UKXGBP": ("Europe/London", 8, 0, 16, 30, 0.015), "JPXJPY": ("Asia/Tokyo", 9, 0, 15, 0, 0.03), "AUXAUD": ("Australia/Sydney", 10, 0, 16, 0, 0.03),
           "HKXHKD": ("Asia/Hong_Kong", 9, 30, 16, 0, 0.04)}
    for sym, (tz, oh, om, ch, cm, kp) in IDX.items():
        d = lade(sym)
        if d is None: p(f"  {sym}: keine Daten"); continue
        p(f"  {sym}: Daten ab {pd.to_datetime(d.t.iloc[0], unit='s').date()} | Zeitprobe (groesste Bewegung je Minute um die Eroeffnung): {zeitprobe(d, tz, oh, om)}")
        bewerte("F2", sym, sitzung(d, tz, oh, om, ch, cm, lambda E, kp=kp: kp / 100 * E))
if "F3" in FAM:
    p("\n=============== F3 Devisen: Eroeffnungsimpuls zur London-Eroeffnung 08:00 (nur A)")
    KO3 = {"GBPUSD": 1.3, "AUDUSD": 1.2, "USDCAD": 1.5, "USDCHF": 1.5, "NZDUSD": 1.6, "EURGBP": 1.5, "EURCHF": 1.8, "EURAUD": 2.3, "EURCAD": 2.3,
           "GBPAUD": 2.8, "GBPCAD": 2.8, "GBPCHF": 2.8, "AUDCAD": 2.1, "AUDNZD": 2.3, "AUDCHF": 2.3, "NZDCAD": 2.8,
           "EURJPY": 1.8, "GBPJPY": 2.8, "AUDJPY": 1.8, "CADJPY": 2.3, "CHFJPY": 2.8, "NZDJPY": 2.8}
    for sym, kp in KO3.items():
        d = lade(sym)
        if d is None: p(f"  {sym}: keine Daten"); continue
        pip = 0.01 if sym.endswith("JPY") else 0.0001
        bewerte("F3", sym, sitzung(d, "Europe/London", 8, 0, 17, 0, lambda E, c=kp * pip: c, mitB=False))
p("\n=============== ERGEBNIS r784")
for fam in ("F1", "F2", "F3"):
    e = [x for x in ERG if x[0] == fam]
    if e: p(f"  {fam}: {sum(x[2] for x in e)} von {len(e)} bestanden" + (": " + ", ".join(x[1] for x in e if x[2]) if any(x[2] for x in e) else ""))
open(f"backtest/nacht/r784_log_{'_'.join(FAM)}.txt", "w").write("\n".join(LOG) + "\n")
