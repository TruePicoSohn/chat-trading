# r756 (Vorab nacht/r756_vorab.json): Marktbreite der Nasdaq-Schwergewichte als Filter fuer den Nasdaq-Bot (Trades aus dem MT5-Bericht des Nutzers).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; s = open("nacht/r753_drei_berichte_ftmo.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("# Gold: R je Teil")], g)
I = g["I"].copy(); I["ny"] = I.ein - pd.Timedelta(hours=7); I["tag"] = I.ny.dt.normalize(); I["art"] = np.where(I.kom.str.contains("Kern A"), "A", "B")
AK = ["NVDA", "MSFT", "AAPL", "AMZN", "META", "GOOGL", "AVGO", "TSLA", "COST", "NFLX", "AMD"]
def lade(tk):
    d = pd.read_parquet(f"/home/user/btc/massive/aktien/{tk}_1m.parquet", columns=["zeit", "o", "c"]); d["ny"] = d.zeit.dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["tag"] = d.ny.dt.normalize(); return d.set_index("ny")
DAT = {tk: lade(tk) for tk in AK + ["QQQ"]}
def bewegung(tk, tag, bis):
    d = DAT[tk]; x = d[(d.index >= tag + pd.Timedelta(hours=9, minutes=30)) & (d.index < bis)]
    if len(x) == 0 or x.index[0] > tag + pd.Timedelta(hours=9, minutes=31): return np.nan
    return x.c.iloc[-1] - x.o.iloc[0]
z = []
for r in I.itertuples():
    bis = r.ny.floor("min")
    bw = np.array([bewegung(tk, r.tag, bis) for tk in AK]); ok = np.isfinite(bw)
    zust = np.mean(np.sign(bw[ok]) == r.dir) if ok.sum() >= 6 else np.nan
    z.append(dict(zust=zust, n=int(ok.sum()), qqq=np.sign(bewegung("QQQ", r.tag, bis)) == r.dir))
I = pd.concat([I.reset_index(drop=True), pd.DataFrame(z)], axis=1)
print(f"{len(I)} Trades, Zustimmung vorhanden bei {I.zust.notna().sum()}; Mittel {I.zust.mean():.2f}; QQQ in Trade-Richtung {I.qqq.mean():.0%}")
def pf(x): return x[x > 0].sum() / -x[x < 0].sum()
L = I[(I.ny < "2026-01-01") & I.zust.notna()]; P = I[(I.ny >= "2026-01-01") & I.zust.notna()]
print(f"Lernen 2025: {len(L)} Trades, {L.R.sum():+.1f} R, PF {pf(L.R):.2f} | Pruefen 2026: {len(P)} Trades, {P.R.sum():+.1f} R, PF {pf(P.R):.2f}")
for nm, X in (("Lernen 2025", L), ("Pruefen 2026", P)):
    for lo, hi in ((0, .3), (.3, .5), (.5, .7), (.7, 1.01)):
        x = X[(X.zust >= lo) & (X.zust < hi)].R
        print(f"  {nm} Zustimmung {lo:.1f}-{min(hi,1):.1f}: {len(x):3d} Trades, Schnitt {x.mean():+.3f} R, PF {pf(x) if len(x) and (x<0).any() else float('nan'):.2f}")
best = None
for S in (0.4, 0.5, 0.6):
    k = L[L.zust >= S]; zuw = k.R.sum() - L.R.sum(); anteil = len(k) / len(L)
    print(f"  Lernen S={S}: behalten {anteil:.0%}, R {L.R.sum():+.1f} -> {k.R.sum():+.1f} (PF {pf(L.R):.2f} -> {pf(k.R):.2f})")
    if anteil >= 0.7 and zuw > 0 and (best is None or zuw > best[1]): best = (S, zuw)
if best is None: print("-> Regel: im Lernen bringt kein S mehr Gewinn -> KEIN Filter"); S = None
else:
    S = best[0]; k = P[P.zust >= S]; rng = np.random.default_rng(756)
    sim = np.array([P.R.values[rng.permutation(P.zust.values) >= S].sum() for _ in range(2000)]); p = np.mean(sim >= k.R.sum())
    echt = k.R.sum() > P.R.sum() and pf(k.R) > pf(P.R) and p < 0.05
    print(f"-> Regel S={S}: Pruefen 2026 R {P.R.sum():+.1f} -> {k.R.sum():+.1f}, PF {pf(P.R):.2f} -> {pf(k.R):.2f}, behalten {len(k)/len(P):.0%}, Zufalls-p {p:.2f} => {'ECHT' if echt else 'nicht echt'}")
I.to_csv("nacht/r756_trades_zustimmung.csv", index=False)
