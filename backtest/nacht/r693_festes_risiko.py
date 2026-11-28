# r693: Nutzer: "kalkuliere mal alles mit festem Risiko statt mit festen Lots" -> MNQ (F5/V2) + Gold ALT+NEU auf FTMO 100K 2-Step (feste 10 % + 5.000 $ Tagesgrenze,
# Auszahlung alle 14 Tage mit 10.000 $ Puffer). Jeder Trade riskiert R $ (Lots aus der Stopweite): Ergebnis = (Ergebnis/Risiko) x R. Gold: ALT+NEU-Tage R, nur-ALT-Tage R/2.
# Welche MNQ-Trades genommen werden (eine Position, Tagessperre), wird wie bisher bei 7 MNQ entschieden. Vergleich: feste Lots x1 / x1,25. Monte-Carlo 12/24 Monate.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m88 = {"__name__": "modul"}; exec(open("nacht/r688_ftmo_puffer.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m88)
ftmo_p, mnq_tage, kombi = m88["ftmo_p"], m88["mnq_tage"], m88["kombi"]


def risiko_tage(kal, mnq, G, R):
    out = []
    for n_, t in enumerate(kal):
        L = []
        if int(t) in G.index:
            g = G.loc[int(t)]
            if g.q > 0.5: rg = R if g.q > 0.75 else R / 2; L.append((float(g.mit / g.risiko) * rg, rg))
        out.append(L + [(u / rk * R, R) for u, rk in mnq[n_]])
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
    G = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag").set_index("tag")
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    Dmin = m67["lade"]("daten/mnq_1m_db.parquet")
    F5m, tj = m67["trades"](Dmin, m67["F5"], (2021, 2026), False); V2m, _ = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
    KAL2 = np.array(sorted(set(int(t) for t in np.unique(Dmin["TAG"][Dmin["MI"] == 600]) if 2021 <= tj.get(t, 0) <= 2026)))
    BASIS = {"letzte 2 Jahre": (m6["KAL"], {"F5": m6["kandidaten2"](m6["P5"]), "V2": m6["kandidaten2"](m6["P5"], a_rangestop=2.0)}),
             "6 Jahre seit 2021": (KAL2, {"F5": F5m, "V2": V2m})}
    rows = []; rng = np.random.default_rng(693)
    for bn, (kal, BOT) in BASIS.items():
        for bot in ("F5", "V2"):
            mnq = mnq_tage(BOT[bot], 7, kal)
            VAR = [(f"festes Risiko {R:,} $".replace(",", "."), risiko_tage(kal, mnq, G, R)) for R in (1000, 1250, 1500, 2000, 2500)]
            VAR += [(f"feste Lots x{f}", [[(u * f, rk * f) for u, rk in d] for d in kombi(kal, mnq, G, 2, 2)]) for f in (1.0, 1.25)]
            for monate, tn in ((12, 252), (24, 504)):
                starts = [rng.integers(0, len(kal) - 20, int(np.ceil(tn / 20))) for _ in range(2000)]; kal_p = [int(i * 365 / 252) for i in range(tn)]
                for nm, tg in VAR:
                    for pess in (True, False):
                        ist = ftmo_p(tg, list(kal), pess, 10000) if monate == 12 else None
                        A = np.array([(s["netto"], s["platzt_funded"], s["ausz"], s["gekauft"]) for s in
                                      (ftmo_p([tg[a + i] for a in st_ for i in range(20)][:tn], kal_p, pess, 10000) for st_ in starts)])
                        rows.append(dict(Grundlage=bn, Bot=bot, Monate=monate, Einsatz=nm, Rechnung="streng" if pess else "mild",
                                         Ist_Netto=(round(ist["netto"]) if ist else None), Ist_Auszahlungen=(ist["ausz"] if ist else None), Ist_Challenges=(ist["gekauft"] if ist else None),
                                         MC_je_Monat=int(np.median(A[:, 0]) / monate), MC_je_Monat_5=int(np.quantile(A[:, 0], .05) / monate), MC_je_Monat_95=int(np.quantile(A[:, 0], .95) / monate),
                                         MC_Auszahlungen=int(np.median(A[:, 2])), MC_Challenges=int(np.median(A[:, 3])), Konto_geplatzt=f"{100 * np.mean(A[:, 1] > 0):.0f} %",
                                         Verlust=f"{100 * np.mean(A[:, 0] < 0):.0f} %"))
            print(f"  {bn} {bot} fertig", flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r693_festes_risiko.csv", index=False)
    for pn in ("streng", "mild"):
        print(f"\n({pn}, 24 Monate)"); print(R[(R.Rechnung == pn) & (R.Monate == 24)].drop(columns=["Rechnung", "Monate", "Ist_Netto", "Ist_Auszahlungen", "Ist_Challenges"]).to_string(index=False))
    print("\n(tatsaechlicher Ablauf je Grundlage, streng)"); print(R[(R.Rechnung == "streng") & (R.Monate == 12)][["Grundlage", "Bot", "Einsatz", "Ist_Netto", "Ist_Auszahlungen", "Ist_Challenges"]].to_string(index=False))
