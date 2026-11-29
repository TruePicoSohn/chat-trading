#!/usr/bin/env python3
# r787: CFTC-COT-Strategien - genau nach r787_vorab.json (Commit 22e23b8). Aufruf aus chat-trading/.
import sys, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd
from lesen import histdata_echt_utc
rng = np.random.default_rng(787); LOG = []
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
TAGE = pd.bdate_range("2000-01-03", "2026-10-30")
# ---------------------------------------------------------------- Kurse (Tagesschluss)
FX = pd.read_csv("backtest/daten/fx_tage_2000_2026.csv", parse_dates=["datum"]).set_index("datum").reindex(TAGE)
def schluss_aus(t, c, tz, hh, mm, maxalt=1800):
    zs = sek(pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=hh, minute=mm) for d in TAGE]).tz_localize(tz, ambiguous="NaT", nonexistent="NaT"))
    i = np.searchsorted(t + 60, zs, "right") - 1; i2 = np.maximum(i, 0); return pd.Series(np.where((i >= 0) & (zs - (t[i2] + 60) <= maxalt), c[i2], np.nan), index=TAGE)
def lade_m1(sym):
    fs = sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet")) or sorted(glob.glob(f"/home/user/btc/histdata/{sym}_1m/*.parquet"))
    d = pd.concat([pd.read_parquet(f, columns=["t", "c"]) for f in fs]).drop_duplicates("t").sort_values("t"); return d.t.values.astype(np.int64), d.c.values.astype(float)
K = {s: FX[s] for s in FX.columns}
Z = np.load(SP + "gold5s.npz"); tg = (histdata_echt_utc(Z["t"].astype(np.int64) * 1000) // 1000).astype(np.int64); q = Z["q"]
mg = (q[:, 3].astype(np.float64) + q[:, 7]) / 2; del q, Z; o_ = np.argsort(tg, kind="stable"); tg, mg = tg[o_], mg[o_]
K["XAUUSD"] = schluss_aus(tg - 60, mg, "America/New_York", 17, 0); del tg, mg
for s in ("XAGUSD", "WTIUSD", "UDXUSD"): K[s] = schluss_aus(*lade_m1(s), "America/New_York", 17, 0)
K["NSXUSD"] = schluss_aus(*lade_m1("NSXUSD"), "America/New_York", 16, 0); K["SPXUSD"] = schluss_aus(*lade_m1("SPXUSD"), "America/New_York", 16, 0)
K["JPXJPY"] = schluss_aus(*lade_m1("JPXJPY"), "Asia/Tokyo", 15, 0)
KURS = pd.DataFrame(K)
MAP = {"EURUSD": ("EUR", 1), "GBPUSD": ("GBP", 1), "AUDUSD": ("AUD", 1), "NZDUSD": ("NZD", 1), "USDJPY": ("JPY", -1), "USDCHF": ("CHF", -1), "USDCAD": ("CAD", -1),
       "XAUUSD": ("GOLD", 1), "XAGUSD": ("SILBER", 1), "WTIUSD": ("WTI", 1), "NSXUSD": ("US100", 1), "SPXUSD": ("US500", 1), "JPXJPY": ("JP225", 1), "UDXUSD": ("DXY", 1)}
FXL = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF", "USDCAD"]
PIP = {"EURUSD": 1.1, "GBPUSD": 1.3, "AUDUSD": 1.2, "NZDUSD": 1.6, "USDJPY": 1.3, "USDCHF": 1.5, "USDCAD": 1.5}
KOSTP = {"XAUUSD": 0.0003, "XAGUSD": 0.0010, "WTIUSD": 0.0005, "NSXUSD": 0.0001, "SPXUSD": 0.0001, "JPXJPY": 0.0003, "UDXUSD": 0.0003}
HALT = {s: (0.00005 if s in FXL or s == "UDXUSD" else 0.0002) for s in MAP}
# ---------------------------------------------------------------- COT
C = pd.read_csv("backtest/daten/cot_auszug_r787.csv", parse_dates=["datum"])
C["spec"] = (C.nc_l - C.nc_s) / C.oi; C["komm"] = (C.c_l - C.c_s) / C.oi
SPERRE = ((C.datum >= "2013-09-24") & (C.datum <= "2013-10-15")) | ((C.datum >= "2018-12-18") & (C.datum <= "2019-02-26"))
def z156(x): return (x - x.rolling(156, min_periods=104).mean()) / x.rolling(156, min_periods=104).std()
def signale(g):
    g = g.sort_values("datum").set_index("datum"); zs, zk = z156(g.spec), z156(g.komm)
    S = pd.DataFrame({"C1": np.where(zs > 1.5, -1, np.where(zs < -1.5, 1, 0)), "C2": np.sign(g.spec - g.spec.shift(4)),
                      "C3": np.where(zk > 1.5, 1, np.where(zk < -1.5, -1, 0)), "C4": np.sign(g.spec)}, index=g.index)
    S[zs.isna()] = S[zs.isna()].assign(C1=np.nan, C3=np.nan); S.loc[g.spec.shift(4).isna(), "C2"] = np.nan
    return S
SIG = {m: signale(g) for m, g in C.groupby("markt")}
sperr_daten = set(C.datum[SPERRE])
# ---------------------------------------------------------------- Wochenrenditen je Markt
def wochen(sym, fam, shift=0):
    mk, vz = MAP[sym]; S = SIG[mk][fam].copy()
    if shift: S = pd.Series(np.roll(S.values, shift), index=S.index)
    S[S.index.isin(sperr_daten)] = 0
    kurs = KURS[sym].dropna()
    if kurs.empty: return pd.Series(dtype=float)
    ein = np.searchsorted(kurs.index.values, (S.index + pd.Timedelta(days=6)).values)          # Montag nach Veroeffentlichung (oder spaeter)
    ok = ein < len(kurs); S, ein = S[ok], ein[ok]
    pos = vz * S.values; rows = []; alt = 0.0
    for k in range(len(ein) - 1):
        a, b = ein[k], ein[k + 1]
        if b <= a or not np.isfinite(pos[k]): alt = 0.0; continue
        p0, p1 = kurs.values[a], kurs.values[b]; d_ = pos[k]
        kost = (PIP[sym] * (0.01 if sym.endswith("JPY") else 0.0001) / p0) if sym in FXL else KOSTP[sym]
        tage = (kurs.index[b] - kurs.index[a]).days
        r = d_ * (p1 / p0 - 1) - abs(d_ - alt) * kost / 2 - abs(d_) * HALT[sym] * tage      # je Einheit Wechsel eine halbe Runde
        rows.append((kurs.index[a], r, p1 / p0 - 1)); alt = d_
    W = pd.DataFrame(rows, columns=["d", "r", "roh"]).set_index("d")
    vol = W.roh.rolling(52, min_periods=26).std().shift(1)
    return (W.r / vol).dropna()
def korb(markets, fam, shift_fn=None):
    R = pd.DataFrame({s: wochen(s, fam, shift_fn() if shift_fn else 0) for s in markets})
    R.index = R.index.to_period("W-MON").to_timestamp() if len(R) else R.index
    return R.groupby(level=0).mean().mean(axis=1, skipna=True)
def shp(x): x = x.dropna(); return x.mean() / x.std() * np.sqrt(52) if len(x) > 20 and x.std() > 0 else np.nan
p("r787 - CFTC-COT (Vorab 22e23b8). Kosten bei Wechsel, Haltekosten je Kalendertag, gleiches Risiko je Markt")
p("Kursdaten: " + " | ".join(f"{s} ab {KURS[s].first_valid_index().date()}" for s in KURS))
ERG = {}
for fam, nm in (("C1", "Spekulanten-Extrem gegen"), ("C2", "Spekulanten-Fluss mit"), ("C3", "Commercials-Extrem mit"), ("C4", "Spekulanten-Richtung mit")):
    fxk = korb(FXL, fam); alle = korb(list(MAP), fam)
    sA, sB = shp(fxk[fxk.index.year <= 2012]), shp(alle[alle.index.year >= 2013]); sB_fx = shp(fxk[fxk.index.year >= 2013])
    ktr = np.array([shp((lambda k: k[k.index.year >= 2013])(korb(list(MAP), fam, lambda: int(rng.integers(26, 261))))) for _ in range(500)])
    pz = (np.sum(ktr >= sB) + 1) / 501; ok = sA > 0.4 and sB > 0.4 and pz < 0.0125; ERG[fam] = ok
    p(f"\n=== {fam} {nm}: Devisen 2000-12 Sharpe {sA:+.2f} | Devisen 2013-26 {sB_fx:+.2f} | ALLE 2013-26 {sB:+.2f} | Kontrolle Median {np.nanmedian(ktr):+.2f} p {pz:.3f} -> {'BESTANDEN' if ok else 'nein'}")
    zeile = []
    for s in MAP:
        w = wochen(s, fam); zeile.append(f"{s} {shp(w[w.index.year <= 2012]):+.2f}/{shp(w[w.index.year >= 2013]):+.2f}")
    p("    je Markt Sharpe 2000-12 / 2013-26: " + " | ".join(zeile))
    p("    Gesamt-Korb je Jahr (Summe, Risiko-Einheiten): " + " | ".join(f"{y} {g.sum():+.1f}" for y, g in alle.groupby(alle.index.year) if y >= 2013))
p("\n=============== ERGEBNIS r787: " + " | ".join(f"{k} {'BESTANDEN' if v else 'nein'}" for k, v in ERG.items()))
open("backtest/nacht/r787_log.txt", "w").write("\n".join(LOG) + "\n")
