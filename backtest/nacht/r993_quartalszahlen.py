# r993: Quartalszahlen-Reaktionstage (SEC 8-K 2.02) als Filter (Methode r976) + Luecken-Bot H2/H3. Vorab nacht/r993_vorab.json.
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
# Handelstage aus den Minutendaten (RTH 09:30-16:00), OPEX = 3. Freitag bzw. Handelstag davor
def rth_tage(datei):
    K = pd.read_parquet(datei, columns=["t", "o_adj", "c_adj", "c"]); ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    mm = ny.hour * 60 + ny.minute; s = (mm >= 570) & (mm < 960)
    return K[s].groupby(ny[s].normalize()).agg(o=("o_adj", "first"), c=("c_adj", "last"), roh=("c", "last"), n=("c", "size")).query("n >= 200")
TG = pd.concat([rth_tage("daten/nq_1m_db.parquet").loc[:"2018-12-31"], rth_tage("daten/mnq_1m_db.parquet").loc["2019-01-01":]])
E8 = pd.read_csv("daten/earnings_8k_202.csv", parse_dates=["annahme_utc"]); et = E8.annahme_utc.dt.tz_convert("America/New_York").dt.tz_localize(None)
tage = TG.index; reak = []
for t in et:
    tag = t.normalize(); mn = t.hour * 60 + t.minute
    ziel = tag + pd.Timedelta(days=1) if mn >= 960 else tag
    i = tage.searchsorted(ziel)
    if i < len(tage) and (tage[i] - ziel).days <= 4: reak.append(tage[i])
reak = pd.DatetimeIndex(sorted(set(reak)))
M = pd.DataFrame({"H1 reaktionstag": TG.index.isin(reak)}, index=TG.index)
M.index.name = "observation_date"
q(f"r993 - Quartalszahlen: {len(E8)} Meldungen -> {len(reak)} Reaktionstage | Anteil Merkmal-Tage: " + ", ".join(f"{c.split()[0]} {M[c].mean():.0%}" for c in M))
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
    X = X.merge(M.reset_index().rename(columns={"observation_date": "dt"}), on="dt", how="inner")      # Kalender ist vorab bekannt -> gleicher Tag erlaubt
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
# ---------------- H2/H3: Luecken-Bot an Reaktionstagen
from scipy.stats import ttest_1samp
src78 = open("nacht/r978_bigtrade_orb.py").read(); exec(src78[src78.index("def lauf("):src78.index("def handel(")])
rs = set(reak); RES = {"H2 Luecke mit": [], "H3 Luecke gegen": []}
for datei, j0, j1, skal, zn in (("daten/nq_1m_db.parquet", 2010, 2018, True, "NQ 2010-18"), ("daten/mnq_1m_db.parquet", 2019, 2026, False, "MNQ 2019-26")):
    K = pd.read_parquet(datei, columns=["t", "o_adj", "h_adj", "l_adj", "c_adj", "c"]); ny = pd.to_datetime(K.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
    K = K.assign(tag=ny.normalize(), m=ny.hour * 60 + ny.minute); K = K[(K.m >= 570) & (K.m < 960) & (K.tag.dt.year >= j0) & (K.tag.dt.year <= j1)]
    kurs = K.groupby(K.tag.dt.year).c.median(); sp = []; vc = None
    for tag, g in K.groupby("tag", sort=True):
        if len(g) < 300: continue
        m = g.m.to_numpy(); O, H, L, C = (g[x].to_numpy() for x in ("o_adj", "h_adj", "l_adj", "c_adj")); e5 = np.flatnonzero(m == 575); ex = np.flatnonzero(m == 955)
        if tag in rs and len(sp) >= 14 and vc is not None and m[0] == 570 and len(e5) and len(ex):
            A = float(np.mean(sp[-14:])); gap = O[0] - vc
            if abs(gap) > 0.1 * A:
                f = kurs[tag.year] / 20000.0 if skal else 1.0; k0 = int(e5[0]); e = O[k0]
                for nm, d in (("H2 Luecke mit", 1 if gap > 0 else -1), ("H3 Luecke gegen", -1 if gap > 0 else 1)):
                    x = lauf(O, H, L, C, k0, d, e, e - d * 0.1 * A, e + d * 1.0 * A, int(ex[0])); RES[nm].append(dict(zeit=zn, r=(d * (x - e) - 1.75 * f) / (0.1 * A)))
        sp.append(H.max() - L.min()); vc = C[-1]
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
q("\nH2/H3 Luecken-Bot an Reaktionstagen (R je Trade nach Kosten):")
for nm, rows in RES.items():
    X = pd.DataFrame(rows); t = [(len(y), pf(y), y.mean()) for y in (X[X.zeit == z].r.to_numpy() for z in ("NQ 2010-18", "MNQ 2019-26"))]
    p = ttest_1samp(X.r, 0, alternative="greater").pvalue; ok = all(x[1] > 1.15 for x in t) and p < 0.05
    q(f"  {nm}: NQ 2010-18 n {t[0][0]} PF {t[0][1]:.2f} {t[0][2]:+.3f} R | MNQ 2019-26 n {t[1][0]} PF {t[1][1]:.2f} {t[1][2]:+.3f} R | p {p:.4f} -> {'BESTANDEN (vor BH)' if ok else 'nicht bestanden'}")
open("nacht/r993_log.txt", "w").write("\n".join(LOG) + "\n")
