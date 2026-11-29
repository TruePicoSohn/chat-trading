#!/usr/bin/env python3
# r786: fuenf neue Strategie-Klassen - genau nach r786_vorab.json (Commit fd0afc2). Aufruf aus chat-trading/.
import sys, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "backtest/nacht")
import numpy as np, pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
import kalender
rng = np.random.default_rng(786); LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def pf(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
def zufall_p(r, kost, n=2000):
    r = np.asarray(r, float); r = r[np.isfinite(r)]; br = r + kost
    zm = np.array([(np.where(rng.random(len(r)) < .5, 1, -1) * br - kost).mean() for _ in range(n)]); return (np.sum(zm >= r.mean()) + 1) / (n + 1)
CACHE = {}
def lade(sym):
    if sym in CACHE: return CACHE[sym]
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/btc/histdata/{sym}_1m/*.parquet"))
    d = pd.concat([pd.read_parquet(f, columns=["t", "o", "c"]) for f in fs]).drop_duplicates("t").sort_values("t")
    t, o, c = d.t.values.astype(np.int64), d.o.values.astype(float), d.c.values.astype(float)
    def px(ts):
        i = np.searchsorted(t + 60, ts, "right") - 1; i2 = np.maximum(i, 0); return np.where((i >= 0) & (ts - (t[i2] + 60) <= 600), c[i2], np.nan)
    def po(ts):
        i = np.searchsorted(t, ts); i2 = np.minimum(i, len(t) - 1); return np.where((i < len(t)) & (t[i2] - ts < 300), o[i2], np.nan)
    CACHE[sym] = (px, po); return px, po
def zeit(daten, tz, hh, mm):
    return sek(pd.DatetimeIndex([pd.Timestamp(pd.Timestamp(d).date()).replace(hour=hh, minute=mm) for d in daten]).tz_localize(tz, ambiguous="NaT", nonexistent="NaT"))
FXPIP = {"EURJPY": 1.8, "GBPJPY": 2.8, "AUDJPY": 1.8, "CADJPY": 2.3, "CHFJPY": 2.8, "NZDJPY": 2.8, "USDJPY": 1.3, "EURUSD": 1.1, "GBPUSD": 1.3, "AUDUSD": 1.2,
         "USDCAD": 1.5, "USDCHF": 1.5, "NZDUSD": 1.6, "EURGBP": 1.5, "EURCHF": 1.8, "EURAUD": 2.3, "EURCAD": 2.3, "GBPAUD": 2.8, "GBPCAD": 2.8, "GBPCHF": 2.8,
         "AUDCAD": 2.1, "AUDNZD": 2.3, "AUDCHF": 2.3, "NZDCAD": 2.8}
IDX = {"NSXUSD": ("America/New_York", 9, 30, 16, 0, 0.01), "SPXUSD": ("America/New_York", 9, 30, 16, 0, 0.01), "GRXEUR": ("Europe/Berlin", 9, 0, 17, 30, 0.008),
       "FRXEUR": ("Europe/Paris", 9, 0, 17, 30, 0.015), "UKXGBP": ("Europe/London", 8, 0, 16, 30, 0.015), "JPXJPY": ("Asia/Tokyo", 9, 0, 15, 0, 0.03),
       "AUXAUD": ("Australia/Sydney", 10, 0, 16, 0, 0.03), "HKXHKD": ("Asia/Hong_Kong", 9, 30, 16, 0, 0.04)}
SONST = {"UDXUSD": 0.03, "XAGUSD": 0.10, "WTIUSD": 0.05, "BCOUSD": 0.05}
def kost_fx(sym, preis): return FXPIP[sym] * (0.01 if sym.endswith("JPY") else 0.0001) / np.asarray(preis, float)

# ============================================================ S1 NFP-Fade
hol = set(USFederalHolidayCalendar().holidays("2012-01-01", "2027-12-31"))
def nfp_regel(y, m):
    d12 = pd.Timestamp(y, m, 12); sun = d12 - pd.Timedelta(days=(d12.weekday() + 1) % 7); sat = sun + pd.Timedelta(days=6)
    fr = sat + pd.Timedelta(days=(4 - sat.weekday()) % 7 or 7); rel = fr + pd.Timedelta(days=14)
    if rel.month == 1 and rel.day <= 3: rel += pd.Timedelta(days=7)
    while rel in hol: rel -= pd.Timedelta(days=1)
    return rel
alt = [nfp_regel(y, m) for y in range(2012, 2021) for m in range(1, 13)]
alt = [d for d in alt if 2013 <= d.year <= 2020]
alt = [pd.Timestamp("2013-10-22") if d == pd.Timestamp("2013-10-04") else pd.Timestamp("2013-11-08") if d == pd.Timestamp("2013-11-01") else d for d in alt]
NFP = pd.DatetimeIndex(sorted(set(alt) | {pd.Timestamp(x) for x in kalender.NFP if pd.Timestamp(x) <= pd.Timestamp("2026-10-31")}))
p(f"r786 - fuenf neue Strategie-Klassen (Vorab fd0afc2)\n\n=============== S1 NFP-Fade (r310b unveraendert), {len(NFP)} NFP-Tage 2013-2026")
s1_ok = True
for sym in ("NSXUSD", "SPXUSD", "GRXEUR", "FRXEUR", "UKXGBP", "EURUSD", "USDJPY", "GBPUSD"):
    px, po = lade(sym)
    a, b = px(zeit(NFP, "America/New_York", 8, 30)), px(zeit(NFP, "America/New_York", 8, 45))
    if sym in IDX and IDX[sym][0] != "America/New_York": tz, _, _, ch, cm, _ = IDX[sym]; e = px(zeit(NFP, tz, ch, cm))
    else: e = px(zeit(NFP, "America/New_York", 16, 0))
    k = (IDX[sym][5] / 100 + 0 * b) if sym in IDX else kost_fx(sym, b)
    r = pd.Series(-np.sign(b - a) * (e - b) / b - k, index=NFP); ok = np.isfinite(r.values) & (np.sign(b - a) != 0); r = r[ok]; k = pd.Series(k, index=NFP)[ok]
    A, B = r[r.index.year <= 2020], r[r.index.year >= 2021]
    pz = zufall_p(A.values, k[A.index].values)
    hpt = sym in ("NSXUSD", "SPXUSD")
    if hpt: s1_ok = s1_ok and pf(A) > 1.3 and pz < 0.05
    p(f"  {sym}{' (HAUPT)' if hpt else ''}: 2013-20 n={len(A)} PF {pf(A):.2f} Schnitt {100 * A.mean():+.3f} % p {pz:.3f} | 2021-26 n={len(B)} PF {pf(B):.2f} | Jahre plus {int((r.groupby(r.index.year).sum() > 0).sum())}/{r.index.year.nunique()}")
p(f"  -> S1 {'BESTANDEN' if s1_ok else 'nicht bestanden'}")

# ============================================================ Tagesschluesse 17:00 NY (Devisen) fuer S2/S5
TAGE = pd.bdate_range("2013-01-02", "2026-10-30")
def tagesschluss(sym):
    px, po = lade(sym)
    if sym in IDX:
        tz, oh, om, ch, cm, kp = IDX[sym]; return pd.Series(px(zeit(TAGE, tz, ch, cm)), index=TAGE)
    return pd.Series(px(zeit(TAGE, "America/New_York", 17, 0)), index=TAGE)
MAJ = {"EUR": ("EURUSD", 1), "GBP": ("GBPUSD", 1), "AUD": ("AUDUSD", 1), "NZD": ("NZDUSD", 1), "JPY": ("USDJPY", -1), "CAD": ("USDCAD", -1), "CHF": ("USDCHF", -1)}
CC = {}
for cur, (sym, vz) in MAJ.items():
    s = tagesschluss(sym); CC[cur] = s if vz == 1 else 1 / s
CUR = pd.DataFrame(CC); CUR["USD"] = 1.0

# ============================================================ S2 Waehrungs-Momentum (Querschnitt, monatlich)
p("\n=============== S2 Waehrungs-Momentum: long 2 staerkste / short 2 schwaechste Waehrungen, monatlich")
M = CUR.ffill().groupby([CUR.index.year, CUR.index.month]).last(); M.index = pd.PeriodIndex([pd.Period(f"{y}-{m:02d}", "M") for y, m in M.index])
RM = M.pct_change()
def s2(L, zufall=False):
    out, alt_l, alt_s = [], set(), set()
    for i in range(L + 1, len(RM) - 1):
        if zufall: o_ = list(rng.permutation(RM.columns))
        else: sig = (1 + RM.iloc[i - L + 1:i + 1]).prod() - 1; o_ = list(sig.sort_values(ascending=False).index)
        lo, sh = set(o_[:2]), set(o_[-2:]); nxt = RM.iloc[i + 1]
        wechsel = len(lo - alt_l) + len(sh - alt_s); alt_l, alt_s = lo, sh
        out.append((RM.index[i + 1], nxt[list(lo)].mean() - nxt[list(sh)].mean() - wechsel * 0.0002 * 0.5 - 0.00005 * 21 * 2))
    return pd.Series(dict(out))
def sh_(x): x = x.dropna(); return x.mean() / x.std() * np.sqrt(12) if len(x) > 6 and x.std() > 0 else np.nan
erg2 = {}
for L in (1, 3, 6, 12):
    r = s2(L); a, b = r[r.index.year <= 2019], r[r.index.year >= 2020]; erg2[L] = (sh_(a), sh_(b))
    p(f"  L={L:2d} Monate: Sharpe Lernen {sh_(a):+.2f} | Pruefen {sh_(b):+.2f} | Rendite/Jahr Pruefen {12 * 100 * b.mean():+.1f} % (bei Brutto-Hebel 2)")
mL, mP = np.nanmean([v[0] for v in erg2.values()]), np.nanmean([v[1] for v in erg2.values()])
zp = []
for _ in range(1000):
    r = s2(1, zufall=True); zp.append(sh_(r[r.index.year >= 2020]))
pz2 = (np.sum(np.array(zp) >= mP) + 1) / 1001
s2_ok = mL > 0.4 and mP > 0.4 and sum(v[0] > 0 and v[1] > 0 for v in erg2.values()) >= 3 and pz2 < 0.05
p(f"  Mittel Sharpe Lernen {mL:+.2f} | Pruefen {mP:+.2f} | Zufalls-Rangfolgen p {pz2:.3f} -> S2 {'BESTANDEN' if s2_ok else 'nicht bestanden'}")

# ============================================================ S3 Waehrungsstaerke Asien -> London
p("\n=============== S3 Waehrungsstaerke 00-07 UTC -> staerkste gegen schwaechste 07-12 / 07-15 UTC")
def cur_zeit(hh):
    out = {}
    for cur, (sym, vz) in MAJ.items():
        px, _ = lade(sym); v = px(sek((TAGE + pd.Timedelta(hours=hh)).tz_localize("UTC"))); out[cur] = v if vz == 1 else 1 / v
    D = pd.DataFrame(out, index=TAGE); D["USD"] = 1.0; return D
C0, C7, C12, C15 = cur_zeit(0), cur_zeit(7), cur_zeit(12), cur_zeit(15)
st = C7 / C0 - 1; st = st.sub(st.mean(axis=1), axis=0); ok3 = st.notna().all(axis=1)
best3, best_t, ERG3 = None, -np.inf, {}
for ende, CE in (("12", C12), ("15", C15)):
    w = CE / C7 - 1
    for modus, fk in (("mit", 1), ("gegen", -1)):
        rows = []
        for d in TAGE[ok3.values]:
            s_ = st.loc[d]; hi, lo = s_.idxmax(), s_.idxmin(); x = w.loc[d, hi] - w.loc[d, lo]
            if np.isfinite(x): rows.append((d, fk * x - 0.00025))
        r = pd.Series(dict(rows)); ERG3[(ende, modus)] = r; a = r[r.index.year <= 2019]
        tw = a.mean() / a.std() * np.sqrt(len(a)); p(f"  07->{ende} UTC {modus:5s}: Lernen n={len(a)} PF {pf(a):.2f} | Pruefen PF {pf(r[r.index.year >= 2020]):.2f}")
        if tw > best_t and pf(a) > 1: best3, best_t = (ende, modus), tw
if best3:
    r = ERG3[best3]; b = r[r.index.year >= 2020]; pz3 = zufall_p(b.values, 0.00025); s3_ok = pf(b) > 1.2 and pz3 < 0.05
    p(f"  gewaehlt 07->{best3[0]} {best3[1]}: Pruefen n={len(b)} PF {pf(b):.2f} p {pz3:.3f} -> S3 {'BESTANDEN' if s3_ok else 'nicht bestanden'}")
else: s3_ok = False; p("  keine Variante mit Lern-PF > 1 -> S3 nicht bestanden")

# ============================================================ S4 US-Tag -> Asien-Tag
p("\n=============== S4 S&P-Kassasitzung -> naechste Asien-Kassasitzung (Eroeffnung -> Schluss)")
pxS, poS = lade("SPXUSD"); spx = pd.Series(pxS(zeit(TAGE, "America/New_York", 16, 0)) / poS(zeit(TAGE, "America/New_York", 9, 30)) - 1, index=TAGE).dropna()
s4_ok = False
for sym in ("JPXJPY", "HKXHKD", "AUXAUD"):
    tz, oh, om, ch, cm, kp = IDX[sym]; px, po = lade(sym)
    ar = pd.Series(px(zeit(TAGE, tz, ch, cm)) / po(zeit(TAGE, tz, oh, om)) - 1, index=TAGE).dropna()
    pos = np.searchsorted(spx.index.values, ar.index.values, "left") - 1; okk = pos >= 0
    sig = np.sign(spx.values[pos[okk]]); ar = ar[okk]
    for modus, fk in (("mit", 1), ("gegen", -1)):
        r = pd.Series(fk * sig * ar.values - kp / 100, index=ar.index); a, b = r[r.index.year <= 2019], r[r.index.year >= 2020]
        pz = zufall_p(b.values, kp / 100); okv = pf(a) > 1.2 and pf(b) > 1.2 and pz < 0.05 / 6; s4_ok = s4_ok or okv
        p(f"  {sym} {modus:5s}: Lernen n={len(a)} PF {pf(a):.2f} | Pruefen n={len(b)} PF {pf(b):.2f} p {pz:.3f} -> {'BESTANDEN' if okv else 'nein'}")

# ============================================================ S5 Trendkorb 36 Maerkte (r778-Regel)
p("\n=============== S5 Trendkorb (r778-Regel) auf 36 Maerkten")
C, KO, SW = {}, {}, {}
for sym in list(FXPIP) + list(IDX) + list(SONST):
    s = tagesschluss(sym); C[sym] = s
    KO[sym] = (kost_fx(sym, s.values) if sym in FXPIP else np.full(len(s), (IDX[sym][5] if sym in IDX else SONST[sym]) / 100))
    SW[sym] = 0.00005 if sym in FXPIP or sym == "UDXUSD" else 0.0002
C = pd.DataFrame(C); KOS = pd.DataFrame(KO, index=C.index)
R = C / C.shift(1) - 1; R[(C.shift(1).isna()) | C.isna()] = np.nan; VOL = R.rolling(60, min_periods=40).std(); SWS = pd.Series(SW)
def korb(shift=0):
    sig = sum(np.sign(C / C.shift(L) - 1) for L in (20, 60, 120, 250)) / 4; pos = sig * 0.005 / VOL
    if shift: pos = pd.DataFrame(np.roll(pos.values, shift, axis=0), index=pos.index, columns=pos.columns)
    pos = pos.where(np.isfinite(pos)); held = pos.shift(1)
    netto = (held * R - (pos.fillna(0).diff().abs() * KOS).shift(1) - held.abs() * SWS).where(held.notna() & R.notna())
    return netto.mean(axis=1, skipna=True)
def shd(x): x = x.dropna(); return x.mean() / x.std() * np.sqrt(252)
port = korb(); sL, sP = shd(port[port.index.year <= 2019]), shd(port[port.index.year >= 2020])
ktr = np.array([shd(korb(int(rng.integers(60, 501)))[lambda s: s.index.year >= 2020]) for _ in range(200)]); pz5 = (np.sum(ktr >= sP) + 1) / 201
s5_ok = sL > 0.5 and sP > 0.5 and pz5 < 0.05
p(f"  Korb-Sharpe Lernen {sL:+.2f} | Pruefen {sP:+.2f} | Kontrolle p {pz5:.3f} -> S5 {'BESTANDEN' if s5_ok else 'nicht bestanden'}")
p("  je Jahr (Rendite bei 0,5 % Tages-Schwankung je Markt): " + " | ".join(f"{y} {100 * g.sum():+.1f} %" for y, g in port.groupby(port.index.year)))
p(f"\n=============== ERGEBNIS r786: S1 {'JA' if s1_ok else 'nein'} | S2 {'JA' if s2_ok else 'nein'} | S3 {'JA' if s3_ok else 'nein'} | S4 {'JA' if s4_ok else 'nein'} | S5 {'JA' if s5_ok else 'nein'}")
open("backtest/nacht/r786_log.txt", "w").write("\n".join(LOG) + "\n")
