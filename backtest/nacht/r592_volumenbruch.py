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
    print(f"Laufzeit {time.time() - t0:.0f}s")
