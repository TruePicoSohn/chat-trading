#!/usr/bin/env python3
# r770_plan_final.py = automatische Kopie von r766_ftmo_alle_bots_final.py (r770): USDJPY nur Monatsletzter, 3 % Risiko (3.000 $), im Tag ZUERST (chronologisch, r769). Sonst unveraendert.
# r766: Endgueltiger FTMO-100K-Plan mit ALLEN Bots zusammen (Einstellungen aus r763/r765b, keine neue Auswahl):
#   Nasdaq V2 1.250 $ (1,25 %) | Gold ALT+NEU je Teil 625 $ (0,625 %), Longs bis 02:00 | BTC US-Vormittag 625 $ (0,625 %) | USDJPY Monatsletzter 3.000 $ (1,5 %)
# Kennzahlen ohne Prop-Regeln, FTMO-Ablauf mit Auszahlungen (echter Verlauf ab 2021 und ab 2024), Start jede Woche, Monte-Carlo, Excel.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd

g = {"__name__": "modul"}; s = open("nacht/r765_mehr_gold_usdjpy.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("rows = []")], g)
KAL, dat, nas1, gold1, btc1, uME, ftmo_p, mc, stL, stP, tn, kal_p = (g[k] for k in ("KAL", "dat", "nas1", "gold1", "btc1", "uME", "ftmo_p", "mc", "stL", "stP", "tn", "kal_p"))
F = ftmo_p.__globals__["F"]
R_I, R_G, R_B, R_U = 1250, 1250, 625, 3000
LOG = []


def p(*a):
    s_ = " ".join(str(x) for x in a); print(s_, flush=True); LOG.append(s_)


BOTS = {"Nasdaq": (nas1, R_I), "Gold": (gold1, R_G), "BTC": (btc1, R_B), "USDJPY": (uME, R_U)}
TAGE = [[(u * R_U, r * R_U) for u, r in j] + [(u * R_G, r * R_G) for u, r in gg] + [(u * R_I, r * R_I) for u, r in n] + [(u * R_B, r * R_B) for u, r in b]
        for gg, n, b, j in zip(gold1, nas1, btc1, uME)]   # r770: USDJPY zuerst (laeuft nachts vor allen anderen, r769)
p("r766 - FTMO 100K 2-Step, alle Bots zusammen: Nasdaq 1.250 / Gold 625 je Teil / BTC 625 / USDJPY Monatsletzter 3.000 $ Risiko je Trade")
p(f"Daten {dat[0].date()} - {dat[-1].date()} ({len(KAL)} Handelstage); FTMO-Regeln: {F}")

# ---------------------------------------------------------------- 1) Kennzahlen ohne Prop-Regeln (feste $-Einsaetze)
def pf(x):
    x = np.asarray(x); v = -x[x < 0].sum(); return x[x > 0].sum() / v if v > 0 else np.inf


zeilen, alle_tr = [], []
tag_bot = pd.DataFrame(index=dat)
for nm, (ser, R) in BOTS.items():
    tr = [(d, u * R) for d, L in zip(dat, ser) for u, _ in L]
    x = np.array([v for _, v in tr]); alle_tr += list(x)
    y = pd.Series([sum(u * R for u, _ in L) for L in ser], index=dat); tag_bot[nm] = y
    m = y.groupby(y.index.to_period("M")).sum(); eq = y.cumsum()
    zeilen.append(dict(Bot=nm, Risiko_je_Trade=R, Trades=len(x), Trades_je_Monat=round(len(x) / len(m), 1), PF=round(pf(x), 2), Trefferquote=round(100 * (x > 0).mean(), 1),
                       Schnitt_je_Trade=round(x.mean(), 0), Summe=round(x.sum(), 0), Schnitt_je_Monat=round(m.mean(), 0), Groesster_Rueckgang=round((eq.cummax() - eq).max(), 0),
                       Summe_2021_23=round(y[y.index.year <= 2023].sum(), 0), Summe_2024_26=round(y[y.index.year >= 2024].sum(), 0)))
JB = pd.DataFrame(zeilen)
y = tag_bot.sum(axis=1); m = y.groupby(y.index.to_period("M")).sum(); eq = y.cumsum(); x = np.array(alle_tr)
korr = tag_bot[(tag_bot != 0).any(axis=1)].corr().round(2)
GES = dict(Trades=len(x), Trades_je_Monat=round(len(x) / len(m), 1), PF_Trades=round(pf(x), 2), PF_Tage=round(pf(y[y != 0]), 2), Trefferquote=round(100 * (x > 0).mean(), 1),
           Schnitt_je_Monat=round(m.mean(), 0), Median_Monat=round(m.median(), 0), Monate_im_Plus=f"{(m > 0).sum()}/{len(m)}", bester_Monat=round(m.max(), 0), schlechtester_Monat=round(m.min(), 0),
           schlechtester_Tag=round(y.min(), 0), groesster_Rueckgang=round((eq.cummax() - eq).max(), 0), Summe=round(y.sum(), 0),
           Jahre=" | ".join(f"{a}: {b:+,.0f}" for a, b in y.groupby(y.index.year).sum().items()))
p("\n=== 1) Kennzahlen OHNE Prop-Regeln (100K, feste Einsaetze, Kosten enthalten)")
p(JB.to_string(index=False))
p("GESAMT: " + " | ".join(f"{k} {v}" for k, v in GES.items()))
p("Korrelation der Tagesergebnisse:\n" + korr.to_string())

# ---------------------------------------------------------------- 2) FTMO-Ablauf mit Ereignissen (gleiche Logik wie ftmo_p / r688)
def ftmo_log(tage, kal, pess=True, P=10000.0):
    st = dict(gekauft=1, platzt_funded=0, ausz=0, ausz_usd=0.0, erstattet=0.0)
    ev = [(kal[0], "Challenge gekauft", "Challenge 1", -F["gebuehr"])]
    ph = 1; bal = F["start"]; ntage = 0; letzte = None; erst = True; boden_ges = F["start"] - F["gesamt"]; nr = 1
    t1 = t2 = tA = None
    for n_, tg in enumerate(tage):
        if not tg: continue
        start_tag = bal; bruch = False; ntage += 1
        if ph == 3 and letzte is None: letzte = kal[n_]
        for u, rk in tg:
            boden = max(boden_ges, start_tag - F["tag"])
            if pess and bal - rk < boden: bruch = True; break
            bal += u
            if bal < boden: bruch = True; break
        if bruch:
            if ph == 3: st["platzt_funded"] += 1
            ev.append((kal[n_], "Konto verloren", f"{['', 'Phase 1', 'Phase 2', 'Funded'][ph]} (Challenge {nr}) - Tages- oder Gesamtgrenze", 0.0))
            nr += 1; st["gekauft"] += 1; ev.append((kal[n_], "Challenge gekauft", f"Challenge {nr}", -F["gebuehr"]))
            ph = 1; bal = F["start"]; ntage = 0; letzte = None; erst = True; continue
        if ph == 1 and bal - F["start"] >= F["ziel1"] and ntage >= F["min_tage"]:
            ev.append((kal[n_], "Phase 1 bestanden", f"Challenge {nr}: +{bal - F['start']:,.0f} $", 0.0)); t1 = t1 or kal[n_]
            ph = 2; bal = F["start"]; ntage = 0
        elif ph == 2 and bal - F["start"] >= F["ziel2"] and ntage >= F["min_tage"]:
            ev.append((kal[n_], "Phase 2 bestanden -> Funded", f"Challenge {nr}: +{bal - F['start']:,.0f} $", 0.0)); t2 = t2 or kal[n_]
            ph = 3; bal = F["start"]; ntage = 0; letzte = None; erst = True
        elif ph == 3 and P is not None and kal[n_] - letzte >= F["takt"] and bal > F["start"] + P:
            xx = bal - F["start"] - P; st["ausz"] += 1; st["ausz_usd"] += F["anteil"] * xx; bal -= xx; letzte = kal[n_]
            betrag = F["anteil"] * xx + (F["gebuehr"] if erst else 0.0)
            ev.append((kal[n_], "Auszahlung", f"Gewinn ueber 10.000 Puffer {xx:,.0f} $ x 80 %" + (" + Gebuehr zurueck" if erst else ""), betrag))
            if erst: st["erstattet"] += F["gebuehr"]; erst = False
            tA = tA or kal[n_]
    if ph == 3 and bal > F["start"]:
        st["ausz_usd"] += F["anteil"] * (bal - F["start"]); st["ausz"] += 1
        ev.append((kal[-1], "Rest am Datenende", "verbleibender Gewinn x 80 % (gerechnet, als waere er ausgezahlt)", F["anteil"] * (bal - F["start"]) + (F["gebuehr"] if erst else 0.0)))
        if erst: st["erstattet"] += F["gebuehr"]
    st["netto"] = st["ausz_usd"] + st["erstattet"] - st["gekauft"] * F["gebuehr"]
    return st, ev, t1, t2, tA


chk = ftmo_p(TAGE, list(KAL), True, 10000); mine = ftmo_log(TAGE, list(KAL))[0]
assert abs(chk["netto"] - mine["netto"]) < 1e-6, (chk, mine)
T0 = pd.Timestamp("2000-01-01")
def datum(k): return (T0 + pd.Timedelta(days=int(k))).date()


ABL = {}
for nm, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
    st, ev, t1, t2, tA = ftmo_log(TAGE[i0:], list(KAL[i0:]))
    mon = (KAL[-1] - KAL[i0]) / 30.44; k0 = KAL[i0]
    E = pd.DataFrame([(datum(a), b, c, round(d, 2)) for a, b, c, d in ev], columns=["Datum", "Art", "Beschreibung", "Betrag_usd"]); ABL[nm] = E
    A = E[E.Art.isin(["Auszahlung", "Rest am Datenende"])]
    p(f"\n=== 2) Echter FTMO-Verlauf {nm} (streng)")
    p(f"   Phase 1 bestanden nach {(t1 - k0) / 7:.1f} Wochen, Funded nach {(t2 - k0) / 7:.1f} Wochen, ERSTE AUSZAHLUNG nach {(tA - k0) / 7:.1f} Wochen ({datum(tA)})")
    p(f"   Auszahlungen {st['ausz']} = {st['ausz_usd'] + st['erstattet']:,.0f} $ (inkl. Gebuehr zurueck) | Challenges gekauft {st['gekauft']} x {F['gebuehr']:.0f} $ | Funded verloren {st['platzt_funded']}x")
    p(f"   NETTO {st['netto']:,.0f} $ in {mon:.1f} Monaten = {st['netto'] / mon:,.0f} $/Monat | ab erster Auszahlung: {A.Betrag_usd.sum() / ((KAL[-1] - tA) / 30.44):,.0f} $/Monat | "
      f"Auszahlung Median {A[A.Art == 'Auszahlung'].Betrag_usd.median():,.0f} $, groesste {A.Betrag_usd.max():,.0f} $")

# ---------------------------------------------------------------- 3) Start in jeder Woche
wo = pd.Series(range(len(KAL)), index=dat).groupby(dat.to_period("W")).first().values
W = []
for i0 in wo:
    rest = (KAL[-1] - KAL[i0]) / 30.44
    if rest < 6: continue
    st, ev, t1, t2, tA = ftmo_log(TAGE[i0:], list(KAL[i0:]))
    W.append(dict(Start=datum(KAL[i0]), Monate_Rest=round(rest, 1), Wochen_Phase1=round((t1 - KAL[i0]) / 7, 1) if t1 else None, Wochen_Funded=round((t2 - KAL[i0]) / 7, 1) if t2 else None,
                  Wochen_erste_Auszahlung=round((tA - KAL[i0]) / 7, 1) if tA else None, Auszahlungen=st["ausz"], Challenges=st["gekauft"], Funded_verloren=st["platzt_funded"],
                  Netto=round(st["netto"]), Netto_je_Monat=round(st["netto"] / rest)))
W = pd.DataFrame(W); w12 = W[W.Monate_Rest >= 12]
p("\n=== 3) Start in jeder Woche 2021-2026 (mind. 6 Monate Rest; $/Monat nur Starts mit >= 12 Monaten Rest)")
for c in ("Wochen_Phase1", "Wochen_Funded", "Wochen_erste_Auszahlung"):
    p(f"   {c:24s} Median {W[c].median():5.1f} | 25-75 %: {W[c].quantile(.25):.1f}-{W[c].quantile(.75):.1f} | ohne Ergebnis: {W[c].isna().mean():.0%}")
p(f"   Netto je Monat: Median {w12.Netto_je_Monat.median():,.0f} $ | 10 % schlechteste Starts <= {w12.Netto_je_Monat.quantile(.1):,.0f} $ | bester {w12.Netto_je_Monat.max():,.0f} $ | "
  f"Starts mit Verlust {(w12.Netto < 0).mean():.0%} | Challenges Median {w12.Challenges.median():.0f}")
for jahr in sorted(set(pd.to_datetime(W.Start).dt.year)):
    w = W[pd.to_datetime(W.Start).dt.year == jahr]
    p(f"   Start {jahr}: erste Auszahlung Median {w.Wochen_erste_Auszahlung.median():.1f} Wochen, netto Median {w.Netto_je_Monat.median():,.0f} $/Monat")

# ---------------------------------------------------------------- 4) Monte-Carlo
p("\n=== 4) Monte-Carlo 24 Monate (2.000 Pfade, streng)")
rng = np.random.default_rng(766); nb = int(np.ceil(tn / 20))
stA = [rng.integers(0, len(KAL) - 20, nb) for _ in range(2000)]
MC = []
for nm, st_ in (("Bloecke 2021-2026", stA), ("Bloecke 2021-2023 (schwaecher)", stL), ("Bloecke 2024-2026 (staerker)", stP)):
    for plan_nm, tg in (("Plan ohne USDJPY", [[(u * R_G, r * R_G) for u, r in gg] + [(u * R_I, r * R_I) for u, r in n] + [(u * R_B, r * R_B) for u, r in b] for gg, n, b in zip(gold1, nas1, btc1)]),
                        ("ALLE (mit USDJPY 3 %)", TAGE)):
        A_ = np.array([(r_["netto"], r_["platzt_funded"], r_["ausz"], r_["gekauft"]) for r_ in (ftmo_p([tg[a + i] for a in s2 for i in range(20)][:tn], kal_p, True, 10000) for s2 in st_)])
        MC.append(dict(Bloecke=nm, Plan=plan_nm, Median_Monat=round(np.median(A_[:, 0]) / 24), P10_Monat=round(np.quantile(A_[:, 0], .1) / 24), P90_Monat=round(np.quantile(A_[:, 0], .9) / 24),
                       Verlust_nach_24M=f"{100 * np.mean(A_[:, 0] < 0):.1f} %", Funded_geplatzt=f"{100 * np.mean(A_[:, 1] > 0):.0f} %", Auszahlungen_24M=np.median(A_[:, 2]), Challenges_24M=np.median(A_[:, 3])))
MC = pd.DataFrame(MC); p(MC.to_string(index=False))

# ---------------------------------------------------------------- 5) Zinseszins: FTMO-Skalierung + Auszahlungen in weitere Konten (bis 4 x 100K = 400K)
# Konto/Flotte unveraendert aus r750 (Skalierung +25 % alle 4 Monate bei >= 10 % Gewinn, >= 2 Auszahlungen; Anteil dann 90 %; Konten bis 2 Mio.;
# Puffer 10 % der Kontogroesse; Einsatz waechst mit der Kontogroesse). Neue Konten nur aus eigenen Auszahlungen.
fl = {"__name__": "modul"}; s750 = open("nacht/r750_skalierung_cfd.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s750[:s750.index("def pfad")], fl)
fl["ZIEL"] = 2e6
ZZ = {}
for nm, stufen in (("1 Konto + Skalierung", [[("FTMO", 1)]]), ("bis 4 Konten + Skalierung", [[("FTMO", 1)], [("FTMO", 2)], [("FTMO", 3)], [("FTMO", 4)]])):
    fl["STUFEN"] = stufen
    for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
        r_ = fl["flotte"](TAGE[i0:], list(KAL[i0:]), "selbst")
        V = pd.DataFrame(r_["V"], columns=["Kasse", "Konten", "Funded_Groesse", "Netto_Tag"], index=dat[i0:])
        mon = (KAL[-1] - KAL[i0]) / 30.44; jm = V.Netto_Tag.groupby(V.index.to_period("M")).sum()
        z4 = r_["ziele"][4e5]; z1m = r_["ziele"][1e6]
        ZZ[(nm, ab)] = (V, jm)
        p(f"\n=== 5) ZINSESZINS {nm}, {ab}: netto {r_['netto']:,.0f} $ = {r_['netto'] / mon:,.0f} $/Monat | letzte 12 Monate {jm.iloc[-12:].sum() / 12:,.0f} $/Monat | "
          f"Konten am Ende {r_['konten']}, Funded-Groesse am Ende {V.Funded_Groesse.iloc[-1]:,.0f} $ | verloren {r_['geplatzt']}x | "
          f"400K funded ab {dat[i0 + z4].date() if z4 is not None else '-'} | 1 Mio. funded ab {dat[i0 + z1m].date() if z1m is not None else '-'}")
fl["STUFEN"] = [[("FTMO", 1)], [("FTMO", 2)], [("FTMO", 3)], [("FTMO", 4)]]
MCZ = []
rngz = np.random.default_rng(7661)
for nm, idx in (("Bloecke 2021-2026", np.arange(len(KAL) - 20)), ("Bloecke 2021-2023", np.flatnonzero(dat.year <= 2023)[:-20]), ("Bloecke 2024-2026", np.flatnonzero(dat.year >= 2024)[:-20])):
    erg = []
    for _ in range(1000):
        st_ = rngz.choice(idx, nb); tg = [TAGE[a + i] for a in st_ for i in range(20)][:tn]
        r_ = fl["flotte"](tg, kal_p, "selbst"); V_ = r_["V"]
        erg.append((r_["netto"], V_[-252:, 3].sum(), V_[-1, 2], r_["ziele"][4e5] is not None))
    e_ = np.array(erg, dtype=float)
    MCZ.append(dict(Bloecke=nm, Median_netto_24M=round(np.median(e_[:, 0])), Median_je_Monat_24M=round(np.median(e_[:, 0]) / 24), P10_je_Monat=round(np.quantile(e_[:, 0], .1) / 24),
                    P90_je_Monat=round(np.quantile(e_[:, 0], .9) / 24), Median_je_Monat_im_2_Jahr=round(np.median(e_[:, 1]) / 12), Median_Funded_am_Ende=round(np.median(e_[:, 2])),
                    Anteil_400K_erreicht=f"{100 * e_[:, 3].mean():.0f} %", Verlust_nach_24M=f"{100 * np.mean(e_[:, 0] < 0):.1f} %"))
MCZ = pd.DataFrame(MCZ)
p("\n=== 5b) ZINSESZINS Monte-Carlo 24 Monate (bis 4 Konten + Skalierung, 1.000 Pfade, streng)")
p(MCZ.to_string(index=False))

# ---------------------------------------------------------------- Excel
E24 = ABL["ab 01/2024"]
JM = E24.assign(Monat=pd.to_datetime(E24.Datum).dt.to_period("M").astype(str)).groupby("Monat").Betrag_usd.agg(
    Auszahlungen=lambda s_: (s_ > 0).sum(), Eingang=lambda s_: s_[s_ > 0].sum(), Gebuehren=lambda s_: s_[s_ < 0].sum())
mon_all = pd.period_range(pd.Timestamp(E24.Datum.iloc[0]), dat[-1], freq="M").astype(str)
JM = JM.reindex(mon_all, fill_value=0); JM["Netto"] = JM.Eingang + JM.Gebuehren; JM["Netto_kumuliert"] = JM.Netto.cumsum(); JM = JM.reset_index().rename(columns={"index": "Monat"})
EIN = pd.DataFrame([
    ("FTMO_Index_Plan_EA (US100/NAS100)", "InpRiskoModus = 0, InpRisikoProzent = 1.25, InpStartKapital = 100000", "1.250 $ je Trade; Lots = 1.250 / Stop-Abstand (EA rechnet selbst)"),
    ("FTMO_Gold_Plan_EA (XAUUSD)", "InpNeuRisiko = 0.625, InpAltRisiko = 0.625, InpStartKapital = 100000", "625 $ je Teil (ALT und NEU), bei grosser Nacht beide = 1.250 $; Stop 0,5 ATR20 (heute ~50 $/oz -> ~0,12 Lot je Teil)"),
    ("FTMO_BTC_Plan_EA (BTCUSD)", "InpRisikoProzent = 0.625", "625 $ bis zum Teil-1-Stop; Teil 2 gleiche Lots ohne Stop (braucht Hedging-Konto)"),
    ("USDJPY_Tokio_Fixing_EA (USDJPY)", "InpTage = 1, InpRisikoProzent = 1.5, InpStopProzent = 0.70", "1.500 $ bis Not-Stop 0,70 % -> ~2,1 Lots auf 100K"),
    ("Alle", "InpZeitModus = 1 (FTMO-Server GMT+2/+3)", "verschiedene Magic Numbers -> alle auf einem Konto; Kontotyp Swing"),
], columns=["EA", "Eingaben", "Bedeutung"])
ANN = pd.DataFrame([
    ("FTMO 100K 2-Step", f"Ziel 10 % / 5 %, mind. {F['min_tage']} Handelstage je Phase, Tagesgrenze {F['tag']:,.0f} $, feste Gesamtgrenze {F['gesamt']:,.0f} $, Gebuehr {F['gebuehr']:.0f} $ (mit 1. Auszahlung zurueck)"),
    ("Auszahlung", f"alle {F['takt']} Tage, wenn Gewinn > 10.000 $ Puffer: der Teil ueber dem Puffer x {F['anteil']:.0%} (Puffer bleibt stehen, Lektion 225); Scaling (90 %) NICHT gerechnet"),
    ("streng", "das volle Stop-Risiko jedes offenen Trades zaehlt gegen die Tagesgrenze (schlimmster Fall) - die echte Zahl liegt eher darueber"),
    ("Daten", "Nasdaq: echte MNQ-Kurse 2021-2026 (FTMO handelt US100-CFD, laut r759 sehr aehnlich); Gold HistData-Ticks (Zeit korrigiert) inkl. Longs bis 02:00; BTC Binance; USDJPY HistData"),
    ("Kosten", "MNQ wie Backtest, Gold 0,42 $/oz + 0,015 %/Nacht, BTC 0,08 %, USDJPY 1 Pip"),
    ("Rest am Datenende", "im echten Verlauf wird der Gewinn am Datenende so gerechnet, als waere er ausgezahlt (wie in allen frueheren FTMO-Rechnungen)"),
    ("Schwaechen", "USDJPY nur eine Datenquelle; 2021-2023 waren fuer Gold/BTC schwach, 2024-2026 sehr stark - Mittelwerte aus beiden Phasen ansehen"),
], columns=["Punkt", "Annahme"])
pfad = "berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx"
with pd.ExcelWriter(pfad) as xw:
    EIN.to_excel(xw, sheet_name="Einstellungen", index=False)
    pd.DataFrame([GES]).T.reset_index().rename(columns={"index": "Kennzahl", 0: "Wert"}).to_excel(xw, sheet_name="Kennzahlen gesamt", index=False)
    JB.to_excel(xw, sheet_name="Je Bot", index=False)
    korr.to_excel(xw, sheet_name="Korrelation")
    MC.to_excel(xw, sheet_name="Monte-Carlo", index=False)
    ABL["ab 01/2024"].to_excel(xw, sheet_name="Ablauf ab 2024", index=False)
    ABL["ab 01/2021"].to_excel(xw, sheet_name="Ablauf ab 2021", index=False)
    JM.to_excel(xw, sheet_name="Je Monat ab 2024", index=False)
    W.to_excel(xw, sheet_name="Start jede Woche", index=False)
    MCZ.to_excel(xw, sheet_name="Zinseszins Monte-Carlo", index=False)
    pd.DataFrame({f"{a} | {b}": jm.round(0) for (a, b), (V, jm) in ZZ.items()}).rename_axis("Monat").reset_index().assign(Monat=lambda d: d.Monat.astype(str)).to_excel(
        xw, sheet_name="Zinseszins je Monat", index=False)
    V, _ = ZZ[("bis 4 Konten + Skalierung", "ab 01/2024")]
    V.assign(Datum=V.index.date).round(0)[["Datum", "Konten", "Funded_Groesse", "Netto_Tag", "Kasse"]].to_excel(xw, sheet_name="Zinseszins Verlauf ab 2024", index=False)
    pd.DataFrame({"Datum": dat.date, **{k: tag_bot[k].round(2).values for k in tag_bot}, "Summe": y.round(2).values}).to_excel(xw, sheet_name="Tagesergebnisse", index=False)
    ANN.to_excel(xw, sheet_name="Annahmen", index=False)
open("nacht/r770_log.txt", "w").write("\n".join(LOG) + "\n")
p(f"\nGeschrieben: {pfad}")
