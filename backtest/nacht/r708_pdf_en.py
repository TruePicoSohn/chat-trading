# r708_pdf_en: investor PDF (English) "Profitability Analysis" from r708 (result pickle) + r708b (Lucid half size).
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

S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
OUT = "berichte/Profitability_Analysis_Prop_Scaling_EN.pdf"
R = pickle.load(open(S + "r708_ergebnis.pkl", "rb")); LH = pickle.load(open(S + "r708_lucid_halb.pkl", "rb"))
mc, ist, ber, kurven = R["mc"], R["ist"], R["ber"], R["kurven"]
FT, LU = "FTMO 100K 2-Step", "LucidFlex 150K"

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")

NAVY = colors.HexColor("#14233c"); INK = colors.HexColor("#191919"); GREY = colors.HexColor("#666666"); RULE = colors.HexColor("#d9dde3")
PANEL = colors.HexColor("#f3f5f8"); ACCENT = colors.HexColor("#257de0"); WARN = colors.HexColor("#b4541a"); WARNBG = colors.HexColor("#fdf3ec")
SER = {"C": "#257de0", "B": "#f47230", "A": "#00b894"}           # reference palette slots 1-3 (validated all-pairs)
BLONG = {"A": "MT5 strategy tester 01/2025–11/2026", "B": "Own tick data 11/2024–11/2026", "C": "Long-run 01/2021–11/2026"}
BSHORT = {"A": "MT5 tester", "B": "Tick data", "C": "Long-run"}
NAME_EN = {"MNQ Fassung 6 V2, 0,7 Lot": "MNQ Core Bot V2, 0.7 lot", "MNQ Fassung 6 (Stop F5), 0,3 Lot": "MNQ Core Bot (F5 stop), 0.3 lot",
           "Gold ALT+NEU, 0,6+0,6 Lot": "Gold Overnight, 0.6+0.6 lot", "Gold ALT+NEU 2026, 0,6+0,6 Lot": "Gold Overnight 2026, 0.6+0.6 lot",
           "Gold ab April 2026, 0,2+0,2 Lot": "Gold since Apr 2026, 0.2+0.2 lot"}


def usd(x, nk=0):
    return ("−" if x < 0 else "") + "$" + f"{abs(x):,.{nk}f}"


def pct(x): return f"{x:.0f}%"


def q(x, p): return float(np.quantile(x, p))


st_body = ParagraphStyle("b", fontName="DV", fontSize=9.4, leading=13.6, textColor=INK, spaceAfter=5)
st_small = ParagraphStyle("s", parent=st_body, fontSize=8, leading=11, textColor=GREY)
st_h1 = ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, textColor=NAVY, spaceBefore=6, spaceAfter=8)
st_h2 = ParagraphStyle("h2", fontName="DVB", fontSize=11, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=4)
st_bul = ParagraphStyle("bul", parent=st_body, leftIndent=11, bulletIndent=2, spaceAfter=3)
st_cell = ParagraphStyle("c", fontName="DV", fontSize=7.9, leading=10, textColor=INK)
st_cellb = ParagraphStyle("cb", parent=st_cell, fontName="DVB")
st_kpi_v = ParagraphStyle("kv", fontName="DVB", fontSize=17, leading=20, textColor=NAVY)
st_kpi_l = ParagraphStyle("kl", fontName="DV", fontSize=7.8, leading=10, textColor=GREY)


def P(t, s=st_body): return Paragraph(t, s)


def bullets(items): return [Paragraph(t, st_bul, bulletText="•") for t in items]


def table(rows, widths, head=True):
    data = [[P(str(c), st_cellb if (head and i == 0) else st_cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if head else 0)
    sty = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, 0), 0.8, NAVY), ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
           ("TOPPADDING", (0, 0), (-1, -1), 3.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2), ("LEFTPADDING", (0, 0), (-1, -1), 3.5), ("RIGHTPADDING", (0, 0), (-1, -1), 3.5)]
    if head: sty.append(("BACKGROUND", (0, 0), (-1, 0), PANEL))
    t.setStyle(TableStyle(sty)); return t


def box(content, bg=PANEL, edge=ACCENT, width=170 * mm):
    t = Table([[content]], colWidths=[width]); t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                                                                     ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                                                                     ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return t


def kpis(values):
    cells = []
    for v, l in values:
        inner = Table([[P(v, st_kpi_v)], [P(l, st_kpi_l)]], colWidths=[39 * mm])
        inner.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1)]))
        cells.append(inner)
    t = Table([cells], colWidths=[42.5 * mm] * len(values))
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PANEL), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBEFORE", (1, 0), (-1, -1), 1.2, colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    return t


# ---------------------------------------------------------------- figures from the simulation
def runs(b, K, plan, n): return mc[(b, K, plan, n)]


def net(b, K, plan, n): return np.array([r["netto"] for r in runs(b, K, plan, n)])


single = {}
for b in "ABC":
    for K in (FT, LU):
        x24 = net(b, K, "eins", 504); x12 = net(b, K, "eins", 252); g = np.array([r["geplatzt"] for r in runs(b, K, "eins", 504)])
        single[(b, K)] = dict(m=np.median(x24) / 24, p5=q(x24, .05) / 24, p95=q(x24, .95) / 24, l24=100 * np.mean(x24 < 0), l12=100 * np.mean(x12 < 0), fail=np.median(g))
scale = {}
for b in "ABC":
    for plan in ("selbst", "woertlich"):
        Rr = runs(b, FT, plan, 504); x = np.array([r["netto"] for r in Rr]); e = np.array([r["eigenkapital"] for r in Rr])
        tv = np.array([r["tag_voll"] for r in Rr if r["tag_voll"] is not None])
        scale[(b, plan)] = dict(m=np.median(x), p5=q(x, .05), p95=q(x, .95), loss=100 * np.mean(x < 0), cap=np.median(e), cap95=q(e, .95),
                                full=100 * len(tv) / len(Rr), month_full=np.median(tv) / 21 if len(tv) else np.nan, cash=np.array([r["kasse"] for r in Rr]))
kz = {}
for b, (d, u) in kurven.items():
    s = pd.Series(u, index=pd.to_datetime(d)); mo = s.groupby(s.index.to_period("M")).sum(); eq = s.cumsum()
    kz[b] = dict(start=s.index[0], end=s.index[-1], total=s.sum(), month=mo.mean(), pos=100 * (mo > 0).mean(), dd=(eq.cummax() - eq).max(), eq=eq)

# ---------------------------------------------------------------- charts
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": "#b9bfc8", "axes.labelcolor": "#191919", "xtick.color": "#666666",
                     "ytick.color": "#666666", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e9ee", "grid.linewidth": 0.6})
fmt = FuncFormatter(lambda v, p: (f"${v / 1e6:.1f}M" if abs(v) >= 1e6 else f"${v / 1e3:.0f}k") if v else "$0")

fig, ax = plt.subplots(figsize=(7.0, 2.9), dpi=200)
offs = {"C": 0, "B": 6, "A": -6}
for b in ("C", "B", "A"):
    e = kz[b]["eq"]; ax.plot(e.index, e.values, color=SER[b], lw=1.6, label=BLONG[b])
    ax.annotate(usd(e.values[-1]), (e.index[-1], e.values[-1]), xytext=(5, offs[b]), textcoords="offset points", fontsize=7.3, color="#191919", va="center")
ax.yaxis.set_major_formatter(fmt); ax.set_ylabel("Cumulative profit"); ax.legend(frameon=False, loc="upper left", fontsize=7.5)
ax.set_xlim(right=kz["C"]["end"] + pd.Timedelta(days=190)); fig.tight_layout(); fig.savefig(S + "r708en_curves.png"); plt.close(fig)

fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.8), dpi=200)
for ax, b in zip(axs, ("C", "B")):
    ks = scale[(b, "selbst")]["cash"]; m_ = np.arange(ks.shape[1])
    ax.fill_between(m_, np.quantile(ks, .1, axis=0), np.quantile(ks, .9, axis=0), color=SER[b], alpha=0.16, lw=0, label="middle 80% of paths")
    ax.plot(m_, np.median(ks, axis=0), color=SER[b], lw=1.8, label="median")
    ax.set_title(BLONG[b], fontsize=9, color="#191919", loc="left"); ax.yaxis.set_major_formatter(fmt); ax.set_xlabel("Month")
    ax.legend(frameon=False, fontsize=7, loc="upper left")
axs[0].set_ylabel("Cumulative cash"); fig.tight_layout(); fig.savefig(S + "r708en_scaling.png"); plt.close(fig)

stages = [1, 5, 10, 20, 40]
fig, ax = plt.subplots(figsize=(7.0, 2.6), dpi=200); w = 0.38; xs = np.arange(len(stages))
for i, b in enumerate(("C", "B")):
    v = [n * single[(b, FT)]["m"] for n in stages]
    ax.bar(xs + (i - 0.5) * w, v, w * 0.94, color=SER[b], label=BLONG[b], zorder=3)
    for x_, y_ in zip(xs + (i - 0.5) * w, v): ax.annotate(f"${y_ / 1e3:.0f}k", (x_, y_), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7, color="#191919")
ax.set_xticks(xs); ax.set_xticklabels([f"{n} account" if n == 1 else f"{n} accounts" for n in stages]); ax.yaxis.set_major_formatter(fmt)
ax.set_ylabel("Per month (median)"); ax.legend(frameon=False, fontsize=7.5, loc="upper left"); fig.tight_layout(); fig.savefig(S + "r708en_stages.png"); plt.close(fig)


# ---------------------------------------------------------------- document
def frame_deco(c, doc):
    c.saveState(); c.setFont("DV", 7.5); c.setFillColor(GREY)
    c.drawString(20 * mm, 10 * mm, "Profitability analysis · automated prop trading, Nasdaq-100 & gold · as of 28 Nov 2026 · confidential")
    c.drawRightString(190 * mm, 10 * mm, f"Page {doc.page}")
    c.setStrokeColor(RULE); c.setLineWidth(0.5); c.line(20 * mm, 14 * mm, 190 * mm, 14 * mm); c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Profitability Analysis – Automated Prop Trading (Nasdaq-100 & Gold)", author="Core Bot project")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(20 * mm, 18 * mm, 170 * mm, 259 * mm, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)],
                                   onPage=frame_deco)])
E = []
eC, eB = single[("C", FT)], single[("B", FT)]; sC, sB = scale[("C", "selbst")], scale[("B", "selbst")]

# Page 1 - title + executive summary
E += [P("PROFITABILITY ANALYSIS", ParagraphStyle("o", fontName="DVB", fontSize=8.5, textColor=ACCENT, leading=11, spaceAfter=2)),
      P("Automated Prop Trading<br/>Nasdaq-100 & Gold: from 1 to 40 Accounts", ParagraphStyle("t", fontName="DVB", fontSize=21, leading=26, textColor=NAVY, spaceAfter=6)),
      P("Two fully automated trading strategies run on prop-firm accounts. Simulated day by day on real market data, with costs and the firms' rules. "
        "As of 28 November 2026.", st_small), Spacer(1, 8)]
E += [kpis([(usd(eC["m"]), "per 100K account per month, median, long-run 2021–2026"),
            (usd(eB["m"]), "per 100K account per month, median, last 2 years (tick data)"),
            ("≈ $590", "capital at risk per account (evaluation fee, refunded by FTMO with the 1st payout)"),
            (pct(eC["l12"]), "chance that one account is net negative after 12 months (long-run)")]), Spacer(1, 10)]
E += [P("Executive summary", st_h1)]
E += bullets([
    "<b>What:</b> Two bots trade automatically. The <b>MNQ Core Bot V2</b> trades Nasdaq-100 micro futures (or CFDs) around the US market open. "
    "The <b>Gold Overnight Bot</b> trades the continuation of strong overnight moves in gold. No overnight positions, fixed size, hard stops.",
    "<b>How the money is made:</b> A prop firm provides a (simulated) $100,000 trading account. The only capital at risk is the evaluation fee of about $590. "
    "After passing the evaluation, 80% of profits are paid out every 14 days.",
    f"<b>One account</b> earned a median of <b>{usd(eC['m'])} per month</b> in the long-run simulation (2021–2026). In the last two, very strong years it was "
    f"<b>{usd(eB['m'])}</b>. In a weak year (worst 5% of paths) it was only about {usd(eC['p5'])} per month.",
    f"<b>Scaling 1 → 5 → 10 → 20 → 40:</b> Funding new accounts from profits only, the median result after 24 months is <b>{usd(sC['m'])}</b> on long-run data "
    f"and <b>{usd(sB['m'])}</b> on the last two years. The median out-of-pocket capital stays at {usd(sC['cap'])}.",
    "<b>Main limitation:</b> All accounts trade the same signals, so a bad month hits every account at once. Firms also cap the number of accounts "
    "(FTMO: $400,000 in total = four 100K accounts). Forty accounts are only reachable across many firms (page 6).",
])
E += [Spacer(1, 6), box(P("<b>Disclaimer.</b> All figures are simulations on historical data (backtests) and do not guarantee future results. Payouts depend on the "
                          "rules and solvency of the prop firms, which can change at any time. Taxes are not included. This document is not investment advice.", st_small),
                        bg=WARNBG, edge=WARN), PageBreak()]

# Page 2 - strategies + method
E += [P("The two strategies", st_h1)]
E += [table([["", "MNQ Core Bot V2", "Gold Overnight Bot (ALT+NEU)"],
             ["Market", "Micro Nasdaq-100 future (MNQ) or NAS100 CFD", "Micro gold future (MGC) or XAUUSD CFD"],
             ["Idea", "A: a strong opening move 09:30–09:44 New York time tends to continue. B: breakout above the prior day's high / below its low, 09:30–12:00.",
              "A strong overnight gold move (20:00–08:19 New York time, relative to the daily range) tends to continue during the day."],
             ["Exit", "stop 0.25–0.3 of the daily range (max. 150 points), target 2R, flat by 15:55", "stop 0.5 of the daily range, flat by 16:25"],
             ["Protection", "one position at a time, daily stop after 100 points loss per contract", "at most one trade per day"],
             ["Size per 100K account", "7 MNQ (= NAS100 0.7 lot)", "2 + 2 MGC (= XAUUSD 0.2 + 0.2 lot)"],
             ["Frequency", "about 15 trades per month", "about 4 trades per month"]], [30 * mm, 70 * mm, 70 * mm]), Spacer(1, 8)]
E += [P("How we tested", st_h1)]
E += bullets([
    "<b>Real data from three independent sources:</b> (1) every single MNQ transaction (tick data, Databento) over two years, (2) MNQ one-minute prices since 2021 and "
    "gold one-minute prices since 2009 (time zones verified), (3) a broker's MT5 strategy tester with real ticks as a cross-check.",
    "<b>Rules fixed in advance:</b> Before every test, the rules and the success criteria were written down and version-controlled (Git). Only then did we run the test, "
    "so nothing could be tuned after the fact.",
    "<b>Development and testing kept apart:</b> Rules were developed on one period and tested once on a different period that had not been looked at.",
    "<b>Tested against chance:</b> Every rule had to beat the same entries with a random direction. Neighbouring settings had to work similarly well, "
    "not only the single best one.",
    "<b>Realistic costs:</b> Commissions plus one tick of slippage on market and stop orders. A profit target only counts when price trades through it.",
    "<b>Three implementations, same trades:</b> The Python research engine, the MT5 bot and the ATAS bot were run on the same data and produced identical trades "
    "(e.g. 1,057 of 1,057 MNQ trades). The MT5 test of the MNQ bot shows $5,636 per month; our tick data show $5,623 per month (7 MNQ).",
    "<b>Prop-firm rules replayed day by day:</b> evaluation targets, minimum days, daily and overall loss limits, payout cycle and profit split. We count conservatively: "
    "a trade breaches an account if its full stop <i>could</i> break a limit.",
    "<b>Monte Carlo:</b> 600 to 2,000 random sequences of 20-day blocks of real trading days show the range of good, typical and bad outcomes.",
])
E += [Spacer(1, 4), box(P("<b>Most ideas failed.</b> Across more than 700 documented test rounds we tested, among others, order-flow patterns, ICT concepts, VWAP bands, "
                          "volume profiles and dozens of indicators. A typical picture for optimised order-flow rules: the top 1% of variants in year 1 had a profit factor "
                          "of about 3.7–4.6, often from only 5–10 trades. In the following year their median was 0.3–1.3, and the year-1 ranking predicted almost nothing "
                          "about year 2 (rank correlation 0.05–0.10). Only the two strategies in this document passed the tests.", st_small)), PageBreak()]

# Page 3 - data
E += [P("Data and results before prop-firm rules", st_h1)]
E += [P("The MT5 reports come from the strategy tester (broker Vantage, 100% real ticks, starting balance 150,000). Profits are converted to US dollars: "
        "NAS100 0.1 lot = 1 MNQ = $2 per point; XAUUSD 0.1 lot = 1 MGC = $10 per $1.00 of gold price. A further $1.24 commission per contract and round trip is deducted.")]
rows = [["MT5 report", "Period", "Trades", "Net", "Per month", "PF", "Win rate", "Max drawdown"]]
for nm, v in ber.items():
    a, b_ = v["Zeitraum"].split(" bis ")
    rows.append([NAME_EN[nm], f"{a}–{b_}", f"{v['Trades']:,}", usd(v["Netto"]), usd(v["Monat"]), f"{v['PF']:.2f}", f"{v['Treffer']}%", usd(v["MaxRueckgang"])])
E += [table(rows, [42 * mm, 28 * mm, 15 * mm, 20 * mm, 17 * mm, 11 * mm, 14 * mm, 23 * mm]), Spacer(1, 8)]
E += [P("For the analysis both bots are combined at the size of one 100K account (7 MNQ + 2+2 MGC; the gold report traded 0.6+0.6 lot and was scaled to 0.2+0.2). "
        "Three data bases:")]
rows = [["Data basis", "Period", "Profit", "Avg. per month", "Positive months", "Max drawdown"],
        ["A: MT5 strategy tester", "", "", "", "", ""], ["B: own MNQ tick data + gold", "", "", "", "", ""], ["C: long-run (MNQ 1-min + gold)", "", "", "", "", ""]]
for i, b in enumerate("ABC"):
    k = kz[b]; rows[i + 1][1:] = [f"{k['start']:%m/%Y}–{k['end']:%m/%Y}", usd(k["total"]), usd(k["month"]), pct(k["pos"]), usd(k["dd"])]
E += [table(rows, [52 * mm, 30 * mm, 22 * mm, 22 * mm, 22 * mm, 22 * mm]), Spacer(1, 6)]
E += [Image(S + "r708en_curves.png", width=170 * mm, height=170 * mm * 2.9 / 7.0)]
E += [P("The last two years (A, B) were about twice as good as the long-run average (C). 2024 was a weak year for the MNQ bot, and much of the gold bot's profit "
        "came from the 2025–2026 gold rally. For planning, the long-run basis C is the relevant one.", st_small), PageBreak()]

# Page 4 - one account
E += [P("One account", st_h1)]
E += [P("The base case is an FTMO 100K 2-Step account: its fixed 10% loss limit suits the bots best. For comparison, LucidFlex 150K (futures, with a loss limit "
        "that trails the account's high-water mark).")]
E += [table([["Rule", "FTMO 100K 2-Step", "LucidFlex 150K"],
             ["Evaluation", "Phase 1: +$10,000, phase 2: +$5,000, at least 4 trading days each", "+$9,000; no single day above 40% of the profit"],
             ["Loss limits", "daily: $5,000; overall: $10,000 below start (fixed)", "$4,500 below the high-water mark (trailing), fixed from +$4,600"],
             ["Payout", "every 14 days, 80% of profit; $10,000 kept as a buffer in the account", "after 5 days ≥ $250: 50% of profit, max. $3,000, 90% split"],
             ["Fee", "about $590, refunded with the first payout", "about $345"]], [26 * mm, 76 * mm, 68 * mm]), Spacer(1, 8)]
rows = [["Data basis", "Account", "Per month (median)", "Weak (5%)", "Strong (95%)", "Loss after 12 mo.", "Loss after 24 mo.", "Breaches in 24 mo."]]
for b in ("C", "B", "A"):
    for K, kn in ((FT, "FTMO 100K"), (LU, "Lucid 150K")):
        e = single[(b, K)]; rows.append([BSHORT[b], kn, usd(e["m"]), usd(e["p5"]), usd(e["p95"]), pct(e["l12"]), pct(e["l24"]), f"{e['fail']:.0f}"])
    lh = LH[b]; rows.append([BSHORT[b], "Lucid 150K, half size", usd(np.median(lh) / 24), usd(q(lh, .05) / 24), usd(q(lh, .95) / 24), "–", pct(100 * np.mean(lh < 0)), "–"])
E += [table(rows, [25 * mm, 28 * mm, 22 * mm, 19 * mm, 20 * mm, 18 * mm, 18 * mm, 20 * mm]), Spacer(1, 4)]
E += [P("Long-run = 01/2021–11/2026, tick data = 11/2024–11/2026, MT5 tester = 01/2025–11/2026. Monte Carlo over 24 months. Per-month figures include evaluation time, fees and re-purchases after breaches. “Loss” = share of paths with a net loss.", st_small)]
iC, iA = ist[("C", FT, "eins")], ist[("A", FT, "eins")]
E += bullets([
    f"<b>FTMO fits much better.</b> Replaying 2021–2026 in actual order, a single FTMO account made {usd(iC['netto'])} "
    f"({iC['auszahlungen']} payouts, {iC['geplatzt']} breaches). On the MT5 reports for 2025–2026 it made {usd(iA['netto'])}.",
    "<b>Lucid 150K is too tight for this size.</b> The $4,500 trailing limit equals only two to three losing trades. Even at half size the long-run result stays weak. "
    "Accounts with trailing loss limits are therefore not the first choice for these bots.",
])
E += [PageBreak()]

# Page 5 - scaling
E += [P("Scaling: 1 → 5 → 10 → 20 → 40 accounts", st_h1)]
E += [P("Start with one account and move to the next stage after each payout. New accounts must pass the evaluation first. Breached accounts are replaced "
        "immediately. Two variants:")]
E += bullets(["<b>Self-funded (recommended):</b> the next stage is bought only when profits so far cover the new fees.",
              "<b>Immediate:</b> the next stage is bought right after each payout, partly paid out of pocket."])
rows = [["Data basis", "Variant", "Result after 24 mo. (median)", "Weak (5%)", "Strong (95%)", "Loss", "40 accounts reached", "Own capital (median / 95%)"]]
for b in ("C", "B", "A"):
    for plan, pn in (("selbst", "self-funded"), ("woertlich", "immediate")):
        s = scale[(b, plan)]
        rows.append([BSHORT[b], pn, usd(s["m"]), usd(s["p5"]), usd(s["p95"]), pct(s["loss"]), f"{pct(s['full'])} of paths, month {s['month_full']:.0f}",
                     f"{usd(s['cap'])} / {usd(s['cap95'])}"])
E += [table(rows, [23 * mm, 20 * mm, 23 * mm, 19 * mm, 20 * mm, 11 * mm, 27 * mm, 27 * mm]), Spacer(1, 6)]
E += [Image(S + "r708en_scaling.png", width=170 * mm, height=170 * mm * 2.8 / 7.0)]
E += [P("Cash = all payouts and fee refunds minus all fees (self-funded variant). Band = middle 80% of the Monte Carlo paths.", st_small)]
E += bullets([f"On long-run data the self-funded variant reaches 40 accounts in {pct(sC['full'])} of paths, after a median of {sC['month_full']:.0f} months. "
              f"On the last two years it is faster (month {sB['month_full']:.0f}).",
              "The range is very wide: starting in a weak phase slows everything down, because each expansion waits for a payout.",
              "The immediate variant has a higher median but needs own capital for the fees and ends in a loss more often."])
E += [PageBreak()]

# Page 6 - income per stage + feasibility
E += [P("Monthly income per stage", st_h1)]
E += [P("Because every account takes the same trades, income grows almost exactly with the number of accounts, and so does risk. Steady-state values per month "
        "(24-month median per account × number of accounts):")]
E += [Image(S + "r708en_stages.png", width=170 * mm, height=170 * mm * 2.6 / 7.0)]
rows = [["Stage", "Trading capital (simulated)", "Fees at start", "Long-run: median", "Long-run: weak year", "Last 2 years: median"]]
for n in stages:
    rows.append([f"{n} account" if n == 1 else f"{n} accounts", usd(n * 100000), usd(n * 590), usd(n * eC["m"]), usd(n * eC["p5"]), usd(n * eB["m"])])
E += [table(rows, [22 * mm, 32 * mm, 26 * mm, 28 * mm, 31 * mm, 31 * mm]), Spacer(1, 8)]
E += [P("Feasibility: how many accounts are possible?", st_h2)]
E += [table([["Firm", "Bots allowed?", "Limit per person", "Type of loss limit"],
             ["FTMO (MT5)", "yes (own EAs)", "$400,000 in total → four 100K accounts", "fixed (10%), daily limit 5%"],
             ["Lucid (futures)", "yes", "5 funded accounts (10 incl. evaluations) per household", "trailing"],
             ["Tradeify (futures)", "yes (proof of ownership)", "5 funded accounts per person / household", "trailing"],
             ["Bulenox (futures)", "own bots only", "3–11 (sources disagree)", "trailing / end of day"],
             ["Apex, FuturesElite", "no", "–", "–"]], [32 * mm, 34 * mm, 58 * mm, 46 * mm]), Spacer(1, 4)]
E += [box(P("<b>Honest assessment:</b> With FTMO-style accounts (fixed loss limit) one firm allows at most four accounts. Ten, twenty or forty accounts need several "
            "firms with similar rules that allow bots. Accounts with trailing limits earn much less with these bots (page 4). Stages 1, 5 and 10 are realistic to plan; "
            "stages 20 and 40 are a calculation, not a ready-made plan.", st_small), bg=WARNBG, edge=WARN), PageBreak()]

# Page 7 - risks + assumptions
E += [P("Risks", st_h1)]
E += bullets([
    "<b>All accounts move together:</b> More accounts do not spread the risk. A bad month hits every account at the same time, and breaches come in clusters.",
    "<b>Past ≠ future:</b> The last two years were exceptionally good. Markets change, and a strategy can lose its edge. This is why the long-run basis C is the "
    "planning case, and why the bots are re-checked against new data on an ongoing basis.",
    "<b>Prop-firm risk:</b> Firms can change rules, prices and payout terms, refuse payouts or close down. The accounts are simulated; payouts are a service "
    "of the firm, not returns on own capital.",
    "<b>Execution:</b> Live slippage, spreads, data outages or platform errors can differ from the tests. A prop firm's CFD prices differ slightly from the futures.",
    "<b>Gold:</b> The gold bot earned mostly during the 2025–2026 rally. Over 17 years its edge per unit of risk is small.",
    "<b>Not included:</b> taxes, platform and data costs (about $100–200 per month), time for monitoring.",
])
E += [P("Assumptions", st_h1)]
E += [table([["Item", "Assumption"],
             ["Size per account", "7 MNQ (NAS100 0.7 lot) + gold 2 + 2 MGC (XAUUSD 0.2 + 0.2 lot), fixed"],
             ["Costs", "MT5: spread in the test + $1.24 per contract and round trip; futures data: 0.62 points + 1 tick slippage (MNQ), gold net of costs"],
             ["Account rules", "FTMO 100K 2-Step as on page 4; $10,000 buffer kept; fee $590, refunded with the first payout"],
             ["Conservative check", "a trade breaches the account if its full stop could break the daily or overall limit"],
             ["Scaling", "stages 1/5/10/20/40; next stage after a payout (self-funded: only if profits cover the fees); breaches replaced immediately"],
             ["Monte Carlo", "20-day blocks of real trading days; 2,000 paths (1 account, 12 mo.), 1,000 (1 account, 24 mo.), 600 (scaling, 24 mo.)"],
             ["Firm rules", "as of November 2026 per help pages and third-party sources; verify with the provider before buying"]], [32 * mm, 138 * mm]), Spacer(1, 8)]
E += [P("Sources for firm rules: ftmo.com/faq/how-many-accounts-can-i-have · support.lucidtrading.com/en/articles/11404617 · tradeify.co/tradeify-funded-trader-agreement · "
        "propvator.com/blog/bulenox-maximum-allocation. Calculations: repository “chat-trading”, rounds r703–r708.", st_small)]

doc.build(E)
print("PDF:", OUT)
