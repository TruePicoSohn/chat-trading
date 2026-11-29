# r728_pdf_de: Investor-PDF mit Skalierung bis 4 Mio. $ (r728). Basis: r727_pdf_de. Investor-PDF (Deutsch) - Nasdaq-100- und Gold-CFD auf FTMO 100K 2-Step. Handelslogik wird NICHT beschrieben (vertraulich).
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
E8 = pickle.load(open(S + "r728_ergebnis.pkl", "rb")); Z8 = E8["tab"]; MC8 = E8["mc"]; B8 = pickle.load(open(S + "r728b.pkl", "rb"))
def z8(basis, plan): return Z8[(Z8.Basis == basis) & (Z8.Plan == plan)].iloc[0]
LZ, LI, KZ, KI = z8("Langzeit 2021-2026", "selbst"), z8("Langzeit 2021-2026", "investor"), z8("letzte Jahre 2024-2026", "selbst"), z8("letzte Jahre 2024-2026", "investor")
L4 = LZ["bis 4000k Monat"]; LE = LZ.Monat_letzte6
def med(L): x = np.array([v for v in L if v is not None]); return np.median(x) / 30.44, np.quantile(x, .75) / 30.44
T_P1, T_P3, T_A1 = med(B8["P2"]), med(B8["P3"]), med(B8["A1"])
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
    f"<b>Ziel 4 Mio. $ Handelskapital</b> über mehrere Anbieter (FTMO inkl. Skalierungsplan, The5ers, Hola Prime, weitere): im Median nach "
    f"<b>{L4:.0f} Monaten</b> erreicht (selbstfinanziert, Langzeit-Grundlage); Ertrag im Endausbau im Median <b>{usd(LE)}</b> je Monat."])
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
s += [PageBreak(), P("4. Skalierung bis 4 Mio. $ Handelskapital", st_h1)]
s += [P("Start mit einem FTMO-Konto. Nach jeder Auszahlung werden aus den Gewinnen die Gebühren für die nächste Stufe bezahlt (selbstfinanziert) – "
        "oder ein Investor zahlt sie sofort (schnellerer Ausbau). FTMO-Konten wachsen zusätzlich über den FTMO-Skalierungsplan (+25 % alle 4 Monate, "
        "wenn in den 4 Monaten mindestens 10 % Gewinn und 2 Auszahlungen erreicht sind). Alle Konten handeln dieselben Signale mit 1,25 % Risiko je Trade.")]
s += [table([["Stufe", "Anbieter", "neue Konten", "Kontogröße gesamt", "Gebühr je Konto", "Regeln"],
             ["1", "FTMO", "1", "100.000 $", "590 $ (erstattet)", "bestätigt (ftmo.com)"],
             ["2", "FTMO", "+3", "400.000 $", "590 $ (erstattet)", "Obergrenze 400.000 $ aus früherer Prüfung"],
             ["3", "The5ers", "+4", "800.000 $", "545 $", "Annahme, vor Nutzung prüfen"],
             ["4", "Hola Prime", "+8", "1,6 Mio. $", "679 $ (inkl. EA-Zusatz)", "laut Drittquellen, prüfen"],
             ["5–10", "weitere Anbieter (je 4 Konten)", "je +4", "bis 4,0 Mio. $ und mehr", "~600 $", "noch auszuwählen: EA erlaubt, feste Verlustgrenze"],
             ["laufend", "FTMO-Skalierungsplan", "–", "FTMO bis 2 Mio. $", "–", "bestätigt (ftmo.com)"]],
            [14 * mm, 40 * mm, 19 * mm, 30 * mm, 30 * mm, 37 * mm])]
s += [P(f"Im Endausbau sind es im Median 40 Konten; die FTMO-Konten sind dann durch den Skalierungsplan auf zusammen rund {usd(LZ.FTMO_Ende)} gewachsen.", st_small)]
s += [P("Wie lange dauert es?", st_h2)]
s += [table([["Meilenstein (Median)", "selbstfinanziert", "mit Investor", "selbstfinanziert", "mit Investor"],
             ["", "<b>Langzeit 2021–2026</b>", "<b>Langzeit 2021–2026</b>", "letzte Jahre 2024–2026", "letzte Jahre 2024–2026"],
             ["erstes Konto: Phase 1 bestanden", f"{T_P1[0]:.1f} Monate", "", "", ""],
             ["erstes Konto freigegeben", f"{T_P3[0]:.1f} Monate (75 %: {T_P3[1]:.1f})", "", "", ""],
             ["erste Auszahlung", f"{T_A1[0]:.1f} Monate (75 %: {T_A1[1]:.1f})", "", "", ""]] +
            [[f"{lab} Handelskapital freigegeben", f"{a['bis ' + k + ' Monat']:.0f} Monate", f"{b['bis ' + k + ' Monat']:.0f} Monate", f"{c['bis ' + k + ' Monat']:.0f} Monate", f"{d['bis ' + k + ' Monat']:.0f} Monate"]
             for lab, k in (("400.000 $", "400k"), ("1 Mio. $", "1000k"), ("2 Mio. $", "2000k"), ("<b>4 Mio. $</b>", "4000k")) for a, b, c, d in [(LZ, LI, KZ, KI)]],
            [50 * mm, 32 * mm, 30 * mm, 30 * mm, 28 * mm])]
s += [P(f"Erste Auszahlung erst nach rund {T_A1[0]:.0f} Monaten, weil 10 % Puffer im Konto stehen bleiben (schützt vor Kontoverlust). "
        f"4 Mio. $ werden in {LZ['bis 4000k Anteil']:.0f} % der Verläufe innerhalb von 48 Monaten erreicht.", st_small)]
# Grafik: freigegebenes Kapital und Kasse
R = MC8[("Langzeit 2021-2026", "selbst")]; fu = np.array([r["funded"] for r in R]); ks = np.array([r["kasse"] for r in R]); mo = np.arange(fu.shape[1]) + 1
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.6), dpi=200)
for ax, arr, lab in ((axs[0], fu, "freigegebenes Handelskapital"), (axs[1], ks, "kumulierte Kasse (Auszahlungen − Gebühren)")):
    ax.fill_between(mo, np.quantile(arr, .1, axis=0), np.quantile(arr, .9, axis=0), color="#257de0", alpha=0.16, lw=0, label="mittlere 80 % der Verläufe")
    ax.plot(mo, np.median(arr, axis=0), color="#14233c", lw=1.8, label="Median"); ax.set_title(lab, fontsize=8.2, loc="left"); ax.set_xlabel("Monat")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: (f"{v / 1e6:.1f} Mio." if abs(v) >= 1e6 else f"{v / 1e3:.0f}k") if v else "0"))
for lvl, tx in ((4e5, "400k"), (2e6, "2 Mio."), (4e6, "4 Mio.")):
    axs[0].axhline(lvl, color="#9aa3ae", lw=0.7, ls="--"); axs[0].annotate(tx, (mo[-1], lvl), xytext=(0, 2), textcoords="offset points", ha="right", fontsize=6.6, color="#666666")
axs[0].legend(frameon=False, fontsize=6.6, loc="upper left"); fig.tight_layout(); fig.savefig(S + "r728_skal.png"); plt.close(fig)
s += [Image(S + "r728_skal.png", width=170 * mm, height=63 * mm)]
s += [P("Was dabei herauskommt (Median, in Klammern die schwächsten 5 % der Verläufe)", st_h2)]
s += [table([["", "Langzeit, selbstfinanziert", "Langzeit, mit Investor", "letzte Jahre, selbstfinanziert"],
             ["Kasse nach 12 Monaten", usd(LZ.Kasse12), usd(LI.Kasse12), usd(KZ.Kasse12)],
             ["Kasse nach 24 Monaten", usd(LZ.Kasse24), usd(LI.Kasse24), usd(KZ.Kasse24)],
             ["Kasse nach 36 Monaten", usd(LZ.Kasse36), usd(LI.Kasse36), usd(KZ.Kasse36)],
             ["Kasse nach 48 Monaten", f"{usd(LZ.Kasse48)} ({usd(LZ.Kasse48_5)})", f"{usd(LI.Kasse48)} ({usd(LI.Kasse48_5)})", f"{usd(KZ.Kasse48)} ({usd(KZ.Kasse48_5)})"],
             ["Ertrag je Monat im Endausbau", f"{usd(LZ.Monat_letzte6)} ({usd(LZ.Monat_letzte6_5)})", f"{usd(LI.Monat_letzte6)} ({usd(LI.Monat_letzte6_5)})", f"{usd(KZ.Monat_letzte6)} ({usd(KZ.Monat_letzte6_5)})"],
             ["Benötigtes Startgeld", f"{usd(LZ.Investor)} (95 %: {usd(LZ.Investor95)})", f"{usd(LI.Investor)} (95 %: {usd(LI.Investor95)})", f"{usd(KZ.Investor)} (95 %: {usd(KZ.Investor95)})"],
             ["Kontoverluste in 48 Monaten (neue Prüfung)", f"{LZ.Kontoverluste:.0f}", f"{LI.Kontoverluste:.0f}", f"{KZ.Kontoverluste:.0f}"]],
            [50 * mm, 40 * mm, 40 * mm, 40 * mm])]
s += [Spacer(1, 4), box(P("<b>Wichtig zur Skalierung:</b> Alle Konten handeln dieselben Signale – schlechte Phasen treffen alle Konten gleichzeitig "
                          f"(in den schwächsten 5 % der Verläufe ist sogar ein Halbjahr im Endausbau negativ). 4 Mio. $ erfordern rund 40 Konten bei "
                          "etwa 9 Anbietern; für The5ers, Hola Prime und die weiteren Anbieter sind Regeln und Obergrenzen noch zu bestätigen. "
                          "Manche Anbieter verbieten gleiche Trades auf mehreren Konten oder bei mehreren Firmen – das muss vor jedem Ausbau geprüft werden.", st_body), WARNBG, WARN)]
s += [P("Mittelverwendung", st_h2)]
s += bullets([f"Startgeld selbstfinanziert: im Median {usd(LZ.Investor)} (erste Prüfungsgebühren), in ungünstigen Verläufen bis {usd(LZ.Investor95)}.",
              f"Mit Investor (sofortiger Ausbau): im Median {usd(LI.Investor)}, in ungünstigen Verläufen bis {usd(LI.Investor95)}; 4 Mio. $ dann nach {LI['bis 4000k Monat']:.0f} statt {L4:.0f} Monaten.",
              "Laufend: Gebühren für neue Prüfungen nach Kontoverlust (aus der Kasse), virtuelle Server für MetaTrader 5 (ca. 20–40 $ je Monat und Server).",
              "Beteiligung und Auszahlungsrhythmus an den Investor: nach individueller Vereinbarung."])
s += [P("5. Risiken und Hinweise", st_h1)]
s += bullets(["<b>Rückrechnung ist keine Garantie.</b> Märkte ändern sich; eine Strategie kann ihren Vorteil verlieren. Die Ergebnisse 2025–2026 liegen weit über dem Durchschnitt.",
              "<b>Kontoverlust:</b> In rund einem Drittel der 24-Monats-Verläufe wird mindestens ein Konto beendet. Für den Investor bedeutet das die erneute Prüfungsgebühr, "
              "nicht den Verlust des Handelskapitals.",
              "<b>Anbieterrisiko:</b> FTMO kann Regeln, Preise oder Auszahlungsbedingungen ändern oder Konten ablehnen. Gehandelt wird auf simulierten Konten; ausgezahlt werden Belohnungen.",
              "<b>Technik:</b> Ausfall von Server, Internet oder Plattform kann zu verpassten oder fehlerhaften Trades führen.",
              "<b>Übernacht-Kosten (Swap) und Spreads</b> bei FTMO können von den angenommenen Werten abweichen.",
              "Dieses Dokument ist keine Anlageberatung und kein Angebot im rechtlichen Sinn. Steuern und rechtliche Gestaltung sind gesondert zu klären."])
doc.build(s); print("PDF:", OUT)
