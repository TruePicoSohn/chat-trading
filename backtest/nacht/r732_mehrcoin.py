# r732 (Vorab nacht/r732_vorab.json, Commit df0e35d): (A) Kapitulations-Kauf ueber ~40 Coins (1h), (B) BTC-Schock -> Altcoins in der naechsten Stunde.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
K = pd.read_parquet("/home/user/btc/binance/spot_1h/spot_1h.parquet")
C = K.pivot(index="datum", columns="sym", values="c").sort_index(); QV = K.pivot(index="datum", columns="sym", values="quote_vol").reindex(C.index)
alle = pd.date_range(C.index.min(), C.index.max(), freq="h"); C = C.reindex(alle); QV = QV.reindex(alle)
LR = np.log(C).diff()                                                                 # NaN, wenn Vorstunde fehlt (keine Ueberbrueckung)
SIG = LR.rolling(720, min_periods=500).std().shift(1); Z = LR / SIG
# Universum: je Tag (00:00 UTC) Top 20 nach Umsatz der letzten 30 Tage, >= 60 Tage Verlauf; gilt fuer alle Stunden des Tages
hist = C.notna().cumsum(); vol30 = QV.rolling(720, min_periods=24).sum()
tage = alle[alle.hour == 0]; UNI = pd.DataFrame(False, index=alle, columns=C.columns)
for d in tage:
    ok = (hist.loc[d] >= 1440) & C.loc[d].notna(); v = vol30.loc[d][ok].dropna().sort_values(ascending=False).index[:20]
    UNI.loc[d:d + pd.Timedelta(hours=23), v] = True
print(f"Stunden {len(alle):,} ({alle[0]} .. {alle[-1]}), Coins {C.shape[1]}")
def fwd(H): return C.shift(-H) / C - 1                                                 # Rendite Schluss h -> Schluss h+H (= Einstieg naechste Stunde)
FW = {H: fwd(H) for H in (1, 4)}
ENTW = alle < pd.Timestamp("2023-01-01"); START = alle >= pd.Timestamp("2020-01-01")
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12)
rng = np.random.default_rng(732)
def bericht(nm, ret, zeit, kontr_pool, kontr_dir=None, kosten=0.001):
    out = []; ok_all = True
    for per, m in (("Entw", zeit < pd.Timestamp("2023-01-01")), ("Test", zeit >= pd.Timestamp("2023-01-01"))):
        v = ret[m] - kosten; pool = kontr_pool[per]
        if len(v) == 0: out.append(f"{per}: 0"); ok_all = False; continue
        k95 = np.quantile([(pool[rng.integers(0, len(pool), len(v))] * (rng.choice([-1, 1], len(v)) if kontr_dir else 1)).mean() - kosten for _ in range(200)], 0.95)
        ok = len(v) >= 100 and pf(v) >= 1.15 and v.mean() > k95; ok_all &= ok
        out.append(f"{per}: N {len(v)}, PF {pf(v):.2f}, je Trade {1e4*v.mean():+.1f} Bp (Kontrolle 95 % {1e4*k95:+.1f}), Stress 20 Bp PF {pf(ret[m] - 0.002):.2f}")
    print(f"  {nm:34s} " + " | ".join(out) + f"  -> {'ROBUST' if ok_all else 'nein'}", flush=True); return ok_all
# ---------------- A: Kapitulations-Kauf ueber viele Coins
print("A) Kapitulations-Kauf ueber das Universum (10 Bp):")
zv = Z.values; uv = UNI.values; robA = []
for thr in (-3.0, -4.0, -5.0):
    for H in (1, 4):
        fw = FW[H].values; rets, zeiten = [], []
        for j in range(C.shape[1]):
            frei = -1
            for i in np.flatnonzero((zv[:, j] <= thr) & uv[:, j] & START):
                if i <= frei or i + H >= len(alle) or not np.isfinite(fw[i, j]): continue
                rets.append(fw[i, j]); zeiten.append(alle[i]); frei = i + H
        rets = np.array(rets); zeiten = pd.DatetimeIndex(zeiten)
        pool = {}
        for per, m in (("Entw", ENTW & START), ("Test", ~ENTW)):
            x = fw[m][uv[m]]; pool[per] = x[np.isfinite(x)]
        robA.append(bericht(f"z <= {thr}, halten {H} Std", rets, zeiten, pool))
print(f"  Familie A: robust {sum(robA)}/{len(robA)} -> {'BESTEHT' if sum(robA) >= len(robA) / 2 else 'besteht NICHT'}")
# ---------------- B: BTC-Schock -> Alts
print("\nB) BTC-Schock -> Altcoins naechste Stunde(n) (10 Bp):")
zb = Z["BTC"].values; alts = [c for c in C.columns if c != "BTC"]; robB = []
for H in (1, 4):
    fwa = FW[H][alts].values; ua = UNI[alts].values; za = Z[alts].values
    korb_alle = np.nanmean(np.where(ua, fwa, np.nan), axis=1)
    for thr in (2.0, 3.0, 4.0):
        for korb in ("alle", "Nachzuegler"):
            rets, zeiten = [], []; frei = -1
            for i in np.flatnonzero((np.abs(zb) >= thr) & START):
                if i <= frei or i + H >= len(alle): continue
                d = np.sign(zb[i]); sel = ua[i] & np.isfinite(fwa[i])
                if korb == "Nachzuegler": sel &= np.isfinite(za[i]) & (za[i] * d < abs(zb[i]))
                if sel.sum() < 3: continue
                rets.append(d * fwa[i][sel].mean()); zeiten.append(alle[i]); frei = i + H
            rets = np.array(rets); zeiten = pd.DatetimeIndex(zeiten)
            pool = {per: korb_alle[m & np.isfinite(korb_alle)] for per, m in (("Entw", ENTW & START), ("Test", ~ENTW))}
            robB.append(bericht(f"|z BTC| >= {thr}, {korb}, halten {H} Std", rets, zeiten, pool, kontr_dir=True))
print(f"  Familie B: robust {sum(robB)}/{len(robB)} -> {'BESTEHT' if sum(robB) >= len(robB) / 2 else 'besteht NICHT'}")
