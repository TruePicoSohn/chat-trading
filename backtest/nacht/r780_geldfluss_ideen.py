#!/usr/bin/env python3
# r780: eigene Geldfluss-Ideen - genau nach r780_vorab.json (Commit b5fa9a5).
import sys, glob, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/btc")
import numpy as np, pandas as pd
from lesen import histdata_echt_utc
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
rng = np.random.default_rng(780); LOG = []; NZ = 1000; ALPHA = 0.0125
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)
def kenn(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) == 0: return dict(n=0, schnitt=np.nan, pf=np.nan, treffer=np.nan)
    g, v = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=len(x), schnitt=x.mean(), pf=g / v if v > 0 else np.inf, treffer=100 * (x > 0).mean())
def sek(ix): return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
def lookup(t, x, maxalt):
    def f(ts):
        i = np.searchsorted(t, ts, "right") - 1; i2 = np.maximum(i, 0)
        return np.where((i >= 0) & (ts - t[i2] <= maxalt), x[i2], np.nan)
    return f

# ----------------------------------------------------------------- Kalender wie r762
U = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob("backtest/daten/hd_usdjpy_*_1m.parquet"))]).sort_values("t").drop_duplicates("t")
tU, oU = U.t.values.astype(np.int64), U.o.values; del U
def pU(ts):
    i = np.searchsorted(tU, ts); i2 = np.minimum(i, len(tU) - 1)
    return np.where((i < len(tU)) & (tU[i2] - ts < 300), oU[i2], np.nan)
tage = pd.bdate_range("2013-01-02", "2026-10-31")
fz = sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC")); da = ~np.isnan(pU(fz)); tage, fz = tage[da], fz[da]
me = pd.Series(tage).groupby([tage.year, tage.month]).transform("max").values == tage.values
got = set(tage[me])
for y in range(2013, 2027):
    for m in range(1, 13):
        for dd in (5, 10, 15, 20, 25, 30):
            try: d = pd.Timestamp(y, m, dd)
            except ValueError: continue
            while d.weekday() >= 5: d -= pd.Timedelta(days=1)
            got.add(d)
gt = np.array([d in got for d in tage])
uj = (pU(fz) - pU(fz + 7200) - 0.010) / pU(fz)                     # USDJPY-Monatsletzter (Referenz fuer Korrelation)
p(f"r780 - Kalender: {len(tage)} Tage 2013-01..2026-10, Monatsletzte {me.sum()}, Gotobi {gt.sum()}")

# ----------------------------------------------------------------- Preise Gold / EURUSD
Z = np.load(SP + "gold5s.npz"); tg = (histdata_echt_utc(Z["t"].astype(np.int64) * 1000) // 1000).astype(np.int64)
q = Z["q"]; mg = (q[:, 3].astype(np.float64) + q[:, 7]) / 2; del q, Z; o_ = np.argsort(tg, kind="stable"); tg, mg = tg[o_], mg[o_]
pG = lookup(tg, mg, 900)
E = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob("backtest/daten/hd_eurusd*_1m.parquet"))]).sort_values("t").drop_duplicates("t")
tE, oE = E.t.values.astype(np.int64), E.o.values; del E
def pE(ts):
    i = np.searchsorted(tE, ts); i2 = np.minimum(i, len(tE) - 1)
    return np.where((i < len(tE)) & (tE[i2] - ts < 300), oE[i2], np.nan)

def echo(name, pf_, kost, maske):
    a0 = fz[maske]; jahr = tage[maske].year.values
    r = (pf_(a0 + 7200) - pf_(a0) - kost) / pf_(a0)
    k = kenn(r); kl, kp = kenn(r[jahr <= 2019]), kenn(r[jahr >= 2020])
    zm = []
    while len(zm) < NZ:
        d = int(rng.integers(-720, 721))
        if abs(d) < 300: continue
        rr = (pf_(a0 + d * 60 + 7200) - pf_(a0 + d * 60) - kost) / pf_(a0 + d * 60); rr = rr[np.isfinite(rr)]
        if len(rr) > 0.8 * np.isfinite(r).sum(): zm.append(rr.mean())
    zm = np.array(zm); pz = (np.sum(zm >= np.nanmean(r)) + 1) / (NZ + 1)
    ok = k["schnitt"] > 0 and k["pf"] > 1.3 and kl["pf"] > 1 and kp["pf"] > 1 and pz < ALPHA
    p(f"\n=== {name}")
    p(f"  2013-26: n={k['n']} Schnitt {100 * k['schnitt']:+.4f} % PF {k['pf']:.2f} Treffer {k['treffer']:.0f} % | 2013-19 PF {kl['pf']:.2f} (n {kl['n']}) | 2020-26 PF {kp['pf']:.2f} (n {kp['n']})")
    p(f"  Kontrolle verschobene Fenster: Median {100 * np.median(zm):+.4f} %, 95 % {100 * np.quantile(zm, .95):+.4f} % -> p = {pz:.3f}")
    p("  je Jahr PF: " + " | ".join(f"{y} {kenn(r[jahr == y])['pf']:.2f}" for y in sorted(set(jahr))))
    p(f"  -> {'BESTANDEN' if ok else 'nicht bestanden'}")
    return ok, pd.Series(r, index=tage[maske])

ERG = {}
ERG["E1"] = echo("E1 Dollar-Echo: Gold LONG 00:55-02:55 UTC am Monatsletzten (Kosten 0,22 $/oz)", pG, 0.22, me)
ERG["E2"] = echo("E2 wie E1 an allen Gotobi-Tagen", pG, 0.22, gt)
ERG["E3"] = echo("E3 Dollar-Echo: EURUSD LONG 00:55-02:55 UTC am Monatsletzten (Kosten 1 Pip)", pE, 0.0001, me)
p("  (Info) brutto ohne Kosten, Monatsletzter: Gold {:+.4f} %, EURUSD {:+.4f} %, USDJPY short {:+.4f} %".format(
    100 * np.nanmean((pG(fz[me] + 7200) - pG(fz[me])) / pG(fz[me])), 100 * np.nanmean((pE(fz[me] + 7200) - pE(fz[me])) / pE(fz[me])),
    100 * np.nanmean((pU(fz[me]) - pU(fz[me] + 7200)) / pU(fz[me]))))

# ----------------------------------------------------------------- E4 Pensions-Umschichtung NQ
d = pd.read_parquet("backtest/daten/nq_1m_db.parquet", columns=["t", "o_adj", "c_adj"]).sort_values("t")
z = pd.to_datetime(d.t.values, unit="s", utc=True).tz_convert("America/New_York")
mi = (z.hour * 60 + z.minute).values; dat = pd.DatetimeIndex(z.tz_localize(None).normalize())
D = pd.DataFrame({"dat": dat, "mi": mi, "o": d.o_adj.values, "c": d.c_adj.values}); del d, z
rth = D[(D.mi >= 570) & (D.mi <= 959)]
tag_rth = rth.groupby("dat").size()
o15 = D[D.mi == 900].groupby("dat").o.first(); c1559 = D[D.mi == 959].groupby("dat").c.last()
td = pd.DataFrame({"n": tag_rth}).join(o15.rename("o15")).join(c1559.rename("c1559"))
td = td[td.index >= "2010-06-01"]
letzt = td.groupby([td.index.year, td.index.month]).apply(lambda g: g.index.max()).values
rows = []; vor_schluss = None
for i, ld in enumerate(letzt):
    ld = pd.Timestamp(ld); r_ = td.loc[ld]
    if vor_schluss is not None and np.isfinite(r_.o15) and np.isfinite(r_.c1559):
        mtd = r_.o15 - vor_schluss
        if mtd != 0:
            rows.append((ld, mtd, -np.sign(mtd) * (r_.c1559 - r_.o15), r_.c1559 - r_.o15))
    vor_schluss = r_.c1559 if np.isfinite(r_.c1559) else td.loc[:ld].c1559.dropna().iloc[-1]
P4 = pd.DataFrame(rows, columns=["dat", "mtd", "brutto", "roh"]).set_index("dat"); P4["netto"] = P4.brutto - 0.75
L4, T4 = P4[P4.index.year <= 2017], P4[P4.index.year >= 2018]
kl, kp = kenn(L4.netto), kenn(T4.netto)
zm = np.array([(np.where(rng.random(len(T4)) < .5, 1, -1) * T4.brutto.values - 0.75).mean() for _ in range(2000)]); pz = (np.sum(zm >= T4.netto.mean()) + 1) / 2001
ok4 = kp["schnitt"] > 0 and kp["pf"] > 1.3 and kl["pf"] > 1 and pz < ALPHA
p("\n=== E4 Pensions-Umschichtung: NQ am letzten Handelstag 15:00-15:59 NY GEGEN die Monatsbewegung (Kosten 0,75 Pkt)")
p(f"  Monate ausgelassen (Halbtag/fehlende Kurse): {len(letzt) - 1 - len(P4)}")
p(f"  Lernen 2010-17: n={kl['n']} Schnitt {kl['schnitt']:+.2f} Pkt PF {kl['pf']:.2f} Treffer {kl['treffer']:.0f} %")
p(f"  Pruefen 2018-26: n={kp['n']} Schnitt {kp['schnitt']:+.2f} Pkt PF {kp['pf']:.2f} Treffer {kp['treffer']:.0f} % | Zufallsrichtung p = {pz:.3f}")
p("  je Jahr Summe Pkt: " + " | ".join(f"{y} {g.netto.sum():+.0f}" for y, g in P4.groupby(P4.index.year)))
p(f"  (Info) letzte Stunde am Monatsletzten ohne Richtung (roh): Schnitt {P4.roh.mean():+.2f} Pkt; nach Monats-Drittel (klein/mittel/gross |MTD| relativ):")
P4["rel"] = (P4.mtd.abs() / (P4.mtd.abs().rolling(24, min_periods=6).median().shift(1)))
for nm, m in (("klein", P4.rel < 0.7), ("mittel", (P4.rel >= 0.7) & (P4.rel < 1.4)), ("gross", P4.rel >= 1.4)):
    x = P4[m].netto; p(f"     |MTD| {nm}: n={len(x)} Schnitt {x.mean():+.2f} Pkt PF {kenn(x)['pf']:.2f}")
p(f"  -> {'BESTANDEN' if ok4 else 'nicht bestanden'}")

p("\n=============== ERGEBNIS r780: " + " | ".join(f"{k} {'BESTANDEN' if v[0] else 'nein'}" for k, v in ERG.items()) + f" | E4 {'BESTANDEN' if ok4 else 'nein'}")
best = [k for k, v in ERG.items() if v[0]]
if best:
    ref = pd.Series(uj[me], index=tage[me])
    for k in best:
        j = pd.concat([ERG[k][1].rename("x"), ref.rename("uj")], axis=1).dropna(); p(f"  Korrelation {k} zu USDJPY-Monatsletzter (gleiche Tage): {j.corr().iloc[0, 1]:+.2f} (n {len(j)})")
open("backtest/nacht/r780_log.txt", "w").write("\n".join(LOG) + "\n")
