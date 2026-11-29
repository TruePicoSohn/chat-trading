# r733 (Vorab nacht/r733_vorab.json, Commit df0e35d): Fear & Greed Index als Signal fuer BTC/ETH.
import json, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
F = pd.DataFrame(json.load(open("/home/user/btc/sentiment/fear_greed.json"))["data"]); F["datum"] = pd.to_datetime(F.timestamp.astype(int), unit="s").dt.normalize()
F = F.set_index("datum").value.astype(int).sort_index(); F = F[~F.index.duplicated()]
K = pd.read_parquet("/home/user/btc/binance/spot_1d/spot_1d.parquet"); P = K.pivot(index="datum", columns="sym", values="c").sort_index()
print(f"Index {F.index.min().date()}..{F.index.max().date()} ({len(F)} Tage), Preise bis {P.index.max().date()}")
rng = np.random.default_rng(733); ENDE_E = pd.Timestamp("2022-12-31")
def trades(px, sig_tage, N, richt):
    out = []; frei = pd.Timestamp("1900-01-01")
    for d in sig_tage:
        if d <= frei: continue
        x = d + pd.Timedelta(days=N)
        if d not in px.index or x not in px.index or np.isnan(px[d]) or np.isnan(px[x]): continue
        out.append((d, richt * (px[x] / px[d] - 1) - 0.001 - 0.0003 * N)); frei = x
    return out
def kontrolle(px, tage, n, N, richt, k=1000):
    tage = [d for d in tage if (d + pd.Timedelta(days=N)) in px.index and np.isfinite(px.get(d + pd.Timedelta(days=N), np.nan)) and np.isfinite(px[d])]
    if n == 0 or len(tage) < n: return np.nan
    a = np.array([richt * (px[d + pd.Timedelta(days=N)] / px[d] - 1) - 0.001 - 0.0003 * N for d in tage])
    return np.quantile([a[rng.choice(len(a), n, replace=False)].mean() for _ in range(k)], 0.95)
zeilen = []
for coin in ("BTC", "ETH"):
    px = P[coin].dropna(); gem = F.index.intersection(px.index)
    for fam, schw, richt, cond in (("S1 Angst kaufen", (10, 15, 20, 25), 1, lambda v, x: v <= x), ("S2 Gier verkaufen", (75, 80, 85, 90), -1, lambda v, x: v >= x)):
        for x in schw:
            for N in (7, 14, 30):
                sig = [d for d in gem if cond(F[d], x)]; T = trades(px, sig, N, richt); ok_all = True; txt = []
                for nm, m in (("Entw", lambda d: d <= ENDE_E), ("Test", lambda d: d > ENDE_E)):
                    v = np.array([r for d, r in T if m(d)]); tage_p = [d for d in gem if m(d)]
                    q95 = kontrolle(px, tage_p, len(v), N, richt) if len(v) else np.nan
                    ok = len(v) >= 10 and v.mean() > 0 and v.mean() > q95; ok_all &= ok
                    txt.append((len(v), v.mean() if len(v) else np.nan, q95))
                zeilen.append(dict(Coin=coin, Familie=fam, Schwelle=x, Tage=N, N_E=txt[0][0], Mittel_E=txt[0][1], K95_E=txt[0][2], N_T=txt[1][0], Mittel_T=txt[1][1], K95_T=txt[1][2], robust=ok_all))
R = pd.DataFrame(zeilen); pd.set_option("display.width", 220)
print(R.assign(**{c: (R[c] * 100).round(1) for c in ("Mittel_E", "K95_E", "Mittel_T", "K95_T")}).to_string(index=False))
for fam in R.Familie.unique():
    b = R[(R.Familie == fam) & (R.Coin == "BTC")].robust.mean(); e = R[(R.Familie == fam) & (R.Coin == "ETH")].robust.mean()
    print(f"{fam}: robust BTC {100*b:.0f} %, ETH {100*e:.0f} % -> {'BESTEHT' if b >= 0.5 and e >= 0.5 else 'besteht NICHT'}")
R.to_csv("nacht/r733_ergebnis.csv", index=False)
