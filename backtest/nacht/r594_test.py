# r594: Einmaliger Test der 6 zugelassenen Regeln aus r593/r593b gemaess r594_vorab.json: gesperrtes Tick-Jahr 2 (10-s- und Tick-Ausfuehrung) + 16-Jahre-Preis-Fassungen.
import sys, os, json, time, itertools, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from lesen import lies
g3 = {"__name__": "modul"}; exec(open("nacht/r593_suchlauf.py").read().rsplit('if __name__ == "__main__":', 1)[0], g3)
g2 = {"__name__": "modul"}; exec(open("nacht/r592_volumenbruch.py").read().rsplit('if __name__ == "__main__":', 1)[0], g2)
g5 = g3["g5"]; pf = g3["pf"]; VB = json.load(open("nacht/r594_vorab.json")); SPLIT = g3["gb"]["SPLIT"]

def tick_ausf(trades_10s, roh_ev):
    """Gleiche Signale (Einstiegszeit, Richtung, Stop, Ausstieg) in echter Tick-Ausfuehrung."""
    out = []
    for ts, X in roh_ev.groupby("ts"):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(ts))).strftime("%Y-%m-%d"); f = g2["TICKS"].get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64)
        for _, e in X.iterrows():
            pnl, tx, art = g2["tick_trade"](t, p, int(e.t_ein) * 10**9, int(e.d), float(e.sl), int(e.t_aus) * 10**9)
            if np.isfinite(pnl): out.append({"ts": ts, "d": e.d, "pkt": pnl - g3["KOM"]})
    return pd.DataFrame(out)

def preis_signale(D, DB, fassung):
    """Preis-Fassungen je CME-Sitzung: Rueckgabe Liste (ts, jahr, x, j_ein, j_aus, atr)."""
    TS, MI = D["TS"], D["MI"]; C, O = D["C"], D["O"]; u, st = np.unique(TS, return_index=True); en = np.r_[st[1:], len(TS)]; out = []
    for ts, a, b in zip(u, st, en):
        if ts not in DB.index or not np.isfinite(DB.at[ts, "atr14_v"]): continue
        atr = DB.at[ts, "atr14_v"]; mi = MI[a:b]; idx = {int(m): a + k for k, m in enumerate(mi)}
        g = lambda m: idx.get(m)
        if fassung == "01p": j1, j2, je, ja = g(569), g(584), g(585), g(645)
        elif fassung in ("05p", "06p"): j1, j2, je, ja = a, g(564), g(565), g(630 if fassung == "05p" else 955); j1 = a if MI[a] >= 1080 else None
        else: j1, j2, je, ja = g(949), g(959), g(960), g(1005)
        if None in (j1, j2, je, ja) or ja <= je: continue
        x = (C[j2] - (O[j1] if fassung in ("05p", "06p") else C[j1])) / atr
        out.append((int(ts), int(D["JAHR"][je]), x, je, ja, atr))
    return pd.DataFrame(out, columns=["ts", "jahr", "x", "je", "ja", "atr"])

def preis_lauf(D, S, lo, hi, gegen, sl_atr, jahre, skal):
    kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); r = []; ausf = {}
    for _, s in S[(S.jahr >= jahre[0]) & (S.jahr <= jahre[1]) & ((S.x >= hi) | (S.x <= lo))].iterrows():
        d = 1 if s.x >= hi else -1; d = -d if gegen else d; f = kurs[s.jahr] / 20000.0 if skal else 1.0
        if s.jahr not in ausf: ausf[s.jahr] = g5["Ausfuehrung"](D, "min", f)
        e = ausf[s.jahr].handel(int(s.je), d, sl_abst=sl_atr * s.atr, ende=int(s.ja)); r.append(e["pnl_streng"] / f)
    return np.array(r)

if __name__ == "__main__":
    t0 = time.time(); pd.set_option("display.width", 250); thr = json.load(open("nacht/r593_schwellen.json"))
    atr = g5["tagesbalken"](g5["laden"]("daten/mnq_1m_db.parquet")).atr14_v
    # ---------------- (a) Tick-Jahr 2
    K2, E2 = g3["gb"]["laden"](bis=10**11, ab=SPLIT); SS2 = g3["sitzungen"](K2, atr)
    alle = dict(g3["REGELN"]); g3["REGELN"].clear(); g3["REGELN"].update({k: alle[k] for k in VB["regeln_tick"]})
    roh = g3["ereignisse"](SS2, E2); erg = g3["ausfuehren"](K2, roh, thr); R = g3["bewerten"](erg)
    zeilen = []
    for nm in VB["regeln_tick"]:
        X = erg[nm]; md = g3["REGELN"][nm][1]; lo, hi = thr[nm]
        ev = pd.DataFrame([dict(e, d=(1 if e["x"] >= hi else -1) * (1 if md == "x+" else -1)) for e in roh[nm] if e["x"] >= hi or e["x"] <= lo])
        ev = ev[ev.t_ein.isin(X.t_ein)] if len(X) else ev.iloc[:0]                               # exakt die ausgefuehrten Signale
        T = tick_ausf(X, ev); x10 = X.pkt.to_numpy() if len(X) else np.array([]); xt = T.pkt.to_numpy() if len(T) else np.array([])
        ok = len(x10) >= 50 and pf(x10) >= 1.10 and len(xt) >= 50 and pf(xt) >= 1.10
        zeilen.append({"Regel": nm, "N 10s": len(x10), "PF 10s": round(pf(x10), 2), "Pkt/Trade": round(x10.mean(), 2) if len(x10) else np.nan, "N Tick": len(xt),
                       "PF Tick": round(pf(xt), 2), "PF long": round(pf(X.pkt[X.d > 0].to_numpy()), 2), "PF short": round(pf(X.pkt[X.d < 0].to_numpy()), 2),
                       "Urteil Tick-Jahr 2": "BESTAETIGT" if ok else "nicht bestaetigt"})
    A = pd.DataFrame(zeilen); print("TICK-JAHR 2 (gesperrt bis jetzt):"); print(A.to_string(index=False)); A.to_csv("nacht/r594_tick_jahr2.csv", index=False)
    # ---------------- (b) 16 Jahre Preis-Fassungen
    DS = {k: g5["laden"](p) for k, p in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}; DBs = {k: g5["tagesbalken"](D) for k, D in DS.items()}
    ZR = (("NQ 2010-18", "nq", (2010, 2018)), ("MNQ 2019-22", "mnq", (2019, 2022)), ("MNQ 2023-26", "mnq", (2023, 2026))); zeilen = []
    a_dev, b_dev = (pd.Timestamp("2024-11-24") - pd.Timestamp("2000-01-01")).days, (pd.Timestamp("2025-11-24") - pd.Timestamp("2000-01-01")).days
    for fs, gegen, sl0 in (("01p", False, 0.25), ("05p", True, 0.25), ("06p", True, 0.25), ("07p", False, 0.15)):
        S = {k: preis_signale(D, DBs[k], fs) for k, D in DS.items()}; dev = S["mnq"][(S["mnq"].ts >= a_dev) & (S["mnq"].ts < b_dev)].x
        var = []
        for q, fk in itertools.product((0.15, 0.20, 0.30), (0.6, 1.0, 1.6)):
            lo, hi = float(dev.quantile(q)), float(dev.quantile(1 - q)); z = {"Fassung": fs, "Quantil": q, "Stop-Faktor": fk}
            for zr, key, jahre in ZR:
                x = preis_lauf(DS[key], S[key], lo, hi, gegen, sl0 * fk, jahre, key == "nq"); z[f"PF {zr}"] = round(pf(x), 3); z[f"N {zr}"] = len(x)
            var.append(z)
        V = pd.DataFrame(var); m = V[[f"PF {zr}" for zr, *_ in ZR]].min(axis=1); h = V[(V.Quantil == 0.20) & (V["Stop-Faktor"] == 1.0)].iloc[0]
        ok_h = all(h[f"PF {zr}"] >= 1.10 and h[f"N {zr}"] >= 100 for zr, *_ in ZR); ok_n = (m >= 1.05).mean() >= 0.5
        print(f"\n{fs} 16 Jahre:"); print(V.to_string(index=False))
        print(f"  Haupt: " + " | ".join(f"{zr} {h[f'PF {zr}']:.2f} (N {h[f'N {zr}']})" for zr, *_ in ZR) + f" | Varianten alle 3 >= 1,05: {100 * (m >= 1.05).mean():.0f} % "
              f"-> {'ROBUST' if ok_h and ok_n else 'NICHT robust'}")
        zeilen.append({"Fassung": fs, **{f"PF {zr}": h[f"PF {zr}"] for zr, *_ in ZR}, "Varianten ok %": round(100 * (m >= 1.05).mean()), "Urteil 16 J.": "ROBUST" if ok_h and ok_n else "NICHT robust"})
        V.to_csv(f"nacht/r594_16j_{fs}.csv", index=False)
    print("\nZUSAMMENFASSUNG 16 J.:"); print(pd.DataFrame(zeilen).to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
