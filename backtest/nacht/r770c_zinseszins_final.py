#!/usr/bin/env python3
# r770c_zinseszins_final.py = automatische Kopie von r766b_zinseszins_linear.py (r770): USDJPY nur Monatsletzter, 3 % Risiko (3.000 $), im Tag ZUERST (chronologisch, r769). Sonst unveraendert.
# r766b: Zinseszins-Teil von r766 mit beiden Lesarten der FTMO-Skalierung (ftmo.com/en/scaling-plan, gelesen 29.11.2026: "25% boost ... every 4 months",
# Bedingungen 4 Monate, >= 10 % Gewinn, >= 2 Auszahlungen, positiver Saldo, max. 2 Mio. ueber alle Konten; ob 25 % vom Start- oder aktuellen Saldo: NICHT angegeben).
#   linear (vorsichtig): +25.000 $ je Stufe (25 % der Anfangsgroesse)  |  geometrisch (obere Grenze, wie r750): +25 % der aktuellen Groesse
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; s = open("nacht/r765_mehr_gold_usdjpy.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index("rows = []")], g)
KAL, dat, nas1, gold1, btc1, uME, tn, kal_p = (g[k] for k in ("KAL", "dat", "nas1", "gold1", "btc1", "uME", "tn", "kal_p"))
R_I, R_G, R_B, R_U = 1250, 1250, 625, 3000
TAGE = [[(u * R_U, r * R_U) for u, r in j] + [(u * R_G, r * R_G) for u, r in gg] + [(u * R_I, r * R_I) for u, r in n] + [(u * R_B, r * R_B) for u, r in b]
        for gg, n, b, j in zip(gold1, nas1, btc1, uME)]   # r770: USDJPY zuerst (laeuft nachts vor allen anderen, r769)
s750 = open("nacht/r750_skalierung_cfd.py").read(); s750 = s750[:s750.index("def pfad")]
alt = "zuw = 0.25 * k.groesse"; assert s750.count(alt) == 1
LOG = []
def p(*a):
    s_ = " ".join(str(x) for x in a); print(s_, flush=True); LOG.append(s_)
rows_pfad, rows_mc, jms = [], [], {}
for art, code in (("linear +25.000", s750.replace(alt, "zuw = 25000.0")), ("geometrisch +25 %", s750)):
    fl = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(code, fl)
    fl["ZIEL"] = 2e6
    for nm, stufen in (("1 Konto", [[("FTMO", 1)]]), ("bis 4 Konten", [[("FTMO", 1)], [("FTMO", 2)], [("FTMO", 3)], [("FTMO", 4)]])):
        fl["STUFEN"] = stufen
        for ab, i0 in (("ab 01/2021", 0), ("ab 01/2024", int(np.flatnonzero(dat.year >= 2024)[0]))):
            r_ = fl["flotte"](TAGE[i0:], list(KAL[i0:]), "selbst")
            V = pd.DataFrame(r_["V"], columns=["Kasse", "Konten", "Funded", "Netto_Tag"], index=dat[i0:]); jm = V.Netto_Tag.groupby(V.index.to_period("M")).sum()
            mon = (KAL[-1] - KAL[i0]) / 30.44; z4 = r_["ziele"][4e5]
            jms[f"{art} | {nm} | {ab}"] = jm
            rows_pfad.append(dict(Skalierung=art, Konten=nm, Start=ab, Netto=round(r_["netto"]), Netto_je_Monat=round(r_["netto"] / mon), letzte_12_Monate_je_Monat=round(jm.iloc[-12:].sum() / 12),
                                  Funded_am_Ende=round(V.Funded.iloc[-1]), Konten_am_Ende=r_["konten"], verloren=r_["geplatzt"], ab_400K_funded=str(dat[i0 + z4].date()) if z4 is not None else "-"))
    fl["STUFEN"] = [[("FTMO", 1)], [("FTMO", 2)], [("FTMO", 3)], [("FTMO", 4)]]
    rng = np.random.default_rng(7662); nb = int(np.ceil(tn / 20))
    for bl, idx in (("2021-2026", np.arange(len(KAL) - 20)), ("2021-2023", np.flatnonzero(dat.year <= 2023)[:-20]), ("2024-2026", np.flatnonzero(dat.year >= 2024)[:-20])):
        e_ = []
        for _ in range(1000):
            st_ = rng.choice(idx, nb); r_ = fl["flotte"]([TAGE[a + i] for a in st_ for i in range(20)][:tn], kal_p, "selbst"); V_ = r_["V"]
            e_.append((r_["netto"], V_[:252, 3].sum(), V_[252:, 3].sum(), V_[-1, 2], r_["ziele"][4e5] is not None))
        e_ = np.array(e_, dtype=float)
        rows_mc.append(dict(Skalierung=art, Bloecke=bl, Median_je_Monat_Jahr1=round(np.median(e_[:, 1]) / 12), Median_je_Monat_Jahr2=round(np.median(e_[:, 2]) / 12),
                            Median_je_Monat_24M=round(np.median(e_[:, 0]) / 24), P10_je_Monat_24M=round(np.quantile(e_[:, 0], .1) / 24), P90_je_Monat_24M=round(np.quantile(e_[:, 0], .9) / 24),
                            Median_Funded_nach_24M=round(np.median(e_[:, 3])), Anteil_400K_funded=f"{100 * e_[:, 4].mean():.0f} %", Verlust_nach_24M=f"{100 * np.mean(e_[:, 0] < 0):.1f} %"))
P = pd.DataFrame(rows_pfad); M = pd.DataFrame(rows_mc); pd.set_option("display.width", 260)
p("Echter Verlauf (streng, alle Bots, Auszahlungen in weitere Konten bis 4, FTMO-Skalierung):"); p(P.to_string(index=False))
p("\nMonte-Carlo 24 Monate (1.000 Pfade, streng, bis 4 Konten + Skalierung):"); p(M.to_string(index=False))
pfad = "berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx"
with pd.ExcelWriter(pfad, mode="a", if_sheet_exists="replace") as xw:
    P.to_excel(xw, sheet_name="Zinseszins echter Verlauf", index=False)
    M.to_excel(xw, sheet_name="Zinseszins Monte-Carlo", index=False)
    pd.DataFrame({k: v.round(0) for k, v in jms.items()}).rename_axis("Monat").reset_index().assign(Monat=lambda d: d.Monat.astype(str)).to_excel(xw, sheet_name="Zinseszins je Monat", index=False)
open("nacht/r770c_log.txt", "w").write("\n".join(LOG) + "\n")
