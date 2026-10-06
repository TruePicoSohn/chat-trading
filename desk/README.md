# MNQ-Desk – täglicher Prüfbericht

Läuft automatisch **Montag bis Freitag um 07:20 Uhr (deutsche Zeit)** als Claude-Routine in der Cloud.
Ergebnis: Push-Nachricht aufs Handy + Bericht in `desk/berichte/JJJJ-MM-TT.md`.

## Die Agenten
| Agent | Prüft |
|---|---|
| **Kalender** | FOMC/CPI/NFP der nächsten 14 Tage, ob die News-Liste im Sitzungsplan-Pine vollständig ist (fertige Liste zum Einfügen), Feiertage, Kontraktwechsel (Symbol in TradersPost umstellen). Fehlen künftige Termine, holt die Routine sie von BLS/Fed und trägt sie in `desk/news_extra.txt` ein. |
| **Alarme** | Liest deine TradingView-Alarm-Mails aus Gmail: Orders vom Vortag, Einstiege ohne Stop, zu viele Einstiege, Einstiege außerhalb der erlaubten Zeit, zu viele Kontrakte, „seit X Tagen kein Signal“ (Alarm tot?). |
| **Abgleich** | Neueste hochgeladene TradingView-CSV je Strategie gegen die 5-Jahres-Sollwerte (`desk/erwartung.json`): PF, Trefferquote, Verlustserie, Rückgang. |
| **Risiko** | Prop 50K: 2.000 $ Verlustgrenze (steigt mit Tagesschlüssen, fest bei +100 $) – wäre das Konto mit deiner Kontraktzahl geplatzt? Abstand zur Grenze. |
| **Head** | Ampel GRÜN / GELB (Hinweis) / ROT (Abweichung vom Plan) + Kurzfassung als Push. |

## Was du einmal einrichten musst
1. **TradingView-Alarm mit E-Mail**: Beim Alarm der Strategie unter *Benachrichtigungen* zusätzlich **„E-Mail senden“** anhaken (Webhook für TradersPost bleibt). Nachricht: `{{strategy.order.alert_message}}`. Die Mails gehen an deine TradingView-Mailadresse = dein Gmail.
2. **CSV hochladen** (z. B. 1× pro Woche): Strategietester → Liste der Trades → Export → hier im Chat hochladen und „in den Desk“ schreiben. Dateiname muss *Sitzungsplan* oder *Hochzonen* enthalten (TradingView macht das automatisch).

## Grenzen (ehrlich)
- Der Desk **handelt nicht** und ändert keine Strategie – er warnt nur.
- Ohne Broker-Zugang sieht er, was TradingView **geschickt** hat, nicht ob TradersPost/der Broker es ausgeführt hat.
- Kursdaten bekommt er nur über deine CSV-Uploads (kein Datenabo).

## Von Hand starten
`python desk/desk.py` (optional Datum `JJJJ-MM-TT`).
