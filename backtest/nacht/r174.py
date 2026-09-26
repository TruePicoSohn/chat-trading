# Runde 174: TIEFENSUCHE MNQ (1m-Kerzen 2021-09..2026-09). Entscheidungszeitpunkte 10:00..15:30 (alle 30 Min), Haltedauer 30/60/120 Min oder bis 15:59.
# 17 Merkmale (nur Vergangenheit), je in Drittel geteilt (Grenzen NUR aus Lernzeit), Regeln = 1, 2 oder 3 Bedingungen gleichzeitig, Long oder Short.
# Lernen 2021-09..2023, Validieren 2024-2025, Endpruefung 2026 (nur fuer Ueberlebende), Gegenprobe ES mit derselben Regel.
# Ueberlebt: n_lern >= 40, t_lern > 3, n_val >= 25, gleiche Richtung und t_val > 2. NULL: Tage der Zielrenditen zufaellig vertauscht (20 Laeufe).
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
ZEITEN = list(range(600, 931, 30)); HS = (30, 60, 120, "bis 15:59")
KOST = {"MNQ": ("pkt", 1.74), "ES": ("pkt", 1.0), "MGC": ("pkt", 0.45), "BTC": ("bp", 5.0), "MCL": ("pkt", 0.045)}
def baue(m):
    d = markt.lade(m); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    d = d.assign(dt=ny.dt.strftime("%Y-%m-%d"), mi=ny.dt.hour * 60 + ny.dt.minute, sess=(ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d"))
    r = d[(d.mi >= 570) & (d.mi < 960)]
    piv = {k: r.pivot_table(index="dt", columns="mi", values=k, aggfunc="first") for k in ("o", "h", "l", "c", "v")}
    tage = piv["c"].index[(piv["c"].notna().sum(axis=1) > 380)]; P = {k: v.loc[tage].reindex(columns=range(570, 960)) for k, v in piv.items()}
    for k in ("o", "h", "l"): P[k] = P[k].fillna(P["c"].ffill(axis=1))
    P["c"] = P["c"].ffill(axis=1); P["v"] = P["v"].fillna(0)
    O, H, L, C, V = (P[k].to_numpy() for k in "ohlcv")
    dayH, dayL = np.nanmax(H, 1), np.nanmin(L, 1); atr = pd.Series(dayH - dayL).rolling(14).mean().shift().to_numpy(); atr100 = pd.Series(dayH - dayL).rolling(100).mean().shift().to_numpy()
    prevC = np.r_[np.nan, C[:-1, -1]]; prevO = np.r_[np.nan, O[:-1, 0]]; pdH = np.r_[np.nan, dayH[:-1]]; pdL = np.r_[np.nan, dayL[:-1]]
    on = d[(d.mi >= 1080) | (d.mi < 570)].groupby("sess").agg(onH=("h", "max"), onL=("l", "min")).reindex(tage)
    onH, onL = on.onH.to_numpy(), on.onL.to_numpy()
    tp = (H + L + C) / 3; vw = np.cumsum(tp * V, 1) / np.maximum(np.cumsum(V, 1), 1); cumv = np.cumsum(V, 1)
    cumref = pd.DataFrame(cumv).rolling(20, min_periods=10).mean().shift().to_numpy()
    dt = pd.to_datetime(tage); dow = dt.dayofweek.to_numpy(); mon = dt.to_period("M"); s = pd.Series(0, index=range(len(tage)))
    pos = s.groupby(mon.to_numpy()).cumcount().to_numpy(); rev = s.groupby(mon.to_numpy()).cumcount(ascending=False).to_numpy(); tom = ((rev == 0) | (pos < 2)).astype(float)
    F = {}; Y = {}
    for T in ZEITEN:
        k = T - 570; c = C[:, k - 1]; hi = np.nanmax(H[:, :k], 1); lo = np.nanmin(L[:, :k], 1); A = atr
        F[T] = {"Rendite seit 09:30": (c - O[:, 0]) / A, "Rendite 30 Min": (c - C[:, max(k - 31, 0)]) / A, "Rendite 60 Min": (c - C[:, max(k - 61, 0)]) / A,
                "Nachtluecke": (O[:, 0] - prevC) / A, "Vortag Rendite": (prevC - prevO) / A, "Lage im Tagesbereich": (c - lo) / np.maximum(hi - lo, 1e-9),
                "VWAP-Abstand": (c - vw[:, k - 1]) / A, "Abstand Nachthoch": (c - onH) / A, "Abstand Nachttief": (c - onL) / A,
                "Abstand Vortageshoch": (c - pdH) / A, "Abstand Vortagestief": (c - pdL) / A, "Spanne bisher": (hi - lo) / A,
                "Volumen rel": cumv[:, k - 1] / cumref[:, k - 1], "Vola-Regime": atr / atr100, "Wochentag": dow.astype(float), "Monatswechsel": tom}
        for h in HS:
            e = k + (h if h != "bis 15:59" else 389 - k)
            if e > 389: continue
            art, kv = KOST[m]; Y[(T, h)] = (np.log(C[:, e]) - np.log(O[:, k])) * 1e4, (kv / O[:, k] * 1e4 if art == "pkt" else np.full(len(O), kv))
    return tage, F, Y
def bins(F, lern):
    B = {}
    for T, fs in F.items():
        B[T] = {}
        for n, x in fs.items():
            if n in ("Wochentag",): b = np.where(x == 0, 0, np.where(x == 4, 2, 1)).astype(float)
            elif n == "Monatswechsel": b = x.copy()
            else:
                q1, q2 = np.nanquantile(x[lern], [1 / 3, 2 / 3]); b = np.where(x <= q1, 0, np.where(x <= q2, 1, 2)).astype(float)
            b[~np.isfinite(x)] = np.nan; B[T][n] = b
    return B
def suche(tage, B, Y, perm=None, grp=None, maxk=3, sammle=True):
    per = np.where(tage < "2024", 0, np.where(tage < "2026", 1, 2)); namen = list(next(iter(B.values())).keys()); out = []; cnt = 0
    for (T, h), (y, kost) in Y.items():
        yy = y if perm is None else y[perm]; kk = kost
        for kx in range(1, maxk + 1):
            for comb in itertools.combinations(namen, kx):
                bs = [B[T][n] for n in comb]; ok = np.all([np.isfinite(b) for b in bs], 0) & np.isfinite(yy)
                code = np.zeros(len(yy), int)
                for b in bs: code = code * 3 + np.nan_to_num(b).astype(int)
                nc = 3 ** kx
                for dr in (1, -1):
                    val = dr * yy - kk
                    st = []
                    for p in (0, 1, 2):
                        m_ = ok & (per == p); n = np.bincount(code[m_], minlength=nc); s1 = np.bincount(code[m_], weights=val[m_], minlength=nc); s2 = np.bincount(code[m_], weights=val[m_] ** 2, minlength=nc)
                        mu = s1 / np.maximum(n, 1); sd = np.sqrt(np.maximum(s2 / np.maximum(n, 1) - mu ** 2, 1e-9)); st.append((n, mu, mu / sd * np.sqrt(np.maximum(n, 1))))
                    (n0, m0, t0), (n1, m1, t1), (n2, m2, t2) = st
                    sel = (n0 >= 40) & (t0 > 3) & (n1 >= 25) & (t1 > 2)
                    cnt += int(sel.sum())
                    if sammle:
                        for cidx in np.flatnonzero(sel):
                            dig = []; c_ = cidx
                            for _ in range(kx): dig.append(c_ % 3); c_ //= 3
                            dig = dig[::-1]
                            out.append(dict(zeit=f"{T // 60}:{T % 60:02d}", H=h, richtung="Long" if dr == 1 else "Short", regel=" & ".join(f"{a}={'tief mittel hoch'.split()[b] if a not in ('Wochentag', 'Monatswechsel') else ('Mo Di-Do Fr'.split()[b] if a == 'Wochentag' else ('nein', 'ja', '?')[b])}" for a, b in zip(comb, dig)),
                                            n_lern=n0[cidx], bp_lern=m0[cidx], t_lern=t0[cidx], n_val=n1[cidx], bp_val=m1[cidx], t_val=t1[cidx], n_2026=n2[cidx], bp_2026=m2[cidx], t_2026=t2[cidx], _k=(T, h, comb, tuple(dig), dr)))
    return cnt, pd.DataFrame(out)
if __name__ == "__main__":
    MK = sys.argv[1] if len(sys.argv) > 1 else "MNQ"; GEG = {"MNQ": "ES", "ES": "MNQ", "MGC": "MCL", "BTC": "MNQ"}[MK]; NN = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    tage, F, Y = baue(MK); tage = np.asarray(tage); lern = tage < "2024"; B = bins(F, lern)
    nreg = len(Y) * sum(len(list(itertools.combinations(range(16), k))) * 3 ** k for k in (1, 2, 3)) * 2
    cnt, R = suche(tage, B, Y); print(f"{MK}: {len(tage)} Tage, {nreg:,} Regeln getestet | UEBERLEBENDE (Lern t>3 und Validierung t>2): {cnt}", flush=True)
    rng = np.random.default_rng(4); NU = []
    for i in range(NN):
        c_, _ = suche(tage, B, Y, perm=rng.permutation(len(tage)), sammle=False); NU.append(c_); print(f"  Null {i}: {c_}", flush=True)
    NU = np.array(NU); print(f"NULL Ueberlebende: Median {np.median(NU):.0f}, 95% {np.quantile(NU, 0.95):.0f}, Max {NU.max()} | echt {cnt} -> besser als {(NU < cnt).mean():.0%} der Zufallslaeufe")
    R.to_pickle(f"nacht/r174_{MK}_R.pkl")
    if len(R):
        tE, FE, YE = baue(GEG); tE = np.asarray(tE); BE = bins(FE, tE < "2024"); per = np.where(tE < "2024", 0, np.where(tE < "2026", 1, 2))
        es = []
        for k in R._k:
            T, h, comb, dig, dr = k
            if (T, h) not in YE: es.append((np.nan, np.nan)); continue
            y, kost = YE[(T, h)]; m_ = np.all([BE[T][n] == g for n, g in zip(comb, dig)], 0) & np.isfinite(y); v = dr * y[m_] - kost[m_]
            es.append((len(v), v.mean() if len(v) else np.nan))
        R["n_ES"] = [a for a, _ in es]; R["bp_ES_alle"] = [b for _, b in es]
        pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 90)
        print("\n== Ueberlebende (sortiert nach Validierung), mit 2026 und ES:")
        print(R.drop(columns="_k").sort_values("t_val", ascending=False).head(60).round(2).to_string(index=False))
        print(f"\n2026 (ungesehen): Anteil Ueberlebende im Plus {(R.bp_2026 > 0).mean():.0%}, Ø {R.bp_2026.mean():+.1f} Bp | Gegenmarkt gleiche Regel im Plus {(R.bp_ES_alle > 0).mean():.0%}")
