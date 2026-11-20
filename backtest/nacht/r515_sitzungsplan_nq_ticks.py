# Runde 515: SITZUNGSPLAN (MNQ, Bausteine L P C B W N I) erstmals auf TICKDATEN: HistData NAS100-CFD-Ticks (NSXUSD, Bid/Ask-Mitte) 2021-01..2025-11.
# Signale: unveraenderte Logik aus r252 (Pine-Skript pine/mnq-sitzungsplan-50k.pine) auf 1-Minuten-Kerzen, die aus den Ticks gebaut sind.
# Ausfuehrung: SEKUNDE fuer Sekunde (statt Minuten-OHLC): Einstieg erste Sekunde nach Kerzenschluss + 1 Tick, Stop + 1 Tick Schlupf (bei Sprung schlechterer Kurs),
# Ziel als Limit ohne Schlupf, Trail sekundengenau, flat 16:00 NY (-1 Tick), Gebuehr 2,48 $ je Runde (MNQ, 2 $/Punkt).
# Vorbehalt: CFD auf den Index statt Future (Basis, Handelszeiten fast gleich), kein Volumen (wird vom Plan nicht benutzt).
import sys, os, time; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
from r470_hf_signale import raster
from ict_bausteine import kerzen
import kalender
if os.environ.get("OHNE_NEWS") == "1": kalender.NEWS = set()   # fuer Jahre ohne gepflegten Kalender (2017-2020)
from r486_mffu_builder import simuliere
t0 = time.time(); TICK = 0.25; PV = 2.0; FEE = 2.48; JAHRE = os.environ.get("JAHRE", "NQH21,NQH22,NQH23,NQH24,NQH25").split(",")
d = pd.concat([kerzen(a, 1) for a in JAHRE]); d = d[~d.index.duplicated()].sort_index()
T = d.index.to_numpy(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); N = len(T)
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy()
DT = ny.strftime("%Y-%m-%d").to_numpy(); SES = (((ny.tz_localize(None) + pd.Timedelta(hours=6)).normalize() - pd.Timestamp("1970-01-01")) // pd.Timedelta(days=1)).to_numpy().astype(np.int64)   # einheitenunabhaengig
SM = NM + 1
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
sma = lambda x, n: pd.Series(x).rolling(n).mean().to_numpy()
# ---------------- ab hier Signal-Logik 1:1 aus r252 (Trend-Score, 3 Soldaten, ruhiger Vortag, L P B C W N I)
SRC = open("nacht/r252.py").read()
teil = SRC.split("# ---------------- Trend-Score wie im Pine-Skript")[1].split("from trend5 import trend_minute")[0]
exec(teil)
teil2 = SRC.split("# ---------------- Kerzenmuster")[1].split("print(\"Signale:\"")[0]
if os.environ.get("SKALIERT") == "1":   # feste Punkte (Stop 30, Box 4-150, I-Grenzen) mit dem Kursniveau skalieren: SK = Mittel Schluss der 20 Vorsitzungen / 16.000
    _sc = pd.Series(C).groupby(SES).last(); _sk = (_sc.rolling(20).mean().shift(1) / 16000.0).bfill()
    SK = pd.Series(SES).map(_sk).to_numpy()
    teil2 = teil2.replace("C[i] - dd * 30.0", "C[i] - dd * 30.0 * SK[i]").replace("4 <= dist <= 150", "4 * SK[i] <= dist <= 150 * SK[i]")
    teil2 = teil2.replace("4 <= abs(C[k] - sl) <= 200", "4 * SK[k] <= abs(C[k] - sl) <= 200 * SK[k]").replace("0.5 * (hi - lo) - 5)", "0.5 * (hi - lo) - 5 * SK[k])").replace("0.5 * (hi - lo) + 5)", "0.5 * (hi - lo) + 5 * SK[k])")
    assert teil2.count("SK[") >= 6, teil2.count("SK[")
exec("# Kerzenmuster" + teil2)
print("Signale:", {k: len(v) for k, v in sig.items()}, f"({time.time() - t0:.0f}s)", flush=True)

@numba.njit(cache=True)
def ausf_s(s0, c, hi, lo, e_sec, e_dir, e_sl, e_tp, e_trail, e_flat, tick):
    n = len(c); m = len(e_sec); X = np.full(m, np.nan); E = np.full(m, np.nan)
    for k in range(m):
        i = e_sec[k] - s0
        if i < 0 or i >= n - 2: continue
        dd = e_dir[k]; e = c[i] + dd * tick; sl = e_sl[k]; tp = e_tp[k]; tr = e_trail[k]; best = e; akt = False; fl = e_flat[k] - s0; x = np.nan; q = i + 1
        while q < n:
            if q >= fl: x = c[q] - dd * tick; break
            if (dd > 0 and lo[q] <= sl) or (dd < 0 and hi[q] >= sl):
                x = (min(sl, hi[q]) if dd > 0 else max(sl, lo[q])) - dd * tick; break
            if not np.isnan(tp) and ((dd > 0 and hi[q] >= tp) or (dd < 0 and lo[q] <= tp)): x = tp; break
            if not np.isnan(tr):
                ex = hi[q] if dd > 0 else lo[q]
                if not akt and (ex - e) * dd >= tr: akt = True
                if akt:
                    best = max(best, ex) if dd > 0 else min(best, ex); ns = best - dd * tr
                    if (ns - sl) * dd > 0: sl = ns
            q += 1
        X[k] = x; E[k] = e
    return E, X

zeilen = []
for a in JAHRE:
    s0, c1, hi, lo, *_ = raster(a); s_end = s0 + len(c1)
    for kb, v in sig.items():
        if not v: continue
        S = np.array([(T[i] + 60, dd, sl, tp, tr) for (i, dd, sl, tp, tr) in v], dtype=np.float64)
        S = S[(S[:, 0] >= s0) & (S[:, 0] < s_end - 2)]
        if not len(S): continue
        ein = pd.to_datetime(S[:, 0].astype(np.int64), unit="s", utc=True).tz_convert("America/New_York")
        f = ein.normalize() + pd.Timedelta(hours=16); f = f.where(ein < f, f + pd.Timedelta(days=1))
        flat = ((f.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
        E, X = ausf_s(s0, c1, hi, lo, S[:, 0].astype(np.int64), S[:, 1].astype(np.int64), S[:, 2], S[:, 3], S[:, 4], flat, TICK)
        ok = np.isfinite(X)
        for j in np.flatnonzero(ok):
            zeilen.append(dict(baustein=kb, datum=ein[j].strftime("%Y-%m-%d"), minute=ein[j].hour * 60 + ein[j].minute, dir=int(S[j, 1]),
                               usd=(X[j] - E[j]) * S[j, 1] * PV - FEE, stop_pkt=abs(E[j] - S[j, 2])))
    print(a, "ausgefuehrt", flush=True); del c1, hi, lo
TR = pd.DataFrame(zeilen); TR["jahr"] = TR.datum.str[:4]; TR.to_csv(os.environ.get("AUSGABE", "nacht/r515_trades.csv"), index=False)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print("\nBaustein je Jahr (1 Kontrakt MNQ, $ nach Gebuehr und Schlupf) - PF / Summe:")
for kb, g in TR.groupby("baustein"):
    print(f"  {kb}: {len(g):4d} Tr. PF {pf(g.usd.to_numpy()):.2f} {g.usd.sum():+9,.0f} $ | " + " | ".join(f"{j}: {pf(x.usd.to_numpy()):.2f} {x.usd.sum():+7,.0f}" for j, x in g.groupby("jahr")))
GR = {"L": 2, "P": 2, "C": 1, "B": 1, "W": 1, "N": 3, "I": 1}
TR["usd_plan"] = TR.usd * TR.baustein.map(GR)
tag = TR.groupby("datum").usd_plan.sum(); mon = TR.groupby(TR.datum.str[:7]).usd_plan.sum()
print(f"\nPLAN (L2 P2 C1 B1 W1 N3 I1): {len(TR)} Trades, PF (Trades) {pf(TR.usd_plan.to_numpy()):.2f}, Summe {TR.usd_plan.sum():+,.0f} $, "
      f"Schnitt {mon.mean():+,.0f} $/Monat, Monate im Plus {(mon > 0).mean():.0%}, schlechtester Monat {mon.min():+,.0f} $")
for j, g in TR.groupby("jahr"): print(f"  {j}: PF {pf(g.usd_plan.to_numpy()):.2f}, {g.usd_plan.sum():+9,.0f} $")
eq = tag.cumsum(); print(f"  max. Rueckgang (Tage) {(eq.cummax() - eq).max():,.0f} $")
tage = [(dt, list(g.sort_values("minute").usd_plan)) for dt, g in TR.groupby("datum", sort=True)]
res = pd.DataFrame([simuliere(tage, s, max_tage=252) for s in range(0, max(1, len(tage) - 252), 10)])
print(f"MFFU Builder 50K (Plan-Groessen, 252 Handelstage je Start, {len(res)} Starts): Auszahlungen Median {res.Auszahlungen.median():.0f}, "
      f"Wochen mit Auszahlung {res['Wochen_mit_Auszahlung_%'].median():.0f} %, erste nach {res.erste_Auszahlung_Tag.median():.0f} Tagen, Evals {res.Evals.median():.0f}, "
      f"netto/Jahr Median {res.netto.median():,.0f} $ (25 % {res.netto.quantile(0.25):,.0f} / 75 % {res.netto.quantile(0.75):,.0f})")
print(f"Laufzeit {time.time() - t0:.0f}s")
