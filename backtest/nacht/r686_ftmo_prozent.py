# r686: Nutzer: "Lots basierend auf unserem Kontostand erhoehen, also fester prozentualer Einsatz" -> FTMO 100K 2-Step (Regeln r684) mit dynamischer Groesse:
#  (a) KONTO:  Groesse = m x Kontostand / 100.000   (Prozent vom Kontostand; nach jeder Auszahlung wieder 100.000)
#  (b) PUFFER: Groesse = m x (Kontostand - 90.000) / 10.000  (Prozent vom Abstand zur 10-%-Grenze; nah an der Grenze kleiner)
# m = 1 entspricht dem jetzigen Einsatz (7 MNQ + Gold 0,2+0,2) bei 100.000 bzw. vollem Puffer. Vergleich: fester Einsatz (r685).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m84 = {"__name__": "modul"}; exec(open("nacht/r684_ftmo.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m84); F, mnq_tage, kombi = m84["F"], m84["mnq_tage"], m84["kombi"]


def ftmo_dyn(tage, kal, pess, modus, m):
    st = dict(gekauft=1, p1=0, p2=0, platzt_p1=0, platzt_p2=0, platzt_funded=0, ausz=0, ausz_usd=0.0, erstattet=0.0, groesse=[])
    ph = 1; bal = F["start"]; ntage = 0; letzte = None; erst = True; boden_ges = F["start"] - F["gesamt"]
    for n_, tg in enumerate(tage):
        if not tg: continue
        start_tag = bal; bruch = False; ntage += 1
        if ph == 3 and letzte is None: letzte = kal[n_]
        for u, rk in tg:
            s = m * (bal / F["start"] if modus == "konto" else max(bal - boden_ges, 0.0) / F["gesamt"]); st["groesse"].append(s)
            boden = max(boden_ges, start_tag - F["tag"])
            if pess and bal - rk * s < boden: bruch = True; break
            bal += u * s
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
    BASIS = {"letzte 2 Jahre": (m6["KAL"], {"F5": m6["kandidaten2"](m6["P5"]), "V2": m6["kandidaten2"](m6["P5"], a_rangestop=2.0)}),
             "6 Jahre seit 2021": (KAL2, {"F5": F5m, "V2": V2m})}
    rows = []; rng = np.random.default_rng(686)
    for bn, (kal, BOT) in BASIS.items():
        for bot in ("F5", "V2"):
            tg = kombi(kal, mnq_tage(BOT[bot], 7, kal), G, 2, 2)
            for modus in ("konto", "puffer"):
                for m in ((1.0, 1.25, 1.5) if modus == "konto" else (1.0, 1.5, 2.0, 2.5)):
                    for pess in (True, False):
                        st = ftmo_dyn(tg, list(kal), pess, modus, m); res = []
                        for _ in range(2000):
                            starts = rng.integers(0, len(tg) - 20, 13); pfad = [tg[s + i] for s in starts for i in range(20)][:252]
                            s2 = ftmo_dyn(pfad, [int(i * 365 / 252) for i in range(252)], pess, modus, m)
                            res.append((s2["ausz"], s2["gekauft"], s2["platzt_funded"], s2["netto"]))
                        R = np.array(res); q = lambda c, p: int(np.quantile(R[:, c], p))
                        rows.append(dict(Grundlage=bn, Bot=bot, Art="Prozent vom Kontostand" if modus == "konto" else "Prozent vom Puffer", m=m, Rechnung="streng" if pess else "mild",
                                         Groesse_min_max=f"{min(st['groesse']):.2f}-{max(st['groesse']):.2f}", Ist_Challenges=st["gekauft"], Ist_Auszahlungen=st["ausz"],
                                         Ist_Netto=round(st["netto"]), MC_Auszahlungen=q(0, .5), MC_Challenges=q(1, .5), MC_Netto=q(3, .5), MC_Netto_5=q(3, .05),
                                         MC_Netto_95=q(3, .95), MC_Verlust_Jahre=f"{100 * np.mean(R[:, 3] < 0):.0f} %"))
                    print(f"  {bn} {bot} {modus} x{m} fertig", flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r686_ftmo_prozent.csv", index=False)
    print(R[R.Rechnung == "streng"].drop(columns=["Rechnung"]).to_string(index=False))
    print("\n(mild):"); print(R[R.Rechnung == "mild"][["Grundlage", "Bot", "Art", "m", "Ist_Auszahlungen", "Ist_Netto", "MC_Netto", "MC_Verlust_Jahre"]].to_string(index=False))
