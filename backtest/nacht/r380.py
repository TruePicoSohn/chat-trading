# Runde 380: YouTube "The Simplest Renko Trading Strategy EVER!" (Renko Trader) auf MNQ-Ticks.
# Video: Gold, Renko 50 Pips, nur 1. NY-Stunde; Einstieg sobald Struktur bricht (Bruch des letzten Swing-Hochs/-Tiefs, Swing = "das Tief, das das Hoch geliefert hat"),
#   Ziel 3 Steine, Stop 3 Steine (1:1). Gezeigt: 20 Gewinne / 10 Verluste an EINEM Tag, ohne Kosten.
# Nachbau: Swings an Farbwechseln (k=1) bzw. erst nach k Gegensteinen bestaetigt (k=2/3, Robustheit); Einstieg bei Steinschluss jenseits des Swings (Markt, +1 Tick Schlupf);
#   Ziel/Stop je n Steine (Ziel Limit "1 Tick durch", Stop +1 Tick Schlupf); immer nur 1 Position; Zwangsausstieg 10:30. Lucid-Kosten 1 $ je Runde. 1 MNQ.
# Pruefung: Lernen 2/3 / Test 1/3; Video-Regel fest (3/3) je Steingroesse + In-Sample-Permutationstest (N=200, 1-Min-Bloecke) fuer feste Regel UND fuer das optimierte Raster.
import sys, itertools; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
@numba.njit
def bos(px, ts, box_t, kk, tp, sl, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); nb = len(I); out = np.empty(nb + 5); k = 0
    pos = 0; e = 0.0; ziel = 0.0; stp = 0.0; j = 0; sh = np.nan; slo = np.nan; hoch = -1e18; tief = 1e18; lauf = 0; prev = 0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; k += 1; pos = 0
            elif (pos == 1 and p >= ziel + TK) or (pos == -1 and p <= ziel - TK): out[k] = (ziel - e) * pos; k += 1; pos = 0
            elif ts[i] >= t_ende: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; lauf = lauf + 1 if d == prev else 1
            if d == 1: hoch = max(hoch, p)
            else: tief = min(tief, p)
            if d == -1 and lauf == kk and hoch > -1e17: sh = hoch; tief = p      # Swing-Hoch bestaetigt nach kk Gegensteinen
            if d == 1 and lauf == kk and tief < 1e17: slo = tief; hoch = p
            if pos == 0:
                if d == 1 and not np.isnan(sh) and p > sh:
                    pos = 1; e = p + TK; ziel = e + tp * box; stp = e - sl * box; sh = np.nan
                elif d == -1 and not np.isnan(slo) and p < slo:
                    pos = -1; e = p - TK; ziel = e - tp * box; stp = e + sl * box; slo = np.nan
            prev = d; j += 1
    return out[:k]
BOXES = (4, 6, 12, 24, 32); KS = (1, 2, 3); TPSL = ((3, 3), (2, 2), (3, 2), (2, 3), (4, 4))
GRID = list(itertools.product(BOXES, KS, TPSL))
DATA = []
def lade():
    for tg, px, ts, sz, sg, ts0, te, vor in tage("NY-Vormittag"):
        a = np.searchsorted(ts, ts0 + 16 * 60000); b = np.searchsorted(ts, ts0 + 76 * 60000)        # 9:30-10:30 (ts0 = 9:14)
        if b - a > 1000: DATA.append((tg, px[a:b].copy(), ts[a:b].copy(), ts0 + 76 * 60000 - 1))
def grid_tag(px, ts, te): return [(bos(px, ts, b, kk, tp, sl, te) - 0.5) * 2 for b, kk, (tp, sl) in GRID]
def perm(px, ts, rng):
    dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000; bl = np.split(dp, np.flatnonzero(np.diff(mi)) + 1); rng.shuffle(bl)
    return np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, ts, rng), ts, te) for tg, px, ts, te in DATA[:NL]]
    pfs = [pf(np.concatenate([g[c] for g in G])) for c in range(len(GRID))]
    return pfs
if __name__ == "__main__":
    import multiprocessing as mp
    from metriken import kennzahlen
    lade(); NL = int(len(DATA) * 2 / 3); print("Tage", len(DATA), "Lernen bis", DATA[NL - 1][0], flush=True)
    G = [grid_tag(px, ts, te) for tg, px, ts, te in DATA]
    with mp.Pool(4) as pool: P = np.array(pool.map(job, range(200)))
    rows = []; best_L = max(range(len(GRID)), key=lambda c: pf(np.concatenate([g[c] for g in G[:NL]])))
    for c, (b, kk, (tp, sl)) in enumerate(GRID):
        vL = np.concatenate([g[c] for g in G[:NL]]); vT = np.concatenate([g[c] for g in G[NL:]]); real = pf(vL)
        rows.append(dict(Renko=b, Swing_k=kk, Ziel_Stop=f"{tp}/{sl}", Video_Regel="JA" if (kk == 1 and (tp, sl) == (3, 3)) else "", TpT_L=round(len(vL) / NL, 1), WR_L=round((vL > 0).mean() * 100, 1),
                         PF_L=round(real, 3), Zufall_Median=round(np.median(P[:, c]), 3), p_fest=round((np.sum(P[:, c] >= real) + 1) / 201, 3),
                         TpT_T=round(len(vT) / (len(DATA) - NL), 1), WR_T=round((vT > 0).mean() * 100, 1), PF_T=round(pf(vT), 3), PnL_T=round(vT.sum() / (len(DATA) - NL), 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r380_renko_bos.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 100)
    print("\nVIDEO-REGEL (Swing an Farbwechsel, Ziel 3 / Stop 3) je Steingroesse:"); print(R[R.Video_Regel == "JA"].to_string(index=False))
    best_real = pf(np.concatenate([g[best_L] for g in G[:NL]])); p_opt = (np.sum(P.max(axis=1) >= best_real) + 1) / 201
    print(f"\nOPTIMIERT (beste von {len(GRID)} im Lernen): {GRID[best_L]} PF_L {best_real:.3f} | Zufall-Bestwert Median {np.median(P.max(axis=1)):.3f} | p {p_opt:.3f}")
    print(R.iloc[[best_L]].to_string(index=False))
    print(f"\nAnteil Varianten PF_L > 1: {(R.PF_L > 1).mean():.0%} | PF_T > 1: {(R.PF_T > 1).mean():.0%} | Median PF_L {R.PF_L.median():.3f} | Median Winrate {R.WR_L.median():.0f} %")
    print("\nMedian je Renko:"); print(R.groupby("Renko")[["TpT_L", "WR_L", "PF_L", "Zufall_Median", "PF_T"]].median().to_string())
    # Kennzahlen Video-Regel Renko 6 und 24 (gesamt)
    K = []
    for b in (6, 24):
        c = GRID.index((b, 1, (3, 3))); v = np.concatenate([g[c] for g in G]); dd = np.concatenate([[t] * len(g[c]) for (t, *_), g in zip(DATA, G)])
        K.append(kennzahlen(v, dd, [d[0] for d in DATA], f"Video-Regel Renko {b}, 1. NY-Stunde"))
    print(); print(pd.DataFrame(K).to_string(index=False))
