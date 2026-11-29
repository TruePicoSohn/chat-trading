#!/usr/bin/env python3
# r764: Lucid 50K Flex - Rechnung der letzten 2 Jahre (MNQ-Ticks 11/2024-11/2026 + Gold), Bots wie im NorthTrader-Bot:
# Eval 3 MNQ + Gold NEU 1 + ALT 1, Funded 2 MNQ + Gold NEU 1. Regeln und Ablauf unveraendert aus r749 (lauf), hier mit Tagebuch.
# (1) echter Verlauf ab dem ersten Tag, (2) Start in jeder Woche der 2 Jahre, (3) Excel.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd

g = {"__name__": "modul"}; src = open("nacht/r749_lucid_50k_flex.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("VAR = [")], g)
KB, VB, plan, lauf_alt = g["KB"], g["VB"], g["plan"], g["lauf"]
ZIEL, MLL, LOCK, TAGMIN, CAP, PREIS = g["ZIEL"], g["MLL"], g["LOCK"], g["TAGMIN"], g["CAP"], g["PREIS"]
T0 = pd.Timestamp("2000-01-01")
DAT = T0 + pd.to_timedelta(np.asarray(KB, dtype=np.int64), unit="D")
TE, TF = plan(KB, VB, 3, 1, 1), plan(KB, VB, 2, 1, 0)
LOG = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def lauf(i0, pess, buch=False):
    """Wie r749.lauf (gleiche Regeln), ab Tag i0 bis Datenende; optional Tagebuch und Ereignisse."""
    ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0; nz = 0
    st = dict(evals=1, platzt=0, ausz=0, usd=0.0, erste=None, bestanden=None)
    tb, ev = [], [("Start", DAT[i0], "Eval 1 gekauft", -PREIS)]
    nr = 1
    for i in range(i0, len(KB)):
        tg = TE[i] if ph == "eval" else TF[i]; tp = 0.0; bruch = False
        for u, rk in tg:
            if (pess and bal - rk < mll) or bal + u < mll: bruch = True; break
            bal += u; tp += u
        if buch:
            tb.append(dict(Datum=DAT[i].date(), Phase=f"{'Eval' if ph == 'eval' else 'Funded'} {nr}", Trades=len(tg), Tagesergebnis=round(tp, 2),
                           Kontostand=round(50000 + bal, 2), Verlustgrenze=round(50000 + mll, 2), Ereignis="Verlustgrenze getroffen" if bruch else ""))
        if bruch:
            st["platzt"] += 1; st["evals"] += 1; ev.append(("Konto verloren", DAT[i], f"{'Eval' if ph == 'eval' else 'Funded'} {nr} - Verlustgrenze", 0.0))
            nr += 1; ev.append(("Neue Eval", DAT[i], f"Eval {nr} gekauft", -PREIS))
            ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0; continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - MLL)
            if peak >= LOCK: mll = 100.0; lock = True
        if ph == "eval":
            if tg: maxtag = max(maxtag, tp)
            if bal >= ZIEL and maxtag <= 0.4 * bal:
                ev.append(("Eval bestanden", DAT[i], f"Eval {nr}: +{bal:,.0f} $ (groesster Tag {maxtag:,.0f} $ <= 40 %)", 0.0))
                if st["bestanden"] is None: st["bestanden"] = i
                if buch and tb: tb[-1]["Ereignis"] = "Eval bestanden -> Funded"
                ph = "funded"; bal = peak = 0.0; mll = -MLL; lock = False; zt = 0; zstart = 0.0; nz = 0
        else:
            if tp >= TAGMIN: zt += 1
            if zt >= 5 and bal - zstart > 0 and 0.5 * bal >= 500.0:
                b = min(0.5 * bal, CAP); bal -= b; st["ausz"] += 1; st["usd"] += 0.9 * b; mll = 100.0; lock = True; zt = 0; zstart = bal; nz += 1
                ev.append(("Auszahlung", DAT[i], f"Funded {nr}: Auszahlung {nz} - Gewinn {bal + b:,.0f} $ -> 50 % (max. 2.000) = brutto {b:,.0f} $, dir 90 %", round(0.9 * b, 2)))
                if buch and tb: tb[-1]["Ereignis"] = f"Auszahlung {nz}: {0.9 * b:,.0f} $"
                if st["erste"] is None: st["erste"] = i
                if nz >= 5:
                    st["evals"] += 1; nr += 1; ev.append(("Neue Eval", DAT[i], f"5 Auszahlungen erreicht -> (vorsichtig) Eval {nr} gekauft", -PREIS))
                    ph = "eval"; bal = peak = 0.0; mll = -MLL; lock = False; maxtag = 0.0
    st["netto"] = st["usd"] - st["evals"] * PREIS
    return st, tb, ev


# Kontrolle: gleicher Ablauf wie r749
for pess in (True, False):
    a = lauf_alt(TE, TF, pess); b, _, _ = lauf(0, pess)
    assert abs(a["usd"] - b["usd"]) < 1e-6 and a["evals"] == b["evals"], (a, b)
p("r764 - Lucid 50K Flex, letzte 2 Jahre (MNQ-Ticks + Gold), Eval 3 MNQ + Gold 1+1 | Funded 2 MNQ + Gold 1")
p(f"Daten {DAT[0].date()} - {DAT[-1].date()} ({len(KB)} Handelstage) | Kontrolle gegen r749: gleich")

ERG = {}
for pess, nm in ((False, "realistisch"), (True, "streng")):
    st, tb, ev = lauf(0, pess, True)
    mon = (DAT[-1] - DAT[0]).days / 30.44
    ERG[nm] = (st, tb, ev)
    p(f"\n=== Echter Verlauf ab {DAT[0].date()} ({nm}: {'nur echte Trade-Ergebnisse' if not pess else 'volles Stop-Risiko jedes Trades zaehlt gegen die Verlustgrenze'})")
    for e in ev:
        p(f"   {e[1].date()}  {e[0]:16s} {e[2]}" + (f"  ({e[3]:+,.0f} $)" if e[3] else ""))
    p(f"   -> Auszahlungen {st['ausz']} = {st['usd']:,.0f} $ | Evals gekauft {st['evals']} x {PREIS:.0f} $ | netto {st['netto']:,.0f} $ = {st['netto'] / mon:,.0f} $/Monat ueber {mon:.1f} Monate")
    if st["erste"] is not None:
        p(f"   -> Eval bestanden nach {(DAT[st['bestanden']] - DAT[0]).days / 7:.1f} Wochen, erste Auszahlung nach {(DAT[st['erste']] - DAT[0]).days / 7:.1f} Wochen ({DAT[st['erste']].date()})")

# Start in jeder Woche
p("\n=== Start in jeder Woche (Montag bzw. erster Handelstag) der 2 Jahre")
wo = pd.Series(range(len(KB)), index=DAT).groupby(DAT.to_period("W")).first().values
zeilen = []
for i0 in wo:
    for pess, nm in ((False, "realistisch"), (True, "streng")):
        st, _, _ = lauf(int(i0), pess)
        rest = (DAT[-1] - DAT[i0]).days / 30.44
        zeilen.append(dict(Start=DAT[i0].date(), Rechnung=nm, Monate_bis_Datenende=round(rest, 1),
                           Wochen_bis_bestanden=round((DAT[st["bestanden"]] - DAT[i0]).days / 7, 1) if st["bestanden"] is not None else None,
                           Wochen_bis_erste_Auszahlung=round((DAT[st["erste"]] - DAT[i0]).days / 7, 1) if st["erste"] is not None else None,
                           Auszahlungen=st["ausz"], Auszahlung_usd=round(st["usd"], 0), Evals=st["evals"], Konten_verloren=st["platzt"],
                           Netto_usd=round(st["netto"], 0), Netto_je_Monat=round(st["netto"] / rest, 0) if rest > 0 else None))
W = pd.DataFrame(zeilen)
for nm in ("realistisch", "streng"):
    w = W[W.Rechnung == nm]
    voll = w[w.Monate_bis_Datenende >= 12]                       # nur Starts mit mind. 12 Monaten Laufzeit fuer $/Monat
    ea = w[w.Monate_bis_Datenende >= 6].Wochen_bis_erste_Auszahlung
    p(f"   {nm}: erste Auszahlung (Starts mit >= 6 Monaten Rest) Median {ea.median():.1f} Wochen, 25-75 %: {ea.quantile(.25):.1f}-{ea.quantile(.75):.1f}, "
      f"ohne Auszahlung in 6 Monaten: {ea.isna().mean():.0%} | netto je Monat (Starts mit >= 12 Monaten Rest): Median {voll.Netto_je_Monat.median():,.0f} $, "
      f"schlechtester {voll.Netto_je_Monat.min():,.0f} $, bester {voll.Netto_je_Monat.max():,.0f} $ | Evals Median {voll.Evals.median():.0f}")

# Je Monat (realistisch, echter Verlauf)
st, tb, ev = ERG["realistisch"]
E = pd.DataFrame(ev, columns=["Art", "Datum", "Beschreibung", "Betrag_usd"]); E["Datum"] = pd.to_datetime(E.Datum).dt.date
A = E[E.Art == "Auszahlung"].copy()
M = E.assign(Monat=pd.to_datetime(E.Datum).dt.to_period("M").astype(str)).groupby("Monat").agg(Auszahlungen=("Art", lambda s: (s == "Auszahlung").sum()),
                                                                                               Auszahlung_usd=("Betrag_usd", lambda s: s[s > 0].sum()),
                                                                                               Eval_Kosten=("Betrag_usd", lambda s: s[s < 0].sum())).reset_index()
alle_m = pd.period_range(DAT[0], DAT[-1], freq="M").astype(str)
M = M.set_index("Monat").reindex(alle_m, fill_value=0).reset_index().rename(columns={"index": "Monat"}); M["Netto"] = M.Auszahlung_usd + M.Eval_Kosten
M["Netto_kumuliert"] = M.Netto.cumsum()
p("\n=== Je Monat (echter Verlauf, realistisch)")
p(M.to_string(index=False))

ANN = pd.DataFrame([
    ("Konto", "Lucid 50K Flex: Ziel 3.000 $, Verlustgrenze (MLL) 2.000 $ am Tagesende nachgezogen, sperrt bei 50.100 $ sobald Schluss >= 52.100 $"),
    ("Eval-Konsistenz", "groesster Gewinntag hoechstens 40 % des Gesamtgewinns, sonst weiter handeln bis erfuellt"),
    ("Funded", "Auszahlung, sobald 5 Tage mit >= 150 $ Gewinn seit der letzten Auszahlung: 50 % vom Gewinn, hoechstens 2.000 $, mind. 500 $; dir gehoeren 90 %"),
    ("Nach Auszahlung", "Verlustgrenze steht auf 50.100 $ (Lucid-Regel beim Antrag); Auszahlung am selben Tag gerechnet (in echt 1-3 Werktage Bearbeitung)"),
    ("5 Auszahlungen", "danach Wechsel auf Live-Konto; hier vorsichtig als neue Eval gerechnet"),
    ("Eval-Preis", f"{PREIS:.0f} $ angenommen (Preisseite nicht lesbar) - echten Preis einsetzen: je 25 $ mehr kostet ~1-2 $/Monat"),
    ("Bots", "Kern-Bot MNQ V2 (Eval 3 MNQ, Funded 2 MNQ, Tagessperre 600 $ x n/3) + Gold GNF (Eval NEU 1 + ALT 1 MGC, Funded NEU 1), alles flat vor 16:45 ET"),
    ("Daten", f"echte MNQ-Ticks {DAT[0].date()} - {DAT[-1].date()} (Databento), Gold aus HistData-Ticks (Zeit korrigiert), Kosten wie im Backtest"),
    ("realistisch", "nur die echten Trade-Ergebnisse zaehlen gegen die Verlustgrenze"),
    ("streng", "zusaetzlich: wenn das volle Stop-Risiko eines Trades die Verlustgrenze reissen KOENNTE, gilt das Konto als verloren (schlimmster Fall)"),
], columns=["Punkt", "Annahme"])

pfad = "berichte/Lucid_50K_Flex_Auszahlungen_2J.xlsx"
with pd.ExcelWriter(pfad) as x:
    E.to_excel(x, sheet_name="Ablauf realistisch", index=False)
    pd.DataFrame(ERG["streng"][2], columns=["Art", "Datum", "Beschreibung", "Betrag_usd"]).assign(Datum=lambda d: pd.to_datetime(d.Datum).dt.date).to_excel(x, sheet_name="Ablauf streng", index=False)
    A.to_excel(x, sheet_name="Auszahlungen", index=False)
    M.to_excel(x, sheet_name="Je Monat", index=False)
    W.to_excel(x, sheet_name="Start jede Woche", index=False)
    pd.DataFrame(tb).to_excel(x, sheet_name="Tagesbuch", index=False)
    ANN.to_excel(x, sheet_name="Annahmen", index=False)
open("nacht/r764_log.txt", "w").write("\n".join(LOG) + "\n")
p(f"\nGeschrieben: {pfad}, nacht/r764_log.txt")
