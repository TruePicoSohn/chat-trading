# Runde 484: Malaysian SnR (MSnR) auf echten Ticks. Level aus KERZENKOERPERN an Wendepunkten:
#   A-Level (Widerstand) = hoechster Koerper (max(open,close)) im Fenster +-w Kerzen; V-Level (Unterstuetzung) = tiefster Koerper.
#   Bestaetigt erst w Kerzen spaeter (kein Vorgriff). "Frisch" bis ein Docht das Level beruehrt.
# Einstiege: (1) Abpraller: Limit am frischen Level (V kaufen, A verkaufen) bei erster Beruehrung;
#            (2) RBS/SBR: Schlusskurs bricht ein Level -> Limit beim Ruecktest des gebrochenen Levels in Bruchrichtung (einmalig).
# Ausfuehrung wie r481 (1-s-Raster): Limit liegt ab Beginn der Kerze, in der das Level schon bekannt und frisch war -> exakte Fuellung beim Beruehren.
# Filter: Trend (EMA200 der Kerzen), Killzone; Stop = Level -/+ Puffer x ATR; Ziel 1/2/3R; flat 16:50 NY. Lern 2/3 / Test 1/3, Zufall 100x.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen
from r481_ict_grid import ausfuehren, flat_zeit, KOSTEN

def msnr_signale(k, w, art, trend, kz, puffer, tf_s):
    o, h, l, c = (k[x].to_numpy(np.float64) for x in "ohlc"); n = len(c); t = k.index.to_numpy()
    bh, bl = np.maximum(o, c), np.minimum(o, c)
    atr = pd.Series(np.maximum(h, np.roll(c, 1)) - np.minimum(l, np.roll(c, 1))).rolling(14).mean().to_numpy()
    e200 = pd.Series(c).ewm(span=200, adjust=False).mean().to_numpy()
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
    KZ = {"alle": np.ones(n, bool), "Asien": mi >= 1200, "LondonOpen": (mi >= 120) & (mi < 300), "NY": (mi >= 420) & (mi < 690)}[kz]
    A, V = [], []          # aktive Level: [preis, frisch, gebrochen_seit, verbraucht]
    out = []
    for i in range(2 * w + 210, n - 1):
        j = i - w          # Kandidat bestaetigt jetzt (rechts w Kerzen gesehen)
        if bh[j] == bh[j - w: j + w + 1].max(): A.append([bh[j], True, -1, False])
        if bl[j] == bl[j - w: j + w + 1].min(): V.append([bl[j], True, -1, False])
        A, V = A[-8:], V[-8:]
        # Kerze i+1: Limit-Auftraege fuer bekannte Level (Stand nach Kerze i)
        if KZ[i + 1] and np.isfinite(atr[i]):
            up = c[i] > e200[i]
            if art == "Abpraller":
                for L in V:
                    if L[1] and not L[3] and l[i + 1] <= L[0] and (not trend or up) and L[0] < c[i]:
                        out.append((int(t[i + 1]), 1, 1, L[0], L[0] - puffer * atr[i], int(t[i + 1]) + tf_s)); L[3] = True
                for L in A:
                    if L[1] and not L[3] and h[i + 1] >= L[0] and (not trend or not up) and L[0] > c[i]:
                        out.append((int(t[i + 1]), -1, 1, L[0], L[0] + puffer * atr[i], int(t[i + 1]) + tf_s)); L[3] = True
            else:  # RBS/SBR: gebrochenes A wird Unterstuetzung (kaufen), gebrochenes V wird Widerstand (verkaufen)
                for L in A:
                    if L[2] >= 0 and not L[3] and l[i + 1] <= L[0] and (not trend or up) and L[0] < c[i]:
                        out.append((int(t[i + 1]), 1, 1, L[0], L[0] - puffer * atr[i], int(t[i + 1]) + tf_s)); L[3] = True
                for L in V:
                    if L[2] >= 0 and not L[3] and h[i + 1] >= L[0] and (not trend or not up) and L[0] > c[i]:
                        out.append((int(t[i + 1]), -1, 1, L[0], L[0] + puffer * atr[i], int(t[i + 1]) + tf_s)); L[3] = True
        # Zustand nach Kerze i+1 aktualisieren: Beruehrung -> nicht mehr frisch, Schlussbruch -> gebrochen
        for L in A:
            if h[i + 1] >= L[0]: L[1] = False
            if L[2] < 0 and c[i + 1] > L[0]: L[2] = i + 1
        for L in V:
            if l[i + 1] <= L[0]: L[1] = False
            if L[2] < 0 and c[i + 1] < L[0]: L[2] = i + 1
    return out

pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
if __name__ == "__main__":
    asset = sys.argv[1]; s0, c1, hi, lo, *_ = raster(asset); kosten = KOSTEN[asset]; rng = np.random.default_rng(484); zeilen = []
    for tf in (15, 60):
        k = kerzen(asset, tf)
        for w in (2, 3, 5):
            for art in ("Abpraller", "RBS/SBR"):
                for trend in (False, True):
                    for kz in ("alle", "Asien", "LondonOpen", "NY"):
                        for puffer in (0.3, 0.6):
                            S = np.array(msnr_signale(k, w, art, trend, kz, puffer, tf * 60), dtype=np.float64)
                            if len(S) < 30: continue
                            sec = S[:, 0].astype(np.int64); flat = flat_zeit(sec)
                            for rr in (1.0, 2.0, 3.0):
                                R, te = ausfuehren(s0, c1, hi, lo, sec - 1, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), rr), S[:, 5].astype(np.int64), flat, kosten)
                                ok = np.isfinite(R); r = R[ok]; tt = te[ok]
                                if len(r) < 30: continue
                                Lm = tt < np.quantile(tt, 2 / 3); p = np.nan
                                if pf(r[Lm]) > 1.1 and pf(r[~Lm]) > 1.1:
                                    zp = []
                                    for _ in range(100):
                                        dz = rng.choice([-1, 1], len(S)); stz = np.where(dz == S[:, 1], S[:, 4], 2 * S[:, 3] - S[:, 4])
                                        Rz, _t = ausfuehren(s0, c1, hi, lo, sec - 1, dz.astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], stz, np.full(len(S), rr), S[:, 5].astype(np.int64), flat, kosten)
                                        rz = Rz[np.isfinite(Rz)]; zp.append(pf(rz) if len(rz) else 0)
                                    p = (np.sum(np.array(zp) >= pf(r)) + 1) / 101
                                woche = pd.Series(r, index=pd.to_datetime(tt, unit="s")).resample("W").sum()
                                zeilen.append({"asset": asset, "tf": tf, "w": w, "einstieg": art, "trend": trend, "kz": kz, "puffer": puffer, "rr": rr, "n": len(r),
                                               "je_Woche": len(r) / max(1, len(woche)), "WR": (r > 0).mean(), "PF": pf(r), "PF_L": pf(r[Lm]), "PF_T": pf(r[~Lm]),
                                               "R": r.sum(), "Wochen_plus": (woche > 0).mean(), "p_zufall": p})
        print(asset, tf, "fertig", flush=True)
    e = pd.DataFrame(zeilen); e.to_csv(f"nacht/r484_{asset}.csv", index=False)
    g = e[(e.PF_L > 1.1) & (e.PF_T > 1.1) & (e.p_zufall <= 0.05)]
    print(f"{asset}: {len(e)} Varianten | bestanden {len(g)} | Median PF {e.PF.median():.2f} | Anteil PF>1 {(e.PF > 1).mean():.0%}")
    print("Familien (Einstieg x Trend): Anteil PF>1 / Median PF:"); print(e.groupby(["einstieg", "trend"]).PF.agg(lambda x: f"{(x > 1).mean():.0%} / {x.median():.2f}").to_string())
    print(g.sort_values("PF", ascending=False).head(15).round(2).to_string(index=False))
