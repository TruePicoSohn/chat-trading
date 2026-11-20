# Runde 529: Gold-Nacht-Effekt (r528: Tag-Sitzung 2013-26 -42 %, Nacht +297 %) als MFFU-taugliche Intraday-Regel: Gold in der US-Tagessitzung SHORT.
# Einstieg erste Sekunde nach E (07:00/08:00/08:20/09:30 NY), Ausstieg X (11:30/13:30/16:00/16:50), ohne Stop bzw. mit Schutzstop 0,5/1,0 Tages-ATR. Kosten 0,35 $/oz.
# 14 Jahre Ticks (HistData 2013-26). Kennzahlen in $ je Unze und PF; Kontrolle: LONG gleiche Zeiten (Spiegel) und Tag-Short nur in Aufwaertstrend-Jahren?
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from r481_ict_grid import ausfuehren
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
QU = [f"XAUH{j}" for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)]; zeilen = []
def zeit(datum_ny, minute):
    t = (pd.to_datetime(datum_ny).tz_localize("America/New_York") + pd.to_timedelta(minute, unit="m"))
    return ((t.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
for asset in QU:
    jahr = 2000 + int(asset[-2:]); s0, c1, hi, lo, *_ = raster(asset); n = len(c1)
    tage = pd.date_range(f"{jahr}-01-01", f"{jahr}-12-31", freq="B").strftime("%Y-%m-%d")
    k = pd.read_parquet(f"daten/hf/{asset}_1s.parquet", columns=["h", "l"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
    tg = pd.DataFrame({"d": (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d"), "h": k.h.to_numpy(), "l": k.l.to_numpy()}).groupby("d").agg(H=("h", "max"), L=("l", "min"))
    atr = (tg.H - tg.L).rolling(14).mean().shift(1).reindex(tage).ffill().to_numpy()
    for e_min, x_min, stop in itertools.product((420, 480, 500, 570), (690, 810, 960, 1010), (0.0, 0.5, 1.0)):
        if x_min <= e_min + 60: continue
        es = zeit(tage, e_min); xs = zeit(tage, x_min); ok = (es - s0 > 0) & (xs - s0 < n - 2) & np.isfinite(atr)
        es, xs, a = es[ok], xs[ok], atr[ok]
        # nur Tage mit Handel um den Einstieg (Kurs bewegt sich in den 10 min davor) -> Feiertage raus
        i = es - s0; aktiv = np.array([np.ptp(c1[max(0, j - 600):j + 1]) > 0 for j in i]); es, xs, a = es[aktiv], xs[aktiv], a[aktiv]
        ref = c1[es - s0 + 1]
        for d in (-1, 1):
            st = ref - d * (stop * a if stop else 1e6)
            R, _ = ausfuehren(s0, c1, hi, lo, es, np.full(len(es), d, np.int64), np.zeros(len(es), np.int64), ref, st, np.full(len(es), 1e9), es, xs, 0.35)
            # R ist auf den Stopabstand normiert -> zurueck in $/oz
            usd = R * np.abs(ref - st)
            ok2 = np.isfinite(usd)
            zeilen.append(dict(jahr=jahr, e=e_min, x=x_min, stop=stop, richtung="Short" if d == -1 else "Long", n=int(ok2.sum()), usd=np.nansum(usd), pf=pf(usd[ok2])))
    print(asset, "fertig", flush=True); del c1, hi, lo
Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r529_gold_tag_short.csv", index=False)
for ri, g in Z.groupby("richtung"):
    P = g.pivot_table(index=["e", "x", "stop"], columns="jahr", values="pf"); S = g.pivot_table(index=["e", "x", "stop"], columns="jahr", values="usd"); plus = (S > 0).sum(axis=1)
    print(f"\n== Gold Tagessitzung {ri}: {len(P)} Varianten | Anteil PF>1 je Jahr: " + " ".join(f"{j}:{(P[j] > 1).mean():.0%}" for j in P.columns))
    print(f"   Jahre plus Median {plus.median():.0f}/14, >=10/14: {(plus >= 10).mean():.0%} | Gewinn 14 J.: {(S.sum(axis=1) > 0).mean():.0%} | Median {S.sum(axis=1).median():+.0f} $/oz (x10 = $ je MGC)")
    best = S.sum(axis=1).sort_values(ascending=False).head(6)
    for p_, v in best.items(): print(f"   E {p_[0]} X {p_[1]} Stop {p_[2]}: {v:+.0f} $/oz, Jahre plus {plus[p_]}/14 | " + " ".join(f"{S.at[p_, j]:+.0f}" for j in S.columns))
