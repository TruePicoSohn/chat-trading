# r735 (Vorab nacht/r735_vorab.json, Commit adec301): Funding-Querschnitt ueber ~40 Perps, woechentlich, Kursrendite + Funding.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r731_krypto_querschnitt.py").read(); g = {"__name__": "modul"}
exec(src[:src.index("ENTW = montage <")].replace('print(f"Bruch', 'pass  # print(f"Bruch'), g)
W, montage, quintil, P_ff = g["W"], g["montage"], g["quintil"], g["P_ff"]
FR = pd.read_parquet("/home/user/btc/binance/funding/funding.parquet"); FR["tag"] = FR.zeit.dt.floor("D")
FD = FR.groupby(["tag", "sym"]).last_funding_rate.sum().unstack()                     # Summe Funding je Kalendertag
FD = FD.reindex(pd.date_range(FD.index.min(), P_ff.index.max()))
def fmean(t, L, kand): return FD.loc[t - pd.Timedelta(days=L - 1):t, [c for c in kand if c in FD.columns]].mean()
def fsum_woche(t, kand): return FD.loc[t + pd.Timedelta(days=1):t + pd.Timedelta(days=7)].reindex(columns=kand).sum(min_count=1)
def gewichte(art, L, ls, t, sig_override=None):
    kand = [c for c in W[t][0] if c in FD.columns]
    if art == "FC3": sig = fmean(t, 7, kand) - fmean(t, 30, kand)
    else: sig = fmean(t, L, kand)
    if sig_override is not None: sig = sig_override(sig)
    sig = sig.dropna()
    if len(sig) < 5: return pd.Series(dtype=float)
    w = quintil(-sig, list(sig.index), ls, not ls)                                       # niedriges Funding = oben (long)
    if not ls:                                                                            # nur Short-Seite: oberstes Funding-Fuenftel short gegen Universum
        k = max(1, len(sig) // 5); hoch = sig.sort_values().index[-k:]; w = pd.Series(1.0 / len(sig), index=sig.index); w[hoch] -= 1.0 / k
    return w
def lauf(art, L, ls, zufall=None):
    netto = []; alt = pd.Series(dtype=float)
    for t in montage:
        w = gewichte(art, L, ls, t, zufall)
        if len(w) == 0: netto.append(0.0); alt = w; continue
        kand, r = W[t]; fs = fsum_woche(t, list(w.index)).fillna(0)
        brutto = float((w * r.reindex(w.index).fillna(0)).sum() - (w * fs).sum())
        idx = w.index.union(alt.index); um = (w.reindex(idx, fill_value=0) - alt.reindex(idx, fill_value=0)).abs().sum()
        netto.append(brutto - 0.001 * um); alt = w
    return pd.Series(netto, index=montage)
ENTW = montage < pd.Timestamp("2023-01-01"); START = montage >= pd.Timestamp("2020-01-06")
sh = lambda x: x.mean() / x.std() * np.sqrt(52) if x.std() > 0 else np.nan
rng = np.random.default_rng(735)
def zufall_q(ls, n=200):
    E, T = [], []
    for _ in range(n):
        x = lauf("FC1", 7, ls, zufall=lambda s: pd.Series(rng.permutation(len(s)).astype(float), index=s.index)); x = x[START]
        E.append(sh(x[ENTW[START]])); T.append(sh(x[~ENTW[START]]))
    return np.nanquantile(E, .95), np.nanquantile(T, .95)
Z = {True: zufall_q(True), False: zufall_q(False)}
print(f"Zufall 95 %: LS Entw {Z[True][0]:.2f} / Test {Z[True][1]:.2f} | Short-Seite Entw {Z[False][0]:.2f} / Test {Z[False][1]:.2f}", flush=True)
rows = []
for art, L in (("FC1", 1), ("FC1", 7), ("FC1", 30), ("FC3", 0)):
    for ls in (True, False):
        x = lauf(art, L, ls)[START]; e, t = sh(x[ENTW[START]]), sh(x[~ENTW[START]]); z = Z[ls]
        rows.append(dict(Variante=f"{art} L {L}" if art == "FC1" else "FC3 Aenderung 7/30", Art="LS" if ls else "Short-Seite", Sharpe_Entw=e, Sharpe_Test=t,
                         Rendite_Jahr_Entw=52 * x[ENTW[START]].mean(), Rendite_Jahr_Test=52 * x[~ENTW[START]].mean(), robust=e >= 0.5 and t >= 0.5 and e > z[0] and t > z[1]))
R = pd.DataFrame(rows); pd.set_option("display.width", 200); print(R.round(2).to_string(index=False))
print(f"Familie: robust {int(R.robust.sum())}/{len(R)} -> {'BESTEHT' if R.robust.sum() >= len(R) / 2 else 'besteht NICHT'}")
R.to_csv("nacht/r735_ergebnis.csv", index=False)
