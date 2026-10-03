# Runde 341b: WIE OFT kommt eine Auszahlung? Zeitachse der Lucid-Simulation aus r341 (gleiche Regeln) fuer Plan heute und Plan + NFP (Eval = Aufstellung, Funded = L1 P1).
# Je Start-Tag 10/2021-12/2025: Kalendertage bis Eval bestanden, bis 1. Auszahlung, Abstand zwischen Auszahlungen, Auszahlungen je Monat im Funded-Konto, Betrag je Auszahlung.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r341.py").read()
exec(src.split("namen = list(ROWS)")[0])
exec(open("nacht/r285.py").read().split("R = [pfad")[0].replace('exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])', ""))
DT = pd.to_datetime(pd.Series(TAGE_)).to_numpy()
tage = lambda a, b: (DT[b] - DT[a]) / np.timedelta64(1, "D")
def zeitachse(comb):
    pe, te, _ = konto_ex(sum((ROWS[c] for c in comb), []))
    pf_, tf_, _ = konto_ex(sum(((ROWS_F[c] if c in ROWS_F else ROWS[c]) for c in comb), []))
    Z = []
    for s in range(N - 20):
        if TAGE_[s] > "2025-12-31": break
        n_ = s
        while True:
            bal = peak = 0.0; tg = 0; mx = 0.0; ok = False
            while n_ < N:
                if bal + te[n_] <= peak - 2000: n_ += 1; break
                bal += pe[n_]; peak = max(peak, bal); n_ += 1
                if pe[n_ - 1] != 0: tg += 1; mx = max(mx, pe[n_ - 1])
                if bal >= 3000 and tg >= 2 and mx <= 0.5 * bal: ok = True; break
            if ok or n_ >= N: break
        if not ok: continue
        f0 = n_; bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []; ende = None
        while n_ < N and len(aus) < 5:
            if bal + tf_[n_] <= min(peak - 2000, 100.0): ende = n_; n_ += 1; break
            bal += pf_[n_]; zyk += pf_[n_]; peak = max(peak, bal); gt += pf_[n_] >= 150; n_ += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500: b_ = min(0.5 * bal, 2000.0); aus.append((n_ - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
        if ende is None: ende = min(n_, N) - 1
        Z.append(dict(eval_tage=tage(s, f0), erste=tage(s, aus[0][0]) if aus else np.nan, n=len(aus), abst=[tage(aus[k][0], aus[k + 1][0]) for k in range(len(aus) - 1)],
                      funded_monate=max(tage(f0, ende), 1) / 30.44, betr=[b for _, b in aus], platzt=len(aus) < 5 and ende < N - 1))
    return Z
for kb in ("L P C B W N3 I", "L P C B W N3 I NFP"):
    Z = zeitachse(kb.split()); ab = np.concatenate([z["abst"] for z in Z]); be = np.concatenate([z["betr"] for z in Z])
    fm = np.array([z["funded_monate"] for z in Z]); nn = np.array([z["n"] for z in Z]); er = np.array([z["erste"] for z in Z])
    print(f"\n=== {kb} ({len(Z)} Pfade mit bestandener Eval)")
    print(f"  Eval bestanden nach (Kalendertage): Median {np.median([z['eval_tage'] for z in Z]):.0f}")
    print(f"  1. Auszahlung nach Start (Kalendertage): Median {np.nanmedian(er):.0f}, 25-75 %: {np.nanpercentile(er, 25):.0f}-{np.nanpercentile(er, 75):.0f}")
    print(f"  Abstand zwischen Auszahlungen (Kalendertage): Median {np.median(ab):.0f}, 25-75 %: {np.percentile(ab, 25):.0f}-{np.percentile(ab, 75):.0f}  -> {30.44 / np.median(ab):.2f} pro Monat")
    print(f"  Auszahlungen je Funded-Monat (Summe/Summe): {nn.sum() / fm.sum():.2f}; Funded-Dauer Median {np.median(fm):.1f} Monate; Konto platzt vor 5 Auszahlungen: {np.mean([z['platzt'] for z in Z]):.0%}")
    print(f"  Betrag je Auszahlung (nach 90 %): Median {np.median(be):.0f} $, Mittel {be.mean():.0f} $; je Monat Funded: {be.sum() / fm.sum():.0f} $")
