# Runde 472: Gold "Sturz/Anstieg in w Sekunden >= X $ -> dagegen" als Strategie auf echten Ticks.
# Erkennung auf 1-s-Raster (r470, mit Pausen-Korrektur), Einstieg erster Tick >= Erkennung + 1 s + Verzoegerung 0,5 s,
# Ausstieg nach h Sekunden (erster Tick danach). Kosten 0,25 $ (Basis) und 0,40 $ (Stress) je Runde.
# Aufteilung: Silber bewegt sich im selben Fenster mit (>= 1/3 der Gold-Bewegung in %, gleiches Vorzeichen) = Marktbewegung,
# sonst "nur Binance-Gold" (Liquidations-Docht, beim CFD-Broker evtl. nicht vorhanden).
# Kontrolle: 200 x gleich viele Zufalls-Einstiege zur selben Stunde (NY) -> p-Wert fuer den mittleren Ertrag.
import sys, glob, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster, nicht_ueberlappend
GRENZE = int(pd.Timestamp("2026-07-01", tz="UTC").timestamp())
s0, c, hi, lo, vb, vs, mb, ms, luecke = raster("XAU"); s0s, cs, *_r = raster("XAG")
ts, ps = [], []
for f in sorted(glob.glob("daten/ticks_XAUUSDT_um/*.parquet")):
    d = pd.read_parquet(f, columns=["price", "t"]); ts.append(d.t.to_numpy(np.int64)); ps.append(d.price.to_numpy(np.float64))
T = np.concatenate(ts); P = np.concatenate(ps); o = np.argsort(T, kind="stable"); T, P = T[o], P[o]
ny_std = pd.to_datetime(np.arange(len(c)) + s0, unit="s", utc=True).tz_convert("America/New_York").hour.to_numpy()

def handel(idx, richtung, h, latenz_ms=500):
    t_ein = (idx + s0 + 1) * 1000 + latenz_ms; i = np.searchsorted(T, t_ein); ok = i < len(T)
    j = np.searchsorted(T, T[np.minimum(i, len(T) - 1)] + h * 1000); ok &= j < len(T)
    r = np.full(len(idx), np.nan); r[ok] = (P[j[ok]] - P[i[ok]]) * richtung[ok]; return r

rng = np.random.default_rng(472); zeilen = []
moegliche = np.flatnonzero(~luecke[: len(c) - 400]); stunde_m = ny_std[moegliche]
POOL = {hh: moegliche[stunde_m == hh] for hh in range(24)}   # einmal vorberechnet
for w in (15, 60):
    dg = c - np.roll(c, w); gpct = dg / np.roll(c, w)
    j = np.arange(len(c)) + s0 - s0s; okj = (j - w >= 0) & (j < len(cs))
    spct = np.full(len(c), np.nan); spct[okj] = (cs[j[okj]] - cs[j[okj] - w]) / cs[j[okj] - w]
    markt = (np.sign(spct) == np.sign(gpct)) & (np.abs(spct) >= np.abs(gpct) / 3)
    for X in (2.0, 3.0, 5.0, 8.0, 12.0):
        for seite, ev in (("Sturz->kaufen", dg <= -X), ("Anstieg->verkaufen", dg >= X)):
            ev = ev & ~luecke
            for h in (30, 60, 120, 300):
                idx = nicht_ueberlappend(np.flatnonzero(ev[: len(c) - 400]), h); idx = idx[~luecke[idx + h + 2]]
                if len(idx) < 20: continue
                richtung = np.full(len(idx), 1.0 if seite.startswith("Sturz") else -1.0)
                r = handel(idx, richtung, h); L = (idx + s0) < GRENZE; M = markt[idx]
                # Zufallskontrolle (gleiche Stunden-Verteilung, gleiche Richtung)
                z = []
                for _ in range(200):
                    zi = np.empty(len(idx), np.int64)
                    for hh in np.unique(ny_std[idx]):
                        m_h = ny_std[idx] == hh; zi[m_h] = rng.choice(POOL[hh], m_h.sum())
                    z.append(np.nanmean(handel(np.sort(zi), richtung, h)))
                pval = (np.sum(np.array(z) >= np.nanmean(r)) + 1) / 201
                for teil, m in (("alle", np.ones(len(idx), bool)), ("mit Silber", M), ("nur Gold", ~M)):
                    rr = r[m]; Lm = L[m]
                    if len(rr) < 10: continue
                    zeilen.append({"w_s": w, "X_$": X, "seite": seite, "h_s": h, "teil": teil, "n": len(rr), "n_T": int((~Lm).sum()),
                                   "brutto_$": np.nanmean(rr), "netto_L_$": np.nanmean(rr[Lm]) - 0.25 if Lm.any() else np.nan,
                                   "netto_T_$": np.nanmean(rr[~Lm]) - 0.25 if (~Lm).any() else np.nan, "netto_stress_$": np.nanmean(rr) - 0.40,
                                   "median_$": np.nanmedian(rr), "treffer": np.nanmean(rr > 0.25), "p_zufall": pval if teil == "alle" else np.nan})
e = pd.DataFrame(zeilen); e.to_csv("nacht/r472_gold_spikes.csv", index=False)
pd.set_option("display.width", 250)
print("Bestehen (netto Lernen > 0 UND netto Test > 0, alle, p < 0,05):")
g = e[(e.teil == "alle") & (e.netto_L_ > 0) & (e.netto_T_ > 0) & (e.p_zufall < 0.05)] if False else e[(e.teil == "alle") & (e["netto_L_$"] > 0) & (e["netto_T_$"] > 0) & (e.p_zufall < 0.05)]
print(g.round(3).to_string(index=False))
print("\nMarktbewegung (mit Silber) vs. nur Binance-Gold, Kaufen nach Sturz, w=15:")
print(e[(e.seite == "Sturz->kaufen") & (e.w_s == 15)].pivot_table(index=["X_$", "h_s"], columns="teil", values="brutto_$").round(2).to_string())
print("\nAnzahl je Teil (w=15, Sturz):"); print(e[(e.seite == "Sturz->kaufen") & (e.w_s == 15) & (e.h_s == 60)][["X_$", "teil", "n", "n_T"]].to_string(index=False))
