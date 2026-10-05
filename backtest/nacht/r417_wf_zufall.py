# Runde 417: Walk-Forward-Zufallstest fuer die r416-Familie (CHoCH auf 1-Min-Renko, Limit auf Steinpreis, Stop auf Schlusskurs).
#   Kleineres Raster (24 Varianten) um den Fund: Box 5/6/8 | L 5/7 | Einstieg Limit | Stop 2/3 auf 1-Min-Schluss | BE aus/5.
#   WF: beste der 3 Vormonate (mind. 60 Trades), Handel im Folgemonat. Zufall: Tage ab dem 4. Monat per 1-Min-Bloecke umgeordnet, Auswahl komplett neu. N=100, Zwischenspeicher.
import sys; _s = open("nacht/r416_ideenfabrik.py").read(); exec(_s[:_s.rindex('\nif __name__')])
GRID = [(b, L, 2, 1, sl, be) for b in (5.0, 6.0, 8.0) for L in (5, 7) for sl in (2.0, 3.0) for be in (0.0, 5.0)]
Z = pd.Timestamp("2026-01-02"); TP, TM, TD, TMON = [], [], [], []
def lauf_alle(pxs, mis):
    px = np.concatenate([p.astype(np.float64) * TK for p in pxs]); am = np.concatenate([m.astype(np.int64) + d * 1440 for m, d in zip(mis, TD)])
    res = []
    for g in GRID:
        r, t = fabrik(px, am, *g); res.append((r * 2 - 1.0, np.array([(Z + pd.Timedelta(minutes=int(x))).strftime("%Y-%m") for x in t])))
    return res
def wf(res):
    um = sorted(set(TMON)); v = []
    for i in range(3, len(um)):
        best = (0.0, -1)
        for c in range(len(GRID)):
            x = res[c][0][np.isin(res[c][1], um[i - 3:i])]
            if len(x) >= 60: best = max(best, (pf(x), c))
        if best[1] >= 0: v += list(res[best[1]][0][res[best[1]][1] == um[i]])
    return pf(v), np.array(v)
def job(seed):
    rng = np.random.default_rng(seed); um = sorted(set(TMON))
    pxs = [perm(p, m, rng) if mo not in um[:3] else p for p, m, mo in zip(TP, TM, TMON)]
    return wf(lauf_alle(pxs, TM))[0]
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg_ = os.path.basename(f)[:10]; r = lade_tag(tg_)
        if r is None: continue
        TP.append(r[0]); TM.append(r[1]); TD.append((pd.Timestamp(tg_) - Z).days); TMON.append(tg_[:7])
    p_wf, v = wf(lauf_alle(TP, TM)); nW = sum(1 for m in TMON if m not in sorted(set(TMON))[:3])
    print(f"WALK-FORWARD (24 Varianten): PF {p_wf:.3f} | {len(v) / nW:.1f} Trades/Tag | WR {(v > 0).mean():.0%} | {v.sum() / nW:+.1f} $/Tag je MNQ", flush=True)
    PP = perm_mit_speicher(job, 100, "nacht/r417_perm", 2)   # 2 statt 3 Prozesse (Speicher)
    pv = (np.sum(PP >= p_wf) + 1) / 101
    print(f"WF-Zufallstest: p {pv:.3f} (Zufall Median {np.median(PP):.3f}, 95 % {np.quantile(PP, 0.95):.3f}) -> {'BESTANDEN' if pv < 0.05 and p_wf > 1 else 'nicht bestanden'}", flush=True)
