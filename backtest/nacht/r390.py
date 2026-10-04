# Runde 390 (Nutzer-Aenderung zu r389): Stop = Extrem der letzten 2 Renko-Kerzen (CHoCH-Kerze + davor), Break-even nach 5 Steinen, Ziel = naechster Gegen-CHoCH.
# Frueher Runde 389: Renko + LuxAlgo "Smart Money Concepts" CHoCH (Nutzerwunsch): nach jedem CHoCH bei der naechsten Kerze rein, halten bis zum naechsten CHoCH
#   (dann Wende), Stop 2 Renko-Steine. Nur NY-Zeit. Echte MNQ-Ticks 2026-01..2026-09, Struktur-Vorlauf ab 06:00 NY (wie Chart-Historie), Handel nur im Fenster.
# LuxAlgo-Logik (Pine "Smart Money Concepts", leg()/getCurrentStructure()/displayStructure()) auf Renko-Steinen (Hoch/Tief = Steinkoerper):
#   leg(L): Hoch von vor L Kerzen > hoechstes Hoch der L Kerzen danach -> baerisches Bein, dessen Hoch = neues Swing-Hoch (Tief spiegelbildlich).
#   Schluss kreuzt ueber das noch nicht gebrochene Swing-Hoch: Trend vorher baerisch -> CHoCH, sonst BOS; Trend = bullisch (Tief spiegelbildlich).
#   L = 5 (LuxAlgo "internal"), 10, 20, 50 (LuxAlgo "swing").
# Einstieg: Markt beim Schluss des CHoCH-Steins (= Eroeffnung der naechsten Kerze), +1 Tick Schlupf. Ausstieg: Gegen-CHoCH (Markt, Wende) | Stop 2 Steine ab Einstieg
#   (+1 Tick Schlupf) -> danach flach bis zum naechsten CHoCH | Fensterende. Vergleich: ohne Stop (nur CHoCH-Wende). Lucid 1 $ je Runde (0,5 Pkt), 1 MNQ.
# Fenster: NY 07:00-11:00 und NY 09:30-16:00. Renko 4..48 Ticks (ATAS 4/6 dabei). Pruefung: Lernen 2/3 / Test 1/3, In-Sample-Permutation N=100 (1-Min-Bloecke je Tag).
import sys, glob, os, itertools; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht"); from metriken import kennzahlen
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])          # TK, steine()
GEB = 0.5; P = "daten/ticks_MNQ/"
def ts0(tg, m): return int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m * 60000
def lade_tag(tg):
    fs = {k: f"{P}{k}/{tg}.parquet" for k in ("trades_london", "trades", "trades_nachmittag")}
    if not all(os.path.exists(f) for f in fs.values()): return None
    a = pd.read_parquet(fs["trades_london"], columns=["price", "t"]); b = pd.read_parquet(fs["trades"], columns=["price", "t"]); c = pd.read_parquet(fs["trades_nachmittag"], columns=["price", "t"])
    x = pd.concat([a[a.t < ts0(tg, 554)], b[(b.t >= ts0(tg, 554)) & (b.t < ts0(tg, 720))], c[c.t >= ts0(tg, 720)]])
    x = x[(x.t >= ts0(tg, 360)) & (x.t < ts0(tg, 960))]
    if len(x) < 20000: return None
    px = x.price.to_numpy(float)
    if np.abs(np.diff(px)).max() > 100: return None
    return np.round(px / TK).astype(np.int32), ((x.t.to_numpy(np.int64) - ts0(tg, 0)) // 60000).astype(np.int16)   # kompakt: Ticks + Minute des Tages
@numba.njit
def choch_handel(px, mi, box_t, L, sl_m, be_st, t0, t1):
    # sl_m: 0 = ohne Stop | 1 = 2 Steine ab Einstieg (r389) | 2 = Extrem der letzten 2 Renko-Kerzen +1 Tick (Nutzer); be_st: Break-even nach n Steinen Gewinn (0 = aus)
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb + 5); k = 0
    lvl = px[0]; leg = -1; top = np.nan; top_x = True; bot = np.nan; bot_x = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; j = 0; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= t1: break
        if pos != 0 and be_st > 0 and (p - e) * pos >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and sl_m > 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; k += 1; pos = 0
        while j < nb and I[j] == i:
            step = box if (j == 0 or D[j] == D[j - 1]) else 2 * box; lvl += D[j] * step
            C[j] = lvl; o = lvl - D[j] * box; H[j] = max(o, lvl); Lo[j] = min(o, lvl)
            if j >= L:                                                # LuxAlgo leg(): Kerze j-L gegen die L Kerzen danach
                hh = H[j - L + 1:j + 1].max(); ll = Lo[j - L + 1:j + 1].min()
                nl = leg
                if H[j - L] > hh: nl = 0
                elif Lo[j - L] < ll: nl = 1
                if nl != leg:
                    if nl == 0: top = H[j - L]; top_x = False      # Beginn baerisches Bein -> Swing-Hoch
                    else: bot = Lo[j - L]; bot_x = False          # Beginn bullisches Bein -> Swing-Tief
                    leg = nl
            sig = 0
            if j >= 1 and not top_x and C[j] > top and C[j - 1] <= top:
                top_x = True
                if bias == -1: sig = 1
                bias = 1
            if j >= 1 and not bot_x and C[j] < bot and C[j - 1] >= bot:
                bot_x = True
                if bias == 1: sig = -1
                bias = -1
            if sig != 0:
                if pos == -sig: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0          # Gegen-CHoCH: raus (Markt) ...
                if pos == 0 and mi[i] >= t0:                                                  # ... und neu rein
                    pos = sig; e = p + sig * TK
                    if sl_m == 1: stp = e - sig * 2 * box
                    else: stp = (min(Lo[j], Lo[j - 1]) - TK) if sig == 1 else (max(H[j], H[j - 1]) + TK)
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; k += 1
    return out[:k]
FENSTER = {"NY 07-11": (420, 660), "NY 09:30-16": (570, 960)}
VAR = ((2, 5), (2, 0), (1, 0), (1, 5), (0, 0))   # (Stop-Art, Break-even): Nutzer-Regel zuerst
VN = {(2, 5): "2 Kerzen + BE5 (Nutzer)", (2, 0): "2 Kerzen", (1, 0): "2 Steine ab Einstieg", (1, 5): "2 Steine + BE5", (0, 0): "ohne Stop"}
GRID = [(b, L, v) for b in (4, 6, 8, 12, 16, 24, 32, 40, 48) for L in (5, 10, 20, 50) for v in VAR]
def grid_tag(pxi, mi, fe):
    t0, t1 = FENSTER[fe]; px = pxi.astype(np.float64) * TK
    return [(choch_handel(px, mi, b, L, v[0], v[1], t0, t1) - GEB) * 2 for b, L, v in GRID]
def perm(pxi, mi, rng):
    dp = np.diff(pxi); bl = np.split(dp, np.flatnonzero(np.diff(mi[1:])) + 1); rng.shuffle(bl)
    return np.concatenate([[pxi[0]], pxi[0] + np.cumsum(np.concatenate(bl))]).astype(np.int32)
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
DATA = []; FE = None; NL = 0
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi, FE) for tg, px, mi in DATA[:NL]]
    return [pf(np.concatenate([g[c] for g in G])) for c in range(len(GRID))]
if __name__ == "__main__":
    import multiprocessing as mp
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    NL = int(len(DATA) * 2 / 3); print("Tage", len(DATA), DATA[0][0], "..", DATA[-1][0], "| Lernen bis", DATA[NL - 1][0], flush=True)
    pd.set_option("display.width", 300); pd.set_option("display.max_rows", 300); ALLE = []; K = []
    for FE in FENSTER:
        G = [grid_tag(px, mi, FE) for tg, px, mi in DATA]
        with mp.Pool(2) as pool: PP = np.array(pool.map(job, range(100)))
        rows = []
        for c, (b, L, s) in enumerate(GRID):
            vL = np.concatenate([g[c] for g in G[:NL]]); vT = np.concatenate([g[c] for g in G[NL:]]); real = pf(vL)
            rows.append(dict(Fenster=FE, Renko=b, Pkt=b * TK, Laenge=L, Stop=VN[s], TpT_L=round(len(vL) / NL, 1), WR_L=round((vL > 0).mean() * 100) if len(vL) else 0,
                             PF_L=round(real, 3), Zufall=round(np.median(PP[:, c]), 3), p=round((np.sum(PP[:, c] >= real) + 1) / 101, 3),
                             TpT_T=round(len(vT) / (len(DATA) - NL), 1), WR_T=round((vT > 0).mean() * 100) if len(vT) else 0, PF_T=round(pf(vT), 3), PnL_T_Tag=round(vT.sum() / (len(DATA) - NL), 1)))
        R = pd.DataFrame(rows); ALLE.append(R); pd.concat(ALLE).to_csv("nacht/r390_luxalgo_choch_be.csv", index=False)
        print(f"\n===== {FE} =====\nNUTZER-REGEL (Stop 2 Kerzen, BE nach 5, Ziel Gegen-CHoCH), alle Renko x Laenge:"); print(R[R.Stop == VN[(2, 5)]].to_string(index=False))
        bL = int(np.argmax(R.PF_L)); p_opt = (np.sum(PP.max(axis=1) >= R.PF_L.iloc[bL]) + 1) / 101
        print(f"\nOptimiert (beste von {len(GRID)}): p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP.max(axis=1)):.3f})"); print(R.iloc[[bL]].to_string(index=False))
        print("\nMedian je Stop-Art (PF Lernen | Test):"); print(R.groupby("Stop")[["PF_L", "PF_T", "TpT_L"]].median().to_string())
        print(f"Varianten PF_L>1: {(R.PF_L > 1).mean():.0%} | PF_T>1: {(R.PF_T > 1).mean():.0%} | p<0,05: {(R.p < 0.05).mean():.0%}", flush=True)
        for c in sorted({bL, GRID.index((4, 5, (2, 5))), GRID.index((6, 5, (2, 5))), GRID.index((24, 5, (2, 5))), GRID.index((40, 50, (2, 5)))}):
            v = []; dd = []
            for (tg, *_), g in zip(DATA, G): v += list(g[c]); dd += [tg] * len(g[c])
            b, L, s = GRID[c]; K.append(kennzahlen(v, dd, [d[0] for d in DATA], f"{FE} Renko {b} L{L} {VN[s]}"))
    print("\n=== Kennzahlen (ganzer Zeitraum, 1 MNQ) ==="); print(pd.DataFrame(K).to_string(index=False))
