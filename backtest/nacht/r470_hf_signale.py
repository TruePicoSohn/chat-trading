# Runde 470: Breite Signal-Suche fuer Haltedauern 10 s - 5 min auf 1-Sekunden-Daten (aus echten Ticks, r469).
# Fuer jedes Merkmal x Schwelle x Richtung (mit/gegen) x Haltedauer: Brutto-Ertrag je Trade (Einstieg naechste Sekunde,
# Ausstieg nach h Sekunden), nicht ueberlappende Ereignisse, Lernteil bis 2026-06-30 / Testteil ab 2026-07-01.
# Kosten je Runde (CFD-typisch): Gold 0,25 $, Silber 0,025 $, Platin 1,5 $, EUR 0,8 Pip, BTC 15 $.
# Kontrolle: dieselbe Auswertung mit zufaellig um 1-6 Stunden verschobenem Merkmal (gleiche Verteilung, kein Bezug).
import sys, numpy as np, pandas as pd, numba
KOSTEN = {"XAU": 0.25, "XAG": 0.025, "XPT": 1.5, "EUR": 0.00008, "BTC": 15.0}
H = (10, 30, 60, 120, 300)
GRENZE = int(pd.Timestamp("2026-07-01", tz="UTC").timestamp())

def raster(a):
    k = pd.read_parquet(f"daten/hf/{a}_1s.parquet"); s0, s1 = int(k.index[0]), int(k.index[-1]); n = s1 - s0 + 1
    i = (k.index.to_numpy() - s0).astype(np.int64)
    c = np.full(n, np.nan); c[i] = k.c.to_numpy(); hi = np.full(n, np.nan); hi[i] = k.h.to_numpy(); lo = np.full(n, np.nan); lo[i] = k.l.to_numpy()
    vb = np.zeros(n); vs = np.zeros(n); vb[i] = k.vb.to_numpy(); vs[i] = k.vs.to_numpy()
    mb = np.zeros(n); ms = np.zeros(n); mb[i] = k.mb.to_numpy(); ms[i] = k.ms.to_numpy()
    aktiv = np.zeros(n, bool); aktiv[i] = True
    c = pd.Series(c).ffill().to_numpy(); hi = np.where(np.isnan(hi), c, hi); lo = np.where(np.isnan(lo), c, lo)
    # Session-Luecken (> 10 Min ohne Trade) markieren: Einstieg/Halten darf keine Luecke ueberspannen
    letzte = pd.Series(np.where(aktiv, np.arange(n), np.nan)).ffill().to_numpy()
    luecke = (np.arange(n) - np.nan_to_num(letzte, nan=-1e9)) > 600
    # KORREKTUR (r471): Signale erst 15 Min nach dem Ende einer Pause (sonst zaehlt der Sprung ueber die Pause als "Sturz")
    letzte_luecke = pd.Series(np.where(luecke, np.arange(n), np.nan)).ffill().fillna(-1e9).to_numpy()
    luecke = luecke | ((np.arange(n) - letzte_luecke) < 900)
    return s0, c, hi, lo, vb, vs, mb, ms, luecke

@numba.njit(cache=True)
def nicht_ueberlappend(idx, h):
    out = np.empty(len(idx), np.int64); m = 0; frei = -1
    for j in idx:
        if j >= frei: out[m] = j; m += 1; frei = j + h + 1
    return out[:m]

def merkmale(c, hi, lo, vb, vs, mb, ms):
    S = pd.Series; f = {}
    r1 = np.diff(c, prepend=c[0]); vol300 = S(r1).abs().rolling(300, min_periods=60).mean().to_numpy() + 1e-12
    d = vb - vs; v = vb + vs
    for w in (5, 15, 60):
        f[f"OFI_{w}s"] = S(d).rolling(w).sum().to_numpy() / (S(v).rolling(600, min_periods=60).mean().to_numpy() * w + 1e-12)
        f[f"Ret_{w}s"] = (c - np.roll(c, w)) / (vol300 * np.sqrt(w))
    f["VolSpike_10s"] = np.sign(S(d).rolling(10).sum().to_numpy()) * S(v).rolling(10).sum().to_numpy() / (S(v).rolling(1800, min_periods=300).mean().to_numpy() * 10 + 1e-12)
    big = np.maximum(mb, ms); q = S(big).rolling(3600, min_periods=600).quantile(0.999).shift(1).to_numpy()
    f["GrosserTrade_3s"] = S(np.where(big > q, np.where(mb >= ms, 1.0, -1.0), 0.0)).rolling(3).sum().to_numpy()
    for w in (300, 900):
        hh = S(hi).rolling(w).max().shift(1).to_numpy(); ll = S(lo).rolling(w).min().shift(1).to_numpy()
        f[f"Ausbruch_{w // 60}m"] = np.where(c > hh, 1.0, np.where(c < ll, -1.0, 0.0))
    f["VWAPAbst_30m"] = (c - (S(c * v).rolling(1800, min_periods=300).sum() / S(v).rolling(1800, min_periods=300).sum()).to_numpy()) / (vol300 * np.sqrt(1800))
    return f

def auswerten(a, c, luecke, s0, f, kosten, verschiebung=0):
    n = len(c); zeilen = []
    lern = (np.arange(n) + s0) < GRENZE
    for name, x in f.items():
        x = np.roll(x, verschiebung) if verschiebung else x
        diskret = name.startswith(("Ausbruch", "GrosserTrade"))
        lagen = [(">", 0.5), ("<", -0.5)] if diskret else None
        if not diskret:
            ok = np.isfinite(x); qs = np.nanquantile(x[ok & lern], [0.001, 0.01, 0.99, 0.999])
            lagen = [("<", qs[0]), ("<", qs[1]), (">", qs[2]), (">", qs[3])]
        for op, thr in lagen:
            ev = (x > thr) if op == ">" else (x < thr)
            ev &= ~luecke
            richtung = 1.0 if op == ">" else -1.0
            for h in H:
                idx = np.flatnonzero(ev[: n - h - 2]); idx = idx[~luecke[idx + h + 1]]
                idx = nicht_ueberlappend(idx, h)
                if len(idx) < 30: continue
                r = (c[idx + 1 + h] - c[idx + 1]) * richtung   # "mit" dem Signal
                for modus, sg in (("mit", 1.0), ("gegen", -1.0)):
                    rr = r * sg; L = lern[idx]
                    zeilen.append({"asset": a, "merkmal": name, "lage": f"{op}{thr:.3g}", "h_s": h, "modus": modus, "n_L": int(L.sum()), "n_T": int((~L).sum()),
                                   "edge_L": rr[L].mean() / kosten if L.any() else np.nan, "edge_T": rr[~L].mean() / kosten if (~L).any() else np.nan,
                                   "treffer_T": (rr[~L] > kosten).mean() if (~L).any() else np.nan})
    return pd.DataFrame(zeilen)

if __name__ == "__main__":
    a = sys.argv[1]; s0, c, hi, lo, vb, vs, mb, ms, luecke = raster(a); f = merkmale(c, hi, lo, vb, vs, mb, ms)
    e = auswerten(a, c, luecke, s0, f, KOSTEN[a])
    rng = np.random.default_rng(470); z = auswerten(a, c, luecke, s0, f, KOSTEN[a], verschiebung=int(rng.integers(3600, 21600)))
    e.to_csv(f"nacht/r470_{a}.csv", index=False); z.to_csv(f"nacht/r470_{a}_zufall.csv", index=False)
    for nm, d in (("ECHT", e), ("ZUFALL", z)):
        gut = d[(d.edge_L > 1) & (d.edge_T > 1) & (d.n_T >= 30)]
        print(f"{a} {nm}: {len(d)} Varianten | Lernen>Kosten UND Test>Kosten: {len(gut)} | Median edge_T (in Kosten): {d.edge_T.median():.3f}", flush=True)
    print(e[(e.edge_L > 1) & (e.edge_T > 1) & (e.n_T >= 30)].sort_values("edge_T", ascending=False).head(15).round(2).to_string(index=False), flush=True)
    print("Beste nach Lernteil:"); print(e[e.n_T >= 30].sort_values("edge_L", ascending=False).head(10).round(2).to_string(index=False), flush=True)
