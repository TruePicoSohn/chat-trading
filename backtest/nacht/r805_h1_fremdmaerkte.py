# r805: Gegenprobe r804-H1 auf 8 fremden Aktienindizes (Vorab nacht/r805_vorab.json). Start im Ordner backtest/.
# Kern-Bot-Teil B je Markt auf die Kassasitzung uebertragen; Vergleich "Level fern (>= 0,25 ATR vom Vortagesschluss)" vs. "nah" in R.
# Datenregel (nicht im Vorab, reine Qualitaet): Sitzungen mit < 60 % der Minuten werden uebersprungen (Feiertage/Luecken im CFD-Feed).
import numpy as np, pandas as pd, glob
exec(open("nacht/r803_ict_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("@numba.njit(cache=True)", "@numba.njit"))
SITZ = {"SPXUSD": ("America/New_York", 570, 960), "GRXEUR": ("Europe/Berlin", 540, 1050), "FRXEUR": ("Europe/Paris", 540, 1050),
        "UKXGBP": ("Europe/London", 480, 990), "ETXEUR": ("Europe/Berlin", 540, 1050), "JPXJPY": ("Asia/Tokyo", 540, 900),
        "HKXHKD": ("Asia/Hong_Kong", 570, 960), "AUXAUD": ("Australia/Sydney", 600, 960), "NSXUSD": ("America/New_York", 570, 960)}
ZAEHLT = [m for m in SITZ if m != "NSXUSD"]

def b_trades(sym):
    tz, auf, zu = SITZ[sym]
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"/home/user/ftmo-1/histdata_m1/{sym}_1m/*.parquet"))]).drop_duplicates("t").sort_values("t")
    lt = pd.to_datetime(K.t.to_numpy(), unit="s", utc=True).tz_convert(tz)
    O, H, L, C = (K[c].to_numpy(np.float64) for c in "ohlc")
    MI = (lt.hour * 60 + lt.minute).to_numpy(); TAG = ((lt.tz_localize(None).normalize() - pd.Timestamp("2000-01-01")) // pd.Timedelta("1D")).to_numpy(); WT = lt.weekday.to_numpy()
    g.update(O=O, H=H, L=L, C=C); g["TK"] = 0.0
    u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]
    spannen = []; vor = None; out = []
    for tag, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= auf) & (MI[ii] < zu)]
        if WT[a] >= 5 or len(r) < 0.6 * (zu - auf) or MI[r[0]] > auf + 5: continue
        atr = np.mean(spannen[-14:]) if len(spannen) >= 14 else np.nan
        if vor is not None and np.isfinite(atr) and atr > 0:
            vh, vl, vc = vor; RB = 0.3 * atr
            pre = ii[MI[ii] == auf - 1]; fen = r[MI[r] < auf + 150]
            ex = r[MI[r] >= zu - 5]; ende = int(ex[0]) if len(ex) else int(r[-1])
            for lv, d in ((vh, 1), (vl, -1)):
                if len(pre) and ((d == 1 and C[pre[0]] >= lv) or (d == -1 and C[pre[0]] <= lv)): continue
                hit = fen[H[fen] >= lv] if d == 1 else fen[L[fen] <= lv]
                if len(hit) == 0: continue
                k = int(hit[0]); pp = pfad(O[k], H[k], L[k], C[k])
                if (d == 1 and O[k] >= lv) or (d == -1 and O[k] <= lv): e = O[k]; pe = list(pp)
                else:
                    q = next(q for q in range(1, 4) if (d == 1 and pp[q] >= lv) or (d == -1 and pp[q] <= lv)); e = lv; pe = [lv] + list(pp[q:])
                if k >= ende: continue
                sl = lv - d * RB; tp = lv + d * 2 * RB
                pk, _ = ausstieg(k, e, d, sl, tp, ende, pfad_ein=pe)
                if not np.isfinite(pk): continue
                out.append(dict(markt=sym, tag=tag, jahr=lt[a].year, d=d, abst=d * (lv - vc) / atr, R=pk / RB - 0.0002 * lv / RB))
        spannen.append(H[r].max() - L[r].min()); vor = (H[r].max(), L[r].min(), C[r[-1]])
    return pd.DataFrame(out)

if __name__ == "__main__":
    rng = np.random.default_rng(805)
    p("r805 - H1-Gegenprobe: B-Ausbruch 'fern' vs. 'nah' (0,25 ATR vom Vortagesschluss) auf fremden Indizes | Vorab nacht/r805_vorab.json")
    T = pd.concat([b_trades(m) for m in SITZ], ignore_index=True); T["fern"] = T.abst >= 0.25
    pfx = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
    def perm(R, F, B=10000):
        """einseitig: Anteil Permutationen mit Differenz >= beobachtet; Rueckgabe (diff, p, Summen fern je Permutation)"""
        nf = int(F.sum()); n = len(R); s_tot = R.sum(); sums = np.empty(B)
        for c0 in range(0, B, 1000):
            idx = np.argsort(rng.random((min(1000, B - c0), n)), axis=1)[:, :nf]; sums[c0:c0 + idx.shape[0]] = R[idx].sum(1)
        diffs = sums / nf - (s_tot - sums) / (n - nf); obs = R[F].mean() - R[~F].mean()
        return obs, (1 + (diffs >= obs - 1e-12).sum()) / (B + 1), sums
    zeilen = []; perm_sum = {}
    for m in SITZ:
        X = T[T.markt == m]; R = X.R.to_numpy(); F = X.fern.to_numpy()
        obs, pv, sums = perm(R, F); perm_sum[m] = (sums, R.sum(), int(F.sum()), len(R))
        zeilen.append(dict(markt=m, zaehlt=m in ZAEHLT, jahre=f"{X.jahr.min()}-{X.jahr.max()}", n_nah=int((~F).sum()), n_fern=int(F.sum()), R_nah=round(R[~F].mean(), 3),
                           R_fern=round(R[F].mean(), 3), diff=round(obs, 3), p=round(pv, 4), PF_alle=round(pfx(R), 2), PF_fern=round(pfx(R[F]), 2), PF_nah=round(pfx(R[~F]), 2)))
    Z = pd.DataFrame(zeilen); p(Z.to_string(index=False))
    # Gesamt ueber die 8 gezaehlten Maerkte (Etiketten nur innerhalb des Marktes getauscht)
    nf = sum(perm_sum[m][2] for m in ZAEHLT); nt = sum(perm_sum[m][3] for m in ZAEHLT); st_ = sum(perm_sum[m][1] for m in ZAEHLT)
    sf = sum(perm_sum[m][0] for m in ZAEHLT); dperm = sf / nf - (st_ - sf) / (nt - nf)
    G = T[T.markt.isin(ZAEHLT)]; obs = G.R[G.fern].mean() - G.R[~G.fern].mean(); pg = (1 + (dperm >= obs - 1e-12).sum()) / (len(dperm) + 1)
    npos = int((Z[Z.zaehlt]["diff"] > 0).sum())
    p(f"\nGESAMT 8 Maerkte: n {nt} (fern {nf}) | Schnitt-R fern {G.R[G.fern].mean():+.3f} vs. nah {G.R[~G.fern].mean():+.3f} | Differenz {obs:+.3f} | p {pg:.4f} | Differenz > 0 in {npos}/8 Maerkten")
    p("BESTANDEN" if (pg < 0.05 and npos >= 5) else "NICHT BESTANDEN")
    # beschreibend: Plateau-Schwellen gesamt
    for s in (0.1, 0.25, 0.4, 0.6):
        f = G.abst >= s; p(f"  (beschreibend) Schwelle {s:.2f}: Schnitt-R fern {G.R[f].mean():+.3f} (n {int(f.sum())}) vs. nah {G.R[~f].mean():+.3f} (n {int((~f).sum())})")
    T.to_csv("nacht/r805_trades.csv.gz", index=False)
    open("nacht/r805_log.txt", "w").write("\n".join(LOG) + "\n")
