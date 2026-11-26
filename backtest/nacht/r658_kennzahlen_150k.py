# r658: Kennzahlen (PF, Trefferquote, Rueckgang, Monate) fuer das 150K-Setup: F5 7 MNQ (Tagessperre 1.400 $) + GNF Stop 0,5 ATR mit 2 MGC.
# Gemeinsame 2 Jahre MNQ-Ticks 2024-11-25..2026-11-24 (Gold historisch in $, MGC-Kosten 0,42 $/oz); Referenz GNF 2 MGC ueber 17,7 J. auf heute skaliert. NUR TICKS.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
s39 = open("nacht/r639_f5_kontogroesse.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(s39)
datum = lambda d: pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(d))

def kz(name, trades, tage_pnl, tage):
    x = np.array(trades); w, l = x[x > 0], x[x < 0]; eq = np.cumsum(tage_pnl); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    ser = cur = 0
    for v in x: cur = cur + 1 if v < 0 else 0; ser = max(ser, cur)
    mon = pd.Series(tage_pnl, index=[datum(d) for d in tage]).resample("ME").sum(); aktiv = tage_pnl[tage_pnl != 0]
    return {"Bot": name, "Trades": len(x), "Trefferquote_%": round(100 * len(w) / len(x), 1), "PF": round(w.sum() / -l.sum(), 2), "Schnitt_Gewinner_$": round(w.mean()),
            "Schnitt_Verlierer_$": round(l.mean()), "Gewinn/Verlust-Verhaeltnis": round(w.mean() / -l.mean(), 2), "Erwartung_je_Trade_$": round(x.mean()), "Summe_$": round(x.sum()),
            "je_Monat_$": round(x.sum() / (len(tage) / 21)), "groesster_Rueckgang_$": round(dd), "laengste_Verlustserie": ser, "bester_Tag_$": round(tage_pnl.max()),
            "schlechtester_Tag_$": round(tage_pnl.min()), "gruene_Handelstage_%": round(100 * (aktiv > 0).mean(), 1), "gruene_Monate": f"{(mon > 0).sum()}/{len(mon)}",
            "Sharpe_Tage_jaehrlich": round(tage_pnl.mean() / tage_pnl.std() * np.sqrt(252), 2)}, mon

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    g2 = g["g"]; P = dict(g2["BASIS"], eine=False, bBis=720, limit=600.0); T = g2["kandidaten"](P); TAG, MI = g["TAG"], g["MI"]
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-11-25") - pd.Timestamp("2000-01-01")).days)))
    f5 = f5_tage(T, 7, kal); f5_tr = [u for tg in f5 for u, _ in tg]; f5_tag = np.array([sum(u for u, _ in tg) for tg in f5])
    G = pd.read_csv("nacht/r656_gold_trades.csv"); G = G[G.strat == "GNF"]; Gs = G.set_index("tag")
    g_tag = np.array([float(Gs.pnl_hist.get(d, 0.0)) * 20 for d in kal]); g_tr = [v for v in g_tag if v != 0]
    zeilen = []; monate = {}
    for nm, tr, tp in (("F5 7 MNQ", f5_tr, f5_tag), ("GNF 2 MGC", g_tr, g_tag), ("ZUSAMMEN 7 MNQ + 2 MGC", f5_tr + g_tr, f5_tag + g_tag)):
        r, mon = kz(nm, tr, tp, kal); zeilen.append(r); monate[nm] = mon
    gk = pd.read_csv("nacht/r656_gold_kalender.csv").tag.values; Gh = G.set_index("tag"); gh_tag = np.array([float(Gh.pnl_heute.get(d, 0.0)) * 20 for d in gk])
    r, _ = kz("Referenz: GNF 2 MGC 2009-2026 (heute skaliert)", [v for v in gh_tag if v != 0], gh_tag, gk); zeilen.append(r)
    Z = pd.DataFrame(zeilen).set_index("Bot").T; Z.to_csv("nacht/r658_kennzahlen_150k.csv"); print(Z.to_string())
    M = pd.DataFrame(monate).round(0); M.index = M.index.strftime("%Y-%m"); M.to_csv("nacht/r658_monate_150k.csv"); print("\nJe Monat ($):"); print(M.astype(int).to_string())
