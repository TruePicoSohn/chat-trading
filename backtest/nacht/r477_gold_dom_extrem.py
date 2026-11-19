# Runde 477: Orderbuch-Ungleichgewicht (r473) mit strengeren Schwellen und Kombination Buch + Trades (gleiche Richtung).
# Frage: Wird der Brutto-Ertrag je Trade groesser als die CFD-Kosten (0,25 $; optimistisch 0,15 $)? Lernen = erste 6 Tage, Test = letzte 5.
import numpy as np, pandas as pd
D = pd.read_parquet("daten/hf/XAU_dom_1s.parquet"); tage = sorted(D.tag.unique()); lern = D.tag.isin(tage[:6]).to_numpy(); rows = []
def ereignisse(sig, h, maske):
    idx = np.flatnonzero((sig != 0) & maske); keep = []; frei = -1
    for i in idx:
        if i >= frei: keep.append(i); frei = i + h + 1
    return np.array(keep, int)
for name in ("Imb_1", "Imb_10", "Imb_1+Trades", "Imb_10+Trades", "Imb_1+Imb_10+Trades"):
    for q in (0.05, 0.01, 0.002):
        def stufe(m):
            v = D[m].to_numpy(); lo, hi = np.nanquantile(v[lern], [q, 1 - q]); return np.where(v > hi, 1, np.where(v < lo, -1, 0))
        teile = name.replace("Trades", "TradeImb_10s").split("+"); s = stufe(teile[0])
        for t in teile[1:]: s = np.where(stufe(t) == s, s, 0)
        for h in (10, 30, 60, 120, 300):
            y = D[f"fwd_{h}"].to_numpy(); ok = np.isfinite(y)
            for teil, m in (("L", lern), ("T", ~lern)):
                k = ereignisse(s, h, ok & m); r = s[k] * y[k]
                rows.append({"signal": name, "quantil": q, "h_s": h, "teil": teil, "n": len(k), "brutto": r.mean() if len(k) else np.nan})
e = pd.DataFrame(rows).pivot_table(index=["signal", "quantil", "h_s"], columns="teil", values=["brutto", "n"]).round(3)
e.columns = [f"{a}_{b}" for a, b in e.columns]; e.to_csv("nacht/r477_gold_dom_extrem.csv")
print("Brutto-Ertrag je Trade in $ (Kosten CFD 0,25 $, optimistisch 0,15 $):")
print(e[(e.n_L >= 20) & (e.n_T >= 20)].sort_values("brutto_T", ascending=False).head(20).to_string())
print(f"\nVarianten mit brutto > 0,25 $ in Lernen UND Test (je >= 20 Trades): {((e.brutto_L > 0.25) & (e.brutto_T > 0.25) & (e.n_L >= 20) & (e.n_T >= 20)).sum()} von {len(e)}")
print(f"... mit brutto > 0,15 $ in beiden: {((e.brutto_L > 0.15) & (e.brutto_T > 0.15) & (e.n_L >= 20) & (e.n_T >= 20)).sum()}")
