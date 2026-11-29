# r758 (Vorab nacht/r756_vorab.json): Gegenprobe der Krypto- und Gold-Regeln auf Massive-Kursen (X:BTCUSD, X:ETHUSD, C:XAUUSD), 2025-01..2026-10/11.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
M0 = "/home/user/btc/massive"; VON, BIS = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-10-31")
def pf(x): x = np.asarray(x); return x[x > 0].sum() / -x[x < 0].sum()
def lade(pfad):
    d = pd.read_parquet(pfad, columns=["zeit", "o", "h", "l", "c"]); d["ny"] = d.zeit.dt.tz_convert("America/New_York").dt.tz_localize(None); return d.sort_values("ny").reset_index(drop=True)
# ---------------- BTC US-Vormittag
B = lade(f"{M0}/krypto/X_BTCUSD_1m.parquet"); B["sess"] = (B.ny + pd.Timedelta(hours=6)).dt.normalize()
S = B.groupby("sess").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")); tr = np.maximum(S.h - S.l, np.maximum((S.h - S.c.shift()).abs(), (S.l - S.c.shift()).abs()))
atr = tr.copy() * np.nan; a = np.nan
for i, v in enumerate(tr.values):
    a = v if np.isnan(a) else a + (v - a) / 20; atr.iloc[i] = a if i >= 19 else np.nan
atr_vortag = atr.shift(1)
B["tag"] = B.ny.dt.normalize(); B["mi"] = B.ny.dt.hour * 60 + B.ny.dt.minute; z = []
for tag, x in B.groupby("tag"):
    if tag.weekday() >= 5 or tag < VON or tag > BIS: continue
    av = atr_vortag.get(tag + pd.Timedelta(days=0), np.nan)        # Sitzung, die am Vorabend 18:00 begann, endet heute 17:00 -> ATR bis gestern
    if not np.isfinite(av): continue
    o = x[x.mi >= 510]; c1 = x[x.mi < 660]; e = x[x.mi >= 660]; ex = x[x.mi < 960]
    if len(o) == 0 or len(c1) == 0 or len(e) == 0: continue
    bew = c1[c1.mi >= 510].c.iloc[-1] - o.o.iloc[0]; schw = av * np.sqrt(150 / 1380); d = 1 if bew > 0 else -1; ein = e.o.iloc[0]
    hold = x[(x.mi >= 660) & (x.mi < 960)]
    if len(hold) == 0: continue
    aus = hold.c.iloc[-1]; st = ein - d * 0.5 * av
    for teil, k, mit_stop in ((1, 1.0, True), (2, 1.5, False)):
        if abs(bew) <= k * schw: continue
        a2 = aus
        if mit_stop:
            hit = hold[(hold.l <= st) if d > 0 else (hold.h >= st)]
            if len(hit): a2 = st
        net = d * (a2 - ein) / ein - 0.0008; z.append(dict(tag=tag, teil=teil, dir=d, R=net / (0.5 * av / ein)))
BM = pd.DataFrame(z)
g = {"__name__": "modul"}; s = open("nacht/r752_wochentage.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("BTC = pd.concat")], g)
teil = g["teil"]; M = g["M"]; T = g["T"]; T0 = g["T0"]; r_ = g["r"]; a_ = g["a"]; atrv = g["atrv"]; k1 = g["k1"]; kx = g["kx"]; lang = g["lang"]
ok1 = (k1 > a_) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r_)
BB = []
for tn, kk in ((1, 1.0), (2, 1.5)):
    i = np.flatnonzero(ok1 & (np.abs(r_) > kk * atrv * np.sqrt(lang)))
    BB.append(pd.DataFrame(dict(tag=T0 + pd.to_timedelta(T.dabs.values[i], unit="D"), teil=tn, dir=np.sign(r_[i]).astype(int))))
BB = pd.concat(BB); BB = BB[(BB.tag >= VON) & (BB.tag <= BIS)]
RB = pd.concat([teil(1.0, 0.5).assign(teil=1), teil(1.5, 0.0).assign(teil=2)]); RB = RB[(RB.datum >= VON) & (RB.datum <= BIS)]
m = BM.merge(BB, on=["tag", "teil"], how="outer", suffixes=("_m", "_b"), indicator=True)
beide = m[m._merge == "both"]; gleich = (beide.dir_m == beide.dir_b).mean()
print(f"BTC: Massive {len(BM)} Teil-Trades (PF {pf(BM.R):.2f}, Summe {BM.R.sum():+.1f} R) | Binance {len(BB)} (PF {pf(RB.R):.2f}, Summe {RB.R.sum():+.1f} R)")
print(f"     gleiche Signal-Tage {len(beide)} von {len(m)} ({len(beide)/len(m):.0%}), davon gleiche Richtung {gleich:.0%}; nur Massive {int((m._merge=='left_only').sum())}, nur Binance {int((m._merge=='right_only').sum())}")
# ---------------- ETH-Kapitulation
E = lade(f"{M0}/krypto/X_ETHUSD_1m.parquet"); t = (E.zeit.astype("int64") // 10**9).values; C = E.c.values; O = E.o.values
lr = np.full(len(C), np.nan); gap = np.diff(t) == 60; lr[1:][gap] = np.diff(np.log(C))[gap]
ser = pd.Series(lr); sd = ser.rolling(43200, min_periods=30000).std().shift(1).values
idx60 = np.searchsorted(t, t - 3600); ok = (idx60 < len(t)) & (t[np.minimum(idx60, len(t) - 1)] == t - 3600)
zz = np.where(ok, (np.log(C) - np.log(C[np.minimum(idx60, len(t) - 1)])) / (np.sqrt(60) * sd), np.nan)
out = []; frei = -1
for i in np.flatnonzero(zz <= -4):
    if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
    je = i + 1; jx = int(np.searchsorted(t, t[je] + 3600))
    if jx >= len(t) or abs(int(t[jx]) - int(t[je] + 3600)) > 300: continue
    out.append((pd.Timestamp(int(t[je]), unit="s"), 100 * ((O[jx] - O[je]) / O[je] - 0.0008))); frei = jx
EM = pd.DataFrame(out, columns=["zeit", "R"]); EM = EM[(EM.zeit >= VON) & (EM.zeit <= BIS)]
EB = g["ETH"]; EB = EB[(EB.datum >= VON) & (EB.datum <= BIS)]
tm = EM.zeit.values.astype("datetime64[m]").astype(np.int64); tb = EB.datum.values.astype("datetime64[m]").astype(np.int64)
treffer = np.array([np.min(np.abs(tb - x)) <= 10 if len(tb) else False for x in tm])
print(f"ETH: Massive {len(EM)} Trades (PF {pf(EM.R):.2f}, Summe {EM.R.sum():+.1f} %) | Binance {len(EB)} (PF {pf(EB.R):.2f}, Summe {EB.R.sum():+.1f} %) | Massive-Trades mit Binance-Trade +-10 Min: {treffer.mean():.0%}")
# ---------------- Gold ALT+NEU mit Longs bis 02:00 auf C:XAUUSD vs. MT5-Bericht
G = lade(f"{M0}/gold/C_XAUUSD_1m.parquet"); G["sess"] = (G.ny + pd.Timedelta(hours=6)).dt.normalize(); G["mi"] = G.ny.dt.hour * 60 + G.ny.dt.minute
G["ts"] = (G.mi - 1080) % 1440
SG = G[G.ts < (1675 - 1080) % 1440].groupby("sess").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
trg = np.maximum(SG.h - SG.l, np.maximum((SG.h - SG.c.shift()).abs(), (SG.l - SG.c.shift()).abs())); ag = trg * np.nan; a = np.nan
for i, v in enumerate(trg.values):
    a = v if np.isnan(a) else a + (v - a) / 20; ag.iloc[i] = a if i >= 19 else np.nan
agv = ag.shift(1); sessions = list(SG.index); zg = []
for j, sess in enumerate(sessions):
    if sess < VON or sess.weekday() >= 5 or not np.isfinite(agv.get(sess, np.nan)): continue
    x = G[G.sess == sess]; av = agv[sess]
    n0 = x[(x.ts >= 120) & (x.ts < 135)]; s19 = x[(x.mi < 500) & (x.ts > 120)]; e = x[x.mi == 500]
    if len(n0) == 0 or len(s19) == 0 or len(e) == 0: continue
    r = s19.c.iloc[-1] - n0.o.iloc[0]; q = abs(r) / av; n = (1 if q > 0.5 else 0) + (1 if q > 0.75 else 0)
    if n == 0: continue
    d = 1 if r > 0 else -1; ein = e.o.iloc[0]; st = ein - d * 0.5 * av
    weg = x[(x.mi >= 500) & (x.mi < 985)]
    hit = weg[(weg.l <= st) if d > 0 else (weg.h >= st)]; aus = st if len(hit) else (x[x.mi >= 985].o.iloc[0] if (x.mi >= 985).any() else weg.c.iloc[-1])
    if not len(hit) and d > 0 and sess.weekday() <= 3 and j + 1 < len(sessions):                 # Long ueber Nacht bis 02:00 (Mo-Do)
        y = G[(G.sess == sessions[j + 1]) & (G.ts < (120 - 1080) % 1440 + 0)]
        y = G[(G.sess == sessions[j + 1]) & (G.mi < 120) & (G.ts >= 0) & (G.ts < 480)]
        h2 = y[y.l <= st]; aus = st if len(h2) else (y.o.iloc[-1] if len(y) else aus)
    zg.append(dict(sess=sess, dir=d, n=n, R=d * (aus - ein) / (0.5 * av)))
GM = pd.DataFrame(zg)
g3 = {"__name__": "modul"}; s3 = open("nacht/r753_drei_berichte_ftmo.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s3[:s3.index("# BTC: Teil 2")], g3)
GR = g3["G"].copy(); GR["sess"] = (GR.ein - pd.Timedelta(hours=7) + pd.Timedelta(hours=6)).dt.normalize()
mg = GM.merge(GR[["sess", "dir", "n", "R"]], on="sess", how="outer", suffixes=("_m", "_mt5"), indicator=True); bg = mg[mg._merge == "both"]
print(f"Gold: Massive {len(GM)} Trades (PF {pf(GM.R * GM.n):.2f}, Summe {(GM.R * GM.n).sum():+.1f} Teil-R) | MT5-Bericht {len(GR)} (PF {pf(GR.R * GR.n):.2f}, Summe {(GR.R * GR.n).sum():+.1f})")
print(f"      gleiche Tage {len(bg)} von {len(mg)} ({len(bg)/len(mg):.0%}), gleiche Richtung {(bg.dir_m == bg.dir_mt5).mean():.0%}, gleiche Teile {(bg.n_m == bg.n_mt5).mean():.0%}, Korrelation der R {np.corrcoef(bg.R_m, bg.R_mt5)[0, 1]:.2f}")
