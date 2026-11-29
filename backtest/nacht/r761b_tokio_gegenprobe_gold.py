#!/usr/bin/env python3
# r761b: Gegenprobe der r761-Regel "Dollar steigt 60 Min vor dem Tokio-Fixing am Monatsletzten" auf Gold (XAUUSD) und Silber - Vorab r761b_vorab.json.
import sys, glob
import numpy as np, pandas as pd
from pathlib import Path
sys.path.insert(0, "/home/user/btc")
from lesen import histdata_echt_utc

AUS = Path(__file__).resolve().parent
H = "/home/user/btc/histdata"
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
NZ = 1000
rng = np.random.default_rng(7612)
LOG = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def kenn(x):
    x = np.asarray(x, float); g, v = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=len(x), schnitt=x.mean() * 100, pf=g / v if v > 0 else np.inf, treffer=(x > 0).mean() * 100, summe=x.sum() * 100)


def fmt(k):
    return f"n={k['n']:4d}  Schnitt {k['schnitt']:+.4f} %  PF {k['pf']:.2f}  Treffer {k['treffer']:.0f} %  Summe {k['summe']:+.2f} %"


def sek(ix):
    return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)


def macher(t, x, maxalt):
    """Kurs zur Zeit ts: letzter Wert mit t <= ts (hoechstens maxalt Sekunden alt)."""
    def preis(ts):
        i = np.searchsorted(t, ts, "right") - 1
        i2 = np.maximum(i, 0)
        return np.where((i >= 0) & (ts - t[i2] <= maxalt), x[i2], np.nan)
    return preis


tage = pd.bdate_range("2013-01-02", "2026-11-13")
fz_all = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC"))
W = 60


def auswerten(name, preis, kost):
    da = ~np.isnan(preis(fz_all))
    tg, fz = tage[da], fz_all[da]
    me = pd.Series(tg).groupby([tg.year, tg.month]).transform("max").values == tg.values
    tg, fz = tg[me], fz[me]
    a, b = fz - W * 60, fz
    pa, pb = preis(a), preis(b)
    r = (pa - pb) / pa - kost                        # short (Dollar long)
    ok = ~np.isnan(r); r, tg, a0 = r[ok], tg[ok], a[ok]
    k = kenn(r)
    zm = []
    while len(zm) < NZ:
        d = int(rng.integers(-720, 721))
        if abs(d) < 180 + W:
            continue
        qa, qb = preis(a0 + d * 60), preis(a0 + d * 60 + W * 60)
        rr = (qa - qb) / qa - kost; rr = rr[~np.isnan(rr)]
        if len(rr) > 0.8 * len(a0):
            zm.append(rr.mean())
    zm = np.array(zm); pz = (np.sum(zm >= r.mean()) + 1) / (NZ + 1)
    p(f"\n{name}: {fmt(k)} | Kontroll-p {pz:.3f} (Zufalls-Uhrzeiten Schnitt {zm.mean() * 100:+.4f} %, 95 % {np.quantile(zm, 0.95) * 100:+.4f} %)")
    p(f"   brutto (ohne Kosten): Schnitt {(r + kost).mean() * 100:+.4f} %, PF {kenn(r + kost)['pf']:.2f}")
    p("   je Jahr PF: " + " | ".join(f"{y} {kenn(r[tg.year == y])['pf']:.2f}" for y in sorted(set(tg.year))))
    p(f"   Lernen 2013-19: {fmt(kenn(r[tg.year <= 2019]))}\n   Pruefen 2020-26: {fmt(kenn(r[tg.year >= 2020]))}")
    return pd.Series(r, index=tg.to_period("M")), pz, k


p("r761b - Gegenprobe Tokio-Fixing am Monatsletzten (Dollar long 23:55 -> 00:55 UTC), Vorab r761b_vorab.json")
# EURUSD (Referenz aus r761)
E = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob(f"{H}/EURUSD_1m/*.parquet"))]).sort_values("t").drop_duplicates("t")
tE, oE = E.t.values.astype(np.int64), E.o.values; del E
# Eroeffnung der Minute ts ~ letzter Schluss davor; fuer EURUSD wie r761 die Eroeffnung der ersten Minute >= ts
def preisE(ts):
    i = np.searchsorted(tE, ts); i2 = np.minimum(i, len(tE) - 1)
    return np.where((i < len(tE)) & (tE[i2] - ts < 300), oE[i2], np.nan)
rE, _, _ = auswerten("EURUSD (Referenz r761, 0,8 Pip)", lambda ts: preisE(ts), 0.00008 / 1.15)
# Gold 5 s (Zeit korrigiert)
Z = np.load(SP + "gold5s.npz")
tG = (histdata_echt_utc(Z["t"].astype(np.int64) * 1000) // 1000).astype(np.int64)
q = Z["q"]; mG = (q[:, 3].astype(np.float64) + q[:, 7]) / 2; del q, Z
o_ = np.argsort(tG, kind="stable"); tG, mG = tG[o_], mG[o_]
rG, pzG, kG = auswerten("GOLD XAUUSD (0,02 %)", macher(tG, mG, 120), 0.0002)
del tG, mG
S = pd.concat([pd.read_parquet(f, columns=["t", "c"]) for f in sorted(glob.glob(f"{H}/XAGUSD_1m/*.parquet"))]).sort_values("t").drop_duplicates("t")
rS, _, _ = auswerten("SILBER XAGUSD (0,10 %, nur beschreibend)", macher(S.t.values.astype(np.int64) + 60, S.c.values, 300), 0.0010)

j = pd.concat([rE.rename("E"), rG.rename("G")], axis=1).dropna()
kor = np.corrcoef(j.E, j.G)[0, 1]
p(f"\nKorrelation der Monats-Ergebnisse EURUSD/Gold: {kor:+.2f} ({len(j)} gemeinsame Monate); beide im Plus: {((j.E > 0) & (j.G > 0)).mean():.0%}")
ok = kG["schnitt"] > 0 and kG["pf"] > 1.1 and pzG < 0.05 and kor > 0
p(f"\n>>> r761b Gegenprobe Gold: {'BESTANDEN' if ok else 'NICHT bestanden'} (Gold Schnitt {kG['schnitt']:+.4f} %, PF {kG['pf']:.2f}, p {pzG:.3f}, Korrelation {kor:+.2f})")
(AUS / "r761b_log.txt").write_text("\n".join(LOG) + "\n")
