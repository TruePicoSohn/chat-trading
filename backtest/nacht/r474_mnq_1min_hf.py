# Runde 474: MNQ 1-5 Minuten halten (kuerzer geht mit den vorhandenen Daten nicht): Signal-Suche auf 1-Minuten-Kerzen mit Kauf/Verkaufsvolumen
# (daten/mnq_1m_delta.parquet, 09/2025-09/2026, 09:14-16:14 NY, aus echten Ticks gebaut). Einstieg Eroeffnung der naechsten Minute,
# Ausstieg Eroeffnung h Minuten spaeter. Kosten 1,0 Pkt je Runde (Lucid 0,50 $/Seite + 1 Tick Schlupf je Seite).
# Lernen bis 2026-04-30, Test ab 2026-05-01. Kontrolle: Merkmal um zufaellig 1-5 Tage verschoben.
import numpy as np, pandas as pd
d = pd.read_parquet("daten/mnq_1m_delta.parquet").sort_values("t").reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["tag"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute
KOSTEN = 1.0; H = (1, 2, 3, 5); GRENZE = "2026-05-01"
g = d.groupby("tag"); delta = d.buy - d.sell; vol = d.buy + d.sell
r1 = d.c.diff().where(d.tag == d.tag.shift()); atr = r1.abs().groupby(d.tag).transform(lambda s: s.rolling(30, min_periods=10).mean()) + 1e-9
F = {}
for w in (1, 3, 5, 15):
    F[f"OFI_{w}m"] = delta.groupby(d.tag).transform(lambda s: s.rolling(w).sum()) / (vol.groupby(d.tag).transform(lambda s: s.rolling(60, min_periods=10).mean()) * w + 1e-9)
    F[f"Ret_{w}m"] = (d.c - d.c.groupby(d.tag).shift(w)) / (atr * np.sqrt(w))
F["VolSpike_1m"] = np.sign(delta) * vol / (vol.groupby(d.tag).transform(lambda s: s.rolling(60, min_periods=10).mean()) + 1e-9)
hh = d.h.groupby(d.tag).transform(lambda s: s.rolling(15).max().shift(1)); ll = d.l.groupby(d.tag).transform(lambda s: s.rolling(15).min().shift(1))
F["Ausbruch_15m"] = pd.Series(np.where(d.c > hh, 1.0, np.where(d.c < ll, -1.0, 0.0)))
o_next = d.o.groupby(d.tag).shift(-1)
def scan(verschiebung=0):
    rows = []; lern = (d.tag < GRENZE).to_numpy()
    for name, x in F.items():
        x = x.shift(verschiebung) if verschiebung else x
        diskret = name.startswith("Ausbruch")
        lagen = [(">", 0.5), ("<", -0.5)] if diskret else [("<", x[lern].quantile(0.01)), ("<", x[lern].quantile(0.05)), (">", x[lern].quantile(0.95)), (">", x[lern].quantile(0.99))]
        for op, thr in lagen:
            ev = ((x > thr) if op == ">" else (x < thr)).to_numpy() & (d.mi.to_numpy() < 16 * 60 - 6)
            sg = 1.0 if op == ">" else -1.0
            for h in H:
                o_exit = d.o.groupby(d.tag).shift(-(h + 1)); r = ((o_exit - o_next) * sg).to_numpy()
                idx = np.flatnonzero(ev & np.isfinite(r)); keep = []; frei = -1
                for i in idx:
                    if i >= frei: keep.append(i); frei = i + h + 1
                keep = np.array(keep, int)
                for modus, s2 in (("mit", 1), ("gegen", -1)):
                    rr = r[keep] * s2; L = lern[keep]
                    rows.append({"merkmal": name, "lage": f"{op}{thr:.3g}", "h_min": h, "modus": modus, "n_L": int(L.sum()), "n_T": int((~L).sum()),
                                 "edge_L": rr[L].mean() / KOSTEN, "edge_T": rr[~L].mean() / KOSTEN})
    return pd.DataFrame(rows)
e = scan(); z = scan(verschiebung=int(np.random.default_rng(474).integers(400, 2000)))
e.to_csv("nacht/r474_mnq_1min.csv", index=False)
for nm, x in (("ECHT", e), ("ZUFALL", z)):
    print(f"{nm}: {len(x)} Varianten | Lernen>Kosten UND Test>Kosten: {((x.edge_L > 1) & (x.edge_T > 1)).sum()} | Median edge_T {x.edge_T.median():.3f} | bestes edge_T {x.edge_T.max():.2f}")
print(e[(e.edge_L > 1) & (e.edge_T > 1)].sort_values("edge_T", ascending=False).head(10).round(2).to_string(index=False))
print("Beste nach Lernteil:"); print(e.sort_values("edge_L", ascending=False).head(10).round(2).to_string(index=False))
