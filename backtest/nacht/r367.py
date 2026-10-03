# Runde 367: Renko-Trend (Zickzack-Swings, BOS/CHoCH) + LIMIT-Einstieg im Ruecksetzer (spart Spread), Limit-Ziel, Stop fest oder unter Swing-Tief, raus beim CHoCH.
# Steine fest (6/12/24/48 Ticks) oder ADAPTIV: q x Median der 1-Min-Spanne des VORTAGS (kein Blick in die Zukunft).
# Kosten: Lucid 1 $ je Runde = 0,5 Pkt; Stop-/Markt-Ausstieg 1 Tick Schlupf; Limit-Einstieg/-Ziel ohne Schlupf, Fuellung 'durch' (1 Tick durch) oder 'Beruehrung'.
import sys, glob, os, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
@numba.njit
def pullback(px, ts, box_t, rev, zz, x_st, t_st, s_st, durch, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I); out = np.empty(nb + 5); k = 0
    trend = 0; prev = 0; pos = 0; e = 0.0; stp = 0.0; tgt = 0.0; lim = np.nan; ld = 0; j = 0; hoch = -1e18; tief = 1e18; sh = np.nan; sl_ = np.nan
    f = TK if durch else 0.0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - pos * TK - e) * pos; k += 1; pos = 0
            elif (pos == 1 and p >= tgt + f) or (pos == -1 and p <= tgt - f): out[k] = (tgt - e) * pos; k += 1; pos = 0
            elif ts[i] >= t_ende: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0
        elif not np.isnan(lim) and ts[i] < t_ende:
            if (ld == 1 and p <= lim - f) or (ld == -1 and p >= lim + f):
                pos = ld; e = lim; tgt = e + pos * t_st * box; lim = np.nan
                if s_st > 0: stp = e - pos * s_st * box
                else: stp = (sl_ - TK) if pos == 1 else (sh + TK)
                if (e - stp) * pos < 2 * TK: stp = e - pos * 2 * TK
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; hoch = max(hoch, p); tief = min(tief, p)
            if p <= hoch - zz * box and hoch > -1e17 and (np.isnan(sh) or hoch != sh): sh = hoch; tief = p
            if p >= tief + zz * box and tief < 1e17 and (np.isnan(sl_) or tief != sl_): sl_ = tief; hoch = p
            if d == 1 and not np.isnan(sh) and p > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and p < sl_: trend = -1
            if pos != 0 and trend == -pos: out[k] = (p - pos * TK - e) * pos; k += 1; pos = 0
            if pos == 0:
                if d == trend: lim = np.nan                                   # Stein in Trendrichtung: Ruecksetzer vorbei, Order streichen
                elif d == -trend and prev == trend and trend != 0:            # erster Gegenstein = Ruecksetzer beginnt -> Limit legen
                    ref = hoch if trend == 1 else tief
                    lim = ref - trend * x_st * box; ld = trend
                    if (trend == 1 and lim >= p) or (trend == -1 and lim <= p): lim = p - trend * TK
                if trend == 0: lim = np.nan
            prev = d; j += 1
    return out[:k]
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
BOX = ("6", "12", "24", "48", "q0.5", "q1", "q2")
CFG = [c for c in itertools.product(BOX, (3, 5), (1, 2, 3), (1, 2, 4), (0, 2, 4), (True, False))]
rows = []
for sn, (ordner, m0, m1, ab) in SITZ.items():
    G = {}; tage = []; vor = None
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64)
        sp = x.groupby(x.t // 60000).price.agg(lambda s: s.max() - s.min()).median() / TK
        if vor is None: vor = sp; continue
        tage.append(tg)
        for c in CFG:
            b = int(c[0]) if c[0][0] != "q" else max(4, int(round(float(c[0][1:]) * vor)))
            G.setdefault(c, []).append((tg, pullback(px, ts, b, 2, c[1], c[2], c[3], c[4], c[5], ts1 - 60000)))
        vor = sp
    grenze = tage[int(len(tage) * 2 / 3)]
    for (b, zz, xs, ts_, ss, du), l in G.items():
        g = np.concatenate([a for _, a in l])
        if len(g) < 50: continue
        Lm = np.concatenate([np.full(len(a), t < grenze) for t, a in l]); v = g - 0.5
        tag = np.array([((a - 0.5) * 2).sum() for _, a in l]); eq = np.cumsum(tag); w = v > 0
        st = np.sign(v); ser = lambda s: max([len(list(gr)) for kk, gr in itertools.groupby(st) if kk == s] or [0])
        pf = lambda m: round(v[m & w].sum() / max(-v[m & ~w].sum(), 1e-9), 2)
        rows.append(dict(Sitzung=sn, Renko=b, Swing=zz, Limit_Steine_unter_Hoch=xs, Ziel_Steine=ts_, Stop="Swing" if ss == 0 else f"{ss} Steine", Fuellung="durch" if du else "Beruehrung",
                         Trades_je_Tag=round(len(g) / len(tage), 1), Winrate=round(w.mean() * 100, 1), Brutto_Pkt=round(g.mean(), 3), PF=pf(np.ones(len(v), bool)), PF_L=pf(Lm), PF_T=pf(~Lm),
                         PnL_je_Tag=round(tag.mean(), 1), PnL_Tag_Test=round(tag[[t >= grenze for t, _ in l]].mean(), 1), max_Gewinnserie=ser(1.0), max_Verlustserie=ser(-1.0),
                         bester_Tag=round(tag.max()), schlechtester_Tag=round(tag.min()), Plus_Tage=round((tag > 0).mean() * 100), max_Rueckgang=round((eq - np.maximum.accumulate(eq)).min())))
    print(sn, len(tage), flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r367_pullback.csv", index=False); pd.set_option("display.width", 400); pd.set_option("display.max_rows", 300); pd.set_option("display.max_columns", 40)
print(f"\nVarianten {len(R)} | Brutto > 0: {(R.Brutto_Pkt > 0).mean():.1%} | PF > 1: {(R.PF > 1).mean():.1%} | PF_L>1 & PF_T>1: {((R.PF_L > 1) & (R.PF_T > 1)).mean():.1%}")
print("\nMedian PF je Renko x Fuellung:"); print(R.pivot_table(index="Renko", columns="Fuellung", values="PF", aggfunc="median").round(2).to_string())
print("\nMedian PF je Renko x Sitzung (durch):"); print(R[R.Fuellung == "durch"].pivot_table(index="Renko", columns="Sitzung", values="PF", aggfunc="median").round(2).to_string())
for titel, m in (("alle", R.Trades_je_Tag >= 3), ("Winrate>=55 & >=10 Trades/Tag", (R.Winrate >= 55) & (R.Trades_je_Tag >= 10))):
    top = R[m & (R.Fuellung == "durch")].sort_values("PF_L", ascending=False).head(20)
    print(f"\n[{titel}] Fuellung 'durch', Top 20 nach PF Lernen -> PF Test Median {top.PF_T.median():.2f}"); print(top.to_string(index=False))
