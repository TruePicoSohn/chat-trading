# Runde 407: Nutzer-Trendregel (N gleichfarbige Kerzen -> rein, N Gegenkerzen -> Wende) NUR Asien + London (18:00-9:30 NY), glatt um 9:30 (NY ausgelassen, weil r404/r406 dort durchweg < 1).
#   Renko 1-Min-Close (TradingView) 8-20 Pkt, Tick-Renko 8-20 Pkt, Zeit-Kerzen 3/5 Min; N 3/4/5. ECHTE Fuellung, Lucid-Kosten, 1 MNQ.
#   Pruefung: Lernen 2/3 / Test 1/3, In-Sample-Zufallstest N=100 (beste aller Varianten vs beste auf Zufallskursen), Kennzahlen.
import sys; _s = open("nacht/r406_n_kerzen_trend.py").read(); exec(_s[:_s.rindex('\nif __name__')])
ENDE = 570
@numba.njit
def bis_ende(px, mi):
    n = 0
    while n < len(mi) and mi[n] < ENDE: n += 1
    return n
GRID = [("Renko 1-Min-Close (TV)", 1, bx, n) for bx in (8.0, 10.0, 12.0, 15.0, 20.0) for n in (3, 4, 5)] + \
       [("Renko Ticks", 0, bx, n) for bx in (8.0, 10.0, 15.0, 20.0) for n in (3, 4, 5)] + \
       [(f"Zeit-Kerzen {tf} Min", -1, tf, n) for tf in (3, 5) for n in (3, 4, 5)]
def gname(g): return f"{g[0]} {'' if g[1] == -1 else f'{g[2]:g} Pkt '}N={g[3]}"
def grid_tag(pxi, mi):
    n = bis_ende(pxi, mi); px = pxi[:n].astype(np.float64) * TK; m = mi[:n]; out = []
    for nm, ba, bx, nn in GRID:
        r, e = zeitkerzen(px, m, int(bx), nn) if ba == -1 else farbwechsel_em(px, m, ba, bx, nn); out.append((r - GEB) * 2)
    return out
def job(seed):
    rng = np.random.default_rng(seed); G = [grid_tag(perm(px, mi, rng), mi) for tg, px, mi in DATA[:NL]]
    return [pf(np.concatenate([g[c] for g in G])) for c in range(len(GRID))]
if __name__ == "__main__":
    from metriken import kennzahlen
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    T = len(DATA); NL = int(T * 2 / 3); print("Tage", T, "| Lernen bis", DATA[NL - 1][0], "| Varianten", len(GRID), flush=True)
    G = [grid_tag(px, mi) for tg, px, mi in DATA]
    PP = perm_mit_speicher(job, 100, "nacht/r407_perm", 2)
    rows = []
    for c, g in enumerate(GRID):
        vL = np.concatenate([x[c] for x in G[:NL]]); vT = np.concatenate([x[c] for x in G[NL:]]); v = np.r_[vL, vT]
        rows.append(dict(Variante=gname(g), Trades_Tag=round(len(v) / T, 1), WR=f"{(v > 0).mean():.0%}", PF_L=round(pf(vL), 3), Zufall=round(np.median(PP[:, c]), 3),
                         p=round((np.sum(PP[:, c] >= pf(vL)) + 1) / 101, 3), PF_T=round(pf(vT), 3), PF=round(pf(v), 3), PnL_Tag=round(v.sum() / T, 1)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r407_asien_london.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    print(R.sort_values("PF_L", ascending=False).to_string(index=False))
    bL = int(np.argmax(R.PF_L.values)); p_opt = (np.sum(PP.max(axis=1) >= R.PF_L[bL]) + 1) / 101
    print(f"\nOPTIMIERT: {R.Variante[bL]} PF_L {R.PF_L[bL]} PF_T {R.PF_T[bL]} {R.Trades_Tag[bL]}/Tag -> p {p_opt:.3f} (Zufall-Bestwert Median {np.median(PP.max(axis=1)):.3f}) {'BESTANDEN' if p_opt < 0.01 and R.PF_T[bL] > 1 else 'nicht bestanden'}")
    print(f"Varianten PF_L>1 UND PF_T>1: {((R.PF_L > 1) & (R.PF_T > 1)).sum()} von {len(R)} | Einzel-p < 0,05: {(R.p < 0.05).sum()}")
    K = []
    for c in sorted({bL, GRID.index(("Renko 1-Min-Close (TV)", 1, 10.0, 4))}):
        v = []; dd = []
        for (tg, *_), x in zip(DATA, G): v += list(x[c]); dd += [tg] * len(x[c])
        K.append(kennzahlen(v, dd, [d[0] for d in DATA], gname(GRID[c]) + " Asien+London"))
    print(); print(pd.DataFrame(K).to_string(index=False), flush=True)
