# Runde 391 (Nutzer: "stop bei 2 renko steine, teste 40 plus und ueber den ganzen tag nicht nur ny auch asia und london" - Asien/London damit ausdruecklich wieder erlaubt):
#   Stop 2 Steine ab Einstieg, Break-even nach 5 Steinen (Vergleich ohne BE), Ziel/Wende = Gegen-CHoCH, Renko 40-120 Ticks, Handel durchgehend 18:00 (Vorabend) - 16:00 NY.
#   Auswertung zusaetzlich je Sitzung nach Einstiegszeit: Asien 18-24, London 0-9:30, NY 9:30-16. Rollkorrektur (Sprung > 100 Pkt) statt Tag verwerfen.
# Frueher Runde 390 (Nutzer-Aenderung zu r389): Stop = Extrem der letzten 2 Renko-Kerzen (CHoCH-Kerze + davor), Break-even nach 5 Steinen, Ziel = naechster Gegen-CHoCH.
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
    vt = (pd.Timestamp(tg) - pd.Timedelta(days=1)).strftime("%Y-%m-%d"); fa = f"{P}trades_asien/{vt}.parquet"     # Asien-Datei = Datum des Vorabends
    teile = []
    if os.path.exists(fa):
        z = pd.read_parquet(fa, columns=["price", "t"]); teile.append(z[(z.t >= ts0(tg, -360)) & (z.t < ts0(tg, 0))])
    a = pd.read_parquet(fs["trades_london"], columns=["price", "t"]); b = pd.read_parquet(fs["trades"], columns=["price", "t"]); c = pd.read_parquet(fs["trades_nachmittag"], columns=["price", "t"])
    teile += [a[(a.t >= ts0(tg, 0)) & (a.t < ts0(tg, 554))], b[(b.t >= ts0(tg, 554)) & (b.t < ts0(tg, 720))], c[(c.t >= ts0(tg, 720)) & (c.t < ts0(tg, 960))]]
    x = pd.concat(teile)
    if len(x) < 20000: return None
    px = x.price.to_numpy(float).copy(); d = np.diff(px)
    for k in np.where(np.abs(d) > 100)[0]: px[:k + 1] += d[k]                       # Rollkorrektur (Kontraktwechsel 20:00 NY)
    return np.round(px / TK).astype(np.int32), ((x.t.to_numpy(np.int64) - ts0(tg, 0)) // 60000).astype(np.int16)
@numba.njit
def choch_handel(px, mi, box_t, L, sl_m, be_st, t0, t1):
    # sl_m: 0 = ohne Stop | 1 = 2 Steine ab Einstieg (r389) | 2 = Extrem der letzten 2 Renko-Kerzen +1 Tick (Nutzer); be_st: Break-even nach n Steinen Gewinn (0 = aus)
    box = box_t * TK; I, D, WL, WH = steine(px, box, 2); nb = len(I)
    H = np.empty(nb); Lo = np.empty(nb); C = np.empty(nb); out = np.empty(nb + 5); em = np.empty(nb + 5); k = 0; e_m = 0
    lvl = px[0]; leg = -1; top = np.nan; top_x = True; bot = np.nan; bot_x = True; bias = 0
    pos = 0; e = 0.0; stp = 0.0; j = 0; last = px[0]
    for i in range(len(px)):
        p = px[i]
        if mi[i] >= t1: break
        if pos != 0 and be_st > 0 and (p - e) * pos >= be_st * box: stp = max(stp, e) if pos == 1 else min(stp, e)
        if pos != 0 and sl_m > 0 and ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)):
            out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0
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
                if pos == -sig: out[k] = (p - pos * TK - e) * pos; em[k] = e_m; k += 1; pos = 0          # Gegen-CHoCH: raus (Markt) ...
                if pos == 0 and mi[i] >= t0:                                                  # ... und neu rein
                    pos = sig; e = p + sig * TK; e_m = mi[i]
                    if sl_m == 1: stp = e - sig * 2 * box
                    else: stp = (min(Lo[j], Lo[j - 1]) - TK) if sig == 1 else (max(H[j], H[j - 1]) + TK)
            j += 1
        last = p
    if pos != 0: out[k] = (last - pos * TK - e) * pos; em[k] = e_m; k += 1
    return out[:k], em[:k]
SITZ = {"ganzer Tag": (-360, 960), "Asien 18-24": (-360, 0), "London 0-9:30": (0, 570), "NY 9:30-16": (570, 960)}
VAR = ((1, 5), (1, 0)); VN = {(1, 5): "2 Steine + BE5 (Nutzer)", (1, 0): "2 Steine ohne BE"}
GRID = [(b, L, v) for b in (40, 48, 56, 64, 80, 100, 120) for L in (5, 10, 20, 50) for v in VAR]
def grid_tag(pxi, mi):
    px = pxi.astype(np.float64) * TK; out = []
    for b, L, v in GRID:
        r, m = choch_handel(px, mi, b, L, v[0], v[1], -360, 960); out.append(((r - GEB) * 2, m))
    return out
def teil(g, sn): a, z = SITZ[sn]; r, m = g; return r[(m >= a) & (m < z)]
def perm(pxi, mi, rng):
    dp = np.diff(pxi); bl = np.split(dp, np.flatnonzero(np.diff(mi[1:])) + 1); rng.shuffle(bl)
    return np.concatenate([[pxi[0]], pxi[0] + np.cumsum(np.concatenate(bl))]).astype(np.int32)
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
DATA = []; NL = 0
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi) for tg, px, mi in DATA[:NL]]
    return [[pf(np.concatenate([teil(g[c], sn) for g in G])) for c in range(len(GRID))] for sn in SITZ]
def perm_mit_speicher(job, n, ordner, pool_n):
    # Zwischenspeicher: jeder fertige Zufallslauf als Datei -> nach Container-Neustart nur der Rest
    import multiprocessing as mp
    os.makedirs(ordner, exist_ok=True); offen = [k for k in range(n) if not os.path.exists(f"{ordner}/{k}.npy")]
    print(f"Zufallslaeufe: {n - len(offen)} fertig aus Speicher, {len(offen)} offen", flush=True)
    with mp.Pool(pool_n) as pool:
        for k, r in zip(offen, pool.imap(job, offen)): np.save(f"{ordner}/{k}.npy", np.array(r))
    return np.array([np.load(f"{ordner}/{k}.npy") for k in range(n)])
if __name__ == "__main__":
    import multiprocessing as mp
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    NL = int(len(DATA) * 2 / 3); print("Tage", len(DATA), DATA[0][0], "..", DATA[-1][0], "| Lernen bis", DATA[NL - 1][0], "| mit Asien:", sum(d[2].min() < 0 for d in DATA), flush=True)
    G = [grid_tag(px, mi) for tg, px, mi in DATA]
    PP = perm_mit_speicher(job, 100, "nacht/r391_perm", 2)      # [perm, sitzung, grid]
    pd.set_option("display.width", 300); pd.set_option("display.max_rows", 400); rows = []; K = []
    for si, sn in enumerate(SITZ):
        for c, (b, L, v) in enumerate(GRID):
            vL = np.concatenate([teil(g[c], sn) for g in G[:NL]]); vT = np.concatenate([teil(g[c], sn) for g in G[NL:]]); real = pf(vL)
            rows.append(dict(Sitzung=sn, Renko=b, Pkt=b * TK, Laenge=L, Stop=VN[v], TpT_L=round(len(vL) / NL, 1), WR_L=round((vL > 0).mean() * 100) if len(vL) else 0,
                             PF_L=round(real, 3), Zufall=round(np.median(PP[:, si, c]), 3), p=round((np.sum(PP[:, si, c] >= real) + 1) / 101, 3),
                             TpT_T=round(len(vT) / (len(DATA) - NL), 1), WR_T=round((vT > 0).mean() * 100) if len(vT) else 0, PF_T=round(pf(vT), 3), PnL_T_Tag=round(vT.sum() / (len(DATA) - NL), 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r391_luxalgo_choch_ganzertag.csv", index=False)
    for si, sn in enumerate(SITZ):
        Q = R[R.Sitzung == sn]; print(f"\n===== {sn} =====\nNUTZER-REGEL (Stop 2 Steine, BE nach 5, Ziel Gegen-CHoCH):"); print(Q[Q.Stop == VN[(1, 5)]].to_string(index=False))
        bL = int(np.argmax(Q.PF_L.values)); p_opt = (np.sum(PP[:, si, :].max(axis=1) >= Q.PF_L.values[bL]) + 1) / 101
        print(f"Optimiert (beste von {len(GRID)}): p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP[:, si, :].max(axis=1)):.3f}) -> {Q.iloc[bL].Renko} L{Q.iloc[bL].Laenge} {Q.iloc[bL].Stop} PF_L {Q.iloc[bL].PF_L} PF_T {Q.iloc[bL].PF_T}")
        print(f"Varianten PF_L>1: {(Q.PF_L > 1).mean():.0%} | PF_T>1: {(Q.PF_T > 1).mean():.0%} | p<0,05: {(Q.p < 0.05).mean():.0%}", flush=True)
        for c in sorted({int(np.argmax(Q.PF_L.values)), GRID.index((40, 5, (1, 5))), GRID.index((64, 5, (1, 5)))}):
            v = []; dd = []
            for (tg, *_), g in zip(DATA, G): x = teil(g[c], sn); v += list(x); dd += [tg] * len(x)
            b, L, vv = GRID[c]; K.append(kennzahlen(v, dd, [d[0] for d in DATA], f"{sn} Renko {b} L{L} {VN[vv]}"))
    print("\n=== Kennzahlen (ganzer Zeitraum, 1 MNQ) ==="); print(pd.DataFrame(K).to_string(index=False))
