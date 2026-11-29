# r750_pdf_de: Investor-PDF (Deutsch) - Index-, Gold- und Bitcoin-CFD auf FTMO 100K und weiteren CFD-Prop-Konten, Ziel 4 Mio. $ (r748b/r750/r750b/r750c). Handelslogik wird NICHT beschrieben (vertraulich).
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
OUT = "berichte/Investor_CFD_FTMO_4Mio_DE.pdf"
TAB = pd.read_csv("nacht/r748b_ftmo.csv"); B = pickle.load(open(S + "r750b.pkl", "rb")); KH = B["K"]; VERT = B["vert"]; C1 = pickle.load(open(S + "r750c.pkl", "rb"))
HAUPT = "B + BTC klein (625)"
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
H = zeile(HAUPT); Hm = zeile(HAUPT, False)
PM, P5, P95 = np.median(VERT), np.quantile(VERT, .05), np.quantile(VERT, .95)
E8 = pickle.load(open(S + "r750_ergebnis.pkl", "rb")); Z8 = E8["tab"]; MC8 = E8["mc"]
def z8(basis, plan): return Z8[(Z8.Basis == basis) & (Z8.Plan == plan)].iloc[0]
LZ, LI, KZ, KI = z8("Langzeit 2021-2026", "selbst"), z8("Langzeit 2021-2026", "investor"), z8("letzte Jahre 2024-2026", "selbst"), z8("letzte Jahre 2024-2026", "investor")
L4 = LZ["bis 4000k Monat"]; LE = LZ.Monat_letzte6; CL, CK = C1["Langzeit 2021-2026"], C1["letzte Jahre 2024-2026"]
# ---------------------------------------------------------------- Grafiken
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": "#b9bfc8", "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e9ee", "grid.linewidth": 0.6})
fk = FuncFormatter(lambda v, p: f"{v / 1e3:.0f}k $" if v else "0")
kv = KH["kurven"]; ges = kv["ges"]
fig, ax = plt.subplots(figsize=(7.0, 2.8), dpi=200)
for key, c, l in (("ges", "#14233c", "Gesamt"), ("nas", "#257de0", "Index-System"), ("gold", "#d4a017", "Gold-System"), ("btc", "#8a5cc2", "Bitcoin-System")):
    sr = kv[key]; ax.plot(sr.index, sr.values, color=c, lw=1.6 if key == "ges" else 1.15, label=l)
    ax.annotate(usd(sr.values[-1]), (sr.index[-1], sr.values[-1]), xytext=(4, 0), textcoords="offset points", fontsize=7, va="center", color="#191919")
ax.yaxis.set_major_formatter(fk); ax.set_ylabel("kumulierter Gewinn"); ax.legend(frameon=False, loc="upper left", fontsize=7.5)
ax.set_xlim(right=ges.index[-1] + pd.Timedelta(days=200)); fig.tight_layout(); fig.savefig(S + "r750_kurve.png"); plt.close(fig)
jahre = pd.Series(KH["jahre"]); fig, ax = plt.subplots(figsize=(7.0, 2.2), dpi=200)
ax.bar([str(j) for j in jahre.index], jahre.values, color="#257de0", zorder=3, width=0.6)
for i, v in enumerate(jahre.values): ax.annotate(usd(v), (i, v), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7.2)
ax.yaxis.set_major_formatter(fk); ax.set_ylabel("Ergebnis je Jahr"); fig.tight_layout(); fig.savefig(S + "r750_jahre.png"); plt.close(fig)
fig, ax = plt.subplots(figsize=(7.0, 2.4), dpi=200)
ax.hist(VERT, bins=40, color="#257de0", alpha=0.85, zorder=3)
for v, l in ((P5, "5 %"), (PM, "Median"), (P95, "95 %")):
    ax.axvline(v, color="#14233c", lw=1, ls="--"); ax.annotate(f"{l}: {usd(v)}", (v, ax.get_ylim()[1] * 0.92), xytext=(3, 0), textcoords="offset points", fontsize=7)
ax.set_xlabel("Netto-Ertrag je Monat (Durchschnitt über 24 Monate, nach Gewinnanteil und Gebühren)"); ax.set_ylabel("Anzahl Verläufe")
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v:,.0f} $".replace(",", "."))); fig.tight_layout(); fig.savefig(S + "r750_verteilung.png"); plt.close(fig)
R = MC8[("Langzeit 2021-2026", "selbst")]; fu = np.array([r["funded"] for r in R]); ks = np.array([r["kasse"] for r in R]); mo = np.arange(fu.shape[1]) + 1
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.6), dpi=200)
for ax, arr, lab in ((axs[0], fu, "freigegebenes Handelskapital"), (axs[1], ks, "kumulierte Kasse (Auszahlungen − Gebühren)")):
    ax.fill_between(mo, np.quantile(arr, .1, axis=0), np.quantile(arr, .9, axis=0), color="#257de0", alpha=0.16, lw=0, label="mittlere 80 % der Verläufe")
    ax.plot(mo, np.median(arr, axis=0), color="#14233c", lw=1.8, label="Median"); ax.set_title(lab, fontsize=8.2, loc="left"); ax.set_xlabel("Monat")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, p: (f"{v / 1e6:.1f} Mio." if abs(v) >= 1e6 else f"{v / 1e3:.0f}k") if v else "0"))
for lvl, tx in ((4e5, "400k"), (2e6, "2 Mio."), (4e6, "4 Mio.")):
    axs[0].axhline(lvl, color="#9aa3ae", lw=0.7, ls="--"); axs[0].annotate(tx, (mo[-1], lvl), xytext=(0, 2), textcoords="offset points", ha="right", fontsize=6.6, color="#666666")
axs[0].legend(frameon=False, fontsize=6.6, loc="upper left"); fig.tight_layout(); fig.savefig(S + "r750_skal.png"); plt.close(fig)
# ---------------------------------------------------------------- Dokument
def deko(c, doc):
    c.saveState(); c.setFont("DV", 7.5); c.setFillColor(GREY)
    c.drawString(20 * mm, 10 * mm, "Investitionsplan · automatisierter Handel auf CFD-Prop-Konten · Stand 29.11.2026 · vertraulich")
    c.drawRightString(190 * mm, 10 * mm, f"Seite {doc.page}"); c.setStrokeColor(RULE); c.setLineWidth(0.5); c.line(20 * mm, 14 * mm, 190 * mm, 14 * mm); c.restoreState()
doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Investitionsplan CFD-Prop-Konten 4 Mio.", author="Handelsprojekt")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(20 * mm, 20 * mm, 170 * mm, 259 * mm, id="f")], onPage=deko)])
monate_bt = (ges.index[-1] - ges.index[0]).days / 30.44
s = []
s += [P("Investitionsplan", st_title), P("Automatisierter Handel mit Index-, Gold- und Bitcoin-CFDs auf FTMO und weiteren Prop-Konten – Ziel 4 Mio. $ Handelskapital", st_sub)]
s += [kpis([(usd(PM), "Netto je Monat und 100K-Konto (Median, 24-Monats-Simulation, streng)"),
            (f"{usd(P5)} – {usd(P95)}", "Spanne je Monat (5 % bis 95 % der Verläufe)"),
            (f"{L4:.0f} Monate", "bis 4 Mio. $ Handelskapital (Median, selbstfinanziert, 2021–2026)"),
            ("590 $", "größtes Risiko je Konto: die Prüfungsgebühr (Annahme)")]), Spacer(1, 10)]
s += [P("Kurzfassung", st_h1)]
s += bullets([
    "Drei vollautomatische, regelbasierte Handelssysteme (Expert Advisors für MetaTrader 5) handeln einen <b>Nasdaq-100-Index-CFD</b>, den <b>Gold-CFD (XAUUSD)</b> "
    "und einen <b>Bitcoin-CFD</b>. Die drei Ergebnisse hängen praktisch nicht zusammen (Korrelation −0,01 bis +0,04). Die Handelslogik ist vertraulich und nicht Teil dieses Dokuments.",
    "Gehandelt wird mit Kapital von Prop-Anbietern, Hauptanbieter <b>FTMO</b> (100.000 $, 2-Step). Der Investor finanziert nur Prüfungsgebühren; "
    "ein Verlust auf dem Handelskonto trifft nicht das Kapital des Investors, sondern beendet höchstens das Konto.",
    f"Simulation mit den FTMO-Regeln (Stand 29.11.2026) über 24 Monate, 2.000 Verläufe aus 2021–2026: Median <b>{usd(PM)}</b> netto je Monat und Konto "
    f"(ohne Bitcoin-System {usd(zeile('A Nasdaq + Gold (R 1.250)').Median_Monat)}). Der tatsächliche Ablauf 2021–2026 hätte rund <b>{usd(H.Ist_Monat)}</b> je Monat ergeben.",
    f"Erstes Konto (Median): Phase 1 nach {dz(CL['p1'][0], 1)} Monaten bestanden, freigegeben nach {dz(CL['p3'][0], 1)} Monaten, erste Auszahlung nach {dz(CL['a1'][0], 1)} Monaten.",
    "Index- und Gold-System sind unabhängig bestätigt: Berechnung auf Börsendaten und MetaTrader-5-Strategietester eines CFD-Brokers liefern dieselben Trades "
    "(Index 2024–2026: 495 von 509 Trades identisch; Gold: alle 156 Handelstage identisch). Für das Bitcoin-System steht dieser Abgleich noch aus.",
    f"<b>Ziel 4 Mio. $ Handelskapital</b> über FTMO (inkl. Skalierungsplan), The5ers, Blue Guardian und weitere Anbieter: im Median nach <b>{L4:.0f} Monaten</b> "
    f"(selbstfinanziert) bzw. {LI['bis 4000k Monat']:.0f} Monaten (mit Investor); Ertrag im Endausbau im Median <b>{usd(LE)}</b> je Monat."])
s += [Spacer(1, 4), box(P("<b>Wichtig:</b> Alle Zahlen stammen aus Rückrechnungen und Simulationen und sind keine Garantie. 2025–2026 waren deutlich besser als 2021–2024; "
                          "geplant wird deshalb mit allen Jahren seit 2021. Alle Konten handeln dieselben Signale – schlechte Phasen treffen alle Konten gleichzeitig.", st_body), WARNBG, WARN)]
s += [PageBreak(), P("1. Welche Anbieter passen", st_h1)]
s += [P("Für vollautomatische Systeme entscheiden die Kontoregeln so viel wie die Strategie. Am 29.11.2026 wurden die offiziellen Regelseiten der wichtigsten "
        "CFD-Prop-Anbieter gelesen. Entscheidend: Expert Advisors erlaubt, feste Verlustgrenze, kein Zwangs-Stop für jede Position, keine Regel, die alle "
        "Positionen bei kleinem offenem Verlust schließt, und mehrere Konten erlaubt.")]
s += [table([["Anbieter (100K)", "Expert Advisors", "Wichtige Regeln", "Bewertung"],
             ["<b>FTMO 2-Step</b>", "erlaubt", "Ziel 10 % / 5 %, Tag 5 %, gesamt 10 % fest, 80–90 %, bis 400.000 $ je Trader, Skalierung bis 2 Mio. $", "<b>Hauptanbieter</b>"],
             ["The5ers High Stakes", "nur mit schriftlicher Erlaubnis", "Ziel 10 % / 5 %, Tag 5 %, gesamt 10 %, nur 1 × 100K je Trader, Gebühr nicht erstattet", "1 Konto, nach Freigabe"],
             ["Blue Guardian 2-Step", "erlaubt (eigene)", "Ziel 8 % / 4 %, Tag 4 %, gesamt 8 % fest, 85 %; schließt alle Positionen bei 2 % offenem Verlust", "mit halbem Risiko"],
             ["FundedNext Stellar", "ab 50K verboten", "–", "ungeeignet"],
             ["E8 Markets", "erlaubt", "nur 1-Step, Tag 3 %, gesamt 4 % nachziehend, Regel „bester Tag ≤ 40 %“", "ungeeignet"]],
            [32 * mm, 30 * mm, 78 * mm, 30 * mm])]
s += [P("Quellen: offizielle Seiten der Anbieter (ftmo.com, the5ers.com, blueguardian.com, help.fundednext.com, E8-Hilfecenter), gelesen am 29.11.2026. "
        "Preise teils nicht lesbar – Gebühren sind Annahmen. Vor jedem Kauf erneut prüfen.", st_small)]
s += [P("FTMO-Regeln, die für dieses Konzept gelten (ftmo.com, 29.11.2026)", st_h2)]
s += [table([["Regel", "Wert (FTMO 2-Step, 100.000 $)"],
             ["Gewinnziel Phase 1 / 2", "10 % / 5 %, je mindestens 4 Handelstage"],
             ["Tagesverlust", "5 % vom Kontostand um 00:00 Uhr MEZ/MESZ; offene Positionen zählen mit"],
             ["Gesamtverlust", "10 %, fest vom Startkapital"],
             ["Gewinnanteil", "80 %, 90 % mit Skalierungsplan"],
             ["Auszahlung", "auf Antrag ab dem 14. Tag nach dem ersten Trade; Gebühr wird mit der ersten Auszahlung erstattet"],
             ["Skalierungsplan", "+25 % alle 4 Monate bis 2 Mio. $ (mind. 10 % Gewinn und 2 Auszahlungen in 4 Monaten)"],
             ["Obergrenze", "400.000 $ je Trader bzw. Strategie vor der Skalierung (z. B. 4 × 100K)"],
             ["Expert Advisors", "erlaubt, kein Stop-Loss vorgeschrieben; Grenzen 200 offene Orders, 2.000 Positionen je Tag"],
             ["Standard- vs. Swing-Konto", "Standard (ausgezahlte Phase): kein Halten über Pausen > 2 Std., keine Orderausführung 2 Min. vor/nach wichtigen "
              "Wirtschaftsdaten (auch Stop/Ziel); Swing: beides frei, Hebel 1:30 statt 1:100"]],
            [42 * mm, 128 * mm])]
s += [Spacer(1, 4), box(P("<b>Empfehlung Kontotyp:</b> FTMO 2-Step <b>Swing</b>. Die Systeme haben keinen Nachrichten-Filter; im Standard-Konto könnte ein Stop "
                          "oder Ziel, das zufällig in den 2 Minuten um eine Wirtschaftsmeldung ausgeführt wird, zur Kündigung führen. Den Hebel für Bitcoin im Swing-Konto "
                          "vor dem Kauf im FTMO-Testkonto prüfen.", st_body))]
s += [PageBreak(), P("2. Die Handelssysteme (ohne Handelslogik)", st_h1)]
s += [table([["", "Index-System", "Gold-System", "Bitcoin-System"],
             ["Markt", "Nasdaq-100-Index-CFD", "Gold-CFD (XAUUSD)", "Bitcoin-CFD (BTCUSD)"],
             ["Haltedauer", "innerhalb des Handelstages", "einige Stunden, ein Teil über Nacht, nie über das Wochenende", "einige Stunden, Montag–Freitag"],
             ["Häufigkeit", "~185 Trades je Jahr", "~45 Trades je Jahr", "~90 Positionen je Jahr"],
             ["Risiko", "1,25 % je Trade, fester Stop", "1,25 % bzw. 0,625 % je Trade, fester Stop", "0,625 % bis zum Stop; ein zweiter Teil gleicher Größe mit Zeitausstieg"],
             ["Schutz", "Tagessperre, eine Position gleichzeitig", "höchstens ein Einstieg je Tag, kein Handel an US-Feiertagen", "Spread-Filter, Ausstieg am selben Tag"]],
            [24 * mm, 45 * mm, 52 * mm, 49 * mm])]
s += [P("Ein viertes System (Ethereum) wurde geprüft und <b>nicht aufgenommen</b>: Bei den Spreads der CFD-Broker (gemessen bis 0,41 %) verliert es seinen Vorteil.", st_small)]
s += [Spacer(1, 4), P("Rückrechnung 2021 bis November 2026 (100.000 $, Plan-Risiko, ohne Prop-Regeln)", st_h2)]
s += [Image(S + "r750_kurve.png", width=170 * mm, height=68 * mm)]
s += [table([["Kennzahl", "Wert"],
             ["Trades", f"{KH['trades']:,}".replace(",", ".")], ["Trefferquote", pz(KH["treffer"])], ["Gewinnfaktor (Gewinne / Verluste)", dz(KH["pf"])],
             ["Ergebnis gesamt", f"{usd(KH['netto'])} in {monate_bt:.0f} Monaten (Ø {usd(KH['netto'] / monate_bt)} je Monat)"],
             ["Monate im Plus", pz(KH["monate_pos"])], ["Schlechtester Tag", usd(KH["schlechtester_tag"]) + " (Tagesgrenze 5.000 $)"],
             ["Größter Rückgang", usd(KH["dd"]) + " – auf einem FTMO-Konto wäre das Konto vorher beendet worden; das ist in der Simulation unten enthalten"]],
            [62 * mm, 108 * mm])]
s += [Image(S + "r750_jahre.png", width=170 * mm, height=53 * mm)]
s += [P("2024 war das schwächste Jahr; 2025 und 2026 waren außergewöhnlich stark. Enthalten sind Handelskosten (Spread/Gebühren) und geschätzte Übernacht-Kosten.", st_small)]
s += [PageBreak(), P("3. Simulation mit den FTMO-Regeln", st_h1)]
s += [P("2.000 mögliche Verläufe über 24 Monate aus zufälligen 20-Tage-Abschnitten 2021–2026, mit allen FTMO-Regeln: Prüfung (Phase 1 und 2), ausgezahltes Konto, "
        "Auszahlung alle 14 Tage (80 %, 10.000 $ Puffer bleiben im Konto), Tages- und Gesamtgrenze, neue Prüfung (590 $) nach Kontoverlust. „Streng“ zählt jeden Trade, "
        "dessen voller Stop eine Grenze reißen könnte, schon als Bruch.")]
rows = [["Variante (je 100K-Konto)", "Median / Monat", "5 % / 95 %", "Konto beendet¹", "Verlust²"]]
for nm, lab in (("A Nasdaq + Gold (R 1.250)", "Index + Gold"), (HAUPT, "<b>Index + Gold + Bitcoin (Plan)</b>"),
                ("C + BTC klein (625) + ETH 10 %", "Plan + Ethereum (nur bei kleinem Spread)"), ("D + BTC (1.000)", "Bitcoin größer (1,0 %)")):
    z = zeile(nm)
    if nm == HAUPT: rows.append([lab, usd(PM), f"{usd(P5)} / {usd(P95)}", pz(z.Konto_geplatzt), pz(z.Verlust)])
    else: rows.append([lab, usd(z.Median_Monat), f"{usd(z.P5_Monat)} / {usd(z.P95_Monat)}", pz(z.Konto_geplatzt), pz(z.Verlust)])
s += [table(rows, [66 * mm, 26 * mm, 36 * mm, 22 * mm, 20 * mm])]
s += [P("¹ Anteil der Verläufe, in denen mindestens ein ausgezahltes Konto die Verlustgrenze erreicht. ² Anteil der Verläufe mit mehr Gebühren als Auszahlungen nach 24 Monaten. "
        f"Werte „streng“ (Plan: „mild“ {usd(Hm.Median_Monat)}). Plan-Zeile aus eigener Ziehung (2.000 Verläufe), übrige Zeilen aus dem Vergleichslauf. "
        "„Bitcoin größer“ fällt streng gerechnet stark ab: der Teil mit Zeitausstieg kann an einem Tag zu viel verlieren.", st_small)]
s += [Image(S + "r750_verteilung.png", width=170 * mm, height=58 * mm)]
s += [PageBreak(), P("4. Skalierung bis 4 Mio. $ Handelskapital", st_h1)]
s += [P("Start mit einem FTMO-Konto. Nach jeder Auszahlung werden aus den Gewinnen die Gebühren der nächsten Stufe bezahlt (selbstfinanziert) – oder ein Investor "
        "zahlt sie sofort. FTMO-Konten wachsen zusätzlich über den Skalierungsplan. Alle Konten handeln dieselben Signale; bei Blue Guardian mit halbem Risiko "
        "(Regel: Schließung bei 2 % offenem Verlust).")]
s += [table([["Stufe", "Anbieter", "neue Konten", "Regeln"],
             ["1", "FTMO", "1 × 100K", "bestätigt; Gebühr 590 $ (Annahme), mit 1. Auszahlung erstattet"],
             ["2", "FTMO", "+3 (zusammen 400.000 $)", "bestätigt: Obergrenze 400.000 $ je Trader/Strategie"],
             ["3", "The5ers + Blue Guardian", "+1 und +4", "The5ers: EA-Freigabe nötig, nur 1 Konto; Blue Guardian: halbes Risiko; Gebühren angenommen"],
             ["4–11", "weitere Anbieter A–H", "je +4", "noch auszuwählen: EA erlaubt, feste Verlustgrenze, mehrere Konten (Platzhalter, ~600 $)"],
             ["laufend", "FTMO-Skalierungsplan", "–", f"FTMO wächst bis Monat 48 im Median auf {usd(LZ.FTMO_Ende)} (Höchstwert 2 Mio. $)"]],
            [14 * mm, 38 * mm, 38 * mm, 80 * mm])]
s += [P(f"Im Endausbau sind es im Median {LZ.Konten:.0f} Konten bei etwa 11 Anbietern.", st_small)]
s += [P("Wie lange dauert es?", st_h2)]
s += [table([["Meilenstein (Median)", "selbstfinanziert", "mit Investor", "selbstfinanziert", "mit Investor"],
             ["", "<b>Langzeit 2021–2026</b>", "<b>Langzeit 2021–2026</b>", "letzte Jahre 2024–2026", "letzte Jahre 2024–2026"],
             ["erstes Konto: Phase 1 bestanden", f"{dz(CL['p1'][0], 1)} Monate (75 %: {dz(CL['p1'][1], 1)})", "", f"{dz(CK['p1'][0], 1)} Monate", ""],
             ["erstes Konto freigegeben", f"{dz(CL['p3'][0], 1)} Monate (75 %: {dz(CL['p3'][1], 1)})", "", f"{dz(CK['p3'][0], 1)} Monate", ""],
             ["erste Auszahlung", f"{dz(CL['a1'][0], 1)} Monate (75 %: {dz(CL['a1'][1], 1)})", "", f"{dz(CK['a1'][0], 1)} Monate", ""]] +
            [[f"{lab} Handelskapital freigegeben", f"{LZ['bis ' + k + ' Monat']:.0f} Monate", f"{LI['bis ' + k + ' Monat']:.0f} Monate", f"{KZ['bis ' + k + ' Monat']:.0f} Monate", f"{KI['bis ' + k + ' Monat']:.0f} Monate"]
             for lab, k in (("400.000 $", "400k"), ("1 Mio. $", "1000k"), ("2 Mio. $", "2000k"), ("<b>4 Mio. $</b>", "4000k"))],
            [50 * mm, 34 * mm, 28 * mm, 30 * mm, 28 * mm])]
s += [P(f"Erste Auszahlung erst nach einigen Monaten, weil 10 % Puffer im Konto stehen bleiben (schützt vor Kontoverlust). 4 Mio. $ werden in "
        f"{LZ['bis 4000k Anteil']:.0f} % der Verläufe innerhalb von 48 Monaten erreicht.", st_small)]
s += [Image(S + "r750_skal.png", width=170 * mm, height=63 * mm)]
s += [P("Was dabei herauskommt (Median, in Klammern die schwächsten 5 % der Verläufe)", st_h2)]
s += [table([["", "Langzeit, selbstfinanziert", "Langzeit, mit Investor", "letzte Jahre, selbstfinanziert"],
             ["Kasse nach 12 Monaten", usd(LZ.Kasse12), usd(LI.Kasse12), usd(KZ.Kasse12)],
             ["Kasse nach 24 Monaten", usd(LZ.Kasse24), usd(LI.Kasse24), usd(KZ.Kasse24)],
             ["Kasse nach 36 Monaten", usd(LZ.Kasse36), usd(LI.Kasse36), usd(KZ.Kasse36)],
             ["Kasse nach 48 Monaten", f"{usd(LZ.Kasse48)} ({usd(LZ.Kasse48_5)})", f"{usd(LI.Kasse48)} ({usd(LI.Kasse48_5)})", f"{usd(KZ.Kasse48)} ({usd(KZ.Kasse48_5)})"],
             ["Ertrag je Monat im Endausbau (letzte 6 Monate)", f"{usd(LZ.Monat_letzte6)} ({usd(LZ.Monat_letzte6_5)})", f"{usd(LI.Monat_letzte6)} ({usd(LI.Monat_letzte6_5)})", f"{usd(KZ.Monat_letzte6)} ({usd(KZ.Monat_letzte6_5)})"],
             ["Benötigtes Startgeld", f"{usd(LZ.Investor)} (95 %: {usd(LZ.Investor95)})", f"{usd(LI.Investor)} (95 %: {usd(LI.Investor95)})", f"{usd(KZ.Investor)} (95 %: {usd(KZ.Investor95)})"],
             ["Kontoverluste in 48 Monaten (neue Prüfung)", f"{LZ.Kontoverluste:.0f}", f"{LI.Kontoverluste:.0f}", f"{KZ.Kontoverluste:.0f}"]],
            [50 * mm, 40 * mm, 40 * mm, 40 * mm])]
s += [Spacer(1, 4), box(P("<b>Wichtig zur Skalierung:</b> Weil alle Konten dieselben Signale handeln, kann ein schwaches Halbjahr alle Konten zugleich treffen – "
                          f"in den schwächsten 5 % der Verläufe bringt das letzte Halbjahr im Endausbau nur rund {usd(LZ.Monat_letzte6_5)} je Monat. "
                          "Für 4 Mio. $ werden außer FTMO, The5ers und Blue Guardian noch rund 8 weitere Anbieter gebraucht, deren Regeln heute noch nicht geprüft sind; "
                          "FundedNext und E8 sind für vollautomatische Systeme nicht geeignet. Manche Anbieter verbieten gleiche Trades bei mehreren Firmen – vor jedem Ausbau prüfen.", st_body), WARNBG, WARN)]
s += [P("Mittelverwendung", st_h2)]
s += bullets([f"Startgeld selbstfinanziert: im Median {usd(LZ.Investor)} (erste Prüfungsgebühren), in ungünstigen Verläufen bis {usd(LZ.Investor95)}.",
              f"Mit Investor (sofortiger Ausbau): im Median {usd(LI.Investor)}, in ungünstigen Verläufen bis {usd(LI.Investor95)}; 4 Mio. $ dann nach {LI['bis 4000k Monat']:.0f} statt {L4:.0f} Monaten.",
              "Laufend: Gebühren für neue Prüfungen nach Kontoverlust (aus der Kasse), virtuelle Server für MetaTrader 5 (ca. 20–40 $ je Monat und Server).",
              "Beteiligung und Auszahlungsrhythmus an den Investor: nach individueller Vereinbarung."])
s += [P("5. Risiken und Hinweise", st_h1)]
s += bullets(["<b>Rückrechnung ist keine Garantie.</b> Märkte ändern sich; ein System kann seinen Vorteil verlieren. 2025–2026 liegen weit über dem Durchschnitt.",
              "<b>Bitcoin-System:</b> noch nicht mit dem MetaTrader-5-Strategietester abgeglichen; ein Teil der Position hat keinen festen Stop (Zeitausstieg).",
              "<b>Kontoverlust:</b> In rund einem Drittel der 24-Monats-Verläufe wird mindestens ein Konto beendet – für den Investor bedeutet das die erneute Prüfungsgebühr, "
              "nicht den Verlust von Handelskapital.",
              "<b>Anbieterrisiko:</b> Anbieter können Regeln, Preise oder Auszahlungen ändern oder Konten ablehnen. Gehandelt wird auf simulierten Konten; ausgezahlt werden Belohnungen.",
              "<b>Technik:</b> Ausfall von Server, Internet oder Plattform kann zu verpassten oder fehlerhaften Trades führen.",
              "<b>Spreads und Übernacht-Kosten</b> bei den Anbietern können von den angenommenen Werten abweichen.",
              "Dieses Dokument ist keine Anlageberatung und kein Angebot im rechtlichen Sinn. Steuern und rechtliche Gestaltung sind gesondert zu klären."])
doc.build(s); print("PDF:", OUT)
