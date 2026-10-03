# Runde 369: Robustheit + Optimierung Renko-Limit-Ruecksetzer (r367): Nachbar-Steine 16-40 und adaptiv, Swing 4-6, Ziel 1-6, Stop Swing/4 Steine; Stress Fuellung 2 Ticks durch; Monate; Kennzahlen; Lucid.
# (Kopf aus Runde 367, Fuellung jetzt in Ticks 'ft')
# Runde 367: Renko-Trend (Zickzack-Swings, BOS/CHoCH) + LIMIT-Einstieg im Ruecksetzer (spart Spread), Limit-Ziel, Stop fest oder unter Swing-Tief, raus beim CHoCH.
# Steine fest (6/12/24/48 Ticks) oder ADAPTIV: q x Median der 1-Min-Spanne des VORTAGS (kein Blick in die Zukunft).
# Kosten: Lucid 1 $ je Runde = 0,5 Pkt; Stop-/Markt-Ausstieg 1 Tick Schlupf; Limit-Einstieg/-Ziel ohne Schlupf, Fuellung 'durch' (1 Tick durch) oder 'Beruehrung'.
import sys, glob, os, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
@numba.njit
def pullback(px, ts, box_t, rev, zz, x_st, t_st, s_st, ft, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I); out = np.empty(nb + 5); k = 0
    trend = 0; prev = 0; pos = 0; e = 0.0; stp = 0.0; tgt = 0.0; lim = np.nan; ld = 0; j = 0; hoch = -1e18; tief = 1e18; sh = np.nan; sl_ = np.nan
    f = ft * TK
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

sys.path.insert(0, "nacht"); from metriken import kennzahlen
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
BOX = ("16", "20", "24", "28", "32", "40", "q0.75", "q1", "q1.25", "q1.5")
CFG = list(itertools.product(BOX, (4, 5, 6), (1, 3), (1, 2, 3, 4, 6), (0, 4)))
DATEN = {}
def tage_laden(sn):
    ordner, m0, m1, ab = SITZ[sn]; vor = None; L = []
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64); sp = x.groupby(x.t // 60000).price.agg(lambda s: s.max() - s.min()).median() / TK
        if vor is not None: L.append((tg, px, ts, ts1 - 60000, vor))
        vor = sp
    return L
def box_von(b, vor): return int(b) if b[0] != "q" else max(4, int(round(float(b[1:]) * vor)))
def laufe(sn, c, ft=1):
    b, zz, xs, t_, s_ = c; return [(tg, pullback(px, ts, box_von(b, vor), 2, zz, xs, t_, s_, ft, te)) for tg, px, ts, te, vor in DATEN[sn]]
def netto(l, mnq=1): return [(t, (a - 0.5) * 2 * mnq) for t, a in l]
def pf(v): v = np.asarray(v); return round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2)
rows = []
for sn in SITZ:
    DATEN[sn] = tage_laden(sn); tage = [d[0] for d in DATEN[sn]]; grenze = tage[int(len(tage) * 2 / 3)]
    for c in CFG:
        l = netto(laufe(sn, c)); v = np.concatenate([a for _, a in l]) if l else np.array([])
        if len(v) < 50: continue
        Lm = np.concatenate([np.full(len(a), t < grenze) for t, a in l]); tag = np.array([a.sum() for _, a in l]); eq = np.cumsum(tag)
        mon = pd.Series(tag, index=pd.to_datetime(tage)).resample("ME").sum()
        rows.append(dict(Sitzung=sn, Renko=c[0], Swing=c[1], Limit=c[2], Ziel=c[3], Stop="Swing" if c[4] == 0 else f"{c[4]} Steine", Trades_je_Tag=round(len(v) / len(tage), 1), Winrate=round((v > 0).mean() * 100, 1),
                         PF=pf(v), PF_L=pf(v[Lm]), PF_T=pf(v[~Lm]), PnL_je_Tag=round(tag.mean(), 1), Plus_Monate=f"{(mon > 0).sum()}/{len(mon)}", max_Rueckgang=round((eq - np.maximum.accumulate(eq)).min())))
    print(sn, len(tage), flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r369_robust.csv", index=False); pd.set_option("display.width", 400); pd.set_option("display.max_rows", 300); pd.set_option("display.max_columns", 40)
# Robustheit: gleiche Regel ueber alle festen Steine 20-32 (Nachbarn) -> Median und Minimum PF
F = R[R.Renko.isin(["20", "24", "28", "32"])]
N = F.groupby(["Sitzung", "Swing", "Limit", "Ziel", "Stop"]).agg(PF_Median=("PF", "median"), PF_Min=("PF", "min"), PF_T_Min=("PF_T", "min"), WR=("Winrate", "median"), TpT=("Trades_je_Tag", "median"), PnL=("PnL_je_Tag", "median")).reset_index()
print(f"\nVarianten {len(R)} | PF > 1: {(R.PF > 1).mean():.1%} | Lernen & Test > 1: {((R.PF_L > 1) & (R.PF_T > 1)).mean():.1%}")
print("\nMedian PF je Renko x Sitzung:"); print(R.pivot_table(index="Renko", columns="Sitzung", values="PF", aggfunc="median").round(2).to_string())
print("\nRegeln, die auf ALLEN Steinen 20/24/28/32 PF > 1 haben (robust), WR >= 55, >= 8 Trades/Tag:")
rob = N[(N.PF_Min > 1) & (N.WR >= 55) & (N.TpT >= 8)].sort_values("PF_Median", ascending=False); print(rob.head(25).to_string(index=False))
print("\nRegeln robust ueber 20-32 (ohne Winrate-Grenze), Top 15:"); print(N[N.PF_Min > 1].sort_values("PF_Median", ascending=False).head(15).to_string(index=False))
# Kandidaten: robuste Regeln, Stein 24, + Stress (2 Ticks durch), Monate, Kennzahlen, Lucid
def lucid(DT, pe, te, mnq):
    N_ = len(pe); out = []
    for s in range(0, N_ - 20):
        n_ = s; geb = 0.0
        while True:
            geb += 150; bal = peak = 0.0; tg = 0; mx = 0.0; ok = False
            while n_ < N_:
                if bal + te[n_] <= peak - 2000: n_ += 1; break
                bal += pe[n_]; peak = max(peak, bal); n_ += 1
                if pe[n_ - 1] != 0: tg += 1; mx = max(mx, pe[n_ - 1])
                if bal >= 3000 and tg >= 2 and mx <= 0.5 * bal: ok = True; break
            if ok or n_ >= N_: break
        if not ok: out.append((np.nan, np.nan, 0, -geb)); continue
        ev = n_; bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []
        while n_ < N_ and len(aus) < 5:
            if bal + te[n_] <= min(peak - 2000, 100.0): n_ += 1; break
            bal += pe[n_]; zyk += pe[n_]; peak = max(peak, bal); gt += pe[n_] >= 150; n_ += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500: b_ = min(0.5 * bal, 2000.0); aus.append((n_ - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
        out.append((ev - s, (aus[0][0] - s) if aus else np.nan, len(aus), sum(b for _, b in aus) - geb))
    o = np.array(out, float)
    return dict(MNQ=mnq, Eval_bestanden=f"{np.mean(~np.isnan(o[:, 0])):.0%}", Tage_bis_Eval=np.nanmedian(o[:, 0]), erste_Ausz=f"{np.mean(~np.isnan(o[:, 1])):.0%}", Tage_bis_1_Ausz=np.nanmedian(o[:, 1]),
                Ausz_Mittel=round(o[:, 2].mean(), 2), Netto_Median=round(np.median(o[:, 3])), Netto_25=round(np.percentile(o[:, 3], 25)))
K = []; LU = []; MO = {}
kand = rob.head(6) if len(rob) else N.sort_values("PF_Median", ascending=False).head(6)
for r in kand.itertuples():
    for b in ("24", "q1"):
        c = (b, r.Swing, r.Limit, r.Ziel, 0 if r.Stop == "Swing" else int(r.Stop.split()[0])); nm = f"{r.Sitzung} Renko {b} Sw{r.Swing} L{r.Limit} Z{r.Ziel} {r.Stop}"
        for ft in (1, 2):
            l = netto(laufe(r.Sitzung, c, ft)); v = np.concatenate([a for _, a in l]); dd = np.concatenate([np.full(len(a), t) for t, a in l])
            K.append(kennzahlen(v, dd, [t for t, _ in l], nm + (" | Fuellung 2 Ticks durch" if ft == 2 else "")))
            if ft == 1:
                pe = np.array([a.sum() for _, a in l]); te = np.array([min(0, np.cumsum(a).min()) if len(a) else 0 for _, a in l])
                MO[nm] = pd.Series(pe, index=pd.to_datetime([t for t, _ in l])).resample("ME").sum().round()
                for m in (1, 2): z = lucid(None, pe * m, te * m, m); z["Strategie"] = nm; LU.append(z)
print("\nKennzahlen Kandidaten (1 MNQ, $, Lucid-Kosten):"); print(pd.DataFrame(K).to_string(index=False))
print("\nMonate (1 MNQ, $):"); print(pd.DataFrame(MO).T.to_string())
print("\nLucid 50K Flex (Eval + Funded):"); print(pd.DataFrame(LU).to_string(index=False))
