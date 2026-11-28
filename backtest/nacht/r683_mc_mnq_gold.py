# r683: Nutzer: "Monte Carlo von MNQ- und Gold-Bot zusammen (die neuen), wie viele Auszahlungen, Evals bestanden/geplatzt usw."
# Bots wie geliefert: MNQ-EA v1.31 (Standard F5, Vergleich V2) + Gold-EA ALT+NEU v1.20 (Nacht > 0,5 ATR: ALT-Lots, > 0,75 ATR: ALT+NEU-Lots).
# LucidFlex exakt wie r639/r679 (ein Konto, Funded bleibt Funded, neue Eval nur nach Bruch). Tatsaechlicher Ablauf + Monte-Carlo
# (3.000 Jahre zu 252 Handelstagen aus 20-Tage-Bloecken echter Tage: MNQ und Gold desselben Tages bleiben zusammen).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
m79 = {"__name__": "modul"}; exec(open("nacht/r679_lucid_aus_mt5.py").read().rsplit('if __name__ == "__main__":', 1)[0], m79); lauf, GR = m79["lauf"], m79["GR"]
TAG0 = pd.Timestamp("2000-01-01")


def mnq_tage(T, qty, kal):
    """wie r639 f5_tage: eine Position, Tagessperre 600 $ x qty/3; je Tag Liste (usd, risiko_usd)."""
    sperre = 600.0 * qty / 3.0; tage = {}
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen_bis = -1; geschl = []; L = []
        for r in G.itertuples():
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            if zu <= -sperre or r.j_ein < offen_bis: continue
            u = r.pkt * 2 * qty; L.append((u, r.R * 2 * qty)); geschl.append((r.j_aus, u)); offen_bis = r.j_aus
        tage[int(tag)] = L
    return [tage.get(int(t), []) for t in kal]


def kombi(kal, mnq, gold, neu, alt):
    out = []
    for n_, t in enumerate(kal):
        L = []
        if int(t) in gold.index:
            g = gold.loc[int(t)]; mgc = (alt if g.q > 0.5 else 0) + (neu if g.q > 0.75 else 0)
            if mgc: L.append((float(g.mit) * 10 * mgc, float(g.risiko) * 10 * mgc))
        out.append(L + mnq[n_])
    return out


def kennz(st, K):
    return dict(Auszahlungen=st["ausz"], Ausgezahlt=round(st["ausz_usd"]), Evals_gekauft=st["evals"], Eval_bestanden=st["bestanden"],
                geplatzt_Eval=st["platzt_eval"], geplatzt_Funded=st["platzt_funded"], Netto=round(st["ausz_usd"] - st["evals"] * K["preis"]))


if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
    G = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag").set_index("tag")      # GNF je Tag: q = Nacht/ATR, mit = Ergebnis $/oz netto, risiko $/oz
    m6 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r666_f5_neue_erkenntnisse.py").read().rsplit('if __name__ == "__main__":', 1)[0], m6)
    m67 = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
    Dmin = m67["lade"]("daten/mnq_1m_db.parquet")
    F5m, tj = m67["trades"](Dmin, m67["F5"], (2021, 2026), False); V2m, _ = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
    KAL2 = np.array(sorted(set(int(t) for t in np.unique(Dmin["TAG"][Dmin["MI"] == 600]) if 2021 <= tj.get(t, 0) <= 2026)))
    BASIS = {"Tick-Zeit 2024-11..2026-11": (m6["KAL"], {"F5": m6["kandidaten2"](m6["P5"]), "V2": m6["kandidaten2"](m6["P5"], a_rangestop=2.0)}),
             "MNQ-Minuten 2021-01..2026-11": (KAL2, {"F5": F5m, "V2": V2m})}
    SET = [("150K", "F5", 7, 2, 2), ("150K", "V2", 7, 2, 2), ("150K", "F5", 7, 2, 0), ("50K", "F5", 3, 1, 1), ("50K", "V2", 3, 1, 1)]
    rows_ist = []; rows_mc = []; rng = np.random.default_rng(683)
    for bn, (kal, BOT) in BASIS.items():
        jahre = len(kal) / 252
        for gr, bot, mnq, neu, alt in SET:
            K = GR[gr]; tg = kombi(kal, mnq_tage(BOT[bot], mnq, kal), G, neu, alt)
            nm = f"{gr}: {bot} {mnq} MNQ + Gold NEU {neu}" + (f" + ALT {alt}" if alt else "") + " MGC"
            for pess in (True, False):
                pn = "voller Stop" if pess else "Trade-Ende"
                st, ev = lauf(tg, list(kal), K, pess); rows_ist.append(dict(Basis=bn[:14], Setup=nm, Pruefung=pn, Jahre=round(jahre, 1), **kennz(st, K)))
                # Monte-Carlo: 3.000 Jahre aus 20-Tage-Bloecken
                n_bl = int(np.ceil(252 / 20)); res = []
                for _ in range(3000):
                    starts = rng.integers(0, len(tg) - 20, n_bl); pfad = [tg[s + i] for s in starts for i in range(20)][:252]
                    s2, ev2 = lauf(pfad, list(range(252)), K, pess); mon = len({e[0] // 21 for e in ev2 if e[1] == "Auszahlung"})
                    res.append((s2["ausz"], s2["ausz_usd"], s2["evals"], s2["bestanden"], s2["platzt_eval"], s2["platzt_funded"], s2["ausz_usd"] - s2["evals"] * K["preis"], mon))
                R = np.array(res); q = lambda c, p: int(np.quantile(R[:, c], p))
                rows_mc.append(dict(Basis=bn[:14], Setup=nm, Pruefung=pn, Auszahlungen_Median=q(0, .5), Auszahlungen_5_95=f"{q(0, .05)}-{q(0, .95)}", Ausgezahlt_Median=q(1, .5),
                                    Evals_Median=q(2, .5), Evals_95=q(2, .95), bestanden_Median=q(3, .5), geplatzt_Eval_Median=q(4, .5), geplatzt_Funded_Median=q(5, .5),
                                    Netto_Median=q(6, .5), Netto_5=q(6, .05), Netto_95=q(6, .95), P_Verlust=f"{100 * np.mean(R[:, 6] < 0):.0f} %",
                                    Monate_mit_Auszahlung_Median=f"{q(7, .5)}/12"))
            print(f"  {bn[:14]} {nm} fertig", flush=True)
    I = pd.DataFrame(rows_ist); M = pd.DataFrame(rows_mc); I.to_csv("nacht/r683_ist.csv", index=False); M.to_csv("nacht/r683_montecarlo.csv", index=False)
    print("\nTATSAECHLICHER ABLAUF:"); print(I.to_string(index=False)); print("\nMONTE-CARLO je 12 Monate (3.000 Laeufe):"); print(M.to_string(index=False))
