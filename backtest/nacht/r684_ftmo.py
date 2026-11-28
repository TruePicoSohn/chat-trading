# r684: Nutzer: "Kalkulation neu mit FTMO 100K 2-Step, Einsatz bleibt gleich" (7 MNQ = NAS100-CFD 14 $/Pkt, Gold NEU 0,2 + ALT 0,2 Lot = 2+2 MGC).
# FTMO 2-Step (laut Quellen 2026, vor echtem Einsatz offiziell pruefen): Phase 1 Ziel +10 %, Phase 2 Ziel +5 %, je mind. 4 Handelstage; Tagesverlust max. 5 %
# vom Tagesstart-Kontostand (Tag = 18:00 NY ~ Mitternacht MEZ), Gesamtverlust max. 10 % statisch (Equity >= 90.000). FTMO-Konto: Auszahlung alle 14 Tage,
# 80 % des Gewinns ueber 100.000, Gebuehr (~590 $ / 540 EUR) mit der ersten Auszahlung zurueck; nach Bruch neue Challenge. Ohne Skalierungsplan.
# Gleiche Trades wie r683 (MNQ F5/V2 + Gold ALT+NEU), tatsaechlicher Ablauf + Monte-Carlo (3.000 Jahre aus 20-Tage-Bloecken).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m83 = {"__name__": "modul"}; exec(open("nacht/r683_mc_mnq_gold.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m83); mnq_tage, kombi = m83["mnq_tage"], m83["kombi"]
F = dict(start=100000.0, ziel1=10000.0, ziel2=5000.0, tag=5000.0, gesamt=10000.0, min_tage=4, gebuehr=590.0, anteil=0.8, takt=14)


def ftmo(tage, kal, pess):
    """tage: je Handelstag Liste (usd, risiko); kal: Kalendertag je Handelstag (fuer den 14-Tage-Takt)."""
    st = dict(gekauft=1, p1=0, p2=0, platzt_p1=0, platzt_p2=0, platzt_funded=0, ausz=0, ausz_usd=0.0, erstattet=0.0)
    ph = 1; bal = F["start"]; ntage = 0; letzte = None; erst = True
    for n_, tg in enumerate(tage):
        if not tg: continue
        start_tag = bal; bruch = False; ntage += 1
        if ph == 3 and letzte is None: letzte = kal[n_]
        for u, rk in tg:
            boden = max(F["start"] - F["gesamt"], start_tag - F["tag"])
            if pess and bal - rk < boden: bruch = True; break
            bal += u
            if bal < boden: bruch = True; break
        if bruch:
            st[{1: "platzt_p1", 2: "platzt_p2", 3: "platzt_funded"}[ph]] += 1; st["gekauft"] += 1
            ph = 1; bal = F["start"]; ntage = 0; letzte = None; erst = True; continue
        if ph == 1 and bal - F["start"] >= F["ziel1"] and ntage >= F["min_tage"]: st["p1"] += 1; ph = 2; bal = F["start"]; ntage = 0
        elif ph == 2 and bal - F["start"] >= F["ziel2"] and ntage >= F["min_tage"]: st["p2"] += 1; ph = 3; bal = F["start"]; ntage = 0; letzte = None; erst = True
        elif ph == 3 and kal[n_] - letzte >= F["takt"] and bal > F["start"]:
            st["ausz"] += 1; st["ausz_usd"] += F["anteil"] * (bal - F["start"]); bal = F["start"]; letzte = kal[n_]
            if erst: st["erstattet"] += F["gebuehr"]; erst = False
    st["netto"] = st["ausz_usd"] + st["erstattet"] - st["gekauft"] * F["gebuehr"]; return st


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
    BASIS = {"letzte 2 Jahre (Ticks)": (m6["KAL"], {"F5": m6["kandidaten2"](m6["P5"]), "V2": m6["kandidaten2"](m6["P5"], a_rangestop=2.0)}),
             "6 Jahre seit 2021": (KAL2, {"F5": F5m, "V2": V2m})}
    rows_ist = []; rows_mc = []; rng = np.random.default_rng(684)
    for bn, (kal, BOT) in BASIS.items():
        for bot in ("F5", "V2"):
            tg = kombi(kal, mnq_tage(BOT[bot], 7, kal), G, 2, 2); nm = f"{bot} 7 MNQ + Gold 0,2+0,2"
            for pess in (True, False):
                pn = "streng" if pess else "mild"; st = ftmo(tg, list(kal), pess)
                rows_ist.append(dict(Zeitraum=bn, Bot=nm, Rechnung=pn, Challenges=st["gekauft"], Phase1_bestanden=st["p1"], Phase2_bestanden=st["p2"],
                                     geplatzt_P1=st["platzt_p1"], geplatzt_P2=st["platzt_p2"], geplatzt_FTMO_Konto=st["platzt_funded"], Auszahlungen=st["ausz"],
                                     Ausgezahlt=round(st["ausz_usd"]), Netto=round(st["netto"])))
                res = []
                for _ in range(3000):
                    starts = rng.integers(0, len(tg) - 20, 13); pfad = [tg[s + i] for s in starts for i in range(20)][:252]
                    s2 = ftmo(pfad, [int(i * 365 / 252) for i in range(252)], pess)
                    res.append((s2["ausz"], s2["ausz_usd"], s2["gekauft"], s2["p1"], s2["p2"], s2["platzt_p1"] + s2["platzt_p2"], s2["platzt_funded"], s2["netto"]))
                R = np.array(res); q = lambda c, p: int(np.quantile(R[:, c], p))
                rows_mc.append(dict(Zeitraum=bn, Bot=nm, Rechnung=pn, Auszahlungen=q(0, .5), Auszahlungen_5_95=f"{q(0, .05)}-{q(0, .95)}", Ausgezahlt=q(1, .5),
                                    Challenges=q(2, .5), Phase1=q(3, .5), Phase2=q(4, .5), geplatzt_Challenge=q(5, .5), geplatzt_FTMO_Konto=q(6, .5),
                                    Netto=q(7, .5), Netto_5=q(7, .05), Netto_95=q(7, .95), Verlust_Jahre=f"{100 * np.mean(R[:, 7] < 0):.0f} %"))
            print(f"  {bn} {nm} fertig", flush=True)
    I = pd.DataFrame(rows_ist); M = pd.DataFrame(rows_mc); I.to_csv("nacht/r684_ftmo_ist.csv", index=False); M.to_csv("nacht/r684_ftmo_montecarlo.csv", index=False)
    print("\nTATSAECHLICHER ABLAUF FTMO 100K 2-Step:"); print(I.to_string(index=False)); print("\nMONTE-CARLO je 12 Monate (3.000 Laeufe, Median):"); print(M.to_string(index=False))
