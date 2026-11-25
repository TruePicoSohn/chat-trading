# r597b: Tick-Pruefbank Teil 2 (nur 2 Jahre MNQ-Ticks): (a) Nutzer-Pine-Strategien V3 Noise-Area, VB 85, V1 5-Min-ORB, V2 Gao - Signale aus den TICK-Minuten
# (daten/tick_1m_db.parquet), Ausfuehrung Tick fuer Tick (r585-Klasse, strenge Kosten); (b) alle 73 neuen Fluss-Regeln aus r593/r593b ueber BEIDE Jahre
# (10-s-Ausfuehrung wie in r593, Schwellen = Entwicklungsjahr) + Tick-Ausfuehrung derselben Signale. Gleiche Vorab-Huerde wie r597:
# N >= 100, PF >= 1,15, t >= 2,0, PF >= 1,0 in allen 4 Halbjahren.
import sys, json, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g97 = {"__name__": "modul"}; exec(open("nacht/r597_tickbank.py").read().rsplit('if __name__ == "__main__":', 1)[0], g97)
g5 = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g5)
pf, halbjahr, huerde = g97["pf"], g97["halbjahr"], g97["huerde"]

def kennz(fam, nm, x, tage):
    x = np.asarray(x, float); hj = halbjahr(np.asarray(tage, np.int64)); t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
    return {"Familie": fam, "Variante": nm, "N": len(x), "PF": pf(x) if len(x) else np.nan, "Pkt/Trade": x.mean() if len(x) else np.nan, "t": t,
            **{f"PF H{h + 1}": (pf(x[hj == h]) if (hj == h).any() else np.nan) for h in range(4)}}

if __name__ == "__main__":
    t0 = time.time(); pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 70); zeilen = []
    # (a) Pine-Strategien auf Tick-Minuten, Tick-Ausfuehrung
    D = g5["laden"](g97["PFAD"]); DB = g5["tagesbalken"](D)
    for nm, fn in (("V3 Noise-Area", lambda X: g5["v3_noise"](D, X, (2024, 2026))), ("VB 85", lambda X: g5["vb85"](D, X, DB, (2024, 2026))),
                   ("V1 5-Min-ORB", lambda X: g5["v1_orb"](D, X, (2024, 2026), 1.0)), ("V2 Gao", lambda X: g5["v2_gao"](D, X, (2024, 2026)))):
        E = fn(g5["Ausfuehrung"](D, "tick")); E = [e for e in E if e is not None]
        zeilen.append(kennz("Pine (r585)", nm + " (streng)", [e["pnl_streng"] for e in E], [e["tag"] for e in E]))
        zeilen.append(kennz("Pine (r585)", nm + " (TV-Kosten)", [e["pnl_tv"] for e in E], [e["tag"] for e in E]))
        print(f"  {nm}: {len(E)} Trades ({time.time() - t0:.0f}s)", flush=True)
    # (b) Fluss-Regeln r593 + r593b ueber beide Jahre
    g3 = {"__name__": "modul"}; exec(open("nacht/r593_suchlauf.py").read().rsplit('if __name__ == "__main__":', 1)[0], g3)
    g3b = {"__name__": "modul"}; exec(open("nacht/r593b_suchlauf2.py").read().rsplit('if __name__ == "__main__":', 1)[0], g3b)
    g94 = {"__name__": "modul"}; exec(open("nacht/r594_test.py").read().rsplit('if __name__ == "__main__":', 1)[0], g94)
    K, E2 = g3["gb"]["laden"](bis=10**11, ab=0)
    atr = g5["tagesbalken"](g5["laden"](g97["PFAD"])).atr14_v                                    # ATR aus den Tick-Minuten
    SS = g3["sitzungen"](K, atr); thr1 = json.load(open("nacht/r593_schwellen.json")); thr2 = json.load(open("nacht/r593b_schwellen.json"))
    roh1 = g3["ereignisse"](SS, E2); ev1 = {}
    for nm, ev in roh1.items():
        md = g3["REGELN"][nm][1]
        if md == "d": ev1[nm] = ev
        elif nm in thr1:
            lo, hi = thr1[nm]; ev1[nm] = [dict(e, d=(1 if e["x"] >= hi else -1) * (1 if md == "x+" else -1)) for e in ev if e["x"] >= hi or e["x"] <= lo]
    roh2 = g3b["ereignisse2"](g3b["g3"]["sitzungen"](K, atr)); ev2 = g3b["richtung"](roh2, thr2)
    alle = {**ev1, **ev2}
    for nm in alle: g3["REGELN"][nm] = (None, "d")
    erg = g3["ausfuehren"](K, alle, {})
    print(f"  Fluss-Regeln 10-s fertig ({time.time() - t0:.0f}s)", flush=True)
    for nm, X in erg.items():
        if len(X) == 0: zeilen.append({"Familie": "Fluss (r593)", "Variante": nm + " [10s]", "N": 0}); continue
        zeilen.append(kennz("Fluss (r593)", nm + " [10s]", X.pkt, X.ts))
        ev = pd.DataFrame(alle[nm]); ev = ev[ev.t_ein.isin(X.t_ein)]
        if len(X) >= 100 and pf(X.pkt.to_numpy()) >= 1.05:                                        # Tick-Ausfuehrung fuer aussichtsreiche
            T = g94["tick_ausf"](X, ev)
            if len(T): zeilen.append(kennz("Fluss (r593)", nm + " [Tick]", T.pkt, T.ts))
    R = pd.DataFrame(zeilen); R["Kandidat"] = huerde(R.fillna({"N": 0})); R.to_csv("nacht/r597b_tickbank2.csv", index=False)
    print(R.round(2).to_string(index=False)); print(f"\nTICK-KANDIDATEN: {int(R.Kandidat.sum())}"); print(R[R.Kandidat].round(2).to_string(index=False))
    print(f"Laufzeit {time.time() - t0:.0f}s")
