# r751: MT5-Bericht des Nutzers (Gold ALT+NEU Asien, Vantage, echte Ticks, 01/2025-11/2026, Zinseszins 1 %+1 %) -> wie lange bis FTMO-Freigabe und erste Auszahlung?
# Jeder Trade als Vielfaches seines Risikos (Gewinn / (|Einstieg - Stop| x Lots x 100)); dann FTMO 100K mit festem Risiko je Trade nachgerechnet.
# FTMO 2-Step (ftmo.com 29.11.2026): Phase 1 +10 %, Phase 2 +5 %, je mind. 4 Handelstage, Tag 5 %, gesamt 10 % fest, Auszahlung ab Tag 14 nach erstem Trade im Konto.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
F = "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/4cc9ce40-Gold_2_Jahre_2025_-_heute_zinseszinsen.xlsx"
d = pd.read_excel(F, header=None)
z0 = d.index[d[0].astype(str).str.strip() == "Orders"][0] + 2; h = d.index[(d[0] == "Zeit") & (d[1] == "Trade")][0]
O = d.iloc[z0:h]; O = O[pd.to_numeric(O[1], errors="coerce").notna()]; sl = dict(zip(O[1].astype(int), pd.to_numeric(O[7], errors="coerce")))
D = d.iloc[h + 1:]; D = D[D[4].isin(["in", "out"])]
ein = D[D[4] == "in"].reset_index(drop=True); aus = D[D[4] == "out"].reset_index(drop=True); T = []
for (_, e), (_, a) in zip(ein.iterrows(), aus.iterrows()):
    p = float(e[6]); s = sl.get(int(e[7]), np.nan); vol = float(e[5]); g = float(a[10]); risk = abs(p - s) * vol * 100
    T.append(dict(ein=pd.Timestamp(str(e[0]).replace(".", "-")), aus=pd.Timestamp(str(a[0]).replace(".", "-")), teile=str(e[12]).replace("GNF ", ""), R=g / risk, gewinn=g, risiko=risk))
T = pd.DataFrame(T); T["tag"] = T.ein.dt.normalize()
print(f"Bericht: {len(T)} Trades {T.ein.min().date()}..{T.aus.max().date()}, Summe {T.gewinn.sum():,.0f} $ (Zinseszins 1 %+1 %), PF {T.gewinn[T.gewinn>0].sum()/-T.gewinn[T.gewinn<0].sum():.2f}, "
      f"Treffer {100*(T.R>0).mean():.0f} %, Schnitt {T.R.mean():.2f} R, Teile: {T.teile.value_counts().to_dict()}")
print(f"Risiko-Kontrolle: Risiko je Teil im Bericht im Mittel {100*(T.risiko/T.teile.map({'ALT':1,'NEU':1,'ALT+NEU':2})).median()/100000:.2f} % vom Start (soll ~1 %)")

def ftmo(Tsub, r_teil, puffer, start):
    """Ein FTMO-Konto ab 'start' bis zur ersten Auszahlung; Neustart nach Bruch. -> Tage bis P1, Freigabe, 1. Auszahlung, Betrag, Brueche"""
    X = Tsub[Tsub.ein >= start]; ph = 1; bal = 1e5; ntage = set(); erst = None; t = {}; bruch = 0
    for r in X.itertuples():
        n = 2 if r.teile == "ALT+NEU" else 1; u = r.R * r_teil * n; tag = r.tag
        # Tagesgrenze (5 % vom Tagesanfang) und Gesamtgrenze (90.000) - je Trade grob: Verlust darf 5.000 nicht reissen
        if bal + u < 90000 or u < -5000:
            bruch += 1; ph = 1; bal = 1e5; ntage = set(); erst = None; continue
        bal += u; ntage.add(tag)
        if ph == 3 and erst is None: erst = r.ein
        if ph == 1 and bal >= 110000 and len(ntage) >= 4: ph = 2; bal = 1e5; ntage = set(); t["p1"] = r.aus
        elif ph == 2 and bal >= 105000 and len(ntage) >= 4: ph = 3; bal = 1e5; ntage = set(); t["p3"] = r.aus
        elif ph == 3 and erst is not None and (r.aus - erst).days >= 14 and bal > 1e5 + puffer:
            t["a1"] = r.aus; t["betrag"] = 0.8 * (bal - 1e5 - puffer); break
    return {k: ((v - start).days / 30.44 if k != "betrag" else v) for k, v in t.items()}, bruch
starts = pd.date_range("2025-01-01", "2026-05-01", freq="7D")
print("\nFTMO 100K NUR mit dem Gold-Bot (Monate ab Start; Median ueber Starts jede Woche 01/2025-05/2026, in Klammern: Start 1.1.2025)")
for nm, r_teil in (("FTMO-Plan: 0,625 % je Teil (zusammen 1,25 %)", 625.0), ("wie im Bericht: 1 % je Teil (zusammen 2 %)", 1000.0), ("1,25 % je Teil (zusammen 2,5 %)", 1250.0)):
    for puffer, pl in ((10000.0, "mit 10.000 $ Puffer"), (0.0, "ohne Puffer")):
        R = [ftmo(T, r_teil, puffer, s) for s in starts]; ist = ftmo(T, r_teil, puffer, pd.Timestamp("2025-01-01"))
        def m(k): v = [x[0].get(k, np.nan) for x in R]; return np.nanmedian(v), 100 * np.mean(np.isnan(v))
        p1, p3, a1, be = m("p1"), m("p3"), m("a1"), np.nanmedian([x[0].get("betrag", np.nan) for x in R])
        print(f"  {nm:46s} {pl:20s}: Phase 1 {p1[0]:.1f} | freigegeben {p3[0]:.1f} | 1. Auszahlung {a1[0]:.1f} Mon. (nicht erreicht in {a1[1]:.0f} % der Starts), "
              f"1. Auszahlung ~{be:,.0f} $ | Brueche je Start {np.mean([x[1] for x in R]):.2f} | ab 1.1.2025: P1 {ist[0].get('p1', np.nan):.1f}, frei {ist[0].get('p3', np.nan):.1f}, Ausz. {ist[0].get('a1', np.nan):.1f}")
# Jahresergebnis bei festem Risiko (ohne Zinseszins) zum Vergleich
for r_teil in (625.0, 1000.0):
    u = T.R * r_teil * T.teile.map({"ALT": 1, "NEU": 1, "ALT+NEU": 2}); mon = (T.aus.max() - T.ein.min()).days / 30.44
    print(f"Fest {r_teil:.0f} $ je Teil: {u.sum():,.0f} $ in {mon:.0f} Monaten = {u.sum()/mon:,.0f} $/Monat, schlechtester Trade {u.min():,.0f} $")
