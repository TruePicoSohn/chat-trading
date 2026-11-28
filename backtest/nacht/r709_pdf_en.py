# r709_pdf_en: investor PDF (English) for the static-CFD plan: 1x FTMO 100K -> FTMO 400K -> The5ers / Hola Prime / further firm -> $2M funded.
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
OUT = "berichte/Investor_Plan_Static_CFD_2M_EN.pdf"
R9 = pickle.load(open(S + "r709_ergebnis.pkl", "rb")); R8 = pickle.load(open(S + "r708_ergebnis.pkl", "rb"))
mc, ein, ist, ANB, STUFEN = R9["mc"], R9["ein"], R9["ist"], R9["anbieter"], R9["stufen"]
ber, kurven = R8["ber"], R8["kurven"]

pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DV", boldItalic="DVB")
NAVY = colors.HexColor("#14233c"); INK = colors.HexColor("#191919"); GREY = colors.HexColor("#666666"); RULE = colors.HexColor("#d9dde3")
PANEL = colors.HexColor("#f3f5f8"); ACCENT = colors.HexColor("#257de0"); WARN = colors.HexColor("#b4541a"); WARNBG = colors.HexColor("#fdf3ec")
SER = {"C": "#257de0", "B": "#f47230", "A": "#00b894"}
BLONG = {"A": "MT5 strategy tester 01/2025–11/2026", "B": "Own tick data 11/2024–11/2026", "C": "Long-run 01/2021–11/2026"}
BSHORT = {"A": "MT5 tester", "B": "Tick data", "C": "Long-run"}
FIRMS = ["FTMO", "The5ers", "Hola Prime", "Weiterer Anbieter"]
FNAME = {"FTMO": "FTMO 2-Step", "The5ers": "The5ers High Stakes", "Hola Prime": "Hola Prime 2-Step Prime", "Weiterer Anbieter": "Further firm (to be selected)"}
NAME_EN = {"MNQ Fassung 6 V2, 0,7 Lot": "MNQ Core Bot V2, 0.7 lot", "MNQ Fassung 6 (Stop F5), 0,3 Lot": "MNQ Core Bot (F5 stop), 0.3 lot",
           "Gold ALT+NEU, 0,6+0,6 Lot": "Gold Overnight, 0.6+0.6 lot", "Gold ALT+NEU 2026, 0,6+0,6 Lot": "Gold Overnight 2026, 0.6+0.6 lot",
           "Gold ab April 2026, 0,2+0,2 Lot": "Gold since Apr 2026, 0.2+0.2 lot"}


def usd(x, nk=0): return ("−" if x < 0 else "") + "$" + f"{abs(x):,.{nk}f}"
def mio(x): return ("−" if x < 0 else "") + (f"${abs(x) / 1e6:.2f}M" if abs(x) >= 1e6 else f"${abs(x) / 1e3:,.0f}k")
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


def table(rows, widths, head=True, bold_last=False):
    data = [[P(str(c), st_cellb if (head and i == 0) or (bold_last and i == len(rows) - 1) else st_cell) for c in r] for i, r in enumerate(rows)]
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


# ---------------------------------------------------------------- figures
one = {(b, f): dict(m=np.median(x) / 24, p5=q(x, .05) / 24, p95=q(x, .95) / 24, loss=100 * np.mean(x < 0)) for (b, f), x in ein.items()}
sc = {}
for (b, plan), Rr in mc.items():
    x = np.array([r["netto"] for r in Rr]); inv = np.array([r["investor"] for r in Rr]); ks = np.array([r["kasse"] for r in Rr]); fu = np.array([r["funded"] for r in Rr])
    t4 = np.array([r["tag400"] for r in Rr if r["tag400"] is not None]); t2 = np.array([r["tag2m"] for r in Rr if r["tag2m"] is not None])
    mon = np.array([r["mon"] for r in Rr]); last6 = mon[:, -6:].mean(axis=1)
    sc[(b, plan)] = dict(c12=np.median(ks[:, 11]), c24=np.median(ks[:, 23]), c36=np.median(x), c36_5=q(x, .05), c36_95=q(x, .95), loss=100 * np.mean(x < 0),
                         inv=np.median(inv), inv95=q(inv, .95), r4=100 * len(t4) / len(Rr), m4=np.median(t4) / 21 if len(t4) else np.nan,
                         r2=100 * len(t2) / len(Rr), m2=np.median(t2) / 21 if len(t2) else np.nan, ks=ks, fu=fu, last6=np.median(last6), last6_5=q(last6, .05))
fleet_stage = [STUFEN[i] for i in range(len(STUFEN))]
def stage_income(b, stage, key="m"): return sum(n * one[(b, f)][key] for f, n in stage)
kz = {}
for b, (d, u) in kurven.items():
    s = pd.Series(u, index=pd.to_datetime(d)); mo = s.groupby(s.index.to_period("M")).sum(); eq = s.cumsum()
    kz[b] = dict(start=s.index[0], end=s.index[-1], total=s.sum(), month=mo.mean(), pos=100 * (mo > 0).mean(), dd=(eq.cummax() - eq).max(), eq=eq)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": "#b9bfc8", "axes.labelcolor": "#191919", "xtick.color": "#666666",
                     "ytick.color": "#666666", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": "#e6e9ee", "grid.linewidth": 0.6})
fmt = FuncFormatter(lambda v, p: (f"${v / 1e6:.1f}M" if abs(v) >= 1e6 else f"${v / 1e3:.0f}k") if v else "$0")

fig, ax = plt.subplots(figsize=(7.0, 2.8), dpi=200); offs = {"C": 0, "B": 6, "A": -6}
for b in ("C", "B", "A"):
    e = kz[b]["eq"]; ax.plot(e.index, e.values, color=SER[b], lw=1.6, label=BLONG[b])
    ax.annotate(usd(e.values[-1]), (e.index[-1], e.values[-1]), xytext=(5, offs[b]), textcoords="offset points", fontsize=7.3, color="#191919", va="center")
ax.yaxis.set_major_formatter(fmt); ax.set_ylabel("Cumulative profit"); ax.legend(frameon=False, loc="upper left", fontsize=7.5)
ax.set_xlim(right=kz["C"]["end"] + pd.Timedelta(days=190)); fig.tight_layout(); fig.savefig(S + "r709_curves.png"); plt.close(fig)

for key, fn, lab in (("fu", "r709_funded.png", "Funded capital"), ("ks", "r709_cash.png", "Cumulative cash")):
    fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.7), dpi=200, sharey=(key == "fu"))
    for ax, b in zip(axs, ("C", "B")):
        arr = sc[(b, "selbst")][key]; m_ = np.arange(arr.shape[1])
        ax.fill_between(m_, np.quantile(arr, .1, axis=0), np.quantile(arr, .9, axis=0), color=SER[b], alpha=0.16, lw=0, label="middle 80% of paths")
        ax.plot(m_, np.median(arr, axis=0), color=SER[b], lw=1.8, label="median")
        if key == "fu":
            for lvl, tx in ((400000, "FTMO cap $400k"), (2000000, "goal $2M")):
                ax.axhline(lvl, color="#9aa3ae", lw=0.8, ls="--"); ax.annotate(tx, (m_[-1], lvl), xytext=(0, 3), textcoords="offset points", ha="right", fontsize=6.8, color="#666666")
        ax.set_title(BLONG[b], fontsize=8.5, color="#191919", loc="left"); ax.yaxis.set_major_formatter(fmt); ax.set_xlabel("Month")
        ax.legend(frameon=False, fontsize=6.8, loc="upper left")
    axs[0].set_ylabel(lab); fig.tight_layout(); fig.savefig(S + fn); plt.close(fig)

caps = [100000, 400000, 800000, 1600000, 2000000]
fig, ax = plt.subplots(figsize=(7.0, 2.6), dpi=200); w = 0.38; xs = np.arange(len(caps))
for i, b in enumerate(("C", "B")):
    v = [stage_income(b, st) for st in STUFEN]
    ax.bar(xs + (i - 0.5) * w, v, w * 0.94, color=SER[b], label=BLONG[b], zorder=3)
    for x_, y_ in zip(xs + (i - 0.5) * w, v): ax.annotate(f"${y_ / 1e3:.0f}k", (x_, y_), xytext=(0, 2), textcoords="offset points", ha="center", fontsize=7, color="#191919")
ax.set_xticks(xs); ax.set_xticklabels(["$100k\n1 FTMO", "$400k\n4 FTMO", "$800k\n+4 The5ers", "$1.6M\n+8 Hola Prime", "$2.0M\n+4 further firm"], fontsize=7.4)
ax.yaxis.set_major_formatter(fmt); ax.set_ylabel("Per month (median)"); ax.legend(frameon=False, fontsize=7.5, loc="upper left")
fig.tight_layout(); fig.savefig(S + "r709_stages.png"); plt.close(fig)


# ---------------------------------------------------------------- document
def deco(c, doc):
    c.saveState(); c.setFont("DV", 7.5); c.setFillColor(GREY)
    c.drawString(20 * mm, 10 * mm, "Investor plan · automated trading on static CFD prop accounts · as of 28 Nov 2026 · confidential")
    c.drawRightString(190 * mm, 10 * mm, f"Page {doc.page}")
    c.setStrokeColor(RULE); c.setLineWidth(0.5); c.line(20 * mm, 14 * mm, 190 * mm, 14 * mm); c.restoreState()


doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                      title="Investor Plan – Automated Trading on Static CFD Prop Accounts", author="Core Bot project")
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(20 * mm, 18 * mm, 170 * mm, 259 * mm, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)], onPage=deco)])
E = []
sC, sB, sCi = sc[("C", "selbst")], sc[("B", "selbst")], sc[("C", "investor")]
full_C, full_B, full_C5 = stage_income("C", STUFEN[-1]), stage_income("B", STUFEN[-1]), stage_income("C", STUFEN[-1], "p5")

# Page 1
E += [P("INVESTOR PLAN", ParagraphStyle("o", fontName="DVB", fontSize=8.5, textColor=ACCENT, leading=11, spaceAfter=2)),
      P("Automated Trading on Static CFD Prop Accounts<br/>From one FTMO 100K account to $2M funded", ParagraphStyle("t", fontName="DVB", fontSize=19, leading=24, textColor=NAVY, spaceAfter=6)),
      P("Two fully automated strategies (Nasdaq-100 and gold) on prop-firm accounts with a fixed (static) loss limit. Simulated day by day on real market data, "
        "with costs and each firm's rules. As of 28 November 2026.", st_small), Spacer(1, 8)]
E += [kpis([(f"month {sC['m4']:.0f}", "median time to $400k funded at FTMO (long-run data, self-funded)"),
            (f"month {sC['m2']:.0f}", f"median time to $2M funded across firms (reached in {pct(sC['r2'])} of paths)"),
            (mio(full_C), "income per month at $2M, median (long-run data)"),
            (usd(sC["inv"]), "median investor money needed (self-funded growth)")]), Spacer(1, 10)]
E += [P("Executive summary", st_h1)]
E += bullets([
    "<b>The plan:</b> start with <b>one FTMO 100K account</b>, grow to FTMO's maximum of <b>$400,000</b> (four accounts), then add other prop firms with "
    "<b>static</b> loss limits that allow expert advisors (The5ers, Hola Prime and one further firm) until <b>$2,000,000</b> of funded capital (twenty 100K accounts).",
    "<b>What is at risk:</b> only the evaluation fees (about $545–679 per account). The firms provide the (simulated) trading capital and pay out 80% of profits every 14 days.",
    f"<b>One account</b> earned a median of <b>{usd(one[('C', 'FTMO')]['m'])} per month</b> on long-run data (2021–2026) and {usd(one[('B', 'FTMO')]['m'])} on the last two, "
    "very strong years.",
    f"<b>Growth:</b> funding new accounts from payouts only, $400k at FTMO is reached after a median of {sC['m4']:.0f} months and $2M after {sC['m2']:.0f} months "
    f"(long-run data). After 36 months the median cumulative cash is <b>{mio(sC['c36'])}</b> (5% of paths: {mio(sC['c36_5'])}). On the last two years' data it is "
    f"{mio(sB['c36'])}.",
    f"<b>At full size ($2M)</b> the median income is about <b>{mio(full_C)} per month</b> on long-run data ({mio(full_B)} on the last two years). "
    f"In a weak year (worst 5%) it falls to about {mio(full_C5)} per month.",
    "<b>Key risks:</b> all accounts trade the same signals, so a bad month hits every account at once; firm rules and allocation caps must be confirmed "
    "with each firm before buying; backtests do not guarantee future results (page 8).",
])
E += [Spacer(1, 6), box(P("<b>Disclaimer.</b> All figures are simulations on historical data (backtests) and do not guarantee future results. Payouts depend on the rules "
                          "and solvency of the prop firms, which can change at any time. Taxes are not included. This document is not investment advice.", st_small),
                        bg=WARNBG, edge=WARN), PageBreak()]

# Page 2 - strategies + method
E += [P("The two strategies", st_h1)]
E += [table([["", "MNQ Core Bot V2", "Gold Overnight Bot (ALT+NEU)"],
             ["Instrument", "NAS100 / US100 CFD (Nasdaq-100)", "XAUUSD CFD (gold)"],
             ["Idea", "A: a strong opening move 09:30–09:44 New York time tends to continue. B: breakout above the prior day's high / below its low, 09:30–12:00.",
              "A strong overnight gold move (20:00–08:19 New York time, relative to the daily range) tends to continue during the day."],
             ["Exit", "stop 0.25–0.3 of the daily range (max. 150 points), target 2R, flat by 15:55", "stop 0.5 of the daily range, flat by 16:25"],
             ["Protection", "one position at a time, daily stop after 100 points loss per contract", "at most one trade per day"],
             ["Size per 100K account", "0.7 lot (= 7 micro Nasdaq contracts)", "0.2 + 0.2 lot (= 2 + 2 micro gold contracts)"],
             ["Frequency", "about 15 trades per month", "about 4 trades per month"]], [30 * mm, 70 * mm, 70 * mm]), Spacer(1, 8)]
E += [P("How we tested", st_h1)]
E += bullets([
    "<b>Real data from three independent sources:</b> (1) every single Nasdaq micro-futures transaction (tick data, Databento) over two years, (2) one-minute prices "
    "since 2021 (Nasdaq) and 2009 (gold), time zones verified, (3) a broker's MT5 strategy tester with real ticks as a cross-check.",
    "<b>Rules fixed in advance:</b> before every test the rules and success criteria were written down and version-controlled (Git); only then was the test run.",
    "<b>Development and testing kept apart:</b> rules were developed on one period and tested once on a period that had not been looked at.",
    "<b>Tested against chance:</b> every rule had to beat the same entries with a random direction; neighbouring settings had to work similarly well.",
    "<b>Realistic costs:</b> commissions plus one tick of slippage on market and stop orders; profit targets only count when price trades through them.",
    "<b>Three implementations, same trades:</b> Python research engine, MT5 bot and ATAS bot produced identical trades on the same data (e.g. 1,057 of 1,057). "
    "The MT5 test of the Nasdaq bot shows $5,636 per month; our tick data show $5,623 (same size).",
    "<b>Firm rules replayed day by day:</b> evaluation targets, minimum days, daily and overall loss limits, payout cycle, profit split. Conservative: a trade breaches "
    "an account if its full stop <i>could</i> break a limit.",
    "<b>Monte Carlo:</b> 500–1,000 random sequences of 20-day blocks of real trading days show good, typical and bad outcomes.",
])
E += [Spacer(1, 4), box(P("<b>Most ideas failed.</b> In more than 700 documented test rounds we tested order-flow patterns, ICT concepts, VWAP bands, volume profiles and "
                          "dozens of indicators. Typical for optimised order-flow rules: the top 1% of variants in year 1 had a profit factor of 3.7–4.6 from only 5–10 trades; "
                          "in the following year their median was 0.3–1.3 (rank correlation between the years 0.05–0.10). Only the two strategies in this plan passed.", st_small)),
      PageBreak()]

# Page 3 - data
E += [P("Data and results before prop-firm rules", st_h1)]
E += [P("MT5 reports from the strategy tester (broker Vantage, 100% real ticks), converted to US dollars (NAS100 0.1 lot = $2 per point; XAUUSD 0.1 lot = $10 per $1.00), "
        "minus $1.24 commission per contract-equivalent and round trip.")]
rows = [["MT5 report", "Period", "Trades", "Net", "Per month", "PF", "Win rate", "Max drawdown"]]
for nm, v in ber.items():
    a, b_ = v["Zeitraum"].split(" bis ")
    rows.append([NAME_EN[nm], f"{a}–{b_}", f"{v['Trades']:,}", usd(v["Netto"]), usd(v["Monat"]), f"{v['PF']:.2f}", f"{v['Treffer']}%", usd(v["MaxRueckgang"])])
E += [table(rows, [42 * mm, 28 * mm, 15 * mm, 20 * mm, 17 * mm, 11 * mm, 14 * mm, 23 * mm]), Spacer(1, 8)]
E += [P("Both bots combined at the size of one 100K account (gold report scaled from 0.6+0.6 to 0.2+0.2 lot). Three data bases:")]
rows = [["Data basis", "Period", "Profit", "Avg. per month", "Positive months", "Max drawdown"],
        ["A: MT5 strategy tester", "", "", "", "", ""], ["B: own tick data (Nasdaq) + gold", "", "", "", "", ""], ["C: long-run (1-minute data)", "", "", "", "", ""]]
for i, b in enumerate("ABC"):
    k = kz[b]; rows[i + 1][1:] = [f"{k['start']:%m/%Y}–{k['end']:%m/%Y}", usd(k["total"]), usd(k["month"]), pct(k["pos"]), usd(k["dd"])]
E += [table(rows, [52 * mm, 30 * mm, 22 * mm, 22 * mm, 22 * mm, 22 * mm]), Spacer(1, 6)]
E += [Image(S + "r709_curves.png", width=170 * mm, height=170 * mm * 2.8 / 7.0)]
E += [P("The last two years (A, B) were about twice as good as the long-run average (C); 2024 was weak for the Nasdaq bot and much of the gold profit came from the "
        "2025–2026 rally. <b>The long-run basis C is the planning case.</b>", st_small), PageBreak()]

# Page 4 - firms + plan
E += [P("The plan and the firms", st_h1)]
E += [P("Only prop firms with a <b>static</b> loss limit (fixed from the starting balance, not trailing) and permission for automated trading (expert advisors) "
        "are suitable. Rules as of November 2026 from the firms' pages and third-party summaries; they must be confirmed with each firm before buying.")]
E += [table([["Firm (100K)", "Evaluation", "Loss limits", "Payout", "Fee", "Bots (EAs)", "Cap per trader"],
             ["FTMO 2-Step", "10% then 5%, min. 4 days", "daily 5%, overall 10% static", "80%, every 14 days", "≈ $590, refunded with 1st payout", "allowed (own EAs)", "$400k = 4 accounts"],
             ["The5ers High Stakes", "8% then 5%", "daily 5%, overall 10%", "80% (rising), bi-weekly", "≈ $545", "allowed (own EAs; no HFT, arbitrage, copy trading)", "not confirmed; plan: 4"],
             ["Hola Prime 2-Step Prime", "8% then 5%, min. 3 days", "daily 5%, overall 10% static", "80%", "≈ $579 + EA add-on", "allowed as paid add-on; source code may be requested", "≈ $800k (third-party); plan: 8"],
             ["Alpha Capital", "10%/5% (Pro)", "10% static", "80%", "–", "<b>only trade-management EAs; autonomous EAs prohibited</b>", "–"],
             ["Further firm (to be selected)", "assumed like FTMO", "static", "80%", "≈ $600 assumed", "must allow EAs", "plan: 4"]],
            [27 * mm, 22 * mm, 24 * mm, 20 * mm, 22 * mm, 30 * mm, 25 * mm]), Spacer(1, 6)]
E += [box(P("<b>Alpha Capital is not suitable</b> for this plan: its rules allow expert advisors only for trade management and prohibit EAs that trade on their own. "
            "Its place is taken by a further firm with a static loss limit and EA permission, to be selected and confirmed.", st_small), bg=WARNBG, edge=WARN), Spacer(1, 8)]
rows = [["Stage", "Accounts added", "Accounts in total", "Funded capital", "Fees for the stage"]]
prev = {}
for i, st in enumerate(STUFEN):
    add = {f: n - prev.get(f, 0) for f, n in st if n - prev.get(f, 0) > 0}; prev = dict(st)
    rows.append([str(i + 1), ", ".join(f"{n} × {FNAME[f]}" for f, n in add.items()), str(sum(n for _, n in st)), mio(sum(n for _, n in st) * 100000),
                 usd(sum(n * ANB[f][3] for f, n in add.items()))])
E += [P("Stages", st_h2), table(rows, [14 * mm, 70 * mm, 26 * mm, 28 * mm, 32 * mm])]
E += [P("The next stage is started after a payout day. <b>Self-funded:</b> only when the profits so far cover the new fees. <b>Investor-funded:</b> immediately after "
        "a payout day; fees not yet covered by profits come from investor money. Breached accounts are replaced at the same firm immediately.", st_small), PageBreak()]

# Page 5 - one account per firm
E += [P("One account per firm", st_h1)]
E += [P("Per-month result of a single 100K account over 24 months, including evaluation time, fees and re-purchases after breaches (Monte Carlo). "
        "The firms differ only slightly: lower evaluation targets (8% instead of 10%) make passing a little faster; FTMO refunds the fee.")]
rows = [["Firm", "Long-run: median", "Long-run: weak (5%)", "Long-run: strong (95%)", "Long-run: loss", "Tick data: median", "MT5 tester: median"]]
for f in FIRMS:
    rows.append([FNAME[f], usd(one[("C", f)]["m"]), usd(one[("C", f)]["p5"]), usd(one[("C", f)]["p95"]), pct(one[("C", f)]["loss"]), usd(one[("B", f)]["m"]), usd(one[("A", f)]["m"])])
E += [table(rows, [38 * mm, 22 * mm, 24 * mm, 25 * mm, 18 * mm, 22 * mm, 21 * mm]), Spacer(1, 8)]
iC = ist[("C", "selbst")]
E += bullets([f"Replaying the long-run data in actual order with the self-funded plan: $400k at FTMO after {iC['tag400'] / 21:.0f} months, $2M after {iC['tag2m'] / 21:.0f} months, "
              f"cumulative cash by the end of the data {mio(iC['netto'])} ({iC['geplatzt']} breached accounts replaced).",
              "Per-account results are almost identical across firms because the same bots trade the same size. Differences between firms matter far less "
              "than the market phase: a weak year reduces every account at the same time."])
E += [PageBreak()]

# Page 6 - scaling results
E += [P("Scaling results: to $400k at FTMO, then to $2M", st_h1)]
rows = [["Data basis", "Variant", "$400k funded (paths / month)", "$2M funded (paths / month)", "Cash after 12 mo.", "after 24 mo.", "after 36 mo. (5%–95%)", "Investor money (median / 95%)"]]
for b in ("C", "B", "A"):
    for plan, pn in (("selbst", "self-funded"), ("investor", "investor-funded")):
        s = sc[(b, plan)]
        rows.append([BSHORT[b], pn, f"{pct(s['r4'])} / {s['m4']:.0f}", f"{pct(s['r2'])} / {s['m2']:.0f}", mio(s["c12"]), mio(s["c24"]),
                     f"{mio(s['c36'])} ({mio(s['c36_5'])}–{mio(s['c36_95'])})", f"{usd(s['inv'])} / {usd(s['inv95'])}"])
E += [table(rows, [18 * mm, 21 * mm, 21 * mm, 21 * mm, 18 * mm, 18 * mm, 28 * mm, 25 * mm]), Spacer(1, 4)]
E += [P("Monte Carlo, 500 paths of 36 months per row. Cash = all payouts and fee refunds minus all fees. Tick data and MT5 tester cover only two strong years; "
        "repeating them for 36 months is optimistic.", st_small)]
E += [Image(S + "r709_funded.png", width=170 * mm, height=170 * mm * 2.7 / 7.0)]
E += [Image(S + "r709_cash.png", width=170 * mm, height=170 * mm * 2.7 / 7.0)]
E += [P("Self-funded variant. Lines = median, band = middle 80% of paths.", st_small), PageBreak()]

# Page 7 - income at stages
E += [P("Monthly income by funded capital", st_h1)]
E += [P("Steady-state income per month once all accounts of a stage are funded (sum of the per-account medians of each firm). Because all accounts take the same "
        "trades, income grows with capital, and a weak month affects all accounts together.")]
E += [Image(S + "r709_stages.png", width=170 * mm, height=170 * mm * 2.6 / 7.0)]
rows = [["Funded capital", "Accounts", "Long-run: median", "Long-run: weak year (5%)", "Last 2 years: median", "Per year (long-run median)"]]
for cap, st in zip(caps, STUFEN):
    rows.append([mio(cap), " + ".join(f"{n} {f.replace('Weiterer Anbieter', 'further')}" for f, n in st), usd(stage_income("C", st)), usd(stage_income("C", st, "p5")),
                 usd(stage_income("B", st)), usd(12 * stage_income("C", st))])
E += [table(rows, [24 * mm, 52 * mm, 24 * mm, 26 * mm, 24 * mm, 20 * mm]), Spacer(1, 6)]
schwach = (f"{usd(sC['last6_5'])} in the weakest 5% of paths" if sC["last6_5"] > 0 else
           "nothing at all in the weakest 5% of paths (accounts below their buffer, so no payouts for six months)")
E += [P(f"From the Monte Carlo (long-run, self-funded): average monthly net cash in months 31–36 is {usd(sC['last6'])} in the median path and {schwach}. "
        "Weak phases like this are why the plan keeps a buffer in every account and why income should not be treated as a fixed salary.", st_small), PageBreak()]

# Page 8 - risks + assumptions
E += [P("Risks", st_h1)]
E += bullets([
    "<b>All accounts move together:</b> twenty accounts are twenty copies of the same trades. A bad month hits all of them, and breaches can come in clusters.",
    "<b>Same strategy at several firms:</b> FTMO's $400k cap applies per trader <i>or strategy</i>; some firms group or refuse accounts when identical EA trades appear. "
    "Running one's own EA at several firms is generally allowed, but this must be confirmed in writing with each firm.",
    "<b>Allocation caps and rules:</b> The5ers' cap and some Hola Prime details are not confirmed by official sources. If a firm allows fewer accounts, the $2M goal "
    "needs an additional firm.",
    "<b>Past ≠ future:</b> the last two years were exceptionally good. Markets change and a strategy can lose its edge; the long-run basis is the planning case, and the bots "
    "are re-checked against new data on an ongoing basis.",
    "<b>Prop-firm risk:</b> firms can change rules, prices and payout terms, refuse payouts or close down. The accounts are simulated; payouts are a service of the firm.",
    "<b>Execution:</b> CFD spreads, slippage, data outages and platform errors can differ from the tests.",
    "<b>Not included:</b> taxes, VPS/platform costs (about $50–200 per month), time for monitoring.",
])
E += [P("Assumptions", st_h1)]
E += [table([["Item", "Assumption"],
             ["Size per 100K account", "NAS100 0.7 lot + XAUUSD 0.2 + 0.2 lot, fixed"],
             ["Costs", "MT5: spread in the test + $1.24 per contract-equivalent and round trip; futures data: 0.62 points + 1 tick slippage (Nasdaq), gold net of costs"],
             ["Account rules", "2 phases; daily loss 5% and overall loss 10% static; 80% of profits paid every 14 days; $10,000 kept as a buffer in each account"],
             ["Fees", "FTMO $590 (refunded with 1st payout), The5ers $545, Hola Prime $679 incl. EA add-on, further firm $600; no refunds except FTMO"],
             ["Conservative check", "a trade breaches the account if its full stop could break the daily or overall limit"],
             ["Stages", "1 FTMO → 4 FTMO → +4 The5ers → +8 Hola Prime → +4 further firm; next stage after a payout day; breaches replaced at once"],
             ["Monte Carlo", "20-day blocks of real trading days; 1,000 paths (single account, 24 mo.), 500 paths (plan, 36 mo.)"]], [34 * mm, 136 * mm]), Spacer(1, 6)]
E += [P("Sources for firm rules: ftmo.com/faq/how-many-accounts-can-i-have · the5ers.com/challenge-programs-bootcamp-high-stakes-hyper-growth-explained · "
        "tradingtoolshub.com/blog/the5ers-rules-explained · fundedtrading.com/propfirm/hola-prime · thetrustedprop.com/prop-firms/hola-prime/challenges · "
        "alphacapitalgroup.uk/trading-rules. Calculations: repository “chat-trading”, rounds r703–r709.", st_small)]
doc.build(E)
print("PDF:", OUT)
