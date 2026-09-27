# Runde 191: Ziel "mindestens 1 Auszahlung pro Monat". Paket (Minutenpfad r167, Intraday-Pruefung wie r168) auf N Konten gleichzeitig.
# Konto k startet um k * (Abstand) versetzt; platzt ein Konto oder sind die max. Auszahlungen erreicht -> am naechsten Tag neue Eval.
# Gemessen 2024-01..2026-09 (nach Einlaufzeit): Anteil Monate mit >= 1 Auszahlung, Ø Auszahlung/Monat, Ø Kosten/Monat, netto, laengste Serie ohne Auszahlung.
import sys; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {}; exec(open("nacht/r168.py").read().split("TG = {mn")[0], g); FIRMEN, MIX, tage_ = g["FIRMEN"], g["MIX"], g["tage"]
def konto_strom(T, R, start_idx):
    # Liefert je Tag: Auszahlung ($) und Kosten ($) fuer EIN Platz-Konto, das ab start_idx laeuft und sich selbst neu startet
    A = np.zeros(len(T)); K = np.zeros(len(T)); ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; K[start_idx] += R["fee"]; mon_last = None
    idx = T.index
    for n in range(start_idx, len(T)):
        pnl, tief, hoch = T.pnl.iat[n], T.tief.iat[n], T.hoch.iat[n]
        if ph == "eval" and R["mon"] and idx[n][:7] != mon_last: K[n] += R["mon"]; mon_last = idx[n][:7]
        if pnl == 0 and tief == 0: continue
        if R["dll"] and tief <= -R["dll"]: pnl = -R["dll"]; tief = -R["dll"]
        if R["intra"] and ph == "funded": peak_i = max(peak_i, bal + hoch); grenze = min(peak_i - R["dd"], 0.0)
        else: grenze = 100.0 if hoch_s >= R["dd"] + 100 else hoch_s - R["dd"]
        if bal + tief <= grenze: ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; K[n] += R["fee"]; continue
        bal += pnl; hoch_s = max(hoch_s, bal); best = max(best, pnl)
        if ph == "eval":
            if bal >= R["ziel"] and (R["kons"] is None or best <= R["kons"] * bal): ph = "funded"; K[n] += R["akt"]; bal = hoch_s = peak_i = 0.0; gt = 0; na = 0
        else:
            gt += pnl >= max(R["gmin"], 1); frei = bal - R["puffer"]
            if gt >= R["nt"] and frei > 500:
                b = min(R["ant"] * frei, R["cap"]); A[n] += R["split"] * b; bal -= b; gt = 0; na += 1
                if na >= R["maxa"]: ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; K[n] += R["fee"]
    return A, K
AUSW = [("Apex EOD 150K", "gleich", 3), ("Lucid Flex 150K", "r153-Mix", 1), ("Tradeify Select Flex 150K", "gleich", 4), ("Lucid Flex 50K", "gleich", 2)]
TG = {}; rows = []
for fn, mn, k in AUSW:
    if mn not in TG: TG[mn] = tage_(MIX[mn])
    T = TG[mn][TG[mn].index >= "2023-06"] * k; mon = T.index.str[:7]
    for N in (1, 2, 3, 4, 6):
        for abstand in (10, 21):                               # Handelstage zwischen den Konto-Starts
            A = np.zeros(len(T)); K = np.zeros(len(T))
            for j in range(N):
                a, kk = konto_strom(T, FIRMEN[fn], min(j * abstand, len(T) - 1)); A += a; K += kk
            M = pd.DataFrame({"A": A, "K": K}, index=T.index).groupby(mon).sum(); M = M[M.index >= "2024-01"]
            ohne = (M.A == 0).astype(int); serie = (ohne.groupby((ohne != ohne.shift()).cumsum()).cumsum() * ohne).max()
            rows.append(dict(Firma=fn, Groesse=f"{sum(MIX[mn].values()) * k:.0f} Micros", Konten=N, Abstand_Tage=abstand, Monate_mit_Auszahlung=f"{(M.A > 0).mean():.0%}",
                             Auszahlung_je_Monat=round(M.A.mean()), Kosten_je_Monat=round(M.K.mean()), Netto_je_Monat=round((M.A - M.K).mean()), Laengste_Serie_ohne=int(serie)))
R = pd.DataFrame(rows); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 100); print(R.to_string(index=False))
