# r592: "Volumen-Bruch" - aus dem Tick-Marktbild r591b (Entwicklungsjahr): der ERSTE Bruch eines Tages-Levels (Eroeffnungsspanne 09:30-09:45, Overnight-Hoch/-Tief,
# Vortages-RTH-Hoch/-Tief) laeuft nur dann weiter, wenn beim Bruch viel Volumen handelt (oberes Drittel: +12 Pkt nach 15 Min, +20 nach 60 Min, beide Richtungen);
# ohne Volumen ~0. Grossauftraege und Netto-Kaufdruck sagten dagegen nichts voraus.
# Regel: 09:45-15:30, je Level nur der erste Bruch (Level bei 09:45 noch nicht ueberschritten); Volumen-Faktor = Volumen der Bruch-Kerze(n) / mittleres Volumen
#   gleicher Laenge in den 30 Min davor; >= Schwelle (oberes Drittel im ENTWICKLUNGSJAHR) -> Einstieg in Bruchrichtung am Ende des Messfensters, Zeitausstieg nach
#   HALTE Min (spaetestens 15:55), Schutzstop k x ATR14 (Vortag) vom Einstieg. Eine Position gleichzeitig, max. 3 Trades/Tag.
# Ticks: Fenster 30 s (Bruch-10-s-Kerze + 20 s), Einstieg 1. Trade danach +1 Tick, Stop-Fill Tradepreis -1 Tick, Zeitausstieg 1. Trade ab Endzeit -1 Tick, Kommission 1,24 Pkt.
# Minuten (16 Jahre): Fenster = Bruch-Minute, Einstieg Eroeffnung der naechsten Minute, Ausfuehrung/Kosten wie r585 (streng 1,74 Pkt, NQ kursproportional).
# Modus "entwicklung": nur Entwicklungsjahr (Ticks) -> Wahl von Stop/Haltedauer. Modus "test": gesperrtes Tick-Jahr 2 + 16 Jahre Minuten + Nachbarschaft (VORAB in r592_vorab.json).
import sys, os, glob, json, time, itertools, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
from lesen import lies
gb = {"__name__": "modul"}; exec(open("nacht/r591b_wer_wann_wie.py").read().split('if __name__ == "__main__":')[0], gb)
g5 = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g5)
TICKS = {os.path.basename(f)[:10]: f for f in glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet")}
SPLIT = gb["SPLIT"]; KOM = 1.24; TICK = 0.25; pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
LEVELS = ("OR15-Hoch", "OR15-Tief", "Overnight-Hoch", "Overnight-Tief", "Vortageshoch", "Vortagestief")

def atr_tabelle():
    """ATR14 (RMA) der CME-Tage aus den Minutendaten MNQ, vom Vortag; Schluessel = NY-Kalendertag (TAG) der RTH-Sitzung."""
    D = g5["laden"]("daten/mnq_1m_db.parquet"); DB = g5["tagesbalken"](D); return DB.atr14_v

def signale_tick(K, atr, schwelle):
    """Signale aus 10-s-Kerzen (nur Vergangenheit bis zum Ende des 30-s-Fensters). Rueckgabe DataFrame t_ein (s), d, level, vf, atr."""
    R = K[K.rth]; rth_hl = R.groupby("ts").agg(h=("ha", "max"), l=("la", "min"))
    on = K[K.sek >= 18 * 3600].groupby("ts").agg(h=("ha", "max"), l=("la", "min")).join(K[K.sek < 34200].groupby("ts").agg(h2=("ha", "max"), l2=("la", "min")), how="outer")
    on_h = on[["h", "h2"]].max(axis=1); on_l = on[["l", "l2"]].min(axis=1)
    orr = K[(K.sek >= 34200) & (K.sek < 35100)].groupby("ts").agg(h=("ha", "max"), l=("la", "min"))
    tage = sorted(rth_hl.index); vor = {t: tage[i - 1] for i, t in enumerate(tage) if i > 0}
    T = K.t.to_numpy(); CA = K.ca.to_numpy(); HA = K.ha.to_numpy(); LA = K.la.to_numpy(); V = K.v.to_numpy().astype(float); SEK = K.sek.to_numpy(); TS = K.ts.to_numpy()
    st = np.flatnonzero(np.r_[True, TS[1:] != TS[:-1]]); en = np.r_[st[1:], len(TS)]; out = []
    for a, b in zip(st, en):
        ts = TS[a]
        if ts not in vor or ts not in orr.index or ts not in atr.index or not np.isfinite(atr[ts]): continue
        lv = {"Vortageshoch": (rth_hl.at[vor[ts], "h"], 1), "Vortagestief": (rth_hl.at[vor[ts], "l"], -1), "Overnight-Hoch": (on_h.get(ts, np.nan), 1),
              "Overnight-Tief": (on_l.get(ts, np.nan), -1), "OR15-Hoch": (orr.at[ts, "h"], 1), "OR15-Tief": (orr.at[ts, "l"], -1)}
        ii = np.arange(a, b); fen = ii[(SEK[ii] >= 35100) & (SEK[ii] < 55800)]
        if len(fen) == 0: continue
        for nm, (L, d) in lv.items():
            if not np.isfinite(L): continue
            j0 = fen[0]
            if (d == 1 and CA[j0 - 1] > L) or (d == -1 and CA[j0 - 1] < L): continue
            hit = fen[(HA[fen] >= L + TICK)] if d == 1 else fen[(LA[fen] <= L - TICK)]
            if len(hit) == 0: continue
            j = hit[0]; j3 = min(j + 2, b - 1)
            if j - a <= 30: continue
            vf = V[j:j3 + 1].sum() / (V[max(a, j - 180):j].mean() * 3)
            out.append({"ts": ts, "t_ein": int(T[j3]) + 10, "d": d, "level": nm, "vf": vf, "atr": float(atr[ts]), "lv": L})
    return pd.DataFrame(out)

@numba.njit
def tick_trade(t, p, t_ein, d, sl_k_atr, t_aus):
    """Einstieg 1. Trade ab t_ein (+1 Tick); Stop (Abstand sl_k_atr vom Fill, NaN = keiner): 1. Trade auf/hinter Stop, Fill Trade -1 Tick; Zeit: 1. Trade ab t_aus, -1 Tick."""
    k0 = np.searchsorted(t, t_ein)
    if k0 >= len(t): return np.nan, 0, 0
    e = p[k0] + d * 0.25; sl = e - d * sl_k_atr if sl_k_atr == sl_k_atr else np.nan
    for k in range(k0 + 1, len(t)):
        if t[k] >= t_aus: return (p[k] - d * 0.25 - e) * d, t[k], 3
        if sl == sl and ((d == 1 and p[k] <= sl) or (d == -1 and p[k] >= sl)): return (p[k] - d * 0.25 - e) * d, t[k], 1
    return np.nan, 0, 0

def tick_lauf(S, varianten):
    """S: Signale; varianten: {name: (schwelle, sl_k, halte_min)}. Je Variante eine Position gleichzeitig, max. 3/Tag. Rueckgabe {name: DataFrame Trades}."""
    erg = {nm: [] for nm in varianten}; S = S.sort_values("t_ein")
    for ts, X in S.groupby("ts"):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(ts))).strftime("%Y-%m-%d"); f = TICKS.get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64)
        t_schluss = int(pd.Timestamp(f"{dat} 15:55", tz="America/New_York").tz_convert("UTC").value)
        for nm, (schw, slk, halte) in varianten.items():
            frei = 0; n = 0
            for _, s in X.iterrows():
                if s.vf < schw or n >= 3 or s.t_ein * 10**9 < frei: continue
                t_aus = min(s.t_ein * 10**9 + halte * 60 * 10**9, t_schluss)
                pnl, tx, art = tick_trade(t, p, s.t_ein * 10**9, int(s.d), slk * s.atr if slk else np.nan, t_aus)
                if not np.isfinite(pnl): continue
                erg[nm].append({"ts": ts, "level": s.level, "d": s.d, "pkt": pnl - KOM, "R": (pnl - KOM) / (slk * s.atr) if slk else np.nan, "art": art}); frei = tx; n += 1
    return {nm: pd.DataFrame(v) for nm, v in erg.items()}

def signale_min(D, DB):
    """Minuten-Fassung (nur Vergangenheit bis Ende der Bruch-Minute): je CME-Sitzung Vortages-RTH-Hoch/-Tief, Overnight (Sitzung vor 09:30), OR15 (09:30-09:44)."""
    TS, MI, H, L, C, V = D["TS"], D["MI"], D["H"], D["L"], D["C"], D["V"]; u, st = np.unique(TS, return_index=True); en = np.r_[st[1:], len(TS)]
    out = []; vor_rth = None
    for ts, a, b in zip(u, st, en):
        ii = np.arange(a, b); mi = MI[ii]; rth = ii[(mi >= 570) & (mi < 960)]; on = ii[(mi < 570) | (mi >= 1080)]; orr = ii[(mi >= 570) & (mi < 585)]
        fen = ii[(mi >= 585) & (mi < 930)]
        if vor_rth is not None and len(orr) and len(fen) and ts in DB.index and np.isfinite(DB.at[ts, "atr14_v"]):
            lv = {"Vortageshoch": (vor_rth[0], 1), "Vortagestief": (vor_rth[1], -1), "OR15-Hoch": (H[orr].max(), 1), "OR15-Tief": (L[orr].min(), -1)}
            if len(on): lv.update({"Overnight-Hoch": (H[on].max(), 1), "Overnight-Tief": (L[on].min(), -1)})
            j0 = fen[0]
            for nm, (Lv, d) in lv.items():
                if j0 - 1 < a or (d == 1 and C[j0 - 1] > Lv) or (d == -1 and C[j0 - 1] < Lv): continue
                hit = fen[H[fen] >= Lv + TICK] if d == 1 else fen[L[fen] <= Lv - TICK]
                if len(hit) == 0: continue
                j = int(hit[0])
                if j - a < 30 or j + 1 >= b: continue
                out.append({"ts": int(ts), "j": j, "d": d, "level": nm, "vf": V[j] / max(V[j - 30:j].mean(), 1e-9), "atr": float(DB.at[ts, "atr14_v"]), "jahr": int(D["JAHR"][j])})
        if len(rth): vor_rth = (H[rth].max(), L[rth].min())
    return pd.DataFrame(out)

def min_lauf(D, S, schw, slk, halte, jahre, skal):
    """Minuten-Ausfuehrung wie r585 (Einstieg Eroeffnung j+1, Pfad O->naeheres Extrem->anderes->C, strenge Kosten), NQ kursproportional auf 20.000 normiert."""
    kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); MI = D["MI"]; TS = D["TS"]; erg = []
    X = S[(S.jahr >= jahre[0]) & (S.jahr <= jahre[1]) & (S.vf >= schw)].sort_values("j"); ausf = {}
    for ts, G in X.groupby("ts"):
        frei = -1; n = 0
        for _, s in G.iterrows():
            j1 = int(s.j) + 1
            if n >= 3 or j1 <= frei or MI[j1] >= 955 or TS[j1] != ts: continue
            f = kurs[s.jahr] / 20000.0 if skal else 1.0
            if s.jahr not in ausf: ausf[s.jahr] = g5["Ausfuehrung"](D, "min", f)
            e = j1 + 1
            while e < len(MI) and TS[e] == ts and MI[e] < 955 and e < j1 + halte: e += 1
            r = ausf[s.jahr].handel(j1, int(s.d), sl_abst=slk * s.atr, ende=e)
            erg.append({"ts": ts, "jahr": s.jahr, "level": s.level, "d": s.d, "pkt": r["pnl_streng"] / f, "R": r["pnl_streng"] / (slk * s.atr), "art": r["art"]})
            frei = r["aus_minute"]; n += 1
    return pd.DataFrame(erg)

def kennz(X):
    if len(X) == 0: return {"N": 0}
    x = X.pkt.to_numpy(); tg = X.groupby("ts").pkt.sum()
    return {"N": len(x), "PF": round(pf(x), 2), "Pkt/Trade": round(x.mean(), 2), "Treffer %": round(100 * (x > 0).mean()), "PF long": round(pf(X.pkt[X.d > 0].to_numpy()), 2),
            "PF short": round(pf(X.pkt[X.d < 0].to_numpy()), 2), "PF in R": round(pf(X.R.to_numpy()), 2) if X.R.notna().any() else np.nan,
            "Stop-Anteil %": round(100 * (X.art == 1).mean())}

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "entwicklung"; t0 = time.time(); atr = atr_tabelle()
    if modus == "entwicklung":
        K, _ = gb["laden"](); S = signale_tick(K, atr, 0.0); schw = float(S.vf.quantile(2 / 3))
        print(f"Entwicklungsjahr: {len(S)} erste Level-Brueche, Volumen-Faktor-Schwelle (oberes Drittel) = {schw:.3f}", flush=True)
        var = {}
        for slk, halte in itertools.product((0, 0.10, 0.15, 0.25), (30, 60, 90)): var[f"Stop {slk} ATR / {halte} Min"] = (schw, slk, halte)
        var["OHNE Volumen-Filter, Stop 0,15 / 60"] = (0.0, 0.15, 60); var["NUR wenig Volumen (Gegenprobe) 0,15 / 60"] = (-1, 0.15, 60)
        S_w = S[S.vf < S.vf.quantile(1 / 3)].assign(vf=0.0)                                      # Gegenprobe: unteres Drittel, ohne Schwelle
        T = tick_lauf(S, {k: v for k, v in var.items() if v[0] >= 0}); T.update(tick_lauf(S_w, {"NUR wenig Volumen (Gegenprobe) 0,15 / 60": (0.0, 0.15, 60)}))
        R = pd.DataFrame({nm: kennz(X) for nm, X in T.items()}).T; pd.set_option("display.width", 250); print(R.to_string())
        R.to_csv("nacht/r592_entwicklung.csv"); json.dump({"schwelle_tick_30s": schw}, open("nacht/r592_schwelle.json", "w"))
    if modus == "test":
        VB = json.load(open("nacht/r592_vorab.json")); H = VB["haupt"]; NB = VB["nachbarn"]; pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
        hk = (H["schwelle_quantil_entwicklung"], H["stop_atr"], H["halte_min"]); kombis = list(itertools.product(NB["schwelle_quantil_entwicklung"], NB["stop_atr"], NB["halte_min"]))
        # (a) gesperrtes Tick-Jahr 2 - Schwellen aus dem Entwicklungsjahr (Quantile der 30-s-Faktoren)
        Kd, _ = gb["laden"](); Sd = signale_tick(Kd, atr, 0.0); qd = {q: float(Sd.vf.quantile(q)) for q in NB["schwelle_quantil_entwicklung"]}; del Kd
        assert abs(qd[H["schwelle_quantil_entwicklung"]] - VB["schwelle_tick_30s_entwicklung"]) < 1e-3, "Schwelle weicht von der Vorab-Festlegung ab"
        K2, _ = gb["laden"](bis=10**11, ab=SPLIT); S2 = signale_tick(K2, atr, 0.0)
        print(f"TICK-JAHR 2 (gesperrt bis jetzt): {K2.ts.nunique()} Sitzungen, {len(S2)} erste Level-Brueche; Schwellen (Entwicklung) {qd}", flush=True); del K2
        T2 = tick_lauf(S2, {f"{q:.2f}/{s}/{h}": (qd[q], s, h) for q, s, h in kombis})
        R2 = pd.DataFrame({nm: kennz(X) for nm, X in T2.items()}).T; hn = f"{hk[0]:.2f}/{hk[1]}/{hk[2]}"
        print(R2.to_string()); R2.to_csv("nacht/r592_test_tick_jahr2.csv")
        r = kennz(T2[hn]); ok2 = r["N"] >= 100 and r["PF"] >= 1.10
        print(f"\nHAUPTVARIANTE Tick-Jahr 2: {r} -> VORAB-URTEIL: {'BESTAETIGT' if ok2 else 'NICHT bestaetigt'}\n", flush=True)
        # (b) 16 Jahre Minuten
        DS = {k: g5["laden"](p) for k, p in (("nq", "daten/nq_1m_db.parquet"), ("mnq", "daten/mnq_1m_db.parquet"))}; DBs = {k: g5["tagesbalken"](D) for k, D in DS.items()}
        SM = {k: signale_min(D, DBs[k]) for k, D in DS.items()}
        dev = SM["mnq"][(SM["mnq"].ts >= (pd.Timestamp("2024-11-24") - pd.Timestamp("2000-01-01")).days) & (SM["mnq"].ts < (pd.Timestamp("2025-11-24") - pd.Timestamp("2000-01-01")).days)]
        qm = {q: float(dev.vf.quantile(q)) for q in NB["schwelle_quantil_entwicklung"]}; print(f"Minuten-Fassung: Schwellen aus dem Entwicklungsjahr {qm}", flush=True)
        ZR = (("NQ 2010-18", "nq", (2010, 2018)), ("MNQ 2019-22", "mnq", (2019, 2022)), ("MNQ 2023-26", "mnq", (2023, 2026))); zeilen = []; haupt_tr = []
        for q, s, h in kombis:
            z = {"Schwelle-Quantil": q, "Stop ATR": s, "Halte Min": h}
            for zr, key, jahre in ZR:
                X = min_lauf(DS[key], SM[key], qm[q], s, h, jahre, key == "nq"); x = X.pkt.to_numpy() if len(X) else np.array([])
                z[f"PF {zr}"] = round(pf(x), 3) if len(x) else np.nan; z[f"N {zr}"] = len(x)
                if (q, s, h) == hk: haupt_tr.append(X.assign(zr=zr))
            zeilen.append(z)
        R = pd.DataFrame(zeilen); R.to_csv("nacht/r592_test_16j_nachbarn.csv", index=False); print(R.to_string(index=False))
        pfc = [f"PF {zr}" for zr, *_ in ZR]; m = R[pfc].min(axis=1); hz = R[(R["Schwelle-Quantil"] == hk[0]) & (R["Stop ATR"] == hk[1]) & (R["Halte Min"] == hk[2])].iloc[0]
        ok_h = all(hz[f"PF {zr}"] >= 1.10 and hz[f"N {zr}"] >= 100 for zr, *_ in ZR); ok_n = (m >= 1.05).mean() >= 0.5 and m.median() >= 1.05
        print(f"\nHauptvariante 16 J.: " + " | ".join(f"{zr} PF {hz[f'PF {zr}']:.2f} (N {hz[f'N {zr}']})" for zr, *_ in ZR))
        print(f"Nachbarn: alle 3 >= 1,05: {100 * (m >= 1.05).mean():.0f} % | Median schwaechster {m.median():.2f} -> VORAB-URTEIL 16 J.: {'ROBUST' if (ok_h and ok_n) else 'NICHT robust'}"
              f" (Hauptvariante {'ok' if ok_h else 'verfehlt'}, Nachbarschaft {'ok' if ok_n else 'verfehlt'})")
        HT = pd.concat(haupt_tr); HT.to_csv("nacht/r592_trades_haupt_16j.csv", index=False)
        print("Hauptvariante je Jahr (PF):", " ".join(f"{y}:{pf(X.pkt.to_numpy()):.2f}" for y, X in HT.groupby("jahr")))
        for zr, X in HT.groupby("zr", sort=False): print(f"  {zr}: long PF {pf(X.pkt[X.d > 0].to_numpy()):.2f} | short PF {pf(X.pkt[X.d < 0].to_numpy()):.2f} | PF in R {pf(X.R.to_numpy()):.2f} | "
                                                        f"je Level: " + ", ".join(f"{lv} {pf(Y.pkt.to_numpy()):.2f}" for lv, Y in X.groupby("level")))
    print(f"Laufzeit {time.time() - t0:.0f}s")
