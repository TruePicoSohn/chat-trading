# r987: weitere FRED-Daten (Zins, Kredit, Dollar, Zinskurve) als adaptiver Regime-Filter, Methode wie r976. Vorab nacht/r987_vorab.json.
# Aufruf: cd backtest && python3 nacht/r976_vix_regime.py
import numpy as np, pandas as pd, numba
from math import erf, sqrt
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
s70 = open("nacht/r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
EP = pd.Timestamp("2000-01-01"); pw = lambda t: 0.5 * (1 - erf(t / sqrt(2))); sh = lambda x: x.mean() / x.std()
def orb(D, datei, skal):                                                # wie r972/r975 (Verzoegerung 0), Ergebnis in R nach Kosten
    O_, H_, L_, C_, MI, TAG, JAHR = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG", "JAHR"))
    kurs = pd.Series(D["CROH"]).groupby(JAHR).median()
    P = pd.read_parquet(datei, columns=["t", "v", "o", "c"]); ny = pd.to_datetime(P.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    mm = ny.hour * 60 + ny.minute; s5 = (mm >= 570) & (mm < 575); g5 = P[s5].groupby(ny[s5].normalize()).agg(v=("v", "sum"), o=("o", "first"), c=("c", "last"), n_=("v", "size")); g5 = g5[g5.n_ >= 4]
    eff = (g5.c - g5.o).abs() / g5.v; effr = eff / eff.rolling(20, min_periods=15).mean().shift(1)
    u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; sp = []; Z = []
    for tg, a, b in zip(u, st, en):
        ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
        if len(r) < 300: continue
        w = r[MI[r] < 575]; e5 = r[MI[r] == 575]; ex = r[MI[r] == 955]
        if len(w) >= 4 and len(e5) and len(ex) and MI[w[0]] == 570 and len(sp) >= 14:
            A = float(np.mean(sp[-14:])); body = C_[w[-1]] - O_[w[0]]
            if abs(body) > 0.05 * A:
                d = 1 if body > 0 else -1; e = O_[e5[0]]; R = 0.1 * A
                x, _, _, _ = walk(O_, H_, L_, C_, e5[0], 1, d, e, e - d * R, e + d * 10 * R, ex[0])
                f = kurs[JAHR[a]] / 20000.0 if skal else 1.0
                Z.append(dict(tag=int(tg), R=(d * (x - e) - 1.75 * f) / R, eff=effr.get(EP + pd.Timedelta(days=int(tg)), np.nan)))
        sp.append(H_[r].max() - L_[r].min())
    return pd.DataFrame(Z)
TEILE = {"ORB alle": [], "ORB EFF": [], "Kern A": [], "Kern B": []}
for datei, j0, j1, skal in (("daten/nq_1m_db.parquet", 2010, 2018, True), ("daten/mnq_1m_db.parquet", 2019, 2026, False)):
    D = lade(datei); m_ = (D["JAHR"] >= j0) & (D["JAHR"] <= j1); D = vorbereiten({k: v[m_] for k, v in D.items()})
    T = kand(D, BASIS, skal); T["R"] = (T.pkt - 1.74 * T.f) / T.R; O = orb(D, datei, skal)
    TEILE["ORB alle"].append(O[["tag", "R"]]); TEILE["ORB EFF"].append(O[O.eff > 1][["tag", "R"]])
    TEILE["Kern A"].append(T[T.bot == "A"][["tag", "R"]]); TEILE["Kern B"].append(T[T.bot == "B"][["tag", "R"]])
# ---------- FRED-Merkmale (Schlusswerte), je Trade der letzte Wert VOR dem Handelstag
F = pd.concat([pd.read_csv(f"daten/fred_{s}.csv", index_col=0, parse_dates=True, na_values=".").iloc[:, 0].rename(s) for s in ("DGS10", "BAA10Y", "DTWEXBGS", "T10Y2Y")], axis=1)
M = pd.DataFrame({"H1 zins_sprung": F.DGS10.dropna().diff() >= 0.10, "H2 kredit_sprung": F.BAA10Y.dropna().diff() >= 0.05,
                  "H3 dollar_sprung": F.DTWEXBGS.dropna().pct_change() >= 0.005, "H4 kurve_invers": F.T10Y2Y.dropna() < 0})
M = M[M.index >= "2009-06-01"]
for col in M.columns: M[col] = M[col].astype("boolean")
M = M.ffill().dropna().astype(bool)
q(f"r987 - FRED {M.index.min():%Y-%m-%d} - {M.index.max():%Y-%m-%d} | Anteil Merkmal-Tage: " + ", ".join(f"{c.split()[0]} {M[c].mean():.0%}" for c in M))
def adaptiv2(R, b, n):
    w = np.ones(len(R))
    for i in range(n, len(R)):
        rr, bb = R[i - n:i], b[i - n:i]
        if bb.any() and (~bb).any():
            dl = rr[bb].mean() - rr[~bb].mean()
            if dl > 0: w[i] = 1.5 if b[i] else 0.5
            elif dl < 0: w[i] = 0.5 if b[i] else 1.5
    w[n:] /= w[n:].mean(); return w
H = []
for teil, L in TEILE.items():
    X = pd.concat(L).sort_values("tag", kind="stable").reset_index(drop=True); X["dt"] = EP + pd.to_timedelta(X.tag, "D")
    X = pd.merge_asof(X, M.reset_index().rename(columns={"index": "dt", "observation_date": "dt"}).sort_values("dt"), on="dt", allow_exact_matches=False).dropna()
    for h in M.columns:
        R, b = X.R.to_numpy(), X[h].astype(bool).to_numpy(); n = 250
        w = adaptiv2(R, b, n); R2, g2 = R[n:], R[n:] * w[n:]; dd = g2 - R2; t = dd.mean() / dd.std() * np.sqrt(len(dd))
        yr = X.dt.dt.year.to_numpy()[n:]; h1, h2 = yr <= 2017, yr > 2017
        beide = sh(g2[h1]) > sh(R2[h1]) and sh(g2[h2]) > sh(R2[h2])
        H.append(dict(k=f"{teil} x {h}", p=pw(t), beide=beide, txt=f"n {len(R2):4d} | Sharpe {sh(R2):.3f}->{sh(g2):.3f} | H1 {sh(R2[h1]):.3f}->{sh(g2[h1]):.3f} | H2 {sh(R2[h2]):.3f}->{sh(g2[h2]):.3f} | "
                      f"R Merkmal {R[b].mean():+.3f} vs nicht {R[~b].mean():+.3f} (Anteil {b.mean():.0%})"))
H = pd.DataFrame(H).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["ok"] = H.bh & H.beide & (H.p < 0.05)
q(f"\n  {m} Hypothesen | BH q 0,10: {int(H.bh.sum())} | BESTANDEN: {int(H.ok.sum())}")
for r in H.itertuples(): q(f"  {r.k:28s} {r.txt} | p {r.p:.4f} | {'beide' if r.beide else '-'} {'BH' if r.bh else '-'} {'BESTANDEN' if r.ok else 'nicht'}")
open("nacht/r987_log.txt", "w").write("\n".join(LOG) + "\n")
