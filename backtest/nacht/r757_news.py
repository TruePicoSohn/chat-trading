# r757 (Vorab nacht/r756_vorab.json): News der Nasdaq-Schwergewichte vor 09:30 als Filter fuer das Index-System.
# Teil 1: News-Menge, Index-Tagesergebnisse 2021-2023 Lernen / 2024-11/2026 Pruefen. Teil 2: Stimmung (falls vorhanden) gegen Trade-Richtung (MT5-Bericht, 2025 / 2026).
import sys, io, contextlib, glob, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
T0 = pd.Timestamp("2000-01-01")
N = pd.concat([pd.read_parquet(f) for f in glob.glob("/home/user/btc/massive/news/*_news.parquet")])
N["ny"] = N.zeit.dt.tz_convert("America/New_York").dt.tz_localize(None)
print(f"News: {N.id.nunique()} verschiedene Artikel ({len(N)} Zeilen) {N.ny.min().date()}..{N.ny.max().date()}; mit Stimmung: {N.stimmung.notna().mean():.0%} "
      f"(ab {N[N.stimmung.notna()].ny.min().date() if N.stimmung.notna().any() else '-'})")
U = N.drop_duplicates("id").sort_values("ny")
g = {"__name__": "modul"}; s = open("nacht/r748b_ftmo_krypto_klein.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index('VAR = {"A ')], g)
KAL, tage = g["KAL"], g["tage"]; nas = tage(1250, None)
dat = T0 + pd.to_timedelta(KAL, unit="D")
D = pd.DataFrame(dict(tag=dat, R=[sum(u for u, _ in d) / 1250 for d in nas], handel=[len(d) > 0 for d in nas]))
D = D[D.tag >= "2021-01-01"].reset_index(drop=True)
zeit = U.ny.values; anz = []
for i, t in enumerate(D.tag):
    von = (D.tag[i - 1] if i > 0 else t - pd.Timedelta(days=1)) + pd.Timedelta(hours=16); bis = t + pd.Timedelta(hours=9, minutes=30)
    anz.append(int(np.searchsorted(zeit, np.datetime64(bis)) - np.searchsorted(zeit, np.datetime64(von))))
D["news"] = anz; D["ratio"] = D.news / D.news.rolling(60, min_periods=20).median().shift(1)
H = D[D.handel & D.ratio.notna()]; L = H[H.tag < "2024-01-01"]; P = H[H.tag >= "2024-01-01"]
def pf(x): return x[x > 0].sum() / -x[x < 0].sum()
print(f"Handelstage mit News-Wert: Lernen {len(L)} ({L.R.sum():+.1f} R, PF {pf(L.R):.2f}), Pruefen {len(P)} ({P.R.sum():+.1f} R, PF {pf(P.R):.2f}); News je Tag Median {H.news.median():.0f}")
for nm, X in (("Lernen", L), ("Pruefen", P)):
    q = pd.qcut(X.ratio, 5, labels=False, duplicates="drop")
    print(f"  {nm} je Fuenftel (ruhig -> viel News): " + " | ".join(f"{X.R[q == k].mean():+.3f} R (n {int((q == k).sum())})" for k in range(5)))
hoch, tief = L.ratio.quantile(0.8), L.ratio.quantile(0.2)
opt = {"(a) viel-News-Tage weg": L[L.ratio <= hoch].R.sum(), "(b) ruhige Tage weg": L[L.ratio >= tief].R.sum(), "(c) nichts": L.R.sum()}
wahl = max(opt, key=opt.get); print("  Lernen:", {k: round(v, 1) for k, v in opt.items()}, "-> Wahl", wahl)
if wahl.startswith("(c)"): print("-> KEIN News-Filter")
else:
    maske = (P.ratio <= hoch) if wahl.startswith("(a)") else (P.ratio >= tief); k = P[maske]
    rng = np.random.default_rng(757); sim = np.array([P.R.values[rng.permutation(maske.values)].sum() for _ in range(2000)]); p = np.mean(sim >= k.R.sum())
    echt = k.R.sum() > P.R.sum() and pf(k.R) > pf(P.R) and p < 0.05
    print(f"-> {wahl}: Pruefen {P.R.sum():+.1f} -> {k.R.sum():+.1f} R, PF {pf(P.R):.2f} -> {pf(k.R):.2f}, behalten {len(k)/len(P):.0%}, Zufalls-p {p:.2f} => {'ECHT' if echt else 'nicht echt'}")
# Teil 2: Stimmung gegen Trade-Richtung (MT5-Trades 2025-2026)
S = N[N.stimmung.notna()].drop_duplicates(["id", "stimmung"])
if len(S) > 500:
    g2 = {"__name__": "modul"}; s2 = open("nacht/r753_drei_berichte_ftmo.py").read()
    with contextlib.redirect_stdout(io.StringIO()): exec(s2[:s2.index("# Gold: R je Teil")], g2)
    I = g2["I"].copy(); I["ny"] = I.ein - pd.Timedelta(hours=7); I["tag"] = I.ny.dt.normalize()
    sz = S.ny.values; sv = np.where(S.stimmung == "positive", 1, np.where(S.stimmung == "negative", -1, 0)); cs = np.concatenate([[0], np.cumsum(sv)])
    def netto(tag):
        von = tag - pd.Timedelta(days=3 if tag.weekday() == 0 else 1) + pd.Timedelta(hours=16); bis = tag + pd.Timedelta(hours=9, minutes=30)
        a, b = np.searchsorted(sz, np.datetime64(von)), np.searchsorted(sz, np.datetime64(bis)); return cs[b] - cs[a]
    I["netto"] = [netto(t) for t in I.tag]; I["gegen"] = (I.netto.abs() >= 2) & (np.sign(I.netto) != I.dir)
    for nm, X in (("Lernen 2025", I[I.ny < "2026-01-01"]), ("Pruefen 2026", I[I.ny >= "2026-01-01"])):
        g_, m_ = X[X.gegen].R, X[~X.gegen].R
        print(f"  Stimmung {nm}: gegen die Stimmung {len(g_)} Trades {g_.mean():+.3f} R | sonst {len(m_)} Trades {m_.mean():+.3f} R | ohne die Gegen-Trades {X.R.sum():+.1f} -> {m_.sum():+.1f} R")
    L2, P2 = I[I.ny < "2026-01-01"], I[I.ny >= "2026-01-01"]
    if L2[L2.gegen].R.sum() < 0:
        k = P2[~P2.gegen]; rng = np.random.default_rng(7572); sim = np.array([P2.R.values[~rng.permutation(P2.gegen.values)].sum() for _ in range(2000)]); p = np.mean(sim >= k.R.sum())
        echt = k.R.sum() > P2.R.sum() and pf(k.R) > pf(P2.R) and p < 0.05
        print(f"-> Stimmungs-Filter (im Lernen negativ): Pruefen {P2.R.sum():+.1f} -> {k.R.sum():+.1f} R, PF {pf(P2.R):.2f} -> {pf(k.R):.2f}, Zufalls-p {p:.2f} => {'ECHT' if echt else 'nicht echt'}")
    else: print("-> Stimmungs-Filter: Gegen-Trades im Lernen nicht negativ -> kein Filter")
else: print("Zu wenige Stimmungswerte fuer Teil 2.")
D.to_csv("nacht/r757_news_tage.csv", index=False)
