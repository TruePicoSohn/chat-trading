# Runde 308c: Tiefenpruefung "Fuehrungs-Ausbruch": MNQ bricht Vortages-Hoch/-Tief (RTH), ES (gleiche Minute, laufend seit 09:30) noch NICHT -> MIT MNQ, flat 16:00.
# (1) Rollentausch: ES bricht, MNQ nicht -> MNQ mit ES (Aufholen) / gegen; (2) Spiegel auf ES handeln (ES fuehrt, MNQ nicht -> ES mit ES);
# (3) long/short getrennt; (4) Einstiegszeit-Fenster; (5) Kosten x2; (6) Korrelation/Kombination mit dem Sitzungsplan (r275-Trades) je Tag.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
X = matrizen("MNQ"); Y = matrizen("ES"); A, okq = ausrichten(X, Y)
S, M = X["C"].shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
def stufe(Z, Hq, Lq):
    D = Z["D"]; ph, pl = D.h.shift(1).to_numpy(), D.l.shift(1).to_numpy()
    qa = pd.Series(np.nanmax(Hq[:, r0:e], 1)).shift(1).to_numpy(); qb = pd.Series(np.nanmin(Lq[:, r0:e], 1)).shift(1).to_numpy()
    rqH = np.fmax.accumulate(np.where(j >= r0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= r0, Lq, np.inf), 1)
    return ph, pl, qa, qb, rqH, rqL
def erst2(u, d_):
    ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
def run(Z, en, dr, kost, nm, maske=None):
    en = np.asarray(en, np.int64); dr = np.asarray(dr, np.int64)
    if maske is not None: en = np.where(maske, en, -1); dr = np.where(maske, dr, 0)
    r = sim(Z["PH"], Z["PL"], Z["P"], en, dr, e, 0, np.zeros(S), np.zeros(S), kost); ok = ~np.isnan(r)
    q = [pf(r[ok & (Z["per"] == k)]) for k in range(3)]
    print(f"  {nm:72s} N {ok.sum():4d} PF {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f}  Mittel {np.nanmean(r):+6.2f} Pkt  Trefferquote {np.mean(r[ok] > 0):.0%}", flush=True); return r
H, L, C = X["H"], X["L"], X["C"]; Hq, Lq = A["H"], A["L"]
ph, pl, qa, qb, rqH, rqL = stufe(X, Hq, Lq)
print("(0) Basis: MNQ fuehrt (Beruehrung), ES nicht -> mit MNQ")
en0, dr0 = erst2(erste((H > ph[:, None]) & (rqH < qa[:, None]), r0, e - 30), erste((L < pl[:, None]) & (rqL > qb[:, None]), r0, e - 30))
r_basis = run(X, en0, dr0, 1.74, "Basis")
run(X, en0, dr0, 3.48, "Basis, doppelte Kosten")
print("(3) long / short getrennt"); run(X, en0, dr0, 1.74, "nur long", dr0 > 0); run(X, en0, dr0, 1.74, "nur short", dr0 < 0)
print("(4) Einstiegszeit"); nyz = (en0 + 1080) % 1440
for a_, b_ in ((570, 600), (600, 660), (660, 780), (780, 930)): run(X, en0, dr0, 1.74, f"Einstieg {a_ // 60:02d}:{a_ % 60:02d}-{b_ // 60:02d}:{b_ % 60:02d}", (nyz >= a_) & (nyz < b_))
print("(1) Rollentausch: ES bricht zuerst, MNQ noch nicht")
rH = np.maximum.accumulate(np.where(j >= r0, H, -np.inf), 1); rL = np.minimum.accumulate(np.where(j >= r0, L, np.inf), 1)
enE, drE = erst2(erste((Hq > qa[:, None]) & (rH < ph[:, None]), r0, e - 30), erste((Lq < qb[:, None]) & (rL > pl[:, None]), r0, e - 30))
run(X, enE, drE, 1.74, "MNQ in ES-Richtung (Aufholen)"); run(X, enE, -drE, 1.74, "MNQ gegen ES-Richtung")
print("(2) Spiegel auf ES gehandelt: ES fuehrt, MNQ nicht -> ES mit ES (Kosten 1,0 Pkt)")
run(Y if len(Y["C"]) == S else None, enE, drE, 1.0, "ES mit ES") if len(Y["C"]) == S else print("  ES-Raster weicht ab -> uebersprungen")
print("(2b) ES in MNQ-Fuehrungsrichtung (ES holt auf?)")
if len(Y["C"]) == S: run(Y, en0, dr0, 1.0, "ES in Richtung des MNQ-Ausbruchs")
print("(7) Variante mit SMA20-Tagestrend (zustimmend)")
c_ = X["D"].c; tr20 = np.sign(c_ - c_.rolling(20).mean()).shift(1).to_numpy()
r20 = run(X, en0, dr0, 1.74, "Basis + SMA20 zustimmend", tr20 == dr0); datum_X = X["datum"]
# (6) Sitzungsplan
exec(open("nacht/r275.py").read().split("for fen in (5, 15, 30):")[0])
TR = TR.reset_index(drop=True); TR["dt"] = TR.dt.astype(str); plan = TR.groupby("dt").usd.sum()
neu = pd.Series(np.nan_to_num(r_basis) * 2.0, index=datum_X.strftime("%Y-%m-%d"))
dd = pd.concat([plan.rename("plan"), neu.rename("neu")], axis=1).fillna(0); dd = dd[dd.index >= "2021-10-01"]
print(f"(6) Tageskorrelation Plan vs. neu: {dd.corr().iloc[0, 1]:.2f} | Plan Summe {dd.plan.sum():+,.0f} $, neu (1 MNQ) {dd.neu.sum():+,.0f} $")
for nm, s in (("Plan", dd.plan), ("neu", dd.neu), ("Plan + neu", dd.plan + dd.neu)):
    sh = s.mean() / s.std() * np.sqrt(252); eq = s.cumsum(); mdd = (eq - eq.cummax()).min()
    print(f"    {nm:12s} Sharpe {sh:.2f}  max. Rueckgang {mdd:+,.0f} $  Jahre: " + " ".join(f"{y}:{s[s.index.str[:4] == str(y)].sum():+,.0f}" for y in range(2021, 2027)))
neu2 = pd.Series(np.nan_to_num(r20) * 2.0, index=datum_X.strftime("%Y-%m-%d")); dd["neu20"] = neu2.reindex(dd.index).fillna(0)
print(f"    Korrelation Plan/neu20 {dd[['plan', 'neu20']].corr().iloc[0, 1]:.2f}")
for nm, s in (("neu20", dd.neu20), ("Plan + neu20", dd.plan + dd.neu20), ("Plan + 2 x neu20", dd.plan + 2 * dd.neu20)):
    sh = s.mean() / s.std() * np.sqrt(252); eq = s.cumsum(); mdd = (eq - eq.cummax()).min()
    print(f"    {nm:16s} Sharpe {sh:.2f}  max. Rueckgang {mdd:+,.0f} $  Summe {s.sum():+,.0f} $")
