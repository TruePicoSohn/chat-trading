# r685: Nutzer: "was ist, wenn wir das Risiko prozentual erhoehen wegen statischem Drawdown?" -> FTMO 100K 2-Step (Regeln wie r684) mit Einsatz x m
# (MNQ 7 x m = NAS100 14 x m $/Pkt, Tagessperre 600 x 7m/3; Gold NEU + ALT je 0,2 x m Lot). Tatsaechlicher Ablauf + Monte-Carlo je Faktor.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m84 = {"__name__": "modul"}; exec(open("nacht/r684_ftmo.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m84); ftmo, mnq_tage, kombi = m84["ftmo"], m84["mnq_tage"], m84["kombi"]
FAKTOREN = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0)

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
    rows = []; rng = np.random.default_rng(685)
    for bn, (kal, BOT) in BASIS.items():
        for bot in ("F5", "V2"):
            for f in FAKTOREN:
                tg = kombi(kal, mnq_tage(BOT[bot], 7 * f, kal), G, 2 * f, 2 * f)
                for pess in (True, False):
                    st = ftmo(tg, list(kal), pess); res = []
                    for _ in range(2000):
                        starts = rng.integers(0, len(tg) - 20, 13); pfad = [tg[s + i] for s in starts for i in range(20)][:252]
                        s2 = ftmo(pfad, [int(i * 365 / 252) for i in range(252)], pess)
                        res.append((s2["ausz"], s2["ausz_usd"], s2["gekauft"], s2["platzt_p1"] + s2["platzt_p2"], s2["platzt_funded"], s2["netto"]))
                    R = np.array(res); q = lambda c, p: int(np.quantile(R[:, c], p))
                    rows.append(dict(Grundlage=bn, Bot=bot, Faktor=f, MNQ=round(7 * f, 2), Gold_Lot=f"{0.2 * f:.2f}+{0.2 * f:.2f}", Rechnung="streng" if pess else "mild",
                                     Ist_Challenges=st["gekauft"], Ist_geplatzt_Konto=st["platzt_funded"], Ist_Auszahlungen=st["ausz"], Ist_Netto=round(st["netto"]),
                                     MC_Auszahlungen=q(0, .5), MC_Challenges=q(2, .5), MC_Challenges_95=q(2, .95), MC_geplatzt_Konto=q(4, .5),
                                     MC_Netto=q(5, .5), MC_Netto_5=q(5, .05), MC_Netto_95=q(5, .95), MC_Verlust_Jahre=f"{100 * np.mean(R[:, 5] < 0):.0f} %"))
                print(f"  {bn} {bot} x{f} fertig", flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r685_ftmo_einsatz.csv", index=False)
    print(R[R.Rechnung == "streng"].drop(columns=["Rechnung"]).to_string(index=False))
    print("\n(mild):"); print(R[R.Rechnung == "mild"][["Grundlage", "Bot", "Faktor", "Ist_Auszahlungen", "Ist_Netto", "MC_Auszahlungen", "MC_Netto", "MC_Verlust_Jahre"]].to_string(index=False))
