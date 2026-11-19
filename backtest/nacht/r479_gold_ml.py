# Runde 479: Maschinelles Lernen (Gradient Boosting) auf Gold-1-s-Daten: alle Merkmale aus r470 + Silber/Platin-Vorlauf + Uhrzeit.
# Ziel: Kursaenderung nach h = 60 bzw. 300 s (Einstieg naechste Sekunde). Walk-Forward: Training auf allen Vormonaten (jede 5. Sekunde),
# Vorhersage des Folgemonats. Gehandelt nur die staerksten 1 % / 0,2 % / 0,05 % Vorhersagen (nicht ueberlappend). Kosten 0,25 $.
import sys, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
sys.path.insert(0, "nacht")
from r470_hf_signale import raster, merkmale, nicht_ueberlappend
import gc
s0, c, hi, lo, vb, vs, mb, ms, luecke = raster("XAU"); f = merkmale(c, hi, lo, vb, vs, mb, ms); n = len(c)
f = {k: v.astype(np.float32) for k, v in f.items()}; del hi, lo, vb, vs, mb, ms; gc.collect()   # Speicher sparen
for ref in ("XAG", "XPT"):
    s0r, cr, *_r, lr = raster(ref); x = np.full(n, np.nan); j = np.arange(n) + s0 - s0r; ok = (j >= 5) & (j < len(cr))
    x[ok] = np.log(cr[j[ok]]) - np.log(cr[j[ok] - 5]); f[f"{ref}_Ret_5s"] = x.astype(np.float32); del cr, _r, lr, x, j, ok; gc.collect()
ny = pd.to_datetime(np.arange(n) + s0, unit="s", utc=True).tz_convert("America/New_York")
f["Stunde"] = (ny.hour.to_numpy() + ny.minute.to_numpy() / 60.0).astype(np.float32); monat = (ny.year.to_numpy() * 100 + ny.month.to_numpy()).astype(np.int32); del ny; gc.collect()
namen = list(f); X = np.empty((n, len(namen)), np.float32)
for i, k in enumerate(namen): X[:, i] = f[k]
del f; gc.collect()
for h in (60, 300):
    y = np.full(n, np.nan); y[: n - h - 2] = c[1 + h: n - 1] - c[1: n - h - 1]; y[luecke] = np.nan
    gueltig = np.isfinite(y) & ~luecke; monate = sorted(set(monat)); ergebnis = []
    for i, m in enumerate(monate):
        if i < 2: continue   # mindestens 2 Monate Training
        tr = gueltig & np.isin(monat, monate[:i]); tr_idx = np.flatnonzero(tr)[::5]
        mod = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=500, l2_regularization=1.0, random_state=479)
        mod.fit(X[tr_idx], y[tr_idx])
        te = np.flatnonzero(gueltig & (monat == m)); p = mod.predict(X[te])
        for q in (0.01, 0.002, 0.0005):
            lo_t, hi_t = np.quantile(mod.predict(X[tr_idx[-200000:]]), [q, 1 - q])   # Schwellen aus dem Training (kein Blick in den Test)
            sel = te[(p > hi_t) | (p < lo_t)]; sg = np.sign(mod.predict(X[sel])) if len(sel) else np.array([])
            keep = nicht_ueberlappend(sel, h); sgk = np.sign(mod.predict(X[keep])) if len(keep) else np.array([])
            r = y[keep] * sgk
            ergebnis.append({"h_s": h, "monat": m, "quantil": q, "n": len(keep), "brutto_$": r.mean() if len(r) else np.nan, "summe_netto_$": (r - 0.25).sum() if len(r) else 0.0})
        print(h, m, "fertig", flush=True)
    e = pd.DataFrame(ergebnis); e.to_csv(f"nacht/r479_gold_ml_{h}s.csv", index=False)
    g = e.groupby("quantil").apply(lambda d: pd.Series({"Trades": d.n.sum(), "brutto_je_Trade_$": (d["brutto_$"] * d.n).sum() / max(d.n.sum(), 1),
                                                        "netto_gesamt_$": d["summe_netto_$"].sum(), "Monate_netto_plus": f"{(d['summe_netto_$'] > 0).sum()}/{len(d)}"}))
    print(f"\n=== h = {h} s (Walk-Forward {e.monat.min()}..{e.monat.max()}, Kosten 0,25 $ je Trade) ===\n{g.round(3).to_string()}")
