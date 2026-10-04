# Runde 401 (Nutzer: "ich will jede CHoCH nehmen, alle Zeiten, mind. 20 Trades am Tag"): alle Einstellungen mit vielen Trades, ECHTE Fuellung, ganzer Tag 18-16.
#   Basis 1 = Renko aus 1-Min-Schluss (TradingView), Basis 0 = Renko auf Ticks (Einstieg sofort beim Kreuzen der Steingrenze). Jeder CHoCH wird gehandelt (Wende).
#   Ausstieg: kein Stop + BE nach 5 Steinen (Nutzer) | Stop 2 Steine + BE 5. Lucid-Kosten (1 $ je Runde + 1 Tick Schlupf), 1 MNQ, 189 Tage, Lernen 2/3 / Test 1/3.
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.rindex('\nif __name__')])
GRID = [(ba, bx, L, sl) for ba in (1, 0) for bx in (2.0, 3.0, 4.0, 5.0) for L in (2, 3, 5) for sl in (2, 1)]
if __name__ == "__main__":
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]; r = lade_tag(tg)
        if r: DATA.append((tg, *r))
    NL = int(len(DATA) * 2 / 3); T = len(DATA); print("Tage", T, flush=True)
    rows = []
    for ba, bx, L, sl in GRID:
        vL, vT = [], []
        for k, (tg, pxi, mi) in enumerate(DATA):
            r, m = choch_handel2(pxi.astype(np.float64) * TK, mi, ba, bx, L, sl, 5, -360, 960); (vL if k < NL else vT).append((r - GEB) * 2)
        vL = np.concatenate(vL); vT = np.concatenate(vT); v = np.r_[vL, vT]
        rows.append(dict(Renko="1-Min-Close (TV)" if ba else "Ticks (sofort)", Box=bx, Laenge=L, Ausstieg="kein Stop+BE5" if sl == 2 else "Stop2+BE5", Trades_Tag=round(len(v) / T, 1),
                         WR=f"{(v > 0).mean():.0%}", PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), PnL_Tag=round(v.sum() / T, 1)))
        print(rows[-1], flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r401_20trades.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    print("\nNUR Varianten mit >= 20 Trades/Tag, sortiert nach PF:"); print(R[R.Trades_Tag >= 20].sort_values("PF", ascending=False).to_string(index=False))
    print(f"\nVarianten >= 20 Trades/Tag: {(R.Trades_Tag >= 20).sum()} | davon PF > 1: {((R.Trades_Tag >= 20) & (R.PF > 1)).sum()} | davon PF_L>1 UND PF_T>1: {((R.Trades_Tag >= 20) & (R.PF_L > 1) & (R.PF_T > 1)).sum()}")
