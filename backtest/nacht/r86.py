# Runde 86: BTC-Strategien aus dem Internet (Studien/Quantpedia/Concretum), auf MBT-Bedingungen (CME-Zeiten, 0,1 BTC, Tick 5 $, 6 $ je Runde,
# flat bis 16:10 NY). Zeitraeume: 2021-23 | Auswahl 01/24-06/25 | Test 07/25-09/26. Kontrolle je Strategie: Muenzwurf-Richtung bzw. Zufallsstunde.
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
_s = open("nacht/r34.py").read(); exec(_s[_s.index("@numba.njit"):_s.index("EXITS =")].replace("cache=True", "").replace("@numba.njit", "@__import__('numba').njit"))
m = "BTC"; tick, pv = markt.SPEC[m]; FEE = 6.0; RNG = np.random.default_rng(3)
d = markt.lade(m).reset_index(drop=True); t = d.t.to_numpy(np.int64); o, h, l, c = (d[x].to_numpy() for x in "ohlc"); nm = d.nymin.to_numpy(np.int64)
N = len(d); arr = (t, o, h, l, c, nm)
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); wd = ny.dayofweek.to_numpy(); tag = d.tag.to_numpy()
T24, T257 = (pd.Timestamp(x, tz="UTC").timestamp() for x in ("2024-01-01", "2025-07-01"))
def bar_vor(minute):   # Index der letzten Kerze VOR NY-Minute 'minute' je Handelstag -> Einstieg am Open der ersten Kerze ab 'minute'
    x = pd.DataFrame({"i": np.arange(N), "tag": tag, "nm": nm}); x = x[(x.nm >= minute) & (x.nm < 1080)] if minute < 1080 else x[x.nm >= minute]
    first = x.groupby("tag").i.first().to_numpy()
    return first if minute >= 1080 else first - 1   # nach der CME-Pause 1 min spaeter einsteigen (Simulator laesst keinen Einstieg direkt nach Luecke zu)
def auswerten(name, sj, dr, stp, k=0.0, tl=0, zufall=True):
    sj = np.asarray(sj, np.int64); dr = np.asarray(dr, np.int64); stp = np.asarray(stp, float); ok = (sj >= 0) & (sj < N - 1) & np.isfinite(stp) & (stp > 0)
    sj, dr, stp = sj[ok], dr[ok], stp[ok]; o_ = np.argsort(sj, kind="stable"); sj, dr, stp = sj[o_], dr[o_], stp[o_]
    res = []
    for art in (("echt", "Muenzwurf") if zufall else ("echt",)):
        dd = dr if art == "echt" else RNG.choice(np.array([-1, 1]), size=len(dr))
        out = sim(*arr, sj, dd, stp, float(k), 0.0, 0.0, 0.0, 0, int(tl), tick, pv, FEE); okk = ~np.isnan(out[:, 0]); R = out[okk, 0]; te = out[okk, 2]
        usd = R * np.repeat(stp, 1)[okk] * pv
        P = [(te < T24), (te >= T24) & (te < T257), (te >= T257)]
        res.append(f"{art:9s} n {len(R):4d} | PF 21-23 {scalp.pf(R[P[0]]):.2f} | 01/24-06/25 {scalp.pf(R[P[1]]):.2f} | TEST 07/25-09/26 {scalp.pf(R[P[2]]):.2f} (n {P[2].sum()}) | $/MBT gesamt {usd.sum():,.0f}")
    print(f"\n== {name}"); [print("   ", r) for r in res]
atr60 = pd.Series(np.maximum(h - l, 0)).rolling(60 * 14).mean().to_numpy() * np.sqrt(60)   # grobe 60m-Spanne
# 1) Abend-Saisonalitaet: Long ab 18:00 NY (CME-Wiedereroeffnung), halten 60 / 120 / 240 min; Stop 1,5 % bzw. 3 %
for hold in (60, 120, 240):
    for sp in (0.015, 0.03):
        sj = bar_vor(1080); ok = (sj >= 0); sj = sj[ok]
        auswerten(f"Abend-Long 18:00 NY, {hold} min, Stop {sp:.1%}", sj, np.ones(len(sj)), c[sj] * sp, tl=hold, zufall=False)
# Kontrolle: gleiche Haltedauer 120 min Long ab zufaelliger Stunde (02-14 Uhr NY)
for st_ in (120, 300, 420, 600, 780):
    sj = bar_vor(st_); sj = sj[sj >= 0]; auswerten(f"KONTROLLE Long ab {st_ // 60:02d}:00 NY, 120 min, Stop 1,5 %", sj, np.ones(len(sj)), c[sj] * 0.015, tl=120, zufall=False)
# 2) Monday-Asia-Open: Long Sonntag 18:00 NY (Handelstag Montag) bis Montag 16:10; Stop 2 % / 4 %
sj = bar_vor(1080); sj = sj[sj >= 0]; mon = wd[sj] == 6
for sp in (0.02, 0.04):
    auswerten(f"Monday-Asia-Open Long So 18:00 -> Mo 16:10, Stop {sp:.0%}", sj[mon], np.ones(mon.sum()), c[sj[mon]] * sp, zufall=False)
    auswerten(f"KONTROLLE gleiches an Di-Fr 18:00 -> 16:10, Stop {sp:.0%}", sj[~mon], np.ones((~mon).sum()), c[sj[~mon]] * sp, zufall=False)
# 3) Intraday-Momentum: Rendite 09:30-10:00 (US-Eroeffnung, hoechstes Volumen) bzw. 18:00-15:30 -> Richtung fuer 15:30-16:00
x = pd.DataFrame({"i": np.arange(N), "tag": tag, "nm": nm, "c": c, "o": o})
def preis(minute, spalte="o"):
    g = x[(x.nm >= minute) & (x.nm < 1080)].groupby("tag").first(); return g
p930, p1000, p1530 = preis(570), preis(600), preis(930); p1800 = x[(x.nm >= 1080) | (x.nm < 60)].groupby("tag").first()
dfm = pd.DataFrame({"o930": p930.o, "o1000": p1000.o, "o1530": p1530.o, "i1530": p1530.i, "o1800": p1800.o}).dropna()
for nme, sig in (("erste 30 min 09:30-10:00", np.sign(dfm.o1000 - dfm.o930)), ("ganzer Tag 18:00-15:30", np.sign(dfm.o1530 - dfm.o1800))):
    ok = sig != 0; sj = (dfm.i1530[ok] - 1).astype(int).to_numpy(); dr = sig[ok].to_numpy()
    for sp in (0.01, 0.02):
        auswerten(f"Intraday-Momentum {nme} -> 15:30-16:00, Stop {sp:.0%}", sj, dr, c[sj] * sp, tl=30)
# 4) 10-Tage-Hoch/-Tief intraday: erster 1m-Schluss ueber dem 10-Tage-Hoch (bzw. unter Tief), 03:00-15:00 NY
tg = d.groupby("tag").agg(H=("h", "max"), L=("l", "min")); H10 = tg.H.rolling(10).max().shift(); L10 = tg.L.rolling(10).min().shift()
hh = d.tag.map(H10).to_numpy(); ll = d.tag.map(L10).to_numpy(); zz = (nm >= 180) & (nm < 900)
for nme, sel, dr_ in (("MAX10 Ausbruch Long", zz & (c > hh), 1), ("MIN10 Bruch Short (Trend)", zz & (c < ll), -1), ("MIN10 Bruch Long (Umkehr, Quantpedia MIN)", zz & (c < ll), 1)):
    j = pd.Series(np.flatnonzero(sel)); j = j.groupby(tag[j]).first().to_numpy()
    for sp, k in ((0.015, 0), (0.015, 2), (0.03, 0)):
        auswerten(f"{nme}, Stop {sp:.1%}, {'bis 16:10' if k == 0 else f'{k}R'}", j, np.full(len(j), dr_), c[j] * sp, k=k)
# 5) CME-Gap-Fill: Freitag-Schluss (16:59) vs. Sonntag-Eroeffnung 18:00; Luecke >= 0,5 % -> Richtung Schliessung, Ziel = Luecke, Stop = 1x Luecke
fr = x[(wd == 4) & (nm < 1020)].groupby("tag").last()
so = x[(wd == 6) & (nm >= 1080)].groupby("tag").first()
L_ = []
for tg_, r in so.iterrows():
    prev = fr[fr.index < tg_]
    if not len(prev): continue
    fc = prev.c.iloc[-1]; gap = r.o - fc
    if abs(gap) >= 0.005 * fc: L_.append((int(r.i), -int(np.sign(gap)), abs(gap)))
L_ = np.array(L_)
if len(L_):
    for kk in (1.0, 0.5):
        auswerten(f"CME-Gap-Fill (>= 0,5 %), Stop = Luecke, Ziel {kk:g}x Luecke, bis Mo 16:10", L_[:, 0], L_[:, 1], L_[:, 2], k=kk)
