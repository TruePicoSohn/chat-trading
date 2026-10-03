# Runde 379: UMFASSENDE PRUEFUNG mit dem neuen Wissen (Masters / Video): fuer JEDE Strategie-Familie x JEDE MNQ-Sitzung
#   1) In-Sample-Guete (beste Variante im Lernzeitraum = erste 2/3)  2) In-Sample-Permutationstest (N=100, 1-Minuten-Bloecke der Tick-Aenderungen je Tag umgeordnet)
#   3) Rollierender Walk-Forward (Training 3 Monate, monatlich neu, nur ungesehener Folgemonat)  4) Walk-Forward-Permutationstest (N=100, nur wenn IS p < 0,05)
# Familien (Optimierung = beste PF mit >= 1 Trade/Tag im Training):
#   F1 Renko 20-32 Limit-Ruecksetzer (48) | F2 Renko 4/6 (Nutzer-Auswahl ATAS) Limit-Ruecksetzer (24) | F3 Renko 24/32 bis Trendende: Stop unter Swing / Trail 8/12 Steine (24)
#   F4 Tick-Kerzen 1000/1500/2000 Limit-Ruecksetzer (36) | F5 Minuten-Kerzen 2/3/5 Limit-Ruecksetzer (36). Kosten Lucid (1 $ je Runde + Schlupf), 1 MNQ.
import sys, itertools, time; sys.argv = sys.argv[:1] + sys.argv[1:]
exec(open("nacht/r372.py").read().split("\nif __name__ == ")[0])          # enthaelt r370-Kopf (tage, maschine, steine, rollkorrektur) + kerzen/ksys
exec(open("nacht/r373_maschine.py").read())
FAM = {
    "F1 Renko 20-32 Limit": [("m", b, zz, em, rr, z) for b, zz, (em, rr), z in itertools.product((20, 24, 28, 32), (5, 6), ((0, 0.0), (2, 3.0)), (2, 3, 4))],
    "F2 Renko 4/6 Limit": [("m", b, zz, em, rr, z) for b, zz, (em, rr), z in itertools.product((4, 6), (5, 6), ((0, 0.0), (2, 3.0)), (2, 3, 4))],
    "F3 Renko 24/32 Trendende": [("t", b, zz, em, rr, tm, k) for b, zz, (em, rr), (tm, k) in itertools.product((24, 32), (5, 6), ((0, 0.0), (2, 3.0)), ((1, 0), (2, 8), (2, 12)))],
    "F4 Tick-Kerzen Limit": [("k", c, zz, em, rr, z) for c, zz, (em, rr), z in itertools.product((2, 3, 4), (2.0, 3.0), ((0, 0.0), (1, 0.382)), (1.5, 2.0, 3.0))],
    "F5 Minuten-Kerzen Limit": [("k", c, zz, em, rr, z) for c, zz, (em, rr), z in itertools.product((7, 8, 9), (2.0, 3.0), ((0, 0.0), (1, 0.382)), (1.5, 2.0, 3.0))],
}
def name(c):
    if c[0] == "m": return f"R{c[1]} Sw{c[2]} {'1T' if c[3] == 0 else '3St'} Z{c[5]}"
    if c[0] == "t": return f"R{c[1]} Sw{c[2]} {'1T' if c[3] == 0 else '3St'} {'Swing-Stop' if c[5] == 1 else f'Trail{c[6]}'}"
    return f"{CHARTS[c[1]][0]} Sw{c[2]}ATR {'1T' if c[3] == 0 else 'R.382'} Z{c[5]}ATR"
DATA = []; GRID = []
def tag_grid(px, ts, te):
    out = []; K = {}
    for c in GRID:
        if c[0] == "m": o = maschine(px, ts, c[1], c[2], c[3], c[4], c[5], 0, 1, 1, te)
        elif c[0] == "t": o = maschine_t(px, ts, c[1], c[2], c[3], c[4], 0, c[5], c[6], 1, te)
        else:
            if c[1] not in K: K[c[1]] = kerzen(px, ts, CHARTS[c[1]][1], CHARTS[c[1]][2])
            I, O, H, L, C = K[c[1]]; o = ksys(px, ts, I, O, H, L, C, c[2], c[3], c[4], c[5], 1, 1, te)
        out.append((o[:, 0] - 0.5) * 2)
    return out
def perm(px, ts, rng):
    dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000; bl = np.split(dp, np.flatnonzero(np.diff(mi)) + 1); rng.shuffle(bl)
    return np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
def alle(idx_perm, seed):
    rng = np.random.default_rng(seed); return [tag_grid(perm(px, ts, rng) if k in idx_perm else px, ts, te) for k, (tg, px, ts, te) in enumerate(DATA)]
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def beste(G, idx):
    best = (0.0, -1)
    for c in range(len(GRID)):
        v = np.concatenate([G[d][c] for d in idx])
        if len(v) >= len(idx): best = max(best, (pf(v), c))
    return best
def wf(G, mon):
    um = sorted(set(mon)); v = []; wahl = []
    for i in range(3, len(um)):
        tr = [d for d, m in enumerate(mon) if m in um[i - 3:i]]; c = beste(G, tr)[1]; wahl.append(c)
        if c >= 0: v += [x for d, m in enumerate(mon) if m == um[i] for x in G[d][c]]
    return pf(v), np.array(v), wahl
def job(a):
    art, seed, idx = a; G = alle(set(idx), seed)
    return beste(G, idx)[0] if art == "IS" else wf(G, MON)[0]
if __name__ == "__main__":
    import multiprocessing as mp
    fams = sys.argv[1].split(",") if len(sys.argv) > 1 else list(FAM)
    N = 100; ERG = []
    for sn in ("London", "Asien", "NY-Nachmittag", "NY-Vormittag"):
        DATA.clear(); DATA.extend((tg, px, ts, te) for tg, px, ts, sz, sg, ts0, te, vor in tage(sn)); MON = [d[0][:7] for d in DATA]
        nL = int(len(DATA) * 2 / 3); L = list(range(nL)); um = sorted(set(MON)); nach = [d for d, m in enumerate(MON) if m not in um[:3]]
        for fk in FAM:
            if not any(fk.startswith(f) for f in fams): continue
            t0 = time.time(); GRID[:] = FAM[fk]; G = alle(set(), 0)
            pis, cis = beste(G, L); v_is = np.concatenate([G[d][cis] for d in L]) if cis >= 0 else np.array([])
            pwf, vwf, wahl = wf(G, MON)
            with mp.Pool(4) as pool:
                p_is = np.array(pool.map(job, [("IS", 100 + k, L) for k in range(N)]))
                pv_is = (np.sum(p_is >= pis) + 1) / (N + 1)
                p_wf = np.array(pool.map(job, [("WF", 900 + k, nach) for k in range(N)])) if pv_is < 0.05 else np.array([])
            pv_wf = (np.sum(p_wf >= pwf) + 1) / (len(p_wf) + 1) if len(p_wf) else np.nan
            ERG.append(dict(Sitzung=sn, Familie=fk, IS_beste=name(GRID[cis]) if cis >= 0 else "-", IS_PF=round(pis, 3), IS_Trades_Tag=round(len(v_is) / nL, 1), IS_Zufall_Median=round(np.median(p_is), 3),
                            IS_Zufall_95=round(np.quantile(p_is, 0.95), 3), IS_p=round(pv_is, 3), WF_PF=round(pwf, 3), WF_Trades_Tag=round(len(vwf) / max(len(nach), 1), 1),
                            WF_Winrate=f"{(vwf > 0).mean():.0%}" if len(vwf) else "-", WF_PnL_Tag=round(vwf.sum() / max(len(nach), 1), 1), WF_p=round(pv_wf, 3) if len(p_wf) else "nicht geprueft (IS p >= 0,05)",
                            Bestanden="JA" if (pv_is < 0.01 and len(p_wf) and pv_wf < 0.05) else ("knapp" if (pv_is < 0.05 and len(p_wf) and pv_wf < 0.10) else "nein"),
                            WF_Wahl=" | ".join(name(GRID[c]) for c in wahl if c >= 0), Minuten=round((time.time() - t0) / 60, 1)))
            pd.DataFrame(ERG).to_csv(f"nacht/r379_pruefung{'_' + sys.argv[1].replace(',', '_').replace(' ', '') if len(sys.argv) > 1 else ''}.csv", index=False)
            print(f"{sn:14s} {fk:26s} IS PF {pis:.3f} (Zufall {np.median(p_is):.3f}) p {pv_is:.3f} | WF PF {pwf:.3f} {len(vwf) / max(len(nach), 1):.1f}/Tag {vwf.sum() / max(len(nach), 1):+.1f}$ p {pv_wf if len(p_wf) else '-'} | {ERG[-1]['Bestanden']} | {ERG[-1]['Minuten']} min", flush=True)
    pd.set_option("display.width", 400); pd.set_option("display.max_columns", 30)
    print("\n=== Zusammenfassung ==="); print(pd.DataFrame(ERG).drop(columns=["WF_Wahl"]).to_string(index=False))
