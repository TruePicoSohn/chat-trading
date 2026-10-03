# Runde 313 (Nacht-Zyklus 10): META-STRATEGIEN ueber ALLE ~600 MNQ-Setups der Nacht (r304-r310): Strategie-Rotation und Ensembles.
# Je Setup Tages-Ergebnis (Einstieg wie definiert, flat 16:00, 1 MNQ, Kosten). Dann taeglich auswaehlen NUR mit Daten bis gestern:
#  A Rotation: Top-k (1/3/5/10/20) nach Summe / PF / Trefferquote der letzten L Tage (20/60/120/250)        -> 80 Varianten
#  B Anti-Rotation: die k SCHLECHTESTEN der letzten L Tage                                                  -> 16 Varianten (k 3/10 x L x Summe/PF)
#  C Ensemble: alle Setups mit positiver Summe der letzten L Tage                                           -> 4 Varianten
# Kontrolle: k zufaellige Setups je Tag (300 Ziehungen) -> Anteil der Zufallsportfolios, die besser sind (p).
import sys, importlib; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
import warnings; warnings.filterwarnings("ignore")
t0 = time.time()
X = matrizen("MNQ"); S = len(X["C"]); e = X["end"]
alle = {}
src304 = open("nacht/r304.py").read().split("FILTER = {}")[0]; ns = {}; exec(src304, ns); alle.update({("r304", k): v for k, v in ns["setups"](X).items()})
for r in ("r305", "r306", "r307", "r308", "r309", "r310"):
    mod = importlib.import_module(r); alle.update({(r, k): v for k, v in mod.setups(X).items()})
print(len(alle), "Setups", f"{time.time() - t0:.0f}s", flush=True)
namen = list(alle); P = np.full((S, len(namen)), np.nan)
for q, k in enumerate(namen):
    en, dr = alle[k]; en = np.asarray(en, np.int64); dr = np.where(en >= 0, np.nan_to_num(np.asarray(dr, float)), 0).astype(np.int64); en = np.where(en >= e - 1, -1, en)
    P[:, q] = sim(X["PH"], X["PL"], X["P"], en, dr, e, 0, np.zeros(S), np.zeros(S), X["kost"]) * 2.0      # $ je Tag, NaN = kein Trade
G = np.nan_to_num(P); aktiv = ~np.isnan(P)
print("Tagesmatrix fertig", G.shape, f"{time.time() - t0:.0f}s", flush=True)
per = X["per"]; jahr = X["jahr"]
def kennz(tag_pnl, n_trades):
    out = {}
    for k_, lab in enumerate("LPT"):
        v = tag_pnl[per == k_]; out["PF_" + lab] = round(pf(v[v != 0]), 3)
    out["Summe"] = round(tag_pnl.sum()); out["Trades"] = int(n_trades); out["Sharpe"] = round(tag_pnl.mean() / (tag_pnl.std() + 1e-9) * np.sqrt(252), 2)
    eq = np.cumsum(tag_pnl); out["maxDD"] = round((eq - np.maximum.accumulate(eq)).min()); return out
def roll(M_, L):     # Summe der letzten L Tage BIS GESTERN
    c = np.cumsum(M_, 0); r = c.copy(); r[L:] = c[L:] - c[:-L]; return np.vstack([np.zeros((1, M_.shape[1])), r[:-1]])
rows = []; rng = np.random.default_rng(313)
for L in (20, 60, 120, 250):
    sm = roll(G, L); gew = roll(np.where(G > 0, G, 0), L); verl = roll(np.where(G < 0, -G, 0), L); n_ = roll(aktiv.astype(float), L); tre = roll((G > 0).astype(float), L) / np.maximum(n_, 1)
    pfm = gew / np.maximum(verl, 1.0); genug = n_ >= max(5, L // 20)
    krit = {"Summe": np.where(genug, sm, -np.inf), "PF": np.where(genug, pfm, -np.inf), "Trefferquote": np.where(genug, tre, -np.inf)}
    for kn, K in krit.items():
        ordn = np.argsort(-K, 1)
        for k in (1, 3, 5, 10, 20):
            wahl = ordn[:, :k]; tp = np.take_along_axis(G, wahl, 1).sum(1); nt = np.take_along_axis(aktiv, wahl, 1).sum()
            tp[:L] = 0; rows.append(dict(Art="A Rotation (beste)", L=L, Kriterium=kn, k=k, **kennz(tp, nt)))
            if kn != "Trefferquote" and k in (3, 10):
                wahl = np.argsort(np.where(genug, K, np.inf), 1)[:, :k]; tp = np.take_along_axis(G, wahl, 1).sum(1); tp[:L] = 0
                rows.append(dict(Art="B Anti-Rotation (schlechteste)", L=L, Kriterium=kn, k=k, **kennz(tp, np.take_along_axis(aktiv, wahl, 1).sum())))
    pos = (sm > 0) & genug; tp = (G * pos).sum(1); tp[:L] = 0
    rows.append(dict(Art="C Ensemble (alle mit positiver Summe)", L=L, Kriterium="Summe>0", k=-1, **kennz(tp, (aktiv & pos).sum())))
R = pd.DataFrame(rows)
# Zufallskontrolle je k: k zufaellige Setups je Tag
Z = {}
for k in (1, 3, 5, 10, 20):
    zs = []
    for _ in range(300):
        wahl = rng.integers(0, G.shape[1], size=(S, k)); tp = np.take_along_axis(G, wahl, 1).sum(1); tp[:60] = 0; zs.append(kennz(tp, 0))
    Z[k] = pd.DataFrame(zs)
def p_wert(r):
    k = r.k if r.k in Z else 20; z = Z[k]; return round(np.mean((z.PF_P >= r.PF_P) & (z.PF_T >= r.PF_T)), 3)
R["p_Zufall(P&T)"] = R.apply(p_wert, axis=1); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
R.to_csv("nacht/r313_meta.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print("\nZufallsportfolios (k Setups/Tag): Median PF Lernen/Pruefen/Test und Anteil bestanden")
for k, z in Z.items(): print(f"  k={k:2d}: {z.PF_L.median():.2f}/{z.PF_P.median():.2f}/{z.PF_T.median():.2f}  bestanden {((z.PF_L > 1) & (z.PF_P > 1) & (z.PF_T > 1)).mean():.0%}")
print("\nBestanden-Anteil je Art:", R.groupby("Art").besteht.mean().round(2).to_dict())
print(R.sort_values(["Art", "Sharpe"], ascending=[True, False]).groupby("Art").head(8).to_string(index=False))
