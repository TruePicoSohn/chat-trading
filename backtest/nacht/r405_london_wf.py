# Runde 405: Walk-Forward fuer r404 London (CHoCH-Trend + Limit-Ruecksetzer), weil In-Sample-Zufallstest bestanden (p 0,0099) aber Test-PF der besten Variante 0,93.
#   Rollierend: Training = 3 Vormonate (beste der 96 Varianten nach PF, mind. 1 Trade/Tag), Handel nur im ungesehenen Folgemonat. London 0:00-9:30 NY (Einstiegszeit).
#   WF-Zufallstest N=100 (Tage der Handelsmonate per 1-Min-Bloecke umgeordnet, Auswahl laeuft komplett neu). Bestanden: p < 0,05 und WF-PF > 1.
import sys; _s = open("nacht/r404.py").read(); exec(_s[:_s.rindex('\nif __name__')])
SN = "London 0-9:30"
def beste(G, idx):
    best = (0.0, -1)
    for c in range(len(GRID)):
        v = np.concatenate([teil(G[d][c], SN) for d in idx])
        if len(v) >= len(idx): best = max(best, (pf(v), c))
    return best
def wf(G, MON):
    um = sorted(set(MON)); v = []; wahl = []
    for i in range(3, len(um)):
        tr = [d for d, m in enumerate(MON) if m in um[i - 3:i]]; c = beste(G, tr)[1]; wahl.append(c)
        if c >= 0: v += [x for d, m in enumerate(MON) if m == um[i] for x in teil(G[d][c], SN)]
    return pf(v), np.array(v), wahl
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi) if d in NACH else GG[d] for d, (tg, px, mi) in enumerate(DATA)]
    return wf(G, MON)[0]
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    MON = [d[0][:7] for d in DATA]; um = sorted(set(MON)); NACH = set(d for d, m in enumerate(MON) if m not in um[:3])
    GG = [grid_tag(px, mi) for tg, px, mi in DATA]
    p_wf, v, wahl = wf(GG, MON); T = len(NACH)
    print(f"Tage {len(DATA)} | Handelsmonate {um[3]}..{um[-1]} ({T} Tage)", flush=True)
    print(f"WALK-FORWARD London: PF {p_wf:.3f} | {len(v) / T:.1f} Trades/Tag | Winrate {(v > 0).mean():.0%} | {v.sum() / T:+.1f} $/Tag je MNQ | Summe {v.sum():+.0f} $", flush=True)
    for m, c in zip(um[3:], wahl): print(f"  {m}: {gname(GRID[c]) if c >= 0 else '-'}", flush=True)
    from metriken import kennzahlen
    dd = []; vv = []
    for i in range(3, len(um)):
        c = wahl[i - 3]
        for d, mm in enumerate(MON):
            if mm == um[i] and c >= 0: x = teil(GG[d][c], SN); vv += list(x); dd += [DATA[d][0]] * len(x)
    print(pd.DataFrame([kennzahlen(vv, dd, [DATA[d][0] for d in sorted(NACH)], "London WF CHoCH+Limit")]).to_string(index=False), flush=True)
    PP = perm_mit_speicher(job, 100, "nacht/r405_perm", 3)
    pv = (np.sum(PP >= p_wf) + 1) / 101
    print(f"\nWF-Zufallstest: p {pv:.3f} (Zufall Median {np.median(PP):.3f}, 95 % {np.quantile(PP, 0.95):.3f}) -> {'BESTANDEN' if pv < 0.05 and p_wf > 1 else 'nicht bestanden'}", flush=True)
