# r759 (= r753 mit neuen Berichten; Nasdaq jetzt NAS100 Cash statt NAS100ft): Drei MT5-Berichte des Nutzers (Vantage, echte Ticks, 01/2025-11/2026: Nasdaq V2 Stufen, Gold ALT+NEU Asien, BTC US-Vormittag V2) -> FTMO 100K Plan:
# erste Auszahlung und monatlicher Ertrag. Jeder Trade als Vielfaches seines Risikos aus den PREISEN (Einstieg, Ausstieg, Stop) - unabhaengig von "Gewinn in Pips".
# Plan-Groessen (r748b/r750): Index 1.250 $ je Trade, Gold 625 $ je Teil (ALT/NEU), BTC 625 $ (Teil 1 bis Stop; Teil 2 gleiche Lots ohne Stop).
# FTMO 2-Step 100K (ftmo.com 29.11.2026): +10 % / +5 %, je mind. 4 Handelstage, Tag 5 % vom Tagesanfang, gesamt 10 % fest, 80 %, Auszahlung ab Tag 14 nach erstem Trade,
# danach alle 14 Tage; Gebuehr 590 $ (Annahme), mit erster Auszahlung erstattet; streng = voller Stop darf keine Grenze reissen.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
U = "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/"
DATEIEN = {"Index": "9068c2b3-Nasdaq_Chash_2025_-_heute_zinseszinsen.xlsx", "Gold": "d4a4f550-Gold_2_Jahre_2025_-_heute_zinseszinsen.xlsx", "BTC": "69af11b8-BTC_2_Jahre_2025_-_hute_zinseszinsen.xlsx"}
def lese(datei):
    d = pd.read_excel(U + datei, header=None)
    z0 = d.index[d[0].astype(str).str.strip() == "Orders"][0] + 2; h = d.index[(d[0] == "Zeit") & (d[1] == "Trade")][0]
    O = d.iloc[z0:h]; O = O[pd.to_numeric(O[1], errors="coerce").notna()]
    sl = dict(zip(O[1].astype(int), pd.to_numeric(O[7], errors="coerce"))); tp = dict(zip(O[1].astype(int), pd.to_numeric(O[8], errors="coerce")))
    D = d.iloc[h + 1:]; D = D[D[4].isin(["in", "out"])]; offen = []; T = []
    for _, r in D.iterrows():
        zeit = pd.Timestamp(str(r[0]).replace(".", "-")); preis = float(r[6]); kom = str(r[12]) if str(r[12]) != "nan" else ""
        if r[4] == "in":
            offen.append(dict(ein=zeit, p=preis, dir=1 if r[3] == "buy" else -1, sl=sl.get(int(r[7]), np.nan), tp=tp.get(int(r[7]), np.nan), kom=kom, vol=float(r[5])))
        else:
            k = 0
            if kom.startswith("sl ") or kom.startswith("tp "):
                x = float(kom.split()[1]); feld = "sl" if kom.startswith("sl") else "tp"
                k = int(np.nanargmin([abs(o[feld] - x) if np.isfinite(o[feld]) else np.inf for o in offen])) if any(np.isfinite(o[feld]) for o in offen) else 0
            o = offen.pop(k); T.append(dict(o, aus=zeit, pa=preis))
    T = pd.DataFrame(T); T["bew"] = T.dir * (T.pa - T.p); return T
B = {k: lese(v) for k, v in DATEIEN.items()}
# Index: R aus dem eigenen Stop
I = B["Index"]; I["R"] = I.bew / (I.p - I.sl).abs()
# Gold: R je Teil, Teile aus dem Kommentar
G = B["Gold"]; G["R"] = G.bew / (G.p - G.sl).abs(); G["n"] = np.where(G.kom.str.contains("ALT\\+NEU"), 2, 1)
# BTC: Teil 2 hat keinen Stop -> Risiko-Einheit = Stop-Abstand von Teil 1 desselben Einstiegs
C = B["BTC"]; t1 = C[C.kom.str.contains("Teil1")].set_index("ein"); C["abst"] = C.ein.map((t1.p - t1.sl).abs()); C["R"] = C.bew / C.abst; C["teil"] = np.where(C.kom.str.contains("Teil1"), 1, 2)
for nm, X in (("Index", I), ("Gold", G), ("BTC", C)):
    print(f"{nm}: {len(X)} Positionen {X.ein.min().date()}..{X.aus.max().date()}, Schnitt {X.R.mean():+.3f} R, Treffer {100*(X.R>0).mean():.0f} %, PF (R) {X.R[X.R>0].sum()/-X.R[X.R<0].sum():.2f}, ohne R: {X.R.isna().sum()}")
# Tageslisten (Einstiegstag) in $ fuer FTMO 100K
ev = []
ev += [(r.ein.normalize(), r.R * 1250, 1250.0) for r in I.itertuples()]
ev += [(r.ein.normalize(), r.R * 625 * r.n, 625.0 * r.n) for r in G.itertuples()]
ev += [(r.ein.normalize(), r.R * 625, 625.0 if r.teil == 1 else 2.63 * 625) for r in C.itertuples() if np.isfinite(r.R)]
E = pd.DataFrame(ev, columns=["tag", "u", "rk"]).sort_values("tag"); tage_all = pd.date_range(E.tag.min(), "2026-11-27", freq="D")
grp = {k: list(zip(g.u, g.rk)) for k, g in E.groupby("tag")}; TAGE = [grp.get(t, []) for t in tage_all]; KT = np.array([(t - tage_all[0]).days for t in tage_all])
y = pd.Series([sum(u for u, _ in d) for d in TAGE], index=tage_all); mon = y.groupby(y.index.to_period("M")).sum()
print(f"\nOhne Prop-Regeln (100K, Plan-Groessen): {y.sum():,.0f} $ in {len(mon)} Monaten = {mon.mean():,.0f} $/Monat (Median {mon.median():,.0f}), Monate im Plus {100*(mon>0).mean():.0f} %, "
      f"schlechtester Monat {mon.min():,.0f} $, schlechtester Tag {y.min():,.0f} $, groesster Rueckgang {(y.cumsum().cummax()-y.cumsum()).max():,.0f} $")
def ftmo(i0, puffer, n_bis=None):
    ph = 1; bal = 1e5; nt = 0; erst = None; letzte = None; geb = 590.0; erstattet = False; ev = []; t = {}; br = 0
    for i in range(i0, len(TAGE) if n_bis is None else min(len(TAGE), n_bis)):
        d = TAGE[i]
        if not d: continue
        st = bal; nt += 1; bruch = False
        for u, rk in d:
            boden = max(90000.0, st - 5000.0)
            if bal - rk < boden or bal + u < boden: bruch = True; break
            bal += u
        if bruch: br += 1; geb += 590.0; ph = 1; bal = 1e5; nt = 0; erst = None; letzte = None; continue
        if ph == 3 and erst is None: erst = KT[i]; letzte = KT[i]
        if ph == 1 and bal >= 110000 and nt >= 4: ph = 2; bal = 1e5; nt = 0; t.setdefault("p1", KT[i] - KT[i0])
        elif ph == 2 and bal >= 105000 and nt >= 4: ph = 3; bal = 1e5; nt = 0; t.setdefault("p3", KT[i] - KT[i0])
        elif ph == 3 and erst is not None and KT[i] - letzte >= 14 and bal > 1e5 + puffer:
            x = 0.8 * (bal - 1e5 - puffer); bal = 1e5 + puffer; letzte = KT[i]
            if not erstattet: x += 590.0; erstattet = True
            ev.append((tage_all[i], x)); t.setdefault("a1", KT[i] - KT[i0])
    return t, ev, geb, br
print("\nFTMO 100K, Start 2.1.2025 (wirklicher Ablauf):")
for puffer, pl in ((10000.0, "mit 10.000 $ Puffer (Plan)"), (0.0, "ohne Puffer")):
    t, ev, geb, br = ftmo(0, puffer); P = pd.Series([x for _, x in ev], index=[d for d, _ in ev])
    pm = P.groupby(P.index.to_period("M")).sum(); n_mon = (tage_all[-1] - tage_all[0]).days / 30.44; ab = (tage_all[-1] - (tage_all[0] + pd.Timedelta(days=t.get("p3", 0)))).days / 30.44
    print(f"  {pl}: Phase 1 nach {t.get('p1', np.nan)/30.44:.1f} Mon., freigegeben nach {t.get('p3', np.nan)/30.44:.1f} Mon., 1. Auszahlung nach {t.get('a1', np.nan)/30.44:.1f} Mon. ({ev[0][0].date() if ev else '-'}: {ev[0][1]:,.0f} $)"
          f" | {len(ev)} Auszahlungen, zusammen {P.sum():,.0f} $, Gebuehren {geb:,.0f} $, Brueche {br} | netto {(P.sum()-geb)/n_mon:,.0f} $/Monat ueber {n_mon:.0f} Mon., {P.sum()/ab:,.0f} $/Monat ab Freigabe")
    print("    je Monat: " + " | ".join(f"{str(k)[2:]}: {v:,.0f}" for k, v in pm.items()))
starts = [i for i in range(0, len(TAGE), 7) if tage_all[i] <= pd.Timestamp("2025-11-27")]
print(f"\nStarts jede Woche 01/2025-11/2025 ({len(starts)}), je 12 Monate Laufzeit:")
for puffer, pl in ((10000.0, "mit 10.000 $ Puffer"), (0.0, "ohne Puffer")):
    R = [ftmo(i, puffer, i + 365) for i in starts]
    q = lambda k: np.nanmedian([r[0].get(k, np.nan) / 30.44 for r in R]); q75 = lambda k: np.nanquantile([r[0].get(k, np.nan) / 30.44 for r in R], .75)
    net12 = np.array([(sum(x for _, x in r[1]) - r[2]) / 12 for r in R])
    print(f"  {pl}: Phase 1 {q('p1'):.1f} (75 %: {q75('p1'):.1f}) | frei {q('p3'):.1f} ({q75('p3'):.1f}) | 1. Auszahlung {q('a1'):.1f} ({q75('a1'):.1f}) Mon. | netto im 1. Jahr Median {np.median(net12):,.0f} $/Monat "
          f"(schlechteste 10 % {np.quantile(net12, .1):,.0f}, beste 10 % {np.quantile(net12, .9):,.0f}) | Brueche Mittel {np.mean([r[3] for r in R]):.2f}")
# Monte-Carlo 24 Monate aus 20-Handelstage-Bloecken dieser Berichte
idx = [i for i, d in enumerate(TAGE) if d]; HT = [TAGE[i] for i in idx]; rng = np.random.default_rng(753); res = []
for _ in range(2000):
    st = rng.integers(0, len(HT) - 20, 26); seq = [HT[s + j] for s in st for j in range(20)][:504]
    save = TAGE, KT
    TAGE_ = seq; KT_ = np.array([int(j * 365 / 252) for j in range(len(seq))])
    globals()["TAGE"], globals()["KT"] = TAGE_, KT_; t, ev, geb, br = ftmo(0, 10000.0); globals()["TAGE"], globals()["KT"] = save
    res.append(((sum(x for _, x in ev) - geb) / 24, t.get("a1", np.nan) / 30.44))
res = np.array(res); print(f"\nMonte-Carlo 24 Monate (aus diesen Berichten, Puffer 10.000 $): Median {np.median(res[:,0]):,.0f} $/Monat, 5 % {np.quantile(res[:,0],.05):,.0f}, 95 % {np.quantile(res[:,0],.95):,.0f}; "
      f"1. Auszahlung Median {np.nanmedian(res[:,1]):.1f} Mon. (75 %: {np.nanquantile(res[:,1],.75):.1f})")
