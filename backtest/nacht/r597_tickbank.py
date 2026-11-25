# r597: TICK-PRUEFBANK - alte Strategien/Indikatoren NUR auf den 2 Jahren MNQ-Tickdaten (Nutzer 25.11.: "nur auf 2 Jahren Tickdaten, bis ich wieder ja sage").
# Signale aus daten/tick_1m_db.parquet (Minuten aus Ticks, r597a), Ausfuehrung Tick fuer Tick. Familien (Code unveraendert uebernommen, nur Daten getauscht):
#   r573 ~130 TA-Lib-Indikator-Signale (5/15 Min, Ziel 2R oder 15:55) | r574 101 Regel-Strategien (Ziel 2R oder 15:55) | r568 MSNR-Level-Ereignisse L1-L5
#   (Limit am Level, Stop 0,3 ATR, Ziel 2R; "mit" = Abprall, "gegen" = Durchbruch) | r578 FVG-Familie (alle Zeitebenen/Ziele).
# Fix gegenueber den Originalen: Tagesauswahl "b - a >= 300 RTH-Minuten" entfernt (Tageslaenge = Zukunftswissen).
# Stufe 1 (alle Varianten): gepruefter Minutenpfad (ict_lib.sim, strenge Kosten 1,74 Pkt, Stop 4-150 Pkt, max. 3/Tag) auf den TICK-Kerzen.
# Stufe 2 (Varianten mit PF >= 1,05 und N >= 100 in Stufe 1): Tick-Ausfuehrung: Markt = 1. Trade ab Minutenbeginn +1 Tick; Limit = Fuellung erst 1 Tick durch
#   (oeffnet schon durch -> 1. Trade); Stop-Fill Trade -1 Tick; Ziel = Limit (1 Tick durch); Zeitausstieg 15:55 1. Trade -1 Tick; Kommission 1,24 Pkt.
#   "gegen" = Gegenrichtung am selben Fuellpunkt (gleicher Abstand/Ziel).
# VORAB-HUERDE "Tick-Kandidat": N >= 100, PF >= 1,15, t >= 2,0, PF >= 1,0 in allen 4 Halbjahren (H1 bis 2025-05-23, H2 bis 2025-11-22, H3 bis 2026-05-23, H4 Rest).
# Zufalls-Eichung: wie viele "gegen"-Varianten der Indikator-/Regel-Familien (r573/r574) die Huerde ebenfalls schaffen.
import sys, os, glob, time, itertools, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
import ict_lib as I
from lesen import lies
PFAD = "daten/tick_1m_db.parquet"; KOM = 1.24
TICKS = {os.path.basename(f)[:10]: f for f in glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet")}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
HJ = [(pd.Timestamp(x) - pd.Timestamp("2000-01-01")).days for x in ("2025-05-24", "2025-11-23", "2026-05-24")]
def halbjahr(tag): return np.searchsorted(HJ, tag, side="right")

def modul(pfad, schnitt, rsplit=False, patch=()):
    src = open(pfad).read(); src = src.rsplit(schnitt, 1)[0] if rsplit else src.split(schnitt)[0]
    for a, b in patch:
        assert src.count(a) >= 1, f"Patch fehlt in {pfad}: {a}"; src = src.replace(a, b)
    g = {"__name__": "modul"}; exec(src, g); return g

def alle_setups():
    """{(familie, name): (pl, dr, typ, ent, stp, rr, ablauf)} auf den Tick-Minuten."""
    SX = {}; n_ref = None
    g74 = modul("nacht/r574_strategien_100.py", 'ZR = ((', patch=(("if b - a >= 300]", "if b - a >= 1]"),))
    D, tage, T, TF = g74["vorbereiten"](PFAD); S = g74["strategien"](D, tage, T, TF); n_ref = len(D["O"])
    for nm, (P, d, sd) in S.items():
        o_ = np.argsort(P, kind="stable"); P, d, sd = P[o_], d[o_], sd[o_]; ok = (P < n_ref) & (P >= 1); P, d, sd = P[ok], d[ok], sd[ok]
        for rr in (2.0, 0.0): SX[("r574", f"{nm} | Ziel {'2R' if rr else '15:55'}")] = (P, d, np.ones(len(P), np.int64), np.zeros(len(P)), D["C"][P - 1] - d * sd, np.full(len(P), rr), P + 1)
    print(f"  r574: {sum(1 for k in SX if k[0] == 'r574')} Varianten", flush=True)
    g73 = modul("nacht/r573_talib_100.py", 'if __name__ == "__main__":', rsplit=True)
    D3, TF3 = g73["daten"](PFAD); assert len(D3["O"]) == n_ref
    for nm in TF3[5][0].keys():
        for tf, rr in itertools.product((5, 15), (2.0, 0.0)):
            su = g73["setups"](D3, TF3, tf, nm, rr)
            if len(su[0]): SX[("r573", f"{nm} | {tf}m | Ziel {'2R' if rr else '15:55'}")] = su
    print(f"  r573: {sum(1 for k in SX if k[0] == 'r573')} Varianten", flush=True)
    g68 = modul("nacht/r568_level_durchbruch.py", 'if __name__ == "__main__":', rsplit=True, patch=(("if b - a >= 300]", "if b - a >= 1]"),))
    D8, ev = g68["ereignisse"](PFAD); assert len(D8["O"]) == n_ref
    for k, lst in ev.items():
        if not lst: continue
        E_ = np.array(lst, dtype=float); E_ = E_[np.argsort(E_[:, 0], kind="stable")]; ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64)
        R = np.clip(0.3 * E_[:, 3], 4, 150); ok = np.isfinite(R)
        SX[("r568", f"MSNR-Level {k} Limit, Stop 0,3 ATR, 2R")] = (ei[ok], ro[ok], np.zeros(ok.sum(), np.int64), lv[ok], lv[ok] - ro[ok] * R[ok], np.full(ok.sum(), 2.0), ei[ok] + 1)
    g78 = modul("nacht/r578_fvg_msnr.py", 'ZR = ((')
    D7, LV = g78["laden"](PFAD); assert len(D7["O"]) == n_ref; D7["V"] = pd.read_parquet(PFAD, columns=["v"]).v.to_numpy(np.float64)
    S7 = g78["setups_alle"](D7, LV, 0.1, 12)
    for nm, X in S7.items():
        if len(X) == 0: continue
        X = X[np.argsort(X[:, 0], kind="stable")]
        SX[("r578", nm)] = (X[:, 0].astype(np.int64), X[:, 1].astype(np.int64), X[:, 2].astype(np.int64), X[:, 3], X[:, 4], X[:, 5], X[:, 6].astype(np.int64))
    print(f"  r568/r578: {sum(1 for k in SX if k[0] in ('r568', 'r578'))} Varianten", flush=True)
    return SX, D

def stufe1(SX, D):
    zeilen = []
    for (fam, nm), su in SX.items():
        out, fi, ex = I.sim(*su, D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74, 955, 4.0, 150.0)
        for v, vn in ((0, "mit"), (1, "gegen")):
            ok = (fi >= 0) & ~np.isnan(out[:, v]); x = out[ok, v]; hj = halbjahr(D["TAG"][fi[ok]])
            t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
            zeilen.append({"Familie": fam, "Variante": nm, "Seite": vn, "N": len(x), "PF": pf(x) if len(x) else np.nan, "t": t,
                           **{f"PF H{h + 1}": (pf(x[hj == h]) if (hj == h).any() else np.nan) for h in range(4)}})
    return pd.DataFrame(zeilen)

@numba.njit
def ausstieg(t, p, j, d, e, sl, tp, t_ende):
    for k in range(j + 1, len(t)):
        if t[k] >= t_ende: return (p[k] - d * 0.25 - e) * d, k
        if (d == 1 and p[k] <= sl) or (d == -1 and p[k] >= sl): return (p[k] - d * 0.25 - e) * d, k
        if tp != 0.0 and ((d == 1 and p[k] >= tp + 0.25) or (d == -1 and p[k] <= tp - 0.25)): return (tp - e) * d, k
    return np.nan, -1

@numba.njit
def tag_lauf(t, p, ts_pl, ts_abl, dr, typ, ent, stp, rr, t_ende, frei0):
    """Setups EINES Tages einer Variante (sortiert, Rohpreise). Rueckgabe Arrays mit/gegen (Pkt vor Kommission), Ende-Zeit."""
    n = len(ts_pl); mit = np.full(n, np.nan); geg = np.full(n, np.nan); frei = frei0; anz = 0
    for s in range(n):
        if anz >= 3 or ts_pl[s] < frei or ts_pl[s] >= t_ende: continue
        k0 = np.searchsorted(t, ts_pl[s])
        if k0 >= len(t): continue
        d = dr[s]; j = -1; e = 0.0
        if typ[s] == 1:
            j = k0; e = p[k0] + d * 0.25
        else:
            lim = ent[s]
            for k in range(k0, len(t)):
                if t[k] >= ts_abl[s] or t[k] >= t_ende: break
                if (d == 1 and p[k] <= lim - 0.25) or (d == -1 and p[k] >= lim + 0.25):
                    j = k; e = p[k] if k == k0 else lim; break
        if j < 0: continue
        R = (e - stp[s]) * d
        if R < 4.0 or R > 150.0: continue
        tp = e + d * rr[s] * R if rr[s] > 0 else 0.0
        r_m, kx = ausstieg(t, p, j, d, e, stp[s], tp, t_ende)
        if kx < 0: continue
        r_g, _ = ausstieg(t, p, j, -d, e, e + d * R, (e - d * rr[s] * R) if rr[s] > 0 else 0.0, t_ende)
        mit[s] = r_m; geg[s] = r_g; frei = t[kx] + 1; anz += 1
    return mit, geg

def stufe2(SX, D, auswahl):
    """Tick-Ausfuehrung fuer die ausgewaehlten Varianten; jeder Tick-Tag wird einmal geladen."""
    Tmin = pd.read_parquet(PFAD, columns=["t"]).t.to_numpy(np.int64) * 10**9
    OFF = (pd.read_parquet(PFAD, columns=["c_adj"]).c_adj - pd.read_parquet(PFAD, columns=["c"]).c).to_numpy()
    TAG = D["TAG"]; je_tag = {}
    for key in auswahl:
        pl = SX[key][0]; ia = np.flatnonzero(pl < len(Tmin)); tg = TAG[pl[ia]]                     # pl sortiert -> Tage aufsteigend
        assert np.all(np.diff(tg) >= 0), "Setups nicht nach Zeit sortiert"
        u, st = np.unique(tg, return_index=True); en = np.r_[st[1:], len(tg)]
        for tag, a, b in zip(u, st, en): je_tag.setdefault(int(tag), []).append((key, ia[a:b]))
    erg = {key: {"mit": [], "gegen": [], "tag": []} for key in auswahl}
    for z, tag in enumerate(sorted(je_tag)):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=tag)).strftime("%Y-%m-%d"); f = TICKS.get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64)
        t_ende = int(pd.Timestamp(f"{dat} 15:55", tz="America/New_York").tz_convert("UTC").value)
        for key, idx in je_tag[tag]:
            pl, dr, typ, ent, stp, rr, abl = SX[key]; pi = pl[idx]; off = OFF[pi]
            mit, geg = tag_lauf(t, p, Tmin[pi], Tmin[np.minimum(abl[idx], len(Tmin) - 1)], dr[idx].astype(np.int64), typ[idx].astype(np.int64),
                                (ent[idx] - off).astype(np.float64), (stp[idx] - off).astype(np.float64), rr[idx].astype(np.float64), t_ende, 0)
            g = ~np.isnan(mit); erg[key]["mit"] += list(mit[g] - KOM); erg[key]["gegen"] += list(geg[g] - KOM); erg[key]["tag"] += [tag] * int(g.sum())
        if z % 100 == 0: print(f"    Tick-Tag {z}/{len(je_tag)}", flush=True)
    zeilen = []
    for (fam, nm), r in erg.items():
        hj = halbjahr(np.array(r["tag"], dtype=np.int64))
        for vn in ("mit", "gegen"):
            x = np.array(r[vn]); t_ = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
            zeilen.append({"Familie": fam, "Variante": nm, "Seite": vn, "N": len(x), "PF": pf(x) if len(x) else np.nan, "Pkt/Trade": x.mean() if len(x) else np.nan, "t": t_,
                           **{f"PF H{h + 1}": (pf(x[hj == h]) if (hj == h).any() else np.nan) for h in range(4)}})
    return pd.DataFrame(zeilen)

def huerde(R):
    return (R.N >= 100) & (R.PF >= 1.15) & (R.t >= 2.0) & (R[[f"PF H{h}" for h in range(1, 5)]] >= 1.0).all(axis=1)

if __name__ == "__main__":
    t0 = time.time(); pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 70)
    SX, D = alle_setups(); print(f"{len(SX)} Varianten (x mit/gegen) erzeugt ({time.time() - t0:.0f}s)", flush=True)
    R1 = stufe1(SX, D); R1.to_csv("nacht/r597_stufe1.csv", index=False)
    print(f"Stufe 1 fertig ({time.time() - t0:.0f}s): Huerde im Minutenpfad: mit {huerde(R1[R1.Seite == 'mit']).sum()}, gegen {huerde(R1[R1.Seite == 'gegen']).sum()} "
          f"von je {len(SX)}", flush=True)
    wahl = sorted(set((r.Familie, r.Variante) for r in R1[(R1.PF >= 1.05) & (R1.N >= 100)].itertuples()))
    print(f"Stufe 2: {len(wahl)} Varianten in Tick-Ausfuehrung", flush=True)
    R2 = stufe2(SX, D, wahl); R2["Kandidat"] = huerde(R2); R2.to_csv("nacht/r597_stufe2_tick.csv", index=False)
    for fam in sorted(R2.Familie.unique()):
        X = R2[R2.Familie == fam]; print(f"  {fam}: Tick-Kandidaten mit {int(X[X.Seite == 'mit'].Kandidat.sum())} | gegen {int(X[X.Seite == 'gegen'].Kandidat.sum())} (von {len(X) // 2})")
    print("\nTICK-KANDIDATEN:"); print(R2[R2.Kandidat].sort_values("PF", ascending=False).round(2).to_string(index=False))
    print("\nBeste 25 nach PF (N >= 100, Tick):"); print(R2[R2.N >= 100].sort_values("PF", ascending=False).head(25).round(2).to_string(index=False))
    print(f"Laufzeit {time.time() - t0:.0f}s")
