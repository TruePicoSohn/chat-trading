# Runde 376: Pruefung nach dem Video (Timothy Masters / neurotrader): 4 Schritte.
#  1) In-Sample-Guete  2) In-Sample-Monte-Carlo-Permutationstest (MCPT)  3) rollierender Walk-Forward  4) Walk-Forward-Permutationstest
# Strategie-Familie = Renko-Limit-Ruecksetzer (r367-r370): Steine 20/24/28/32, Swing 5/6, Einstieg 1 Tick / 3 Steine, Ziel 2/3/4 Steine, Stop unter Swing (48 Varianten).
# Optimierung = beste Variante nach PF (netto, Lucid-Kosten). Permutation: je Tag die 1-Minuten-Bloecke der Tick-Kursaenderungen zufaellig umordnen
#   (Start, Ende, Verteilung und Mikrostruktur innerhalb der Minute bleiben; Trends/Muster ueber Minuten werden zerstoert). Zeitstempel bleiben.
# Walk-Forward: Training = letzte 3 Monate, Neu-Optimierung monatlich, gehandelt wird der Folgemonat. WF-Permutation: nur Tage nach dem ersten Trainingsfenster permutiert.
import sys, itertools; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
GRID = list(itertools.product((20, 24, 28, 32), (5, 6), ((0, 0.0), (2, 3.0)), (2, 3, 4)))
N_IS = {"Asien": 400, "London": 400, "NY-Nachmittag": 200, "NY-Vormittag": 150}
N_WF = {"Asien": 200, "London": 200, "NY-Nachmittag": 120, "NY-Vormittag": 100}
DATA = []
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9) if len(v) else 0.0
def tag_grid(px, ts, te):
    return [(maschine(px, ts, b, zz, em, rr, z, 0, 1, 1, te)[:, 0] - 0.5) * 2 for (b, zz, (em, rr), z) in GRID]
def perm(px, ts, rng):
    dp = np.diff(px); mi = (ts[1:] - ts[0]) // 60000; grenzen = np.flatnonzero(np.diff(mi)) + 1
    bl = np.split(dp, grenzen); rng.shuffle(bl); return np.concatenate([[px[0]], px[0] + np.cumsum(np.concatenate(bl))])
def alle_tage(idx_perm, seed):
    rng = np.random.default_rng(seed); out = []
    for k, (tg, px, ts, te) in enumerate(DATA):
        p = perm(px, ts, rng) if k in idx_perm else px
        out.append(tag_grid(p, ts, te))
    return out
def bester_pf(G, tage_idx):
    return max(pf(np.concatenate([G[d][c] for d in tage_idx])) for c in range(len(GRID)))
def walk_forward(G, monate):
    um = sorted(set(monate)); v = []; wahl = []
    for i in range(3, len(um)):
        tr = [d for d, m in enumerate(monate) if m in um[i - 3:i]]; te_ = [d for d, m in enumerate(monate) if m == um[i]]
        c = int(np.argmax([pf(np.concatenate([G[d][c] for d in tr])) for c in range(len(GRID))])); wahl.append(c)
        v += [x for d in te_ for x in G[d][c]]
    return pf(v), np.array(v), wahl
def job(arg):
    art, seed, idx = arg
    G = alle_tage(set(idx), seed)
    if art == "IS": return bester_pf(G, idx)
    return walk_forward(G, MONATE)[0]
if __name__ == "__main__":
    import multiprocessing as mp, time
    pd.set_option("display.width", 300)
    ERG = []
    for sn in ("Asien", "London", "NY-Nachmittag", "NY-Vormittag"):
        t0 = time.time(); DATA.clear(); DATA.extend((tg, px, ts, te) for tg, px, ts, sz, sg, ts0, te, vor in tage(sn))
        MONATE = [tg[:7] for tg, *_ in DATA]; nL = int(len(DATA) * 2 / 3); L_idx = list(range(nL))
        G = alle_tage(set(), 0)
        # 1) In-Sample
        real_is = bester_pf(G, L_idx); c_is = int(np.argmax([pf(np.concatenate([G[d][c] for d in L_idx])) for c in range(len(GRID))]))
        v_is = np.concatenate([G[d][c_is] for d in L_idx])
        # 3) Walk-Forward
        real_wf, v_wf, wahl = walk_forward(G, MONATE)
        um = sorted(set(MONATE)); erste = [d for d, m in enumerate(MONATE) if m not in um[:3]]
        with mp.Pool(4) as pool:
            p_is = pool.map(job, [("IS", 1000 + k, L_idx) for k in range(N_IS[sn])])
            p_wf = pool.map(job, [("WF", 5000 + k, erste) for k in range(N_WF[sn])])
        p_is = np.array(p_is); p_wf = np.array(p_wf)
        pv_is = (np.sum(p_is >= real_is) + 1) / (len(p_is) + 1); pv_wf = (np.sum(p_wf >= real_wf) + 1) / (len(p_wf) + 1)
        b, zz, (em, rr), z = GRID[c_is]
        ERG.append(dict(Sitzung=sn, Tage=len(DATA), IS_Zeitraum=f"{DATA[0][0]}..{DATA[nL - 1][0]}", IS_beste=f"R{b} Sw{zz} {'1 Tick' if em == 0 else '3 Steine'} Z{z}", IS_PF=round(real_is, 3),
                        IS_Trades_Tag=round(len(v_is) / nL, 1), IS_Perm_Median=round(np.median(p_is), 3), IS_Perm_95=round(np.quantile(p_is, 0.95), 3), IS_p=round(pv_is, 4),
                        WF_Zeitraum=f"{um[3]}..{um[-1]}", WF_PF=round(real_wf, 3), WF_Trades_Tag=round(len(v_wf) / len(erste), 1), WF_Winrate=f"{(v_wf > 0).mean():.0%}", WF_PnL_Tag=round(v_wf.sum() / len(erste), 1),
                        WF_Perm_Median=round(np.median(p_wf), 3), WF_Perm_95=round(np.quantile(p_wf, 0.95), 3), WF_p=round(pv_wf, 4),
                        WF_Wahl=" ".join(f"R{GRID[c][0]}/Z{GRID[c][3]}" for c in wahl), Minuten=round((time.time() - t0) / 60, 1)))
        print(pd.DataFrame(ERG[-1:]).T.to_string(header=False), flush=True)
        np.savez(f"nacht/r370_daten/r376_{sn}.npz", p_is=p_is, p_wf=p_wf, real_is=real_is, real_wf=real_wf)
    E = pd.DataFrame(ERG); E.to_csv("nacht/r376_permutation.csv", index=False)
    print("\n=== Zusammenfassung ==="); print(E.drop(columns=["WF_Wahl"]).to_string(index=False))
