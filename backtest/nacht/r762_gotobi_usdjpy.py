#!/usr/bin/env python3
# r762: Gotobi / Tokio-Fixing auf USDJPY - genau nach r762_vorab.json (Commit ed21939).
# H1: r761-Regel unveraendert (USDJPY long 60 Min vor 00:55 UTC am Monatsletzten), alle Jahre. H2: Gotobi-Raster, Lernen 2013-19 / Pruefen 2020-26.
import glob
import numpy as np, pandas as pd
from pathlib import Path

AUS = Path(__file__).resolve().parent
NZ = 1000
rng = np.random.default_rng(762)
KOST = 0.010                              # 1,0 Pip in JPY je Runde
LOG, CSV = [], []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def kenn(x):
    x = np.asarray(x, float)
    if len(x) == 0:
        return dict(n=0, schnitt=np.nan, pf=np.nan, treffer=np.nan, summe=0.0)
    g, v = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=len(x), schnitt=x.mean() * 100, pf=g / v if v > 0 else np.inf, treffer=(x > 0).mean() * 100, summe=x.sum() * 100)


def fmt(k):
    return f"n={k['n']:4d}  Schnitt {k['schnitt']:+.4f} %  PF {k['pf']:.2f}  Treffer {k['treffer']:.0f} %  Summe {k['summe']:+.2f} %"


def sek(ix):
    return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)


U = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob(str(AUS.parent / "daten" / "hd_usdjpy_*_1m.parquet")))])
U = U.sort_values("t").drop_duplicates("t")
tU, oU = U.t.values.astype(np.int64), U.o.values; del U
p("r762 - Gotobi / Tokio-Fixing auf USDJPY (Vorab r762_vorab.json, Commit ed21939), Kosten 1,0 Pip je Runde")
p(f"USDJPY: {len(tU):,} Minuten {pd.to_datetime(tU[0], unit='s')} - {pd.to_datetime(tU[-1], unit='s')}")


def preis(ts):
    i = np.searchsorted(tU, ts); i2 = np.minimum(i, len(tU) - 1)
    return np.where((i < len(tU)) & (tU[i2] - ts < 300), oU[i2], np.nan)


ende = pd.to_datetime(tU[-1], unit="s").normalize() - pd.Timedelta(days=1)
tage = pd.bdate_range("2013-01-02", ende)
fz = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC"))
da = ~np.isnan(preis(fz))
tage, fz = tage[da], fz[da]
me = pd.Series(tage).groupby([tage.year, tage.month]).transform("max").values == tage.values
# Gotobi: 5./10./15./20./25./30. (Wochenende -> Freitag davor) + Monatsletzter
got = set(tage[me])
for y in range(2013, ende.year + 1):
    for m in range(1, 13):
        for dd in (5, 10, 15, 20, 25, 30):
            try:
                d = pd.Timestamp(y, m, dd)
            except ValueError:
                continue
            while d.weekday() >= 5:
                d -= pd.Timedelta(days=1)
            got.add(d)
gt = np.array([d in got for d in tage])
p(f"Handelstage {len(tage)}, Gotobi-Tage {gt.sum()}, Monatsletzte {me.sum()}")
lern, pruef = np.asarray(tage.year <= 2019), np.asarray(tage.year >= 2020)


def renditen(seite, W, maske):
    a = (fz - W * 60 if seite == "vor" else fz)[maske]
    pa, pb = preis(a), preis(a + W * 60)
    r = ((pb - pa) if seite == "vor" else (pa - pb)) / pa - KOST / pa      # vor: long (Dollar steigt), nach: short
    return r, a


def kontrolle(seite, W, a0, ist):
    zm = []
    while len(zm) < NZ:
        d = int(rng.integers(-720, 721))
        if abs(d) < 180 + W:
            continue
        qa, qb = preis(a0 + d * 60), preis(a0 + d * 60 + W * 60)
        rr = ((qb - qa) if seite == "vor" else (qa - qb)) / qa - KOST / qa
        rr = rr[~np.isnan(rr)]
        if len(rr) > 0.8 * len(a0):
            zm.append(rr.mean())
    zm = np.array(zm)
    return (np.sum(zm >= np.mean(ist)) + 1) / (NZ + 1), zm


def info(r, tg):
    p("   je Jahr PF: " + " | ".join(f"{y} {kenn(r[tg.year == y])['pf']:.2f}" for y in sorted(set(tg.year))))
    p(f"   brutto (ohne Kosten): Schnitt {np.mean(r + KOST / 140) * 100:+.4f} %  | in $ je Standard-Lot (100.000 $): {np.mean(r) * 1e5:+.1f} $ je Trade netto")


# ---------------------------------------------------------------- H1
p("\n=============== H1  r761-Regel unveraendert: USDJPY long 23:55 -> 00:55 UTC am Monatsletzten (2013-2026)")
r, a = renditen("vor", 60, me)
ok = ~np.isnan(r); r, a, tg = r[ok], a[ok], tage[me][ok]
k1 = kenn(r); pz1, zm = kontrolle("vor", 60, a, r)
p(f"   {fmt(k1)} | Kontroll-p {pz1:.3f} (Zufalls-Uhrzeiten Schnitt {zm.mean() * 100:+.4f} %, 95 % {np.quantile(zm, 0.95) * 100:+.4f} %)")
info(r, tg)
p(f"   Lernen 2013-19: {fmt(kenn(r[tg.year <= 2019]))}\n   Pruefen 2020-26: {fmt(kenn(r[tg.year >= 2020]))}")
h1 = k1["schnitt"] > 0 and k1["pf"] > 1.1 and pz1 < 0.05
p(f"  >>> H1: {'BESTANDEN' if h1 else 'NICHT bestanden'}")

# ---------------------------------------------------------------- H2
p("\n=============== H2  Gotobi-Raster (vor: long bis zum Fix, nach: short ab dem Fix)")
p("  Alle Varianten (Lernen | Pruefen nur zur Offenlegung, NICHT zur Auswahl):")
best, bm, det = None, -np.inf, {}
for seite in ("vor", "nach"):
    for W in (30, 60, 120):
        for tagart, mk in (("Gotobi", gt), ("Monatsletzter", me), ("alle", np.ones(len(tage), bool))):
            rl, _ = renditen(seite, W, mk & lern); rl = rl[~np.isnan(rl)]
            rp, ap = renditen(seite, W, mk & pruef); okp = ~np.isnan(rp)
            kl, kp = kenn(rl), kenn(rp[okp])
            name = f"{seite} W{W} {tagart}"
            CSV.append(dict(variante=name, **{f"lern_{x}": y for x, y in kl.items()}, **{f"pruef_{x}": y for x, y in kp.items()}))
            p(f"   {name:26s} L: {fmt(kl)}\n   {'':26s} P: {fmt(kp)}")
            det[name] = (seite, W, rp[okp], ap[okp], tage[mk & pruef][okp])
            if kl["n"] >= 60 and kl["pf"] > 1 and kl["schnitt"] > bm:
                best, bm = name, kl["schnitt"]
h2 = False
if best:
    seite, W, rp, ap, tgp = det[best]
    kp = kenn(rp); pz2, zm2 = kontrolle(seite, W, ap, rp)
    h2 = kp["schnitt"] > 0 and kp["pf"] > 1.1 and pz2 < 0.05
    p(f"\n  >>> H2: gewaehlt '{best}' | PRUEFEN: {fmt(kp)} | Kontroll-p {pz2:.3f} -> {'BESTANDEN' if h2 else 'durchgefallen'}")
    info(rp, tgp)
else:
    p("\n  >>> H2: keine Variante erfuellt die Auswahl")

p(f"\n=============== ERGEBNIS: H1 {'BESTANDEN' if h1 else 'nicht bestanden'} | H2 {'BESTANDEN' if h2 else 'nicht bestanden'}")
pd.DataFrame(CSV).to_csv(AUS / "r762_varianten.csv", index=False)
(AUS / "r762_log.txt").write_text("\n".join(LOG) + "\n")
