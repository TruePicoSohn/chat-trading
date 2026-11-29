# r731 (Vorab nacht/r731_vorab.json, Commit 84b4d6e): Krypto-Querschnitt ueber ~40 Coins, woechentlich. 22 Varianten + Zufalls-Rangfolgen.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
K = pd.read_parquet("/home/user/btc/binance/spot_1d/spot_1d.parquet")
P = K.pivot(index="datum", columns="sym", values="c").sort_index(); V = K.pivot(index="datum", columns="sym", values="quote_vol").reindex(P.index)
# Brueche: Luecke > 3 Tage -> davor/danach getrennte Instrumente (z. B. LUNA alt/neu); Rendite ueber die Luecke = NaN
alle = pd.date_range(P.index.min(), P.index.max()); P = P.reindex(alle); V = V.reindex(alle)
for s in P.columns:
    x = P[s]; da = x.notna(); lauf = (~da).astype(int).groupby(da.cumsum()).cumsum()
    luecke_lang = (lauf > 3)
    if luecke_lang.any():
        nach = da & luecke_lang.shift(1, fill_value=False)
        for d in P.index[nach]: print(f"Bruch {s} am {d.date()} (Luecke > 3 Tage) - Rendite ueber die Luecke ausgeschlossen")
P_ff = P.ffill(limit=3)
LR = np.log(P_ff).diff()                                                              # Tages-Log-Renditen, ueber lange Luecken NaN
for s in P.columns:                                                                   # Neuanfang nach Bruch: erste Rendite NaN
    x = P[s]; d = x.notna() & x.shift(1).isna() & (x.shift(1).isna().rolling(4).sum() >= 4)
    LR.loc[d, s] = np.nan
TAGE_VERLAUF = P.notna().cumsum()
montage = pd.date_range("2020-01-05", P.index.max() - pd.Timedelta(days=7), freq="W-SUN")   # Entscheidung mit Sonntag-Schluss, Halten 7 Tage
def woche(t):
    """Universum + Kennzahlen am Entscheidungstag t, Rendite t -> t+7 (bei Delisting: letzter Kurs)."""
    ok = (TAGE_VERLAUF.loc[t] >= 60) & P.loc[t].notna()
    vol30 = V.loc[t - pd.Timedelta(days=29):t].mean(); kand = vol30[ok].dropna().sort_values(ascending=False).index[:20]
    seg = LR.loc[t + pd.Timedelta(days=1):t + pd.Timedelta(days=7), kand]; r = np.exp(seg.sum(min_count=1)) - 1
    return list(kand), r
W = {t: woche(t) for t in montage}
def ret_L(t, kand, L): return (P_ff.loc[t, kand] / P_ff.loc[t - pd.Timedelta(days=L), kand] - 1)
def vol_V(t, kand, n): return LR.loc[t - pd.Timedelta(days=n - 1):t, kand].std()
def bewerte(gewichte, gross):
    """gewichte: dict t -> pd.Series (Coin -> Gewicht). Rueckgabe Wochenrenditen netto (10 Bp je Seite Umschlag) und CFD-Stress."""
    netto = []; stress = []; alt = pd.Series(dtype=float)
    for t in montage:
        w = gewichte[t]; kand, r = W[t]; brutto = float((w * r.reindex(w.index).fillna(0)).sum())
        um = (w.reindex(w.index.union(alt.index), fill_value=0) - alt.reindex(w.index.union(alt.index), fill_value=0)).abs().sum()
        n = brutto - 0.001 * um; netto.append(n); stress.append(n - 0.0005 * 7 * gross); alt = w
    return pd.Series(netto, index=montage), pd.Series(stress, index=montage)
def quintil(sig, kand, ls, lo_minus_ew):
    s = sig.dropna(); k = max(1, len(s) // 5); oben = s.sort_values().index[-k:]; unten = s.sort_values().index[:k]
    w = pd.Series(0.0, index=kand); w[oben] = 1.0 / k
    if ls: w[unten] = -1.0 / k
    elif lo_minus_ew: w = w - 1.0 / len(kand)
    return w
def ts_trend(t, kand, L, ls):
    r = ret_L(t, kand, L); v = vol_V(t, kand, 28); inv = 1 / v.replace(0, np.nan)
    sgn = np.sign(r) if ls else (r > 0).astype(float)
    w = (sgn * inv).fillna(0); s = w.abs().sum(); return w / s if s > 0 else w
EW = {t: pd.Series(1.0 / len(W[t][0]), index=W[t][0]) for t in montage}
def var_gewichte(fam, par, ls):
    G = {}
    for t in montage:
        kand = W[t][0]
        if fam == "F1": G[t] = quintil(ret_L(t, kand, par), kand, ls, not ls)
        elif fam == "F2": G[t] = ts_trend(t, kand, par, ls)
        else: G[t] = quintil(-vol_V(t, kand, par), kand, ls, not ls)
    return G
ENTW = montage < pd.Timestamp("2023-01-01")
sh = lambda x: x.mean() / x.std() * np.sqrt(52) if x.std() > 0 else np.nan
rng = np.random.default_rng(731)
def zufall(struktur, n=200):
    """Sharpe-Verteilung zufaelliger Rangfolgen je Zeitraum (gleiche Struktur)."""
    E, T = [], []
    for _ in range(n):
        G = {}
        for t in montage:
            kand = W[t][0]; sig = pd.Series(rng.permutation(len(kand)), index=kand, dtype=float)
            if struktur in ("LS", "LO"): G[t] = quintil(sig, kand, struktur == "LS", struktur == "LO")
            else:
                ls = struktur == "TS_LS"; r = ret_L(t, kand, 28); npos = int((r > 0).sum()); perm = pd.Series(rng.permutation(len(kand)), index=kand)
                fake = pd.Series(np.where(perm < npos, 1.0, -1.0 if ls else 0.0), index=kand); v = vol_V(t, kand, 28); w = (fake / v.replace(0, np.nan)).fillna(0)
                G[t] = w / w.abs().sum() if w.abs().sum() > 0 else w
        x, _ = bewerte(G, 2 if struktur == "LS" else 1); E.append(sh(x[ENTW])); T.append(sh(x[~ENTW]))
    return np.nanquantile(E, .95), np.nanquantile(T, .95), np.nanmedian(E), np.nanmedian(T)
Z = {s: zufall(s) for s in ("LS", "LO", "TS_LO", "TS_LS")}
for s, z in Z.items(): print(f"Zufall {s}: 95 % Sharpe Entw. {z[0]:.2f} / Test {z[1]:.2f} (Median {z[2]:.2f} / {z[3]:.2f})")
zeilen = []
for fam, pars in (("F1", (7, 14, 28, 56)), ("F2", (7, 14, 28, 56)), ("F3", (14, 28, 56))):
    for par in pars:
        for ls in (True, False):
            G = var_gewichte(fam, par, ls); gross = 2 if (ls and fam != "F2") else 1
            x, xs = bewerte(G, gross); struktur = ("TS_LS" if ls else "TS_LO") if fam == "F2" else ("LS" if ls else "LO")
            se, st = sh(x[ENTW]), sh(x[~ENTW]); z = Z[struktur]; rob = se >= 0.5 and st >= 0.5 and se > z[0] and st > z[1]
            raw = None
            zeilen.append(dict(Familie=fam, Param=par, Art="LS" if ls else "LO", Sharpe_Entw=se, Sharpe_Test=st, Zufall95_Entw=z[0], Zufall95_Test=z[1],
                               Rendite_Jahr_Entw=52 * x[ENTW].mean(), Rendite_Jahr_Test=52 * x[~ENTW].mean(), Stress_Test=52 * xs[~ENTW].mean(), robust=rob))
R = pd.DataFrame(zeilen); pd.set_option("display.width", 220); print(R.round(2).to_string(index=False))
for fam in ("F1", "F2", "F3"):
    X = R[R.Familie == fam]; print(f"{fam}: robust {int(X.robust.sum())}/{len(X)} -> {'BESTEHT' if X.robust.sum() >= len(X) / 2 else 'besteht NICHT'}")
# Info: EW-Universum (Markt) und BTC
ew, _ = bewerte(EW, 1); print(f"Info Markt (gleichgewichtet, Top 20): Sharpe Entw {sh(ew[ENTW]):.2f} / Test {sh(ew[~ENTW]):.2f}, Rendite/Jahr {52*ew[ENTW].mean():.0%} / {52*ew[~ENTW].mean():.0%}")
R.to_csv("nacht/r731_ergebnis.csv", index=False)
