# Runde 473: DOM / Orderbuch-Signale fuer 10 s - 5 min auf den kostenlosen Tardis-Tagen (Binance XAUUSDT, 1. jedes Monats 01-11/2026).
# Je Sekunde letzter Orderbuch-Stand (25 Stufen): Ungleichgewicht Bid/Ask auf Stufe 1, 1-5, 1-10, 1-25, Microprice-Abweichung,
# dazu Trade-Ungleichgewicht der letzten 10 s (aus den Binance-aggTrades). Vorhersage der Mitte nach h Sekunden.
# Lernen = erste 6 Tage, Test = letzte 5 Tage. Kosten 0,25 $ je Runde (CFD-typisch); Binance selbst waere teurer.
import glob, numpy as np, pandas as pd
H = (10, 30, 60, 120, 300); teile = []
for f in sorted(glob.glob("daten/tardis_XAUUSDT/book_snapshot_25_*.csv.gz")):
    tag = f[-17:-7]
    cols = ["timestamp"] + [f"{s}[{i}].{k}" for i in range(25) for s in ("asks", "bids") for k in ("price", "amount")]
    d = pd.read_csv(f, usecols=cols, dtype={c: "float32" for c in cols if c != "timestamp"})
    if len(d) < 1000: continue
    d["s"] = d.timestamp // 1_000_000; d = d.groupby("s").last()
    a = lambda i, k: d[f"asks[{i}].{k}"].to_numpy(np.float64); b = lambda i, k: d[f"bids[{i}].{k}"].to_numpy(np.float64)
    mid = (a(0, "price") + b(0, "price")) / 2
    x = pd.DataFrame(index=d.index); x["mid"] = mid; x["spread"] = a(0, "price") - b(0, "price")
    for n in (1, 5, 10, 25):
        sb = sum(b(i, "amount") for i in range(n)); sa = sum(a(i, "amount") for i in range(n)); x[f"Imb_{n}"] = (sb - sa) / (sb + sa + 1e-12)
    x["Micro"] = ((a(0, "price") * b(0, "amount") + b(0, "price") * a(0, "amount")) / (a(0, "amount") + b(0, "amount") + 1e-12) - mid)
    # Trades desselben Tages (Binance aggTrades) -> Trade-Ungleichgewicht 10 s
    tf = f"daten/ticks_XAUUSDT_um/{tag}.parquet"
    try:
        t = pd.read_parquet(tf); t["s"] = t.t // 1000; q = np.where(t.side == "B", t["size"], -t["size"])
        flow = pd.Series(q, index=t.s).groupby(level=0).sum().reindex(x.index, fill_value=0.0)
        vol = pd.Series(np.abs(q), index=t.s).groupby(level=0).sum().reindex(x.index, fill_value=0.0)
        x["TradeImb_10s"] = flow.rolling(10).sum() / (vol.rolling(10).sum() + 1e-12)
    except Exception:
        x["TradeImb_10s"] = np.nan
    full = x.reindex(np.arange(x.index[0], x.index[-1] + 1)).ffill()
    for h in H: full[f"fwd_{h}"] = full.mid.shift(-(h + 1)) - full.mid.shift(-1)   # Einstieg naechste Sekunde
    full["tag"] = tag; teile.append(full); print(tag, len(x), "Sekunden, Spread Median", round(float(np.median(x.spread)), 3), flush=True)
D = pd.concat(teile); tage = sorted(D.tag.unique()); lern = D.tag.isin(tage[:6]); D.to_parquet("daten/hf/XAU_dom_1s.parquet")
zeilen = []
for m in ("Imb_1", "Imb_5", "Imb_10", "Imb_25", "Micro", "TradeImb_10s"):
    v = D[m]; qlo, qhi = v[lern].quantile([0.05, 0.95])
    for h in H:
        y = D[f"fwd_{h}"]; ok = v.notna() & y.notna()
        sig = np.where(v > qhi, 1.0, np.where(v < qlo, -1.0, 0.0))
        for teil, mm in (("Lernen", lern), ("Test", ~lern)):
            k = ok & mm & (sig != 0)
            # nicht ueberlappend: hoechstens 1 Ereignis je h Sekunden
            idx = np.flatnonzero(k.to_numpy()); keep = []; frei = -1
            for i in idx:
                if i >= frei: keep.append(i); frei = i + h + 1
            keep = np.array(keep, int); r = sig[keep] * y.to_numpy()[keep]
            zeilen.append({"merkmal": m, "h_s": h, "teil": teil, "n": len(keep), "brutto_$": r.mean() if len(r) else np.nan,
                           "netto_$": r.mean() - 0.25 if len(r) else np.nan, "korr": np.corrcoef(v[ok & mm], y[ok & mm])[0, 1]})
e = pd.DataFrame(zeilen); e.to_csv("nacht/r473_gold_dom.csv", index=False)
print(e.pivot_table(index=["merkmal", "h_s"], columns="teil", values=["brutto_$", "korr"]).round(3).to_string())
