# Runde 481: ICT-Bausteine (LuxAlgo ICT Concepts) x bekannte Filter x Ausstiege auf echten Ticks (1-s-Raster) fuer Gold/Silber/Platin/EUR/BTC.
# Einstiege: MSS, BOS, Sweep+MSS (Umkehr), FVG-Ruecklauf nach MSS (Limit), Volume-Imbalance-Ruecklauf (Limit), Displacement-Kerze im Trend.
# Filter: Killzone (keine/NY/LondonOpen/LondonClose/Asien) x EMA200-Trend (aus/an). Stop: letztes Swing-Tief/-Hoch (mind. 0,5 ATR), Ziel 1R/2R/3R,
# spaetestens 16:50 NY flat (MFFU: nichts ueber Nacht). Ausfuehrung Sekunde fuer Sekunde (Stop vor Ziel in derselben Sekunde).
# Kosten je Runde in Preis-Einheiten (Futures/MFFU bzw. CFD/Vantage, jeweils die hoehere wird verwendet). Lernen = erste 2/3, Test = letztes 1/3.
# Kontrolle: gleiche Einstiege/Stops mit Zufallsrichtung (30 x) -> p-Wert.
import sys, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, bausteine
KOSTEN = {"XAU": 0.35, "XAG": 0.03, "XPT": 2.0, "EUR": 0.0003, "BTC": 60.0}   # konservativ: jeweils teurere Variante (Futures vs CFD)

@numba.njit(cache=True)
def ausfuehren(s0, c, hi, lo, e_sec, e_dir, e_typ, e_px, e_stop, e_rr, e_gueltig, e_flat, kosten):
    """e_typ 0 = Market (Schluss der ersten Sekunde nach Signal), 1 = Limit e_px bis e_gueltig. Eine Position je Lauf. Rueckgabe R je Signal (nan = kein Trade)."""
    n = len(c); m = len(e_sec); R = np.full(m, np.nan); t_ein = np.full(m, -1, np.int64); frei = -1
    for k in range(m):
        i = e_sec[k] - s0 + 1
        if i <= frei or i >= n - 2: continue
        d = e_dir[k]; ein = np.nan; j = i
        if e_typ[k] == 0:
            ein = c[i]
        else:
            ende = e_gueltig[k] - s0
            while j < n and j <= ende:
                if (d == 1 and lo[j] <= e_px[k]) or (d == -1 and hi[j] >= e_px[k]): ein = e_px[k]; break
                j += 1
            if np.isnan(ein): continue
        risiko = abs(ein - e_stop[k])
        if risiko <= 0: continue
        sl = e_stop[k]; tp = ein + d * risiko * e_rr[k]; flat = e_flat[k] - s0; aus = np.nan; q = j + 1
        while q < n:
            if q >= flat: aus = c[q]; break
            if (d == 1 and lo[q] <= sl) or (d == -1 and hi[q] >= sl): aus = sl; break
            if (d == 1 and hi[q] >= tp) or (d == -1 and lo[q] <= tp): aus = tp; break
            q += 1
        if np.isnan(aus): continue
        R[k] = ((aus - ein) * d - kosten) / risiko; t_ein[k] = j + s0; frei = q
    return R, t_ein

def signale(b, art, kz, trend, tf_s):
    n = len(b["c"]); up = b["c"] > b["ema200"]; out = []
    kzm = np.ones(n, bool) if kz == "alle" else b["kz"][kz]
    for i in range(210, n - 1):
        if not kzm[i]: continue
        d = 0; typ = 0; px = np.nan
        if art == "MSS": d = int(b["mss"][i])
        elif art == "BOS": d = int(b["bos"][i])
        elif art == "Sweep+MSS":
            if b["mss"][i] != 0:
                fen = slice(max(0, i - 6), i + 1)
                if b["mss"][i] == 1 and b["sweep_tief"][fen].any(): d = 1
                if b["mss"][i] == -1 and b["sweep_hoch"][fen].any(): d = -1
        elif art == "FVG-Ruecklauf":
            fen = slice(max(0, i - 6), i + 1)
            if b["fvg_up"][i] and (b["mss"][fen] == 1).any(): d, typ, px = 1, 1, b["fvg_up_top"][i]
            if b["fvg_dn"][i] and (b["mss"][fen] == -1).any(): d, typ, px = -1, 1, b["fvg_dn_btm"][i]
        elif art == "VI-Ruecklauf":
            if b["vi_up"][i] and up[i]: d, typ, px = 1, 1, max(b["c"][i - 1], b["o"][i - 1])
            if b["vi_dn"][i] and not up[i]: d, typ, px = -1, 1, min(b["c"][i - 1], b["o"][i - 1])
        elif art == "Displacement":
            if b["disp_up"][i]: d = 1
            if b["disp_dn"][i]: d = -1
        if d == 0: continue
        if trend and ((d == 1) != up[i]): continue
        swing = b["sl"][i] if d == 1 else b["sh"][i]; atr = b["atr"][i]
        if not np.isfinite(swing) or not np.isfinite(atr): continue
        ref = px if typ == 1 else b["c"][i]
        stop = min(swing, ref - 0.5 * atr) if d == 1 else max(swing, ref + 0.5 * atr)
        if abs(ref - stop) > 6 * atr: continue
        t_end = int(b["t"][i]) + tf_s; out.append((t_end, d, typ, ref, stop, t_end + 10 * tf_s))
    return out

def flat_zeit(sek):
    """Naechstes 16:50 NY nach dem Signal (Unix-Sekunden). KORREKTUR: einheitenunabhaengig rechnen (pandas-Zeitaufloesung)."""
    ny = pd.DatetimeIndex(pd.to_datetime(sek, unit="s", utc=True)).tz_convert("America/New_York")
    f = ny.normalize() + pd.Timedelta(hours=16, minutes=50); f = f.where(ny < f, f + pd.Timedelta(days=1))
    return ((f.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)

if __name__ == "__main__":
    asset = sys.argv[1]; s0, c, hi, lo, *_ = raster(asset); kosten = KOSTEN[asset]; rng = np.random.default_rng(481); zeilen = []
    for tf in (5, 15):
        k = kerzen(asset, tf); b = bausteine(k)
        for art in ("MSS", "BOS", "Sweep+MSS", "FVG-Ruecklauf", "VI-Ruecklauf", "Displacement"):
            for kz in ("alle", "NY", "LondonOpen", "LondonClose", "Asien"):
                for trend in (False, True):
                    sig = signale(b, art, kz, trend, tf * 60)
                    if len(sig) < 30: continue
                    S = np.array(sig, dtype=np.float64); sec = S[:, 0].astype(np.int64); flat = flat_zeit(sec)
                    for rr in (1.0, 2.0, 3.0):
                        R, te = ausfuehren(s0, c, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4],
                                           np.full(len(S), rr), S[:, 5].astype(np.int64), flat, kosten)
                        ok = np.isfinite(R); r = R[ok]; tt = te[ok]
                        if len(r) < 30: continue
                        grenze = np.quantile(tt, 2 / 3); L = tt < grenze
                        pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
                        woche = pd.Series(r, index=pd.to_datetime(tt, unit="s")).resample("W").sum()
                        # Zufallsrichtung (gleiche Einstiegszeiten; Stop gespiegelt)
                        zp = []
                        for _ in range(30):
                            dz = rng.choice([-1, 1], len(S)); stz = np.where(dz == S[:, 1], S[:, 4], 2 * S[:, 3] - S[:, 4])
                            Rz, _t = ausfuehren(s0, c, hi, lo, sec, dz.astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], stz, np.full(len(S), rr),
                                                S[:, 5].astype(np.int64), flat, kosten)
                            rz = Rz[np.isfinite(Rz)]; zp.append(pf(rz) if len(rz) else 0)
                        zeilen.append({"asset": asset, "tf": tf, "einstieg": art, "killzone": kz, "trend": trend, "rr": rr, "n": len(r),
                                       "je_Woche": len(r) / max(1, len(woche)), "WR": (r > 0).mean(), "PF": pf(r), "PF_L": pf(r[L]), "PF_T": pf(r[~L]),
                                       "R_Summe": r.sum(), "Wochen_plus": (woche > 0).mean(), "p_zufall": (np.sum(np.array(zp) >= pf(r)) + 1) / 31})
        print(asset, tf, "fertig", flush=True)
    e = pd.DataFrame(zeilen); e.to_csv(f"nacht/r481_{asset}.csv", index=False)
    gut = e[(e.PF_L > 1.1) & (e.PF_T > 1.1) & (e.p_zufall <= 0.05)]
    print(f"{asset}: {len(e)} Varianten | PF Lernen>1,1 UND Test>1,1 UND p<=0,05: {len(gut)} | Median PF {e.PF.median():.2f}")
    print(gut.sort_values("PF_T", ascending=False).head(15).round(2).to_string(index=False))
