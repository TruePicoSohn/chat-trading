# r570: Suche auf ECHTEN MNQ-TICKS (Databento trades, 245 Tage) nach PF >= 2,5 bei > 2 Trades/Tag (Nutzerwunsch). Ausfuehrung Trade fuer Trade auf Ticks.
# Signale aus 1-Sekunden-Aggregaten der Ticks (nur Daten bis Ende der Signalsekunde), Einstieg zum ersten Trade NACH der Signalsekunde (+1 Tick Schlupf),
# Stop zum ausloesenden Tradekurs -1 Tick Schlupf, Ziel erst bei Trade 1 Tick durch, Zeitausstieg nach 10 Min bzw. 15:55, Kommission 1,24 Pkt. Eine Position gleichzeitig.
# Familien (Richtung "mit" wie definiert, "gegen" = Gegenrichtung als Kontrolle):
#   F1 Delta-Impuls: z(Netto-Aggressor-Volumen ueber W s) >= zt -> mit dem Delta
#   F2 Preis-Sweep: |z(Preisaenderung W s)| >= zt und z(Tradeanzahl) >= 1 -> mit der Bewegung
#   F3 Absorption: z(Volumen W s) >= zt, Preisaenderung <= 0,5 Pkt, |z(Delta)| >= 1,5 -> GEGEN den Aggressor
#   F4 Delta-Divergenz: |z(Preisaenderung)| >= zt, Delta mit umgekehrtem Vorzeichen -> mit dem Delta (gegen den Preis)
#   F5 Grosser Print: groesster Einzeltrade der letzten W s >= S Kontrakte -> mit seiner Seite
#   F6 VWAP-Abstand: (Kurs - VWAP) / Std >= zt -> zurueck zum VWAP
# z-Werte gegen die vorherigen 30 Minuten (rollierend, ohne aktuelle Sekunde). Signal nur beim NEUEN Ausloesen (Kreuzung), 09:30-15:50 NY.
# VORAB FESTGELEGT: Suche = Tage vor 2026-06-01 (Nov 2024 - Feb 2026, ~190 Tage), Test = ab 2026-06-01 (Sep-Nov 2026, ~55 Tage).
#   Kandidat = Suche PF >= 2,5 und >= 2 Trades/Tag. Kontrolle: dieselbe Auswahl aus "gegen". Auswahl-Test: 10 beste je Seite (nach Such-PF, >= 2 Trades/Tag) -> Median-PF im Test.
import sys, os, glob, time, itertools; sys.path.insert(0, "/home/user/btc"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
from lesen import lies
KOM, SL = 1.24, 0.25
TICKDIR = "/home/user/btc/databento/MNQ_trades"

@numba.njit
def sim_tag(t, p, sig_s, sig_d, base_ns, stop, ziel, tmax_ns, t_ende, richtung):
    """Ticks t (ns), p; Signale (Sekundenindex ab base_ns, Richtung). richtung +1 = mit, -1 = gegen. Rueckgabe: Ergebnisse (Pkt nach Kosten)."""
    n = len(t); res = np.empty(len(sig_s)); m = 0; frei = 0; k = 0
    for q in range(len(sig_s)):
        te = base_ns + (sig_s[q] + 1) * 1_000_000_000
        if te < frei or te >= t_ende: continue
        while k < n and t[k] < te: k += 1
        if k >= n or t[k] >= t_ende: break
        d = sig_d[q] * richtung
        fe = p[k] + d * SL; ex = np.nan; j = k + 1
        while j < n:
            if t[j] >= t_ende or t[j] >= te + tmax_ns: ex = p[j] - d * SL; break
            if (d == 1 and p[j] <= fe - stop) or (d == -1 and p[j] >= fe + stop): ex = p[j] - d * SL; break
            if (d == 1 and p[j] >= fe + ziel + 0.25) or (d == -1 and p[j] <= fe - ziel - 0.25): ex = fe + d * ziel; break
            j += 1
        if np.isnan(ex): break
        res[m] = (ex - fe) * d - KOM; m += 1; frei = t[j]
    return res[:m]

def tests():
    t = np.arange(20, dtype=np.int64) * 500_000_000                        # alle 0,5 s ein Trade
    p = np.array([100, 100, 100.25, 100.5, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110.5, 111, 111, 111, 111, 111, 111.0])
    r = sim_tag(t, p, np.array([0]), np.array([1]), 0, 5.0, 10.0, 10**12, 10**12, 1)
    # Signal Sekunde 0 -> Einstieg erster Trade ab 1,0 s = Index 2 (100,25) + 0,25 = 100,5; Ziel 110,5 erst bei Trade >= 110,75 -> 111 (Index 14) -> +10 - 1,24
    assert len(r) == 1 and abs(r[0] - (10 - KOM)) < 1e-9, r
    r = sim_tag(t, p[::-1].copy(), np.array([0]), np.array([1]), 0, 5.0, 10.0, 10**12, 10**12, 1)
    # umgekehrt: Einstieg Index 2 (111) +0,25 = 111,25; Stop 106,25: erster Trade <= 106,25 ist 106 (Index 10) -> 106 - 0,25 = 105,75 -> -5,5 - 1,24
    assert len(r) == 1 and abs(r[0] - (105.75 - 111.25 - KOM)) < 1e-9, r
    r = sim_tag(t, p, np.array([0]), np.array([1]), 0, 5.0, 10.0, 10**12, 10**12, -1)   # gegen = short: Stop bei 100,25-0,25-5 ... Einstieg 100,0
    # short Einstieg 100,25 - 0,25 = 100,0; Stop 105: erster Trade >= 105 ist Index 8 (105) -> 105 + 0,25 = 105,25 -> -5,25 - 1,24
    assert len(r) == 1 and abs(r[0] - (-5.25 - KOM)) < 1e-9, r
    r = sim_tag(t, p, np.array([0, 1, 9]), np.array([1, 1, 1]), 0, 5.0, 10.0, 10**12, 10**12, 1)
    assert len(r) == 1, r                                                     # Signale 1 und 9 fallen in die offene Position (Ausstieg bei 7 s)
    r = sim_tag(t, p, np.array([0]), np.array([1]), 0, 50.0, 50.0, 2_000_000_000, 10**12, 1)
    # Zeitausstieg 2 s nach Einstiegszeit (1 s) -> erster Trade ab 3 s = Index 6 (103) - 0,25 -> 102,75 - 100,5 = 2,25 - 1,24
    assert len(r) == 1 and abs(r[0] - (2.25 - KOM)) < 1e-9, r
    print("sim_tag-Handrechnungen: OK")

def tag_laden(f):
    d = lies(f)
    if len(d) == 0: return None
    inst = d.inst.mode().iloc[0]; d = d[d.inst == inst]
    datum = os.path.basename(f)[:10]
    rth0 = pd.Timestamp(f"{datum} 09:30", tz="America/New_York").tz_convert("UTC").value
    base = rth0 - 1800 * 10**9; ende = rth0 + 23400 * 10**9
    m = (d.t.to_numpy() >= base) & (d.t.to_numpy() < ende)
    if m.sum() < 50000: return None
    t = d.t.to_numpy(np.int64)[m]; p = d.price.to_numpy(np.float64)[m]; q = d["size"].to_numpy(np.float64)[m]; sd = d.side.to_numpy()[m]
    sec = ((t - base) // 10**9).astype(np.int64); NS = 1800 + 23400
    kauf = np.where(sd == "B", q, 0.0); verk = np.where(sd == "A", q, 0.0)
    vb = np.bincount(sec, kauf, NS); vs = np.bincount(sec, verk, NS); nn = np.bincount(sec, None, NS).astype(np.float64)
    px = np.full(NS, np.nan); last = pd.Series(p).groupby(sec).last(); px[last.index.to_numpy()] = last.to_numpy(); px = pd.Series(px).ffill().bfill().to_numpy()
    mxb = np.zeros(NS); mxs = np.zeros(NS)
    sb = pd.Series(kauf).groupby(sec).max(); mxb[sb.index.to_numpy()] = sb.to_numpy(); ss = pd.Series(verk).groupby(sec).max(); mxs[ss.index.to_numpy()] = ss.to_numpy()
    pq_ = np.bincount(sec, p * q, NS); qq = vb + vs + np.bincount(sec, np.where(sd == "N", q, 0.0), NS)
    return dict(datum=datum, t=t, p=p, base=base, t_ende=rth0 + 23100 * 10**9, vb=vb, vs=vs, nn=nn, px=px, mxb=mxb, mxs=mxs, pq=pq_, qq=qq)

def z_roll(x, fenster=1800):
    s = pd.Series(x); m = s.rolling(fenster, min_periods=600).mean().shift(1); sd = s.rolling(fenster, min_periods=600).std().shift(1)
    return ((s - m) / sd).to_numpy()

def signale(T, fam, W, zt):
    vb, vs, nn, px = T["vb"], T["vs"], T["nn"], T["px"]; NS = len(px)
    cs = lambda x: np.r_[0.0, np.cumsum(x)]
    def fen(x): c = cs(x); r = np.full(NS, np.nan); r[W:] = c[W + 1:] - c[1:NS - W + 1]; return r
    if fam in ("F1", "F2", "F3", "F4"):
        if ("z", W) not in T:                                                # je Tag und Fenster nur einmal rechnen
            dl = fen(vb - vs); vol = fen(vb + vs); n_ = fen(nn); dp = np.full(NS, np.nan); dp[W:] = px[W:] - px[:-W]
            T[("z", W)] = (dl, dp, z_roll(dl), z_roll(vol), z_roll(n_), z_roll(dp))
        dl, dp, zd, zv, zn, zp = T[("z", W)]
        if fam == "F1": c = np.abs(zd) >= zt; d = np.sign(dl)
        elif fam == "F2": c = (np.abs(zp) >= zt) & (zn >= 1); d = np.sign(dp)
        elif fam == "F3": c = (zv >= zt) & (np.abs(dp) <= 0.5) & (np.abs(zd) >= 1.5); d = -np.sign(dl)
        else: c = (np.abs(zp) >= zt) & (np.sign(dl) == -np.sign(dp)) & (dl != 0); d = np.sign(dl)
    elif fam == "F5":
        mb = pd.Series(T["mxb"]).rolling(W, min_periods=1).max().to_numpy(); ms = pd.Series(T["mxs"]).rolling(W, min_periods=1).max().to_numpy()
        c = np.maximum(mb, ms) >= zt; d = np.where(mb >= ms, 1.0, -1.0)
    else:
        cpq, cq = np.cumsum(T["pq"][1800:]), np.cumsum(T["qq"][1800:])
        vw = np.full(NS, np.nan); vw[1800:] = cpq / np.maximum(cq, 1); ab = px - vw
        sd = pd.Series(ab).rolling(1800, min_periods=300).std().shift(1).to_numpy(); z = ab / sd
        c = np.abs(z) >= zt; d = -np.sign(ab)
    c = np.nan_to_num(c.astype(float)) > 0; neu = c & ~np.r_[False, c[:-1]]
    neu[:1800] = False; neu[1800 + 23100:] = False; neu &= (d != 0)
    s = np.flatnonzero(neu)
    return s.astype(np.int64), d[s].astype(np.int64)

AUSG = [(5.0, 5.0), (5.0, 10.0), (8.0, 8.0), (8.0, 16.0), (12.0, 12.0), (12.0, 24.0)]
GRID = [(f, W, z) for f in ("F1", "F2", "F3", "F4") for W in (10, 30, 60) for z in (2.0, 3.0, 4.0)]
GRID += [("F5", W, S) for W in (10, 30) for S in (50.0, 100.0, 200.0)] + [("F6", 0, z) for z in (1.5, 2.0, 2.5)]

if __name__ == "__main__":
    tests()
    dateien = sorted(glob.glob(f"{TICKDIR}/*/*.parquet")); t0 = time.time()
    NV = len(GRID) * len(AUSG)
    acc = {}                                                                 # (vi, richtung, block) -> Liste Tagesergebnisse
    zufall = []
    rng = np.random.default_rng(5); n_tage = {0: 0, 1: 0}
    for fi_, f in enumerate(dateien):
        T = tag_laden(f)
        if T is None: continue
        blk = 0 if T["datum"] < "2026-06-01" else 1; n_tage[blk] += 1
        # Zufalls-Einstiege (Maschinen-Kontrolle): 20 je Tag, Stop/Ziel 8/8
        zs = np.sort(rng.choice(np.arange(1800, 1800 + 23100), 20, replace=False)); zd = rng.choice([-1, 1], 20)
        zufall.extend(sim_tag(T["t"], T["p"], zs, zd, T["base"], 8.0, 8.0, 600 * 10**9, T["t_ende"], 1))
        for gi, (fam, W, zt) in enumerate(GRID):
            s, d = signale(T, fam, W, zt)
            if len(s) == 0: continue
            for ai, (st, zi) in enumerate(AUSG):
                vi = gi * len(AUSG) + ai
                for rv in (1, -1):
                    r = sim_tag(T["t"], T["p"], s, d, T["base"], st, zi, 600 * 10**9, T["t_ende"], rv)
                    acc.setdefault((vi, rv, blk), []).append(r)
        if fi_ % 20 == 0: print(f"{fi_ + 1}/{len(dateien)} Tage ({time.time() - t0:.0f}s)", flush=True)
    z = np.array(zufall); print(f"\nZufalls-Einstiege (Kontrolle der Maschine): N {len(z)}, Mittel {z.mean():+.2f} Pkt (+-{2 * z.std() / np.sqrt(len(z)):.2f}), "
                             f"brutto {z.mean() + KOM + 2 * SL:+.2f} -> erwartet ~0 brutto")
    pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
    zeilen = []
    for gi, (fam, W, zt) in enumerate(GRID):
        for ai, (st, zi) in enumerate(AUSG):
            vi = gi * len(AUSG) + ai
            for rv, rn in ((1, "mit"), (-1, "gegen")):
                a = np.concatenate(acc.get((vi, rv, 0), [np.array([])])); b = np.concatenate(acc.get((vi, rv, 1), [np.array([])]))
                zeilen.append({"Familie": fam, "W": W, "Schwelle": zt, "Stop": st, "Ziel": zi, "Richtung": rn,
                               "Suche N/Tag": round(len(a) / max(n_tage[0], 1), 1), "Suche PF": round(pf(a), 2) if len(a) else np.nan, "Suche Pkt": round(a.mean(), 2) if len(a) else np.nan,
                               "Test N/Tag": round(len(b) / max(n_tage[1], 1), 1), "Test PF": round(pf(b), 2) if len(b) else np.nan, "Test Pkt": round(b.mean(), 2) if len(b) else np.nan})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r570_tick_suche.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    print(f"Tage: Suche {n_tage[0]}, Test {n_tage[1]}; Varianten {NV} x 2 Richtungen; Laufzeit {time.time() - t0:.0f}s")
    for rn in ("mit", "gegen"):
        X = R[R.Richtung == rn]; k = X[(X["Suche PF"] >= 2.5) & (X["Suche N/Tag"] >= 2)]
        print(f"\n{rn}: Kandidaten (Suche PF >= 2,5 und >= 2 Trades/Tag): {len(k)} | Median-PF aller Varianten Suche {X['Suche PF'].median():.2f}")
        if len(k): print(k.to_string(index=False))
        top = X[X["Suche N/Tag"] >= 2].sort_values("Suche PF", ascending=False).head(10)
        print(f"  Auswahl-Test {rn}: 10 beste nach Such-PF (>= 2 Trades/Tag): Such-PF Median {top['Suche PF'].median():.2f} -> Test-PF Median {top['Test PF'].median():.2f}")
        print(top.to_string(index=False))
    print("\nMedian Such-PF je Familie (mit | gegen):"); print(R.groupby(["Familie", "Richtung"])["Suche PF"].median().unstack().round(2).to_string())
