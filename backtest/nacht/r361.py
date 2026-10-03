# Runde 361: RENKO-6-SYSTEM (r360) mit RICHTUNGSFILTERN, Trade-Zahl soll hoch bleiben (Nutzer). Nur MNQ-Ticks, alle Sitzungen.
# Filter (je Tick bekannt, nur Vergangenheit): EMA21 auf 1m-Schluessen, EMA50 auf 5m-Schluessen, Sitzungs-VWAP, kumuliertes Delta seit Sitzungsbeginn, Delta der letzten 5 Min,
# 60m-Trend (Plan-Trendwert >= 3), Kombinationen. Positiv -> nur Long, negativ -> nur Short. Je Variante auch Brutto-Punkte je Trade (vor Gebuehr+Schlupf) = Abstand zur Kostenschwelle 1,74 Pkt.
import sys, glob, os, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
import markt, bib
d1 = markt.lade("MNQ"); TTm = pd.Series(bib.trend_minute("MNQ").reindex(d1.t + 60).fillna(0).to_numpy(), index=(d1.t + 60).to_numpy()); TTm = TTm[~TTm.index.duplicated()]
@numba.njit
def system_f(px, ts, box_t, rev, trendfilter, filt, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I)
    o_d = np.empty(nb + 5, np.int64); o_p = np.empty(nb + 5); k = 0
    sh = np.nan; sl_ = np.nan; trend = 0; prev = 0; topg = -1e18; botr = 1e18; pos = 0; e = 0.0; stp = 0.0; j = 0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            hit = (pos == 1 and p <= stp) or (pos == -1 and p >= stp)
            if hit or ts[i] >= t_ende:
                x = (min(p, stp) if pos == 1 else max(p, stp)) if hit else p
                o_d[k] = pos; o_p[k] = (x - e) * pos; k += 1; pos = 0        # Brutto OHNE Schlupf (Schlupf+Gebuehr spaeter)
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]
            if prev == 1 and d == -1: sh = topg
            if prev == -1 and d == 1: sl_ = botr
            if d == 1: topg = p if prev != 1 else max(topg, p)
            else: botr = p if prev != -1 else min(botr, p)
            if d == 1 and not np.isnan(sh) and p > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and p < sl_: trend = -1
            if pos != 0 and d == -pos:
                o_d[k] = pos; o_p[k] = (p - e) * pos; k += 1; pos = 0
            if pos == 0 and prev == -d and prev != 0:
                ok = (trend == d) if trendfilter else True
                if ok and (filt[i] == d or filt[i] == 2):
                    pos = d; e = p; stp = (WL[j] - TK) if d == 1 else (WH[j] + TK)
                    if (e - stp) * d < TK: stp = e - d * TK
            prev = d; j += 1
    return o_d[:k], o_p[:k]
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
FILTER = ["kein Filter", "EMA21 1m", "EMA50 5m", "VWAP Sitzung", "Kum. Delta Sitzung", "Delta 5 Min", "60m-Trend", "VWAP + Kum. Delta", "EMA21 + VWAP", "EMA21 + VWAP + Kum. Delta"]
CH = [(6, 1), (6, 2), (12, 2)]
rows = []; t0 = time.time()
def ema_tick(ts, px, schritt_ms, n):
    k = ts // schritt_ms; s = pd.Series(px).groupby(k).last(); e = s.ewm(span=n, adjust=False).mean().shift(1)     # nur fertige Kerzen
    return e.reindex(k).to_numpy()
for sn, (ordner, m0, m1, ab) in SITZ.items():
    TR = {}; tage = []
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "size", "side", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        tage.append(tg); px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64); z = x["size"].to_numpy(float); sg = np.where(x.side.to_numpy() == "B", 1.0, -1.0)
        e21 = ema_tick(ts, px, 60000, 21); e50 = ema_tick(ts, px, 300000, 50); vw = np.cumsum(px * z) / np.cumsum(z); cd = np.cumsum(z * sg)
        sec = ts // 1000; d5 = pd.Series(z * sg).groupby(sec).sum(); d5 = d5.rolling(300, min_periods=1).sum() if False else None
        cdt = pd.Series(cd, index=ts); d5v = cd - np.interp(ts - 300000, ts, cd, left=0.0)
        trv = TTm.reindex((ts // 60000) * 60).fillna(0).to_numpy(); tr60 = np.where(trv >= 3, 1, np.where(trv <= -3, -1, 0))
        sgn = lambda a: np.where(np.isnan(a), 0, np.sign(a)).astype(np.int64)
        F = {"kein Filter": np.full(len(px), 2, np.int64), "EMA21 1m": sgn(px - e21), "EMA50 5m": sgn(px - e50), "VWAP Sitzung": sgn(px - vw), "Kum. Delta Sitzung": sgn(cd), "Delta 5 Min": sgn(d5v),
             "60m-Trend": tr60.astype(np.int64)}
        both = lambda a, b: np.where(a == b, a, 0).astype(np.int64)
        F["VWAP + Kum. Delta"] = both(F["VWAP Sitzung"], F["Kum. Delta Sitzung"]); F["EMA21 + VWAP"] = both(F["EMA21 1m"], F["VWAP Sitzung"]); F["EMA21 + VWAP + Kum. Delta"] = both(F["EMA21 + VWAP"], F["Kum. Delta Sitzung"])
        for b, rev in CH:
            for tf in (True, False):
                for fn in FILTER:
                    d_, p_ = system_f(px, ts, b, rev, tf, F[fn], ts1 - 60000)
                    TR.setdefault((b, rev, tf, fn), []).extend([(tg, pp, int(dd)) for pp, dd in zip(p_, d_)])
    grenze = tage[int(len(tage) * 2 / 3)]
    for (b, rev, tf, fn), l in TR.items():
        if len(l) < 20: continue
        g = np.array([u for _, u, _ in l]); v = (g - 2 * TK - 1.24) * 2; dt = [t for t, _, _ in l]; Lm = np.array([t < grenze for t in dt])
        zz = kennzahlen(v, dt, tage, f"{sn} | Renko {b} Umkehr {rev} | {'BOS/CHoCH' if tf else 'ohne BOS'} | Filter: {fn}")
        zz.update(Sitzung=sn, Box=b, Umkehr=rev, BOS=tf, Filter=fn, Brutto_Pkt_vor_Kosten=round(g.mean(), 3), PF_Lernen=round(v[Lm & (v > 0)].sum() / max(-v[Lm & (v <= 0)].sum(), 1e-9), 2),
                  PF_Test=round(v[~Lm & (v > 0)].sum() / max(-v[~Lm & (v <= 0)].sum(), 1e-9), 2), PF_ohne_Kosten=round(g[g > 0].sum() / max(-g[g <= 0].sum(), 1e-9), 2))
        rows.append(zz)
    print(sn, len(tage), "Tage", f"{time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r361_renko_filter.csv", index=False)
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 300)
for (b, rev), g in R.groupby(["Box", "Umkehr"]):
    print(f"\n######## Renko {b}, Umkehr {rev}: je Filter (Median ueber Sitzungen) - Trades/Tag | Winrate | PF nach Kosten | PF ohne Kosten | Brutto-Pkt je Trade (Kosten = 1,74)")
    t = g.groupby(["BOS", "Filter"]).agg(Trades_Tag=("Trades_je_Tag", "median"), Winrate=("Winrate", lambda s: s.str.rstrip("%").astype(float).median()), PF=("Profitfaktor", "median"),
                                          PF_ohne_Kosten=("PF_ohne_Kosten", "median"), Brutto_Pkt=("Brutto_Pkt_vor_Kosten", "median"), PnL_Tag=("PnL_je_Tag", "median"))
    print(t.round(3).to_string())
print("\nBeste 10 nach Brutto-Pkt je Trade:"); print(R.sort_values("Brutto_Pkt_vor_Kosten", ascending=False).head(10)[["Strategie", "Trades_je_Tag", "Winrate", "Profitfaktor", "PF_ohne_Kosten", "Brutto_Pkt_vor_Kosten", "PF_Lernen", "PF_Test", "PnL_je_Tag"]].to_string(index=False))
