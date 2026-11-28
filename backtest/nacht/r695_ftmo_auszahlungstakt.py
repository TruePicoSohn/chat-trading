# r695: Nutzer: "wie lange braucht man immer fuer eine Auszahlung (Median)?" -> FTMO-Konto (nach bestandener Challenge), Start an jedem Handelstag, 12 Monate oder bis Bruch:
# Tage bis zur 1. Auszahlung, Abstand zwischen Auszahlungen, Betrag (80 %). Takt: fruehestens alle 14 Tage; (a) alles ueber 100.000 auszahlen, (b) 10.000 $ Puffer lassen.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m94 = {"__name__": "modul"}; exec(open("nacht/r694_ftmo_dauer.py").read().split("\nif __name__ == \"__main__\":", 1)[0], m94)
risiko_tage, mnq_tage, kombi, F = m94["risiko_tage"], m94["mnq_tage"], m94["kombi"], m94["F"]

def konto(tg, kal, s, pess, P, horizont=365):
    bal = F["start"]; letzte = kal[s]; aus = []
    for n_ in range(s, len(tg)):
        if kal[n_] - kal[s] > horizont: break
        L = tg[n_]
        if not L: continue
        start_tag = bal
        for u, rk in L:
            boden = max(F["start"] - F["gesamt"], start_tag - F["tag"])
            if (pess and bal - rk < boden) or bal + u < boden: return aus, True
            bal += u
        if kal[n_] - letzte >= F["takt"] and bal > F["start"] + P:
            x = bal - F["start"] - P; aus.append((kal[n_] - kal[s], F["anteil"] * x)); bal -= x; letzte = kal[n_]
    return aus, False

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
        kal = list(kal)
        for bot in ("F5", "V2"):
            mnq = mnq_tage(BOT[bot], 7, kal)
            for nm, tg in (("festes Risiko 1.250 $", risiko_tage(kal, mnq, G, 1250)), ("festes Risiko 1.500 $", risiko_tage(kal, mnq, G, 1500)), ("feste Lots x1", kombi(kal, mnq, G, 2, 2))):
                for P, pn in ((0, "alles auszahlen"), (10000, "10.000 $ Puffer")):
                    erste, abst, betr, anz, platzt = [], [], [], [], 0; n = 0
                    for s in range(0, len(kal) - 1):
                        if kal[-1] - kal[s] < 365: break
                        a, b = konto(tg, kal, s, True, P); n += 1; platzt += b; anz.append(len(a))
                        if a: erste.append(a[0][0]); betr += [x[1] for x in a]; abst += [a[i][0] - a[i - 1][0] for i in range(1, len(a))]
                    q = lambda v, p: int(np.quantile(v, p)) if len(v) else None
                    rows.append(dict(Grundlage=bn, Bot=bot, Einsatz=nm, Auszahlung=pn, Tage_bis_1_Auszahlung=q(erste, .5), Spanne_25_75=f"{q(erste, .25)}-{q(erste, .75)}",
                                     Abstand_Median_Tage=q(abst, .5), Betrag_Median=q(betr, .5), Auszahlungen_im_Jahr_Median=q(anz, .5), geplatzt_im_Jahr=f"{100 * platzt / max(n, 1):.0f} %"))
            print(f"  {bn} {bot} fertig", flush=True)
    R = pd.DataFrame(rows); R.to_csv("nacht/r695_ftmo_auszahlungstakt.csv", index=False); print(R.to_string(index=False))
