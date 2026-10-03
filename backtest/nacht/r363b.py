# Runde 363b: Obergrenze mit IDEALEN Fuellungen: Einstieg/Ausstieg genau auf dem Steinpreis (Schluss des Renko-Steins), nicht auf dem ausloesenden Tick.
# Gleiche Regeln wie r360 (Trend BOS/CHoCH, erste Kerze nach Ruecksetzer, Stop Docht, raus bei Gegenkerze), Renko 6/12/24, Umkehr 1/2, alle Sitzungen.
import sys, glob, os; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef steine(")[0])
@numba.njit
def steine_l(px, box, rev):
    n = len(px); I = np.empty(n, np.int64); D = np.empty(n, np.int64); WL = np.empty(n); WH = np.empty(n); CL = np.empty(n); k = 0; base = px[0]; rich = 0; lo = px[0]; hi = px[0]
    for i in range(n):
        p = px[i]; lo = min(lo, p); hi = max(hi, p)
        while True:
            d = 0
            if rev == 1:
                if p >= base + box: d = 1; base += box
                elif p <= base - box: d = -1; base -= box
            else:
                if rich >= 0 and p >= base + box: d = 1; base += box
                elif rich <= 0 and p <= base - box: d = -1; base -= box
                elif rich == 1 and p <= base - 2 * box: d = -1; base -= 2 * box
                elif rich == -1 and p >= base + 2 * box: d = 1; base += 2 * box
            if d == 0: break
            I[k] = i; D[k] = d; WL[k] = lo; WH[k] = hi; CL[k] = base; k += 1; rich = d; lo = p; hi = p
    return I[:k], D[:k], WL[:k], WH[:k], CL[:k]
@numba.njit
def sys_ideal(px, ts, box_t, rev, ideal, t_ende):
    box = box_t * TK; I, D, WL, WH, CL = steine_l(px, box, rev); nb = len(I); out = np.empty(nb + 5); k = 0
    sh = np.nan; sl_ = np.nan; trend = 0; prev = 0; topg = -1e18; botr = 1e18; pos = 0; e = 0.0; stp = 0.0; j = 0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp):
                out[k] = ((stp if ideal else (min(p, stp) if pos == 1 else max(p, stp))) - e) * pos; k += 1; pos = 0
            elif ts[i] >= t_ende: out[k] = (p - e) * pos; k += 1; pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; c = CL[j] if ideal else p
            if prev == 1 and d == -1: sh = topg
            if prev == -1 and d == 1: sl_ = botr
            if d == 1: topg = c if prev != 1 else max(topg, c)
            else: botr = c if prev != -1 else min(botr, c)
            if d == 1 and not np.isnan(sh) and c > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and c < sl_: trend = -1
            if pos != 0 and d == -pos: out[k] = (c - e) * pos; k += 1; pos = 0
            if pos == 0 and prev == -d and prev != 0 and d == trend:
                pos = d; e = c; stp = (WL[j] - TK) if d == 1 else (WH[j] + TK)
                if (e - stp) * d < TK: stp = e - d * TK
            prev = d; j += 1
    return out[:k]
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
rows = []
for sn, (ordner, m0, m1, ab) in SITZ.items():
    G = {}; nt = 0
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        nt += 1; px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64)
        for b in (6, 12, 24):
            for rev in (1, 2):
                for ideal in (False, True): G.setdefault((b, rev, ideal), []).append(sys_ideal(px, ts, b, rev, ideal, ts1 - 60000))
    for (b, rev, ideal), l in G.items():
        g = np.concatenate(l)
        z = dict(Sitzung=sn, Renko=b, Umkehr=rev, Fuellung="ideal (Steinpreis)" if ideal else "real (ausloesender Tick)", Trades_je_Tag=round(len(g) / nt, 1), Winrate_vor_Kosten=f"{(g > 0).mean():.0%}",
                 Brutto_Pkt=round(g.mean(), 3), Gewinner=round(g[g > 0].mean(), 2), Verlierer=round(g[g <= 0].mean(), 2))
        for c in (0.0, 1.24, 1.74):
            v = g - c; z[f"PF Kosten {c}"] = round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2)
        z["PnL_Tag_1MNQ_Kosten1.74"] = round((g - 1.74).sum() * 2 / nt); rows.append(z)
R = pd.DataFrame(rows); R.to_csv("nacht/r363b_ideal.csv", index=False); pd.set_option("display.width", 320); print(R.to_string(index=False))
