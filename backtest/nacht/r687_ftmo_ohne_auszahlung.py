# r687: Nutzer: "wir muessen nicht auszahlen, man kann es statisch weiterfuehren" -> FTMO 100K 2-Step (Regeln r684), FTMO-Konto OHNE laufende Auszahlungen:
# Gewinn bleibt im Konto, Gesamtgrenze fest bei 90.000 (Puffer waechst), Tagesgrenze fest 5.000 $ (5 % vom STARTkapital). Bruch = ganzer angesammelter Gewinn weg,
# neue Challenge. Am Ende des Zeitraums wird einmal ausgezahlt (80 % des Gewinns + Gebuehr zurueck). Groesse: fest (x m) oder Prozent vom Kontostand (m x Konto/100.000).
# Vergleich: Auszahlung alle 14 Tage (r684/r686). Monte-Carlo 12 und 24 Monate aus 20-Tage-Bloecken, Grundlage 2021-26 und letzte 2 Jahre.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m86 = {"__name__": "modul"}; exec(open("nacht/r686_ftmo_prozent.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m86)
F, mnq_tage, kombi, ftmo_dyn = m86["F"], m86["mnq_tage"], m86["kombi"], m86["ftmo_dyn"]; ftmo14 = m86["m84"]["ftmo"]


def ftmo_ohne(tage, pess, modus, m):
    st = dict(gekauft=1, platzt_funded=0, platzt_challenge=0, verloren_gewinn=0.0, max_konto=F["start"])
    ph = 1; bal = F["start"]; ntage = 0; boden_ges = F["start"] - F["gesamt"]
    for tg in tage:
        if not tg: continue
        start_tag = bal; bruch = False; ntage += 1
        for u, rk in tg:
            s = m * (bal / F["start"] if (modus == "prozent" and ph == 3) else 1.0)
            boden = max(boden_ges, start_tag - F["tag"])
            if pess and bal - rk * s < boden: bruch = True; break
            bal += u * s
            if bal < boden: bruch = True; break
        if bruch:
            if ph == 3: st["platzt_funded"] += 1; st["verloren_gewinn"] += max(start_tag - F["start"], 0.0)
            else: st["platzt_challenge"] += 1
            st["gekauft"] += 1; ph = 1; bal = F["start"]; ntage = 0; continue
        if ph == 1 and bal - F["start"] >= F["ziel1"] and ntage >= F["min_tage"]: ph = 2; bal = F["start"]; ntage = 0
        elif ph == 2 and bal - F["start"] >= F["ziel2"] and ntage >= F["min_tage"]: ph = 3; bal = F["start"]; ntage = 0
        if ph == 3: st["max_konto"] = max(st["max_konto"], bal)
    gewinn = max(bal - F["start"], 0.0) if ph == 3 else 0.0
    st["konto_ende"] = bal if ph == 3 else np.nan
    st["netto"] = F["anteil"] * gewinn + (F["gebuehr"] if gewinn > 0 else 0.0) - st["gekauft"] * F["gebuehr"]; return st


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
    rows = []; rng = np.random.default_rng(687)
    for bn, (kal, BOT) in BASIS.items():
        for bot in ("F5", "V2"):
            tg = kombi(kal, mnq_tage(BOT[bot], 7, kal), G, 2, 2)
            for monate, tage_n in ((12, 252), (24, 504)):
                pfade = []
                for _ in range(2000):
                    starts = rng.integers(0, len(tg) - 20, int(np.ceil(tage_n / 20))); pfade.append([tg[s + i] for s in starts for i in range(20)][:tage_n])
                kal_p = [int(i * 365 / 252) for i in range(tage_n)]
                for art, modus, m in (("alle 14 Tage auszahlen, fest", "fest14", 1.0), ("alle 14 Tage auszahlen, fest", "fest14", 1.25),
                                      ("ohne Auszahlung, fest", "fest", 1.0), ("ohne Auszahlung, fest", "fest", 1.25),
                                      ("ohne Auszahlung, Prozent vom Konto", "prozent", 1.0), ("ohne Auszahlung, Prozent vom Konto", "prozent", 1.25)):
                    for pess in (True, False):
                        if modus == "fest14":                                                  # Vergleich: Auszahlung alle 14 Tage (r684-Motor), feste Groesse x m
                            res = []
                            for p in pfade:
                                s = ftmo14([[(u * m, rk * m) for u, rk in d] for d in p], kal_p, pess); res.append((s["netto"], s["platzt_funded"], np.nan, 0.0))
                            R = np.array(res)
                        else:
                            R = np.array([(s["netto"], s["platzt_funded"], s["konto_ende"], s["verloren_gewinn"]) for s in (ftmo_ohne(p, pess, modus, m) for p in pfade)])
                        rows.append(dict(Grundlage=bn, Bot=bot, Monate=monate, Art=art, Einsatz=f"x{m}", Rechnung="streng" if pess else "mild",
                                         Netto_Median=int(np.median(R[:, 0])), Netto_5=int(np.quantile(R[:, 0], .05)), Netto_95=int(np.quantile(R[:, 0], .95)),
                                         Verlust=f"{100 * np.mean(R[:, 0] < 0):.0f} %", FTMO_Konto_geplatzt=f"{100 * np.mean(R[:, 1] > 0):.0f} %",
                                         Konto_Ende_Median=(int(np.nanmedian(R[:, 2])) if np.isfinite(R[:, 2]).any() else None),
                                         verlorener_Gewinn_Mittel=int(np.mean(R[:, 3]))))
            print(f"  {bn} {bot} fertig", flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r687_ftmo_ohne_auszahlung.csv", index=False)
    for pn in ("streng", "mild"):
        print(f"\n({pn})"); print(R[R.Rechnung == pn].drop(columns=["Rechnung"]).to_string(index=False))
