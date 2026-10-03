# Runde 363: DENKFEHLER-SUCHE Renko-6-System (Nutzer: "20 % Winrate ist falsch").
# (1) Winrate VOR und NACH Kosten, Gewinner/Verlierer-Groesse in Steinen. (2) Struktur ueber GROSSE Swings (Zickzack: Hoch/Tief erst nach Gegenbewegung >= Z Steine) statt bei jedem Farbwechsel.
# (3) Kostenstufen 0 / 0,6 / 1,24 / 1,74 Pkt. Nur MNQ-Ticks, alle Sitzungen, Renko 6 (Umkehr 1 und 2).
import sys, glob, os, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r360.py").read().split("@numba.njit\ndef system(")[0])
@numba.njit
def sys_zz(px, ts, box_t, rev, zz, t_ende):
    """Zickzack-Struktur: Swing-Hoch wird erst bestaetigt, wenn danach >= zz Steine Gegenbewegung kommen (zz=1 = jeder Farbwechsel wie bisher).
       Trend = letzter Bruch eines bestaetigten Swings. Einstieg erste Kerze in Trendrichtung nach Gegenkerze, Stop Docht, raus bei Gegenkerze. Liefert brutto Pkt je Trade + Steine im Trade."""
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I)
    out = np.empty(nb + 5); st = np.empty(nb + 5, np.int64); k = 0
    trend = 0; prev = 0; pos = 0; e = 0.0; stp = 0.0; j = 0; nst = 0
    hoch = -1e18; tief = 1e18; kand_h = -1e18; kand_l = 1e18; geg = 0; sh = np.nan; sl_ = np.nan
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            if (pos == 1 and p <= stp) or (pos == -1 and p >= stp) or ts[i] >= t_ende:
                x = (min(p, stp) if pos == 1 else max(p, stp)) if ((pos == 1 and p <= stp) or (pos == -1 and p >= stp)) else p
                out[k] = (x - e) * pos; st[k] = nst; k += 1; pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]
            # Zickzack: laufendes Extrem und Gegenbewegung
            if d == 1:
                kand_h = max(kand_h, p)
                if p < kand_l: pass
                if prev == -1: geg = 0
                geg_up = 1
            # einfache Umsetzung: Hoch bestaetigt, wenn Kurs >= zz Steine unter dem laufenden Hoch liegt
            if p > hoch: hoch = p
            if p < tief: tief = p
            if p <= hoch - zz * box and hoch > -1e17 and (np.isnan(sh) or hoch != sh):
                sh = hoch; tief = p                                   # Hoch bestaetigt, neues Tief beginnt zu laufen
            if p >= tief + zz * box and tief < 1e17 and (np.isnan(sl_) or tief != sl_):
                sl_ = tief; hoch = p
            if d == 1 and not np.isnan(sh) and p > sh: trend = 1
            if d == -1 and not np.isnan(sl_) and p < sl_: trend = -1
            if pos != 0:
                if d == pos: nst += 1
                if d == -pos:
                    out[k] = (p - e) * pos; st[k] = nst; k += 1; pos = 0
            if pos == 0 and prev == -d and prev != 0 and d == trend:
                pos = d; e = p; nst = 1; stp = (WL[j] - TK) if d == 1 else (WH[j] + TK)
                if (e - stp) * d < TK: stp = e - d * TK
            prev = d; j += 1
    return out[:k], st[:k]
SITZ = {"NY-Vormittag": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag": ("trades_nachmittag", 720, 960, "2026-01-01"), "London": ("trades_london", 0, 554, "2026-01-01"), "Asien": ("trades_asien", 1080, 1440, "2026-01-01")}
rows = []
for sn, (ordner, m0, m1, ab) in SITZ.items():
    G = {}; nt = 0
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        nt += 1; px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64)
        for rev in (1, 2):
            for zz in (1, 3, 5, 8, 12):
                g, s_ = sys_zz(px, ts, 6, rev, zz, ts1 - 60000); G.setdefault((rev, zz), []).append((g, s_))
    for (rev, zz), l in G.items():
        g = np.concatenate([a for a, _ in l]); s_ = np.concatenate([b for _, b in l]); box = 1.5
        z = dict(Sitzung=sn, Umkehr=rev, Swing_min_Steine=zz, Trades_je_Tag=round(len(g) / nt, 1), Winrate_vor_Kosten=f"{(g > 0).mean():.0%}", Winrate_nach_Kosten=f"{(g - 1.74 > 0).mean():.0%}",
                 Gewinner_Pkt=round(g[g > 0].mean(), 2), Verlierer_Pkt=round(g[g <= 0].mean(), 2), Brutto_Pkt=round(g.mean(), 3), Anteil_1_Stein_Gewinn=f"{((g > 0) & (g < 2 * box)).mean():.0%}",
                 Steine_im_Trade_Median=int(np.median(s_)))
        for c in (0.0, 0.6, 1.24, 1.74):
            v = g - c; z[f"PF Kosten {c}"] = round(v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9), 2)
        rows.append(z)
    print(sn, nt, "Tage", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r363_denkfehler.csv", index=False); pd.set_option("display.width", 320); print(R.to_string(index=False))
