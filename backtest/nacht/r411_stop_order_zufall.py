# Runde 411: Zufallstest fuer den Stop-Order-Ansatz mit Versatz (r410 korrigiert). 24 Varianten: Box 10/12/15, L 5/10, Versatz +0,5/+1 Box, Stop 3 Steine, BE 5,
#   ganzer Tag | Asien+London. In-Sample (erste 2/3 der Tage): beste Variante vs beste auf Zufallskursen (1-Min-Bloecke je Tag umgeordnet), N=100, Zwischenspeicher.
import sys; _s = open("nacht/r410_stop_order_raster.py").read(); exec(_s[:_s.rindex('\nif __name__')])
GRID = [(bx, L, off, 3.0, al) for bx in (10.0, 12.0, 15.0) for L in (5, 10) for off in (0.5, 1.0) for al in (False, True)]
def gname(g): return f"Box {g[0]:g} L{g[1]} Versatz +{g[2]:g} Stop {g[3]:g} {'Asien+London' if g[4] else 'ganzer Tag'}"
def lauf(tage_px, tage_mi, d0s):
    px = np.concatenate([p.astype(np.float64) * TK for p in tage_px]); am = np.concatenate([m.astype(np.int64) + d * 1440 for m, d in zip(tage_mi, d0s)])
    return [stop_raster(px, am, *g)[0] * 2 - 1.0 for g in GRID]
TP, TM, TD = [], [], []
def job(seed):
    rng = np.random.default_rng(seed)
    return [pf(v) for v in lauf([perm(p, m, rng) for p, m in zip(TP[:NL], TM[:NL])], TM[:NL], TD[:NL])]
if __name__ == "__main__":
    Z = pd.Timestamp("2026-01-02")
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r is None: continue
        TP.append(r[0]); TM.append(r[1]); TD.append((pd.Timestamp(tg) - Z).days)
    NL = int(len(TP) * 2 / 3); print("Tage", len(TP), "| Lernen", NL, flush=True)
    VL = lauf(TP[:NL], TM[:NL], TD[:NL]); VT = lauf(TP[NL:], TM[NL:], TD[NL:])
    PP = perm_mit_speicher(job, 100, "nacht/r411_perm", 3)
    rows = []
    for c, g in enumerate(GRID):
        rows.append(dict(Variante=gname(g), Trades_Tag=round((len(VL[c]) + len(VT[c])) / len(TP), 1), PF_L=round(pf(VL[c]), 3), Zufall=round(np.median(PP[:, c]), 3),
                         p=round((np.sum(PP[:, c] >= pf(VL[c])) + 1) / 101, 3), PF_T=round(pf(VT[c]), 3), PnL_Tag=round((VL[c].sum() + VT[c].sum()) / len(TP), 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r411_stop_order_zufall.csv", index=False); pd.set_option("display.width", 250)
    print(R.sort_values("PF_L", ascending=False).to_string(index=False))
    bL = int(np.argmax(R.PF_L.values)); p_opt = (np.sum(PP.max(axis=1) >= R.PF_L[bL]) + 1) / 101
    print(f"\nOPTIMIERT: {R.Variante[bL]} PF_L {R.PF_L[bL]} PF_T {R.PF_T[bL]} -> p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP.max(axis=1)):.3f}) {'BESTANDEN' if p_opt < 0.01 and R.PF_T[bL] > 1 else 'nicht bestanden'}", flush=True)
