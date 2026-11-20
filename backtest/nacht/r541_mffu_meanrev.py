# Runde 541: MFFU Builder 50K mit Index-Mean-Reversion als TAGESHANDEL (MFFU-tauglich): Signal RSI2(Tagesschluss 16:00) < Schwelle (ohne Trendfilter),
# am naechsten Handelstag Kauf 09:30 (erste Sekunde), Verkauf 16:00 oder Schutzstop (keiner / 1,0 / 1,5 / 2,0 % unter Einstieg). Sekundengenau aus Ticks.
# Kosten: MNQ 2,48 $ + 2 Ticks (=1,74 Pkt), MES 2,48 $ + 2 Ticks (=1,0 Pkt). NQ 2 $/Pkt, MES 5 $/Pkt. MFFU-Regeln wie r486; Monate mit Auszahlung je 12 Monate.
import sys, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r539_tages_meanrev import tagesdaten, M
src = open("nacht/r486_mffu_builder.py").read().split("def auswerten")[0].replace('return {"Auszahlungen": len(auszahl),', 'return {"liste": [d for d, _ in auszahl], "Auszahlungen": len(auszahl),')
exec(src)
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
def rsi(c, n=2):
    d = c.diff(); g = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); v = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + g / v.replace(0, np.nan))
@numba.njit(cache=True)
def tag_handel(s0, c, hi, lo, e_sec, x_sec, stop_pct):
    m = len(e_sec); out = np.full(m, np.nan); n = len(c)
    for k in range(m):
        i = e_sec[k] - s0; x = x_sec[k] - s0
        if i < 0 or x >= n or x <= i: continue
        e = c[i]; sl = e * (1 - stop_pct) if stop_pct > 0 else -1.0; aus = c[x]
        for q in range(i + 1, x + 1):
            if lo[q] <= sl: aus = min(sl, hi[q]); break
        out[k] = aus - e
    return out
def ny_sek(daten, minute):
    t = pd.to_datetime(daten).tz_localize("America/New_York") + pd.to_timedelta(minute, unit="m")
    return ((t.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
ERG = {}
for name, pv, kost, thr in (("NAS100", 2.0, 1.74, 15), ("SP500", 5.0, 1.0, 20)):
    qs, _, (auf, zu) = M[name]; D = tagesdaten(qs, auf, zu); r = rsi(D.c).to_numpy(); sig = np.flatnonzero(r[200:-1] < thr) + 200
    handelstage = D.index[sig + 1]; e_all = ny_sek(handelstage.strftime("%Y-%m-%d"), 570); x_all = ny_sek(handelstage.strftime("%Y-%m-%d"), 959)
    for stop in (0.0, 0.01, 0.015, 0.02):
        pkt = np.full(len(sig), np.nan)
        for q in qs:
            s0, c1, hi, lo, *_ = raster(q); sel = (e_all >= s0) & (x_all < s0 + len(c1))
            if sel.any(): pkt[sel] = tag_handel(s0, c1, hi, lo, e_all[sel], x_all[sel], stop)
            del c1, hi, lo
        ok = np.isfinite(pkt); usd = (pkt[ok] - kost) * pv; tage = handelstage[ok]
        ERG[(name, stop)] = pd.Series(usd, index=tage.strftime("%Y-%m-%d"))
        j = ERG[(name, stop)].groupby(tage.year).sum(); eq = np.cumsum(usd)
        print(f"{name} RSI2<{thr} Tag, Stop {stop:.1%}: {ok.sum()} Tr, Schnitt {usd.mean():+.1f} $/Kontrakt, Treffer {(usd > 0).mean():.0%}, PF {pf(usd):.2f}, "
              f"Jahre plus {(j > 0).sum()}/{len(j)}, schlechtester Tag {usd.min():+.0f} $, max. Rueckgang {(np.maximum.accumulate(eq) - eq).max():,.0f} $ | " + " ".join(f"{y}:{v:+.0f}" for y, v in j.items()), flush=True)
def mffu(serie, name):
    tage_list = [(d, [v]) for d, v in serie.groupby(level=0).sum().sort_index().items()]
    alle = pd.bdate_range(tage_list[0][0], tage_list[-1][0]).strftime("%Y-%m-%d"); dd = dict(tage_list); tage_list = [(d, dd.get(d, [])) for d in alle]
    E = []
    for s in range(0, max(1, len(tage_list) - 252), 10):
        rr = simuliere(tage_list, s, max_tage=252); E.append((len({(x.year, x.month) for x in rr["liste"]}), rr["netto"], rr["Evals"], rr["Auszahlungen"]))
    E = np.array(E)
    print(f"  MFFU {name}: {len(E)} Starts | Monate mit Auszahlung je 12: Median {np.median(E[:, 0]):.0f}, Mittel {E[:, 0].mean():.1f}, >=6: {(E[:, 0] >= 6).mean():.0%}, keiner {(E[:, 0] == 0).mean():.0%} | "
          f"Auszahlungen Median {np.median(E[:, 3]):.0f} | netto Median {np.median(E[:, 1]):,.0f} $ (25 % {np.percentile(E[:, 1], 25):,.0f} / 75 % {np.percentile(E[:, 1], 75):,.0f}) | Evals {np.median(E[:, 2]):.0f}", flush=True)
print("\nMFFU-Simulation (Builder 50K), Stop 1,5 %:")
for kn, ks in ((2, 0), (4, 0), (0, 2), (0, 4), (2, 2), (3, 3), (4, 4)):
    teile = []
    if kn: teile.append(ERG[("NAS100", 0.015)] * kn)
    if ks: teile.append(ERG[("SP500", 0.015)] * ks)
    mffu(pd.concat(teile), f"{kn} MNQ + {ks} MES")
