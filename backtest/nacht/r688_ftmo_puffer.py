# r688: Nutzer: "was, wenn du beim Auszahlen genug Puffer laesst?" -> FTMO 100K 2-Step (Regeln r684) mit Teilauszahlung (FTMO-Rollover laut FAQ moeglich):
# alle 14 Tage nur den Teil ueber 100.000 + P auszahlen (80 %), P bleibt als Puffer im Konto; am Ende des Zeitraums Rest auszahlen. P in {0, 5k, 10k, 20k, nie}.
# Feste Lots x1 / x1,25 / x1,5 (7 MNQ + Gold 0,2+0,2 bei x1). Monte-Carlo 12/24 Monate aus 20-Tage-Bloecken.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m84 = {"__name__": "modul"}; exec(open("nacht/r684_ftmo.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m84); F, mnq_tage, kombi = m84["F"], m84["mnq_tage"], m84["kombi"]


def ftmo_p(tage, kal, pess, P):
    st = dict(gekauft=1, platzt_funded=0, ausz=0, ausz_usd=0.0, erstattet=0.0, verloren=0.0)
    ph = 1; bal = F["start"]; ntage = 0; letzte = None; erst = True; boden_ges = F["start"] - F["gesamt"]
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
            if ph == 3: st["platzt_funded"] += 1; st["verloren"] += max(start_tag - F["start"], 0.0)
            st["gekauft"] += 1; ph = 1; bal = F["start"]; ntage = 0; letzte = None; erst = True; continue
        if ph == 1 and bal - F["start"] >= F["ziel1"] and ntage >= F["min_tage"]: ph = 2; bal = F["start"]; ntage = 0
        elif ph == 2 and bal - F["start"] >= F["ziel2"] and ntage >= F["min_tage"]: ph = 3; bal = F["start"]; ntage = 0; letzte = None; erst = True
        elif ph == 3 and P is not None and kal[n_] - letzte >= F["takt"] and bal > F["start"] + P:
            x = bal - F["start"] - P; st["ausz"] += 1; st["ausz_usd"] += F["anteil"] * x; bal -= x; letzte = kal[n_]
            if erst: st["erstattet"] += F["gebuehr"]; erst = False
    if ph == 3 and bal > F["start"]:                                                     # am Ende Rest auszahlen
        st["ausz_usd"] += F["anteil"] * (bal - F["start"]); st["ausz"] += 1
        if erst: st["erstattet"] += F["gebuehr"]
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
    BASIS = {"letzte 2 Jahre": (m6["KAL"], {"F5": m6["kandidaten2"](m6["P5"]), "V2": m6["kandidaten2"](m6["P5"], a_rangestop=2.0)}),
             "6 Jahre seit 2021": (KAL2, {"F5": F5m, "V2": V2m})}
    rows = []; rng = np.random.default_rng(688)
    for bn, (kal, BOT) in BASIS.items():
        for bot in ("F5", "V2"):
            tg0 = kombi(kal, mnq_tage(BOT[bot], 7, kal), G, 2, 2)
            for monate, tn in ((12, 252), (24, 504)):
                starts_all = [rng.integers(0, len(tg0) - 20, int(np.ceil(tn / 20))) for _ in range(2000)]; kal_p = [int(i * 365 / 252) for i in range(tn)]
                for m in (1.0, 1.25, 1.5):
                    tg = [[(u * m, rk * m) for u, rk in d] for d in tg0]; pfade = [[tg[s + i] for s in st_ for i in range(20)][:tn] for st_ in starts_all]
                    for P in (0, 5000, 10000, 20000, None):
                        for pess in (True, False):
                            R = np.array([(s["netto"], s["platzt_funded"], s["verloren"], s["ausz"]) for s in (ftmo_p(p, kal_p, pess, P) for p in pfade)])
                            rows.append(dict(Grundlage=bn, Bot=bot, Monate=monate, Einsatz=f"x{m}", Puffer=("nie auszahlen" if P is None else f"{P:,} $".replace(",", ".")),
                                             Rechnung="streng" if pess else "mild", Netto_Median=int(np.median(R[:, 0])), Netto_5=int(np.quantile(R[:, 0], .05)),
                                             Netto_95=int(np.quantile(R[:, 0], .95)), Verlust=f"{100 * np.mean(R[:, 0] < 0):.0f} %",
                                             Konto_geplatzt=f"{100 * np.mean(R[:, 1] > 0):.0f} %", Gewinn_verloren_Mittel=int(R[:, 2].mean()), Auszahlungen_Median=int(np.median(R[:, 3]))))
            print(f"  {bn} {bot} fertig", flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r688_ftmo_puffer.csv", index=False)
    for pn in ("streng", "mild"):
        print(f"\n({pn}, 24 Monate)"); print(R[(R.Rechnung == pn) & (R.Monate == 24)].drop(columns=["Rechnung", "Monate"]).to_string(index=False))
