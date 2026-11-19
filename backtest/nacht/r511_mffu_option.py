# Runde 511: MFFU Builder 50K als "Option": Erwartungswert je Jahr OHNE Handelsvorteil (Zufallshandel, brutto PF 1,0, Kosten 0,07 R je Trade
# ~ MGC bei 2026-Volatilitaet) - in Abhaengigkeit von Risiko je Trade, Trades je Tag und Ziel (RR). Regeln wie r486 (Eval 107 $, Ziel 3.000, MLL 2.000 EOD
# nachlaufend, Tagespause -1.000; Funded: Puffer 2.100, Auszahlung ab 2.600, max 2.000, 48 h, >= 2 Gewinntage, Konsistenz 50 %, 80 % an Trader).
# kante = Erwartung je Trade NACH Kosten: -0,07 R = kein Vorteil (Zufall), 0 = Nullsumme nach Kosten, +0,05 R = kleiner echter Vorteil.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r486_mffu_builder import simuliere
rng = np.random.default_rng(511); TAGE = 252; LAEUFE = 800
daten = pd.bdate_range("2027-01-04", periods=TAGE).strftime("%Y-%m-%d")
def lauf(risiko, n_tag, rr, kante, kosten=0.07):
    p = (1 + kante + kosten) / (1 + rr)          # Trefferquote so, dass Erwartung je Trade = kante (in R) nach Kosten
    res = []
    for _ in range(LAEUFE):
        tage = []
        for d in daten:
            k = rng.random(n_tag) < p; tage.append((d, list((np.where(k, rr, -1.0) - kosten) * risiko)))
        res.append(simuliere(tage, 0, max_tage=TAGE))
    r = pd.DataFrame(res)
    return dict(risiko=risiko, trades_tag=n_tag, rr=rr, kante=kante, p_treffer=round(p, 3), netto_median=r.netto.median(), netto_mittel=r.netto.mean(),
                p_netto_plus=(r.netto > 0).mean(), p_auszahlung=(r.Auszahlungen > 0).mean(), auszahlungen_mittel=r.Auszahlungen.mean(),
                evals_mittel=r.Evals.mean(), wochen_mit_auszahlung=r["Wochen_mit_Auszahlung_%"].mean())
zeilen = []
for kante in (-0.07, 0.0, 0.05):
    for rr in (1.0, 2.0):
        for n_tag in (1, 2):
            for risiko in (150, 250, 400, 600, 900):
                z = lauf(risiko, n_tag, rr, kante); zeilen.append(z)
                print(f"Kante {kante:+.2f} R | RR {rr} | {n_tag} Trade/Tag | Risiko {risiko:>4} $: Netto/Jahr Mittel {z['netto_mittel']:>7,.0f} $ (Median {z['netto_median']:>7,.0f}) | "
                      f"P(netto>0) {z['p_netto_plus']:.0%} | P(mind. 1 Auszahlung) {z['p_auszahlung']:.0%} | Auszahlungen {z['auszahlungen_mittel']:.1f} | Evals {z['evals_mittel']:.1f} | "
                      f"Wochen mit Auszahlung {z['wochen_mit_auszahlung']:.0f} %", flush=True)
pd.DataFrame(zeilen).to_csv("nacht/r511_mffu_option.csv", index=False)
