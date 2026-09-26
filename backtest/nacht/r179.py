# Runde 179: Kerzenmuster (Bild des Nutzers, alle Muster aus kerzen.py, beide Richtungen) auf MNQ 2026 ganzer Tag (Asien+London+NY), EXAKT aus Ticks gebaut.
# Kerzen 5/15/60 Min aus Ticks; Signal am Kerzenschluss; Stop hinter dem Muster (wie Bibliothek), Ziel 1R/2R/3R, Zeitausstieg 4 Std bzw. 16:10.
# Ausfuehrung auf 1-SEKUNDEN-Kerzen aus Ticks (Stop zuerst innerhalb der Sekunde): Einstieg erste Sekunde nach Kerzenschluss +1 Tick.
# Lernen Jan-Mai, Pruefen Jun-Sep, Muenzwurf-Kontrolle. Kosten 2,48 $ + 1 Tick je Seite (im Kurs).
import sys, glob, os; sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, kerzen
TICK = 0.25
def sek_daten():
    tl, oh, hh, ll, cc = [], [], [], [], []
    for f in sorted(glob.glob("daten/ticks_MNQ/trades_london/*.parquet")):
        tag = f[-18:-8]; vor = (pd.Timestamp(tag) - pd.offsets.BDay(1)).strftime("%Y-%m-%d")
        fs = [f"daten/ticks_MNQ/trades_asien/{vor}.parquet", f, f"daten/ticks_MNQ/trades/{tag}.parquet", f"daten/ticks_MNQ/trades_nachmittag/{tag}.parquet"]
        if not all(os.path.exists(x) for x in fs[1:]): continue
        x = pd.concat([pd.read_parquet(g, columns=["t", "price"]) for g in fs if os.path.exists(g)]).drop_duplicates()
        s = x.groupby(x.t // 1000).price.agg(["first", "max", "min", "last"])
        tl.append(s.index.to_numpy()); oh.append(s["first"].to_numpy()); hh.append(s["max"].to_numpy()); ll.append(s["min"].to_numpy()); cc.append(s["last"].to_numpy())
    t = np.concatenate(tl); o = np.concatenate(oh); h = np.concatenate(hh); l = np.concatenate(ll); c = np.concatenate(cc); k = np.argsort(t, kind="stable")
    t, o, h, l, c = t[k], o[k], h[k], l[k], c[k]; u = np.r_[True, t[1:] != t[:-1]]
    return t[u], o[u], h[u], l[u], c[u]
@numba.njit(cache=True)
def sim(t, o, h, l, c, st, dr, dist, crv, ende):
    n = len(t); res = np.full((len(st), 2), np.nan); frei = -1
    for q in range(len(st)):
        i = np.searchsorted(t, st[q])
        if i >= n or i <= frei or t[i] - st[q] > 60: continue
        d = dr[q]; e = o[i] + d * TICK; sl = e - d * dist[q]; tp = e + d * crv * dist[q]; j = i; x = np.nan
        while j < n:
            if t[j] >= ende[q] or (j > i and t[j] - t[j - 1] > 3600): x = o[j] - d * TICK if t[j] >= ende[q] and t[j] - t[j - 1] <= 3600 else c[j - 1] - d * TICK; break
            if (d == 1 and l[j] <= sl) or (d == -1 and h[j] >= sl): x = sl - d * TICK; break
            if (d == 1 and h[j] >= tp + TICK) or (d == -1 and l[j] <= tp - TICK): x = tp; break
            j += 1
        if x != x: break
        res[q, 0] = (x - e) * d * 2.0 - 2.48; res[q, 1] = t[i]; frei = j
    return res
if __name__ == "__main__":
    t, o, h, l, c = sek_daten(); print("Sekunden-Kerzen:", len(t), pd.to_datetime(t[0], unit="s"), "bis", pd.to_datetime(t[-1], unit="s"), flush=True)
    np.savez("nacht/r179_sek.npz", t=t, o=o, h=h, l=l, c=c)
    pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
    rows = []; rng = np.random.default_rng(1)
    for tf in (5, 15, 60):
        g = t // (tf * 60); ix = np.flatnonzero(np.r_[g[1:] != g[:-1], True]); ia = np.r_[0, ix[:-1] + 1]
        O, H, L, C = o[ia], np.maximum.reduceat(h, ia), np.minimum.reduceat(l, ia), c[ix]; tz = (g[ix] + 1) * tf * 60        # Kerzenschluss
        ny = pd.to_datetime(tz, unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
        ende = np.array([int(pd.Timestamp(f"{d_} 16:10", tz="America/New_York").timestamp()) for d_ in (ny + pd.Timedelta(hours=6)).strftime("%Y-%m-%d")])
        ende = np.minimum(ende, tz + 4 * 3600); lern = (ny < pd.Timestamp("2026-06-01", tz="America/New_York"))
        for pn, (L_, S_, stl, sts) in kerzen.muster(O, H, L, C, TICK).items():
            jj = np.flatnonzero((L_ | S_) & ((mi < 960) | (mi >= 1080)))
            if len(jj) < 40: continue
            d_ = np.where(L_[jj], 1, -1); dist = np.where(d_ == 1, C[jj] - stl[jj], sts[jj] - C[jj]) + TICK; ok = (dist >= 4) & (dist <= 150); jj, d_, dist = jj[ok], d_[ok], dist[ok]
            for crv in (1.0, 2.0, 3.0):
                for zuf in (False, True):
                    dd = rng.choice(np.array([-1, 1]), len(jj)) if zuf else d_
                    r = sim(t, o, h, l, c, tz[jj], dd.astype(np.int64), dist.astype(float), crv, ende[jj]); k = ~np.isnan(r[:, 0]); u = r[k, 0]
                    lk = pd.to_datetime(r[k, 1], unit="s") < pd.Timestamp("2026-06-01")
                    rows.append(dict(muster=pn, tf=tf, ziel=f"{crv:.0f}R", zufall=zuf, n_lern=int(lk.sum()), pf_lern=pf(u[lk]), n_pruef=int((~lk).sum()), pf_pruef=pf(u[~lk]), summe=u.sum()))
    E = pd.DataFrame(rows); E.to_pickle("nacht/r179.pkl"); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 200)
    e = E[~E.zufall & (E.n_lern >= 25) & (E.n_pruef >= 20)]; z = E[E.zufall & (E.n_lern >= 25) & (E.n_pruef >= 20)]
    print(f"\nEcht: {len(e)} Kombis, PF>1 in beiden: {((e.pf_lern > 1) & (e.pf_pruef > 1)).mean():.0%} | Muenzwurf: {((z.pf_lern > 1) & (z.pf_pruef > 1)).mean():.0%}")
    e = e.assign(beide=np.minimum(e.pf_lern, e.pf_pruef)); print(e.sort_values("beide", ascending=False).head(25).round(2).to_string(index=False))
    print("\nJe Muster (Median PF ueber TF/Ziele, echt):"); print(e.groupby("muster")[["pf_lern", "pf_pruef"]].median().sort_values("pf_pruef", ascending=False).round(2).to_string())
