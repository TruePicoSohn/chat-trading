# Runde 357: RENKO-MARKTSTRUKTUR-STRATEGIE (Nutzer), nur echte MNQ-Ticks.
# Renko klassisch aus Ticks (N Ticks Steingroesse, Umkehr = 2 Steine). Hochs/Tiefs = Farbwechsel. Trend hoch = letzter Break of Structure (Stein schliesst ueber letztem Hoch)
# [+ streng: hoeheres Hoch UND hoeheres Tief]. Einstieg Long: im Aufwaertstrend nach >= k roten Steinen (Ruecksetzer) bei der ERSTEN GRUENEN Kerze (Markt, +1 Tick Schlupf),
# nur wenn das Ruecksetzer-Tief ueber dem vorigen Tief bleibt (bei streng). Stop 1 Tick unter der letzten roten Kerze, je neuer gruener Kerze 1 Stein hoeher; raus beim Stop
# (= erste rote Kerze), Schlupf 1 Tick. Short spiegelbildlich. Flat am Sitzungsende. MNQ 1,24 Pkt Gebuehr je Runde.
# Vergleich: ohne Strukturfilter (jeder Ruecksetzer-Umkehrstein, beide Richtungen) und GEGEN die Struktur. Lernen = erste 2/3 der Tage, Test = letztes 1/3.
import sys, glob, os, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
from metriken import kennzahlen
TK = 0.25
@numba.njit
def steine(px, box):
    """Klassische Renko-Steine aus Ticks (Umkehr = 2 Steine). Liefert je Stein: Tick-Index der Fertigstellung, Richtung, Unter- und Oberkante."""
    n = len(px); I = np.empty(n, np.int64); D = np.empty(n, np.int64); LO = np.empty(n); HI = np.empty(n); k = 0; base = px[0]; rich = 0
    for i in range(n):
        p = px[i]
        while True:
            if rich >= 0 and p >= base + box: lo = base; base = base + box; rich_n = 1
            elif rich <= 0 and p <= base - box: lo = base - box; base = base - box; rich_n = -1
            elif rich == 1 and p <= base - 2 * box: lo = base - 2 * box; base = base - 2 * box; rich_n = -1
            elif rich == -1 and p >= base + 2 * box: lo = base + box; base = base + 2 * box; rich_n = 1
            else: break
            I[k] = i; D[k] = rich_n; LO[k] = lo; HI[k] = lo + box; k += 1; rich = rich_n
    return I[:k], D[:k], LO[:k], HI[:k]
@numba.njit
def renko_lauf(px, ts, box_t, modus, min_pb, gegen, t_ende):
    """modus 0 = ohne Struktur, 1 = nur BOS-Trend, 2 = BOS + hoeheres Hoch/Tief (streng). Ergebnis: Einstiegszeit, Ausstiegszeit, Richtung, Punkte brutto."""
    box = box_t * TK; I, D, LO, HI = steine(px, box); nb = len(I)
    cap = nb + 5; o0 = np.empty(cap, np.int64); o1 = np.empty(cap, np.int64); od = np.empty(cap, np.int64); op = np.empty(cap); k = 0
    sh_p = np.nan; sh_l = np.nan; sl_p = np.nan; sl_l = np.nan; trend = 0; lauf = 0; prev = 0
    pos = 0; e = 0.0; stp = 0.0; te = 0; j = 0
    for i in range(len(px)):
        p = px[i]
        if pos != 0:
            hit = (pos == 1 and p <= stp) or (pos == -1 and p >= stp)
            if hit or ts[i] >= t_ende:
                x = ((min(p, stp) if pos == 1 else max(p, stp)) if hit else p) - pos * TK
                g = (x - e) * pos; od[k] = -pos if gegen else pos; op[k] = -g if gegen else g; o0[k] = te; o1[k] = ts[i]; k += 1; pos = 0
        if ts[i] >= t_ende: break
        while j < nb and I[j] == i:
            d = D[j]; lo = LO[j]; hi = HI[j]
            flip = prev != 0 and d != prev
            if flip and d == -1: sh_p = sh_l; sh_l = lo + box if False else HI[j - 1]      # Hoch = Oberkante letzter gruener Stein
            if flip and d == 1: sl_p = sl_l; sl_l = LO[j - 1]                              # Tief = Unterkante letzter roter Stein
            if d == 1 and not np.isnan(sh_l) and hi > sh_l: trend = 1                      # Break of Structure hoch
            if d == -1 and not np.isnan(sl_l) and lo < sl_l: trend = -1                    # Break of Structure runter
            pb = lauf                                                                       # Laenge der Gegenbewegung vor dem Wechsel
            lauf = (lauf + 1) if d == prev else 1
            if pos == 1 and d == 1: stp += box                                              # Trail je gruener Stein
            if pos == -1 and d == -1: stp -= box
            if pos == 0 and flip and pb >= min_pb:
                if d == 1:
                    ok = modus == 0 or (trend == 1 and (modus == 1 or (not np.isnan(sl_p) and not np.isnan(sh_p) and sl_l > sl_p and sh_l > sh_p)))
                    if ok: pos = 1; e = p + TK; stp = sl_l - TK; te = ts[i]
                else:
                    ok = modus == 0 or (trend == -1 and (modus == 1 or (not np.isnan(sl_p) and not np.isnan(sh_p) and sh_l < sh_p and sl_l < sl_p)))
                    if ok: pos = -1; e = p - TK; stp = sh_l + TK; te = ts[i]
            prev = d; j += 1
    return o0[:k], o1[:k], od[:k], op[:k]
SITZ = {"NY-Vormittag 09:30-12:00": ("trades", 570, 720, "2025-09-01"), "NY-Nachmittag 12:00-16:00": ("trades_nachmittag", 720, 960, "2026-01-01"),
        "London 00:00-09:14": ("trades_london", 0, 554, "2026-01-01"), "Asien 18:00-24:00": ("trades_asien", 1080, 1440, "2026-01-01")}
BOX = (4, 6, 8, 12, 16, 24, 32); MOD = {0: "ohne Struktur", 1: "nur BOS", 2: "BOS + HH/HL (streng)"}
rows = []; t0 = time.time()
for sn, (ordner, m0, m1, ab) in SITZ.items():
    FILES = sorted(f for f in glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet") if os.path.basename(f)[:10] >= ab)
    TR = {}; tage = []
    for f in FILES:
        tg = os.path.basename(f)[:10]; ts0 = int(pd.Timestamp(f"{tg} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000; ts1 = ts0 + (m1 - m0) * 60000
        x = pd.read_parquet(f, columns=["price", "t"]); x = x[(x.t >= ts0) & (x.t < ts1)]
        if len(x) < 2000: continue
        tage.append(tg); px, ts = x.price.to_numpy(float), x.t.to_numpy(np.int64)
        # Pinne Renko-Gitter: Gitter beginnt beim ersten Kurs der Sitzung
        for b in BOX:
            for mo in MOD:
                for mpb in (1, 2):
                    for geg in ((False, True) if mo == 2 else (False,)):
                        a, z, d, p = renko_lauf(px, ts, b, mo, mpb, geg, ts1 - 60000)
                        TR.setdefault((b, mo, mpb, geg), []).extend([(tg, (pp - 1.24) * 2, int(dd)) for pp, dd in zip(p, d)])
    nL = int(len(tage) * 2 / 3); grenze = tage[nL] if tage else "9999"
    for (b, mo, mpb, geg), l in TR.items():
        if len(l) < 20: continue
        v = np.array([u for _, u, _ in l]); dt = [t for t, _, _ in l]; Lm = np.array([t < grenze for t in dt])
        zz = kennzahlen(v, dt, tage, f"{sn} | Renko {b} Ticks | {MOD[mo]} | Ruecksetzer >= {mpb}" + (" | GEGEN Struktur" if geg else ""))
        zz["PF_Lernen"] = round(v[Lm & (v > 0)].sum() / max(-v[Lm & (v <= 0)].sum(), 1e-9), 2); zz["PF_Test"] = round(v[~Lm & (v > 0)].sum() / max(-v[~Lm & (v <= 0)].sum(), 1e-9), 2)
        dd_ = np.array([d for _, _, d in l]); zz["PnL_Long_je_Tag"] = round(v[dd_ == 1].sum() / len(tage), 1); zz["PnL_Short_je_Tag"] = round(v[dd_ == -1].sum() / len(tage), 1)
        zz.update(Sitzung=sn, Box=b, Modus=MOD[mo], min_PB=mpb, gegen=geg); rows.append(zz)
    print(sn, len(tage), "Tage", f"{time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R.to_csv("nacht/r357_renko_struktur.csv", index=False)
pd.set_option("display.width", 400); pd.set_option("display.max_rows", 400); pd.set_option("display.max_colwidth", 80)
spalten = ["Strategie", "Zeitraum", "Trades_je_Tag", "Winrate", "Profitfaktor", "PF_Lernen", "PF_Test", "Schnitt_je_Trade", "PnL_je_Tag", "PnL_Long_je_Tag", "PnL_Short_je_Tag",
           "max_Gewinnserie", "max_Verlustserie", "bester_Tag", "schlechtester_Tag", "max_Plus_Tage_Serie", "max_Einkommen_Serie", "max_Minus_Tage_Serie", "max_Rueckgang"]
for sn, g in R.groupby("Sitzung", sort=False):
    print(f"\n######## {sn}")
    print(g[(g.Modus == "BOS + HH/HL (streng)") & (g.min_PB == 1) & (~g.gegen)][spalten].to_string(index=False))
    print("  Vergleich je Steingroesse (Ruecksetzer >= 1): PF streng | nur BOS | ohne Struktur | GEGEN Struktur")
    for b in BOX:
        q = g[(g.Box == b) & (g.min_PB == 1)]
        f_ = lambda m, ge=False: q[(q.Modus == m) & (q.gegen == ge)].Profitfaktor.round(2).tolist()
        print(f"   {b:3d} Ticks: {f_('BOS + HH/HL (streng)')} | {f_('nur BOS')} | {f_('ohne Struktur')} | {f_('BOS + HH/HL (streng)', True)}")
