# r727: Zahlen fuers Investor-PDF: FTMO 100K 2-Step (Regeln wie r684/r688: Ziel 10 % / 5 %, Tagesgrenze 5.000, feste Gesamtgrenze 10.000, 80 % alle 14 Tage,
# 10.000 $ Puffer) mit NAS100-Bot (V2, 2021-2026) + Gold-Bot (ALT+NEU) intraday bzw. mit Longs bis 02:00 (r724 G2, MT5-bestaetigt r726).
# Festes Risiko R je Trade (Gold: ALT+NEU-Tage R, nur ALT R/2) wie r693. Monte-Carlo 24 Monate aus 20-Tage-Bloecken, 2.000 Pfade; streng / mild.
import sys, io, contextlib, pickle, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
S = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
m93 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r693_festes_risiko.py").read().split('\nif __name__ == "__main__":', 1)[0], m93)
ftmo_p, mnq_tage, risiko_tage = m93["ftmo_p"], m93["mnq_tage"], m93["risiko_tage"]
# Gold je Tag: GNF (16:25) und G2 (Longs bis 02:00, Finanzierung 0,015 %/Nacht)
src = open("nacht/r724_gold_live.py").read(); gl = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("B = BLOECKE")], gl)
def gold_tabelle(nacht):
    z = []
    for i in gl["I"]:
        sd = int(np.sign(gl["rr"][i])); ein = gl["MO"][gl["e"][i]]; stop = 0.5 * gl["atrv"][i]; st = ein - sd * stop
        aus, gest = gl["weg"](gl["e"][i], gl["x"][i], sd, st); g = sd * (aus - ein); kosten = 0.42
        if nacht and (not gest) and gl["wt"][i] <= 3 and gl["k2"][i] > gl["x"][i] and sd > 0:
            aus2, _ = gl["weg"](gl["x"][i], gl["k2"][i], sd, st); g = sd * (aus2 - ein); kosten += 0.00015 * gl["MO"][gl["x"][i]]
        z.append(dict(tag=int(gl["T"].d.values[i] + gl["d0"]), q=float(gl["q"][i]), mit=g - kosten, risiko=stop))
    return pd.DataFrame(z).drop_duplicates("tag").set_index("tag")
G0, G2 = gold_tabelle(False), gold_tabelle(True)
alt = pd.read_parquet("nacht/r677_gnf_alle.parquet").drop_duplicates("tag").set_index("tag")
gem = G0.index.intersection(alt.index); print(f"Kontrolle Gold intraday gegen r677: {len(gem)} gemeinsame Tage, R-Summe neu {(G0.loc[gem].mit / G0.loc[gem].risiko).sum():.1f} / alt {(alt.loc[gem].mit / alt.loc[gem].risiko).sum():.1f}")
m67 = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r667_v2_minuten_2010_2024.py").read().rsplit('if __name__ == "__main__":', 1)[0], m67)
Dmin = m67["lade"]("daten/mnq_1m_db.parquet"); V2m, tj = m67["trades"](Dmin, dict(m67["F5"], aRange=True, aZiel=2.0), (2021, 2026), False)
KAL = np.array(sorted(set(int(t) for t in np.unique(Dmin["TAG"][Dmin["MI"] == 600]) if 2021 <= tj.get(t, 0) <= 2026)))
mnq = mnq_tage(V2m, 7, KAL); LEER = pd.DataFrame(columns=["q", "mit", "risiko"])
def tage(R, gold): return risiko_tage(KAL, mnq, gold if gold is not None else LEER, R)
VAR = {"NAS100 allein (R 1.250)": tage(1250, None), "NAS100 + Gold intraday (R 1.250)": tage(1250, G0),
       "NAS100 + Gold ueber Nacht (R 1.000)": tage(1000, G2), "NAS100 + Gold ueber Nacht (R 1.250)": tage(1250, G2), "NAS100 + Gold ueber Nacht (R 1.500)": tage(1500, G2)}
rng = np.random.default_rng(727); tn = 504; starts = [rng.integers(0, len(KAL) - 20, int(np.ceil(tn / 20))) for _ in range(2000)]; kal_p = [int(i * 365 / 252) for i in range(tn)]
rows = []; verteil = {}
for nm, tg in VAR.items():
    for pess in (True, False):
        A = np.array([(s["netto"], s["platzt_funded"], s["ausz"], s["gekauft"]) for s in (ftmo_p([tg[a + i] for a in st_ for i in range(20)][:tn], kal_p, pess, 10000) for st_ in starts)])
        ist = ftmo_p(tg, list(KAL), pess, 10000); monate_ist = (KAL[-1] - KAL[0]) / 30.44
        rows.append(dict(Variante=nm, Rechnung="streng" if pess else "mild", Median_Monat=np.median(A[:, 0]) / 24, P5_Monat=np.quantile(A[:, 0], .05) / 24, P95_Monat=np.quantile(A[:, 0], .95) / 24,
                         Auszahlungen=np.median(A[:, 2]), Challenges=np.median(A[:, 3]), Konto_geplatzt=100 * np.mean(A[:, 1] > 0), Verlust=100 * np.mean(A[:, 0] < 0),
                         Ist_Monat=ist["netto"] / monate_ist, Ist_Challenges=ist["gekauft"], Ist_Auszahlungen=ist["ausz"]))
        verteil[(nm, pess)] = A[:, 0]
R_ = pd.DataFrame(rows); pd.set_option("display.width", 250); print(R_.round(1).to_string(index=False))
# Kennzahlen ohne Prop-Regeln (100K, R 1.250, ueber Nacht): Tages-PnL, Monate, Rueckgang
def tagesreihe(tg): return pd.Series([sum(u for u, _ in d) for d in tg], index=pd.Timestamp("2000-01-01") + pd.to_timedelta(KAL, unit="D"))
K = {}
for nm in ("NAS100 + Gold intraday (R 1.250)", "NAS100 + Gold ueber Nacht (R 1.250)", "NAS100 allein (R 1.250)"):
    tr = [u for d in VAR[nm] for u, _ in d]; tr = np.array(tr); y = tagesreihe(VAR[nm]); eq = y.cumsum(); dd = (eq.cummax() - eq).max()
    mon = y.groupby(y.index.to_period("M")).sum(); jahr = y.groupby(y.index.year).sum()
    K[nm] = dict(trades=len(tr), treffer=100 * (tr > 0).mean(), pf=tr[tr > 0].sum() / -tr[tr < 0].sum(), netto=y.sum(), dd=dd, schlechtester_tag=y.min(),
                 monate_pos=100 * (mon > 0).mean(), monat_median=mon.median(), jahre=jahr.round(0).to_dict(), monate=mon, kurve=eq, sharpe=y.mean() / y.std() * np.sqrt(252))
    print(f"{nm}: Trades {len(tr)}, Treffer {K[nm]['treffer']:.0f} %, PF {K[nm]['pf']:.2f}, Netto {y.sum():,.0f} $, Rueckgang {dd:,.0f} $, schlechtester Tag {y.min():,.0f} $, "
          f"Monate im Plus {K[nm]['monate_pos']:.0f} %, Jahre {K[nm]['jahre']}")
# Korrelation NAS100 / Gold (Tage)
yn = tagesreihe(VAR["NAS100 allein (R 1.250)"]); yg = tagesreihe(VAR["NAS100 + Gold ueber Nacht (R 1.250)"]) - yn
print(f"Korrelation Tages-Ergebnis NAS100 / Gold: {np.corrcoef(yn, yg)[0, 1]:+.2f}")
pickle.dump(dict(tab=R_, verteil=verteil, K=K, kal=KAL), open(S + "r727_ergebnis.pkl", "wb")); R_.to_csv("nacht/r727_ftmo.csv", index=False)
