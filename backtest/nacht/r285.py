# Runde 285: WIE LANGE BIS ZUR AUSZAHLUNG? MNQ-Sitzungsplan (echte Pine-Aufstellung L2 P2 C1 B1 W1 N1 I1, News-Regel) auf Lucid 50K Flex, Regeln wie r251.
# Start an JEDEM Handelstag 10/2021 - 2026: Eval (Ziel +3.000, 2.000 Trailing intraday, >= 2 Tage, groesster Tag <= 50 %; geplatzt -> neue Eval sofort)
# -> Funded -> Auszahlungen (5 Tage >= 150 $, Zyklus positiv, 50 % des Gewinns, min. 500, max. 2.000, 90 % Anteil). Gemessen in Handelstagen und Kalenderwochen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
p, t, _ = baue(dict(L=(2, 0, 0), P=(2, 0, 0), C=1, B=1, W=1, N3=1, I=1), True)
D = pd.to_datetime(pd.Series(TAGE)); N = len(TAGE)
def pfad(s):
    n = s; ev_vers = 0; geb = 0.0
    while True:                                                    # Eval-Versuche
        ev_vers += 1; geb += 150; bal = peak = 0.0; tage = 0; maxtag = 0.0; ok = False
        while n < N:
            if bal + t[n] <= peak - 2000: n += 1; break
            bal += p[n]; peak = max(peak, bal); n += 1
            if p[n - 1] != 0: tage += 1; maxtag = max(maxtag, p[n - 1])
            if bal >= 3000 and tage >= 2 and maxtag <= 0.5 * bal: ok = True; break
        if ok or n >= N: break
    if not ok: return None
    f0 = n; bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []; platzt = None
    while n < N and len(aus) < 5:
        if bal + t[n] <= min(peak - 2000, 100.0): platzt = n; n += 1; break
        bal += p[n]; zyk += p[n]; peak = max(peak, bal); gt += p[n] >= 150; n += 1
        if gt >= 5 and zyk > 0 and 0.5 * bal >= 500:
            b_ = min(0.5 * bal, 2000.0); aus.append((n - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
    return dict(start=s, eval_ende=f0, versuche=ev_vers, geb=geb, aus=aus, platzt=platzt, offen=n >= N and platzt is None and len(aus) < 5)
R = [pfad(s) for s in range(N - 20)]
wo = lambda a, b: (D[b] - D[a]).days / 7
rows = []
for r in R:
    if r is None: continue
    z = dict(start=TAGE[r["start"]], jahr=TAGE[r["start"]][:4], versuche=r["versuche"], eval_HT=r["eval_ende"] - r["start"], eval_Wo=wo(r["start"], r["eval_ende"]))
    if r["aus"]:
        a0 = r["aus"][0][0]; z.update(erste_HT=a0 - r["start"], erste_Wo=wo(r["start"], a0), funded_bis_erste_Wo=wo(r["eval_ende"], a0), betrag1=r["aus"][0][1],
                                     n_aus=len(r["aus"]), summe=sum(b for _, b in r["aus"]))
        if len(r["aus"]) > 1: z["abstand_Wo"] = np.mean([wo(r["aus"][k - 1][0], r["aus"][k][0]) for k in range(1, len(r["aus"]))])
    elif r["platzt"] is not None: z["funded_geplatzt_ohne_Auszahlung"] = True
    else: z["noch_offen"] = True
    rows.append(z)
X = pd.DataFrame(rows); X.to_csv("nacht/r285_auszahlungsdauer.csv", index=False)
q = lambda s: f"Median {s.median():.1f} | 25 % schneller als {s.quantile(.25):.1f} | 25 % langsamer als {s.quantile(.75):.1f} | schlechteste 10 % > {s.quantile(.9):.1f}"
fert = X[X.start <= "2025-12-31"]
print(f"{len(X)} Starttage 10/2021-2026 (fuer Statistik: Start bis 12/2025, {len(fert)} Pfade)\n")
print("1) EVAL bestehen (inkl. neuer Versuche nach Platzen):")
print("   Wochen:", q(fert.eval_Wo)); print("   Versuche:", fert.versuche.value_counts(normalize=True).sort_index().round(2).to_dict(), f"| Median Gebuehren {fert.versuche.median() * 150:.0f} $")
fa = fert[fert.erste_Wo.notna()]
print(f"\n2) Funded-Konto -> ERSTE Auszahlung erreicht: {len(fa) / len(fert):.0%} (vorher geplatzt: {fert.get('funded_geplatzt_ohne_Auszahlung', pd.Series()).fillna(False).astype(bool).mean():.0%})")
print("   Wochen ab Funded:", q(fa.funded_bis_erste_Wo))
print("\n3) GESAMT: Start -> erstes Geld auf dem Konto (nur Pfade mit Auszahlung):")
print("   Wochen:", q(fa.erste_Wo)); print(f"   Betrag erste Auszahlung (90 %): Median {fa.betrag1.median():,.0f} $")
print("\n4) Danach: Abstand zwischen Auszahlungen (Wochen):", q(fa.abstand_Wo.dropna()))
print(f"   Auszahlungen je Funded-Konto (max. 5): Median {fa.n_aus.median():.0f}, Summe Median {fa.summe.median():,.0f} $")
print("\n5) Nach Startjahr (Median Wochen bis erstes Geld | Anteil mit Auszahlung):")
for j, g in X.groupby("jahr"):
    print(f"   {j}: {g.erste_Wo.median():5.1f} Wochen | {g.erste_Wo.notna().mean():.0%} ({len(g)} Starts)")
