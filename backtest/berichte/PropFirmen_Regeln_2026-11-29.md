# Prop-Firmen fuer die MT5-Bots (Nasdaq V2, Gold mit Longs bis 02:00, BTC US-Vormittag, ETH-Kapitulation) - Stand 29.11.2026
Quelle: offizielle Seiten der Firmen, am 29.11.2026 gelesen (FTMO, The5ers, FundedNext, E8, Blue Guardian); FXIFY/Funding Pips/Alpha Capital nur Drittquellen.

| Firma (100K) | EAs | Stop Pflicht | ueber Nacht / Wochenende | News | Anteil / Auszahlung | Problem fuer uns |
|---|---|---|---|---|---|---|
| FTMO 2-Step | ja (eigene; 200 Orders, 2.000 Positionen/Tag) | nein | Challenge frei; Standard-Konto: nicht durch Pausen > 2 Std.; Swing frei | Standard-Konto: 2 Min vor/nach (auch SL/TP), Kuendigung moeglich; Swing frei | 80 % (90 % mit Scaling), ab Tag 14, Gebuehr zurueck | Standard: News-Regel trifft US100/XAUUSD (evtl. BTCUSD); Hebel Swing 1:30, Krypto-Hebel nicht gefunden |
| The5ers High Stakes | nur mit schriftlicher Erlaubnis | nicht gefunden | ja | 2 Min verboten | 80-100 % | nur 1x 100K je Trader, Gebuehr nicht erstattet |
| FundedNext Stellar 2-Step | NEIN ab 50K | nein (aber "ohne Stop" = Gambling moeglich) | ja | Funded: 40 % vom Gewinn im 10-Min-Fenster | 80-90 % | EAs verboten |
| E8 One | ja (einzigartig) | nein | nicht gefunden | Funded verboten 5 Min | bis 100 % | nur 1-Step, Tagesgrenze 3 %, Gesamt 4 % nachziehend, 40 %-Bester-Tag-Regel, Krypto 1:1 |
| Blue Guardian 2-Step | ja (eigene) | nein | ja | Funded: Gewinn im 10-Min-Fenster weg (auch BTC/ETH) | 85 %, alle 14 Tage, 3 % Gebuehr | Funded "Guardian Shield": alle Trades zu bei 2 % offenem Verlust (1. Mal Anteil 50 %, 2. Mal Konto weg) |

Ergebnis: FTMO 2-Step ist fuer automatische Bots am besten. Swing-Konto bevorzugt (keine News-/Pausen-Regel), Krypto-Hebel dort vorher pruefen.
Rechnung r748b (FTMO 100K, 24 Monate, Monte-Carlo, netto nach Gebuehr, 80 %): Nasdaq+Gold R 1.250 = Median 2.379 $/Monat;
+ BTC (625 $ Risiko) = 2.749 $; + BTC + ETH 10 % = 2.874 $ (ETH nur bei kleinem Spread; Vantage-Tester zeigt 0,41 % -> ETH verliert, r747).
