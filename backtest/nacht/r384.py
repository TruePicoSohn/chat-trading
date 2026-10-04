# Runde 384: YouTube "Simplest Renko Strategy" NEU mit korrekter SMC-Struktur (r383, Nutzer bestaetigt), nur NY 07:00-11:00.
# Struktur: gueltiger Ruecksetzer >= m Steine; BOS = Bruch des Swing-Hochs/-Tiefs in Trendrichtung; CHoCH = Bruch des GESCHUETZTEN HL/LH.
# Einstieg bei Steinschluss des Bruchs (Markt +1 Tick Schlupf) in Bruchrichtung: Modus 0 = nur BOS, Modus 1 = BOS und CHoCH (Video: "sobald Struktur bricht").
# Ziel/Stop je n Steine (Video 3/3); Ziel Limit 1 Tick durch, Stop +1 Tick; 1 Position; Zwangsausstieg 11:00. Lucid 1 $ je Runde, 1 MNQ.
# Daten: London-Datei (bis 9:14) + NY-Datei (ab 9:14) je Tag zusammengesetzt (2026-01..2026-09). Pruefung: Lernen 2/3, Test 1/3, In-Sample-Permutation N=200.
import sys, glob, itertools; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
@numba.njit
def smc_handel(px, ts, box_t, m, tp, sl, modus, t_start, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); nb = len(I); out = np.empty(nb + 5); k = 0
    lvl = px[0]; trend = 0; ext = 0.0; prot = 0.0; pull = False; pb = np.nan; c0 = 0.0; lo0 = 0.0; hi0 = 0.0; j = 0
    pos = 0; e = 0.0; ziel = 0.0; stp = 0.0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; k += 1; pos = 0
            elif (pos == 1 and p >= ziel + TK) or (pos == -1 and p <= ziel - TK): out[k] = (ziel - e) * pos; k += 1; pos = 0
            elif ts[i] >= t_ende: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step; c = lvl; sig = 0; art = 0
            if j == 0: c0 = c; lo0 = c; hi0 = c
            if trend == 0:
                lo0 = min(lo0, c); hi0 = max(hi0, c)
                if c >= c0 + m * box: trend = 1; ext = c; prot = lo0; pull = False; pb = np.nan
                elif c <= c0 - m * box: trend = -1; ext = c; prot = hi0; pull = False; pb = np.nan
            elif trend == 1:
                if c < prot: sig = -1; art = 1; trend = -1; prot = ext; ext = c; pull = False; pb = np.nan
                elif c > ext:
                    if pull: sig = 1; prot = pb
                    ext = c; pull = False; pb = np.nan
                else:
                    if np.isnan(pb) or c < pb: pb = c
                    if ext - pb >= m * box: pull = True
            else:
                if c > prot: sig = 1; art = 1; trend = 1; prot = ext; ext = c; pull = False; pb = np.nan
                elif c < ext:
                    if pull: sig = -1; prot = pb
                    ext = c; pull = False; pb = np.nan
                else:
                    if np.isnan(pb) or c > pb: pb = c
                    if pb - ext >= m * box: pull = True
            if sig != 0 and pos == 0 and ts[i] >= t_start and (art == 0 or modus == 1):
                pos = sig; e = p + sig * TK; ziel = e + sig * tp * box; stp = e - sig * sl * box
            j += 1
    return out[:k]
GRID = list(itertools.product((4, 6, 12, 24, 32, 40), (2, 3), ((3, 3), (2, 2), (4, 4), (3, 2), (2, 3)), (0, 1)))
DATA = []
def lade():
    ny = {os.path.basename(f)[:10]: f for f in glob.glob("daten/ticks_MNQ/trades/*.parquet")}
    for f in sorted(glob.glob("daten/ticks_MNQ/trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]
        if tg not in ny: continue
        d0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
        a = pd.read_parquet(f, columns=["price", "t"]); b = pd.read_parquet(ny[tg], columns=["price", "t"])
        x = pd.concat([a[a.t < d0 + 554 * 60000], b[b.t >= d0 + 554 * 60000]]); x = x[(x.t >= d0 + 360 * 60000) & (x.t < d0 + 660 * 60000)]   # 6:00 Vorlauf fuer Struktur, Handel 7-11
        if len(x) < 5000: continue
        px = rollkorrektur(x.price.to_numpy(float).copy()); DATA.append((tg, px, x.t.to_numpy(np.int64), d0 + 420 * 60000, d0 + 660 * 60000 - 1))
def grid_tag(px, ts, t0, t1): return [(smc_handel(px, ts, b, m, tp, sl, mo, t0, t1) - 0.5) * 2 for b, m, (tp, sl), mo in GRID]
def perm(px, ts, rng):
    dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000; bl = np.split(dp, np.flatnonzero(np.diff(mi)) + 1); rng.shuffle(bl)
    return np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, ts, rng), ts, t0, t1) for tg, px, ts, t0, t1 in DATA[:NL]]
    return [pf(np.concatenate([g[c] for g in G])) for c in range(len(GRID))]
if __name__ == "__main__":
    import multiprocessing as mp
    from metriken import kennzahlen
    lade(); NL = int(len(DATA) * 2 / 3); print("Tage", len(DATA), DATA[0][0], "..", DATA[-1][0], "| Lernen bis", DATA[NL - 1][0], flush=True)
    G = [grid_tag(px, ts, t0, t1) for tg, px, ts, t0, t1 in DATA]
    with mp.Pool(4) as pool: P = np.array(pool.map(job, range(200)))
    rows = []
    for c, (b, m, (tp, sl), mo) in enumerate(GRID):
        vL = np.concatenate([g[c] for g in G[:NL]]); vT = np.concatenate([g[c] for g in G[NL:]]); real = pf(vL)
        rows.append(dict(Renko=b, Ruecksetzer_m=m, Ziel_Stop=f"{tp}/{sl}", Einstieg="nur BOS" if mo == 0 else "BOS+CHoCH", Video="JA" if ((tp, sl) == (3, 3) and mo == 1) else "",
                         TpT_L=round(len(vL) / NL, 1), WR_L=round((vL > 0).mean() * 100, 1) if len(vL) else 0, PF_L=round(real, 3), Zufall=round(np.median(P[:, c]), 3), p=round((np.sum(P[:, c] >= real) + 1) / 201, 3),
                         TpT_T=round(len(vT) / (len(DATA) - NL), 1), WR_T=round((vT > 0).mean() * 100, 1) if len(vT) else 0, PF_T=round(pf(vT), 3), PnL_T=round(vT.sum() / (len(DATA) - NL), 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r384_smc_video.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200)
    print("\nVIDEO-REGEL (Ziel 3 / Stop 3, Einstieg bei jedem Strukturbruch) mit SMC-Struktur:"); print(R[R.Video == "JA"].to_string(index=False))
    print("\nNur BOS (Fortsetzung), Ziel 3 / Stop 3:"); print(R[(R.Ziel_Stop == "3/3") & (R.Einstieg == "nur BOS")].to_string(index=False))
    bL = int(np.argmax(R.PF_L)); p_opt = (np.sum(P.max(axis=1) >= R.PF_L.iloc[bL]) + 1) / 201
    print(f"\nOPTIMIERT (beste von {len(GRID)} im Lernen): p {p_opt:.3f} (Zufall-Bestwert Median {np.median(P.max(axis=1)):.3f})"); print(R.iloc[[bL]].to_string(index=False))
    print(f"\nVarianten PF_L > 1: {(R.PF_L > 1).mean():.0%} | PF_T > 1: {(R.PF_T > 1).mean():.0%} | p < 0,05: {(R.p < 0.05).mean():.0%}")
    print("\nMedian je Renko x Einstieg (PF Lernen | Test):"); Q = R.groupby(["Renko", "Einstieg"]).agg(L=("PF_L", "median"), T=("PF_T", "median"), n=("TpT_L", "median")); print(Q.round(2).to_string())
    K = []
    for b in (6, 40):
        c = GRID.index((b, 3, (3, 3), 1)); v = np.concatenate([g[c] for g in G]); dd = np.concatenate([[t] * len(g[c]) for (t, *_), g in zip(DATA, G)])
        K.append(kennzahlen(v, dd, [d[0] for d in DATA], f"Video-Regel SMC Renko {b}, NY 7-11"))
    print(); print(pd.DataFrame(K).to_string(index=False))
