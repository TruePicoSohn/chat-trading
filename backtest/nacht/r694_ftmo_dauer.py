# r694: Nutzer: "wie lange braucht man ungefaehr, die Challenge zu bestehen?" -> FTMO 100K 2-Step (Phase 1 +10 %, Phase 2 +5 %, je mind. 4 Handelstage, feste 10 % +
# 5.000 $ Tagesgrenze). Start an JEDEM Handelstag der Geschichte (rollierend), Lauf bis bestanden oder geplatzt: Dauer (Handels- und Kalendertage) und Bestehensquote.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m93 = {"__name__": "modul"}; exec(open("nacht/r693_festes_risiko.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m93)
risiko_tage, mnq_tage, kombi, F = m93["risiko_tage"], m93["mnq_tage"], m93["kombi"], m93["m88"]["F"]

def versuch(tg, kal, s, pess):
    ph = 1; bal = F["start"]; nt = 0; t1 = None
    for n_ in range(s, len(tg)):
        L = tg[n_]
        if not L: continue
        start_tag = bal; nt += 1
        for u, rk in L:
            boden = max(F["start"] - F["gesamt"], start_tag - F["tag"])
            if pess and bal - rk < boden: return ("geplatzt", ph, kal[n_] - kal[s], n_ - s)
            bal += u
            if bal < boden: return ("geplatzt", ph, kal[n_] - kal[s], n_ - s)
        if ph == 1 and bal - F["start"] >= F["ziel1"] and nt >= F["min_tage"]: ph = 2; bal = F["start"]; nt = 0; t1 = (kal[n_] - kal[s], n_ - s)
        elif ph == 2 and bal - F["start"] >= F["ziel2"] and nt >= F["min_tage"]: return ("bestanden", t1, kal[n_] - kal[s], n_ - s)
    return ("offen", ph, None, None)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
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
    rows = []
    for bn, (kal, BOT) in BASIS.items():
        for bot in ("F5", "V2"):
            mnq = mnq_tage(BOT[bot], 7, kal)
            for nm, tg in ((f"festes Risiko 1.250 $", risiko_tage(kal, mnq, G, 1250)), (f"festes Risiko 1.500 $", risiko_tage(kal, mnq, G, 1500)),
                           ("feste Lots x1", kombi(kal, mnq, G, 2, 2))):
                for pess in (True, False):
                    R = [versuch(tg, list(kal), s, pess) for s in range(0, len(kal) - 1)]
                    ok = [r for r in R if r[0] == "bestanden"]; ab = [r for r in R if r[0] != "offen"]
                    kt = np.array([r[2] for r in ok]); p1 = np.array([r[1][0] for r in ok]); ht = np.array([r[3] for r in ok])
                    rows.append(dict(Grundlage=bn, Bot=bot, Einsatz=nm, Rechnung="streng" if pess else "mild", bestanden=f"{100 * len(ok) / max(len(ab), 1):.0f} %",
                                     geplatzt_in_Phase1=f"{100 * sum(1 for r in ab if r[0] == 'geplatzt' and r[1] == 1) / max(len(ab), 1):.0f} %",
                                     Tage_bis_Phase1_Median=int(np.median(p1)) if len(ok) else None, Kalendertage_gesamt_Median=int(np.median(kt)) if len(ok) else None,
                                     Kalendertage_25=int(np.quantile(kt, .25)) if len(ok) else None, Kalendertage_75=int(np.quantile(kt, .75)) if len(ok) else None,
                                     Handelstage_Median=int(np.median(ht)) if len(ok) else None))
            print(f"  {bn} {bot} fertig", flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r694_ftmo_dauer.csv", index=False); print(R.to_string(index=False))
