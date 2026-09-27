# Auswertung r189 (BTC auf MBT-Sekunden, Lernen 2025 / Pruefen 2026), Kopie der Auswertung r184: alle Kombinationen Einstieg x Filter x Sitzung x Ausstieg x Richtung (mit/gegen) auf Tick-Sekunden 2026. Lernen Jan-Mai, Pruefen Jun-Sep.
# Kontrolle: Muenzwurf = je Signal zufaellig "mit" oder "gegen" (gleiche Signale, gleiche Ausstiege).
import numpy as np, pandas as pd
T = pd.read_parquet("nacht/r189_trades.parquet"); print("Signale:", len(T))
EXC = [c for c in T.columns if c.endswith(("|mit", "|gegen"))]; EXITS = sorted(set(c.rsplit("|", 1)[0] for c in EXC)); FIL = ["-"] + [c for c in T.columns if c.startswith(("R:", "B:"))]
rng = np.random.default_rng(0); coin = rng.random(len(T)) < 0.5
for e in EXITS: T[f"{e}|zufall"] = np.where(coin, T[f"{e}|mit"], T[f"{e}|gegen"])
T["lern"] = T.tag < "2026-01-01"
SITZ = {"Asien": T.sitzung == "Asien", "London": T.sitzung == "London", "Vorboerse": T.sitzung == "Vorboerse", "NY-Vormittag": T.sitzung == "NY-Vormittag",
        "NY-Nachmittag": T.sitzung == "NY-Nachmittag", "RTH (09:30-15:45)": T.sitzung.isin(["NY-Vormittag", "NY-Nachmittag"]), "rund um die Uhr": pd.Series(True, index=T.index)}
rows = []
for fn in FIL:
    fm = pd.Series(True, index=T.index) if fn == "-" else T[fn].astype(bool)
    for sn, sm in SITZ.items():
        X = T[fm & sm]
        if len(X) < 50: continue
        for e in EXITS:
            for rn in ("mit", "gegen", "zufall"):
                v = X[f"{e}|{rn}"]; ok = v.notna(); Y = pd.DataFrame({"e": X.einstieg[ok], "l": X.lern[ok], "v": v[ok]})
                Y["p"] = Y.v.clip(lower=0); Y["m"] = (-Y.v).clip(lower=0)
                G = Y.groupby(["e", "l"]).agg(n=("v", "size"), s=("v", "sum"), p=("p", "sum"), m=("m", "sum")).unstack("l")
                for ein, r in G.iterrows():
                    rows.append((ein, fn, sn, e, rn, r[("n", True)], r[("p", True)] / max(r[("m", True)], 1e-9), r[("s", True)], r[("n", False)], r[("p", False)] / max(r[("m", False)], 1e-9), r[("s", False)]))
R = pd.DataFrame(rows, columns=["einstieg", "filter", "sitzung", "exit", "richtung", "n_A", "pf_A", "usd_A", "n_B", "pf_B", "usd_B"]).fillna(0)
R = R[(R.n_A >= 25) & (R.n_B >= 20)]; R["min"] = R[["pf_A", "pf_B"]].min(axis=1); R.to_pickle("nacht/r189_R.pkl")
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 42); pd.set_option("display.max_rows", 200)
print(f"Kombinationen mit genug Trades: {len(R):,}")
for rn, g in R.groupby("richtung"):
    print(f"  {rn:7s}: {len(g):7,} | beide PF>1: {((g.pf_A > 1) & (g.pf_B > 1)).mean():.1%} | beide >=1,3: {((g.pf_A >= 1.3) & (g.pf_B >= 1.3)).sum():5d} | beide >=1,5: {((g.pf_A >= 1.5) & (g.pf_B >= 1.5)).sum():4d}"
          f" | Jan-Mai PF>=1,5 -> Jun-Sep Median {g[g.pf_A >= 1.5].pf_B.median():.2f}")
print("\n== Je Sitzung: Anteil Kombis mit PF>1 in beiden Zeitraeumen (mit / gegen / Zufall):")
print(R.groupby(["sitzung", "richtung"]).apply(lambda g: ((g.pf_A > 1) & (g.pf_B > 1)).mean()).unstack().round(3).to_string())
print("\n== Je Ausstieg (mit / gegen / Zufall):")
print(R.groupby(["exit", "richtung"]).apply(lambda g: ((g.pf_A > 1) & (g.pf_B > 1)).mean()).unstack().round(3).to_string())
k = ["einstieg", "filter", "sitzung", "exit", "richtung", "n_A", "pf_A", "n_B", "pf_B", "usd_B"]
print("\n== Top 40 stabil (echte Richtung 'mit' oder 'gegen'), mind. 40/30 Trades:")
print(R[(R.richtung != "zufall") & (R.n_A >= 40) & (R.n_B >= 30)].sort_values("min", ascending=False).head(40)[k].round(2).to_string(index=False))
print("\n== Zum Vergleich: Top 5 Zufall:"); print(R[(R.richtung == "zufall") & (R.n_A >= 40) & (R.n_B >= 30)].sort_values("min", ascending=False).head(5)[k].round(2).to_string(index=False))
R["familie"] = R.einstieg.str.replace(r" \d+m$", "", regex=True).str.replace(r"ORB-Raster \d\d:00", "ORB-Raster", regex=True)
F = R.groupby(["familie", "richtung"]).apply(lambda g: ((g.pf_A > 1.1) & (g.pf_B > 1.1)).mean()).unstack()
F["vorsprung_mit"] = F["mit"] - F["zufall"]; F["vorsprung_gegen"] = F["gegen"] - F["zufall"]; F["n"] = R[R.richtung == "mit"].groupby("familie").size()
print("\n== Familien mit groesstem Vorsprung vor dem Zufall (Anteil PF>1,1 in beiden Zeitraeumen):")
print(F[F.n >= 100].sort_values("vorsprung_mit", ascending=False).head(20).round(3).to_string())
print("\n== Familien, bei denen die GEGEN-Richtung besser ist (Signal umdrehen):")
print(F[F.n >= 100].sort_values("vorsprung_gegen", ascending=False).head(10).round(3).to_string())
