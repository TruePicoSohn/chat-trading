#!/usr/bin/env python3
# r770_pdf_de = Kopie von r767_pdf_de: Quellen r770 (USDJPY Monatsletzter 3 %, im Tag zuerst).
# r767_pdf_de: Investor-PDF (Deutsch) ohne Ziel-Deckel, maximale Skalierung, alle 4 Systeme (Index, Gold, Bitcoin, Devisen USD/JPY).
# Quellen: berichte/FTMO_100K_Alle_Bots_Plan_Monatsletzter.xlsx (r768) und r768.pkl (Flotte ohne Deckel, r768b); USDJPY nur Monatsletzter (Nutzerwunsch). Handelslogik wird NICHT beschrieben (vertraulich).
import pickle, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
XL = "berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx"
OUT = "berichte/Investor_FTMO_4_Systeme_Max_DE.pdf"
ERG = pickle.load(open(SP + "r770.pkl", "rb"))
KG = pd.read_excel(XL, sheet_name="Kennzahlen gesamt").set_index("Kennzahl").Wert
JB = pd.read_excel(XL, sheet_name="Je Bot").set_index("Bot")
KO = pd.read_excel(XL, sheet_name="Korrelation", index_col=0); _ko = KO.values[~np.eye(len(KO), dtype=bool)]; KMIN, KMAX = _ko.min(), _ko.max()
MC1 = pd.read_excel(XL, sheet_name="Monte-Carlo"); MC1 = MC1[MC1.Plan.str.startswith("ALLE")].set_index("Bloecke")
WO = pd.read_excel(XL, sheet_name="Start jede Woche")
TG = pd.read_excel(XL, sheet_name="Tagesergebnisse", parse_dates=["Datum"]).set_index("Datum")
A21 = pd.read_excel(XL, sheet_name="Ablauf ab 2021"); A24 = pd.read_excel(XL, sheet_name="Ablauf ab 2024")

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
NAVY = colors.HexColor("#14233c"); INK = colors.HexColor("#191919"); GREY = colors.HexColor("#666666"); RULE = colors.HexColor("#d9dde3")
PANEL = colors.HexColor("#f3f5f8"); ACCENT = colors.HexColor("#257de0"); WARN = colors.HexColor("#b4541a"); WARNBG = colors.HexColor("#fdf3ec")


def usd(x): return ("−" if x < 0 else "") + f"{abs(x):,.0f} $".replace(",", ".")
def mio(x): return (f"{x / 1e6:.1f}".replace(".", ",") + " Mio. $") if abs(x) >= 1e6 else usd(x)
def pz(x, n=0): return f"{x:.{n}f} %".replace(".", ",")
def dz(x, n=2): return f"{x:.{n}f}".replace(".", ",")


st_body = ParagraphStyle("b", fontName="DV", fontSize=9.4, leading=13.6, textColor=INK, spaceAfter=5)
st_small = ParagraphStyle("s", parent=st_body, fontSize=7.8, leading=10.6, textColor=GREY)
st_title = ParagraphStyle("t", fontName="DVB", fontSize=20, leading=25, textColor=NAVY, spaceAfter=4)
st_sub = ParagraphStyle("st", fontName="DV", fontSize=11, leading=15, textColor=GREY, spaceAfter=12)
st_h1 = ParagraphStyle("h1", fontName="DVB", fontSize=14, leading=18, textColor=NAVY, spaceBefore=8, spaceAfter=7)
st_h2 = ParagraphStyle("h2", fontName="DVB", fontSize=10.5, leading=14, textColor=NAVY, spaceBefore=7, spaceAfter=4)
st_cell = ParagraphStyle("c", fontName="DV", fontSize=8.2, leading=10.6, textColor=INK)
st_cellb = ParagraphStyle("cb", parent=st_cell, fontName="DVB")
st_kv = ParagraphStyle("kv", fontName="DVB", fontSize=14, leading=17, textColor=NAVY)
st_kl = ParagraphStyle("kl", fontName="DV", fontSize=7.4, leading=9.4, textColor=GREY)
st_bul = ParagraphStyle("bu", parent=st_body, leftIndent=11, bulletIndent=0, spaceAfter=3)


def P(t, s=st_body): return Paragraph(t, s)
def bullets(items): return [Paragraph(t, st_bul, bulletText="•") for t in items]


def table(rows, widths):
    data = [[P(str(c), st_cellb if i == 0 else st_cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY), ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
                           ("BACKGROUND", (0, 0), (-1, 0), PANEL), ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
                           ("LEFTPADDING", (0, 0), (-1, -1), 3.5), ("RIGHTPADDING", (0, 0), (-1, -1), 3.5)]))
    return t


def box(content, bg=PANEL, edge=ACCENT):
    t = Table([[content]], colWidths=[170 * mm]); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


def kpis(values):
    cells = []
    for v, l in values:
        inner = Table([[P(v, st_kv)], [P(l, st_kl)]], colWidths=[39 * mm]); inner.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1)])); cells.append(inner)
    t = Table([cells], colWidths=[42.5 * mm] * len(values)); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PANEL), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBEFORE", (1, 0), (-1, -1), 1.2, colors.white), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    return t


# ---------------------------------------------------------------- Zahlen
NAMEN = {"Nasdaq": "Index-System", "Gold": "Gold-System", "BTC": "Bitcoin-System", "USDJPY": "Devisen-System"}
w12 = WO[WO.Monate_Rest >= 12]
erst = dict(p1=WO.Wochen_Phase1.median() / 4.345, fu=WO.Wochen_Funded.median() / 4.345, a1=WO.Wochen_erste_Auszahlung.median() / 4.345,
            a1_25=WO.Wochen_erste_Auszahlung.quantile(.25) / 4.345, a1_75=WO.Wochen_erste_Auszahlung.quantile(.75) / 4.345)
WO["jahr"] = pd.to_datetime(WO.Start).dt.year
a1_2025 = WO[WO.jahr == 2025].Wochen_erste_Auszahlung.median() / 4.345
m_all, m_weak, m_strong = MC1.loc["Bloecke 2021-2026"], MC1.loc["Bloecke 2021-2023 (schwaecher)"], MC1.loc["Bloecke 2024-2026 (staerker)"]


def ist_kennz(A):
    A = A.copy(); A["Datum"] = pd.to_datetime(A.Datum)
    t0 = A.Datum.iloc[0]; aus = A[A.Art == "Auszahlung"]; ende = TG.index[-1]
    netto = A.Betrag_usd.sum(); mon = (ende - t0).days / 30.44
    return dict(erste=(aus.Datum.iloc[0] - t0).days / 30.44, n=len(aus), netto=netto, je_monat=netto / mon, median=aus.Betrag_usd.median())


I21, I24 = ist_kennz(A21), ist_kennz(A24)
MEIL = [4e5, 1e6, 2e6, 4e6, 1e7]


def mc(szen, plan):
    R = ERG["mc"][(szen, plan)]
    fu = np.array([r["fu_m"] for r in R]); ks = np.array([r["ks_m"] for r in R]); me = np.array([r["meil"] for r in R], dtype=float); me[me < 0] = np.nan
    l6 = np.array([r["letzte6"] for r in R]); inv = np.array([r["investor"] for r in R]); gp = np.array([r["geplatzt"] for r in R]); ko = np.array([r["konten"] for r in R])
    return dict(fu=fu, ks=ks, me=me, l6=l6, inv=inv, gp=gp, ko=ko,
                ks12=np.median(ks[:, 11]), ks24=np.median(ks[:, 23]), ks36=np.median(ks[:, 35]), ks48=np.median(ks[:, -1]), ks48_5=np.quantile(ks[:, -1], .05),
                l6m=np.median(l6), l6_5=np.quantile(l6, .05), fu48=np.median(fu[:, -1]), invm=np.median(inv), inv95=np.quantile(inv, .95), gpm=np.median(gp), kom=np.median(ko))


MA_S, MA_I, MB_S, MB_I = mc("A", "selbst"), mc("A", "investor"), mc("B", "selbst"), mc("B", "investor")


def meil_txt(M, k):
    share = 100 * np.mean(~np.isnan(M["me"][:, k]))
    if share < 50: return f"nicht in 48 Monaten ({pz(share)} erreichen es)" if share > 0 else "nicht in 48 Monaten"
    return f"{np.nanmedian(M['me'][:, k]) / 21:.0f} Monate" + ("" if share >= 99.5 else f" ({pz(share)})")


def ist(szen, plan, ab):
    d = ERG["ist"][(szen, plan, ab)]; V = d["V"]; jm = V.Netto_Tag.groupby(V.index.to_period("M")).sum()
    return dict(kasse=d["netto"], l12=jm.iloc[-12:].mean(), fu=V.Funded.iloc[-1], ko=d["konten"], inv=d["investor"], mon=(V.index[-1] - V.index[0]).days / 30.44)


IA21, IA24, IB21, IB24 = ist("A", "selbst", "ab 01/2021"), ist("A", "selbst", "ab 01/2024"), ist("B", "selbst", "ab 01/2021"), ist("B", "selbst", "ab 01/2024")

# ---------------------------------------------------------------- Grafiken
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": "#b9bfc8", "xtick.color": "#666666", "ytick.color": "#666666",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e9ee", "grid.linewidth": 0.6})
fk = FuncFormatter(lambda v, p: f"{v / 1e3:.0f}k $" if v else "0")
fig, ax = plt.subplots(figsize=(7.0, 2.8), dpi=200)
for key, c, l in (("Summe", "#14233c", "Gesamt"), ("Nasdaq", "#257de0", "Index-System"), ("Gold", "#d4a017", "Gold-System"), ("BTC", "#8a5cc2", "Bitcoin-System"), ("USDJPY", "#2a9d6f", "Devisen-System")):
    sr = TG[key].cumsum(); ax.plot(sr.index, sr.values, color=c, lw=1.6 if key == "Summe" else 1.15, label=l)
    ax.annotate(usd(sr.values[-1]), (sr.index[-1], sr.values[-1]), xytext=(4, 0), textcoords="offset points", fontsize=7, va="center", color="#191919")
ax.yaxis.set_major_formatter(fk); ax.set_ylabel("kumulierter Gewinn"); ax.legend(frameon=False, loc="upper left", fontsize=7.5)
ax.set_xlim(right=TG.index[-1] + pd.Timedelta(days=230)); fig.tight_layout(); fig.savefig(SP + "r770_kurve.png"); plt.close(fig)
jahre = TG.Summe.groupby(TG.index.year).sum()
fig, ax = plt.subplots(figsize=(7.0, 2.1), dpi=200)
ax.bar([str(j) + ("*" if j == 2026 else "") for j in jahre.index], jahre.values, color="#257de0", zorder=3, width=0.6)
for i, v in enumerate(jahre.values): ax.annotate(usd(v), (i, v), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7.2)
ax.yaxis.set_major_formatter(fk); ax.set_ylabel("Ergebnis je Jahr"); fig.tight_layout(); fig.savefig(SP + "r770_jahre.png"); plt.close(fig)
fm = FuncFormatter(lambda v, p: ((f"{v / 1e6:.1f}".replace(".", ",") + " Mio.") if abs(v) >= 1e6 else f"{v / 1e3:.0f}k") if v else "0")
fig, axs = plt.subplots(2, 2, figsize=(7.0, 4.6), dpi=200)
for row, (M, nm) in enumerate(((MA_S, "A: nur FTMO"), (MB_S, "B: maximal"))):
    mo = np.arange(M["fu"].shape[1]) + 1
    for col, (arr, lab) in enumerate(((M["fu"], "freigegebenes Handelskapital"), (M["ks"], "Kasse (Auszahlungen − Gebühren)"))):
        ax = axs[row, col]
        ax.fill_between(mo, np.quantile(arr, .1, axis=0), np.quantile(arr, .9, axis=0), color="#257de0", alpha=0.16, lw=0, label="mittlere 80 % der Verläufe")
        ax.plot(mo, np.median(arr, axis=0), color="#14233c", lw=1.8, label="Median"); ax.set_title(f"{nm} – {lab}", fontsize=7.6, loc="left")
        ax.yaxis.set_major_formatter(fm); ax.set_xlabel("Monat", fontsize=7.5)
        if row == 0 and col == 0: ax.legend(frameon=False, fontsize=6.6, loc="upper left")
fig.tight_layout(); fig.savefig(SP + "r770_skal.png"); plt.close(fig)

# ---------------------------------------------------------------- Dokument
def deko(c, doc):
    c.saveState(); c.setFont("DV", 7.5); c.setFillColor(GREY)
    c.drawString(20 * mm, 10 * mm, "Investitionsplan · automatisierter Handel auf CFD-Prop-Konten · 4 Systeme · Stand 29.11.2026 · vertraulich")
    c.drawRightString(190 * mm, 10 * mm, f"Seite {doc.page}"); c.setStrokeColor(RULE); c.setLineWidth(0.5); c.line(20 * mm, 14 * mm, 190 * mm, 14 * mm); c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Investitionsplan 4 Systeme - maximale Skalierung", author="Handelsprojekt")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(20 * mm, 20 * mm, 170 * mm, 259 * mm, id="f")], onPage=deko)])
monate_bt = (TG.index[-1] - TG.index[0]).days / 30.44
s = []
s += [P("Investitionsplan", st_title),
      P("Vier automatisierte Handelssysteme (Index, Gold, Bitcoin, Devisen) auf FTMO und weiteren Prop-Konten – ohne Zieldeckel, maximale Skalierung", st_sub)]
s += [kpis([(usd(m_all.Median_Monat), "Netto je Monat mit EINEM 100K-Konto (Median, 24-Monats-Simulation, streng)"),
            (usd(MA_S["l6m"]), "je Monat nach 4 Jahren – nur FTMO, selbstfinanziert (Median)"),
            (usd(MB_S["l6m"]), "je Monat nach 4 Jahren – maximal mit mehreren Anbietern (Median)"),
            ("590 $", "Startkapital: eine Prüfungsgebühr; alles Weitere aus den Auszahlungen")]), Spacer(1, 10)]
s += [P("Kurzfassung", st_h1)]
s += bullets([
    "Vier vollautomatische, regelbasierte Handelssysteme (Expert Advisors für MetaTrader 5) handeln einen <b>Nasdaq-100-Index-CFD</b>, den <b>Gold-CFD</b>, "
    "einen <b>Bitcoin-CFD</b> und das Devisenpaar <b>USD/JPY</b>. Die vier Ergebnisse hängen praktisch nicht zusammen (Korrelation " + f"{KMIN:+.2f} bis {KMAX:+.2f}".replace(".", ",").replace("-", "−") + "). Die Handelslogik ist vertraulich.",
    f"Rückrechnung 2021 bis November 2026 auf 100.000 $: <b>{int(KG['Trades']):,} Trades</b>".replace(",", ".") + f", Gewinnfaktor <b>{dz(float(KG['PF_Trades']))}</b>, "
    f"Ø <b>{usd(float(KG['Schnitt_je_Monat']))}</b> je Monat, {KG['Monate_im_Plus']} Monate im Plus. Kosten (Spread, Gebühren, Übernacht) sind enthalten.",
    f"Gehandelt wird mit Kapital von Prop-Anbietern (Hauptanbieter <b>FTMO</b>, 100.000 $, 2-Step). Ein Konto bringt nach den FTMO-Regeln im Median <b>{usd(m_all.Median_Monat)}</b> je Monat "
    f"(schwache Jahre {usd(m_weak.Median_Monat)}, starke {usd(m_strong.Median_Monat)}); die erste Auszahlung kommt im Median nach {dz(erst['a1'], 1)} Monaten.",
    f"<b>Skalierung ohne Zieldeckel:</b> Aus den Auszahlungen werden weitere Konten gekauft, FTMO-Konten wachsen zusätzlich über den Skalierungsplan. "
    f"<b>Nur FTMO</b> (bis zu dessen Höchstgrenze von 2 Mio. $): nach 4 Jahren im Median {usd(MA_S['l6m'])} je Monat, Kasse {mio(MA_S['ks48'])}. "
    f"<b>Maximal</b> mit weiteren Anbietern: nach 4 Jahren im Median {usd(MB_S['l6m'])} je Monat, Kasse {mio(MB_S['ks48'])}, rund {mio(MB_S['fu48'])} Handelskapital.",
    "Unabhängig bestätigt: Index-, Gold- und Devisen-System liefern im MetaTrader-5-Strategietester eines Brokers dieselben Trades wie die eigene Rückrechnung; "
    "das Bitcoin-System ist auf zwei unabhängigen Kursquellen bestätigt (93 % gleiche Signaltage)."])
s += [Spacer(1, 4), box(P("<b>Wichtig:</b> Alle Zahlen stammen aus Rückrechnungen und Simulationen und sind keine Garantie. 2025–2026 waren deutlich besser als 2021–2024; "
                          "die Simulation mischt deshalb alle Jahre seit 2021. Alle Konten handeln dieselben Signale – schlechte Phasen treffen alle Konten gleichzeitig.", st_body), WARNBG, WARN)]

s += [PageBreak(), P("1. Anbieter und Regeln", st_h1)]
s += [P("Für vollautomatische Systeme entscheiden die Kontoregeln so viel wie die Strategie: Expert Advisors erlaubt, feste Verlustgrenze, kein Zwangs-Stop, "
        "keine Regel, die bei kleinem offenem Verlust alle Positionen schließt, mehrere Konten erlaubt.")]
s += [table([["Anbieter (100K)", "Expert Advisors", "Wichtige Regeln", "Rolle im Plan"],
             ["<b>FTMO 2-Step</b>", "erlaubt", "Ziel 10 % / 5 %, Tag 5 %, gesamt 10 % fest; Skalierung +25 % alle 4 Monate bis 2 Mio. $ über alle FTMO-Konten", "<b>Hauptanbieter (Szenario A und B)</b>"],
             ["The5ers High Stakes", "nur mit schriftlicher Erlaubnis", "Ziel 10 % / 5 %, Tag 5 %, gesamt 10 %, nur 1 × 100K je Trader", "Szenario B, 1 Konto"],
             ["Blue Guardian 2-Step", "erlaubt (eigene)", "Ziel 8 % / 4 %, Tag 4 %, gesamt 8 %; schließt alle Positionen bei 2 % offenem Verlust", "Szenario B, halbes Risiko"],
             ["weitere Anbieter A–H", "noch zu prüfen", "Annahme: Regeln wie FTMO ohne Skalierung, Gebühr ~600 $, je 4 Konten", "Szenario B (Platzhalter)"],
             ["FundedNext, E8", "verboten bzw. 1-Step eng", "–", "ungeeignet"]],
            [32 * mm, 28 * mm, 76 * mm, 34 * mm])]
s += [P("Quellen: offizielle Anbieterseiten, gelesen am 29.11.2026 (FTMO-Skalierungsplan: ftmo.com/en/scaling-plan). Gebühren teils Annahmen. Vor jedem Kauf erneut prüfen.", st_small)]
s += [P("FTMO-Regeln für dieses Konzept", st_h2)]
s += [table([["Regel", "Wert (FTMO 2-Step, 100.000 $)"],
             ["Gewinnziel Phase 1 / 2", "10 % / 5 %, je mindestens 4 Handelstage"],
             ["Tagesverlust / Gesamtverlust", "5 % vom Kontostand um Mitternacht (offene Positionen zählen) / 10 % fest vom Startkapital"],
             ["Gewinnanteil", "80 % angesetzt (FTMO nennt bis zu 90 % für 2-Step) – Gebühr mit der ersten Auszahlung zurück"],
             ["Skalierungsplan", "+25 % alle 4 Monate bei mind. 10 % Gewinn und 2 Auszahlungen in 4 Monaten und positivem Saldo; höchstens 2 Mio. $ über alle FTMO-Konten. "
              "Ob vom Start- oder aktuellen Saldo, sagt FTMO nicht – gerechnet vorsichtig mit +25.000 $ je Stufe"],
             ["Kapitalgrenze", "400.000 $ je Trader bzw. je Strategie über alle Konten vor der Skalierung (FTMO-FAQ „How many accounts can I have?“), z. B. 4 × 100K; Umgehung über andere Personen oder Registrierungen ist verboten, gleiche Trades auf mehreren Konten führen zur Sperre"],
             ["Kontotyp", "<b>Swing</b>: keine Nachrichten- und Pausenregel (die Systeme haben keinen Nachrichtenfilter)"]],
            [42 * mm, 128 * mm])]

s += [PageBreak(), P("2. Die Handelssysteme (ohne Handelslogik)", st_h1)]
s += [table([["", "Index-System", "Gold-System", "Bitcoin-System", "Devisen-System"],
             ["Markt", "Nasdaq-100-CFD", "Gold-CFD (XAUUSD)", "Bitcoin-CFD", "USD/JPY"],
             ["Haltedauer", "innerhalb des Tages", "Stunden, Teil über Nacht, nie übers Wochenende", "Stunden, Mo–Fr", "wenige Stunden, etwa einmal im Monat"],
             ["Trades je Jahr", f"~{JB.loc['Nasdaq', 'Trades_je_Monat'] * 12:.0f}", f"~{JB.loc['Gold', 'Trades_je_Monat'] * 12:.0f}",
              f"~{JB.loc['BTC', 'Trades_je_Monat'] * 12:.0f}", f"~{JB.loc['USDJPY', 'Trades_je_Monat'] * 12:.0f}"],
             ["Risiko je Trade", "1,25 %", "0,625 % je Teil", "0,625 %", "3 %"],
             ["Gewinnfaktor", dz(JB.loc["Nasdaq", "PF"]), dz(JB.loc["Gold", "PF"]), dz(JB.loc["BTC", "PF"]), dz(JB.loc["USDJPY", "PF"])],
             ["Ø je Monat (100K)", usd(JB.loc["Nasdaq", "Schnitt_je_Monat"]), usd(JB.loc["Gold", "Schnitt_je_Monat"]), usd(JB.loc["BTC", "Schnitt_je_Monat"]), usd(JB.loc["USDJPY", "Schnitt_je_Monat"])]],
            [27 * mm, 34 * mm, 38 * mm, 34 * mm, 37 * mm])]
s += [P("Alle Systeme mit festem Stop je Trade (Bitcoin: zweiter Teil mit Zeitausstieg). Die Risikohöhen sind so gewählt, dass die Tagesgrenze auch an Tagen hält, an denen alle Systeme handeln.", st_small)]
s += [P("Rückrechnung 2021 bis November 2026 (100.000 $, ohne Prop-Regeln)", st_h2)]
s += [Image(SP + "r770_kurve.png", width=170 * mm, height=68 * mm)]
s += [table([["Kennzahl", "Wert"],
             ["Trades / je Monat", f"{int(KG['Trades']):,}".replace(",", ".") + f" / {dz(float(KG['Trades_je_Monat']), 1)}"],
             ["Trefferquote / Gewinnfaktor (Trades / Tage)", f"{pz(float(KG['Trefferquote']))} / {dz(float(KG['PF_Trades']))} / {dz(float(KG['PF_Tage']))}"],
             ["Ergebnis gesamt", f"{usd(float(KG['Summe']))} in {monate_bt:.0f} Monaten (Ø {usd(float(KG['Schnitt_je_Monat']))}, Median {usd(float(KG['Median_Monat']))} je Monat)"],
             ["Monate im Plus / bester / schlechtester Monat", f"{KG['Monate_im_Plus']} / {usd(float(KG['bester_Monat']))} / {usd(float(KG['schlechtester_Monat']))}"],
             ["Schlechtester Tag / größter Rückgang", f"{usd(float(KG['schlechtester_Tag']))} (Tagesgrenze 5.000 $) / {usd(float(KG['groesster_Rueckgang']))} – auf FTMO wäre das Konto vorher beendet worden; in der Simulation enthalten"]],
            [62 * mm, 108 * mm])]
s += [Image(SP + "r770_jahre.png", width=170 * mm, height=51 * mm)]
s += [P("* 2026 bis November. Abgleich mit dem MetaTrader-5-Strategietester: Index 2024–2026 495 von 509 Trades identisch, Gold alle 156 Handelstage identisch, "
        "Devisen 2025–2026 20 von 21 Trades gleiche Richtung (Korrelation 0,94).", st_small)]

s += [PageBreak(), P("3. Ein FTMO-Konto (100K) mit allen vier Systemen", st_h1)]
s += [P("Simulation mit allen FTMO-Regeln: Prüfung (Phase 1 und 2), ausgezahltes Konto, Auszahlung alle 14 Tage (80 %, 10.000 $ Puffer bleiben stehen), Tages- und "
        "Gesamtgrenze, neue Prüfung (590 $) nach Kontoverlust. „Streng“: jeder Trade, dessen voller Stop eine Grenze reißen könnte, zählt schon als Bruch.")]
s += [table([["Start in jeder Woche 2021–2026 (Median)", "Wert"],
             ["Phase 1 bestanden", f"{dz(erst['p1'], 1)} Monate"], ["Konto freigegeben (Phase 2 bestanden)", f"{dz(erst['fu'], 1)} Monate"],
             ["Erste Auszahlung", f"{dz(erst['a1'], 1)} Monate (mittlere Hälfte {dz(erst['a1_25'], 1)}–{dz(erst['a1_75'], 1)}; Starts 2025: {dz(a1_2025, 1)})"],
             ["Netto je Monat (Starts mit mind. 12 Monaten Laufzeit)", f"{usd(w12.Netto_je_Monat.median())} (10 % schlechteste Starts ≤ {usd(w12.Netto_je_Monat.quantile(.1))}); kein Start mit Verlust"]],
            [80 * mm, 90 * mm])]
s += [P("Monte-Carlo: 2.000 Verläufe über 24 Monate", st_h2)]
def dk(t): return str(t).replace(".", ",")
s += [table([["Abschnitte aus …", "Median je Monat", "10 % / 90 %", "Konto beendet¹", "Verlust²", "Auszah­lungen (24 M.)"],
             ["2021–2026 (alle Jahre)", f"<b>{usd(m_all.Median_Monat)}</b>", f"{usd(m_all.P10_Monat)} / {usd(m_all.P90_Monat)}", m_all.Funded_geplatzt, dk(m_all.Verlust_nach_24M), f"{m_all.Auszahlungen_24M:.0f}"],
             ["2021–2023 (schwächere Jahre)", usd(m_weak.Median_Monat), f"{usd(m_weak.P10_Monat)} / {usd(m_weak.P90_Monat)}", m_weak.Funded_geplatzt, dk(m_weak.Verlust_nach_24M), f"{m_weak.Auszahlungen_24M:.0f}"],
             ["2024–2026 (stärkere Jahre)", usd(m_strong.Median_Monat), f"{usd(m_strong.P10_Monat)} / {usd(m_strong.P90_Monat)}", m_strong.Funded_geplatzt, dk(m_strong.Verlust_nach_24M), f"{m_strong.Auszahlungen_24M:.0f}"]],
            [40 * mm, 24 * mm, 34 * mm, 22 * mm, 20 * mm, 30 * mm])]
s += [P("¹ Verläufe, in denen mindestens ein ausgezahltes Konto beendet wird (dann neue Prüfung). ² Verläufe mit mehr Gebühren als Auszahlungen nach 24 Monaten.", st_small)]
s += [P("Tatsächlicher Ablauf (ein Konto, streng)", st_h2)]
s += [table([["", "Start Januar 2021", "Start Januar 2024"],
             ["erste Auszahlung nach", f"{dz(I21['erste'], 1)} Monaten", f"{dz(I24['erste'], 1)} Monaten"],
             ["Auszahlungen / Median je Auszahlung", f"{I21['n']} / {usd(I21['median'])}", f"{I24['n']} / {usd(I24['median'])}"],
             ["netto bis November 2026 / je Monat", f"{usd(I21['netto'])} / {usd(I21['je_monat'])}", f"{usd(I24['netto'])} / {usd(I24['je_monat'])}"]],
            [60 * mm, 55 * mm, 55 * mm])]
s += [P("2024 brauchte die erste Prüfung lange – solche Phasen sind in den Medianwerten oben enthalten.", st_small)]

s += [PageBreak(), P("4. Skalierung ohne Zieldeckel", st_h1)]
s += [P("Start mit einem FTMO-Konto. Nach jeder Auszahlung werden aus den Gewinnen die Gebühren der nächsten Stufe bezahlt (selbstfinanziert) – oder ein Investor zahlt sie "
        "sofort. FTMO-Konten wachsen zusätzlich über den Skalierungsplan; die Einsätze wachsen automatisch mit der Kontogröße.")]
s += bullets(["<b>Szenario A – nur FTMO:</b> 1 Konto, nach der ersten Auszahlung 4 Konten (400.000 $), danach Wachstum über den Skalierungsplan bis zur FTMO-Höchstgrenze von 2 Mio. $.",
              "<b>Szenario B – maximal:</b> wie A, dazu The5ers (1 Konto), Blue Guardian (4 Konten, halbes Risiko) und acht weitere Anbieter mit je 4 Konten. "
              "Kein Zieldeckel – die Grenze setzt nur die Zahl der Anbieter (zusammen bis 41 Konten)."])
s += [Spacer(1, 3), box(P("<b>Begriffe:</b> <b>Handelskapital</b> = Kontogröße bei den Anbietern (simuliert, gehört dem Anbieter, nicht auszahlbar – bestimmt aber die Positionsgröße und damit die Höhe der Gewinne). <b>Puffer</b> = 10 % Gewinn je Konto bleiben stehen und schützen vor der Verlustgrenze; er gehört dem Trader und kann am Ende ausgezahlt werden. <b>Kasse</b> = Summe aller Auszahlungen an den Trader (80 % Anteil) minus aller Gebühren. <b>Ertrag je Monat</b> = Auszahlungen je Monat.", st_body))]
s += [P("Meilensteine (Median, 1.000 simulierte Verläufe über 48 Monate)", st_h2)]
s += [table([["Freigegebenes Handelskapital", "A selbstfinanziert", "A mit Investor", "B selbstfinanziert", "B mit Investor"]] +
            [[lab, meil_txt(MA_S, k), meil_txt(MA_I, k), meil_txt(MB_S, k), meil_txt(MB_I, k)] for k, lab in enumerate(("400.000 $", "1 Mio. $", "2 Mio. $", "4 Mio. $", "10 Mio. $"))],
            [44 * mm, 31 * mm, 31 * mm, 32 * mm, 32 * mm])]
s += [P("In Klammern: Anteil der Verläufe, die den Meilenstein innerhalb von 48 Monaten erreichen. In Szenario A wachsen die vier FTMO-Konten um je 25.000 $ alle 4 Monate – "
        "2 Mio. $ werden so erst nach über 4 Jahren erreicht. 10 Mio. $ sind mit den angenommenen Anbietern nicht erreichbar.", st_small)]
s += [Image(SP + "r770_skal.png", width=170 * mm, height=112 * mm)]
s += [P("Was dabei herauskommt (Median; in Klammern die schwächsten 5 % der Verläufe)", st_h2)]
s += [table([["", "A selbstfinanziert", "A mit Investor", "B selbstfinanziert", "B mit Investor"],
             ["Kasse nach 12 Monaten", usd(MA_S["ks12"]), usd(MA_I["ks12"]), usd(MB_S["ks12"]), usd(MB_I["ks12"])],
             ["Kasse nach 24 Monaten", usd(MA_S["ks24"]), usd(MA_I["ks24"]), mio(MB_S["ks24"]), mio(MB_I["ks24"])],
             ["Kasse nach 36 Monaten", mio(MA_S["ks36"]), mio(MA_I["ks36"]), mio(MB_S["ks36"]), mio(MB_I["ks36"])],
             ["Kasse nach 48 Monaten", f"{mio(MA_S['ks48'])} ({mio(MA_S['ks48_5'])})", f"{mio(MA_I['ks48'])} ({mio(MA_I['ks48_5'])})",
              f"{mio(MB_S['ks48'])} ({mio(MB_S['ks48_5'])})", f"{mio(MB_I['ks48'])} ({mio(MB_I['ks48_5'])})"],
             ["Ertrag je Monat nach 4 Jahren (letzte 6 Monate)", f"{usd(MA_S['l6m'])} ({usd(MA_S['l6_5'])})", f"{usd(MA_I['l6m'])} ({usd(MA_I['l6_5'])})",
              f"{usd(MB_S['l6m'])} ({usd(MB_S['l6_5'])})", f"{usd(MB_I['l6m'])} ({usd(MB_I['l6_5'])})"],
             ["Handelskapital nach 48 Monaten", mio(MA_S["fu48"]), mio(MA_I["fu48"]), mio(MB_S["fu48"]), mio(MB_I["fu48"])],
             ["Benötigtes Startgeld (95 %)", f"{usd(MA_S['invm'])} ({usd(MA_S['inv95'])})", f"{usd(MA_I['invm'])} ({usd(MA_I['inv95'])})",
              f"{usd(MB_S['invm'])} ({usd(MB_S['inv95'])})", f"{usd(MB_I['invm'])} ({usd(MB_I['inv95'])})"],
             ["Kontoverluste in 48 Monaten (neue Prüfung)", f"{MA_S['gpm']:.0f}", f"{MA_I['gpm']:.0f}", f"{MB_S['gpm']:.0f}", f"{MB_I['gpm']:.0f}"]],
            [50 * mm, 30 * mm, 30 * mm, 30 * mm, 30 * mm])]
s += [P("Tatsächlicher Ablauf (selbstfinanziert, streng)", st_h2)]
s += [table([["", "A ab Jan. 2021", "A ab Jan. 2024", "B ab Jan. 2021", "B ab Jan. 2024"],
             ["Kasse bis November 2026", mio(IA21["kasse"]), usd(IA24["kasse"]), mio(IB21["kasse"]), mio(IB24["kasse"])],
             ["Ertrag je Monat in den letzten 12 Monaten", usd(IA21["l12"]), usd(IA24["l12"]), usd(IB21["l12"]), usd(IB24["l12"])],
             ["Handelskapital am Ende / Konten", f"{mio(IA21['fu'])} / {IA21['ko']}", f"{mio(IA24['fu'])} / {IA24['ko']}", f"{mio(IB21['fu'])} / {IB21['ko']}", f"{mio(IB24['fu'])} / {IB24['ko']}"]],
            [50 * mm, 30 * mm, 30 * mm, 30 * mm, 30 * mm])]
s += [Spacer(1, 4), box(P("<b>Wichtig zur Skalierung:</b> Alle Konten handeln dieselben Signale – ein schwaches Halbjahr trifft alle Konten zugleich. Szenario B setzt rund zehn "
                          "weitere Anbieter voraus, deren Regeln heute noch nicht geprüft sind (Platzhalter mit FTMO-ähnlichen Regeln); manche Anbieter verbieten gleiche Trades bei "
                          "mehreren Firmen. Szenario A beruht nur auf bestätigten FTMO-Regeln.", st_body), WARNBG, WARN)]
s += [P("5. Mittelverwendung und Risiken", st_h1)]
s += bullets([f"Startgeld selbstfinanziert: eine Prüfungsgebühr (590 $); in ungünstigen Verläufen bis {usd(MB_S['inv95'])} (Szenario B).",
              f"Mit Investor (sofortiger Ausbau bei jeder Auszahlung): im Median {usd(MB_I['invm'])}, in ungünstigen Verläufen bis {usd(MB_I['inv95'])} (Szenario B); "
              f"4 Mio. $ dann nach {meil_txt(MB_I, 3)} statt {meil_txt(MB_S, 3)}.",
              "Laufend: Gebühren für neue Prüfungen nach Kontoverlust (aus der Kasse), virtuelle Server für MetaTrader 5 (ca. 10–40 $ je Monat und Server).",
              "<b>Rückrechnung ist keine Garantie</b> – Märkte ändern sich, ein System kann seinen Vorteil verlieren; 2025–2026 lagen weit über dem Durchschnitt.",
              "<b>Anbieterrisiko:</b> Regeln, Preise und Auszahlungen können sich ändern; gehandelt wird auf simulierten Konten, ausgezahlt werden Belohnungen.",
              "<b>Keine Konten Dritter:</b> Jedes Konto muss vom Inhaber selbst gehandelt werden; die Kapitalgrenze gilt je Trader und je Strategie. Mehr Kapital nur über die FTMO-Skalierung bzw. das Premium-Programm oder andere Anbieter im eigenen Namen.",
              "<b>Technik:</b> Ausfall von Server, Internet oder Plattform kann zu verpassten oder fehlerhaften Trades führen. <b>Kosten</b> bei den Anbietern können abweichen.",
              "Dieses Dokument ist keine Anlageberatung und kein Angebot im rechtlichen Sinn. Beteiligung, Auszahlungsrhythmus, Steuern und rechtliche Gestaltung sind gesondert zu vereinbaren."])
doc.build(s); print("PDF:", OUT)
