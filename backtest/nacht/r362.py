# Runde 362: RENKO-OPTIMIERUNG BREIT (Nutzer). Nur MNQ-Ticks. Je Sitzung (Argument): Steine 6-64 Ticks x Umkehr 1/2 x Einstieg x Ausstieg x Richtungsfilter, Trend = BOS/CHoCH.
# Einstieg: 0 erste Kerze nach >=1 Gegenkerze | 1 nach >=2 Gegenkerzen | 2 auf dem BOS-Stein | 3 nur erster Ruecksetzer nach jedem BOS.
# Ausstieg: 0 erste Gegenkerze | 1 zwei Gegenkerzen in Folge | 2 Change of Character (Trendende) | 3 Stop 2 Steine hinter Bestkurs | 4 Ziel 2R. Immer Start-Stop am Docht der Einstiegskerze.
# Filter: keiner / 60m-Trend / Sitzungs-VWAP / EMA50 5m. Netto je Trade = (brutto - 2 Ticks Schlupf - 1,24) x 2 $. Ergebnis je Variante und Tag aggregiert (npz).
import sys, glob, os, time, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
import markt, bib
d1 = markt.lade("MNQ"); TTm = pd.Series(bib.trend_minute("MNQ").reindex(d1.t + 60).fillna(0).to_numpy(), index=(d1.t + 60).to_numpy()); TTm = TTm[~TTm.index.duplicated()]
@numba.njit
def sys2(px, ts, box_t, rev, ein, aus, filt, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I)
    n = 0; s_net = 0.0; s_br = 0.0; pos_s = 0.0; neg_s = 0.0; wins = 0
    sh = np.nan; sl_ = np.nan; trend = 0; prev = 0; topg = -1e18; botr = 1e18; lauf = 0; pb_ok = True
    pos = 0; e = 0.0; stp = 0.0; ziel = 0.0; best = 0.0; gz = 0; j = 0
    for i in range(len(px)):
        p = px[i]; x = np.nan
        if pos != 0:
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp): x = min(p, stp) if pos == 1 else max(p, stp)
            elif aus == 4 and ((pos == 1 and p >= ziel) or (pos == -1 and p <= ziel)): x = ziel
            elif ts[i] >= t_ende: x = p
            if not np.isnan(x):
                g = (x - e) * pos; v = (g - 0.5 - 1.24) * 2.0; n += 1; s_br += g; s_net += v
                if v > 0: pos_s += v; wins += 1
                else: neg_s -= v
                pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; alt_trend = trend
            if prev == 1 and d == -1: sh = topg
            if prev == -1 and d == 1: sl_ = botr
            if d == 1: topg = p if prev != 1 else max(topg, p)
            else: botr = p if prev != -1 else min(botr, p)
            bos = False
            if d == 1 and not np.isnan(sh) and p > sh:
                if trend != 1: bos = True
                trend = 1; pb_ok = True
            if d == -1 and not np.isnan(sl_) and p < sl_:
                if trend != -1: bos = True
                trend = -1; pb_ok = True
            gegen_vorher = lauf if prev == -d else 0
            lauf = (lauf + 1) if d == prev else 1
            # Ausstiege auf Steinbasis
            if pos != 0:
                raus = False
                if d == -pos:
                    gz += 1
                    if aus == 0 or aus == 4: raus = aus == 0
                    if aus == 1 and gz >= 2: raus = True
                else: gz = 0
                if aus == 2 and trend == -pos: raus = True
                if aus == 4 and trend == -pos: raus = True
                if aus == 3 and d == pos:
                    best = max(best, p) if pos == 1 else min(best, p); ns = best - pos * 2 * box
                    if (ns - stp) * pos > 0: stp = ns
                if raus:
                    g = (p - e) * pos; v = (g - 0.5 - 1.24) * 2.0; n += 1; s_br += g; s_net += v
                    if v > 0: pos_s += v; wins += 1
                    else: neg_s -= v
                    pos = 0
            # Einstieg
            if pos == 0 and d == trend and (filt[i] == d or filt[i] == 2):
                go = False
                if ein == 0: go = gegen_vorher >= 1
                elif ein == 1: go = gegen_vorher >= 2
                elif ein == 2: go = bos
                else: go = gegen_vorher >= 1 and pb_ok
                if go:
                    pos = d; e = p; stp = (WL[j] - TK) if d == 1 else (WH[j] + TK)
                    if (e - stp) * d < TK: stp = e - d * TK
                    ziel = e + d * 2.0 * abs(e - stp); best = p; gz = 0
                    if ein == 3: pb_ok = False
            prev = d; j += 1
    return n, s_net, s_br, pos_s, neg_s, wins
SITZ = {"nyam": ("trades", 570, 720, "2025-09-01"), "nypm": ("trades_nachmittag", 720, 960, "2026-01-01"), "london": ("trades_london", 0, 554, "2026-01-01"), "asien": ("trades_asien", 1080, 1440, "2026-01-01")}
BOX = (6, 8, 12, 16, 24, 32, 48, 64); FN = ("kein Filter", "60m-Trend", "VWAP Sitzung", "EMA50 5m")
CFG = list(itertools.product(BOX, (1, 2), range(4), range(5), range(4)))
sn = sys.argv[1]; ordner, m0, m1, ab = SITZ[sn]
FILES = sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab)
if os.environ.get("TEST"): FILES = FILES[40:42]
ACC = np.zeros((len(CFG), len(FILES), 6)); tage = []; t0 = time.time()
def ema_tick(ts, px, schritt_ms, n):
    k = ts // schritt_ms; s = pd.Series(px).groupby(k).last(); e = s.ewm(span=n, adjust=False).mean().shift(1); return e.reindex(k).to_numpy()
for di, f in enumerate(FILES):
    tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
    x = pd.read_parquet(f, columns=["price", "size", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
    tage.append(tg)
    if len(x) < 2000: continue
    px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64); z = x["size"].to_numpy(float)
    trv = TTm.reindex((ts // 60000) * 60).fillna(0).to_numpy(); sgn = lambda a: np.where(np.isnan(a), 0, np.sign(a)).astype(np.int64)
    F = [np.full(len(px), 2, np.int64), np.where(trv >= 3, 1, np.where(trv <= -3, -1, 0)).astype(np.int64), sgn(px - np.cumsum(px * z) / np.cumsum(z)), sgn(px - ema_tick(ts, px, 300000, 50))]
    for ci, (b, rev, ein, aus, fi) in enumerate(CFG):
        ACC[ci, di] = sys2(px, ts, b, rev, ein, aus, F[fi], ts1 - 60000)
    if di % 20 == 0: print(sn, tg, f"{time.time() - t0:.0f}s", flush=True)
np.savez_compressed(f"nacht/r362_acc_{sn}.npz" if not os.environ.get("TEST") else f"/tmp/claude-0/r362_test_{sn}.npz", ACC=ACC, cfg=np.array(CFG), tage=np.array(tage))
print("fertig", sn, flush=True)
