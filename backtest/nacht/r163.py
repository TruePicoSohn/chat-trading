# Runde 163: MNQ-Vormittag "Sweep-Momentum" aus r162 als handelbare Regel (echte Ticks 2026):
# Netto-Sweeps der letzten 15 Min (aggressive Orders durch >= 3 Preisstufen in 1 ms) >= Schwelle -> Long 30 Min, <= -Schwelle -> Short.
# Schwelle = 90./95./97,5 %-Wert aus Jan-Mai. Einstieg 09:45-11:29 naechste Minute, Ausstieg nach 30 Min, keine Ueberlappung. Kosten 2,48 $ + 1 Tick je Seite.
# Null: Signale eines Tages auf einen ZUFAELLIGEN anderen Tag gelegt (500 Laeufe) -> wie oft ist Zufall so gut?
import numpy as np, pandas as pd
M = pd.read_pickle("nacht/r162_M.pkl"); F = pd.read_pickle("nacht/r162_F.pkl"); M["sw15"] = F["Sweeps 15m"]
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
tage = sorted(M.tag.unique()); G = {t: g.reset_index(drop=True) for t, g in M.groupby("tag")}
def lauf(thr, H=30, zuord=None):
    out = []
    for t in tage:
        g = G[t]; s = G[zuord[t]]["sw15"].to_numpy() if zuord else g.sw15.to_numpy(); o = g.o.to_numpy(); c = g.c.to_numpy(); mi = g.mi.to_numpy(); last = -999
        for i in range(len(g) - H - 1):
            if mi[i] < 585 or mi[i] >= 690 or i - last < H or not np.isfinite(s[i]): continue
            d = 1 if s[i] >= thr else -1 if s[i] <= -thr else 0
            if d == 0: continue
            en = o[i + 1] + d * 0.25; ex = c[i + H] - d * 0.25
            if np.isfinite(en) and np.isfinite(ex): out.append((t, d * (ex - en) * 2.0 - 2.48)); last = i
    return pd.DataFrame(out, columns=["tag", "usd"])
lern = M[(M.tag < "2026-06-01") & (M.mi >= 585) & (M.mi < 690)].sw15.abs()
rng = np.random.default_rng(0)
for q in (0.90, 0.95, 0.975):
    thr = lern.quantile(q); T = lauf(thr); a = T[T.tag < "2026-06-01"].usd; b = T[T.tag >= "2026-06-01"].usd
    nul = []
    for _ in range(300):
        perm = dict(zip(tage, rng.permutation(tage))); Tn = lauf(thr, zuord=perm); nul.append(Tn[Tn.tag >= "2026-06-01"].usd.sum())
    nul = np.array(nul)
    print(f"Schwelle {q:.1%} (|Sweeps| >= {thr:.0f}): Jan-Mai {len(a)} Tr PF {pf(a):.2f} {a.sum():+,.0f} $ | Jun-Sep {len(b)} Tr PF {pf(b):.2f} {b.sum():+,.0f} $ | Zufall Jun-Sep: Median {np.median(nul):+,.0f} $, 95% {np.quantile(nul, 0.95):+,.0f} $ -> echt besser als {(nul < b.sum()).mean():.0%}")
