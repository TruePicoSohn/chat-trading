# Runde 528: Wo entsteht die Rendite? Zerlegung in "Tag" (09:30-16:00 NY bzw. Gold 08:20-13:30) und "Nacht" (Rest) fuer NAS100 2017-26, S&P 500 2017-26, Gold 2013-26,
# plus Monatswechsel-Effekt (Kauf Schluss letzter Handelstag, Verkauf Schluss 3. Handelstag) gegen alle anderen Tage. Aus 1-s-Balken (Ticks), in Prozent, ohne Kosten.
import numpy as np, pandas as pd
M = {"NAS100": ([f"NQH{j}" for j in range(17, 27)], 570, 960), "SP500": ([f"SPH{j}" for j in range(18, 27)], 570, 960),
     "Gold": ([f"XAUH{j}" for j in (13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26)], 500, 810)}
for name, (qs, m0, m1) in M.items():
    teile = []
    for q in qs:
        k = pd.read_parquet(f"daten/hf/{q}_1s.parquet", columns=["c"]); ny = pd.to_datetime(k.index.to_numpy(), unit="s", utc=True).tz_convert("America/New_York")
        mi = (ny.hour * 60 + ny.minute).to_numpy(); d = ny.strftime("%Y-%m-%d").to_numpy(); c = k.c.to_numpy()
        df = pd.DataFrame({"d": d, "mi": mi, "c": c})
        auf = df[df.mi < m0].groupby("d").c.last().rename("vor_auf"); zu = df[df.mi < m1].groupby("d").c.last().rename("schluss")
        teile.append(pd.concat([auf, zu], axis=1))
    D = pd.concat(teile).dropna(); D = D[~D.index.duplicated(keep="last")].sort_index(); D.index = pd.to_datetime(D.index); D = D[D.index.dayofweek < 5]
    D["tag"] = D.schluss / D.vor_auf - 1; D["nacht"] = D.vor_auf / D.schluss.shift(1) - 1; D["voll"] = D.schluss / D.schluss.shift(1) - 1; D = D.dropna()
    j = D.groupby(D.index.year)[["tag", "nacht", "voll"]].apply(lambda x: (1 + x).prod() - 1)
    print(f"\n===== {name} ({D.index[0]:%Y}-{D.index[-1]:%Y}) - Rendite je Jahr: Tag-Sitzung | Nacht | gesamt =====")
    print(" ".join(f"{y}: {r.tag:+.0%}|{r.nacht:+.0%}|{r.voll:+.0%}" for y, r in j.iterrows()))
    print(f"gesamt: Tag {(1 + D.tag).prod() - 1:+.0%}, Nacht {(1 + D.nacht).prod() - 1:+.0%}, Kaufen+Halten {(1 + D.voll).prod() - 1:+.0%} | Jahre Nacht > Tag: {(j.nacht > j.tag).sum()}/{len(j)}")
    # Monatswechsel: Tage = letzter Handelstag (Schluss->Schluss des 1. Tages) bis 3. Handelstag
    mon = D.index.to_period("M"); rang = D.groupby(mon).cumcount(); rang_rueck = D.groupby(mon).cumcount(ascending=False)
    tom = (rang <= 2).to_numpy()   # Rendite der Tage 1-3 (Schluss Vortag = letzter Tag des Vormonats)
    r = D.voll.to_numpy(); jt = pd.Series(np.where(tom, r, 0)).groupby(D.index.year.to_numpy()).apply(lambda x: (1 + x).prod() - 1)
    print(f"Monatswechsel (Tag 1-3): Schnitt {r[tom].mean() * 100:+.3f} %/Tag vs. Rest {r[~tom].mean() * 100:+.3f} %/Tag | Jahre plus {(jt > 0).sum()}/{len(jt)} | gesamt {(1 + r[tom]).prod() - 1:+.0%} in {tom.mean():.0%} der Tage")
