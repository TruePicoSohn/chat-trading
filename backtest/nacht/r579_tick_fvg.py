# r579: FVG-Familie aus r578 REIN AUF TICK-BASIS (Nutzer: "benutze erst mal die Tickdaten"): Kerzen, MSNR-Level und Volumenprofil aus den Ticks
# (daten/tick_1m.parquet, tick_basis.py), je Daten-Block getrennt (keine Level ueber Monats-Luecken), Ausfuehrung Tick fuer Tick (r566-Regeln, Handrechnungen geprueft).
# Kontraktwechsel innerhalb eines Blocks: fester Abstand je Kontrakt aus der Databento-Rueckrechnung (einzige Nicht-Tick-Angabe; die Dateien enthalten nur den Frontkontrakt).
# Anlauf: in den ersten 10 Handelstagen eines Blocks kein Trade; VP-Monat erst, wenn der Vormonat ganz im Block liegt.
# Varianten (aus r578 uebernommen, Puffer 0,1 ATR, Gueltigkeit 12 Kerzen): A0 FVG-Kante Ziel 2R | A1 FVG-Kante Ziel naechstes Level (MSNR-Tag/-4h, VP-Tag/-Woche/-Monat),
# Zeitebenen 5/10/15/30 Min = 24 Varianten. Ausgabe: Tick-Ergebnis ("mit" und "gegen" am selben Fuellpunkt), Minutenmodell auf denselben Tick-Kerzen, je Block.
import sys, os, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, numba
import ict_lib as I
from lesen import lies
g8 = {"__name__": "modul"}; exec(open("nacht/r578_fvg_msnr.py").read().split('ZR = ((')[0], g8)
src566 = open("nacht/r566_tick_pruefung.py").read(); g6 = {"__name__": "modul", "np": np, "numba": numba}
exec("import numpy as np, numba\n@numba.njit\n" + src566.split("@numba.njit\n", 1)[1].split("# ---- Handrechnungen")[0], g6); tick_trade = g6["tick_trade"]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
TICKS = {os.path.basename(f)[:10]: f for f in __import__("glob").glob("/home/user/btc/databento/MNQ_trades/*/*.parquet")}; KOM = 1.24

@numba.njit
def tick_ausstieg(t, p, j, d, fe, sl, tp, t_ende):
    for k in range(j + 1, len(t)):
        if t[k] >= t_ende: return (p[k] - fe) * d, k
        if (d == 1 and p[k] <= sl) or (d == -1 and p[k] >= sl): return (p[k] - d * 0.25 - fe) * d, k
        if tp != 0.0 and ((d == 1 and p[k] >= tp + 0.25) or (d == -1 and p[k] <= tp - 0.25)): return (tp - fe) * d, k
    return np.nan, -1

def tick_daten():
    K = pd.read_parquet("daten/tick_1m.parquet"); M = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["c", "c_adj", "inst"])
    off = (M.c_adj - M.c).groupby(M.inst).median(); K["off"] = K.inst.map(off).to_numpy()
    assert K.off.notna().all(), "Kontrakt ohne Rueckrechnungs-Abstand"
    for c in "ohlc": K[c + "_adj"] = K[c] + K.off
    ny = pd.to_datetime(K.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    tagn = ((ny - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(np.int64)        # NY-Kalendertag als Zahl
    tage = np.unique(tagn); blk = np.r_[0, np.cumsum(np.diff(tage) > 4)]
    K["block"] = blk[np.searchsorted(tage, tagn)]; assert K.block.notna().all(); return K

def tick_lauf_alle(D, K, SX):
    """SX: {Name: Setups (Spalten wie sim)}. Jeder Tick-Tag wird EINMAL geladen; je Variante eine Position gleichzeitig, max. 3 Trades/Tag (wie sim/r566).
       Rueckgabe {Name: (mit, gegen)} in Pkt nach Kommission je gefuelltem Trade."""
    TS = K.t.to_numpy(np.int64); OFF = K.off.to_numpy(); TAGb = D["TAG"]; MIb = D["MI"]; erg = {nm: ([], []) for nm in SX}
    tagliste = {}
    for nm, X in SX.items():
        for s in np.argsort(X[:, 0], kind="stable"):
            i = int(X[s, 0])
            if i < len(TS): tagliste.setdefault(int(TAGb[i]), []).append((i, nm, s))
    for tg in sorted(tagliste):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=tg)).strftime("%Y-%m-%d"); f = TICKS.get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64)
        t_ende = int(pd.Timestamp(f"{dat} 15:55", tz="America/New_York").tz_convert("UTC").value); zustand = {}
        for i, nm, s in sorted(tagliste[tg]):
            X = SX[nm]; frei_ns, tag_n = zustand.get(nm, (0, 0)); t0 = int(TS[i]) * 10**9
            if t0 < frei_ns or tag_n >= 3 or MIb[i] >= 955: continue
            k0 = np.searchsorted(t, t0)
            if k0 >= len(t): continue
            d = int(X[s, 1]); e = X[s, 3] - OFF[i]; sl = X[s, 4] - OFF[i]; t_abl = int(TS[min(int(X[s, 6]), len(TS) - 1)]) * 10**9
            res, j, kx = tick_trade(t, p, k0, d, 0, e, sl, 0.0, t_abl, t_ende)
            if j < 0: continue
            R = (e - sl) * d
            if R < 4 or R > 150: continue
            rr = X[s, 5]; tp = e + d * rr * R if rr > 0 else 0.0
            r_m, kx = tick_ausstieg(t, p, j, d, e, sl, tp, t_ende)
            if np.isnan(r_m): continue
            r_g, _ = tick_ausstieg(t, p, j, -d, e, e + d * R, (e - d * rr * R) if rr > 0 else 0.0, t_ende)
            erg[nm][0].append(r_m - KOM); erg[nm][1].append(r_g - KOM); zustand[nm] = (int(t[kx]) + 1, tag_n + 1)
    return {nm: (np.array(a), np.array(b)) for nm, (a, b) in erg.items()}

if __name__ == "__main__":
    t0 = time.time(); K = tick_daten(); pk = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/tick_block.parquet"
    namen = [f"A0 FVG {tf}m Kante Ziel 2R" for tf in (5, 10, 15, 30)] + [f"A1 FVG {tf}m Kante Ziel {z}" for tf in (5, 10, 15, 30) for z in ("MSNR-Tag", "MSNR-4h", "VP-Tag", "VP-Woche", "VP-Monat")]
    E = {nm: {"mit": [], "gegen": [], "min": [], "blk": []} for nm in namen}; n_tage = 0
    for b in sorted(K.block.unique()):
        Kb = K[K.block == b].reset_index(drop=True); Kb.to_parquet(pk)
        D, LV = g8["laden"](pk)                                                        # Kerzen/Level aus den Tick-Kerzen dieses Blocks (c_adj = angepasst)
        D["V"] = Kb.v.to_numpy(np.float64); S = g8["setups_alle"](D, LV, 0.1, 12)
        tage_b = np.unique(D["TAG"][(D["MI"] >= 570) & (D["MI"] < 960)]); ab_tag = tage_b[min(10, len(tage_b) - 1)]
        start = pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(tage_b[0])); monat_ok_ab = (start + pd.offsets.MonthBegin(1) + pd.offsets.MonthBegin(1))
        monat_ok_ab = (monat_ok_ab - pd.Timestamp("2000-01-01")).days if start.day > 1 else (start + pd.offsets.MonthBegin(1) - pd.Timestamp("2000-01-01")).days
        n_tage += int((tage_b >= ab_tag).sum())
        SX = {}
        for nm in namen:
            X = S.get(nm)
            if X is None: continue
            gil = D["TAG"][np.minimum(X[:, 0].astype(int), len(D["TAG"]) - 1)]; ok = gil >= ab_tag
            if "VP-Monat" in nm: ok &= gil >= monat_ok_ab
            if ok.sum(): SX[nm] = X[ok]
        TR = tick_lauf_alle(D, Kb, SX)
        for nm, X in SX.items():
            m, gg = TR[nm]; E[nm]["mit"].append(m); E[nm]["gegen"].append(gg); E[nm]["blk"].append(np.full(len(m), b))
            Xs = X[np.argsort(X[:, 0], kind="stable")]
            out, fi, ex = I.sim(Xs[:, 0].astype(np.int64), Xs[:, 1].astype(np.int64), Xs[:, 2].astype(np.int64), Xs[:, 3], Xs[:, 4], Xs[:, 5], Xs[:, 6].astype(np.int64),
                                D["O"], D["H"], D["L"], D["C"], D["MI"], D["TAG"], 1.74, 955, 4.0, 150.0)
            x = out[fi >= 0, 0]; E[nm]["min"].append(x[~np.isnan(x)])
        print(f"Block {b}: {len(tage_b)} Tage (gehandelt ab Tag 11) fertig ({time.time() - t0:.0f}s)", flush=True)
    zeilen = []
    for nm in namen:
        if not E[nm]["mit"]: continue
        m = np.concatenate(E[nm]["mit"]); gg = np.concatenate(E[nm]["gegen"]); mn = np.concatenate(E[nm]["min"]); bl = np.concatenate(E[nm]["blk"])
        zeilen.append({"Variante": nm, "N Tick": len(m), "Trades/Tag": round(len(m) / n_tage, 2), "PF Tick": round(pf(m), 2), "Pkt/Trade": round(m.mean(), 2),
                       "PF Tick gegen": round(pf(gg[~np.isnan(gg)]), 2), "PF Minute (Tick-Kerzen)": round(pf(mn), 2),
                       **{f"PF Block {b}": round(pf(m[bl == b]), 2) for b in sorted(set(bl))}, "$ je MNQ": round(m.sum() * 2)})
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r579_tick_fvg.csv", index=False); pd.set_option("display.width", 250); print(R.to_string(index=False))
    print(f"gehandelte Tage {n_tage} | Laufzeit {time.time() - t0:.0f}s"); os.remove(pk)
