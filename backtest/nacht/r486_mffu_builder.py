# Runde 486: MFFU Builder 50K nach den Regeln der Webseite (Stand 19.11.2026), simuliert mit echten Trade-Folgen.
# Eval: Ziel +3.000 $, MLL 2.000 $ EOD-nachlaufend (stoppt bei Start+100), Bruch wenn Kontostand nach einem Trade < MLL,
#       Tagesverlust 1.000 $ = weiche Pause (Rest des Tages kein Trade), keine Konsistenz, mind. 2 Handelstage.
# Funded (Sim): Start 0, MLL -2.000 $ EOD-nachlaufend bis +100; erste Auszahlung wenn Kontostand >= 2.100 + 500;
#       Auszahlung = min(Kontostand - 2.100, 2.000), fruehestens 48 h nach der letzten, >= 2 Handelstage mit Gewinn im Zyklus (Annahme),
#       Konsistenz: bester Tag <= 50 % des Zyklusgewinns; 80 % an den Trader; nach 5 Auszahlungen -> Live (hier: Zaehlung endet, neues Konto).
# Eval-Preis 107 $ (mit 30 % Rabatt; Liste 153 $), bei jedem Bruch neue Eval. Start jede Woche (rollierend) -> Verteilung.
import sys, numpy as np, pandas as pd

def simuliere(tage, start_idx, eval_preis=107.0, max_tage=260):
    """tage: Liste (datum, [pnl je Trade in Tagesreihenfolge]). Rueckgabe: Kennzahlen eines Durchlaufs ab start_idx (max_tage Handelstage)."""
    phase = "eval"; bal = 0.0; spitze = 0.0; evals = 1; kosten = eval_preis; auszahl = []; letzte_ausz = None
    zyklus_tage = []; tage_gehandelt = 0; i = start_idx; ende = min(len(tage), start_idx + max_tage); wochen = set()
    while i < ende:
        datum, trades = tage[i]; mll = max(spitze - 2000.0, -2000.0); mll = min(mll, 100.0)
        tag_pnl = 0.0; gebrochen = False
        for p in trades:
            if tag_pnl <= -1000.0: break                       # weiche Tagespause
            bal += p; tag_pnl += p
            if bal < mll: gebrochen = True; break
        if trades: tage_gehandelt += 1
        if gebrochen:                                         # neues Konto (neue Eval)
            evals += 1; kosten += eval_preis; phase = "eval"; bal = 0.0; spitze = 0.0; tage_gehandelt = 0; zyklus_tage = []; letzte_ausz = None
            i += 1; continue
        spitze = max(spitze, bal)                             # EOD-Hoch fuer nachlaufende MLL
        if phase == "eval":
            if bal >= 3000.0 and tage_gehandelt >= 2:
                phase = "funded"; bal = 0.0; spitze = 0.0; zyklus_tage = []; letzte_ausz = None
        else:
            if trades: zyklus_tage.append(tag_pnl)
            d = pd.Timestamp(datum)
            frei = letzte_ausz is None or (d - letzte_ausz).days >= 2
            gewinn_tage = sum(1 for x in zyklus_tage if x > 0)
            zyk_gewinn = sum(zyklus_tage); bester = max(zyklus_tage) if zyklus_tage else 0.0
            if frei and bal >= 2600.0 and gewinn_tage >= 2 and zyk_gewinn > 0 and bester <= 0.5 * zyk_gewinn:
                betrag = min(bal - 2100.0, 2000.0); bal -= betrag; auszahl.append((d, 0.8 * betrag)); letzte_ausz = d; zyklus_tage = []
                wochen.add(d.isocalendar()[:2])
                if len(auszahl) % 5 == 0:                     # nach 5 Sim-Auszahlungen Live; hier vereinfachend weiter wie Sim
                    pass
        i += 1
    n_wochen = max(1, (pd.Timestamp(tage[ende - 1][0]) - pd.Timestamp(tage[start_idx][0])).days / 7)
    netto = sum(a for _, a in auszahl) - kosten
    return {"Auszahlungen": len(auszahl), "ausgezahlt": sum(a for _, a in auszahl), "Eval_Kosten": kosten, "Evals": evals, "netto": netto,
            "Wochen_mit_Auszahlung_%": 100 * len(wochen) / n_wochen, "Netto_je_Monat": netto / (n_wochen / 4.345),
            "erste_Auszahlung_Tag": (auszahl[0][0] - pd.Timestamp(tage[start_idx][0])).days if auszahl else np.nan}

def auswerten(name, tage, max_tage=260, schritt=5):
    res = [simuliere(tage, s, max_tage=max_tage) for s in range(0, max(1, len(tage) - max_tage), schritt)]
    d = pd.DataFrame(res)
    print(f"{name}: {len(d)} Startzeitpunkte (je {max_tage} Handelstage) | Auszahlungen Median {d.Auszahlungen.median():.0f} | "
          f"Wochen mit Auszahlung Median {d['Wochen_mit_Auszahlung_%'].median():.0f} % | Netto/Monat Median {d.Netto_je_Monat.median():,.0f} $ "
          f"(25 % {d.Netto_je_Monat.quantile(0.25):,.0f} / 75 % {d.Netto_je_Monat.quantile(0.75):,.0f}) | Evals Median {d.Evals.median():.0f} | "
          f"erste Auszahlung nach {d.erste_Auszahlung_Tag.median():.0f} Tagen", flush=True)
    return d

if __name__ == "__main__":
    # Sitzungsplan-Trades (r252, 2021-09..2026-09, je Baustein 1 Kontrakt MNQ, $ inkl. Kosten); Plan-Groessen L2 P2 Rest 1, skaliert mit Faktor
    roh = pd.read_pickle("nacht/r252_trades.pkl")["NEU"]; gr = {"L": 2, "P": 2}
    zeilen = [(d, int(t), k, float(p) * gr.get(k, 1)) for k, v in roh.items() for (d, t, _r, p) in v]
    df = pd.DataFrame(zeilen, columns=["datum", "zeit", "baustein", "pnl"]).sort_values(["datum", "zeit"])
    for faktor in (1, 2, 3):
        tage = [(d, list(g.pnl * faktor)) for d, g in df.groupby("datum", sort=True)]
        auswerten(f"Sitzungsplan x{faktor} (MNQ, {2 * faktor}/{2 * faktor}/{faktor}.. Micros)", tage)
