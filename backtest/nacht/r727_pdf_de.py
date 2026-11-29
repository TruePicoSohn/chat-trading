# r727_pdf_de: Investor-PDF (Deutsch) - Nasdaq-100- und Gold-CFD auf FTMO 100K 2-Step. Handelslogik wird NICHT beschrieben (vertraulich).
import pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
OUT = "berichte/Investor_FTMO_Nasdaq_Gold_DE.pdf"
E = pickle.load(open(S + "r727_ergebnis.pkl", "rb")); TAB, VER, K = E["tab"], E["verteil"], E["K"]
HAUPT = "NAS100 + Gold ueber Nacht (R 1.250)"
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
NAVY = colors.HexColor("#14233c"); INK = colors.HexColor("#191919"); GREY = colors.HexColor("#666666"); RULE = colors.HexColor("#d9dde3")
PANEL = colors.HexColor("#f3f5f8"); ACCENT = colors.HexColor("#257de0"); WARN = colors.HexColor("#b4541a"); WARNBG = colors.HexColor("#fdf3ec")
def usd(x): return ("−" if x < 0 else "") + f"{abs(x):,.0f} $".replace(",", ".")
def pz(x, n=0): return f"{x:.{n}f} %".replace(".", ",")
def dz(x, n=2): return f"{x:.{n}f}".replace(".", ",")
st_body = ParagraphStyle("b", fontName="DV", fontSize=9.4, leading=13.6, textColor=INK, spaceAfter=5)
st_small = ParagraphStyle("s", parent=st_body, fontSize=7.8, leading=10.6, textColor=GREY)
st_title = ParagraphStyle("t", fontName="DVB", fontSize=20, leading=25, textColor=NAVY, spaceAfter=4)
st_sub = ParagraphStyle("st", fontName="DV", fontSize=11, leading=15, textColor=GREY, spaceAfter=12)
st_h1 = ParagraphStyle("h1", fontName="DVB", fontSize=14, leading=18, textColor=NAVY, spaceBefore=8, spaceAfter=7)
st_h2 = ParagraphStyle("h2", fontName="DVB", fontSize=10.5, leading=14, textColor=NAVY, spaceBefore=7, spaceAfter=4)
st_bul = ParagraphStyle("bul", parent=st_body, leftIndent=11, bulletIndent=2, spaceAfter=3)
st_cell = ParagraphStyle("c", fontName="DV", fontSize=7.9, leading=10, textColor=INK)
st_cellb = ParagraphStyle("cb", parent=st_cell, fontName="DVB")
st_kv = ParagraphStyle("kv", fontName="DVB", fontSize=16, leading=19, textColor=NAVY)
st_kl = ParagraphStyle("kl", fontName="DV", fontSize=7.6, leading=9.6, textColor=GREY)
def P(t, s=st_body): return Paragraph(t, s)
def bullets(items): return [Paragraph(t, st_bul, bulletText="•") for t in items]
def table(rows, widths, bold_last=False):
    data = [[P(str(c), st_cellb if i == 0 or (bold_last and i == len(rows) - 1) else st_cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY), ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
                           ("BACKGROUND", (0, 0), (-1, 0), PANEL), ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
                           ("LEFTPADDING", (0, 0), (-1, -1), 3.5), ("RIGHTPADDING", (0, 0), (-1, -1), 3.5)])); return t
def box(content, bg=PANEL, edge=ACCENT):
    t = Table([[content]], colWidths=[170 * mm]); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)])); return t
def kpis(values):
    cells = []
    for v, l in values:
        inner = Table([[P(v, st_kv)], [P(l, st_kl)]], colWidths=[39 * mm]); inner.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1)])); cells.append(inner)
    t = Table([cells], colWidths=[42.5 * mm] * len(values)); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PANEL), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBEFORE", (1, 0), (-1, -1), 1.2, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("LEFTPADDING", (0, 0), (-1, -1), 8)])); return t
def zeile(nm, pess=True): return TAB[(TAB.Variante == nm) & (TAB.Rechnung == ("streng" if pess else "mild"))].iloc[0]
H = zeile(HAUPT); Hm = zeile(HAUPT, False); KH = K[HAUPT]
# ---------------------------------------------------------------- Grafiken
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": "#b9bfc8", "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e9ee", "grid.linewidth": 0.6})
fk = FuncFormatter(lambda v, p: f"{v / 1e3:.0f}k $" if v else "0")
ges = KH["kurve"]; nas = K["NAS100 allein (R 1.250)"]["kurve"]; gold = ges - nas
fig, ax = plt.subplots(figsize=(7.0, 2.8), dpi=200)
for s, c, l in ((ges, "#14233c", "Gesamt"), (nas, "#257de0", "Nasdaq-100-System"), (gold, "#d4a017", "Gold-System")):
    ax.plot(s.index, s.values, color=c, lw=1.6 if l == "Gesamt" else 1.2, label=l)
    ax.annotate(usd(s.values[-1]), (s.index[-1], s.values[-1]), xytext=(4, 0), textcoords="offset points", fontsize=7, va="center", color="#191919")
ax.yaxis.set_major_formatter(fk); ax.set_ylabel("kumulierter Gewinn"); ax.legend(frameon=False, loc="upper left", fontsize=7.5)
ax.set_xlim(right=ges.index[-1] + pd.Timedelta(days=200)); fig.tight_layout(); fig.savefig(S + "r727_kurve.png"); plt.close(fig)
jahre = pd.Series(KH["jahre"]); fig, ax = plt.subplots(figsize=(7.0, 2.2), dpi=200)
ax.bar([str(j) for j in jahre.index], jahre.values, color="#257de0", zorder=3, width=0.6)
for i, v in enumerate(jahre.values): ax.annotate(usd(v), (i, v), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7.2)
ax.yaxis.set_major_formatter(fk); ax.set_ylabel("Ergebnis je Jahr"); fig.tight_layout(); fig.savefig(S + "r727_jahre.png"); plt.close(fig)
x = VER[(HAUPT, True)] / 24; fig, ax = plt.subplots(figsize=(7.0, 2.4), dpi=200)
ax.hist(x, bins=40, color="#257de0", alpha=0.85, zorder=3)
for v, l in ((np.quantile(x, .05), "5 %"), (np.median(x), "Median"), (np.quantile(x, .95), "95 %")):
    ax.axvline(v, color="#14233c", lw=1, ls="--"); ax.annotate(f"{l}: {usd(v)}", (v, ax.get_ylim()[1] * 0.92), xytext=(3, 0), textcoords="offset points", fontsize=7)
ax.set_xlabel("Netto-Ertrag je Monat (Durchschnitt über 24 Monate, nach Gewinnanteil und Gebühren)"); ax.set_ylabel("Anzahl Verläufe")
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f} $".replace(",", "."))); fig.tight_layout(); fig.savefig(S + "r727_verteilung.png"); plt.close(fig)
# ---------------------------------------------------------------- Dokument
def deko(c, doc):
    c.saveState(); c.setFont("DV", 7.5); c.setFillColor(GREY)
    c.drawString(20 * mm, 10 * mm, "Investitionsplan · automatisierter Handel auf FTMO-Konten · Stand 29.11.2026 · vertraulich")
    c.drawRightString(190 * mm, 10 * mm, f"Seite {doc.page}"); c.setStrokeColor(RULE); c.setLineWidth(0.5); c.line(20 * mm, 14 * mm, 190 * mm, 14 * mm); c.restoreState()
doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Investitionsplan FTMO Nasdaq-100 und Gold", author="Handelsprojekt")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(20 * mm, 20 * mm, 170 * mm, 259 * mm, id="f")], onPage=deko)])
monate_bt = (ges.index[-1] - ges.index[0]).days / 30.44
s = []
s += [P("Investitionsplan", st_title), P("Automatisierter Handel mit Nasdaq-100- und Gold-CFDs auf FTMO-Konten", st_sub)]
s += [kpis([(usd(H.Median_Monat), "Netto je Monat und 100K-Konto (Median, 24-Monats-Simulation)"),
            (f"{usd(H.P5_Monat)} – {usd(H.P95_Monat)}", "Spanne je Monat (5 % bis 95 % der Verläufe)"),
            (pz(H.Verlust), "Wahrscheinlichkeit, nach 24 Monaten im Minus zu sein"),
            ("590 $", "größtes Risiko je Konto: die Prüfungsgebühr (Annahme)")]), Spacer(1, 10)]
s += [P("Kurzfassung", st_h1)]
s += bullets([
    "Zwei vollautomatische, regelbasierte Handelssysteme (Expert Advisors für MetaTrader 5) handeln den <b>Nasdaq-100-CFD</b> und den <b>Gold-CFD (XAUUSD)</b>. "
    "Die Handelslogik ist vertraulich und nicht Teil dieses Dokuments.",
    "Gehandelt wird mit Kapital des Prop-Anbieters <b>FTMO</b> (Konto 100.000 $, 2-Step). Der Investor finanziert nur die Prüfungsgebühren; "
    "ein Verlust auf dem Handelskonto trifft nicht das Kapital des Investors, sondern beendet höchstens das Konto.",
    f"Simulation mit den FTMO-Regeln über 24 Monate (2.000 Verläufe aus den Jahren 2021–2026): Median <b>{usd(H.Median_Monat)}</b> netto je Monat und Konto, "
    f"{int(H.Auszahlungen)} Auszahlungen in 24 Monaten, Verlust nach 24 Monaten in {pz(H.Verlust)} der Verläufe.",
    f"Der tatsächliche Ablauf 2021–2026 hätte rund <b>{usd(H.Ist_Monat)}</b> je Monat ergeben ({int(H.Ist_Challenges)} Prüfungen gekauft, {int(H.Ist_Auszahlungen)} Auszahlungen).",
    "Die Systeme wurden unabhängig bestätigt: die Berechnung auf Börsendaten und der MetaTrader-5-Strategietester eines CFD-Brokers liefern dieselben Trades "
    "(Nasdaq 2024–2026: 495 von 509 Trades identisch; Gold 2024–2026: alle 156 Handelstage identisch).",
    "Skalierung: mehrere Konten parallel und der FTMO-Skalierungsplan (+25 % Kontogröße alle 4 Monate, bis 2 Mio. $)."])
s += [Spacer(1, 4), box(P("<b>Wichtig:</b> Alle Zahlen stammen aus Rückrechnungen und Simulationen. Sie sind keine Garantie für künftige Ergebnisse. "
                          "Die Jahre 2025–2026 waren deutlich besser als 2021–2024; geplant wird deshalb mit allen Jahren seit 2021.", st_body), WARNBG, WARN)]
s += [PageBreak(), P("1. Warum FTMO", st_h1)]
s += [P("Für automatisierte Systeme entscheiden die Kontoregeln oft so viel wie die Strategie selbst. Wir haben dieselben Trades auf mehreren Anbietern simuliert. "
        "Ausschlaggebend sind eine <b>feste</b> Verlustgrenze (sie wandert nicht mit dem Gewinn nach oben), die ausdrückliche Erlaubnis für Expert Advisors "
        "und regelmäßige Auszahlungen ohne Deckel.")]
s += [table([["", "FTMO 100K (CFD)", "Topstep 100K (Futures)", "Lucid 150K (Futures)"],
             ["Verlustgrenze gesamt", "fest: 10.000 $ (Konto nie unter 90.000 $)", "fest in der Prüfung: 4.000 $", "nachlaufend: ~4.500 $ unter dem Höchststand"],
             ["Tagesgrenze", "5.000 $", "2.000 $", "–"],
             ["Automatisierte Systeme", "erlaubt (Expert Advisors, MT5)", "nur über eigene API-Anbindung", "erlaubt"],
             ["Auszahlung", "80 % (bis 90 %), ab Tag 14 nach erstem Trade", "laut Anbieter", "mit Deckel und Mindest-Gewinntagen"],
             ["Ergebnis in unserer Simulation", "bestes Ergebnis, wenige Prüfungen", "Prüfung in 53–61 % bestanden", "Median 2–4 Auszahlungen je Jahr"],
             ["Bewertung", "<b>empfohlen</b>", "Alternative für Futures", "ungeeignet (nachlaufende Grenze)"]],
            [34 * mm, 46 * mm, 45 * mm, 45 * mm])]
s += [P("Quelle FTMO-Regeln: offizielle Webseite ftmo.com, abgerufen am 29.11.2026. Topstep/Lucid: eigene frühere Prüfung, vor Nutzung erneut prüfen.", st_small)]
s += [P("FTMO-Regeln, die für dieses Konzept gelten", st_h2)]
s += [table([["Regel", "Wert (FTMO 2-Step, 100.000 $)"],
             ["Gewinnziel Phase 1 / Phase 2", "10 % (10.000 $) / 5 % (5.000 $), je mindestens 4 Handelstage"],
             ["Maximaler Tagesverlust", "5 % (5.000 $) vom Kontostand um 00:00 Uhr MEZ/MESZ; offene Positionen zählen mit"],
             ["Maximaler Verlust", "10 % (10.000 $), fest vom Startkapital"],
             ["Gewinnanteil", "80 %, mit Skalierungsplan 90 %"],
             ["Auszahlung", "auf Antrag ab dem 14. Tag nach dem ersten Trade; Prüfungsgebühr wird mit der ersten Auszahlung erstattet"],
             ["Skalierungsplan", "+25 % Kontogröße alle 4 Monate bis 2 Mio. $ (mind. 10 % Gewinn und 2 Auszahlungen in 4 Monaten)"],
             ["Expert Advisors", "erlaubt; Grenzen: 200 offene Orders, 2.000 Positionen je Tag (unsere Systeme: ~1 Trade je Tag)"],
             ["Halten über Handelspausen", "Standard-Konto: keine Positionen über Pausen von mehr als 2 Stunden (z. B. Wochenende); Swing-Konto: keine Einschränkung"],
             ["Nachrichten", "Einschränkungen bei wichtigen Wirtschaftsdaten nur im Standard-Konto (ausgezahlte Phase)"]],
            [45 * mm, 125 * mm])]
s += [Spacer(1, 4), box(P("<b>Empfehlung Kontotyp:</b> FTMO 2-Step, Kontotyp <b>Swing</b>. Das Gold-System hält einen Teil der Positionen über Nacht "
                          "(nur über die kurze tägliche Pause, nie über das Wochenende) – das ist auch im Standard-Konto erlaubt. Der Swing-Typ entfernt "
                          "aber die Einschränkungen rund um Wirtschaftsdaten, zu denen die Systeme handeln können. Preis und Hebel des Swing-Kontos vor dem Kauf prüfen.", st_body))]
s += [PageBreak(), P("2. Die Handelssysteme (ohne Handelslogik)", st_h1)]
s += [table([["", "Nasdaq-100-System", "Gold-System"],
             ["Markt", "Nasdaq-100-Index-CFD (z. B. US100)", "Gold-CFD (XAUUSD)"],
             ["Haltedauer", "nur innerhalb des Handelstages", "einige Stunden; ein Teil der Positionen über Nacht, nie über das Wochenende"],
             ["Häufigkeit", "~185 Trades je Jahr", "~45 Trades je Jahr"],
             ["Risiko je Trade", "1,25 % vom Konto (fester Stop-Loss bei jedem Trade)", "1,25 % bzw. 0,625 % vom Konto (fester Stop-Loss)"],
             ["Schutz", "Tagessperre nach Verlusttag, eine Position gleichzeitig", "höchstens ein Einstieg je Tag, kein Handel an US-Feiertagen"]],
            [32 * mm, 69 * mm, 69 * mm])]
s += [Spacer(1, 6), P("Rückrechnung 2021 bis November 2026 (100.000 $, 1,25 % Risiko je Trade, ohne Prop-Regeln)", st_h2)]
s += [Image(S + "r727_kurve.png", width=170 * mm, height=68 * mm)]
s += [table([["Kennzahl", "Wert"],
             ["Trades", f"{KH['trades']:,}".replace(",", ".")], ["Trefferquote", pz(KH["treffer"])], ["Gewinnfaktor (Gewinne / Verluste)", dz(KH["pf"])],
             ["Ergebnis gesamt", f"{usd(KH['netto'])} in {monate_bt:.0f} Monaten (Ø {usd(KH['netto'] / monate_bt)} je Monat)"],
             ["Monate im Plus", pz(KH["monate_pos"])], ["Schlechtester Tag", usd(KH["schlechtester_tag"]) + " (Tagesgrenze 5.000 $)"],
             ["Größter Rückgang", usd(KH["dd"]) + " – auf einem FTMO-Konto wäre das Konto vorher beendet worden; das ist in der Simulation unten enthalten"],
             ["Zusammenhang Nasdaq / Gold (Tage)", "Korrelation −0,01: die beiden Systeme ergänzen sich"]], [62 * mm, 108 * mm])]
s += [Image(S + "r727_jahre.png", width=170 * mm, height=53 * mm)]
s += [P("2024 war das schwächste Jahr; 2025 und 2026 waren außergewöhnlich stark. Die Rechnung enthält Handelskosten (Spread/Gebühren) und geschätzte "
        "Übernacht-Kosten für Gold.", st_small)]
s += [PageBreak(), P("3. Simulation mit den FTMO-Regeln", st_h1)]
s += [P("Wir simulieren 2.000 mögliche Verläufe über 24 Monate. Jeder Verlauf setzt zufällige 20-Tage-Abschnitte aus 2021–2026 zusammen und durchläuft die "
        "FTMO-Regeln: Prüfung (Phase 1 und 2), Handel im ausgezahlten Konto, Auszahlung alle 14 Tage (80 %, 10.000 $ bleiben als Puffer im Konto), "
        "Tages- und Gesamtgrenze. Wird ein Konto beendet, wird eine neue Prüfung gekauft (590 $). „Streng“ zählt jeden Trade, dessen voller Stop die Grenze "
        "reißen könnte, schon als Bruch.")]
rows = [["Variante (je 100K-Konto)", "Median / Monat", "5 % / 95 %", "Auszahl. (24 M.)", "Konto beendet¹", "Verlust²"]]
for nm, lab in (("NAS100 allein (R 1.250)", "nur Nasdaq, 1,25 %"), ("NAS100 + Gold intraday (R 1.250)", "Nasdaq + Gold (nur intraday), 1,25 %"),
                ("NAS100 + Gold ueber Nacht (R 1.000)", "Nasdaq + Gold, 1,0 %"), (HAUPT, "<b>Nasdaq + Gold, 1,25 % (Plan)</b>"),
                ("NAS100 + Gold ueber Nacht (R 1.500)", "Nasdaq + Gold, 1,5 %")):
    z = zeile(nm); rows.append([lab, usd(z.Median_Monat), f"{usd(z.P5_Monat)} / {usd(z.P95_Monat)}", f"{z.Auszahlungen:.0f}", pz(z.Konto_geplatzt), pz(z.Verlust)])
s += [table(rows, [56 * mm, 24 * mm, 34 * mm, 20 * mm, 19 * mm, 17 * mm])]
s += [P("¹ Anteil der Verläufe, in denen mindestens ein ausgezahltes Konto die Verlustgrenze erreicht (danach neue Prüfung). "
        "² Anteil der Verläufe mit mehr Gebühren als Auszahlungen nach 24 Monaten. Werte „streng“; „mild“ liegt etwas besser "
        f"(Plan: Median {usd(Hm.Median_Monat)}, Konto beendet {pz(Hm.Konto_geplatzt)}).", st_small)]
s += [Image(S + "r727_verteilung.png", width=170 * mm, height=58 * mm)]
s += [box(P(f"<b>Warum 1,25 %?</b> Mit 1,5 % steigt der Median auf {usd(zeile('NAS100 + Gold ueber Nacht (R 1.500)').Median_Monat)}, aber in jedem zweiten Verlauf "
            f"geht ein Konto verloren. Mit 1,0 % geht nur in {pz(zeile('NAS100 + Gold ueber Nacht (R 1.000)').Konto_geplatzt)} der Verläufe ein Konto verloren, "
            f"der Ertrag sinkt auf {usd(zeile('NAS100 + Gold ueber Nacht (R 1.000)').Median_Monat)}. 1,25 % ist der beste Mittelweg.", st_body))]
s += [PageBreak(), P("4. Skalierung und Kapitalbedarf", st_h1)]
m1 = H.Median_Monat; p5 = H.P5_Monat
s += [P("Mehrere Konten handeln dieselben Signale. Ertrag und Schwankung wachsen deshalb gemeinsam – gute und schlechte Monate treffen alle Konten gleichzeitig.")]
s += [table([["Ausbau", "Handelskapital", "Median / Monat", "schwacher Verlauf (5 %)", "Prüfungsgebühren Start", "Reserve (empfohlen)"],
             ["1 Konto", "100.000 $", usd(m1), usd(p5), "590 $", "590 $"],
             ["2 Konten", "200.000 $", usd(2 * m1), usd(2 * p5), "1.180 $", "1.180 $"],
             ["4 Konten", "400.000 $", usd(4 * m1), usd(4 * p5), "2.360 $", "2.360 $"]], [22 * mm, 27 * mm, 27 * mm, 33 * mm, 31 * mm, 30 * mm])]
s += [P("FTMO nennt eine Obergrenze für das Kapital je Trader („maximum capital allocation“); eine frühere Prüfung ergab 400.000 $ – vor dem Ausbau bestätigen. "
        "Darüber hinaus wächst das Kapital über den Skalierungsplan. Die Reserve deckt eine erneute Prüfung je Konto (in rund 30 % der 24-Monats-Verläufe nötig).", st_small)]
s += [P("Mittelverwendung", st_h2)]
s += bullets(["Prüfungsgebühren (je 100K-Konto; Preis laut FTMO-Webseite, in der Rechnung 590 $ angesetzt; Erstattung mit der ersten Auszahlung).",
              "Reserve für erneute Prüfungen nach einem beendeten Konto.",
              "Virtueller Server (VPS) für den Dauerbetrieb von MetaTrader 5, ca. 20–40 $ je Monat.",
              "Beteiligung und Auszahlungsrhythmus an den Investor: nach individueller Vereinbarung."])
s += [P("Ablauf", st_h2)]
s += bullets(["Monat 0–2: Prüfung (Phase 1 und 2) – im Median wenige Wochen; Handel startet sofort, es gibt keine Zeitgrenze laut FTMO-Regeln.",
              "Ab dem ausgezahlten Konto: Auszahlungen alle 14 Tage möglich, 10.000 $ Puffer bleiben im Konto.",
              "Nach stabilen Monaten: weitere Konten bis zur Obergrenze, danach Skalierungsplan."])
s += [P("5. Risiken und Hinweise", st_h1)]
s += bullets(["<b>Rückrechnung ist keine Garantie.</b> Märkte ändern sich; eine Strategie kann ihren Vorteil verlieren. Die Ergebnisse 2025–2026 liegen weit über dem Durchschnitt.",
              "<b>Kontoverlust:</b> In rund einem Drittel der 24-Monats-Verläufe wird mindestens ein Konto beendet. Für den Investor bedeutet das die erneute Prüfungsgebühr, "
              "nicht den Verlust des Handelskapitals.",
              "<b>Anbieterrisiko:</b> FTMO kann Regeln, Preise oder Auszahlungsbedingungen ändern oder Konten ablehnen. Gehandelt wird auf simulierten Konten; ausgezahlt werden Belohnungen.",
              "<b>Technik:</b> Ausfall von Server, Internet oder Plattform kann zu verpassten oder fehlerhaften Trades führen.",
              "<b>Übernacht-Kosten (Swap) und Spreads</b> bei FTMO können von den angenommenen Werten abweichen.",
              "Dieses Dokument ist keine Anlageberatung und kein Angebot im rechtlichen Sinn. Steuern und rechtliche Gestaltung sind gesondert zu klären."])
doc.build(s); print("PDF:", OUT)
