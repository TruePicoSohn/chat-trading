# r598: NEUE Footprint-Strategien (nur 2 Jahre MNQ-Ticks). Je 5-Min-Kerze (RTH) und Preisstufe: Kaeufer-Aggression (Ask) und Verkaeufer-Aggression (Bid) aus den Ticks.
# Diagonale Imbalance (Footprint-Konvention): Kauf-Imbalance an Preis p, wenn Ask(p) >= 3 x Bid(p - 1 Tick) und Ask(p) >= 20; Verkauf-Imbalance spiegelbildlich.
#   FP1 Gestapelte Imbalancen (>= 3 Stufen in Folge) -> Zone; Limit am Zonenrand binnen 60 Min (Retest), Stop 2 Ticks hinter der Zone, Ziel 2R.
#   FP2 Gestapelte Imbalancen -> Markt in Stapelrichtung zur naechsten Minute, Stop 2 Ticks hinter dem Stapel, Ziel 2R.
#   FP3 Erschoepfungs-Print: Kerze steigt (Schluss > Eroeffnung), am Hoch handeln <= 5 Kontrakte Kauf-Aggression, Schluss in unterer Kerzenhaelfte -> short, Stop Hoch + 2 Ticks, 2R.
#   FP4 Absorption am Kerzenrand: an den 2 tiefsten Preisen >= 25 % des Kerzenvolumens als VERKAUFS-Aggression, Schluss in oberer Haelfte -> long, Stop Tief - 2 Ticks, 2R.
#   FP5 Delta-Umkehr (gefangene Kaeufer): Kerze 1 Delta >= +30 % des Volumens, Kerze 2 Delta <= -30 % und Hoch(2) > Hoch(1) -> short, Stop Hoch(2) + 2 Ticks, 2R.
#   FP6 POC am Rand: Kerze steigt und Preis mit hoechstem Volumen im oberen Viertel -> short (Kaeufer oben absorbiert), Stop Hoch + 2 Ticks, 2R; FP6b gleiches -> long.
#   Alle spiegelbildlich; Ziel zusaetzlich "15:55" (rr 0) als zweite Variante; Zeitebenen 5 und 15 Min. Signale 09:35-15:00.
# Auswertung wie r597 (Minutenpfad auf Tick-Kerzen, dann Tick-Ausfuehrung, Huerde N >= 100, PF >= 1,15, t >= 2, 4 Halbjahre >= 1; "gegen" als Zufalls-Eichung).
import sys, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from lesen import lies
g97 = {"__name__": "modul"}; exec(open("nacht/r597_tickbank.py").read().rsplit('if __name__ == "__main__":', 1)[0], g97)
import ict_lib as I
TK = 0.25

def footprint_tag(dd, t_rth0, tf):
    """Footprint je tf-Min-Kerze (RTH 09:30-16:00) eines Tages. Rueckgabe Liste je Kerze: dict(t0, o, h, l, c, v, delta, ask{stufe}, bid{stufe})."""
    t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(); q = dd["size"].to_numpy(np.int64); sd = dd.side.to_numpy()
    m = (t >= t_rth0) & (t < t_rth0 + 390 * 60 * 10**9); t, p, q, sd = t[m], p[m], q[m], sd[m]
    if len(t) == 0: return []
    b = (t - t_rth0) // (tf * 60 * 10**9); st = np.flatnonzero(np.r_[True, b[1:] != b[:-1]]); en = np.r_[st[1:], len(t)]; out = []
    for a, e in zip(st, en):
        pi = np.round(p[a:e] / TK).astype(np.int64); qq = q[a:e]; ss = sd[a:e]; lo = pi.min(); n = pi.max() - lo + 1
        ask = np.bincount(pi[ss == "B"] - lo, weights=qq[ss == "B"], minlength=n); bid = np.bincount(pi[ss == "A"] - lo, weights=qq[ss == "A"], minlength=n)
        out.append(dict(t0=t_rth0 + int(b[a]) * tf * 60 * 10**9, o=p[a], h=p[a:e].max(), l=p[a:e].min(), c=p[e - 1], v=qq.sum(), delta=ask.sum() - bid.sum(), lo=lo, ask=ask, bid=bid))
    return out

def stapel(ask, bid, seite, k=3, faktor=3.0, mind=20):
    """Laengster Stapel diagonaler Imbalancen; Rueckgabe (start, ende) Stufen-Index oder None."""
    n = len(ask)
    if seite == 1: imb = np.r_[False, (ask[1:] >= faktor * bid[:-1]) & (ask[1:] >= mind)]
    else: imb = np.r_[(bid[:-1] >= faktor * ask[1:]) & (bid[:-1] >= mind), False]
    best = None; i = 0
    while i < n:
        if imb[i]:
            j = i
            while j + 1 < n and imb[j + 1]: j += 1
            if j - i + 1 >= k and (best is None or j - i > best[1] - best[0]): best = (i, j)
            i = j + 1
        else: i += 1
    return best

def setups(PFAD):
    T = pd.read_parquet(PFAD, columns=["t", "c", "c_adj"]); Tmin = T.t.to_numpy(np.int64); OFF = (T.c_adj - T.c).to_numpy()
    roh = {}
    def add(nm, pl, d, typ, ent, stp, rr, abl):
        roh.setdefault(nm, []).append((pl, d, typ, ent, stp, rr, abl))
    for z, (dat, f) in enumerate(sorted(g97["TICKS"].items())):
        dd = lies(f); t_rth0 = int(pd.Timestamp(f"{dat} 09:30", tz="America/New_York").tz_convert("UTC").value)
        for tf in (5, 15):
            B = footprint_tag(dd, t_rth0, tf)
            for i, k in enumerate(B):
                t_end = k["t0"] + tf * 60 * 10**9                                                           # Kerzenende = Entscheidung
                mi_end = (t_end - t_rth0) // (60 * 10**9) + 570
                if mi_end < 575 or mi_end > 900 or k["v"] <= 0: continue
                pl = int(np.searchsorted(Tmin, t_end // 10**9))                                               # naechste Minute
                if pl >= len(Tmin) or Tmin[pl] * 10**9 - t_end > 120 * 10**9: continue
                off = OFF[pl]; abl60 = int(np.searchsorted(Tmin, t_end // 10**9 + 3600)); lo = k["lo"]
                for rr, zn in ((2.0, "2R"), (0.0, "15:55")):
                    for s_, d in ((1, 1), (-1, -1)):
                        sx = stapel(k["ask"], k["bid"], s_)
                        if sx is not None:
                            z_lo, z_hi = (lo + sx[0]) * TK, (lo + sx[1]) * TK
                            ent = z_hi if d == 1 else z_lo; stp = (z_lo - 2 * TK) if d == 1 else (z_hi + 2 * TK)
                            add(f"FP1 Stapel-Retest {tf}m Ziel {zn}", pl, d, 0, ent + off, stp + off, rr, abl60)
                            add(f"FP2 Stapel folgen {tf}m Ziel {zn}", pl, d, 1, 0.0, stp + off, rr, pl + 1)
                    rng = k["h"] - k["l"]
                    if rng > 0:
                        hi_i, lo_i = int(round(k["h"] / TK)) - lo, int(round(k["l"] / TK)) - lo
                        if k["c"] > k["o"] and k["ask"][hi_i] <= 5 and k["c"] < k["l"] + 0.5 * rng:
                            add(f"FP3 Erschoepfung am Extrem {tf}m Ziel {zn}", pl, -1, 1, 0.0, k["h"] + 2 * TK + off, rr, pl + 1)
                        if k["c"] < k["o"] and k["bid"][lo_i] <= 5 and k["c"] > k["l"] + 0.5 * rng:
                            add(f"FP3 Erschoepfung am Extrem {tf}m Ziel {zn}", pl, 1, 1, 0.0, k["l"] - 2 * TK + off, rr, pl + 1)
                        if k["bid"][:2].sum() >= 0.25 * k["v"] and k["c"] > k["l"] + 0.5 * rng:
                            add(f"FP4 Absorption am Rand {tf}m Ziel {zn}", pl, 1, 1, 0.0, k["l"] - 2 * TK + off, rr, pl + 1)
                        if k["ask"][-2:].sum() >= 0.25 * k["v"] and k["c"] < k["l"] + 0.5 * rng:
                            add(f"FP4 Absorption am Rand {tf}m Ziel {zn}", pl, -1, 1, 0.0, k["h"] + 2 * TK + off, rr, pl + 1)
                        poc = (lo + int(np.argmax(k["ask"] + k["bid"]))) * TK
                        if k["c"] > k["o"] and poc >= k["h"] - 0.25 * rng:
                            add(f"FP6 POC oben -> short {tf}m Ziel {zn}", pl, -1, 1, 0.0, k["h"] + 2 * TK + off, rr, pl + 1)
                            add(f"FP6b POC oben -> long {tf}m Ziel {zn}", pl, 1, 1, 0.0, k["l"] - 2 * TK + off, rr, pl + 1)
                        if k["c"] < k["o"] and poc <= k["l"] + 0.25 * rng:
                            add(f"FP6 POC oben -> short {tf}m Ziel {zn}", pl, 1, 1, 0.0, k["l"] - 2 * TK + off, rr, pl + 1)
                            add(f"FP6b POC oben -> long {tf}m Ziel {zn}", pl, -1, 1, 0.0, k["h"] + 2 * TK + off, rr, pl + 1)
                    if i >= 1:
                        k1 = B[i - 1]
                        if k1["delta"] >= 0.3 * k1["v"] and k["delta"] <= -0.3 * k["v"] and k["h"] > k1["h"]:
                            add(f"FP5 Delta-Umkehr {tf}m Ziel {zn}", pl, -1, 1, 0.0, k["h"] + 2 * TK + off, rr, pl + 1)
                        if k1["delta"] <= -0.3 * k1["v"] and k["delta"] >= 0.3 * k["v"] and k["l"] < k1["l"]:
                            add(f"FP5 Delta-Umkehr {tf}m Ziel {zn}", pl, 1, 1, 0.0, k["l"] - 2 * TK + off, rr, pl + 1)
        if z % 100 == 0: print(f"  Footprint Tag {z}", flush=True)
    SX = {}
    for nm, L in roh.items():
        A = np.array(L, dtype=float); A = A[np.argsort(A[:, 0], kind="stable")]
        SX[("r598", nm)] = (A[:, 0].astype(np.int64), A[:, 1].astype(np.int64), A[:, 2].astype(np.int64), A[:, 3], A[:, 4], A[:, 5], A[:, 6].astype(np.int64))
    return SX

if __name__ == "__main__":
    t0 = time.time(); pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
    SX = setups(g97["PFAD"]); D = I.lade_daten(g97["PFAD"]); print(f"{len(SX)} Footprint-Varianten ({time.time() - t0:.0f}s)", flush=True)
    R1 = g97["stufe1"](SX, D); R1.to_csv("nacht/r598_stufe1.csv", index=False)
    R2 = g97["stufe2"](SX, D, sorted(SX)); R2["Kandidat"] = g97["huerde"](R2); R2.to_csv("nacht/r598_footprint_tick.csv", index=False)
    print(R2.round(2).to_string(index=False))
    print(f"\nTICK-KANDIDATEN: mit {int(R2[R2.Seite == 'mit'].Kandidat.sum())} | gegen {int(R2[R2.Seite == 'gegen'].Kandidat.sum())} (von je {len(SX)})")
    print(R2[R2.Kandidat].round(2).to_string(index=False)); print(f"Laufzeit {time.time() - t0:.0f}s")
