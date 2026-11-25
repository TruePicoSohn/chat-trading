# r604b: PDF-Handbuch "Kern-Bot MNQ, Fassung 5" (Deutsch) - Kennzahlen werden hier frisch aus dem Nachbau (nur Tickdaten) berechnet, Grafiken aus r604a.
import sys, os, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether, ListFlowable, ListItem
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")); pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
from reportlab.pdfbase.pdfmetrics import registerFontFamily; registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
GRAF = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/pdf/"
ZIEL = "berichte/Kern-Bot_MNQ_Handbuch_Fassung5.pdf"; os.makedirs("berichte", exist_ok=True)

# ---------------- Kennzahlen aus dem Nachbau (nur Ticks)
g = {"__name__": "modul"}; exec(open("nacht/r602_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
TAG, MI = g["TAG"], g["MI"]; kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-12-01") - pd.Timestamp("2000-01-01")).days)))
def stats(ae):
    P = dict(g["BASIS"], **ae); X = g["regeln"](g["kandidaten"](P), P); y = X.groupby("tag").usd.sum().reindex(kal, fill_value=0.0)
    d = pd.Timestamp("2000-01-01") + pd.to_timedelta(kal, unit="D"); m = pd.Series(y.values, index=d).groupby(d.strftime("%Y-%m")).sum()
    hj = np.searchsorted([(pd.Timestamp(x) - pd.Timestamp("2000-01-01")).days for x in ("2025-05-24", "2025-11-23", "2026-05-24")], X.tag.to_numpy(), side="right")
    w = X.usd.values; J2 = g["J2"]
    return dict(X=X, n=len(X), pf=g["pf"](w), mon=m.mean(), mpos=(m > 0).sum(), mn=len(m), mmin=m.min(), mmax=m.max(), dd=(y.cumsum() - y.cumsum().cummax()).min(),
                tag_min=y.min(), treffer=100 * (w > 0).mean(), gew=w[w > 0].mean(), ver=w[w < 0].mean(), hj=[g["pf"](w[hj == q]) for q in range(4)],
                sh1=y[kal < J2].mean() / y[kal < J2].std() * np.sqrt(252), sh2=y[kal >= J2].mean() / y[kal >= J2].std() * np.sqrt(252), tage_1000=int((y < -1000).sum()))
F5 = stats(dict(eine=False, bBis=720, limit=600.0)); F4 = stats({}); F5e = stats(dict(eine=True, bBis=720, limit=600.0))
F5k2 = stats(dict(eine=False, bBis=720, limit=400.0, qty=2)); F5k2e = stats(dict(eine=True, bBis=720, limit=400.0, qty=2))
nA = int((F5["X"].bot == "A").sum()); nB = int((F5["X"].bot == "B").sum())
eu = lambda x, n=0: (f"{x:,.{n}f}").replace(",", "X").replace(".", ",").replace("X", ".")

# ---------------- Stile
BLAU = colors.HexColor("#1565c0"); GRAU = colors.HexColor("#f2f4f7"); DUNKEL = colors.HexColor("#1f2937")
S = {"titel": ParagraphStyle("t", fontName="DVB", fontSize=24, leading=30, textColor=DUNKEL, alignment=TA_LEFT, spaceAfter=6),
     "unter": ParagraphStyle("u", fontName="DV", fontSize=13, leading=17, textColor=BLAU, spaceAfter=14),
     "h1": ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, textColor=BLAU, spaceBefore=12, spaceAfter=6),
     "h2": ParagraphStyle("h2", fontName="DVB", fontSize=11.5, leading=15, textColor=DUNKEL, spaceBefore=8, spaceAfter=4),
     "p": ParagraphStyle("p", fontName="DV", fontSize=9.6, leading=13.6, spaceAfter=5, spaceBefore=4),
     "klein": ParagraphStyle("k", fontName="DV", fontSize=8, leading=10.5, textColor=colors.HexColor("#4b5563")),
     "zelle": ParagraphStyle("z", fontName="DV", fontSize=8.6, leading=11.2), "zelleb": ParagraphStyle("zb", fontName="DVB", fontSize=8.6, leading=11.2),
     "box": ParagraphStyle("b", fontName="DV", fontSize=9.6, leading=13.6)}
P_ = lambda t, s="p": Paragraph(t, S[s])
def liste(punkte, nummer=False):
    return ListFlowable([ListItem(P_(t), leftIndent=12) for t in punkte], bulletType="1" if nummer else "bullet", start="1" if nummer else None,
                        bulletFontName="DV", bulletFontSize=9, leftIndent=14)
def tabelle(daten, breiten, kopf=True):
    zeilen = [[Paragraph(str(c), S["zelleb" if (kopf and i == 0) else "zelle"]) for c in z] for i, z in enumerate(daten)]
    t = Table(zeilen, colWidths=[b * cm for b in breiten], repeatRows=1 if kopf else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if kopf: st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbeafe"))]
    t.setStyle(TableStyle(st)); return t
def box(inhalt, farbe=GRAU):
    t = Table([[inhalt]], colWidths=[17 * cm]); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), farbe), ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#93c5fd")),
                                                                    ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t
def fuss(c, doc):
    c.saveState(); c.setFont("DV", 7.5); c.setFillColor(colors.HexColor("#6b7280"))
    c.drawString(2 * cm, 1.2 * cm, "Kern-Bot MNQ – Handbuch Fassung 5 – Stand 25.11.2026 – keine Anlageberatung; Backtests sind keine Garantie")
    c.drawRightString(19 * cm, 1.2 * cm, f"Seite {doc.page}"); c.restoreState()

# ---------------- Inhalt
st = []
st += [Spacer(1, 1.5 * cm), P_("Kern-Bot MNQ", "titel"), P_("Handbuch Fassung 5 – Eröffnungsimpuls + Vortages-Ausbruch, mit Tagessperre 600 $", "unter"),
       P_("Stand 25.11.2026 · Pine-Skript: <b>pine/kern-bot-mnq-eroeffnung-vortag.pine</b> · Markt: Micro E-mini Nasdaq-100 (MNQ), 1-Minuten-Chart · alle Uhrzeiten New York (deine Zeit minus 6 Stunden)", "klein"),
       Spacer(1, 0.6 * cm)]
st.append(box([P_("<b>Auf einen Blick</b>", "h2"), liste([
    "Der Bot handelt <b>zwei einfache Regeln</b>, die beide dasselbe ausnutzen: Zeigt der Markt am Vormittag eine klare Richtung, läuft er oft noch ein Stück weiter.",
    "<b>A Eröffnungsimpuls:</b> Läuft der Kurs von 09:30 bis 09:45 deutlich in eine Richtung, steigt der Bot um 09:45 in diese Richtung ein.",
    "<b>B Vortages-Ausbruch:</b> Bricht der Kurs zwischen 09:30 und 12:00 zum ersten Mal durch das Hoch oder Tief des Vortags, steigt der Bot in Ausbruchsrichtung ein.",
    "Jeder Trade hat einen <b>festen Stop</b> und ein <b>Ziel beim doppelten Abstand (2R)</b>. Spätestens um <b>15:55</b> ist alles geschlossen – nie über Nacht.",
    f"<b>Tagessperre 600 $:</b> Erreichen die realisierten Verluste eines Tages 600 $, gibt es an diesem Tag keinen neuen Einstieg mehr.",
    f"<b>Backtest</b> (nur echte Tickdaten 12/2024–11/2026, strenge Kosten, 3 MNQ je Strategie): Ø <b>{eu(F5['mon'])} $ je Monat</b>, {F5['mpos']} von {F5['mn']} Monaten im Plus, "
    f"Profitfaktor {eu(F5['pf'], 2)}, größter Rückgang {eu(F5['dd'])} $. <b>Live eher die Hälfte erwarten</b> (siehe Kapitel 10)."])]))
st.append(Spacer(1, 0.5 * cm))
st += [P_("Inhalt", "h2"), P_("1 Grundbegriffe · 2 Strategie A · 3 Strategie B · 4 Beispieltag 17.11.2026 · 5 Zusammenspiel von A und B · 6 Risiko- und Schutzregeln · "
                               "7 Tagesablauf · 8 Einstellungen · 9 Ergebnisse · 10 Wie getestet wurde und ehrliche Grenzen · 11 Einrichtung · 12 Häufige Fragen · 13 Checkliste vor dem Start")]
st.append(PageBreak())

st += [P_("1  Grundbegriffe", "h1"), tabelle([
    ["Begriff", "Bedeutung"],
    ["MNQ", "Micro E-mini Nasdaq-100 Future (CME). <b>1 Punkt = 2 $ je Kontrakt</b>, kleinster Schritt (Tick) = 0,25 Punkte = 0,50 $."],
    ["RTH", "Regulärer Handel der New Yorker Börse: <b>09:30–16:00</b> New-York-Zeit. Alle Tageswerte des Bots (Hoch, Tief, Spanne) beziehen sich auf diese Zeit."],
    ["Vortageshoch / -tief", "Höchster bzw. tiefster Kurs des letzten Handelstages zwischen 09:30 und 16:00."],
    ["ATR", "Durchschnittliche Tagesspanne (Hoch minus Tief, 09:30–16:00) der <b>letzten 14 Handelstage</b>. Sagt, wie viel sich der Markt normalerweise an einem Tag bewegt "
            "(Nov. 2026: ca. 600–770 Punkte). Alle Schwellen und Stops des Bots sind Vielfache der ATR – so passt er sich ruhigen und wilden Phasen an."],
    ["R", "Der Abstand vom Einstieg zum Stop = das Risiko eines Trades. <b>Ziel 2R</b> heißt: das Ziel liegt doppelt so weit weg wie der Stop."],
    ["Stop / Ziel / Bracket", "Stop = Verlust-Begrenzung, Ziel = Gewinnmitnahme. Als <b>Bracket</b> werden beide direkt mit dem Einstieg an den Broker geschickt."],
    ["Long / Short", "Long = auf steigende Kurse setzen (kaufen), Short = auf fallende Kurse setzen (verkaufen)."]], [3.6, 13.4])]

st += [P_("2  Strategie A – Eröffnungsimpuls", "h1"),
       P_("<b>Idee.</b> Um 09:30 öffnet die New Yorker Börse. In den ersten Minuten kommen die großen Aufträge von Fonds und Banken sowie die Reaktion auf Nachrichten in den Markt. "
          "Bewegt sich der Kurs in den ersten 15 Minuten <b>deutlich stärker als normal</b> in eine Richtung, setzt sich diese Richtung häufig fort. In den Tickdaten zeigte sich das "
          "aus mehreren Blickwinkeln gleichzeitig: im Kurs, im aggressiven Kaufdruck und im Anteil der Großaufträge."),
       P_("Regeln", "h2"),
       liste(["Um 09:45 misst der Bot die Bewegung seit der Eröffnung: Schlusskurs der Kerze 09:44 minus Eröffnungskurs um 09:30.",
              "Ist diese Bewegung größer als <b>0,15 × ATR</b>, steigt er in diese Richtung ein – <b>Market-Order zur Eröffnung von 09:45</b>. Gestiegen = long, gefallen = short.",
              "<b>Stop:</b> 0,25 × ATR vom Schlusskurs 09:44 entfernt (auf der Gegenseite).",
              "<b>Ziel:</b> doppelter Stop-Abstand (2R). Wird weder Stop noch Ziel erreicht, schließt er um <b>15:55</b>.",
              "Höchstens <b>ein</b> A-Trade pro Tag. Wäre der Stop größer als <b>150 Punkte</b> (sehr wilde Tage), lässt A den Tag aus – so bleibt das Risiko je Trade bei höchstens "
              "150 Punkten (3 MNQ = 900 $)."], nummer=True),
       P_("Rechenbeispiel", "h2"),
       P_("ATR = 600 Punkte → Schwelle 0,15 × 600 = <b>90 Punkte</b>. Fällt der Kurs von 09:30 bis 09:45 um 110 Punkte, geht A um 09:45 short. Stop 0,25 × 600 = <b>150 Punkte</b> "
          "über dem 09:44-Schluss, Ziel <b>300 Punkte</b> darunter. Mit 3 MNQ: Risiko 150 × 2 $ × 3 = <b>900 $</b>, Gewinn am Ziel 300 × 2 $ × 3 = <b>1.800 $</b> (vor Kosten).")]

st += [P_("3  Strategie B – Vortages-Ausbruch", "h1"),
       P_("<b>Idee.</b> Am Hoch und Tief des Vortags liegen besonders viele Aufträge: Stop-Orders von Tradern, die dagegen positioniert sind, und Ausbruchs-Orders. Bricht der Kurs "
          "<b>zum ersten Mal am Tag</b> durch ein solches Level, lösen diese Orders aus und schieben den Kurs weiter. Am stärksten wirkt das am Vormittag, wenn viel gehandelt wird – "
          "späte Ausbrüche am Nachmittag waren im Test schwach, deshalb handelt B nur bis 12:00."),
       P_("Regeln", "h2"),
       liste(["Der Bot kennt morgens das <b>Vortageshoch</b> und das <b>Vortagestief</b> (09:30–16:00 des letzten Handelstages).",
              "Zwischen <b>09:30 und 12:00</b> wartet er auf die <b>erste Berührung</b> eines der beiden Levels.",
              "Geht der Kurs dabei <b>1 Tick über das Hoch</b> → long. Geht er <b>1 Tick unter das Tief</b> → short. Dafür liegt vorher eine Stop-Order bereit, die genau dort auslöst.",
              "<b>Stop:</b> 0,3 × ATR vom Einstieg, aber höchstens 150 Punkte. <b>Ziel:</b> doppelter Abstand (2R). Sonst Ausstieg um 15:55.",
              "Pro Tag höchstens ein B-Trade am Hoch und einer am Tief."], nummer=True),
       P_("Wann B an einem Tag NICHT handelt", "h2"),
       liste(["Der Kurs lag schon vor 09:30 jenseits des Levels (z. B. Eröffnung über dem Vortageshoch) – dann ist es kein frischer Ausbruch.",
              "Der Kurs berührt das Level, geht aber nicht 1 Tick darüber – die erste Berührung ist „verbraucht“, an dieser Seite gibt es heute keinen Trade mehr.",
              "Die erste Berührung kommt erst nach 12:00.",
              "Ein Trade in Gegenrichtung ist gerade offen (siehe Kapitel 5) oder die Tagessperre ist aktiv."])]

st += [PageBreak(), P_("4  Beispieltag: Dienstag, 17.11.2026", "h1"),
       Image(GRAF + "beispiel_17_11.png", width=17 * cm, height=17 * cm * 4.2 / 8.2),
       liste(["<b>Vorher:</b> Das Vortagestief (16.11.) lag bei 27.234,75. Die ATR betrug 597 Punkte → Schwelle für A = 90 Punkte, Stop A ≈ 149 Punkte, Stop B = 150 Punkte (gedeckelt).",
              "<b>09:36 – B:</b> Der Kurs fällt zum ersten Mal unter das Vortagestief. Die vorbereitete Stop-Order 1 Tick darunter löst aus → <b>3 MNQ short</b>, Stop 150 Punkte darüber, Ziel 300 Punkte darunter.",
              "<b>09:45 – A:</b> Seit 09:30 ist der Kurs 110 Punkte gefallen (mehr als die Schwelle von 90) → A kauft <b>3 MNQ short dazu</b> (gleiche Richtung). Jetzt 6 MNQ short, jeder Teil mit eigenem Stop und Ziel.",
              "<b>10:40:</b> Der Kurs erreicht beide Ziele, etwa 300 Punkte unter den Einstiegen. Ergebnis laut TradingView: +1.795 $ (B) und +1.792 $ (A) = <b>+3.587 $</b>."]),
       P_("Ein Verlusttag zum Vergleich: Am 02.11.2026 brach der Kurs um 10:24 über das Vortageshoch, B ging long und wurde um 10:56 ausgestoppt (−800 $). Weil damit die Tagessperre "
          "von 600 $ erreicht war, hätte der Bot an diesem Tag keinen weiteren Trade mehr eröffnet.")]

st += [P_("5  Zusammenspiel von A und B", "h1"),
       liste(["<b>Gleiche Richtung (Standard in Fassung 5):</b> Zeigen A und B in dieselbe Richtung, darf der zweite Bot dazukaufen. Das ist <b>eine</b> Position, in zwei Schritten aufgebaut "
              "(höchstens 3 + 3 = 6 MNQ). Jeder Teil wird über seinen eigenen Stop bzw. sein eigenes Ziel geschlossen.",
              "<b>Gegenrichtung:</b> Ist ein Trade offen und der andere Bot will in die Gegenrichtung, wird dieses Signal <b>ausgelassen</b>. Wartende Gegen-Orders werden gelöscht. "
              "Long und Short gleichzeitig (Hedging) gibt es nie.",
              "<b>Option „Nur eine Position gleichzeitig“:</b> Dann gilt nur der Bot, der zuerst auslöst; es wird nie nachgekauft. Etwas weniger Gewinn, aber kleinere Tagesschwankungen "
              "und einfacher für Broker ohne getrennte Brackets – meine Empfehlung für Prop-Konten (Kapitel 8).",
              "Warum beide zusammen? A und B handeln an unterschiedlichen Tagen gut (z. B. 2. Halbjahr 2025: A stark, B schwach). Zusammen waren 88 % der Monate im Plus, "
              "jeder Bot allein nur 71–75 %."])]

st += [PageBreak(), P_("6  Risiko- und Schutzregeln", "h1"), tabelle([
    ["Regel", "Was sie macht"],
    ["Stop je Trade", "A: 0,25 × ATR (Tag ausgelassen, wenn > 150 Punkte). B: 0,3 × ATR, höchstens 150 Punkte. Bei 3 MNQ verliert ein Trade also höchstens ca. 900 $ (plus Kosten/Schlupf)."],
    ["Ziel 2R", "Gewinnmitnahme beim doppelten Stop-Abstand. Ein Gewinner bringt etwa doppelt so viel, wie ein Verlierer kostet."],
    ["Zeitausstieg 15:55", "Alles wird spätestens zur Eröffnung der Kerze 15:55 geschlossen. Sicherheitsnetz: Ist außerhalb der Handelszeit noch etwas offen (z. B. verkürzter Handelstag), wird sofort geschlossen."],
    ["Tagessperre 600 $", "Zählt nur <b>realisierte</b> (geschlossene) Verluste des Tages. Erreichen sie 600 $, gibt es <b>keinen neuen Einstieg</b> mehr bis zum nächsten Tag. "
                          "Ein laufender Trade wird <b>nicht</b> zwangsweise geschlossen – er läuft bis zu seinem Stop oder Ziel. Deshalb kann ein einzelner Trade mehr als 600 $ verlieren."],
    ["Not-Aus (aus)", "Würde alles schließen, sobald der Tagesverlust <b>inklusive offener Trades</b> eine Grenze erreicht. Im Test schadete das deutlich (bei 600 $: Gewinn fast halbiert, "
                      "Rückgang verdoppelt), weil Trades geschlossen werden, die sich danach noch zum Ziel erholt hätten. Nur als Notbremse gedacht (z. B. 950 $ bei MFFU)."],
    ["Keine Nacht, kein Hedging", "Nie über Nacht; nie long und short zugleich; Gegen-Signale werden ausgelassen."]], [3.6, 13.4])]
st += [P_("Den Tagesverlust begrenzt man am besten über die <b>Kontraktzahl</b>, nicht über den Not-Aus: Mit 2 MNQ je Bot bleibt die Strategie gleich gut (gleiche Sharpe-Quote), "
          "nur alle Beträge werden um ein Drittel kleiner (siehe Kapitel 9).")]

st += [P_("7  Tagesablauf (New-York-Zeit)", "h1"), tabelle([
    ["Uhrzeit", "Was passiert"],
    ["16:00 (Vortag)", "Tag abgeschlossen: Vortageshoch/-tief und ATR für morgen stehen fest; Tagessperre und Zähler werden zurückgesetzt."],
    ["09:29", "Liegt der Kurs schon jenseits von Vortageshoch/-tief → diese Seite ist heute für B gesperrt. Sonst liegen die B-Stop-Orders 1 Tick hinter den Levels bereit."],
    ["09:30", "Eröffnung: Kurs wird für A gemerkt. Ab jetzt kann B auslösen."],
    ["09:45", "A prüft die Bewegung seit 09:30 und steigt ggf. ein."],
    ["bis 12:00", "B kann auslösen (erste Berührung + 1 Tick). Danach werden die B-Orders gelöscht."],
    ["laufend", "Stop/Ziel je Trade beim Broker. Tagessperre nach 600 $ realisiertem Verlust."],
    ["15:55", "Alles noch Offene wird geschlossen."]], [3.2, 13.8])]

st += [PageBreak(), P_("8  Einstellungen im Pine-Skript", "h1"), tabelle([
    ["Einstellung", "Standard", "Bedeutung", "Empfehlung MFFU 50K"],
    ["A aktiv / Kontrakte A", "an / 3", "Strategie A ein/aus, Kontraktzahl", "an / 2"],
    ["Messfenster ab 09:30", "15 Min", "Zeitraum für den Eröffnungsimpuls", "15 (getestet)"],
    ["Mindestbewegung", "0,15 × ATR", "Schwelle für A", "0,15"],
    ["Stop A / Ziel A", "0,25 × ATR / 2R", "Risiko und Ziel von A", "unverändert"],
    ["B aktiv / Kontrakte B", "an / 3", "Strategie B ein/aus, Kontraktzahl", "an / 2"],
    ["Stop B / Ziel B", "0,3 × ATR / 2R", "Risiko und Ziel von B", "unverändert"],
    ["B: nur Berührungen bis", "12:00", "Ende des Zeitfensters für B", "12:00"],
    ["ATR-Tage", "14", "Tage für die durchschnittliche Spanne", "14"],
    ["Stop min./max.", "4 / 150 Punkte", "Grenzen für den Stop-Abstand", "unverändert"],
    ["Tagessperre", "600 $", "keine neuen Einstiege nach diesem realisierten Tagesverlust", "400 $ (bei 2 MNQ)"],
    ["Not-Aus", "0 = aus", "schließt alles inkl. offener Verluste", "aus oder 950 $ als Notbremse"],
    ["Nur eine Position gleichzeitig", "aus", "aus = gleiche Richtung darf dazukommen", "an"],
    ["Webhook-Format / Symbol", "TradersPost / auto", "Nachricht an den Broker-Dienst", "je nach Dienst"]], [4.2, 2.8, 5.8, 4.2])]
st += [P_("Mit der MFFU-Empfehlung (2 MNQ je Bot, nur eine Position, Sperre 400 $) gab es im Test <b>keinen einzigen Tag mit mehr als 1.000 $ Verlust</b>; der schlechteste Tag lag bei "
          f"{eu(F5k2e['tag_min'])} $ (Tageslimit MFFU 50K: 1.000 $, Konto-Drawdown 2.000 $).")]

st += [P_("9  Ergebnisse (nur Tickdaten 12/2024–11/2026)", "h1"), tabelle([
    ["Kennzahl", "Fassung 5 (3 MNQ je Bot)"],
    ["Trades", f"{F5['n']} in 24 Monaten (A {nA}, B {nB}), ca. {eu(F5['n'] / 24)} pro Monat"],
    ["Trefferquote", f"{eu(F5['treffer'])} % – durchschnittlicher Gewinner {eu(F5['gew'])} $, Verlierer {eu(F5['ver'])} $"],
    ["Profitfaktor", f"{eu(F5['pf'], 2)} (Gewinne : Verluste)"],
    ["Ø je Monat", f"{eu(F5['mon'])} $ · bester Monat {eu(F5['mmax'])} $ · schlechtester Monat {eu(F5['mmin'])} $"],
    ["Monate im Plus", f"{F5['mpos']} von {F5['mn']}"],
    ["Größter Rückgang", f"{eu(F5['dd'])} $ (vom Höchststand bis zum Tiefpunkt)"],
    ["Schlechtester Tag", f"{eu(F5['tag_min'])} $"],
    ["Profitfaktor je Halbjahr", " / ".join(eu(x, 2) for x in F5["hj"]) + " (alle besser als Fassung 4: " + " / ".join(eu(x, 2) for x in F4["hj"]) + ")"],
    ["Sharpe-Quote Jahr 1 / Jahr 2", f"{eu(F5['sh1'], 2)} / {eu(F5['sh2'], 2)}"]], [5, 12])]
st += [Spacer(1, 0.3 * cm), Image(GRAF + "kapitalkurve.png", width=16.4 * cm, height=16.4 * cm * 5.6 / 8.2)]
st += [P_("Varianten im Vergleich", "h2"), tabelle([
    ["Variante", "Ø je Monat", "PF", "größter Rückgang", "schlechtester Tag", "Tage unter −1.000 $"],
    ["Fassung 4 (B bis 15:00, nur eine Position, Limit 900)", f"{eu(F4['mon'])} $", eu(F4["pf"], 2), f"{eu(F4['dd'])} $", f"{eu(F4['tag_min'])} $", str(F4["tage_1000"])],
    ["<b>Fassung 5, 3 MNQ je Bot (Standard)</b>", f"<b>{eu(F5['mon'])} $</b>", eu(F5["pf"], 2), f"{eu(F5['dd'])} $", f"{eu(F5['tag_min'])} $", str(F5["tage_1000"])],
    ["Fassung 5, 3 MNQ, nur eine Position", f"{eu(F5e['mon'])} $", eu(F5e["pf"], 2), f"{eu(F5e['dd'])} $", f"{eu(F5e['tag_min'])} $", str(F5e["tage_1000"])],
    ["Fassung 5, 2 MNQ je Bot, Sperre 400", f"{eu(F5k2['mon'])} $", eu(F5k2["pf"], 2), f"{eu(F5k2['dd'])} $", f"{eu(F5k2['tag_min'])} $", str(F5k2["tage_1000"])],
    ["<b>Fassung 5, 2 MNQ, nur eine Position, Sperre 400 (MFFU)</b>", f"{eu(F5k2e['mon'])} $", eu(F5k2e["pf"], 2), f"{eu(F5k2e['dd'])} $", f"{eu(F5k2e['tag_min'])} $", str(F5k2e["tage_1000"])]],
    [5.6, 2.0, 1.4, 2.6, 2.8, 2.6])]

st += [PageBreak(), P_("10  Wie getestet wurde – und ehrliche Grenzen", "h1"),
       liste(["<b>Daten:</b> 625 Handelstage echter MNQ-Ticks (jeder einzelne Trade, Databento), 24.11.2024–24.11.2026. Kerzen, Levels und ATR wurden nur aus diesen Ticks gebaut.",
              "<b>Ausführung:</b> wie der TradingView-Broker-Emulator: Market-Order zur nächsten Eröffnung, Stop-Einstieg am Stop-Kurs, <b>1 Tick Schlupf</b> auf Market- und Stop-Orders, "
              "Ziel als Limit, <b>Kommission 1,24 Punkte je Runde</b> (streng). Alle Beträge in diesem Handbuch sind nach Kosten.",
              "<b>Abgleich mit TradingView:</b> Dein Export von Fassung 5 (02.–17.11.2026) und mein Nachbau stimmen in <b>allen 14 Trades</b> überein (Tag, Strategie, Richtung, Einstiegsminute, "
              "Ergebnis bis auf wenige Dollar). Das Pine-Skript setzt also genau die getestete Logik um.",
              "<b>Auswahl-Verzerrung:</b> Die beiden Strategien und die Verbesserungen von Fassung 5 wurden auf <b>denselben 2 Jahren</b> gefunden, auf denen sie getestet wurden. "
              "Solche Ergebnisse fallen live fast immer schwächer aus. <b>Rechne mit etwa der Hälfte</b> der Backtest-Zahlen.",
              "<b>Die Verbesserungen von Fassung 5</b> mussten jeweils <b>beide Jahre einzeln</b> verbessern. Robust ist „B nur bis 12:00“ (jede Grenze 11:00–14:00 half). "
              "Die Tagessperre 600 $ ist ein unsicherer Effekt (nur genau 600 half deutlich) – sie bleibt drin, weil sie das Konto schützt.",
              "<b>Nächster Prüfstein:</b> Test auf 16 Jahren Minutendaten (2010–2026) und 4–6 Wochen Papierhandel. Erst danach mit echtem Geld."])]

st += [P_("11  Einrichtung (TradingView + TradersPost)", "h1"),
       liste(["Chart <b>MNQ1!</b> (oder aktueller MNQ-Kontrakt) im <b>1-Minuten-Zeitrahmen</b> öffnen. In den Chart-Einstellungen <b>„Daten bei Kontraktwechsel anpassen“ (B-ADJ)</b> einschalten.",
              "Pine-Editor öffnen, das Skript einfügen, speichern, auf den Chart legen. Die Tabelle oben rechts zeigt ATR, Schwelle, Stops und den Tagesstand.",
              "Einstellungen wie in Kapitel 8 setzen (für MFFU: 2 MNQ je Bot, nur eine Position an, Sperre 400 $).",
              "Alarm anlegen: Bedingung = diese Strategie, <b>„Order fills only“</b>, Nachricht genau <b>{{strategy.order.alert_message}}</b>, Webhook-URL = deine TradersPost-Strategie.",
              "Läuft „gleiche Richtung erlaubt“: in TradersPost <b>„Zur Position hinzufügen“</b> erlauben und prüfen, dass der Broker <b>getrennte Brackets</b> je Einstieg führt. Bei Stop/Ziel "
              "schickt TradingView dann bewusst kein „exit“ (sonst würde der andere Teil mit geschlossen) – „exit“ kommt nur um 15:55 und beim Not-Aus.",
              "Zuerst mit einem <b>Papier-/Demokonto</b> laufen lassen und die Fills mit TradingView vergleichen."], nummer=True)]

st += [PageBreak(), P_("12  Häufige Fragen", "h1"), tabelle([
    ["Frage", "Antwort"],
    ["Warum heute kein Trade?", "Möglich: Bewegung bis 09:45 kleiner als 0,15 × ATR; Stop von A wäre über 150 Punkte (sehr wilde Tage); der Kurs lag schon vor 09:30 jenseits des Vortages-Levels; "
                                "das Level wurde nur berührt, ohne Ausbruch; die erste Berührung kam nach 12:00; Tagessperre aktiv. Etwa an jedem zweiten Tag gibt es mindestens einen Trade."],
    ["Warum hat ein Trade mehr als 600 $ verloren?", "Die 600 $ sind eine Tagessperre für neue Einstiege, kein Stop. Ein einzelner Trade kann bis zu seinem Stop laufen (bei 3 MNQ bis ca. 900 $). "
                                                    "Weniger Verlust je Trade → weniger Kontrakte."],
    ["Hält der Bot long und short gleichzeitig?", "Nein. Er kauft höchstens in derselben Richtung nach; Gegen-Signale werden ausgelassen."],
    ["Darf man bei Prop-Firmen nachkaufen?", "Ja, Aufstocken in dieselbe Richtung ist normal, solange die Höchstzahl an Kontrakten eingehalten wird (6 MNQ liegen weit darunter). "
                                             "Verboten ist Hedging (gegenläufige Positionen), auch über mehrere Konten."],
    ["Funktioniert der Bot auf 2- oder 5-Minuten-Kerzen?", "Ja, aber nur ungefähr (A misst dann z. B. bis 09:46). Getestet und empfohlen ist der 1-Minuten-Chart."],
    ["Warum kaum Trades im TradingView-Backtest?", "Der 1-Minuten-Chart hat bei TradingView nur wenige Tage Verlauf. Für längere Tests „Deep Backtesting“ (ab Premium) nutzen."],
    ["Wie viel verdiene ich im Monat?", f"Backtest mit 3 MNQ je Bot: Ø {eu(F5['mon'])} $ (mit 2 MNQ, nur eine Position: {eu(F5k2e['mon'])} $). Live eher die Hälfte. Auszahlungen schwanken stark – "
                                        "es gibt auch Verlustmonate (bis ca. −3.000 $ bei 3 MNQ)."]], [5.2, 11.8])]

st += [P_("13  Checkliste vor dem Start", "h1"),
       liste(["1-Minuten-Chart, MNQ, B-ADJ eingeschaltet, Tabelle zeigt eine ATR (nicht „sammelt Daten…“).",
              "Kontraktzahl zum Konto passend gewählt (MFFU 50K: 2 je Bot), Tagessperre gesetzt.",
              "Entscheidung getroffen: „nur eine Position“ (einfach) oder „gleiche Richtung“ (mehr Gewinn, braucht getrennte Brackets).",
              "Alarm mit {{strategy.order.alert_message}} und „Order fills only“ angelegt, Webhook getestet.",
              "4–6 Wochen Papierhandel: Fills, Uhrzeiten und Ergebnisse mit TradingView verglichen.",
              "Erst dann mit kleinem Echtgeld-/Eval-Konto starten; Ergebnisse monatlich mit dem Backtest vergleichen."])]

doc = SimpleDocTemplate(ZIEL, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2 * cm,
                        title="Kern-Bot MNQ – Handbuch Fassung 5", author="Kern-Bot Backtest", subject="Eröffnungsimpuls + Vortages-Ausbruch, Tagessperre 600 $")
doc.build(st, onFirstPage=fuss, onLaterPages=fuss); print("PDF:", ZIEL)
print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in F5.items() if k != "X"})
