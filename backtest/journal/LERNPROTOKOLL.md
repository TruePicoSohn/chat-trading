# Lernprotokoll ORB Pro (aus dem eigenen Backtest-Journal)

Quelle: `journal/orb_pro_journal.csv` (erzeugt von `nacht/r203.py`): 1.224 Trades der ChatGPT ORB Pro, 10/2021 bis 09/2026, 1 MNQ-Kontrakt.
Jeder Trade enthält nur Merkmale, die beim Einstieg bekannt waren, plus Ergebnis, Ausstiegsgrund, MFE, MAE und Dauer.

**Regel gegen Selbstbetrug:** Gelernt wird auf 2021–2023, geprüft auf 2024–2025, der Abschlusstest auf 2026 läuft einmalig.
Eine Lektion gilt nur, wenn sie in beiden späteren Abschnitten hält.

| Abschnitt | Trades | PF | Summe |
|---|---|---|---|
| Lernen 2021–23 | 546 | 1,48 | +12.654 $ |
| Prüfen 2024–25 | 496 | 1,33 | +8.231 $ |
| Test 2026 | 182 | 1,60 | +5.627 $ |

## Lektion 1: keine Filter nötig (bestätigt)
Geprüft wurden 47 Kandidaten: Wochentag, Richtung, Boxgröße, ATR, Lücke, Vortag, Trend, Nacht-Range, Ausbruchsstärke, Volumen und Monatswechsel.
Kein Bereich war auf den Lern-Daten schlecht genug (PF < 0,85 und im Minus). Der schwächste war der Montag mit PF 0,93, und der war 2024–25 wieder gut (PF 1,19).
→ Die Strategie hat keinen erkennbaren „schlechten Markt-Zustand“. Nichts herausfiltern.

## Lektion 2: kein Break-even (bestätigt)
53 % der Stops waren vorher mindestens +20 Pkt im Plus. Trotzdem kostet ein Break-even-Stop in jedem Abschnitt Geld:

| Break-even ab | Lernen | Prüfen | 2026 |
|---|---|---|---|
| +20 Pkt | −9.062 $ | −5.483 $ | −518 $ |
| +45 Pkt | −5.027 $ | −3.152 $ | −1.135 $ |

Nur ab +90 Pkt ist es ungefähr ±0. Die Gewinner laufen oft erst zurück und dann los: 30 % aller Gewinner waren zwischendurch mindestens −20 Pkt im Minus.
→ Stop fest lassen, nicht nachziehen, nicht früh schließen.

## Lektion 3: Verlustserien sind normal, nicht aufhören (bestätigt)
Die längste Verlustserie waren 27 Trades (≈ −1.700 $ je Kontrakt). Bei 18–23 % Treffern ist das statistisch zu erwarten.
Nach langen Serien war das Ergebnis nicht schlechter, eher besser: nach 6 oder mehr Verlusten PF 1,83.
→ Die Positionsgröße so wählen, dass 30 Verluste in Folge das Konto nicht sprengen (Prop: Drawdown ≥ 30 × 63 $ × Kontrakte).

## Beobachtung 4: der Trade nach einem Gewinn-Trade (noch KEINE Regel)
- Lernen 2021–23: nach Gewinn PF 1,35 → nicht auffällig, nach Protokoll also nicht gelernt.
- Prüfen 2024–25: nach Gewinn PF 0,45 (−2.888 $); 2026: PF 0,85 (−290 $, nur 34 Trades).
- Mögliche Erklärung: Nach einem großen Trendtag folgt oft ein Konsolidierungstag.
→ Beobachten. Frühestens umsetzen, wenn es sich 2027 weiter bestätigt, zum Beispiel mit halber Größe am Tag nach einem Gewinn.
