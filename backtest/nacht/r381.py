# Runde 381: Nutzer "nach wie vielen Punkten formt sich ein Renko-Stein? – in dieser Matrix rumbasteln".
# Bisher klassisch: Fortsetzung 1 Stein, Umkehr 2 Steine. Jetzt Umkehr-Faktor rv = 1 / 1,5 / 2 / 3 / 4 x Steingroesse, Steine 4/6/12/16/24/32/40/48 Ticks (40 = 10 Pkt, Nutzerwunsch).
# Strategie = London-Familie (Limit-Ruecksetzer im Zickzack-Trend, Stop unter Swing, Ziel z Steine). Pruefung wie r379: Lernen 2/3, In-Sample-Permutation (N=100),
# Walk-Forward (3 Monate, monatlich), WF-Permutation (N=100, wenn IS p < 0,05). Zusaetzlich Matrix Steingroesse x Umkehr (Median PF Lernen/Test).
import sys, itertools, time; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0]); exec(open("nacht/r381_maschine.py").read())
GRID = list(itertools.product((4, 6, 12, 16, 24, 32, 40, 48), (1.0, 1.5, 2.0, 3.0, 4.0), (5, 6), ((0, 0.0), (2, 3.0)), (2, 4)))
DATA = []
def tag_grid(px, ts, te): return [(maschine_r(px, ts, b, rv, zz, em, rr, z, 0, 1, 1, te)[:, 0] - 0.5) * 2 for b, rv, zz, (em, rr), z in GRID]
def perm(px, ts, rng):
    dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000; bl = np.split(dp, np.flatnonzero(np.diff(mi)) + 1); rng.shuffle(bl)
    return np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
def alle(idx, seed):
    rng = np.random.default_rng(seed); return [tag_grid(perm(px, ts, rng) if k in idx else px, ts, te) for k, (tg, px, ts, te) in enumerate(DATA)]
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def beste(G, idx):
    b = (0.0, -1)
    for c in range(len(GRID)):
        v = np.concatenate([G[d][c] for d in idx])
        if len(v) >= len(idx): b = max(b, (pf(v), c))
    return b
def wf(G, mon):
    um = sorted(set(mon)); v = []; w = []
    for i in range(3, len(um)):
        tr = [d for d, m in enumerate(mon) if m in um[i - 3:i]]; c = beste(G, tr)[1]; w.append(c)
        if c >= 0: v += [x for d, m in enumerate(mon) if m == um[i] for x in G[d][c]]
    return pf(v), np.array(v), w
def job(a):
    art, seed, idx = a; G = alle(set(idx), seed); return beste(G, idx)[0] if art == "IS" else wf(G, MON)[0]
def nm(c): b, rv, zz, (em, rr), z = GRID[c]; return f"R{b} Umkehr{rv}x Sw{zz} {'1T' if em == 0 else '3St'} Z{z}"
def cp_map(pool, args, ordner):
    # Zwischenspeicher je Zufallslauf (Container-Neustarts): fertige Laeufe aus Datei, nur der Rest wird gerechnet
    os.makedirs(ordner, exist_ok=True); f = lambda a: f"{ordner}/{a[0]}_{a[1]}.npy"
    offen = [a for a in args if not os.path.exists(f(a))]; print(f"  {ordner}: {len(args) - len(offen)} aus Speicher, {len(offen)} offen", flush=True)
    for a, r in zip(offen, pool.imap(job, offen)): np.save(f(a), np.array(r))
    return np.array([float(np.load(f(a))) for a in args])
if __name__ == "__main__":
    import multiprocessing as mp
    pd.set_option("display.width", 400); pd.set_option("display.max_columns", 30); ERG = []
    for sn in ("NY-Vormittag", "NY-Nachmittag"):   # Nutzer: kein London/Asien, bis ausdruecklich gewuenscht
        t0 = time.time(); DATA.clear(); DATA.extend((tg, px, ts, te) for tg, px, ts, sz, sg, ts0, te, vor in tage(sn)); MON = [d[0][:7] for d in DATA]
        nL = int(len(DATA) * 2 / 3); L = list(range(nL)); um = sorted(set(MON)); nach = [d for d, m in enumerate(MON) if m not in um[:3]]
        G = alle(set(), 0)
        M = []
        for c, (b, rv, zz, (em, rr), z) in enumerate(GRID):
            vL = np.concatenate([G[d][c] for d in L]); vT = np.concatenate([G[d][c] for d in range(nL, len(DATA))])
            M.append(dict(Renko=b, Umkehr=rv, PF_L=pf(vL), PF_T=pf(vT), TpT=len(vL) / nL))
        M = pd.DataFrame(M)
        print(f"\n=== {sn}: Matrix Median-PF Lernen | Test (Zeilen Steingroesse in Ticks, Spalten Umkehr-Faktor) ===")
        P = M.groupby(["Renko", "Umkehr"]).agg(L=("PF_L", "median"), T=("PF_T", "median"), n=("TpT", "median")); P["x"] = P.L.map("{:.2f}".format) + "|" + P["T"].map("{:.2f}".format) + f" " + P.n.map("({:.0f}/T)".format)
        print(P.x.unstack().to_string(), flush=True)
        pis, cis = beste(G, L); pwf, vwf, w = wf(G, MON)
        with mp.Pool(4) as pool:
            p_is = cp_map(pool, [("IS", 100 + k, L) for k in range(100)], f"nacht/r381_perm/{sn}"); pv = (np.sum(p_is >= pis) + 1) / 101
            p_wf = cp_map(pool, [("WF", 900 + k, nach) for k in range(100)], f"nacht/r381_perm/{sn}") if pv < 0.05 else np.array([])
        pvw = (np.sum(p_wf >= pwf) + 1) / (len(p_wf) + 1) if len(p_wf) else np.nan
        ERG.append(dict(Sitzung=sn, IS_beste=nm(cis), IS_PF=round(pis, 3), IS_Zufall_Median=round(np.median(p_is), 3), IS_p=round(pv, 3), WF_PF=round(pwf, 3),
                        WF_Trades_Tag=round(len(vwf) / len(nach), 1), WF_Winrate=f"{(vwf > 0).mean():.0%}", WF_PnL_Tag=round(vwf.sum() / len(nach), 1), WF_p=round(pvw, 3) if len(p_wf) else "-",
                        Bestanden="JA" if (pv < 0.01 and len(p_wf) and pvw < 0.05) else ("knapp" if (pv < 0.05 and len(p_wf) and pvw < 0.10) else "nein"),
                        WF_Wahl=" | ".join(nm(c) for c in w if c >= 0), Minuten=round((time.time() - t0) / 60, 1)))
        print(pd.DataFrame(ERG[-1:]).T.to_string(header=False), flush=True)
        pd.DataFrame(ERG).to_csv("nacht/r381_umkehr.csv", index=False)
    print("\n=== Zusammenfassung ==="); print(pd.DataFrame(ERG).drop(columns=["WF_Wahl"]).to_string(index=False))
