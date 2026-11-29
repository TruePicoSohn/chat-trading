#!/usr/bin/env python3
# r779: Gold-Nacht-Fortsetzung mit Yen-Bestaetigung - genau nach r779_vorab.json.
import sys, io, glob, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd
from lesen import histdata_echt_utc
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
rng = np.random.default_rng(779); LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
g = {"__name__": "modul"}; s = open("nacht/r763_risiko_je_bot.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("RI_ = (")], g)
G2 = g["G2"].copy(); G2["datum"] = pd.Timestamp("2000-01-01") + pd.to_timedelta(G2.index.values, unit="D"); G2 = G2[G2.datum.dt.year >= 2013]
G2["R"] = G2.mit / G2.risiko * np.where(G2.q > 0.75, 1.0, 0.5)          # Plan-Einheiten wie r752 (ALT+NEU = 1, nur ALT = 0,5)
def zeiten(daten, tag_off, hh, mm):
    lok = pd.DatetimeIndex([pd.Timestamp((d + pd.Timedelta(days=tag_off)).date()).replace(hour=hh, minute=mm) for d in daten]).tz_localize("America/New_York")
    return ((lok - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
def preis(t, x, ts, maxalt=900):
    i = np.searchsorted(t, ts, "right") - 1; i2 = np.maximum(i, 0); return np.where((i >= 0) & (ts - t[i2] <= maxalt), x[i2], np.nan)
t1, t2 = zeiten(G2.datum, -1, 20, 0), zeiten(G2.datum, 0, 8, 19)
Z = np.load(SP + "gold5s.npz"); tg = (histdata_echt_utc(Z["t"].astype(np.int64) * 1000) // 1000).astype(np.int64); q = Z["q"]; mg = (q[:, 3].astype(np.float64) + q[:, 7]) / 2; del q, Z
o_ = np.argsort(tg, kind="stable"); tg, mg = tg[o_], mg[o_]
G2["gold"] = preis(tg, mg, t2) - preis(tg, mg, t1); del tg, mg
U = pd.concat([pd.read_parquet(f, columns=["t", "c"]) for f in sorted(glob.glob("/home/user/btc/histdata/USDJPY_1m/*.parquet"))]).sort_values("t").drop_duplicates("t")
tu, cu = U.t.values.astype(np.int64) + 60, U.c.values
G2["yen"] = preis(tu, cu, t2) - preis(tu, cu, t1)
G2 = G2.dropna(subset=["gold", "yen"]); G2 = G2[(G2.gold != 0) & (G2.yen != 0)]
G2["best"] = np.sign(G2.gold) * np.sign(G2.yen) < 0
def pf(x): x = np.asarray(x); return x[x > 0].sum() / -x[x < 0].sum()
p(f"r779 - GNF-Tage 2013-2026 mit Gold- und Yen-Nachtbewegung: {len(G2)} (bestaetigt {G2.best.sum()}, {100 * G2.best.mean():.0f} %)")
ok = True
for nm, m in (("Lernen 2013-19", G2.datum.dt.year <= 2019), ("Pruefen 2020-26", G2.datum.dt.year >= 2020)):
    a, b = G2[m & G2.best].R, G2[m & ~G2.best].R
    p(f"  {nm}: bestaetigt n={len(a)} R {a.mean():+.3f} PF {pf(a):.2f} | nicht bestaetigt n={len(b)} R {b.mean():+.3f} PF {pf(b):.2f}")
    ok = ok and a.mean() > b.mean()
    if nm.startswith("Pruefen"):
        x = G2[m].R.values; lab = G2[m].best.values; dif = x[lab].mean() - x[~lab].mean()
        zd = np.array([(lambda l: x[l].mean() - x[~l].mean())(rng.permutation(lab)) for _ in range(2000)]); pz = (np.sum(zd >= dif) + 1) / 2001
        p(f"  Pruefen: Unterschied {dif:+.3f} R, Etiketten-Mischung p = {pz:.3f}"); ok = ok and pz < 0.05 and pf(a) > 1.5
p("  je Jahr R bestaetigt / nicht: " + " | ".join(f"{y} {g_[g_.best].R.mean():+.2f}/{g_[~g_.best].R.mean():+.2f}" for y, g_ in G2.groupby(G2.datum.dt.year)))
p(f"\n>>> r779: {'BESTANDEN' if ok else 'NICHT bestanden'}")
if ok:
    for nm, m in (("Lernen", G2.datum.dt.year <= 2019), ("Pruefen", G2.datum.dt.year >= 2020)):
        x = G2[m]; gl_ = x.R.values; gw = np.where(x.best, 1.5, 0.5) * gl_
        dd = lambda r: (np.maximum.accumulate(np.cumsum(r)) - np.cumsum(r)).max()
        p(f"  Anwendung {nm}: gleich {gl_.sum():+.1f} R (Rueckgang {dd(gl_):.1f}) | x1,5/x0,5 {gw.sum():+.1f} R (Rueckgang {dd(gw):.1f})")
open("nacht/r779_log.txt", "w").write("\n".join(LOG) + "\n")
