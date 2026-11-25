# r611: Nutzer "Fassung 5 mit 5 Konten wuerde Geld bringen oder?" / "man kann auch andere Prop-Firmen nehmen, z. B. Tradeify" - NUR 2021-heute.
# Kern-Bot Fassung 5 mit "nur eine Position" (Empfehlung aus r610), 2 MNQ (Sperre 400 $) bzw. 3 MNQ (Sperre 600 $), strenge Kosten, Trades aus r606/r610.
# Kontoregeln = MFFU-Builder-50K-Modell aus r575 (Eval +3.000 $, MLL 2.000 $ EOD-nachlaufend bis +100 $, Tagesverlust 1.000 $, Auszahlung ab 2.600 $, max. 2.000 $,
# Konsistenz 50 %, 80 % an den Trader), Gebuehr 70 $ EINMALIG je Versuch (wie r590) - als Ersatz fuer eine aehnliche 50K bei Tradeify (deren genaue Zahlen ungeprueft).
# Pruefung des Verlustlimits: (a) "nach Trade-Ende" wie r575 (optimistisch: Zwischenverlust offener Trades nicht geprueft), (b) "voller Stop" (pessimistisch: jeder Trade
# koennte erst bis zum Stop laufen -> Bruch, wenn Kontostand - Stop-Risiko < Limit). Start an jedem Monatsersten 2021-01..2025-11, je 12 Monate.
# Alle Konten handeln DIESELBEN Trades -> 5 Konten = exakt 5 x ein Konto (Gewinne UND Brueche gleichzeitig) - per Selbsttest geprueft.
import sys; sys.argv = ["x"]; exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0])
EPOCHE = pd.Timestamp("2000-01-01"); pd.set_option("display.width", 250)

def konto(kal, tr, i0, i1, preis=70.0, pess=False, n_konten=1):
    """tr: dict TAG -> Liste (usd, risiko_usd) in Zeitfolge (je Konto). Rueckgabe: Monat -> [Auszahlung Trader, Gebuehren], Versuche, Auszahlungen."""
    mon = {}; ph = "eval"; bal = peak = 0.0; versuche = 1; ndays = 0; zyk = []; letzte = None; anz = 0
    def buche(t, a=0.0, g=0.0):
        k = (EPOCHE + pd.Timedelta(days=int(t))).strftime("%Y-%m"); x = mon.setdefault(k, [0.0, 0.0]); x[0] += a * n_konten; x[1] += g * n_konten
    buche(kal[i0], g=preis)
    for i in range(i0, i1):
        t = kal[i]; mll = min(max(peak - 2000.0, -2000.0), 100.0); tag = 0.0; bruch = False; geh = False
        for usd, risk in tr.get(t, ()):
            if tag <= -1000.0: break
            if pess and bal - risk < mll: bruch = True; break
            bal += usd; tag += usd; geh = True
            if bal < mll: bruch = True; break
        if bruch:
            versuche += 1; buche(t, g=preis); ph = "eval"; bal = peak = 0.0; ndays = 0; zyk = []; letzte = None; continue
        peak = max(peak, bal); ndays += geh
        if ph == "eval":
            if bal >= 3000.0 and ndays >= 2: ph = "funded"; bal = peak = 0.0; zyk = []; letzte = None
        else:
            if geh: zyk.append(tag)
            zg = sum(zyk); gew = sum(1 for x in zyk if x > 0)
            if (letzte is None or t - letzte >= 2) and bal >= 2600.0 and gew >= 2 and zg > 0 and max(zyk) <= 0.5 * zg:
                b = min(bal - 2100.0, 2000.0); bal -= b; buche(t, a=0.8 * b); letzte = t; zyk = []; anz += 1
    return mon, versuche, anz

kal = np.array(sorted(int(t) for t in np.unique(TAG[MI == 600]) if 2021 <= pd.Series(JA, index=TAG).groupby(level=0).first().get(t, 0) <= 2026))
starts = [int(np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m:02d}-01") - EPOCHE).days)[0]) for y in range(2021, 2026) for m in range(1, 13) if (y, m) <= (2025, 11)]
z = []
for q, lim in ((2, 400.0), (3, 600.0)):
    P = dict(BASIS, eine=True, qty=q, limit=lim); X = g2["regeln"](kandidaten(P, 2021, 2026), P); tr = {}
    for r in X.itertuples(): tr.setdefault(int(r.tag), []).append((r.usd, r.risk))
    for pess in (False, True):
        erg = []
        for i0 in starts:
            i1 = int(np.searchsorted(kal, kal[i0] + 365)); mon, v, a = konto(kal, tr, i0, i1, pess=pess)
            netto = sum(x[0] - x[1] for x in mon.values()); erg.append((netto, v, a, sum(x[0] for x in mon.values()), sum(1 for x in mon.values() if x[0] > 0)))
            if q == 3 and not pess and i0 == starts[10]:                                        # Selbsttest: 5 Konten = 5 x 1 Konto
                m5, v5, a5 = konto(kal, tr, i0, i1, pess=pess, n_konten=5); assert (v5, a5) == (v, a) and all(abs(m5[k][j] - 5 * mon[k][j]) < 1e-6 for k in mon for j in (0, 1))
        E = np.array(erg); n = E[:, 0]
        z.append({"MNQ": q, "Verlustlimit-Pruefung": "voller Stop (pessimistisch)" if pess else "nach Trade-Ende", "Starts": len(n),
                  "Netto 12 Mon. Median $": round(np.median(n)), "25 % $": round(np.percentile(n, 25)), "schlechteste 5 % $": round(np.percentile(n, 5)), "Starts mit Verlust %": round(100 * (n < 0).mean()),
                  "Versuche (Evals) Mittel": round(E[:, 1].mean(), 1), "Auszahlungen Mittel": round(E[:, 2].mean(), 1), "Monate mit Auszahlung": round(E[:, 4].mean(), 1),
                  "5 Konten Median $/Jahr": round(5 * np.median(n)), "5 Konten Median $/Monat": round(5 * np.median(n) / 12)})
print("Selbsttest OK: 5 Konten = genau 5 x 1 Konto (gleiche Brueche, gleiche Auszahlungen)")
R = pd.DataFrame(z); print(R.to_string(index=False)); R.to_csv("nacht/r611_konten.csv", index=False)

# Teil 2 (nur Information, Groessenwahl auf denselben Jahren 2021-26, kein Signal-Test): Groesse nach Risiko je Trade (Kontrakte = abrunden(Risiko / Stop-$ je MNQ), max. 10)
z2 = []
for risiko in (200.0, 300.0, 400.0, 600.0):
    P = dict(BASIS, eine=True, risiko=risiko, rMax=150.0, limit=600.0); X = g2["regeln"](kandidaten(P, 2021, 2026), P); tr = {}
    for r in X.itertuples(): tr.setdefault(int(r.tag), []).append((r.usd, r.risk))
    y = X.groupby("tag").usd.sum()
    for pess in (False, True):
        E = []
        for i0 in starts:
            i1 = int(np.searchsorted(kal, kal[i0] + 365)); mon, v, a = konto(kal, tr, i0, i1, pess=pess); E.append((sum(x[0] - x[1] for x in mon.values()), v, a))
        E = np.array(E); n = E[:, 0]
        z2.append({"Risiko je Trade $": int(risiko), "Pruefung": "voller Stop" if pess else "nach Trade-Ende", "MNQ Mittel": round(X.q.mean(), 1), "ohne Kontoregeln $/Monat": round(y.sum() / (len(kal) / 21.0)),
                   "Netto 12 Mon. Median $": round(np.median(n)), "25 % $": round(np.percentile(n, 25)), "schlechteste 5 % $": round(np.percentile(n, 5)), "Starts mit Verlust %": round(100 * (n < 0).mean()),
                   "Versuche Mittel": round(E[:, 1].mean(), 1), "5 Konten Median $/Monat": round(5 * np.median(n) / 12)})
R2 = pd.DataFrame(z2); print("\nGroesse nach Risiko (nur Information):"); print(R2.to_string(index=False)); R2.to_csv("nacht/r611_konten_risiko.csv", index=False)

# Teil 3: nach Startzeit getrennt - Starts 2021-2023 (Fenster in den Jahren VOR der Fassung-5-Auswahl) gegen Starts 2024-2025 (Auswahljahre)
z3 = []; grenze = (pd.Timestamp("2024-01-01") - EPOCHE).days
for nm, P in (("3 MNQ fest, Sperre 600", dict(BASIS, eine=True, qty=3, limit=600.0)), ("Risiko 400 $ je Trade", dict(BASIS, eine=True, risiko=400.0, limit=600.0)),
              ("Risiko 300 $ je Trade", dict(BASIS, eine=True, risiko=300.0, limit=600.0))):
    X = g2["regeln"](kandidaten(P, 2021, 2026), P); tr = {}
    for r in X.itertuples(): tr.setdefault(int(r.tag), []).append((r.usd, r.risk))
    for teil, sel in (("Starts 2021-2023", [i for i in starts if kal[i] < grenze]), ("Starts 2024-2025", [i for i in starts if kal[i] >= grenze])):
        for pess in (False, True):
            n = np.array([sum(x[0] - x[1] for x in konto(kal, tr, i0, int(np.searchsorted(kal, kal[i0] + 365)), pess=pess)[0].values()) for i0 in sel])
            z3.append({"Einstellung": nm, "Starts": teil, "Pruefung": "voller Stop" if pess else "nach Trade-Ende", "N": len(n), "Netto 12 Mon. je Konto Median $": round(np.median(n)),
                       "25 % $": round(np.percentile(n, 25)), "Starts mit Verlust %": round(100 * (n < 0).mean()), "5 Konten Median $/Monat": round(5 * np.median(n) / 12)})
R3 = pd.DataFrame(z3); print("\nNach Startzeit getrennt:"); print(R3.to_string(index=False)); R3.to_csv("nacht/r611_konten_zeit.csv", index=False)
