# Runde 387d: wie r387, aber BREAK auf 15-MINUTEN-SCHLUSS (Nutzer: auch 15 min). Frueher r387b: 5-MINUTEN-SCHLUSS (Nutzer: "5min break statt 1minute"); Retest/Bestaetigung weiter 1m.
# Runde 387: NAS100 / MNQ ORB 07:00-07:30 NY (EST) mit BREAK UND RETEST (Nutzerwunsch). Nur NY-Zeit. Echte MNQ-Ticks 2026-01..2026-09.
# Range = Hoch/Tief 07:00-07:30. Break = erste 1m-Kerze ab 07:30, die ueber Range-Hoch (Long) / unter Range-Tief (Short) SCHLIESST (nur erster Break des Tages).
# Retest = Kurs beruehrt die gebrochene Kante wieder binnen W Minuten; ungueltig, wenn vorher eine 1m-Kerze jenseits der Range-Mitte schliesst.
# Einstieg A = Limit an der Kante (gefuellt erst 1 Tick durch); B = nach der Beruehrung erste 1m-Kerze, die wieder jenseits der Kante schliesst -> Stop-Market 1 Tick ueber/unter ihr, 3 Kerzen gueltig (+1 Tick Schlupf).
# Stop: Retest-Extrem -/+ 2 Ticks | Range-Mitte | andere Range-Seite. Ziel 1/1,5/2/3 R (Limit 1 Tick durch). Ausstieg spaetestens 11:00 bzw. 16:00. Einstiege bis 11:00.
# Kosten: Lucid 1 $ je Runde (0,5 Pkt) + 1 Tick Schlupf auf Stop-/Markt-Orders. 1 MNQ (NAS100-CFD: eigene Spread-Kosten).
# Pruefung: Lernen 2/3 / Test 1/3, Permutationstest (1-Min-Bloecke ab 07:00 je Tag umgeordnet, N=200) fuer feste Standardregel und optimiertes Raster.
import sys, glob, os, itertools; sys.argv = sys.argv[:1]
import numpy as np, pandas as pd
sys.path.insert(0, "nacht"); from metriken import kennzahlen
TK = 0.25; GEB = 0.5; P = "daten/ticks_MNQ/"
def ts0(tg, m): return int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m * 60000
def lade_tag(tg):
    fs = {k: f"{P}{k}/{tg}.parquet" for k in ("trades_london", "trades", "trades_nachmittag")}
    if not all(os.path.exists(f) for f in fs.values()): return None
    a = pd.read_parquet(fs["trades_london"], columns=["price", "t"]); b = pd.read_parquet(fs["trades"], columns=["price", "t"]); c = pd.read_parquet(fs["trades_nachmittag"], columns=["price", "t"])
    x = pd.concat([a[a.t < ts0(tg, 554)], b[(b.t >= ts0(tg, 554)) & (b.t < ts0(tg, 720))], c[c.t >= ts0(tg, 720)]])
    x = x[(x.t >= ts0(tg, 420)) & (x.t < ts0(tg, 960))]
    if len(x) < 20000: return None
    px = x.price.to_numpy(float); d = np.diff(px)
    if np.abs(d).max() > 100: return None
    return px, x.t.to_numpy(np.int64)
GRID = list(itertools.product((30, 60), ("A", "B"), ("Retest", "Mitte", "Gegenseite"), (1.0, 1.5, 2.0, 3.0), (660, 960)))
STANDARD = (60, "B", "Retest", 2.0, 660)
def tag(tg, px, ts):
    t0 = ts0(tg, 0); mi = (ts - t0) // 60000
    r = (mi >= 420) & (mi < 450)
    if r.sum() < 100: return [None] * len(GRID)
    RH, RL = px[r].max(), px[r].min(); MID = (RH + RL) / 2
    m_ab = np.searchsorted(mi, 450); minuten = np.unique(mi[m_ab:]); grenz = np.searchsorted(mi, minuten); grenz = np.r_[grenz, len(mi)]
    O = px[grenz[:-1]]; C = px[grenz[1:] - 1]; H = np.array([px[grenz[i]:grenz[i + 1]].max() for i in range(len(minuten))]); L = np.array([px[grenz[i]:grenz[i + 1]].min() for i in range(len(minuten))])
    kb = None
    for k in range(len(minuten)):
        if minuten[k] >= 660: break
        if (minuten[k] + 1) % 15 != 0: continue                     # nur Schluss einer 15-Minuten-Kerze (letzte 1m-Kerze des 15m-Blocks)
        if C[k] > RH: kb, d = k, 1; break
        if C[k] < RL: kb, d = k, -1; break
    out = []
    for W, ein, stp_m, zr, aus_m in GRID:
        if kb is None: out.append(None); continue
        kante = RH if d == 1 else RL
        # Retest suchen
        kr = None
        for k in range(kb + 1, len(minuten)):
            if minuten[k] - minuten[kb] > W or minuten[k] >= 660: break
            if (d == 1 and C[k] < MID) or (d == -1 and C[k] > MID): break
            if (d == 1 and L[k] <= kante) or (d == -1 and H[k] >= kante): kr = k; break
        if kr is None: out.append(None); continue
        # Einstieg
        if ein == "A":
            i0 = grenz[kr]; hit = np.flatnonzero((px[i0:grenz[kr + 1]] <= kante - TK) if d == 1 else (px[i0:grenz[kr + 1]] >= kante + TK))
            if not len(hit): out.append(None); continue
            ie = i0 + hit[0]; e = kante; ext = px[grenz[kr]:ie + 1].min() if d == 1 else px[grenz[kr]:ie + 1].max()
        else:
            ks = None
            for k in range(kr, min(kr + 6, len(minuten))):
                if (d == 1 and C[k] > kante) or (d == -1 and C[k] < kante): ks = k; break
            if ks is None: out.append(None); continue
            trig = H[ks] + TK if d == 1 else L[ks] - TK; ie = None
            for k in range(ks + 1, min(ks + 4, len(minuten))):
                seg = px[grenz[k]:grenz[k + 1]]; hit = np.flatnonzero(seg >= trig if d == 1 else seg <= trig)
                if len(hit): ie = grenz[k] + hit[0]; break
            if ie is None or minuten[np.searchsorted(grenz, ie, "right") - 1] >= 660: out.append(None); continue
            e = trig + d * TK; ext = px[grenz[kr]:ie + 1].min() if d == 1 else px[grenz[kr]:ie + 1].max()
        stp = {"Retest": ext - d * 2 * TK, "Mitte": MID, "Gegenseite": (RL - 2 * TK) if d == 1 else (RH + 2 * TK)}[stp_m]
        dist = (e - stp) * d
        if dist < 2 * TK: stp = e - d * 2 * TK; dist = 2 * TK
        ziel = e + d * zr * dist
        ende = np.searchsorted(ts, t0 + aus_m * 60000); seg = px[ie + 1:ende]
        if not len(seg): out.append(None); continue
        hs = np.flatnonzero(seg <= stp if d == 1 else seg >= stp); hz = np.flatnonzero(seg >= ziel + TK if d == 1 else seg <= ziel - TK)
        js = hs[0] if len(hs) else 10**9; jz = hz[0] if len(hz) else 10**9
        if js == 10**9 and jz == 10**9: ex = seg[-1] - d * TK
        elif js <= jz: ex = (min(seg[js], stp) if d == 1 else max(seg[js], stp)) - d * TK
        else: ex = ziel
        out.append(((ex - e) * d - GEB, d, dist))
    return out
def perm(px, ts, rng):
    dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000; bl = np.split(dp, np.flatnonzero(np.diff(mi)) + 1); rng.shuffle(bl)
    return np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
DATA = []
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def auswert(G, idx, c): return np.array([G[d][c][0] for d in idx if G[d][c] is not None])
def job(seed):
    rng = np.random.default_rng(seed); G = [tag(tg, perm(px, ts, rng), ts) for tg, px, ts in DATA[:NL]]
    return [pf(auswert(G, range(NL), c)) for c in range(len(GRID))]
if __name__ == "__main__":
    import multiprocessing as mp
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    NL = int(len(DATA) * 2 / 3); print("Tage", len(DATA), DATA[0][0], "..", DATA[-1][0], "| Lernen bis", DATA[NL - 1][0], flush=True)
    G = [tag(tg, px, ts) for tg, px, ts in DATA]
    with mp.Pool(4) as pool: PP = np.array(pool.map(job, range(200)))
    rows = []
    for c, (W, ein, st, zr, au) in enumerate(GRID):
        vL = auswert(G, range(NL), c) * 2; vT = auswert(G, range(NL, len(DATA)), c) * 2
        rows.append(dict(Retest_min=W, Einstieg=ein, Stop=st, Ziel_R=zr, Ausstieg=f"{au // 60}:00", Standard="JA" if (W, ein, st, zr, au) == STANDARD else "",
                         Trades_L=len(vL), WR_L=round((vL > 0).mean() * 100) if len(vL) else 0, PF_L=round(pf(vL), 2), Zufall=round(np.median(PP[:, c]), 2), p=round((np.sum(PP[:, c] >= pf(vL)) + 1) / 201, 3),
                         Trades_T=len(vT), WR_T=round((vT > 0).mean() * 100) if len(vT) else 0, PF_T=round(pf(vT), 2), PnL_T_je_Tag=round(vT.sum() / (len(DATA) - NL), 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r387d_orb_retest_15m.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200)
    print("\nSTANDARD-REGEL (vorher festgelegt: Retest binnen 60 min, Bestaetigungskerze + Stop-Order, Stop unter Retest-Tief, Ziel 2 R, raus 11:00):"); print(R[R.Standard == "JA"].to_string(index=False))
    print("\nTop 15 nach PF Lernen -> Test:"); print(R.sort_values("PF_L", ascending=False).head(15).to_string(index=False))
    bL = int(np.argmax(R.PF_L)); p_opt = (np.sum(PP.max(axis=1) >= R.PF_L.iloc[bL]) + 1) / 201
    print(f"\nOptimiert (beste von {len(GRID)}): p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP.max(axis=1)):.2f}) | Varianten PF_L>1: {(R.PF_L > 1).mean():.0%} | PF_T>1: {(R.PF_T > 1).mean():.0%}")
    print("\nMedian PF je Einstieg x Stop (Lernen | Test):"); print(R.groupby(["Einstieg", "Stop"])[["PF_L", "PF_T"]].median().to_string())
    K = []
    for nm, c in (("Standard-Regel", GRID.index(STANDARD)), ("Beste Lern-Variante", bL)):
        v = []; dd = []
        for (tg, *_), g in zip(DATA, G):
            if g[c] is not None: v.append(g[c][0] * 2); dd.append(tg)
        K.append(kennzahlen(v, dd, [d[0] for d in DATA], f"ORB 7:00-7:30 B&R 15m-Break {nm}"))
    print(); print(pd.DataFrame(K).to_string(index=False))
