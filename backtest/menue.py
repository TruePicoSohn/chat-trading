import numpy as np, pandas as pd, itertools
H = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc/"
monat = pd.read_pickle(H + "monat.pkl"); monat.update(pd.read_pickle(H + "neu_monat.pkl"))
BASIS = ["Golden Cross 50/200 {'a': 50, 'b': 200} 60m", "3.12 Zwei MA {'T1': 10, 'T2': 50} 60m",
         "3.15 Kanal Ausbruch {'T': 50, 'modus': 'ausbruch'} 60m", "MACD 12/26/9 {} 60m",
         "N2b Ensemble+4h-Trend|sw=4 alle 60m"]
MENUE = [(m, f"{b} {ri}") for m in ("MGC", "MNQ") for b in BASIS for ri in ("beide", "nurLong")]
fehlt = [x for x in MENUE if x not in monat]; print("fehlend:", fehlt)
R = pd.DataFrame({k: monat[k][0] for k in MENUE}).fillna(0.0).sort_index()
N = pd.DataFrame({k: monat[k][1] for k in MENUE}).fillna(0).sort_index()
R = R[R.index >= pd.Period("2021-10", "M")]; N = N.loc[R.index]
def rot(L, K, zufall=None):
    out, wahl = {}, {}
    for i in range(L, len(R)):
        vor = R.iloc[i - L:i].sum()
        w = zufall.choice(R.columns, K, replace=False) if zufall is not None else vor.sort_values(ascending=False).index[:K]
        out[R.index[i]] = R.iloc[i][list(w)].mean(); wahl[R.index[i]] = list(w)
    return pd.Series(out), wahl
def kz(s):
    eq = s.cumsum(); return (f"{s.mean():+.2f} R/Mon | {(s>0).mean():.0%} Monate + | max. DD {(eq.cummax()-eq).max():.1f} R | "
                            + " ".join(f"{j}:{v:+.0f}" for j, v in s.groupby(s.index.year).sum().items()))
rng = np.random.default_rng(11)
print("Gleichgewichtet alle 20 Varianten:", kz(R.mean(axis=1)[R.index >= pd.Period("2022-10", "M")]))
for L, K in itertools.product((9, 12, 15), (1, 2, 3, 5)):
    s, _ = rot(L, K); s = s[s.index >= pd.Period("2022-10", "M")]
    z = [rot(L, K, rng)[0].loc[s.index].mean() for _ in range(50)]
    print(f"L={L:2d} K={K}: {kz(s)} || Zufall Median {np.median(z):+.2f} R/Mon")
s, w = rot(12, 3)
print("\nWahl L=12 K=3 der letzten 12 Monate:")
for mo in list(w)[-12:]: print(" ", mo, [f"{m} {n.split(' {')[0].split('|')[0]} {n.split()[-1]}" for m, n in w[mo]], f"{s[mo]:+.1f} R")
# Trades pro Monat der gewaehlten Varianten
tpm = np.mean([N.loc[mo, w[mo]].sum() for mo in w]); print("Trades pro Monat (alle gewaehlten zusammen):", round(tpm, 1))

print("\n--- Gleichgewichtet, ohne Auswahl (ab Okt 2021) ---")
for name, cols in (("nur Gold", [c for c in R.columns if c[0] == "MGC"]), ("nur Nasdaq", [c for c in R.columns if c[0] == "MNQ"]),
                   ("Gold+Nasdaq", list(R.columns)),
                   ("Gold nur beide", [c for c in R.columns if c[0] == "MGC" and c[1].endswith("beide")]),
                   ("Gold nur Long", [c for c in R.columns if c[0] == "MGC" and c[1].endswith("nurLong")])):
    s = R[cols].mean(axis=1); print(f"{name:15s} {kz(s)} | Trades/Mon gesamt {N[cols].sum(axis=1).mean():.0f}")
print("\nJede Gold-Variante einzeln (Summe R je Jahr):")
for c in [c for c in R.columns if c[0] == "MGC"]:
    s = R[c]; print(f"  {c[1][:60]:60s}", " ".join(f"{j}:{v:+5.0f}" for j, v in s.groupby(s.index.year).sum().items()))
