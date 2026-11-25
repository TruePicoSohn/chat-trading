# r599: Beste Bots zusammenfuehren - NUR 2 Jahre MNQ-Ticks (Nutzer: "die besten Bots zusammenfuehren und sagen, wie viel ich im Monat machen wuerde").
# Bots (Signale aus Tick-Minuten, Ausfuehrung Tick fuer Tick, strenge Kosten):
#   A Eroeffnungsimpuls 15m > 0,15 ATR folgen, Stop 0,25 ATR, 2R (r574)      B MSNR-Level L1 Durchbruch (r568 "gegen"), Stop 0,3 ATR, 2R
#   C V3 Noise-Area (r585)                                                    D Grossauftrags-Anteil 09:30-10:00 folgen bis 15:55 (r593)
#   E Gestapelte Imbalancen folgen 5m bis 15:55 (r598)
# KERN = A + B (Tick-Kandidaten in R); ERWEITERT = A + B + C + D + E. Je Bot k MNQ (feste Kontrakte).
# Ausgabe: Monats-Ergebnis eigenes Konto (24 Monate), Korrelationen; MFFU Builder 50K (Regeln r575, 70 $ einmalig je Versuch), Start jeden Monat 2024-12..2025-11, je 12 Monate.
# ACHTUNG: alle Bots wurden auf DENSELBEN 2 Jahren ausgewaehlt -> Zahlen sind eine Obergrenze (Auswahl-Verzerrung).
import sys, json, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from lesen import lies
g97 = {"__name__": "modul"}; exec(open("nacht/r597_tickbank.py").read().rsplit('if __name__ == "__main__":', 1)[0], g97)
g7c = {"__name__": "modul"}; exec(open("nacht/r597c_kandidaten_R.py").read().rsplit('if __name__ == "__main__":', 1)[0], g7c)
g5 = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g5)
g96 = {"__name__": "modul"}; exec(open("nacht/r596_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g96)
EPOCHE = g96["EPOCHE"]; PFAD = g97["PFAD"]

def tick_trades(SX, key, seite):
    """Tick-Ausfuehrung einer sim-Variante; Rueckgabe DataFrame (tag, pkt) nach Kommission."""
    Tmin = pd.read_parquet(PFAD, columns=["t"]).t.to_numpy(np.int64) * 10**9
    OFF = (pd.read_parquet(PFAD, columns=["c_adj"]).c_adj - pd.read_parquet(PFAD, columns=["c"]).c).to_numpy(); D = g97["I"].lade_daten(PFAD); TAG = D["TAG"]
    pl, dr, typ, ent, stp, rr, abl = SX[key]; ia = np.flatnonzero(pl < len(Tmin)); tg = TAG[pl[ia]]; u, st = np.unique(tg, return_index=True); en = np.r_[st[1:], len(tg)]; out = []
    for tag, a, b in zip(u, st, en):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(tag))).strftime("%Y-%m-%d"); f = g97["TICKS"].get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64); t_ende = int(pd.Timestamp(f"{dat} 15:55", tz="America/New_York").tz_convert("UTC").value)
        idx = ia[a:b]; pi = pl[idx]; off = OFF[pi]
        res, RR = g7c["tag_lauf_R"](t, p, Tmin[pi], Tmin[np.minimum(abl[idx], len(Tmin) - 1)], dr[idx].astype(np.int64), typ[idx].astype(np.int64),
                                    (ent[idx] - off).astype(np.float64), (stp[idx] - off).astype(np.float64), rr[idx].astype(np.float64), t_ende, seite)
        out += [(int(tag), x - g97["KOM"]) for x in res[~np.isnan(res)]]
    return pd.DataFrame(out, columns=["tag", "pkt"])

if __name__ == "__main__":
    t0 = time.time(); pd.set_option("display.width", 250); BOT = {}
    SX, D = g97["alle_setups"]()
    BOT["A Eroeffnungsimpuls"] = tick_trades(SX, ("r574", "A Eroeffnungsimpuls 15m >0.15ATR | Ziel 2R"), 1)
    BOT["B MSNR-L1-Durchbruch"] = tick_trades(SX, ("r568", "MSNR-Level L1 Limit, Stop 0,3 ATR, 2R"), -1)
    print(f"A/B fertig ({time.time() - t0:.0f}s)", flush=True)
    Dv = g5["laden"](PFAD); E = [e for e in g5["v3_noise"](Dv, g5["Ausfuehrung"](Dv, "tick"), (2024, 2026)) if e is not None]
    BOT["C V3 Noise-Area"] = pd.DataFrame({"tag": [e["tag"] for e in E], "pkt": [e["pnl_streng"] for e in E]})
    print(f"C fertig ({time.time() - t0:.0f}s)", flush=True)
    g3 = {"__name__": "modul"}; exec(open("nacht/r593_suchlauf.py").read().rsplit('if __name__ == "__main__":', 1)[0], g3)
    g94 = {"__name__": "modul"}; exec(open("nacht/r594_test.py").read().rsplit('if __name__ == "__main__":', 1)[0], g94)
    nm9 = "09 Grossauftrags-Anteil 09:30-10:00 bis 15:55 folgen"; alle = dict(g3["REGELN"]); g3["REGELN"].clear(); g3["REGELN"][nm9] = alle[nm9]
    K, E2 = g3["gb"]["laden"](bis=10**11, ab=0); atr = g5["tagesbalken"](Dv).atr14_v; SS = g3["sitzungen"](K, atr)
    thr = json.load(open("nacht/r593_schwellen.json")); roh = g3["ereignisse"](SS, E2); erg = g3["ausfuehren"](K, roh, thr); X = erg[nm9]
    lo, hi = thr[nm9]; ev = pd.DataFrame([dict(e, d=(1 if e["x"] >= hi else -1)) for e in roh[nm9] if e["x"] >= hi or e["x"] <= lo]); ev = ev[ev.t_ein.isin(X.t_ein)]
    T9 = g94["tick_ausf"](X, ev); BOT["D Grossauftrags-Anteil"] = pd.DataFrame({"tag": T9.ts, "pkt": T9.pkt}); del K, SS
    print(f"D fertig ({time.time() - t0:.0f}s)", flush=True)
    g98 = {"__name__": "modul"}; exec(open("nacht/r598_footprint.py").read().rsplit('if __name__ == "__main__":', 1)[0], g98)
    SXf = g98["setups"](PFAD); BOT["E Gestapelte Imbalancen"] = tick_trades(SXf, ("r598", "FP2 Stapel folgen 5m Ziel 15:55"), 1)
    print(f"E fertig ({time.time() - t0:.0f}s)", flush=True)
    for nm, X in BOT.items(): X.to_csv(f"nacht/r599_trades_{nm.split()[0]}.csv", index=False)
    # Kalender (Tick-RTH-Tage) und Tages-$ je Bot (1 MNQ = 2 $/Pkt)
    kal = np.array(sorted(set(int(t) for t in np.unique(D["TAG"][(D["MI"] == 600)])))); idx = pd.Index(kal)
    P = pd.DataFrame({nm: X.groupby("tag").pkt.sum().reindex(idx, fill_value=0.0) * 2.0 for nm, X in BOT.items()})
    pf = g97["pf"]
    print("\nEINZELN (1 MNQ je Bot, strenge Kosten, 2 Jahre Ticks):")
    for nm, X in BOT.items():
        x = X.pkt.to_numpy(); d = P[nm]; print(f"  {nm:26s} Trades {len(x):4d} | PF {pf(x):.2f} | $/Monat {d.sum() / 24:7.0f} | schlechtester Tag {d.min():6.0f} $ | "
                                                f"Sharpe/Jahr {d.mean() / d.std() * np.sqrt(252):.2f}")
    print("\nKORRELATION (Tages-$):"); print(P.corr().round(2).to_string())
    monat = (EPOCHE + pd.to_timedelta(kal, unit="D")).strftime("%Y-%m")
    zeilen = []
    for kname, cols in (("KERN A+B", ["A Eroeffnungsimpuls", "B MSNR-L1-Durchbruch"]), ("ERWEITERT A-E", list(BOT))):
        for k in (1, 2, 3, 4, 6):
            y = P[cols].sum(axis=1) * k; m = y.groupby(monat).sum(); dd = (y.cumsum() - y.cumsum().cummax()).min()
            zeilen.append({"Mischung": kname, "MNQ je Bot": k, "Monat Mittel $": round(m.mean()), "Monat Median $": round(m.median()), "schlechtester Monat $": round(m.min()),
                           "bester Monat $": round(m.max()), "Monate positiv %": round(100 * (m > 0).mean()), "Monate >= 2.000 $ %": round(100 * (m >= 2000).mean()),
                           "max. Rueckgang $": round(dd), "schlechtester Tag $": round(y.min()), "Sharpe/Jahr": round(y.mean() / y.std() * np.sqrt(252), 2)})
    M = pd.DataFrame(zeilen); print("\nEIGENES KONTO (Monate Dez 2024 - Nov 2026):"); print(M.to_string(index=False)); M.to_csv("nacht/r599_monate.csv", index=False)
    # MFFU Builder 50K, 70 $ einmalig je Versuch
    konto2 = g96["konto2_bauen"](); starts = [int(np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m_:02d}-01") - EPOCHE).days)[0]) for y, m_ in
                                              [(2024, 12)] + [(2025, q) for q in range(1, 12)]]
    zeilen = []
    for kname, cols in (("KERN A+B", ["A Eroeffnungsimpuls", "B MSNR-L1-Durchbruch"]), ("ERWEITERT A-E", list(BOT))):
        y = P[cols].sum(axis=1).to_numpy() / 2.0                                                    # Punkte je Tag (1 MNQ je Bot)
        for k in (2, 3, 4, 6):
            tr = {int(t): [(float(y[i] * k), 1.0)] for i, t in enumerate(kal) if y[i] != 0}; NET, MP, M2 = [], [], []
            for s in starts:
                ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=12) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
                mon, ev_, anz, erste = konto2(kal, tr, s, i1, 2.0)
                mm = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=q)).strftime("%Y-%m") for q in range(12)]
                aus = np.array([mon.get(q, [0, 0])[0] for q in mm]); geb = sum(v[1] for v in mon.values()); NET.append(aus.sum() - geb); MP.append((aus > 0).mean()); M2.append((aus >= 2000).mean())
            NET = np.array(NET); zeilen.append({"Mischung": kname, "MNQ je Bot": k, "Netto 12 Mon. Median $": round(np.median(NET)), "= je Monat $": round(np.median(NET) / 12),
                                                "schlechtester Start $": round(NET.min()), "bester Start $": round(NET.max()), "Monate mit Auszahlung %": round(100 * np.mean(MP)),
                                                "Monate >= 2.000 $ %": round(100 * np.mean(M2))})
    F = pd.DataFrame(zeilen); print("\nMFFU BUILDER 50K (70 $ einmalig je Versuch; 12 Starts Dez 2024 - Nov 2025, je 12 Monate):"); print(F.to_string(index=False))
    F.to_csv("nacht/r599_mffu.csv", index=False); print(f"Laufzeit {time.time() - t0:.0f}s")
