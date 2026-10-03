# Runde 325 (Nacht-Zyklus 21): KONTO-REGELN fuer Lucid 50K Flex auf dem echten Sitzungsplan (Tagesergebnis p, Tages-Tal t aus r285; Regeln wie r285).
# A Tagesverlust-Stopp X (Tal <= -X -> Tag = -X)        B Groesse nach Polster ueber der Verlustgrenze (Stufen)       C Eval-Groesse x Funded-Groesse
# D Pause nach grossem Verlusttag (Z, 1-2 Tage)         E Wochen-Verlustgrenze W                                         F nach Auszahlung kleiner bis Polster wieder da
# Kennzahlen je Start-Tag (10/2021-12/2025): erste Auszahlung erreicht, Wochen bis Geld, Eval-Versuche, Auszahlungen, Netto je Pfad (Median/Mittel/25 %).
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r285.py").read().split("R = [pfad")[0]); P0, T0 = p.copy(), t.copy()
WO = pd.Series(pd.to_datetime(pd.Series(TAGE))).dt.strftime("%G-%V").to_numpy()

def pfad2(s, X=None, stufen=None, ev_k=1.0, fu_k=1.0, Z=None, pause=1, W=None, nach_aus=None):
    n = s; ev_vers = 0; geb = 0.0
    def tag(n, k, bal_ab_grenze, sperre):
        if sperre: return 0.0, 0.0
        if stufen is not None:
            k = k * [m for (schw, m) in stufen if bal_ab_grenze >= schw][-1]
        pp, tt = P0[n] * k, T0[n] * k
        if X is not None and tt <= -X: pp = -X; tt = -X
        return pp, tt
    while True:
        ev_vers += 1; geb += 150; bal = peak = 0.0; tage = 0; maxtag = 0.0; ok = False; pz = 0; woche = None; wsum = 0.0
        while n < N:
            grenze = peak - 2000
            if WO[n] != woche: woche = WO[n]; wsum = 0.0
            sperre = pz > 0 or (W is not None and wsum <= -W)
            pp, tt = tag(n, ev_k, bal - grenze, sperre)
            if sperre and pz > 0: pz -= 1
            if bal + tt <= grenze: n += 1; break
            bal += pp; peak = max(peak, bal); wsum += pp; n += 1
            if Z is not None and pp <= -Z: pz = pause
            if pp != 0: tage += 1; maxtag = max(maxtag, pp)
            if bal >= 3000 and tage >= 2 and maxtag <= 0.5 * bal: ok = True; break
        if ok or n >= N: break
    if not ok: return None
    bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []; platzt = None; pz = 0; woche = None; wsum = 0.0; klein = False
    while n < N and len(aus) < 5:
        grenze = min(peak - 2000, 100.0)
        if WO[n] != woche: woche = WO[n]; wsum = 0.0
        sperre = pz > 0 or (W is not None and wsum <= -W)
        k = fu_k * (nach_aus[1] if (nach_aus is not None and klein) else 1.0)
        pp, tt = tag(n, k, bal - grenze, sperre)
        if sperre and pz > 0: pz -= 1
        if bal + tt <= grenze: platzt = n; n += 1; break
        bal += pp; zyk += pp; peak = max(peak, bal); wsum += pp; gt += pp >= 150; n += 1
        if Z is not None and pp <= -Z: pz = pause
        if nach_aus is not None and klein and bal - grenze >= nach_aus[0]: klein = False
        if gt >= 5 and zyk > 0 and 0.5 * bal >= 500:
            b_ = min(0.5 * bal, 2000.0); aus.append((n - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0; klein = nach_aus is not None
    return dict(start=s, versuche=ev_vers, geb=geb, aus=aus, platzt=platzt)

def bewerte_regel(name, **kw):
    R = [pfad2(s, **kw) for s in range(N - 20)]; R = [r for r in R if r is not None and TAGE[r["start"]] <= "2025-12-31"]
    erste_ = [(D[r["aus"][0][0]] - D[r["start"]]).days / 7 for r in R if r["aus"]]; netto = np.array([sum(b for _, b in r["aus"]) - r["geb"] for r in R])
    return dict(Regel=name, erste_Ausz=round(len(erste_) / len(R), 3), Wochen=round(np.median(erste_), 1), Evals=round(np.mean([r["versuche"] for r in R]), 2),
                Auszahl=round(np.mean([len(r["aus"]) for r in R]), 2), Netto_Med=round(np.median(netto)), Netto_Mittel=round(netto.mean()), Netto_25=round(np.percentile(netto, 25)))
if __name__ == "__main__":
    rows = [bewerte_regel("Basis (Plan wie heute)")]
    for X_ in (300, 500, 750, 1000, 1500): rows.append(bewerte_regel(f"A Tagesverlust-Stopp {X_} $", X=X_))
    STUFEN = {"1x bis 1.000 Polster, dann 2x": [(-1e9, 1.0), (1000, 2.0)], "0,5x unter 800 Polster, sonst 1x": [(-1e9, 0.5), (800, 1.0)],
              "0,5x < 800, 1x < 2.500, 2x darueber": [(-1e9, 0.5), (800, 1.0), (2500, 2.0)], "1x bis 2.000, dann 1,5x": [(-1e9, 1.0), (2000, 1.5)],
              "1x bis 3.000, dann 2x": [(-1e9, 1.0), (3000, 2.0)], "0,5x unter 1.200 Polster": [(-1e9, 0.5), (1200, 1.0)]}
    for nm, st in STUFEN.items(): rows.append(bewerte_regel(f"B Polster: {nm}", stufen=st))
    for ek, fk in itertools.product((1.0, 1.5, 2.0, 3.0), (0.5, 1.0, 1.5)):
        if (ek, fk) != (1.0, 1.0): rows.append(bewerte_regel(f"C Eval {ek}x / Funded {fk}x", ev_k=ek, fu_k=fk))
    for Z_, pa in itertools.product((500, 1000, 1500), (1, 2)): rows.append(bewerte_regel(f"D Pause {pa} Tag(e) nach Verlust >= {Z_} $", Z=Z_, pause=pa))
    for W_ in (750, 1000, 1500, 2000): rows.append(bewerte_regel(f"E Wochen-Verlustgrenze {W_} $", W=W_))
    for pol, k in ((1000, 0.5), (1500, 0.5), (1000, 0.75)): rows.append(bewerte_regel(f"F nach Auszahlung {k}x bis Polster {pol} $", nach_aus=(pol, k)))
    R = pd.DataFrame(rows); R.to_csv("nacht/r325_kontoregeln.csv", index=False)
    pd.set_option("display.width", 220); pd.set_option("display.max_rows", 100)
    print(R.to_string(index=False))
