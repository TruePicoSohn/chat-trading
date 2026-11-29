#!/usr/bin/env python3
# r763: Risiko je Bot (Nasdaq V2 / Gold ALT+NEU mit Longs bis 02:00 / BTC US-Vormittag) auf FTMO 100K 2-Step - genau nach r763_vorab.json (Commit db49493).
# Auswahl auf Monte-Carlo-Pfaden aus 2021-2023, Pruefung einmal auf Pfaden aus 2024-2026 + echter Verlauf ab 01/2024.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd

LOG = []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)


N = {"__name__": "modul"}; src = open("nacht/r748b_ftmo_krypto_klein.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index('VAR = {"A ')], N)
KAL, tage, G2, ftmo_p, S, pos, T0, wb = N["KAL"], N["tage"], N["G2"], N["ftmo_p"], N["S"], N["pos"], N["T0"], N["wb"]


def finde(d, name, tiefe=0):
    if name in d:
        return d[name]
    if tiefe < 4:
        for v in list(d.values()):
            if isinstance(v, dict):
                x = finde(v, name, tiefe + 1)
                if x is not None:
                    return x
    return None


risiko_tage = finde(N, "risiko_tage")
# Einheits-Reihen (R = 1), Reihenfolge je Tag wie r748b: Gold, Nasdaq, BTC
nas1 = tage(1, None)
gold1 = risiko_tage(KAL, [[] for _ in KAL], G2, 1)
btc1 = [[] for _ in KAL]
for q, b in zip(pos, S["BTC Vormittag"].values):
    if b != 0:
        btc1[q].append((b / 0.5, wb))
p("r763 - Risiko je Bot auf FTMO 100K (Vorab r763_vorab.json, Commit db49493)")
dat = T0 + pd.to_timedelta(KAL, unit="D")
p(f"Tage {len(KAL)} ({dat[0].date()} - {dat[-1].date()}); Trades: Nasdaq {sum(len(x) for x in nas1)}, Gold {sum(len(x) for x in gold1)}, BTC {sum(len(x) for x in btc1)}")
for nm, ser in (("Nasdaq", nas1), ("Gold", gold1), ("BTC", btc1)):
    y = pd.Series([sum(u for u, _ in d) for d in ser], index=dat)
    p(f"   {nm}: Summe R 2021-23 {y[y.index.year <= 2023].sum():+.1f} | 2024-26 {y[y.index.year >= 2024].sum():+.1f}")


def kombi(RI, RG, RB):
    return [[(u * RG, r * RG) for u, r in g] + [(u * RI, r * RI) for u, r in n] + [(u * RB, r * RB) for u, r in b]
            for g, n, b in zip(gold1, nas1, btc1)]


tn = 504; kal_p = [int(i * 365 / 252) for i in range(tn)]
jahr = dat.year.values
iL = np.flatnonzero(jahr <= 2023); iP = np.flatnonzero(jahr >= 2024)
rng = np.random.default_rng(763)
nb = int(np.ceil(tn / 20))
stL = [rng.choice(iL[iL <= iL[-1] - 19], nb) for _ in range(2000)]
stP = [rng.choice(iP[iP <= iP[-1] - 19], nb) for _ in range(2000)]


def mc(tg, starts):
    A = np.array([(s["netto"], s["platzt_funded"], s["gekauft"], s["ausz"]) for s in
                  (ftmo_p([tg[a + i] for a in st_ for i in range(20)][:tn], kal_p, True, 10000) for st_ in starts)])
    return dict(median=np.median(A[:, 0]) / 24, p5=np.quantile(A[:, 0], .05) / 24, verlust=100 * np.mean(A[:, 0] < 0),
                geplatzt=100 * np.mean(A[:, 1] > 0), challenges=np.median(A[:, 2]))


RI_ = (750, 1000, 1250, 1500, 1750, 2000); RG_ = (0, 625, 1250, 1875, 2500); RB_ = (0, 312, 625, 1000)
zeilen = []
for RI in RI_:
    for RG in RG_:
        for RB in RB_:
            m = mc(kombi(RI, RG, RB), stL)
            zeilen.append(dict(RI=RI, RG=RG, RB=RB, **m))
L = pd.DataFrame(zeilen)
plan = L[(L.RI == 1250) & (L.RG == 1250) & (L.RB == 625)].iloc[0]
p("\nLERNEN (Pfade aus 2021-2023, streng) - beste 12 nach Median mit Verlust <= 10 %:")
ok = L[L.verlust <= 10].sort_values("median", ascending=False)
p(ok.head(12).round(1).to_string(index=False))
p(f"\nHeutiger Plan 1250/1250/625 im Lernen: Median {plan['median']:,.0f} $/Monat, Verlust {plan.verlust:.1f} %, geplatzt {plan.geplatzt:.1f} %")
best = ok.iloc[0]
p(f"GEWAEHLT (Lernen): Nasdaq {best.RI:.0f} / Gold {best.RG:.0f} / BTC {best.RB:.0f} -> Median {best['median']:,.0f} $/Monat, Verlust {best.verlust:.1f} %, geplatzt {best.geplatzt:.1f} %")
p("\nZusatz (nur Info): Lernen je Bot allein beim Plan-Einsatz:")
for nm, (a, b, c) in (("nur Nasdaq 1250", (1250, 0, 0)), ("nur Gold 1250", (0, 1250, 0)), ("nur BTC 625", (0, 0, 625))):
    r = L[(L.RI == a) & (L.RG == b) & (L.RB == c)]
    if len(r):
        p(f"   {nm}: Median {r.iloc[0]['median']:,.0f} $/Monat")

# ---------------------------------------------------------------- Pruefen
p("\nPRUEFEN (Pfade NUR aus 2024-2026, streng):")
res = {}
for nm, (a, b, c) in (("heutiger Plan 1250/1250/625", (1250, 1250, 625)), (f"gewaehlt {best.RI:.0f}/{best.RG:.0f}/{best.RB:.0f}", (int(best.RI), int(best.RG), int(best.RB)))):
    tg = kombi(a, b, c)
    m = mc(tg, stP)
    ist = ftmo_p(tg[iP[0]:], list(KAL[iP[0]:]), True, 10000); mon = (KAL[-1] - KAL[iP[0]]) / 30.44
    res[nm] = m
    p(f"   {nm:30s} Median {m['median']:7,.0f} $/Monat | P5 {m['p5']:7,.0f} | Verlust {m['verlust']:4.1f} % | geplatzt {m['geplatzt']:4.1f} % | Challenges {m['challenges']:.0f} | "
      f"echter Verlauf ab 01/2024: {ist['netto'] / mon:,.0f} $/Monat ({ist['ausz']} Auszahlungen, {ist['gekauft']} Challenges)")
k = list(res)
a_, b_ = res[k[0]], res[k[1]]
wechsel = (b_["median"] > a_["median"]) and (b_["verlust"] <= 10) and (b_["geplatzt"] <= a_["geplatzt"] + 5)
p(f"\n>>> {'WECHSEL zur gewaehlten Verteilung' if wechsel else 'KEIN Wechsel - heutiger Plan bleibt'} (Vorab-Regel)")

# Info: ganze Flaeche im Pruefen fuer die Nachbarn der Auswahl (nur Offenlegung)
p("\nInfo (nicht zur Auswahl): Pruefen fuer einige Nachbarn")
for a, b, c in ((1000, 1250, 625), (1500, 1250, 625), (1250, 625, 625), (1250, 1875, 625), (1250, 1250, 0), (1250, 1250, 1000), (1500, 1875, 312)):
    m = mc(kombi(a, b, c), stP)
    p(f"   {a}/{b}/{c}: Median {m['median']:7,.0f} | Verlust {m['verlust']:4.1f} % | geplatzt {m['geplatzt']:4.1f} %")
L.to_csv("nacht/r763_lernen_flaeche.csv", index=False)
open("nacht/r763_log.txt", "w").write("\n".join(LOG) + "\n")
