# r701b: Auswertung r701 (Vorab r701_vorab.json). Entwicklung 2021-23 -> Gewinner -> Test 2024 (einmal) + Info 2024-26.
import pickle, numpy as np, pandas as pd
agg = pickle.load(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/r701_agg.pkl", "rb"))
rows = []
for (anker, k, tf, es, ziel, sit, gegen, per), (n, pos, neg, rs, w) in agg.items():
    rows.append(dict(anker=anker, k=k, tf=tf, es=es, ziel=ziel, sitz=sit, richtung="gegen" if gegen else "Setup", per=per, n=n,
                     PF=(pos / neg if neg > 0 else np.nan) if n else np.nan, R=(rs / n if n else np.nan), Treffer=(100 * w / n if n else np.nan)))
Z = pd.DataFrame(rows)
W = Z.pivot_table(index=["anker", "k", "tf", "es", "ziel", "sitz", "richtung"], columns="per", values=["n", "PF", "R", "Treffer"]).reset_index()
W.columns = [f"{a}_{b}" if b else a for a, b in W.columns]
for c in ("n_Entw", "n_Test", "n_Info"): W[c] = W[c].fillna(0).astype(int)
W.round(3).to_csv("nacht/r701_varianten.csv", index=False)
sp = ["anker", "k", "tf", "es", "ziel", "sitz", "n_Entw", "Treffer_Entw", "PF_Entw", "R_Entw", "n_Test", "PF_Test", "R_Test", "n_Info", "PF_Info", "R_Info"]
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
S_ = W[W.richtung == "Setup"]; G_ = W[W.richtung == "gegen"]
print("=== Hinweis aus r700 (Tag-VWAP, 3 Sigma, 5 Min, Schluss zurueck, Stop hinter Docht, Ziel VWAP) ===")
print(W[(W.anker == "Tag") & (W.k == 3.0) & (W.tf == 5) & (W.es == "E1 Docht") & (W.ziel == "VWAP")][["richtung"] + sp].round(3).to_string(index=False))
sel = S_[S_.n_Entw >= 150].sort_values("PF_Entw", ascending=False)
print("\n=== Top 15 nach PF Entwicklung 2021-23 (n >= 150) -> Test 2024 / Info 2024-26 ===")
print(sel.head(15)[sp].round(3).to_string(index=False))
gw = sel.iloc[0]
ok = gw.PF_Test > 1.2 and gw.R_Test > 0 and gw.PF_Info > 1.2 and gw.R_Info > 0
print(f"\nGewinner: {gw.anker}, {gw.k} Sigma, {gw.tf} Min, {gw.es}, Ziel {gw.ziel}, Sitzung {gw.sitz}: Entw PF {gw.PF_Entw:.2f} R {gw.R_Entw:+.3f} (n {gw.n_Entw}) -> "
      f"Test PF {gw.PF_Test:.2f} R {gw.R_Test:+.3f} (n {gw.n_Test}) | Info PF {gw.PF_Info:.2f} R {gw.R_Info:+.3f} (n {gw.n_Info}) -> Erfolg: {'JA' if ok else 'NEIN'}")
for nm, X in (("Setup (Fade)", S_), ("Gegenrichtung (Kontrolle)", G_)):
    x = X[(X.n_Entw >= 100) & (X.n_Test >= 30)]
    print(f"\n{nm}: {len(x)} Varianten; PF > 1 in Entw UND Test {100 * ((x.PF_Entw > 1) & (x.PF_Test > 1)).mean():.1f} %; PF > 1 in allen drei {100 * ((x.PF_Entw > 1) & (x.PF_Test > 1) & (x.PF_Info > 1)).mean():.1f} %; "
          f"Median PF {x.PF_Entw.median():.2f} / {x.PF_Test.median():.2f} / {x.PF_Info.median():.2f}")
x = S_[(S_.n_Entw >= 100) & (S_.n_Test >= 30)]
for col in ("anker", "k", "tf", "es", "ziel", "sitz"):
    print(f"\nMedian (Setup) nach {col}:"); print(x.groupby(col)[["PF_Entw", "PF_Test", "PF_Info", "R_Entw", "R_Test", "R_Info"]].median().round(3).to_string())
alle3 = x[(x.PF_Entw > 1.2) & (x.PF_Test > 1.2) & (x.PF_Info > 1.2) & (x.R_Entw > 0) & (x.R_Test > 0) & (x.R_Info > 0)].sort_values("R_Entw", ascending=False)
print(f"\n{len(alle3)} Setup-Varianten mit PF > 1,2 und R > 0 in ALLEN drei Zeitraeumen (nur Info):")
print(alle3.head(25)[sp].round(3).to_string(index=False))
