# Runde 493: Rollierender Walk-Forward ueber ALLE Varianten (ICT r481, Indikatoren r483, Malaysian SnR r484) fuer Gold + Silber auf echten Ticks.
# Schritt 1: Trades jeder Variante erzeugen (1-s-Ausfuehrung, Kosten konservativ) -> daten/hf/r493_trades_<A>.parquet.
# Schritt 2: Jeden Monat m: Varianten nach PF der 3 Vormonate (mind. 8 Trades) ranken, beste K (je Familie nur eine) im Monat m handeln.
#            Kontrolle: K zufaellige Varianten (500x). Danach Regeln (max 2 Positionen, Tag -2R, Woche -4R) und Wochen-Statistik.
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, bausteine
from r481_ict_grid import ausfuehren, flat_zeit, KOSTEN, signale as ict_sig
from r483_indikatoren_ticks import indikatoren
from r484_malaysian_snr import msnr_signale

def erzeuge(asset):
    f = f"daten/hf/r493_trades_{asset}.parquet"
    if os.path.exists(f): return pd.read_parquet(f)
    s0, c1, hi, lo, *_ = raster(asset); kosten = KOSTEN[asset]; teile = []
    def lauf(key, fam, S, rr_list, lim_offset=0):
        if len(S) < 10: return
        S = np.asarray(S, dtype=np.float64); sec = S[:, 0].astype(np.int64); flat = flat_zeit(sec)
        for rr in rr_list:
            R, te = ausfuehren(s0, c1, hi, lo, sec - lim_offset, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), rr), S[:, 5].astype(np.int64), flat, kosten)
            ok = np.isfinite(R)
            if ok.sum() >= 10: teile.append(pd.DataFrame({"var": f"{key}|{rr:.0f}R", "fam": fam, "t": te[ok], "R": R[ok].astype(np.float32), "risiko": np.abs(S[ok, 3] - S[ok, 4]).astype(np.float32)}))
    for tf in (5, 15):
        k = kerzen(asset, tf); b = bausteine(k)
        for art in ("MSS", "BOS", "Sweep+MSS", "FVG-Ruecklauf", "VI-Ruecklauf", "Displacement"):
            for kz in ("alle", "NY", "LondonOpen", "LondonClose", "Asien"):
                for tr in (False, True): lauf(f"ICT|{tf}|{art}|{kz}|T{int(tr)}", f"ICT|{art}|{kz}", ict_sig(b, art, kz, tr, tf * 60), (1.0, 2.0, 3.0))
        E, I = indikatoren(k)
        for name, sg in E.items():
            for kz in ("alle", "Asien", "LondonOpen", "NY"):
                for tr in (False, True):
                    for adx in (False, True):
                        m = (sg != 0) & I["kz"][kz] & np.isfinite(I["atr"]); m[:210] = False
                        if tr: m &= ((sg == 1) & (I["c"] > I["e200"])) | ((sg == -1) & (I["c"] < I["e200"]))
                        if adx: m &= I["adx"] > 20
                        idx = np.flatnonzero(m); d = sg[idx]; ref = I["c"][idx]; sec = I["t"][idx] + tf * 60
                        S = np.column_stack([sec, d, np.zeros(len(idx)), ref, ref - d * 1.5 * I["atr"][idx], sec]) if len(idx) else []
                        lauf(f"IND|{tf}|{name}|{kz}|T{int(tr)}|A{int(adx)}", f"IND|{name}|{kz}", S, (1.0, 2.0, 3.0))
        print(asset, tf, "ICT+IND fertig", flush=True)
    for tf in (15, 60):
        k = kerzen(asset, tf)
        for w in (2, 3, 5):
            for art in ("Abpraller", "RBS/SBR"):
                for tr in (False, True):
                    for kz in ("alle", "Asien", "LondonOpen", "NY"):
                        for pu in (0.3, 0.6): lauf(f"MSNR|{tf}|{w}|{art}|{kz}|T{int(tr)}|{pu}", f"MSNR|{art}|{kz}", msnr_signale(k, w, art, tr, kz, pu, tf * 60), (1.0, 2.0, 3.0), lim_offset=1)
        print(asset, tf, "MSNR fertig", flush=True)
    T = pd.concat(teile, ignore_index=True); T["asset"] = asset; T.to_parquet(f); return T

pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else (np.inf if len(r) else np.nan)
if __name__ == "__main__":
    T = pd.concat([erzeuge(a) for a in ("XAU", "XAG")], ignore_index=True)
    T["zeit"] = pd.to_datetime(T.t, unit="s"); T["monat"] = T.zeit.dt.to_period("M"); T["var"] = T.asset + "|" + T["var"]; T["fam"] = T.asset + "|" + T.fam
    monate = sorted(T.monat.unique()); print(f"{T['var'].nunique()} Varianten, {len(T)} Trades, Monate {monate[0]}..{monate[-1]}", flush=True)
    M = T.groupby(["var", "monat"]).R.agg(["sum", "count", lambda r: r[r > 0].sum(), lambda r: -r[r < 0].sum()]); M.columns = ["sum", "n", "g", "v"]
    rng = np.random.default_rng(493); erg = {}
    for K in (5, 10, 20):
        oos = []; zufall = {i: [] for i in range(300)}
        for i, m in enumerate(monate):
            if i < 3: continue
            fen = monate[i - 3:i]; S = M[M.index.get_level_values(1).isin(fen)].groupby(level=0).sum()
            S = S[S.n >= 8]; S["pf"] = S.g / S.v.replace(0, np.nan); S = S.sort_values("pf", ascending=False)
            fam = T.drop_duplicates("var").set_index("var").fam; S["fam"] = fam.reindex(S.index).to_numpy(); wahl = S.drop_duplicates("fam").head(K).index
            oos.append(T[(T.monat == m) & T["var"].isin(wahl)])
            alle_v = S.index.to_numpy()
            for z in range(300): zufall[z].append(T[(T.monat == m) & T["var"].isin(rng.choice(alle_v, min(K, len(alle_v)), replace=False))].R.sum())
        O = pd.concat(oos).sort_values("t"); erg[K] = O
        w = O.set_index("zeit").R.resample("W").sum(); mon = O.groupby("monat").R.sum(); zsum = np.array([sum(v) for v in zufall.values()])
        print(f"\nK={K}: WF {monate[3]}..{monate[-1]}: {len(O)} Trades ({len(O) / max(1, len(w)):.1f}/Woche), PF {pf(O.R.to_numpy()):.2f}, {O.R.sum():+.1f} R | "
              f"Zufallsauswahl: Median {np.median(zsum):+.1f} R, p = {(np.sum(zsum >= O.R.sum()) + 1) / 301:.3f} | Wochen im Plus {(w > 0).mean():.0%} | "
              f"Monate: " + " ".join(f"{str(k)[2:]}:{v:+.0f}" for k, v in mon.items()), flush=True)
        O[["zeit", "asset", "var", "R", "risiko"]].to_csv(f"nacht/r493_wf_trades_K{K}.csv", index=False)
