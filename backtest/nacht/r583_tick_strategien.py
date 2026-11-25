# r583: Strategien aus den eigenen Tick-Indikatoren (r582), VORAB festgelegt nach Sicht NUR auf Block 0+1. Block 2 (2026-09-21..11-23, 55 Tage) = EINMALIGER Test.
#   T1 Grossauftrags-Fluss: Netto-Volumen der Auftraege >= 10 Kontrakte (letzte 60 Min) im oberen Zehntel -> long, unteres -> short.
#   T2 Momentum 60: 60-Min-Rendite (in 60-Min-Streuung) oberes/unteres Zehntel -> folgen.
#   T3 Absorption ("Fluss ohne Preis 60"): viel aggressiver Kauf ohne Kursanstieg (oberes Zehntel) -> short, gespiegelt long.
#   T4 Mischung: Mittel der z-Werte von T1, T2 und -T3 -> oberes/unteres Zehntel.
# Zehntel-Grenzen und z-Parameter NUR aus Block 0+1 (RTH 09:35-15:00, nach 10 Anlauftagen je Block). Signal am Minutenende 09:35-15:00, Einstieg zum naechsten Trade
#   (+1 Tick Schlupf), Haltedauer 30 Min (Zeitausstieg, spaetestens 15:55), Schutzstop 2,5 x 60-Min-Streuung x Wurzel(30), Kommission 1,24 Pkt.
#   Eine Position je Strategie, max. 3 Trades/Tag. Gegenkontrolle: Gegenrichtung zum selben Einstiegszeitpunkt.
# VORAB-URTEIL je Strategie: bestaetigt, wenn PF >= 1,10 in Block 0 UND Block 1 (Entwicklung) UND Block 2 (Test) mit N >= 50 im Test.
import sys, os, glob, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
from lesen import lies
g2 = {"__name__": "modul"}; exec(open("nacht/r582_tick_analyse.py").read().split('if __name__ == "__main__":')[0], g2)
g9 = {"__name__": "modul"}; exec(open("nacht/r579_tick_fvg.py").read().split('if __name__ == "__main__":')[0], g9); tick_ausstieg = g9["tick_ausstieg"]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); KOM = 1.24; HALTE = 30

def signale_alle(K):
    R = {}
    for b in sorted(K.block.unique()):
        B = K[K.block == b].reset_index(drop=True); F = g2["merkmale"](B); mi = B.mi.to_numpy(); tage = np.unique(B.tag[(mi >= 570) & (mi < 960)])
        ok = (mi >= 575) & (mi < 900) & np.isin(B.tag, tage[10:]); sd = pd.Series(np.r_[np.nan, np.diff(B.c_a.to_numpy())]).rolling(60, min_periods=30).std().to_numpy()
        R[b] = (B, {"T1": F["Gross-Imbalance 60"], "T2": F["Rendite 60"], "T3": -F["Fluss ohne Preis 60"]}, ok, sd)
    # z-Parameter und Zehntel-Grenzen NUR aus Block 0+1
    par = {}
    for k in ("T1", "T2", "T3"):
        x = np.concatenate([R[b][1][k][R[b][2]] for b in (0, 1)]); x = x[np.isfinite(x)]; par[k] = (x.mean(), x.std())
    for b in R:
        R[b][1]["T4"] = np.mean(np.c_[[(R[b][1][k] - par[k][0]) / par[k][1] for k in ("T1", "T2", "T3")]].T, axis=1)
    gr = {}
    for k in ("T1", "T2", "T3", "T4"):
        x = np.concatenate([R[b][1][k][R[b][2]] for b in (0, 1)]); x = x[np.isfinite(x)]; gr[k] = tuple(np.quantile(x, [0.1, 0.9]))
    return R, gr

def tick_ausfuehrung(B, sig, ok, sd, grenzen):
    """sig: {Name: Wert je Minute}. Rueckgabe {Name: (mit, gegen)} je Trade in Pkt nach Kosten."""
    T = B.t.to_numpy(np.int64); OFF = B.off.to_numpy(); tag = B.tag.to_numpy(); mi = B.mi.to_numpy(); erg = {k: ([], []) for k in sig}
    for tg in np.unique(tag[ok]):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(tg))).strftime("%Y-%m-%d"); f = g2["TICKS"].get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64)
        t1555 = int(pd.Timestamp(f"{dat} 15:55", tz="America/New_York").tz_convert("UTC").value); idx = np.flatnonzero((tag == tg) & ok)
        for k, x in sig.items():
            lo, hi = grenzen[k]; frei = 0; n = 0
            for i in idx:
                if not np.isfinite(x[i]) or not np.isfinite(sd[i]) or (lo < x[i] < hi): continue
                d = 1 if x[i] >= hi else -1; t_sig = (int(T[i]) + 60) * 10**9
                if t_sig < frei or n >= 3: continue
                k0 = np.searchsorted(t, t_sig)
                if k0 >= len(t): continue
                fe = p[k0] + d * 0.25; abst = 2.5 * sd[i] * np.sqrt(HALTE); t_aus = min(t_sig + HALTE * 60 * 10**9, t1555)
                r_m, kx = tick_ausstieg(t, p, k0, d, fe, fe - d * abst, 0.0, t_aus)
                if np.isnan(r_m): continue
                fg = p[k0] - d * 0.25; r_g, _ = tick_ausstieg(t, p, k0, -d, fg, fg + d * abst, 0.0, t_aus)
                erg[k][0].append(r_m - KOM); erg[k][1].append(r_g - KOM); frei = int(t[kx]) + 1; n += 1
    return {k: (np.array(a), np.array(b)) for k, (a, b) in erg.items()}

if __name__ == "__main__":
    t0 = time.time(); K = pd.read_parquet(g2["ZIEL"]); R, gr = signale_alle(K); print("Zehntel-Grenzen (aus Block 0+1):", {k: tuple(round(v, 3) for v in g) for k, g in gr.items()}, flush=True)
    zeilen = []
    for b in (0, 1, 2):
        B, sig, ok, sd = R[b]; E = tick_ausfuehrung(B, sig, ok, sd, gr); nt = len(np.unique(B.tag[ok]))
        for k, (m, g) in E.items():
            zeilen.append({"Strategie": k, "Block": b if b < 2 else "2 = TEST", "N": len(m), "Trades/Tag": round(len(m) / nt, 2), "PF": round(pf(m), 2), "Pkt/Trade": round(m.mean(), 2),
                           "$ je MNQ": round(m.sum() * 2), "PF gegen": round(pf(g), 2)})
        print(f"Block {b} fertig ({time.time() - t0:.0f}s)", flush=True)
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r583_tick_strategien.csv", index=False); pd.set_option("display.width", 200); print(Z.to_string(index=False))
    for k in ("T1", "T2", "T3", "T4"):
        X = Z[Z.Strategie == k]; ok_ = (X.PF >= 1.10).all() and X[X.Block == "2 = TEST"].N.iloc[0] >= 50
        print(f"VORAB-URTEIL {k}: {'BESTAETIGT' if ok_ else 'nicht bestaetigt'} (PF je Block {X.PF.tolist()})")
    print(f"Laufzeit {time.time() - t0:.0f}s")
