# Runde 251: "Jeden Monat auszahlen?" - Sitzungsplan (bester Plan r240, News-Regel an) mit 1x..4x Kontrakten auf Lucid 50K Flex.
# Je 12-Monats-Fenster (Start jeden 5. Handelstag 10/2021-09/2025): Eval (Ziel 3.000, EOD-Trailing 2.000 intraday geprueft, min. 2 Tage,
# groesster Tag <= 50 %) -> Funded (Auszahlung nach 5 Tagen >= 150 $ und positivem Zyklus, 50 % des Gewinns, min. 500, max. 2.000, 90 % Anteil,
# Trailing gesperrt bei +100, max. 5 Auszahlungen) -> geplatzt oder fertig -> sofort neue Eval (Gebuehr 150 $; Reset waere 90 $).
# Gezaehlt: Kalendermonate mit Auszahlung (von 12), geplatzte Konten, Netto. Mehrere Konten: dieselbe Strategie auf N Konten, versetzt gestartet.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
p0, t0_, _ = baue(dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1), True)
MON = np.array([x[:7] for x in TAGE])
def konto12(p, t, s0, horiz=250, fee=150.0):
    """liefert (Liste (Tag-Index, Betrag) der Auszahlungen, Anzahl geplatzt, Gebuehren)"""
    n = s0; ende = min(s0 + horiz, len(TAGE)); aus = []; platzt = 0; geb = 0.0
    while n < ende:
        geb += fee; bal = peak = 0.0; tage = 0; maxtag = 0.0; ok = False
        while n < ende:
            if bal + t[n] <= peak - 2000: platzt += 1; n += 1; break
            bal += p[n]; peak = max(peak, bal); n += 1
            if p[n - 1] != 0: tage += 1; maxtag = max(maxtag, p[n - 1])
            if bal >= 3000 and tage >= 2 and maxtag <= 0.5 * bal: ok = True; break
        if not ok: continue
        bal = peak = 0.0; gt = 0; zyk = 0.0; na_ = 0
        while n < ende:
            if bal + t[n] <= min(peak - 2000, 100.0): platzt += 1; n += 1; break
            bal += p[n]; zyk += p[n]; peak = max(peak, bal); gt += p[n] >= 150; n += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500:
                b_ = min(0.5 * bal, 2000.0); aus.append((n - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0; na_ += 1
                if na_ >= 5: break
    return aus, platzt, geb
starts = [i for i in range(0, len(TAGE), 5) if TAGE[i] <= "2025-09-30"]
print(f"{len(starts)} Zwoelf-Monats-Fenster (Start alle 5 Handelstage, 10/2021 - 09/2025)\n")
print("Faktor | Monate mit Auszahlung (von 12): Median / 25 % schlechteste | >= 9 Monate | geplatzt/Jahr | Netto/Jahr Median (5 % schlechteste) | Jahre mit Verlust")
for f in (1.0, 1.5, 2.0, 3.0, 4.0):
    p, t = p0 * f, t0_ * f; M = []; B = []; NET = []
    for s in starts:
        aus, pl, geb = konto12(p, t, s); mon = {MON[i] for i, _ in aus}
        M.append(len(mon)); B.append(pl); NET.append(sum(b for _, b in aus) - geb)
    M, B, NET = np.array(M), np.array(B), np.array(NET)
    print(f"  x{f:<3} | {np.median(M):4.0f} / {np.percentile(M, 25):4.0f} | {(M >= 9).mean():5.0%} | {B.mean():4.1f} | {np.median(NET):8,.0f} $ ({np.percentile(NET, 5):8,.0f} $) | {(NET < 0).mean():4.0%}")
print("\nMEHRERE KONTEN (gleiche Strategie x1, Konten um je ~1 Monat versetzt gestartet, danach jedes Konto sofort neu nach Platzen/Ende):")
for nk in (1, 2, 3, 5):
    M = []; NET = []; B = []
    for s in starts:
        mon = set(); net = 0.0; pl_ = 0
        for k in range(nk):
            s_k = s + 21 * k
            if s_k >= len(TAGE): continue
            aus, pl, geb = konto12(p0, t0_, s_k, horiz=250 - 21 * k); mon |= {MON[i] for i, _ in aus}; net += sum(b for _, b in aus) - geb; pl_ += pl
        M.append(len(mon)); NET.append(net); B.append(pl_)
    M, NET, B = np.array(M), np.array(NET), np.array(B)
    print(f"  {nk} Konto/Konten | Monate mit Auszahlung Median {np.median(M):.0f} (25 % schlechteste {np.percentile(M, 25):.0f}) | >= 9 Monate {(M >= 9).mean():.0%} | geplatzt/Jahr {B.mean():.1f} | Netto/Jahr Median {np.median(NET):,.0f} $ (5 % schlechteste {np.percentile(NET, 5):,.0f} $)")
