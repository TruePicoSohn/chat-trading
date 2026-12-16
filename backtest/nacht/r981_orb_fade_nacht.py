# r981: FADE des 5-Min-ORB (Stop 1,0 ATR, Ziel 0,1 ATR), Vorab nacht/r981_vorab.json. Basis r980:
# r980: 5-Min-ORB (10R) an Globex-, Tokio- und Hongkong-Eroeffnung, NY 09:30 als Kontrolle. Vorab nacht/r980_vorab.json (Commit ebe9c93).
# Aufruf: cd backtest && python3 nacht/r980_orb_sitzungen.py
import collections, numpy as np, pandas as pd
from scipy.stats import ttest_1samp
src = open("nacht/r978_bigtrade_orb.py").read(); exec(src[src.index("def kerzen("):src.index("def handel(")])   # kerzen(), lauf()
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
NS = 10**9; N = 390
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
SITZ = {"NY (Kontrolle)": ("America/New_York", 9, 30, {0, 1, 2, 3, 4}), "Globex": ("America/New_York", 18, 0, {6, 0, 1, 2, 3}),
        "Tokio": ("Asia/Tokyo", 9, 0, {0, 1, 2, 3, 4}), "Hongkong": ("Asia/Hong_Kong", 9, 30, {0, 1, 2, 3, 4})}
ERG = {}
for zeit, datei, j0, j1, skal in (("NQ 2010-18", "daten/nq_1m_db.parquet", 2010, 2018, True), ("MNQ 2019-26", "daten/mnq_1m_db.parquet", 2019, 2026, False)):
    K = pd.read_parquet(datei, columns=["t", "o_adj", "h_adj", "l_adj", "c_adj", "c"]).sort_values("t")
    T = K.t.to_numpy().astype(np.int64) * NS; Oa, Ha, La, Ca = (K[x].to_numpy() for x in ("o_adj", "h_adj", "l_adj", "c_adj"))
    jahr = pd.to_datetime(K.t, unit="s").dt.year.to_numpy(); kurs = pd.Series(K.c.to_numpy()).groupby(jahr).median()
    tage = pd.date_range(f"{j0}-01-01", f"{j1}-12-31", freq="D")
    for s, (tz, hh, mm, wt) in SITZ.items():
        sp = collections.deque(maxlen=14); ers = collections.deque(maxlen=20); Z = []
        for tag in tage:
            if tag.dayofweek not in wt: continue
            a = (tag + pd.Timedelta(hours=hh, minutes=mm)).tz_localize(tz).tz_convert("UTC").value
            i0, i1 = np.searchsorted(T, a), np.searchsorted(T, a + N * 60 * NS)
            if i1 - i0 < 50: continue
            k = (T[i0:i1] - a) // (60 * NS)
            O = np.full(N, np.nan); H = O.copy(); L = O.copy(); C = O.copy()
            O[k], H[k], L[k], C[k] = Oa[i0:i1], Ha[i0:i1], La[i0:i1], Ca[i0:i1]
            nb = int((~np.isnan(O)).sum()); w = np.flatnonzero(~np.isnan(O[:5]))
            er = np.nan
            if len(w) >= 4 and w[0] == 0:
                body = C[w[-1]] - O[0]; weg = abs(C[w[0]] - O[0]) + np.abs(np.diff(C[w])).sum()
                if weg > 0: er = abs(body) / weg
                if len(sp) == 14:
                    A = float(np.mean(sp)); e5 = np.flatnonzero(~np.isnan(O[5:8]))
                    rel = er / np.mean(ers) if len(ers) >= 15 and np.isfinite(er) and np.mean(ers) > 0 else np.nan
                    if abs(body) > 0.05 * A and len(e5):
                        d = -1 if body > 0 else 1; k0 = 5 + int(e5[0]); e = O[k0]; R = 1.0 * A       # Gegenrichtung
                        x = lauf(O, H, L, C, k0, d, e, e - d * R, e + d * 0.1 * R, 385)
                        f = kurs[int(pd.Timestamp(a, unit="ns").year)] / 20000.0 if skal else 1.0
                        Z.append(dict(tag=tag, r=(d * (x - e) - 1.75 * f) / R, r2=(d * (x - e) - 3.5 * f) / R, er=rel))
            if np.isfinite(er): ers.append(er)
            if nb >= 250: sp.append(np.nanmax(H) - np.nanmin(L))
        Z = pd.DataFrame(Z); ERG[(zeit, s)] = Z
        for nm, X in (("alle", Z), ("ER", Z[Z.er > 1] if len(Z) else Z)):
            if len(X) == 0: q(f"  {zeit} {s:15s} {nm}: keine Trades"); continue
            q(f"  {zeit} {s:15s} {nm:4s}: n {len(X):4d} | PF {pf(X.r.values):.2f} ({X.r.mean():+.3f} R) | doppelte Kosten PF {pf(X.r2.values):.2f} ({X.r2.mean():+.3f} R)")
H = []
for s in SITZ:
    if s.startswith("NY"): continue
    for nm in ("alle", "ER"):
        teile = [ERG[(z, s)] if nm == "alle" else ERG[(z, s)][ERG[(z, s)].er > 1] for z in ("NQ 2010-18", "MNQ 2019-26")]
        if any(len(x) == 0 for x in teile): H.append(dict(k=f"{s} {nm}", p=1.0, ok=False)); continue
        alle = pd.concat(teile); p = ttest_1samp(alle.r, 0, alternative="greater").pvalue
        ok = all(pf(x.r.values) > 1.1 and len(x) >= 200 for x in teile) and p < 0.05
        H.append(dict(k=f"{s} {nm}", p=p, ok=ok, txt=" | ".join(f"PF {pf(x.r.values):.2f} n {len(x)}" for x in teile)))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["best"] = H.ok & H.bh
q(f"\n{m} Hypothesen | BESTANDEN: {int(H.best.sum())}")
for r in H.itertuples(): q(f"  {r.k:16s} {getattr(r, 'txt', '')} | p {r.p:.4f} | {'Kriterien ok' if r.ok else '-'} {'BH' if r.bh else '-'} -> {'BESTANDEN' if r.best else 'nicht'}")
open("nacht/r981_log.txt", "w").write("\n".join(LOG) + "\n")
