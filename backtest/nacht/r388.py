# Runde 388: IB-BREAKOUT (Initial Balance 09:30-10:30 NY), nur NY-Zeit, echte MNQ-Ticks 2026-01..2026-09.
# Break = Schluss einer 1m-, 5m- bzw. 15m-Kerze (15m: Nutzerwunsch) ueber IB-Hoch / unter IB-Tief (erster Break des Tages, bis 15:00).
# Einstieg: Direkt (Markt beim Schluss der Break-Kerze, +1 Tick) | Retest (Beruehrung der Kante binnen 60 min, dann erste Kerze wieder jenseits -> Stop-Order 1 Tick, 3 Kerzen)
#   | Pullback-Limit (Limit 25 % der IB-Spanne zurueck in der IB, gefuellt 1 Tick durch, bis 15:00). Ungueltig: 1m-Schluss jenseits IB-Mitte vor dem Einstieg.
# Stop: Gegenseite Break-Kerze (Retest: Retest-Extrem; Pullback: IB-Mitte) | IB-Mitte | IB-Gegenseite (+-2 Ticks). Ziel: 1 R | 2 R | IB-Rand +50 % IB | +100 % IB. Raus spaetestens 16:00.
# Filter: alle Tage | nur schmale IB (IB-Spanne < Median der 20 Vortage). Lucid 1 $ je Runde + 1 Tick Schlupf auf Markt/Stop. 1 MNQ.
# Pruefung: Lernen 2/3 / Test 1/3, Permutationstest (1-Min-Bloecke 07:00-16:00 je Tag umgeordnet, N=100).
import sys, itertools; sys.argv = sys.argv[:1]
_s = open("nacht/r387.py").read(); exec(_s[:_s.index("GRID = list")])
GRID = list(itertools.product((1, 5, 15), ("Direkt", "Retest", "Pullback"), ("Kerze", "Mitte", "Gegenseite"), ("1R", "2R", "Ext50", "Ext100"), ("alle", "schmal")))
STANDARD = (5, "Direkt", "Mitte", "Ext50", "alle")
def tag(tg, px, ts, schmal_tag):
    t0 = ts0(tg, 0); mi = (ts - t0) // 60000; r = (mi >= 570) & (mi < 630)
    if r.sum() < 1000: return [None] * len(GRID), np.nan
    IH, IL = px[r].max(), px[r].min(); W = IH - IL; MID = (IH + IL) / 2
    a = np.searchsorted(mi, 630); minuten = np.unique(mi[a:]); minuten = minuten[minuten < 960]; grenz = np.r_[np.searchsorted(mi, minuten), np.searchsorted(mi, 960)]
    nM = len(minuten); C = px[grenz[1:] - 1]; H = np.array([px[grenz[i]:grenz[i + 1]].max() for i in range(nM)]); L = np.array([px[grenz[i]:grenz[i + 1]].min() for i in range(nM)])
    brk = {}
    for tf in (1, 5, 15):
        brk[tf] = None
        for k in range(nM):
            if minuten[k] >= 900: break
            if tf > 1 and (minuten[k] + 1) % tf != 0: continue           # Schluss einer 5m- bzw. 15m-Kerze
            if C[k] > IH or C[k] < IL:
                d = 1 if C[k] > IH else -1; k0 = max(0, k - tf + 1); brk[tf] = (k, d, L[k0:k + 1].min(), H[k0:k + 1].max()); break
    out = []
    for tf, ein, st, zi, fi in GRID:
        if fi == "schmal" and not schmal_tag: out.append(None); continue
        if brk[tf] is None: out.append(None); continue
        kb, d, bl, bh = brk[tf]; kante = IH if d == 1 else IL; ie = None; ext = None
        if ein == "Direkt":
            ie = grenz[kb + 1]
            if ie >= len(px): out.append(None); continue
            e = px[ie] + d * TK; ext = bl if d == 1 else bh
        elif ein == "Retest":
            kr = None
            for k in range(kb + 1, nM):
                if minuten[k] - minuten[kb] > 60 or minuten[k] >= 900: break
                if (d == 1 and C[k] < MID) or (d == -1 and C[k] > MID): break
                if (d == 1 and L[k] <= kante) or (d == -1 and H[k] >= kante): kr = k; break
            if kr is None: out.append(None); continue
            ks = next((k for k in range(kr, min(kr + 6, nM)) if (d == 1 and C[k] > kante) or (d == -1 and C[k] < kante)), None)
            if ks is None: out.append(None); continue
            trig = H[ks] + TK if d == 1 else L[ks] - TK
            for k in range(ks + 1, min(ks + 4, nM)):
                seg = px[grenz[k]:grenz[k + 1]]; hit = np.flatnonzero(seg >= trig if d == 1 else seg <= trig)
                if len(hit): ie = grenz[k] + hit[0]; break
            if ie is None: out.append(None); continue
            e = trig + d * TK; ext = px[grenz[kr]:ie + 1].min() if d == 1 else px[grenz[kr]:ie + 1].max()
        else:
            lim = kante - d * 0.25 * W
            for k in range(kb + 1, nM):
                if minuten[k] >= 900: break
                seg = px[grenz[k]:grenz[k + 1]]; hit = np.flatnonzero(seg <= lim - TK if d == 1 else seg >= lim + TK)
                if len(hit): ie = grenz[k] + hit[0]; break
                if (d == 1 and C[k] < MID) or (d == -1 and C[k] > MID): break
            if ie is None: out.append(None); continue
            e = lim; ext = MID
        stp = {"Kerze": ext - d * 2 * TK, "Mitte": MID, "Gegenseite": (IL - 2 * TK) if d == 1 else (IH + 2 * TK)}[st]
        dist = (e - stp) * d
        if dist < 2 * TK: stp = e - d * 2 * TK; dist = 2 * TK
        ziel = {"1R": e + d * dist, "2R": e + d * 2 * dist, "Ext50": kante + d * 0.5 * W, "Ext100": kante + d * W}[zi]
        if (ziel - e) * d < 2 * TK: ziel = e + d * 2 * TK
        ende = np.searchsorted(ts, t0 + 959 * 60000); seg = px[ie + 1:ende]
        if not len(seg): out.append(None); continue
        hs = np.flatnonzero(seg <= stp if d == 1 else seg >= stp); hz = np.flatnonzero(seg >= ziel + TK if d == 1 else seg <= ziel - TK)
        js = hs[0] if len(hs) else 10**9; jz = hz[0] if len(hz) else 10**9
        if js == 10**9 and jz == 10**9: ex = seg[-1] - d * TK
        elif js <= jz: ex = (min(seg[js], stp) if d == 1 else max(seg[js], stp)) - d * TK
        else: ex = ziel
        out.append(((ex - e) * d - GEB, d, dist))
    return out, W
def perm(px, ts, rng):
    dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000; bl = np.split(dp, np.flatnonzero(np.diff(mi)) + 1); rng.shuffle(bl)
    return np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
DATA = []; SCHMAL = []
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def auswert(G, idx, c): return np.array([G[d][c][0] for d in idx if G[d][c] is not None])
def job(seed):
    rng = np.random.default_rng(seed); G = [tag(tg, perm(px, ts, rng), ts, SCHMAL[i])[0] for i, (tg, px, ts) in enumerate(DATA[:NL])]
    return [pf(auswert(G, range(NL), c)) for c in range(len(GRID))]
if __name__ == "__main__":
    import multiprocessing as mp
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    NL = int(len(DATA) * 2 / 3); breiten = []; G = []
    for tg, px, ts in DATA:
        t0 = ts0(tg, 0); mi = (ts - t0) // 60000; rr = (mi >= 570) & (mi < 630); w = px[rr].max() - px[rr].min() if rr.sum() else np.nan
        SCHMAL.append(len(breiten) >= 20 and w < np.median(breiten[-20:])); breiten.append(w)
    G = [tag(tg, px, ts, SCHMAL[i])[0] for i, (tg, px, ts) in enumerate(DATA)]
    print("Tage", len(DATA), DATA[0][0], "..", DATA[-1][0], "| Lernen bis", DATA[NL - 1][0], "| IB-Spanne Median", round(np.nanmedian(breiten), 1), "Pkt", flush=True)
    with mp.Pool(4) as pool: PP = np.array(pool.map(job, range(100)))
    rows = []
    for c, (tf, ein, st, zi, fi) in enumerate(GRID):
        vL = auswert(G, range(NL), c) * 2; vT = auswert(G, range(NL, len(DATA)), c) * 2
        rows.append(dict(Break=f"{tf}m", Einstieg=ein, Stop=st, Ziel=zi, Filter=fi, Standard="JA" if (tf, ein, st, zi, fi) == STANDARD else "",
                         Trades_L=len(vL), WR_L=round((vL > 0).mean() * 100) if len(vL) else 0, PF_L=round(pf(vL), 2), Zufall=round(np.median(PP[:, c]), 2), p=round((np.sum(PP[:, c] >= pf(vL)) + 1) / 101, 3),
                         Trades_T=len(vT), WR_T=round((vT > 0).mean() * 100) if len(vT) else 0, PF_T=round(pf(vT), 2), PnL_T_je_Tag=round(vT.sum() / (len(DATA) - NL), 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r388_ib_breakout.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200)
    print("\nSTANDARD (vorher festgelegt: 5m-Break direkt, Stop IB-Mitte, Ziel IB-Rand + 50 %, alle Tage):"); print(R[R.Standard == "JA"].to_string(index=False))
    print("\nTop 15 nach PF Lernen (mind. 20 Trades) -> Test:"); print(R[R.Trades_L >= 20].sort_values("PF_L", ascending=False).head(15).to_string(index=False))
    ok = R[R.Trades_L >= 20]; bL = ok.PF_L.idxmax(); p_opt = (np.sum(PP.max(axis=1) >= R.PF_L.loc[bL]) + 1) / 101
    print(f"\nOptimiert: p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP.max(axis=1)):.2f}) | PF_L>1: {(R.PF_L > 1).mean():.0%} | PF_T>1: {(R.PF_T > 1).mean():.0%} | beide: {((R.PF_L > 1) & (R.PF_T > 1)).mean():.0%}")
    print("\nMedian PF je Einstieg x Filter (Lernen | Test):"); print(R.groupby(["Einstieg", "Filter"])[["PF_L", "PF_T"]].median().to_string())
    K = []
    for nm, c in (("Standard", GRID.index(STANDARD)), ("Beste Lern-Variante", int(bL))):
        v = [g[c][0] * 2 for g in G if g[c] is not None]; dd = [DATA[i][0] for i, g in enumerate(G) if g[c] is not None]
        K.append(kennzahlen(v, dd, [d[0] for d in DATA], f"IB-Breakout {nm}"))
    print(); print(pd.DataFrame(K).to_string(index=False))
