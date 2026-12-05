# r829: Mitternachts-Neustart der Rueckkauf-Positionen (FTMO-Tagesgrenze inkl. offener Verluste). Vorab r829_vorab.json (Commit f5fa61d).
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r829_neustart.py
import itertools, numpy as np, pandas as pd
src = open("r828_carry.py").read(); exec(src[:src.index('q("r828 - FTMO')])                # carry_von, TR9, cR9, cFO, Kern, V3, FO, r9a, rest, zeile(), flotte ...
LOG.clear()
def neustart_von(trades, anteil=0.10, konto=100000.0, kost_pkt=1.5):
    """carry_eff (Offenbetrag nach Neustart) und Neustart-Kosten je Tag. Neustart nur werktags, nur Positionen im Minus."""
    ce, ko = np.zeros(n), np.zeros(n); nenn = anteil * konto
    for e, x in trades:
        st = nenn / c[e]; basis = c[e]; kum = -st * 0.75                                        # bisher verbuchter Verlust durch Neustarts (Basis wandert mit)
        for i in range(e, x):
            fl = st * (c[i] - basis) - st * 0.75 - nenn * SWAP * (dat[i] - dat[e]).days if basis == c[e] else st * (c[i] - basis)
            wochenende = (dat[i + 1] - dat[i]).days > 1
            if fl < 0 and not wochenende:
                ko[i + 1] -= st * kost_pkt; basis = c[i]                                         # schliessen + neu eroeffnen zum (ungefaehren) Schlusskurs
            else: ce[i + 1] += fl
    return pd.Series(ce, index=dat).reindex(alle_idx).fillna(0), pd.Series(ko, index=dat).reindex(alle_idx).fillna(0)
ceR9, koR9 = neustart_von(TR9)
ceFO, koFO = neustart_von([(e, x) for e, pe, x, px in K["K3_Vor_FOMC"]])
q("r829 - FTMO 100K Swing, Nasdaq-EA, richtige Tagesgrenze (offene Verluste zaehlen), MIT Mitternachts-Neustart der Rueckkauf-Positionen im Minus")
q(f"  Rueckkauf 10 %/Regel: Neustarts kosten {-koR9.sum() / JAHRE:,.0f} $/Jahr | Offenbetrag nach Neustart schlimmster {ceR9.min():+,.0f} $ (ohne Neustart {cR9.min():+,.0f} $)")
druck(zeile("r828-Empfehlung (R9 5 %, ohne Neustart)", Kern + V3 + 0.5 * r9a, 0.5 * cR9))
G = {"Kern": (0.5, 1, 1.5), "V3": (0.5, 1, 1.5), "R9": (0.5, 1, 1.5, 2), "FO": (0, 3)}; Z = []
for g in itertools.product(*G.values()):
    y = g[0] * Kern + g[1] * V3 + g[2] * (r9a + koR9) + g[3] * (FO + koFO); cr = g[2] * ceR9 + g[3] * ceFO
    z = zeile(f"Kern {g[0]:g} V3 {g[1]:g} R9 {10 * g[2]:g}% FOMC {10 * g[3]:g}% +Neustart", y, cr); z["g"] = g; Z.append(z)
D = pd.DataFrame(Z); ok = D[(D.verl <= 0.10) & (D.schl > 0) & (D.schutz <= 1.0)]
q(f"\n  {len(D)} Kombinationen, zulaessig {len(ok)}. Beste Mediane:")
for _, z in ok.sort_values("med", ascending=False).head(8).iterrows(): druck(z)
emp = ok[ok.med >= 0.95 * ok.med.max()].sort_values("dd").iloc[0]; q("  EMPFEHLUNG:"); druck(emp); g = emp.g
q("\n  Stress V3 x0,65 (MT5-Cash-Test):")
s_emp = zeile("Empfehlung, V3 x0,65", g[0] * Kern + 0.65 * g[1] * V3 + g[2] * (r9a + koR9) + g[3] * (FO + koFO), g[2] * ceR9 + g[3] * ceFO); druck(s_emp)
s_alt = zeile("r828-Empfehlung, V3 x0,65", Kern + 0.65 * V3 + 0.5 * r9a, 0.5 * cR9); druck(s_alt)
druck(zeile("Empfehlung + Gold/BTC/USDJPY", g[0] * Kern + g[1] * V3 + g[2] * (r9a + koR9) + g[3] * (FO + koFO) + rest, g[2] * ceR9 + g[3] * ceFO))
r828med = 33139
besser = emp.med > r828med and emp.verl <= 0.10 and s_emp["verl"] <= 0.10 and s_emp["med"] > s_alt["med"]
q(f"\n=============== ERGEBNIS r829: Empfehlung {emp.nm} | Median {emp.med:+,.0f} (r828 {r828med:+,}) | Stress V3x0,65 {s_emp['med']:+,.0f} vs {s_alt['med']:+,.0f} -> "
  + ("BESSER -> umsetzen" if besser else "NICHT BESSER"))
D.drop(columns="g").to_csv("r829_gitter.csv", index=False); open("r829_log.txt", "w").write("\n".join(LOG) + "\n")
