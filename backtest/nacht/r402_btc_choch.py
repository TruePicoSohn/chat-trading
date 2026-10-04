# Runde 402 (Nutzer: "kannst auch auf BTC testen"): LuxAlgo-CHoCH auf Renko fuer BTC, jeder CHoCH (Wende), echte Fuellung, 24/7.
#   Kurse: Binance BTCUSDT aggTrades (folgt dem Vantage-CFD), auf 1 $ gerundet. Tag = NY-Kalendertag 0-24 Uhr, auch Wochenende.
#   Renko aus 1-Min-Schluss (TradingView) und auf Ticks; Box 20/30/50/100 $; Laenge 5/10; Ausstieg kein Stop+BE5 | Stop2+BE5.
#   Kosten je Trade (1 BTC): Vantage-Spread 20 $ + 1 $ Schlupf je Market-/Stop-Order (in der Maschine). Lernen 2/3 / Test 1/3.
import sys; _s = open("nacht/r392.py").read(); exec(_s[:_s.rindex('\nif __name__')])
TK = 1.0                                   # BTC: 1 $ Schlupf je Order (vor dem ersten Numba-Aufruf gesetzt -> wird so kompiliert)
SPREAD = 20.0
def btc_tage():
    fs = {os.path.basename(f)[:10]: f for f in glob.glob("daten/ticks_BTCUSDT/*.parquet")}
    for tg in sorted(fs):
        nxt = str((pd.Timestamp(tg) + pd.Timedelta(days=1)).date())
        if nxt not in fs: continue
        x = pd.concat([pd.read_parquet(fs[tg], columns=["price", "t"]), pd.read_parquet(fs[nxt], columns=["price", "t"])])
        d0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
        x = x[(x.t >= d0) & (x.t < d0 + 1440 * 60000)]
        p = np.round(x.price.to_numpy(float)); m = ((x.t.to_numpy(np.int64) - d0) // 60000).astype(np.int16)
        k = np.r_[True, p[1:] != p[:-1]]
        if k.sum() > 5000: yield tg, p[k], m[k]
BSITZ = {"ganzer Tag": (0, 1440), "Asien 18-24": (1080, 1440), "London 0-9:30": (0, 570), "NY 9:30-16": (570, 960), "16-18": (960, 1080)}
GRID = [(ba, bx, L, sl) for ba in (1, 0) for bx in (20.0, 30.0, 50.0, 100.0) for L in (5, 10) for sl in (2, 1)]
if __name__ == "__main__":
    D = list(btc_tage()); T = len(D); NL = int(T * 2 / 3); print("BTC-Tage", T, D[0][0], "..", D[-1][0], "| Lernen bis", D[NL - 1][0], flush=True)
    rows = []
    for ba, bx, L, sl in GRID:
        res = [choch_handel2(p, m, ba, bx, L, sl, 5, 0, 1440) for tg, p, m in D]
        vL = np.concatenate([r[0] for r in res[:NL]]) - SPREAD; vT = np.concatenate([r[0] for r in res[NL:]]) - SPREAD
        v = np.r_[vL, vT]; em = np.concatenate([r[1] for r in res])
        row = dict(Renko="1-Min-Close (TV)" if ba else "Ticks (sofort)", Box=f"{bx:g} $", Laenge=L, Ausstieg="kein Stop+BE5" if sl == 2 else "Stop2+BE5",
                   Trades_Tag=round(len(v) / T, 1), WR=f"{(v > 0).mean():.0%}", PF_L=round(pf(vL), 2), PF_T=round(pf(vT), 2), PF=round(pf(v), 2), PnL_Tag_1BTC=round(v.sum() / T, 1),
                   PF_ohne_Spread=round(pf(v + SPREAD), 2))
        for sn, (a, z) in BSITZ.items():
            if sn == "ganzer Tag": continue
            w = v[(em >= a) & (em < z)]; row[f"PF {sn}"] = round(pf(w), 2)
        rows.append(row); print(row, flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r402_btc_choch.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 100)
    print("\nBTC, sortiert nach PF gesamt:"); print(R.sort_values("PF", ascending=False).to_string(index=False))
    print(f"\nVarianten PF > 1: {(R.PF > 1).sum()} von {len(R)} | PF_L > 1 UND PF_T > 1: {((R.PF_L > 1) & (R.PF_T > 1)).sum()} | mit >= 20 Trades/Tag: {(R.Trades_Tag >= 20).sum()}")
