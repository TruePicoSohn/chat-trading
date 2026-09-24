import numpy as np, pandas as pd, itertools
pd.set_option("display.width", 220)
monat = pd.read_pickle("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc/monat.pkl")
R = pd.DataFrame({k: v[0] for k, v in monat.items()}).fillna(0.0).sort_index()
N = pd.DataFrame({k: v[1] for k, v in monat.items()}).fillna(0).sort_index()
R = R[R.index >= pd.Period("2021-10", "M")]; N = N.loc[R.index]
OOS = R.index >= pd.Period("2024-01", "M")
def kz(serie):
    s = serie.dropna(); eq = s.cumsum(); dd = (eq.cummax() - eq).max()
    return f"{s.mean():+.2f} R/Monat | {(s > 0).mean():.0%} Monate im Plus | Summe {s.sum():+.1f} R | max. DD {dd:.1f} R"
print("Varianten:", R.shape[1], "Monate:", R.shape[0])

print("\n(1) Pro Markt: beste Variante nach 2021-2023 (Summe R, mind. 5 Trades/Monat), Ergebnis 2024-2026")
for m in sorted({k[0] for k in R.columns}):
    cols = [c for c in R.columns if c[0] == m]
    ist = R.loc[~OOS, cols]; aktiv = N.loc[~OOS, cols].sum() >= 5 * (~OOS).sum()
    best = ist.sum()[aktiv].sort_values(ascending=False)
    top = best.index[:5]
    print(f"  {m}: Top-5 nach IS -> OOS je Variante: " + " | ".join(f"{R.loc[OOS, c].sum():+.1f}" for c in top),
          f"|| Median aller Varianten OOS {R.loc[OOS, cols].sum().median():+.1f} R")
    print(f"      Beste IS-Variante: {top[0][1]}  IS {best.iloc[0]:+.1f} R -> OOS {R.loc[OOS, top[0]].sum():+.1f} R")

print("\n(2) Rotation: jeden Monat die K Varianten mit bester Summe der letzten L Monate (je 1/K Risiko)")
def rotation(cols, L, K, rng=None):
    out = {}
    for i in range(L, len(R)):
        vor = R.iloc[i - L:i][cols].sum()
        akt = N.iloc[i - L:i][cols].sum() >= L          # nur Varianten, die auch handeln
        kand = vor[akt]
        if rng is not None: wahl = rng.choice(kand.index, K, replace=False)
        else: wahl = kand.sort_values(ascending=False).index[:K]
        out[R.index[i]] = R.iloc[i][list(wahl)].mean()
    return pd.Series(out)
rng = np.random.default_rng(3)
for pool_name, cols in [("MGC", [c for c in R.columns if c[0] == "MGC"]), ("MNQ", [c for c in R.columns if c[0] == "MNQ"]),
                        ("ES", [c for c in R.columns if c[0] == "ES"]), ("MCL", [c for c in R.columns if c[0] == "MCL"]),
                        ("alle Maerkte", list(R.columns))]:
    print(f"  Pool {pool_name} ({len(cols)} Varianten)")
    for L, K in itertools.product((1, 3, 6, 12), (1, 5)):
        s = rotation(cols, L, K); z = [rotation(cols, L, K, rng).loc[s.index].sum() for _ in range(20)]
        so = s[s.index >= pd.Period("2024-01", "M")]
        print(f"    letzte {L:2d} Mon., Top {K}: gesamt {kz(s)}  || nur 2024-26: {so.mean():+.2f} R/Mon"
              f" || Zufallswahl Summe Median {np.median(z):+.1f} R")
