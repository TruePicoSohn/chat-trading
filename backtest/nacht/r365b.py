# Runde 365b: Erkenntnis aus den Bildern (r365): Raus bei jeder roten Kerze + Wiedereinstieg kostet je Ruecksetzer 2 Steine x 2 (Umkehr 2) plus Kosten.
# Neu: Trend ueber grosse Swings (Zickzack >= Z Steine). Einstieg erste gruene nach Ruecksetzer im Aufwaertstrend; DRINBLEIBEN. Ausstieg-Varianten:
#  A raus bei erster Gegenkerze (wie bisher) | B Stop unter letztem bestaetigtem Swing-Tief, nachgezogen bei jedem hoeheren Tief, raus spaetestens beim CHoCH | C nur CHoCH (Trendwechsel).
# Nur MNQ-Ticks, alle Sitzungen, Lucid-Kosten 1,0 Pkt je Runde (1 $ Gebuehr + 1 Tick Schlupf je Seite).
import sys, glob, os, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
@numba.njit
def sys_trend(px, ts, box_t, rev, zz, aus, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I); out = np.empty(nb + 5); k = 0
    trend = 0; prev = 0; pos = 0; e = 0.0; stp = 0.0; j = 0; hoch = -1e18; tief = 1e18; sh = np.nan; sl_ = np.nan
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): out[k] = ((min(p, stp) if pos == 1 else max(p, stp)) - e) * pos; k += 1; pos = 0
            elif ts[i] >= t_ende: out[k] = (p - e) * pos; k += 1; pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; neu_tief = False; neu_hoch = False
            hoch = max(hoch, p); tief = min(tief, p)
            if p <= hoch - zz * box and hoch > -1e17 and (np.isnan(sh) or hoch != sh): sh = hoch; tief = p; neu_hoch = True
            if p >= tief + zz * box and tief < 1e17 and (np.isnan(sl_) or tief != sl_): sl_ = tief; hoch = p; neu_tief = True
            alt = trend
            if d == 1 and not np.isnan(sh) and p > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and p < sl_: trend = -1
            if pos != 0:
                raus = False
                if aus == 0 and d == -pos: raus = True
                if (aus == 1 or aus == 2) and trend == -pos: raus = True
                if aus == 1 and pos == 1 and neu_tief and sl_ - TK > stp: stp = sl_ - TK
                if aus == 1 and pos == -1 and neu_hoch and sh + TK < stp: stp = sh + TK
                if raus: out[k] = (p - e) * pos; k += 1; pos = 0
            if pos == 0 and prev == -d and prev != 0 and d == trend:
                pos = d; e = p
                if aus == 0: stp = (WL[j] - TK) if d == 1 else (WH[j] + TK)
                else: stp = (sl_ - TK) if d == 1 else (sh + TK)
                if (e - stp) * d < TK: stp = e - d * TK
            prev = d; j += 1
    return out[:k]
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
CFG = list(itertools.product((6, 8, 12, 16), (1, 2), (3, 5, 8, 12), (0, 1, 2)))
rows = []
for sn, (ordner, m0, m1, ab) in SITZ.items():
    G = {}; tage = []
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        tage.append(tg); px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64)
        for c in CFG: G.setdefault(c, []).append((tg, sys_trend(px, ts, c[0], c[1], c[2], c[3], ts1 - 60000)))
    nL = int(len(tage) * 2 / 3); grenze = tage[nL]
    for (b, rev, zz, aus), l in G.items():
        g = np.concatenate([a for _, a in l]); Lm = np.concatenate([np.full(len(a), t < grenze) for t, a in l]); v = g - 1.0
        if len(g) < 30: continue
        tagpnl = np.array([(a - 1.0).sum() * 2 for _, a in l]); eq = np.cumsum(tagpnl)
        rows.append(dict(Sitzung=sn, Renko=b, Umkehr=rev, Swing=zz, Ausstieg=["1. Gegenkerze", "Stop unter Swing-Tief + CHoCH", "nur CHoCH"][aus], Trades_je_Tag=round(len(g) / len(tage), 1),
                         Winrate=f"{(v > 0).mean():.0%}", Brutto_Pkt=round(g.mean(), 2), PF=round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2),
                         PF_L=round(v[Lm & (v > 0)].sum() / max(-v[Lm & (v <= 0)].sum(), 1e-9), 2), PF_T=round(v[~Lm & (v > 0)].sum() / max(-v[~Lm & (v <= 0)].sum(), 1e-9), 2),
                         PnL_je_Tag=round(tagpnl.mean(), 1), schlechtester_Tag=round(tagpnl.min()), max_Rueckgang=round((eq - np.maximum.accumulate(eq)).min())))
    print(sn, len(tage), flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r365b_drinbleiben.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200)
print("\nMedian je Ausstieg (alle Sitzungen/Steine/Swings):"); print(R.groupby("Ausstieg")[["Trades_je_Tag", "Brutto_Pkt", "PF", "PnL_je_Tag"]].median().to_string())
print("\nMedian je Ausstieg x Renko:"); print(R.pivot_table(index="Renko", columns="Ausstieg", values="PF", aggfunc="median").round(2).to_string())
print(f"\nPF > 1: {(R.PF > 1).mean():.1%} | Brutto > 0: {(R.Brutto_Pkt > 0).mean():.1%}")
top = R.sort_values("PF_L", ascending=False).head(15); print(f"\nTop 15 nach PF Lernen -> PF Test Median {top.PF_T.median():.2f}"); print(top.to_string(index=False))
