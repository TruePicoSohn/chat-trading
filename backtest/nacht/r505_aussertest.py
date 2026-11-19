# Runde 505b: ECHTER Aussertest des Gold-Kerns auf HistData-TICKS 2023-2025 (Bid/Ask-Mitte, 1-s-Ausfuehrung) - Zeitraum vor allen bisher benutzten Daten.
# Regeln UNVERAENDERT aus r499/r503/r504. Kosten 0,35 $ und 0,60 $ (Median-Spread HistData 2023 0,33 $, 2024 0,35-0,44 $, 2025 0,51-0,70 $). Monate mit vielen fehlenden Stunden werden markiert.
import sys, glob, zipfile, re, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, zickzack_mss
from r481_ict_grid import ausfuehren, flat_zeit
from r502_goldkern_nachbarn import rahmen, fenster, spanne, sig_ausbruch, sig_mss
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan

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

# Datenqualitaet: Anzahl Stunden-Luecken (>= 50 min) je Monat laut HistData-Statusbericht (Tagespause 17-18 Uhr ~ 20/Monat ist normal)
luecken = {}
for zf in sorted(glob.glob("daten/histdata_ticks/zip/xauusd_*.zip")):
    with zipfile.ZipFile(zf) as z: txt = z.open([n for n in z.namelist() if n.endswith(".txt")][0]).read().decode(errors="ignore")
    g = [int(x) for x in re.findall(r"Gap of (\d+)s", txt)]; m = re.search(r"_(\d{4})_(\d{2})\.zip", zf); luecken[f"{m.group(1)}-{m.group(2)}"] = sum(1 for x in g if x >= 3000)
SCHLECHT = {k for k, v in luecken.items() if v > 35}
print("Monate mit vielen Stunden-Luecken (> 35):", sorted(SCHLECHT), flush=True)

def familien(asset):
    R15 = rahmen(kerzen(asset, 15)); mss, bos, sh, sl = zickzack_mss(R15["h"], R15["l"], R15["c"], 5); lh, ll = spanne(R15, 1200, 0)
    return {"MSS": sig_mss(R15, mss, sh, sl, fenster(R15["mi"], 1200, 0), 0.5, 200, 15), "AR": sig_ausbruch(R15, lh, ll, fenster(R15["mi"], 420, 690), 20, 1.5, 200, 15),
            "VT": sig_ausbruch(R15, R15["vh"], R15["vl"], fenster(R15["mi"], 120, 300), 20, 1.5, 0, 15)}
def kern(s0, c1, hi, lo, F, fams, kosten):
    S = np.vstack([np.column_stack([F[f], np.full(len(F[f]), rr), np.full(len(F[f]), i)]) for i, (f, rr) in enumerate(fams)]); S = S[np.argsort(S[:, 0], kind="stable")]
    sec = S[:, 0].astype(np.int64); ny = pd.to_datetime(sec, unit="s", utc=True).tz_convert("America/New_York"); tag = (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d")
    R, te = ausfuehren3(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 3], S[:, 4], S[:, 6], flat_zeit(sec), pd.factorize(tag)[0].astype(np.int64), kosten, 2.0)
    ok = np.isfinite(R)
    return pd.DataFrame({"zeit": pd.to_datetime(te[ok], unit="s"), "tag": np.asarray(tag)[ok], "R": R[ok], "risiko": np.abs(S[ok, 3] - S[ok, 4]),
                         "fam": [fams[int(i)][0] for i in S[ok, 7]]})

if __name__ == "__main__":
    alle = {"v1": [], "v2": []}; einzel = []; nachbarn = []; rng = np.random.default_rng(505)
    for asset in ("XAUH23", "XAUH24", "XAUH25"):
        s0, c1, hi, lo, *_ = raster(asset); F = familien(asset)
        for kosten in (0.35, 0.60):
            for name, fams in (("v1", (("MSS", 2.0), ("AR", 2.0), ("VT", 2.0))), ("v2", (("MSS", 3.0), ("AR", 2.0)))):
                D = kern(s0, c1, hi, lo, F, fams, kosten); D["kosten"] = kosten; alle[name].append(D)
            for f, rr in (("MSS", 2.0), ("MSS", 3.0), ("AR", 2.0), ("VT", 2.0)):
                S = F[f]; sec = S[:, 0].astype(np.int64)
                R, te = ausfuehren(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), rr), S[:, 5].astype(np.int64), flat_zeit(sec), kosten)
                ok = np.isfinite(R); mon = pd.to_datetime(te[ok], unit="s").strftime("%Y-%m"); gut = ~np.isin(mon, list(SCHLECHT))
                einzel.append(dict(jahr=asset[-2:], kosten=kosten, fam=f"{f} {rr:.0f}R", n=ok.sum(), pf=pf(R[ok]), R=R[ok].sum(), pf_gute_monate=pf(R[ok][gut]), n_gut=gut.sum()))
        # Nachbarschaft (wie r502, Kosten 0,35)
        def lauf(fam, par, S):
            if len(S) < 10: return
            S = S[np.argsort(S[:, 0], kind="stable")]; sec = S[:, 0].astype(np.int64)
            R, te = ausfuehren(s0, c1, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), 2.0), S[:, 5].astype(np.int64), flat_zeit(sec), 0.35)
            ok = np.isfinite(R); nachbarn.append(dict(jahr=asset[-2:], fam=fam, par=par, n=ok.sum(), pf=pf(R[ok]), R=R[ok].sum()))
        for tf in (10, 15, 20):
            R = rahmen(kerzen(asset, tf))
            for links in (4, 5, 6):
                mss, bos, sh, sl = zickzack_mss(R["h"], R["l"], R["c"], links)
                for von, bis, pu, en in itertools.product((1140, 1200, 1260), (1380, 0, 60), (0.3, 0.5, 0.8), (100, 200, 300)):
                    lauf("MSS Asien", (tf, links, von, bis, pu, en), sig_mss(R, mss, sh, sl, fenster(R["mi"], von, bis), pu, en, tf))
            gitter = list(itertools.product((1140, 1200, 1260), (1380, 0, 60), (360, 420, 480), (630, 690, 750), (15, 20, 25), (1.0, 1.5, 2.0), (100, 200, 300)))
            cache = {}
            for av, ab, nv, nb, ad, sm, en in [gitter[i] for i in rng.choice(len(gitter), 120, replace=False)]:
                if (av, ab) not in cache: cache[(av, ab)] = spanne(R, av, ab)
                lh, ll = cache[(av, ab)]; lauf("AsienRange NY", (tf, av, ab, nv, nb, ad, sm, en), sig_ausbruch(R, lh, ll, fenster(R["mi"], nv, nb), ad, sm, en, tf))
            for nv, nb, ad, sm in itertools.product((60, 120, 180), (240, 300, 360), (15, 20, 25), (1.0, 1.5, 2.0)):
                lauf("Vortag London", (tf, nv, nb, ad, sm), sig_ausbruch(R, R["vh"], R["vl"], fenster(R["mi"], nv, nb), ad, sm, 0, tf))
        print(asset, "fertig", flush=True); del c1, hi, lo
    E = pd.DataFrame(einzel); N = pd.DataFrame(nachbarn); E.to_csv("nacht/r505_einzel.csv", index=False); N.to_csv("nacht/r505_nachbarn.csv", index=False)
    print("\n=== Einzelfamilien (Basis-Einstellungen) je Jahr ==="); print(E.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print("\n=== Nachbarschaft je Jahr (Kosten 0,35, 2R): Anteil PF>1 / Median-PF ===")
    for (f, j), g in N.groupby(["fam", "jahr"]): print(f"  {f:14s} 20{j}: {len(g)} Nachbarn, {(g.pf > 1).mean():.0%} PF>1, Median {g.pf.median():.2f}")
    for f, g in N.groupby("fam"):
        s = g.groupby("par").R.sum(); print(f"  {f:14s} 2023-25 gesamt: {(s > 0).mean():.0%} der Nachbarn mit Gewinn ueber 3 Jahre")
    for name, teile in alle.items():
        D = pd.concat(teile); D.to_csv(f"nacht/r505_kern_{name}.csv", index=False)
        for kosten, g in D.groupby("kosten"):
            g = g.sort_values("zeit"); w = g.set_index("zeit").R.resample("W").sum(); gut = ~g.zeit.dt.strftime("%Y-%m").isin(SCHLECHT)
            jahre = " | ".join(f"{j}: {len(x)} Tr. PF {pf(x.R.to_numpy()):.2f} {x.R.sum():+.1f}R" for j, x in g.groupby(g.zeit.dt.year))
            print(f"\nKern {name}, Kosten {kosten}: {len(g)} Trades, PF {pf(g.R.to_numpy()):.2f}, {g.R.sum():+.1f} R, Wochen plus {(w > 0).mean():.0%}, "
                  f"nur gute Monate PF {pf(g[gut].R.to_numpy()):.2f} | {jahre}")
