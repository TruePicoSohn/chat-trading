# Runde 360: RENKO-6-TRENDSYSTEM DES NUTZERS (Screenshot ATAS "MNQ 6REN"), nur echte MNQ-Ticks, alle Sitzungen.
# Renko mit Dochten (Docht = tiefster/hoechster Kurs waehrend der Stein entsteht); Umkehr 1 Stein oder 2 Steine (klassisch) - beides getestet (ATAS-Einstellung unbekannt).
# Trend: Break of Structure (gruener Schluss ueber letztem Hoch -> aufwaerts) bis Change of Character (roter Schluss unter letztem Tief). Hoch/Tief = Farbwechsel.
# Long im Aufwaertstrend: nach JEDEM roten Ruecksetzer beim SCHLUSS DER ERSTEN GRUENEN Kerze rein, Stop 1 Tick unter ihrem Docht; raus beim Schluss der naechsten
# ROTEN Kerze oder am Stop (tick-genau); beim naechsten Ruecksetzer wieder rein - bis der Trend endet. Short spiegelbildlich.
# Varianten: Stop bleibt am Einstiegsdocht / wandert mit jeder gruenen Kerze auf deren Docht. Kontrolle: ohne Trendfilter. MNQ 1,24 Pkt + 1 Tick Schlupf je Seite.
import sys, glob, os, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
from metriken import kennzahlen
TK = 0.25
@numba.njit
def steine(px, box, rev):
    n = len(px); cap = n + 5
    for q in range(1, n): cap += int(abs(px[q] - px[q - 1]) / box) + 1   # ein Tick kann mehrere Steine erzeugen (Kurssprung)
    I = np.empty(cap, np.int64); D = np.empty(cap, np.int64); WL = np.empty(cap); WH = np.empty(cap); k = 0; base = px[0]; rich = 0; lo = px[0]; hi = px[0]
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
            I[k] = i; D[k] = d; WL[k] = lo; WH[k] = hi; k += 1; rich = d; lo = p; hi = p
    return I[:k], D[:k], WL[:k], WH[:k]
@numba.njit
def system(px, ts, box_t, rev, trendfilter, trail, t_ende):
    box = box_t * TK; I, D, WL, WH = steine(px, box, rev); nb = len(I)
    o_t = np.empty(nb + 5, np.int64); o_d = np.empty(nb + 5, np.int64); o_p = np.empty(nb + 5); k = 0
    sh = np.nan; sl_ = np.nan; trend = 0; prev = 0; topg = -1e18; botr = 1e18
    pos = 0; e = 0.0; stp = 0.0; j = 0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            hit = (pos == 1 and p <= stp) or (pos == -1 and p >= stp)
            if hit or ts[i] >= t_ende:
                x = ((min(p, stp) if pos == 1 else max(p, stp)) if hit else p) - pos * TK
                o_t[k] = ts[i]; o_d[k] = pos; o_p[k] = (x - e) * pos; k += 1; pos = 0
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
                x = p - pos * TK; o_t[k] = ts[i]; o_d[k] = pos; o_p[k] = (x - e) * pos; k += 1; pos = 0
            elif pos != 0 and d == pos and trail:
                ns = (WL[j] - TK) if pos == 1 else (WH[j] + TK)
                if (ns - stp) * pos > 0: stp = ns
            if pos == 0 and prev == -d and prev != 0:                 # erste Kerze nach Ruecksetzer
                rt = trend if trendfilter else d
                if d == rt:
                    pos = d; e = p + d * TK; stp = (WL[j] - TK) if d == 1 else (WH[j] + TK)
                    if (e - stp) * d < TK: stp = e - d * TK
            prev = d; j += 1
    return o_t[:k], o_d[:k], o_p[:k]
SITZ = {"NY-Vormittag 09:30-12:00": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag 12:00-16:00": ("trades_nachmittag", 720, 960, "2026-01-01"),
        "London 00:00-09:14": ("trades_london", 0, 554, "2026-01-01"), "Asien 18:00-24:00": ("trades_asien", 1080, 1440, "2026-01-01")}
CFG = [(b, rev, tf, tr) for b in (4, 6, 8, 12) for rev in (1, 2) for tf in (True, False) for tr in (False, True)]
rows = []; t0 = time.time()
for sn, (ordner, m0, m1, ab) in SITZ.items():
    TR = {}; tage = []
    for f in sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab):
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        tage.append(tg); px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64)
        for c in CFG:
            t_, d_, p_ = system(px, ts, c[0], c[1], c[2], c[3], ts1 - 60000)
            TR.setdefault(c, []).extend([(tg, (pp - 1.24) * 2, int(dd)) for pp, dd in zip(p_, d_)])
    grenze = tage[int(len(tage) * 2 / 3)]
    for (b, rev, tf, tr), l in TR.items():
        if len(l) < 20: continue
        v = np.array([u for _, u, _ in l]); dt = [t for t, _, _ in l]; Lm = np.array([t < grenze for t in dt]); dd_ = np.array([d for _, _, d in l])
        z = kennzahlen(v, dt, tage, f"{sn} | Renko {b} | Umkehr {rev} | {'Trend BOS/CHoCH' if tf else 'OHNE Trendfilter'} | Stop {'nachgezogen' if tr else 'Einstiegsdocht'}")
        z.update(Sitzung=sn, Box=b, Umkehr=rev, Trend=tf, Trail=tr, PF_Lernen=round(v[Lm & (v > 0)].sum() / max(-v[Lm & (v <= 0)].sum(), 1e-9), 2),
                 PF_Test=round(v[~Lm & (v > 0)].sum() / max(-v[~Lm & (v <= 0)].sum(), 1e-9), 2), PnL_Long_Tag=round(v[dd_ == 1].sum() / len(tage), 1), PnL_Short_Tag=round(v[dd_ == -1].sum() / len(tage), 1),
                 Brutto_Pkt_je_Trade=round(np.mean(v) / 2 + 1.24, 2))
        rows.append(z)
    print(sn, len(tage), "Tage", f"{time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r360_renko6_system.csv", index=False)
pd.set_option("display.width", 420); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 120)
sp = ["Strategie", "Zeitraum", "Trades_je_Tag", "Winrate", "Profitfaktor", "PF_Lernen", "PF_Test", "Brutto_Pkt_je_Trade", "PnL_je_Tag", "PnL_Long_Tag", "PnL_Short_Tag", "max_Gewinnserie", "max_Verlustserie",
      "bester_Tag", "schlechtester_Tag", "max_Plus_Tage_Serie", "max_Einkommen_Serie", "max_Minus_Tage_Serie", "max_Rueckgang"]
print("\n######## DEIN SYSTEM (Renko 6, Trend BOS/CHoCH) je Sitzung:"); print(R[(R.Box == 6) & R.Trend][sp].to_string(index=False))
print("\nMedian PF je Steingroesse / Umkehr (Spalten: Trendfilter aus / an):"); print(R.pivot_table(index=["Box", "Umkehr"], columns="Trend", values="Profitfaktor", aggfunc="median").round(2).to_string())
print("\nBeste 10 nach PF Lernen:"); print(R.sort_values("PF_Lernen", ascending=False).head(10)[sp].to_string(index=False))
