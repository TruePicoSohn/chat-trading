# Runde 343: SCALPING-FORSCHUNG MNQ (Nutzerwunsch nach r342). Eigene Scalping-Maschine: viele Trades je Tag, immer nur 1 Position je Regel,
# Einstieg Markt zur naechsten Kerze (+1 Tick), Ziel = Limit (Fuellung erst bei 1 Tick durch), Stop = Stop-Markt (-1 Tick, Luecken voll), Zeit-Stopp, flat 15:59.
# Gleiche Kerze: Stop vor Ziel (konservativ); Ziel nie in der Einstiegskerze. Gebuehr 2,48 $ je Runde = 1,24 Pkt (MNQ 2 $/Pkt).
# ~15 Signal-Familien (1m) x HTF-Filter (keiner / 60m-Trend / 15m-EMA20) x Zeitfenster (RTH / Morgen 09:30-11:30) x Ziel {4,8,12,20} x Stop {4,8,12,20} x Haltezeit 30 Min.
# Jede Regel auch mit ZUFALLSRICHTUNG (Muenze, gleiche Einstiegszeiten) -> wie viele Muenz-Regeln "bestehen" = Kalibrierung.
# Lernen <=2023, Pruefen 2024-25, Test 2026. Auswahl nur nach Lernen+Pruefen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, itertools, markt, bib, time
T, KOM = 0.25, 1.24
d = markt.lade("MNQ").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
mi = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); ses_dt = (ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").to_numpy()
O, H, L, C, V = (d[k].to_numpy(float) for k in "ohlcv")
sym = d.sym.to_numpy(); ses_id = pd.factorize(ses_dt)[0].astype(np.int32)
jahr = pd.Series(ses_dt).str[:4].astype(int).to_numpy(); per = np.where(jahr <= 2023, 0, np.where(jahr <= 2025, 1, 2))
neu = np.r_[True, (ses_id[1:] != ses_id[:-1]) | (sym[1:] != sym[:-1])]
lueck = np.r_[True, np.diff(d.t.to_numpy()) != 60]
grenze = np.r_[(ses_id[1:] != ses_id[:-1]) | (sym[1:] != sym[:-1]), True]           # letzte Kerze vor Wechsel
flat = (mi == 959) | grenze
tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()                  # 60m-Trend-Wert, bekannt zum Kerzenschluss
# --- Indikatoren (nur Vergangenheit + aktuelle Kerze; Einstieg erst naechste Kerze)
s = pd.Series(C); ema = lambda n: s.ewm(span=n, adjust=False).mean().to_numpy()
e9, e20, e50 = ema(9), ema(20), ema(50)
tp_ = (H + L + C) / 3; g = pd.Series(ses_id)
rth = (mi >= 570) & (mi < 960)
vw_key = pd.Series(np.where(rth, ses_id, -1))                                        # VWAP ab 09:30
cpv = pd.Series(np.where(rth, tp_ * V, 0)).groupby(vw_key).cumsum().to_numpy(); cv = pd.Series(np.where(rth, V, 0)).groupby(vw_key).cumsum().to_numpy()
vwap = np.where(rth, cpv / np.maximum(cv, 1), np.nan)
cp2 = pd.Series(np.where(rth, tp_ ** 2 * V, 0)).groupby(vw_key).cumsum().to_numpy(); vsd = np.sqrt(np.maximum(cp2 / np.maximum(cv, 1) - vwap ** 2, 0))
rng = H - L; arng = pd.Series(rng).rolling(20).mean().to_numpy()
dlt = s.diff(); up = dlt.clip(lower=0).ewm(alpha=0.5, adjust=False).mean(); dn = (-dlt.clip(upper=0)).ewm(alpha=0.5, adjust=False).mean(); rsi2 = (100 - 100 / (1 + up / dn.replace(0, 1e-9))).to_numpy()
bm = s.rolling(20).mean().to_numpy(); bs = s.rolling(20).std().to_numpy()
hh20 = pd.Series(H).rolling(20).max().shift(1).to_numpy(); ll20 = pd.Series(L).rolling(20).min().shift(1).to_numpy()
hh15 = pd.Series(H).rolling(15).max().shift(1).to_numpy(); ll15 = pd.Series(L).rolling(15).min().shift(1).to_numpy()
Hs, Ls, Cs, Os = (np.r_[np.nan, x[:-1]] for x in (H, L, C, O)); H2, L2 = np.r_[np.nan, Hs[:-1]], np.r_[np.nan, Ls[:-1]]
Os2, Cs2 = np.r_[np.nan, Os[:-1]], np.r_[np.nan, Cs[:-1]]
# Vortag RTH Hoch/Tief
rH = pd.Series(np.where(rth, H, np.nan)).groupby(ses_id).transform("max"); rL = pd.Series(np.where(rth, L, np.nan)).groupby(ses_id).transform("min")
dayH = pd.Series(rH.groupby(ses_id).first()).shift(1); dayL = pd.Series(rL.groupby(ses_id).first()).shift(1)
pdh, pdl = dayH.reindex(ses_id).to_numpy(), dayL.reindex(ses_id).to_numpy()
# 15m-EMA20-Seite (letzte FERTIGE 15m-Kerze)
k15 = (d.t.to_numpy() + 60) % 900 == 0
c15 = pd.Series(np.where(k15, C, np.nan)); e15 = c15.dropna().ewm(span=20, adjust=False).mean().reindex(c15.index).ffill().to_numpy()
seite15 = np.sign(pd.Series(np.where(k15, C, np.nan)).ffill().to_numpy() - e15)
# ORB 09:30-09:35
ob = (mi >= 570) & (mi < 575); obH = pd.Series(np.where(ob, H, np.nan)).groupby(ses_id).transform("max").to_numpy(); obL = pd.Series(np.where(ob, L, np.nan)).groupby(ses_id).transform("min").to_numpy()
rund = np.floor(C / 100) != np.floor(Cs / 100)
sg = lambda b_long, b_short: np.where(b_long, 1, np.where(b_short, -1, 0)).astype(np.int8)
SIG = {
 "EMA20-Ruecksetzer im Trend (1m)": sg((e20 > e50) & (L <= e20) & (C > e20), (e20 < e50) & (H >= e20) & (C < e20)),
 "VWAP-Band 2s Fade": sg(C < vwap - 2 * vsd, C > vwap + 2 * vsd),
 "VWAP-Band 3s Fade": sg(C < vwap - 3 * vsd, C > vwap + 3 * vsd),
 "VWAP-Band 2s Ausbruch mit": sg(C > vwap + 2 * vsd, C < vwap - 2 * vsd),
 "VWAP-Kreuz mit": sg((C > vwap) & (Cs <= np.r_[np.nan, vwap[:-1]]), (C < vwap) & (Cs >= np.r_[np.nan, vwap[:-1]])),
 "RSI2 Extrem Fade": sg(rsi2 < 5, rsi2 > 95),
 "Bollinger 20/2 Fade": sg(C < bm - 2 * bs, C > bm + 2 * bs),
 "Bollinger 20/2 Ausbruch mit": sg(C > bm + 2 * bs, C < bm - 2 * bs),
 "Innenstab-Ausbruch": sg((Hs < H2) & (Ls > L2) & (C > Hs), (Hs < H2) & (Ls > L2) & (C < Ls)),
 "Momentum-Kerze (>3x Spanne) mit": sg((rng > 3 * arng) & (C - L > 0.8 * rng), (rng > 3 * arng) & (H - C > 0.8 * rng)),
 "Momentum-Kerze (>3x Spanne) Fade": sg((rng > 3 * arng) & (H - C > 0.8 * rng), (rng > 3 * arng) & (C - L > 0.8 * rng)),
 "3 Kerzen gleiche Richtung mit": sg((C > O) & (Cs > Os) & (Cs2 > Os2), (C < O) & (Cs < Os) & (Cs2 < Os2)),
 "3 Kerzen gleiche Richtung Fade": sg((C < O) & (Cs < Os) & (Cs2 < Os2), (C > O) & (Cs > Os) & (Cs2 > Os2)),
 "Vortages-Hoch/Tief Beruehrung Fade": sg((L <= pdl) & (C > pdl), (H >= pdh) & (C < pdh)),
 "Vortages-Hoch/Tief Durchbruch mit": sg((C > pdh) & (Cs <= pdh), (C < pdl) & (Cs >= pdl)),
 "Runde 100er Kreuz Fade": sg(rund & (C < Cs), rund & (C > Cs)),
 "15-Min-Sweep zurueck (Stop-Run-Umkehr)": sg((L < ll15) & (C > ll15), (H > hh15) & (C < hh15)),
 "Donchian 20 Ausbruch mit": sg(C > hh20, C < ll20),
 "Donchian 20 Ausbruch Fade": sg(C < ll20, C > hh20),
 "ORB 5 Min mit (Wiederholung erlaubt)": sg((C > obH) & (mi >= 575), (C < obL) & (mi >= 575)),
 "Engulfing 1m mit": sg((C > O) & (Cs < Os) & (C > Os) & (O < Cs), (C < O) & (Cs > Os) & (C < Os) & (O > Cs)),
 "EMA9/20 Kreuz mit": sg((e9 > e20) & (np.r_[np.nan, e9[:-1]] <= np.r_[np.nan, e20[:-1]]), (e9 < e20) & (np.r_[np.nan, e9[:-1]] >= np.r_[np.nan, e20[:-1]])),
}
FILT = {"ohne": np.ones(len(C), np.int8) * 0, "60m-Trend >=3": np.sign(tt) * (np.abs(tt) >= 3), "15m-EMA20-Seite": np.nan_to_num(seite15)}
FENSTER = {"RTH 09:30-15:30": (mi >= 570) & (mi < 930), "Morgen 09:30-11:30": (mi >= 570) & (mi < 690)}
ok_basis = ~grenze & ~flat & ~np.r_[lueck[1:], True]                                  # naechste Kerze gehoert zur selben Sitzung
@numba.njit(cache=True)
def lauf(O, H, L, C, sig, ok, flat, tp, sl, hold, T, KOM):
    n = len(C); ein = np.empty(n, np.int64); pts = np.empty(n); k = 0; i = 0
    while i < n - 1:
        dr = sig[i]
        if dr == 0 or not ok[i]: i += 1; continue
        e = i + 1; px = O[e] + dr * T; stp = px - dr * sl; zl = px + dr * tp; j = e; x = 0.0
        while True:
            if (dr == 1 and L[j] <= stp) or (dr == -1 and H[j] >= stp):
                x = (min(O[j], stp) if dr == 1 else max(O[j], stp)) - dr * T if j > e else stp - dr * T; break
            if j > e and ((dr == 1 and H[j] >= zl + T) or (dr == -1 and L[j] <= zl - T)): x = zl; break
            if flat[j] or j - e >= hold or j == n - 1: x = C[j] - dr * T; break
            j += 1
        ein[k] = e; pts[k] = (x - px) * dr - KOM; k += 1; i = j          # neues Signal fruehestens am Schluss der Ausstiegskerze
    return ein[:k], pts[:k]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
rng_ = np.random.default_rng(343)
def kennz(ein, pts):
    p = per[ein]; out = {}
    for q in range(3): out[f"PF_{'LPT'[q]}"] = round(pf(pts[p == q]), 3); out[f"n_{'LPT'[q]}"] = int((p == q).sum())
    out["Pkt_je_Trade"] = round(pts.mean(), 2) if len(pts) else np.nan; out["Treffer"] = round((pts > 0).mean(), 3) if len(pts) else np.nan
    dag = pd.Series(pts * 2).groupby(ses_id[ein]).sum(); ld = dag[per[dag.index.map(lambda z: np.searchsorted(ses_id, z))] < 2] if False else None
    return out
rows = []; t0 = time.time()
for (sn, sig0), (fn, fv), (wn, wv) in itertools.product(SIG.items(), FILT.items(), FENSTER.items()):
    sig = sig0.copy()
    if fn != "ohne": sig = np.where(sig == fv, sig, 0).astype(np.int8)
    ok = ok_basis & wv & ~np.isnan(C)
    m = (sig != 0) & ok
    coin = np.where(m, rng_.choice(np.array([-1, 1], np.int8), len(sig)), 0).astype(np.int8)
    for tp, sl in itertools.product((4, 8, 12, 20), (4, 8, 12, 20)):
        e1, p1 = lauf(O, H, L, C, sig, ok, flat, float(tp), float(sl), 30, T, KOM)
        if len(e1) < 300: continue
        e2, p2 = lauf(O, H, L, C, coin, ok, flat, float(tp), float(sl), 30, T, KOM)
        z = dict(Signal=sn, Filter=fn, Fenster=wn, Ziel=tp, Stop=sl, **kennz(e1, p1), Brutto_Pkt=round(p1.mean() + KOM, 2), Trades_je_Tag=round(len(e1) / len(np.unique(ses_id)), 2))
        zc = kennz(e2, p2); z.update({f"M_{k}": v for k, v in zc.items() if k.startswith("PF")})
        rows.append(z)
    print(f"{sn} | {fn} | {wn}  ({time.time() - t0:.0f}s)", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r343_scalping.csv", index=False)
R["min_LP"] = R[["PF_L", "PF_P"]].min(1); R["M_min_LP"] = R[["M_PF_L", "M_PF_P"]].min(1)
pd.set_option("display.width", 320); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 40)
print(f"\nRegeln: {len(R)} | bestehen (PF_L>1,1 und PF_P>1,1): {(R.min_LP > 1.1).mean():.1%} | Muenze besteht: {(R.M_min_LP > 1.1).mean():.1%}")
print(f"Brutto-Punkte je Trade (vor Gebuehr/Schlupf) Median {R.Brutto_Pkt.median():.2f}, netto {R.Pkt_je_Trade.median():.2f}")
top = R.sort_values("min_LP", ascending=False).head(30)
print("\nTop 30 nach min(PF Lernen, PF Pruefen) -> Test 2026:"); print(top[["Signal", "Filter", "Fenster", "Ziel", "Stop", "n_L", "Trades_je_Tag", "Treffer", "Pkt_je_Trade", "PF_L", "PF_P", "PF_T", "M_PF_L", "M_PF_P", "M_PF_T"]].to_string(index=False))
print(f"\nAuswahl-Test: Top 30 PF 2026 Median {top.PF_T.median():.2f} (Muenze gleicher Regeln {top.M_PF_T.median():.2f}); Anteil Top 30 mit PF_T>1: {(top.PF_T > 1).mean():.0%}")
print("\nJe Signal-Familie: beste Variante (min_LP) und Median aller Varianten:")
print(R.groupby("Signal").agg(beste=("min_LP", "max"), median=("min_LP", "median"), test_der_besten=("PF_T", lambda x: R.loc[x.index].sort_values("min_LP").PF_T.iloc[-1])).sort_values("beste", ascending=False).to_string())
