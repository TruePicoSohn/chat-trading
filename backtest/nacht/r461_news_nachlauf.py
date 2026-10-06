# Runde 461 (Nutzer: "mehr neue Ideen auf 1m"): NEWS-NACHLAUF auf 5 Jahren echter MNQ-1-Min-Daten (2021-09..2026-09).
#   Termine aus kalender.py: CPI/NFP 08:30 NY, FOMC 14:00 NY. Erste Reaktion = Bewegung von 1 Min vor bis X Min nach dem Termin (X = 1/5/15).
#   Einstieg am Ende von X Min (Markt naechste Kerze +1 Tick) MIT bzw. GEGEN die erste Reaktion; Ausstieg nach H Min (15/30/60/120) oder Stop k x Reaktion (1/2, Stop +1 Tick).
#   Nur wenn |Reaktion| >= Mindestgroesse (0 / 0,5 / 1 Tages-ATR-Anteil). 0,5 Pkt Gebuehr. Lernen 2/3 (bis ~2025-01) / Test 1/3. Kontrolle: gleiche Regel an Nicht-News-Tagen zur selben Uhrzeit.
import sys, itertools; sys.path.insert(0, "nacht"); _s = open("nacht/r448_genetik_5jahre.py").read(); exec(_s[:_s.rindex('\nif __name__')])
from kalender import NFP, CPI, FOMC
def handel(B, idx_a, d, H, stopd):
    O, Hh, L, C = B["O"], B["H"], B["L"], B["C"]; tag = B["tag"]; e = O[idx_a] + d * TK; s = e - d * stopd
    for j in range(idx_a, min(idx_a + H, len(O) - 1) + 1):
        if tag[j] != tag[idx_a]: return (C[j - 1] - d * TK - e) * d - 0.5
        if (d == 1 and L[j] <= s) or (d == -1 and Hh[j] >= s): return ((min(O[j], s) if d == 1 else max(O[j], s)) - d * TK - e) * d - 0.5
    return (C[min(idx_a + H, len(O) - 1)] - d * TK - e) * d - 0.5
if __name__ == "__main__":
    pd.set_option("display.width", 250); B, t, DATEN = lade5(); tag = B["tag"]; tod = B["tod"]; datum = np.array([d[2:12] for d in DATEN])[tag]
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); kal = ny.strftime("%Y-%m-%d").to_numpy(); mi = (ny.hour * 60 + ny.minute).to_numpy()
    tage = np.unique(tag); gL = DATEN[tages := tage[int(len(tage) * 2 / 3)]][2:12]
    tr_ = np.maximum(B["H"] - B["L"], 0.25); dspan = pd.Series(B["H"]).groupby(tag).max() - pd.Series(B["L"]).groupby(tag).min(); atrd = dspan.rolling(20, min_periods=5).mean().shift(1)
    pos = {}; [pos.setdefault((k, m), i) for i, (k, m) in enumerate(zip(kal, mi))]
    rows = []
    for art, termine, zeit in (("CPI", CPI, 510), ("NFP", NFP, 510), ("FOMC", FOMC, 840)):
        alle_tage = sorted(set(kal)); kontroll = [d for d in alle_tage if d not in (NFP | CPI | FOMC) and pd.Timestamp(d).dayofweek < 5]
        for X, mode, H, k, mind in itertools.product((1, 5, 15), ("mit", "gegen"), (15, 30, 60, 120), (1.0, 2.0), (0.0, 0.05, 0.1)):
            erg = {"news": [], "kontrolle": []}
            for gruppe, tl in (("news", sorted(termine)), ("kontrolle", kontroll)):
                for d in tl:
                    i0 = pos.get((d, zeit - 1)); i1 = pos.get((d, zeit + X - 1))
                    if i0 is None or i1 is None or i1 + 1 >= len(B["O"]) or tag[i1 + 1] != tag[i0]: continue
                    re = B["C"][i1] - B["C"][i0]; a = atrd.get(tag[i0], np.nan)
                    if not np.isfinite(a) or re == 0 or abs(re) < mind * a: continue
                    d_ = int(np.sign(re)) * (1 if mode == "mit" else -1)
                    erg[gruppe].append((d, handel(B, i1 + 1, d_, H, max(k * abs(re), 4.0)) * 2.0))
            n = erg["news"]
            if len(n) < 20: continue
            v = np.array([x for _, x in n]); dd = np.array([x for x, _ in n]); kv = np.array([x for _, x in erg["kontrolle"]])
            rows.append((art, X, mode, H, k, mind, len(v), (v > 0).mean(), pf(v[dd < gL]), pf(v[dd >= gL]), pf(v), v.mean(), pf(kv) if len(kv) else np.nan))
    R = pd.DataFrame(rows, columns=["Termin", "Reaktion_Min", "Modus", "Halten", "Stop_xReaktion", "Mindest_ATR", "Trades", "WR", "PF_Lernen", "PF_Test", "PF_ges", "USD_je_Trade", "PF_Kontrolle"])
    R.to_csv("nacht/r461_news.csv", index=False)
    print(f"Lernen bis {gL} | {len(R)} Varianten")
    print("Median PF je Termin/Modus (Lernen/Test/Kontrolle):"); print(R.groupby(["Termin", "Modus"])[["PF_Lernen", "PF_Test", "PF_Kontrolle"]].median().round(2).to_string())
    f = R[(R.PF_Lernen >= 1.3)].sort_values("PF_Lernen", ascending=False)
    print(f"\nLernen PF >= 1,3: {len(f)} Varianten, davon Test > 1: {(f.PF_Test > 1).mean() if len(f) else 0:.0%}, Test >= 1,3: {(f.PF_Test >= 1.3).sum()}")
    print(f.head(15).round(2).to_string(index=False))
