# Runde 504: Konten fuer Gold-Kern v2 (MSS Asien 3R + AsienRange NY 2R) gegen v1 (3 Familien je 2R), echte Ticks, EINE Position gleichzeitig,
# Tagesstopp -2R (Handelstag ab 18:00 NY). MFFU Builder 50K (MGC, 10 $/Punkt, 1-40 Kontrakte) per Wochen-Bootstrap 26 Wochen aus (a) allen Wochen,
# (b) nur Testwochen, (c) "vorsichtig": jedes R um die Haelfte des mittleren R gekuerzt. Vantage XAUUSD (0,01 Lot = 1 oz), 1 % Risiko, 50 % Wochenentnahme.
import sys, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, zickzack_mss
from r481_ict_grid import flat_zeit, KOSTEN
from r502_goldkern_nachbarn import rahmen, fenster, spanne, sig_ausbruch, sig_mss
from r486_mffu_builder import simuliere
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
TEST = pd.Timestamp("2026-07-28"); rng = np.random.default_rng(504)

@numba.njit(cache=True)
def ausfuehren3(s0, c, hi, lo, e_sec, e_dir, e_ref, e_stop, e_rr, e_flat, e_tag, kosten, tag_stop):
    n = len(c); m = len(e_sec); R = np.full(m, np.nan); t_ein = np.full(m, -1, np.int64); frei = -1; tag_akt = -1; tag_r = 0.0
    for k in range(m):
        i = e_sec[k] - s0 + 1
        if e_tag[k] != tag_akt: tag_akt = e_tag[k]; tag_r = 0.0
        if i <= frei or i >= n - 2 or tag_r <= -tag_stop: continue
        d = e_dir[k]; ein = c[i]; risiko = abs(ein - e_stop[k])
        if risiko <= 0: continue
        sl = e_stop[k]; tp = ein + d * risiko * e_rr[k]; flat = e_flat[k] - s0; aus = np.nan; q = i + 1
        while q < n:
            if q >= flat: aus = c[q]; break
            if (d == 1 and lo[q] <= sl) or (d == -1 and hi[q] >= sl): aus = sl; break
            if (d == 1 and hi[q] >= tp) or (d == -1 and lo[q] <= tp): aus = tp; break
            q += 1
        if np.isnan(aus): continue
        R[k] = ((aus - ein) * d - kosten) / risiko; t_ein[k] = i + s0; frei = q; tag_r += R[k]
    return R, t_ein

s0, c1, hi, lo, *_ = raster("XAU"); R15 = rahmen(kerzen("XAU", 15)); mss, bos, sh, sl = zickzack_mss(R15["h"], R15["l"], R15["c"], 5); lh, ll = spanne(R15, 1200, 0)
F = {"MSS": sig_mss(R15, mss, sh, sl, fenster(R15["mi"], 1200, 0), 0.5, 200, 15), "AR": sig_ausbruch(R15, lh, ll, fenster(R15["mi"], 420, 690), 20, 1.5, 200, 15),
     "VT": sig_ausbruch(R15, R15["vh"], R15["vl"], fenster(R15["mi"], 120, 300), 20, 1.5, 0, 15)}
def kern(fams):
    S = np.vstack([np.column_stack([F[f], np.full(len(F[f]), rr)]) for f, rr in fams]); S = S[np.argsort(S[:, 0], kind="stable")]
    sec = S[:, 0].astype(np.int64); ny = pd.to_datetime(sec, unit="s", utc=True).tz_convert("America/New_York"); tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d")
    tag_id = pd.factorize(tag)[0].astype(np.int64)
    R, te = ausfuehren3(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 3], S[:, 4], S[:, 6], flat_zeit(sec), tag_id, KOSTEN["XAU"], 2.0)
    ok = np.isfinite(R); D = pd.DataFrame({"zeit": pd.to_datetime(te[ok], unit="s"), "tag": np.asarray(tag)[ok], "R": R[ok], "risiko": np.abs(S[ok, 3] - S[ok, 4])})
    D["woche"] = D.zeit.dt.strftime("%G-%V"); return D
def mffu(D, risiko, laeufe=1500):
    sd = D.risiko * 10.0; k = np.floor(risiko / sd); k = np.where((k == 0) & (sd <= 1.5 * risiko), 1, k); k = np.minimum(k, 40); D = D.assign(pnl=D.R * sd * k)[k > 0]
    wochen = [[(t, list(g2.pnl)) for t, g2 in g.groupby("tag", sort=True)] for _, g in D.groupby("woche", sort=True)]; res = []
    for _ in range(laeufe):
        tage = []; datum = pd.Timestamp("2027-01-04")
        for wi in rng.integers(0, len(wochen), 26):
            for j, (_t, p) in enumerate(wochen[wi]): tage.append(((datum + pd.Timedelta(days=j)).strftime("%Y-%m-%d"), p))
            datum += pd.Timedelta(days=7)
        if len(tage) > 2: res.append(simuliere(tage, 0, max_tage=len(tage)))
    return pd.DataFrame(res)
def vantage(D, kap0):
    kap = kap0; entn = 0.0; n_w = 0; wo = None
    for r in D.itertuples():
        if wo is not None and r.woche != wo and kap > kap0: b = (kap - kap0) * 0.5; kap -= b; entn += b; n_w += 1
        wo = r.woche; lots = np.floor(0.01 * kap / r.risiko)            # Anzahl 0,01-Lots (1 oz je 0,01 Lot)
        if lots < 1: continue
        kap += r.R * r.risiko * lots
    w = D.woche.nunique(); return entn / w, n_w / w, kap
for name, fams in (("v1 (MSS 2R + AR 2R + Vortag 2R)", (("MSS", 2.0), ("AR", 2.0), ("VT", 2.0))), ("v2 (MSS 3R + AR 2R)", (("MSS", 3.0), ("AR", 2.0)))):
    D = kern(fams); X = D[D.zeit >= TEST]; w = D.set_index("zeit").R.resample("W").sum(); wx = X.set_index("zeit").R.resample("W").sum()
    print(f"\n===== {name}: {len(D)} Trades ({len(D) / len(w):.1f}/Woche), PF {pf(D.R.to_numpy()):.2f}, {D.R.sum():+.1f} R, Wochen plus {(w > 0).mean():.0%} | "
          f"Testteil {len(X)} Trades PF {pf(X.R.to_numpy()):.2f}, {X.R.sum():+.1f} R, Wochen plus {(wx > 0).mean():.0%}", flush=True)
    D.to_csv(f"nacht/r504_trades_{name[:2]}.csv", index=False)
    vors = D.assign(R=D.R - D.R.mean() / 2)
    for teil, DD in (("alle Wochen", D), ("nur Testwochen", X), ("vorsichtig (R - halber Mittelwert)", vors)):
        for risiko in (150, 250, 400):
            r = mffu(DD, risiko)
            print(f"  MFFU {teil:34s} Risiko {risiko} $: >=1 Auszahlung {(r.Auszahlungen > 0).mean():.0%} | Auszahlungen Median {r.Auszahlungen.median():.0f} | "
                  f"Wochen mit Auszahlung {r['Wochen_mit_Auszahlung_%'].median():.0f} % | erste nach {r.erste_Auszahlung_Tag.median():.0f} Tagen | Evals {r.Evals.median():.0f} | "
                  f"netto 26 Wo. Median {r.netto.median():,.0f} $ (25 % {r.netto.quantile(0.25):,.0f} / 75 % {r.netto.quantile(0.75):,.0f})", flush=True)
    for kap0 in (325, 1100, 3300, 11000):
        a, b, e = vantage(D, kap0); av, bv, ev = vantage(vors, kap0)
        print(f"  Vantage {kap0:>6,} $ (1 % Risiko, 50 % Entnahme): {a:,.1f} $/Woche, Entnahme in {b:.0%} der Wochen | vorsichtig {av:,.1f} $/Woche ({bv:.0%})", flush=True)
