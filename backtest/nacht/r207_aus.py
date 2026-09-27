# Auswertung r207: alle Kombinationen Einstieg x Filter x Sitzung x Ausstieg x Richtung auf 5 Jahren 1m-Kerzen.
# Lernen 2021-10..2023 (A) | Pruefen 2024-25 (B) | Test 2026 (C). Kontrolle Muenzwurf (je Signal zufaellig mit/gegen).
import numpy as np, pandas as pd
T = pd.read_parquet("nacht/r207_trades.parquet"); print("Signale:", len(T), T.tag.min(), "..", T.tag.max())
EXC = [c for c in T.columns if c.endswith(("|mit", "|gegen"))]; EXITS = sorted(set(c.rsplit("|", 1)[0] for c in EXC)); FIL = ["-"] + [c for c in T.columns if c.startswith(("R:", "B:"))]
rng = np.random.default_rng(0); coin = rng.random(len(T)) < 0.5
for e in EXITS: T[f"{e}|zufall"] = np.where(coin, T[f"{e}|mit"], T[f"{e}|gegen"]).astype(np.float32)
T["per"] = np.where(T.tag < "2024-01-01", 0, np.where(T.tag < "2026-01-01", 1, 2)).astype(np.int8)
VC = [f"{e}|{r}" for e in EXITS for r in ("mit", "gegen", "zufall")]
SITZ = {"Asien": T.sitzung == "Asien", "London": T.sitzung == "London", "Vorboerse": T.sitzung == "Vorboerse", "NY-Vormittag": T.sitzung == "NY-Vormittag",
        "NY-Nachmittag": T.sitzung == "NY-Nachmittag", "RTH": T.sitzung.isin(["NY-Vormittag", "NY-Nachmittag"]), "ganzer Tag": pd.Series(True, index=T.index)}
rows = []
for fn in FIL:
    fm = pd.Series(True, index=T.index) if fn == "-" else T[fn].astype(bool)
    for sn, sm in SITZ.items():
        X = T.loc[fm & sm, ["einstieg", "per"] + VC]
        if len(X) < 100: continue
        A = {"einstieg": X.einstieg.to_numpy(), "per": X.per.to_numpy()}
        for c in VC:
            v = X[c].to_numpy(); A[c + "#n"] = ~np.isnan(v); A[c + "#p"] = np.nan_to_num(np.clip(v, 0, None)); A[c + "#m"] = np.nan_to_num(np.clip(-v, 0, None)); A[c + "#s"] = np.nan_to_num(v)
        G = pd.DataFrame(A).groupby(["einstieg", "per"]).sum()
        for c in VC:
            e_, rn = c.rsplit("|", 1)
            g = G[[c + "#n", c + "#p", c + "#m", c + "#s"]].unstack("per", fill_value=0)
            for ein, r in g.iterrows():
                rec = [ein, fn, sn, e_, rn]
                for p_ in (0, 1, 2):
                    n_ = r.get((c + "#n", p_), 0); pp = r.get((c + "#p", p_), 0); mm = r.get((c + "#m", p_), 0); ss = r.get((c + "#s", p_), 0)
                    rec += [n_, pp / max(mm, 1e-9), ss]
                rows.append(rec)
    print("Filter fertig:", fn, flush=True)
R = pd.DataFrame(rows, columns=["einstieg", "filter", "sitzung", "exit", "richtung", "nA", "pfA", "usdA", "nB", "pfB", "usdB", "nC", "pfC", "usdC"])
R = R[(R.nA >= 60) & (R.nB >= 40)]; R.to_pickle("nacht/r207_R.pkl")
pd.set_option("display.width", 280); pd.set_option("display.max_colwidth", 44); pd.set_option("display.max_rows", 300)
print(f"\nKombinationen (>=60 Lern-/40 Pruef-Trades): {len(R):,}")
for rn, g in R.groupby("richtung"):
    a = g.pfA >= 1.2; b = a & (g.pfB >= 1.15); c = b & (g.nC >= 15) & (g.pfC >= 1.1)
    print(f"  {rn:7s}: {len(g):8,} | Lernen PF>=1,2: {a.sum():6,} ({a.mean():.2%}) | +Pruefen >=1,15: {b.sum():5,} | +Test 2026 >=1,1: {c.sum():5,} | "
          f"Anteil der Lern-Besten, die spaeter bestehen: {c.sum() / max(a.sum(), 1):.1%}")
R["familie"] = R.einstieg.str.replace(r" \d+m$| \(1m\)| 1m$", "", regex=True).str.replace(r"ORB-Raster \d\d:00", "ORB-Raster", regex=True)
R["besteht"] = (R.pfA >= 1.2) & (R.pfB >= 1.15) & (R.nC >= 15) & (R.pfC >= 1.1)
F = R.groupby(["familie", "richtung"]).besteht.mean().unstack()
F["vorsprung_mit"] = F["mit"] - F["zufall"]; F["vorsprung_gegen"] = F["gegen"] - F["zufall"]; F["n"] = R[R.richtung == "mit"].groupby("familie").size()
F.to_csv("nacht/r207_familien.csv")
print("\n== Familien: Anteil Kombis, die ALLE DREI Zeitraeume bestehen - echte Richtung vs. Muenzwurf (Top 30):")
print(F[F.n >= 200].sort_values("vorsprung_mit", ascending=False).head(30).round(3).to_string())
print("\n== Familien, bei denen UMGEDREHT (gegen) besser ist (Top 10):")
print(F[F.n >= 200].sort_values("vorsprung_gegen", ascending=False).head(10).round(3).to_string())
print("\n== Familien OHNE Vorsprung (mit <= Zufall) - Anzahl:", int((F[F.n >= 200].vorsprung_mit <= 0).sum()), "von", int((F.n >= 200).sum()))
R["minAB"] = R[["pfA", "pfB"]].min(axis=1)
k = ["einstieg", "filter", "sitzung", "exit", "richtung", "nA", "pfA", "nB", "pfB", "nC", "pfC", "usdC"]
print("\n== Top 40 (echt) nach min(PF Lernen, PF Pruefen), mind. 100/60 Trades, dazu Test 2026:")
print(R[(R.richtung != "zufall") & (R.nA >= 100) & (R.nB >= 60)].sort_values("minAB", ascending=False).head(40)[k].round(2).to_string(index=False))
print("\n== Zum Vergleich Top 5 Muenzwurf:"); print(R[(R.richtung == "zufall") & (R.nA >= 100) & (R.nB >= 60)].sort_values("minAB", ascending=False).head(5)[k].round(2).to_string(index=False))
