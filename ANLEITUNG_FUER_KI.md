# Anleitung für eine KI: Strategien bauen und ehrlich backtesten

Diese Anleitung fasst zusammen, was sich in über 290 Testrunden bewährt hat. Getestet wurde auf MNQ, MES, MGC, MCL und BTC, mit 1-Minuten-Kerzen von 10/2021 bis 09/2026 und für ein Prop-Konto (Lucid 50K Flex). Ausführung: TradingView (Pine) → TradersPost → Tradovate.

**Grundhaltung:** Ein Backtest ist erst einmal verdächtig. Er muss beweisen, dass er echt ist. Die meisten schönen Ergebnisse entstehen durch Fehler, Glück oder fehlende Kosten.

---

## 1. Daten und Chart richtig aufbauen

1. **1-Minuten-Kerzen als Grundlage.** Alle größeren Zeitebenen (5m, 15m, 60m, 4h, Tag) werden **aus den 1m-Kerzen gebaut**, nicht getrennt geladen. So sind alle Zeitebenen in sich stimmig, und Stop und Ziel lassen sich innerhalb der Kerze prüfen.
2. **Zeitzone New York** für alle Regeln wie „Box 09:15–09:30“ oder „flat 16:00“. Sommerzeit beachten und nie mit festen UTC-Zeiten arbeiten.
3. **Handelstag = Sitzung ab 18:00 New York.** Das Datum der Sitzung wechselt um 18:00, nicht um Mitternacht. „Vortag“, „Tages-FVG“ und „Asien-Spanne“ hängen davon ab.
4. **Endloskontrakt rückwärts angepasst** (back-adjusted), sonst entstehen an den Rollterminen falsche Lücken. In TradingView: `MNQ1!` mit B-ADJ.
5. **Chart in TradingView:** 1 Minute, **ETH (Extended)**. Mit RTH fehlen London- und Vorbörsen-Signale. Normale Kerzen, **kein Heikin-Ashi und kein Renko** (die liefern erfundene Preise).
6. **Raster der größeren Kerzen festlegen und in Python und Pine gleich machen.** Beispiel: 4h-Kerzen im UTC-Raster (Python) und im Sitzungsraster (TradingView) stimmten nur zu 97,8 % überein. Das muss man wissen oder angleichen.
7. **Feiertage und Halbtage** fehlen oft in den Testdaten. Live handelt der Bot sonst an Feiertagen, z. B. Labor Day ohne 16:00-Kerze, und hält dann über Nacht. **Feiertagsliste einbauen.**
8. **News-Tage** (FOMC, CPI, NFP) als eigene Liste führen. Manche Bausteine verlieren dort systematisch.

## 2. Kein Blick in die Zukunft (die häufigste Fehlerquelle)

Jede dieser Regeln wurde irgendwann verletzt und hat danach ein falsches Ergebnis geliefert:

1. **Signal nur auf geschlossenen Kerzen.** Eingestiegen wird frühestens zur Eröffnung der **nächsten** Kerze (Pine-Standard `process_orders_on_close = false`).
2. **Werte größerer Zeitebenen nur von fertigen Kerzen.** In Pine: `request.security(..., expr[1], lookahead = barmerge.lookahead_on)`. Ohne `[1]` schaut man in die Zukunft.
3. **Pivots und Swings stehen erst `n` Kerzen später fest.** Ein Pivot(5,5) ist erst 5 Kerzen nach dem Hoch bekannt. Harmonische Muster sehen mit Einstieg am Punkt D wunderbar aus (PF 5–17). Mit dem echten Einstieg nach der Bestätigung haben sie PF unter 1.
4. **Stop-Order-Einstieg:** Gefüllt wird zum Level bzw. zur Eröffnung, falls der Kurs darüber aufmacht. **Nie** zum Eröffnungskurs der Auslöse-Kerze, wenn das Level erst innerhalb der Kerze erreicht wird.
5. **Limit-Einstieg:** Gefüllt nur, wenn der Kurs **durchhandelt** (mindestens 1 Tick durch), nicht schon bei Berührung.
6. **Ziel in der Füll-Kerze einer Limit-Order nicht zählen.** Das Hoch der Kerze kann vor der Füllung gelegen haben. *Dieser eigene Fehler hat einmal einen ganzen „Scalping-Vorteil“ erzeugt, der danach verschwand.*
7. **Stop und Ziel in derselben Kerze: der Stop zählt zuerst** (konservativ).
8. **Abschneide-Test:** Die Daten am Tag X abschneiden und die Signale bis X neu berechnen. Sie müssen identisch sein. Wenn nicht, benutzt der Code zukünftige Daten.
9. **Gleitende Durchschnitte mit NaN-Start:** prüfen, dass ein Baustein nicht dauerhaft stumm bleibt (Supertrend-Fehler).

## 3. Kosten immer einrechnen

- **MNQ, MES, MGC Mikro: 2,48 $ je Runde plus 1 Tick Slippage je Seite** bei Markt- und Stop-Orders.
- Die TradingView-Standardeinstellung (Kommission 0, kein Slippage) lässt fast jede Strategie gut aussehen. Viele Instagram- oder YouTube-Strategien sind **brutto** leicht positiv und **netto** negativ.
- Viele Trades × kleine Ziele = die Kosten fressen alles, z. B. MA-Kreuz auf 1 Minute oder Scalping mit 8 Ticks Ziel.

## 4. Validierung: Glück von Können trennen

1. **Zeit aufteilen und nie mischen:**
   - **Lernen** 2021–2023: Ideen finden
   - **Prüfen** 2024–2025: bestätigen
   - **Test** 2026: **ein einziges Mal** am Ende anschauen, nie danach optimieren

   Bestanden = Profitfaktor > 1 in allen drei Zeiträumen.
2. **Kontrollen bei jedem Test:**
   - **„gegen“:** dieselben Einstiege mit umgedrehter Richtung
   - **„Münzwurf“:** zufällige Richtung

   Findet die Suche mit Münzwurf genauso viele „Gewinner“, ist alles Zufall.
3. **Auswahl-Test:** Die Top 20 Varianten nach min(PF Lernen, PF Prüfen) auswählen und ihren PF 2026 anschauen. Liegt er im Median unter 1, hält die Auswahl nicht. Das ist der wichtigste einzelne Test.
4. **Alle Versuche zählen**, auch die im Kopf oder per Klick in TradingView (andere Zeitebene, anderer Stop). Die beste von 200 Zufallsvarianten erreicht über 5 Jahre schon einen Sharpe von etwa 1,2.
5. **Deflated Sharpe Ratio** (Bailey & López de Prado) mit realistischer Versuchszahl. Werte unter ~0,5 sind nicht gesichert. **PBO/CSCV** zeigt, wie oft der Sieger eines Abschnitts im nächsten unterdurchschnittlich ist.
6. **Plateau statt Spitze:** Ein Befund zählt nur, wenn **benachbarte Einstellungen** auch funktionieren. Ein einzelner Ausreißer ist Zufall.
7. **Walk-Forward** und **Vorzeichen-Permutation** als zusätzliche Prüfungen.
8. **Unabhängige Zweit-Umsetzung:** Die Strategie ein zweites Mal von Grund auf programmieren, z. B. die Pine-Logik Minute für Minute in Python nachbauen, und Trade für Trade vergleichen. Das Ziel sind 99–100 % gleiche Signale. Abweichungen zeigen Fehler oder Unterschiede in der Definition.
9. **Live-Abgleich:** Die TradingView-Trade-Liste als CSV exportieren und mit dem Backtest derselben Tage vergleichen.
10. **Ehrlich berichten:** Eigene Fehler sofort offenlegen und Ergebnisse korrigieren. Ein Ergebnis, das nach einer Fehlerkorrektur verschwindet, war nie echt.

## 5. Prop-Firmen realistisch simulieren

- **Nicht den Profitfaktor optimieren, sondern das Konto.** Die echten Regeln simulieren:
  - Verlustgrenze, die dem Höchststand folgt (bei Lucid: 2.000 $ unter dem höchsten Tagesschlussstand; eine Berührung während des Tages zählt vorsichtshalber als Bruch)
  - Evaluationsziel
  - Konsistenzregel
  - Auszahlungsregeln (Mindesttage, 50 %, Mindest- und Höchstbetrag)
  - Gebühren für Neustarts
- **Viele Startzeitpunkte** (z. B. jeder Handelstag) statt einem Start. Ausgewertet werden:
  - Dauer bis zur ersten Auszahlung
  - Monate mit Auszahlung
  - geplatzte Konten pro Jahr
  - Netto nach Gebühren
- **Größere Positionen** bringen kaum mehr Netto, aber ein Vielfaches an geplatzten Konten.
- **Mehrere Konten mit derselben Strategie sind stark miteinander verbunden.** Die Auszahlungen kommen gebündelt, die Pausen bleiben gleich lang. Streuung bringen nur Strategien, die an anderen Tagen gewinnen.
- Übernacht-Halten ist bei vielen Prop-Firmen verboten. Swing-Strategien gehören aufs eigene Konto.

## 6. Pine-Script für den echten Einsatz

- `//@version=6`. Script-Ausführung „On bar close“. **Bar Magnifier** an.
- Stop und Ziel **ab dem tatsächlichen Füllpreis** berechnen (`strategy.exit` mit `loss` und `profit` in Ticks), nicht ab dem Signal-Schlusskurs.
- **Webhook an TradersPost:** Alarm „Order fills only“, Nachricht `{{strategy.order.alert_message}}`, JSON mit `ticker`, `action`, `quantity`, `stopLoss` und `takeProfit`. Stop- und Ziel-Füllungen erledigt der Broker (Bracket). Sie schicken **keine** eigene Nachricht, sonst schließt ein „exit“ auch andere Bausteine.
- **Keine `alert()`-Aufrufe, die auf jeder Kerze feuern.** Das führt zu einer Alarm-Flut beim Broker.
- **Flat-Zeit** fest einbauen (z. B. 16:00 New York) und **Feiertage sperren**.
- **Netting festlegen:** Ist gleiche Richtung = aufstocken erlaubt? Was passiert mit einem Gegensignal (auslassen oder drehen)? Das muss identisch mit dem Backtest sein.
- Broker-Symbol: `syminfo.current_contract` (aktueller Kontrakt, z. B. MNQZ2026), nicht `MNQ1!`.
- **Keine Handtrades** im selben Kontrakt auf dem Bot-Konto.

## 7. Inhaltliche Erkenntnisse (Futures, 2021–2026)

- **MNQ ist intraday ein Momentum-Markt.** Ausbrüche aus Eröffnungsspannen funktionieren (ORB 03:00, 09:15, 09:30, 10:00), wenn man mitgeht. Fades verlieren: Vortageshoch ausfaden, Sweeps, Order Blocks, FVG-Rückläufe.
- **Zonen halten nicht, aber ihr Bruch trägt.** Die invertierte FVG (Tages-IFVG) funktioniert, der Rücklauf in eine FVG nicht.
- **Gold ist das Spiegelbild:** Dort funktioniert es, Fehlausbrüche auszufaden. Die MNQ-Regeln übertragen sich nicht auf andere Märkte. Jeder Markt braucht eigene Forschung.
- **Öl und BTC:** intraday nichts gefunden. MES: nur Swing-Rückkehr zum Mittelwert, und die nur fürs eigene Konto.
- **Kein Break-even-Stop, Stops nie nachziehen, keine Support/Resistance-Ziele.** Die Gewinne kommen von wenigen großen Trendtagen. Mit Trefferquote 21 % und 20–30 Verlusten in Folge ist das normal.
- **Mehr Filter machen es meist schlechter.** Beispiele: Hot Zones, Volumen- und Heatmap-Filter, auf den Retest warten.
- **Mehr Hebel in Impulsphasen** schadet.
- **Trendfolge auf 15m/60m-Swings** (Stop-and-Reverse) ist echt, funktioniert aber nur mit Übernacht-Halten.

## 8. Fallen bei Strategien aus Social Media und dem Netz

- **Ausgesuchte Einzelbeispiele:** Das Video zeigt den einen Treffer, nicht die 80 % Stops.
- **Chart-Illusion:** Muster werden im Nachhinein eingezeichnet (Punkt D, Swing-Hoch). Der Einstieg sieht perfekt aus, war aber live nicht möglich.
- **Neu zeichnende Indikatoren:** Zickzack, Pivots ohne Verzögerung, `lookahead_on` ohne `[1]`.
- **Null Kosten, Füllung schon bei Berührung, `calc_on_order_fills`**: Alles macht den Backtest zu schön.
- **Hohes Chance-Risiko-Verhältnis** (1:4) mit engem Stop bedeutet meistens nur eine sehr niedrige Trefferquote.
- **Anderer Chart, anderes Ergebnis:** Wer so lange Zeitebenen durchprobiert, bis das Ergebnis gut ist, betreibt Suche nach Zufallstreffern, keine Prüfung.

## 9. Checkliste vor jedem „Die Strategie funktioniert“

- [ ] Kosten und Slippage drin?
- [ ] Einstieg frühestens nächste Kerze, größere Zeitebenen nur fertig, Pivots mit Verzögerung?
- [ ] Limit-Füllung mit Durchhandeln, kein Ziel in der Füll-Kerze, Stop vor Ziel?
- [ ] Lernen / Prüfen / Test getrennt, Test nur einmal angeschaut?
- [ ] Kontrollen „gegen“ und Münzwurf deutlich schlechter?
- [ ] Auswahl-Test (Top 20 → 2026) über 1?
- [ ] Nachbar-Einstellungen ähnlich gut (Plateau)?
- [ ] Deflated Sharpe mit ehrlicher Versuchszahl?
- [ ] Zweit-Umsetzung und Pine stimmen Trade für Trade?
- [ ] Prop-Regeln simuliert (Verlustgrenze, Auszahlung, Übernacht, Feiertage)?
- [ ] Erst 2–3 Monate auf Papier bzw. Demo, dann Echtgeld?
