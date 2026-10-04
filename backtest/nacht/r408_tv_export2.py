# Runde 408 (Nutzer: "finde heraus, wie du handeln musst, um diese Ergebnisse zu bekommen"): 2. TradingView-Export (Jan-Aug 2026, 1431 Trades, PF 2,79).
#   Aus dem Export abgelesen: Box 10 Pkt (Verluste ~ -20 Pkt = Stop 2 Steine), Steine auf Zehnern verankert, BE 5, Ziel Gegen-CHoCH.
#   Nachbau mit echten Ticks, durchgehend (Asien/London/NY), je Laenge L: TradingView-Fuellung (Steinpreis) vs ECHTE Fuellung. Abgleich der Einstiege (Zeit/Richtung/Preis).
import sys; _s = open("nacht/r398_tv_export_pruefung.py").read(); exec(_s[:_s.rindex('\nif __name__')])
if __name__ == "__main__":
    tv = pd.read_csv("nacht/tv_export/tv_trades_2026-10-05_aufbereitet.csv", parse_dates=["zeit"])
    Z = pd.Timestamp("2026-01-02"); P_, M_, tage = [], [], []
    for f in sorted(glob.glob(P + "trades_london/*.parquet")):
        tg = os.path.basename(f)[:10]
        if tg > "2026-08-31": break
        r = lade_tag(tg)
        if r is None: continue
        pxi, mi = r; d0 = (pd.Timestamp(tg) - Z).days; P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440); tage.append(tg)
    px = np.concatenate(P_); am = np.concatenate(M_)
    tv = tv[(tv.zeit >= pd.Timestamp(tage[0]) - pd.Timedelta(hours=6)) & (tv.zeit < pd.Timestamp(tage[-1]) + pd.Timedelta(hours=16))]
    pt = tv.pkt * 2 - 1.0
    print(f"Tage {len(tage)} | TV-Export im gleichen Zeitraum: {len(tv)} Trades, WR {(pt > 0).mean():.0%}, PF {pt[pt > 0].sum() / -pt[pt <= 0].sum():.2f}, {tv.pkt.mean():+.2f} Pkt/Trade, Summe 1 MNQ {pt.sum():+.0f} $", flush=True)
    for L in (5, 10, 20, 50):
        A = sim(px, am, 10.0, L, 5.0, True); E = sim(px, am, 10.0, L, 5.0, False)
        res = []
        for nm, X in (("TV-Fuellung", A), ("ECHT", E)):
            pk = (X[:, 3] - X[:, 2]) * X[:, 1]; pp = pk * 2 - 1.0
            res.append(f"{nm}: {len(X)} Trades WR {(pp > 0).mean():.0%} PF {pp[pp > 0].sum() / -pp[pp <= 0].sum():.2f} {pk.mean():+.2f} Pkt/Trade Summe {pp.sum():+.0f} $")
        nb_ = pd.DataFrame({"zeit": [Z + pd.Timedelta(minutes=int(m)) for m in A[:, 0]], "dir": A[:, 1].astype(int), "ein": A[:, 2]})
        best = None
        for off in (0, 60, -60):
            hit = 0; ex = 0
            z2 = nb_.zeit + pd.Timedelta(minutes=off)
            for _, r in tv.iterrows():
                q = (abs((z2 - r.zeit).dt.total_seconds()) <= 60) & (nb_.dir == r.dir)
                if q.any(): hit += 1; ex += int((abs(nb_.ein[q] - r.ein) < 0.01).any())
            if best is None or hit > best[1]: best = (off, hit, ex)
        print(f"L{L}: {' | '.join(res)} | Abgleich (Zeitversatz {best[0]} min): {best[1]}/{len(tv)} Einstiege gefunden, {best[2]} exakt gleicher Preis", flush=True)
