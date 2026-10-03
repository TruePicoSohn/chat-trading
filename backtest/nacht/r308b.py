# Runde 308b: Pruefung der ICT-Kandidaten aus r308 (MNQ): A "SMT MNQ/ES am Vortages-Extrem (gegen)" = MNQ bricht Vortages-Hoch/-Tief, ES noch NICHT -> MIT MNQ handeln.
# Fragen: (1) allein? (2) bringt die SMT-Bedingung etwas gegenueber dem einfachen Vortages-Ausbruch (gleiche Ausloesung)? (3) Nachbarn (Beruehrung/Schluss, ES-Abstand),
# (4) andere Level, (5) je Jahr, Muenz-Verteilung, (6) Korrelation mit dem Sitzungsplan, (7) Judas London 0,2 und 08:30-Magnet mit Trend: Nachbarn.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
from rahmen304 import *
exec(open("nacht/r308.py").read().split("def setups(X):")[0].split("from rahmen304 import *")[1])
X = matrizen("MNQ"); O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D = X["D"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
Xq = matrizen("ES", "ny"); A, _ = ausrichten(X, Xq); Hq, Lq, Cq = A["H"], A["L"], A["C"]
ph, pl = D.h.shift(1).to_numpy(), D.l.shift(1).to_numpy(); a = D.atr.to_numpy(); aU = X["atrU"]
qa = pd.Series(np.nanmax(Hq[:, r0:e], 1)).shift(1).to_numpy(); qb = pd.Series(np.nanmin(Lq[:, r0:e], 1)).shift(1).to_numpy()
qatr = pd.Series(np.nanmax(Hq[:, r0:e], 1) - np.nanmin(Lq[:, r0:e], 1)).rolling(14).mean().shift(1).to_numpy()
rqH = np.fmax.accumulate(np.where(j >= r0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= r0, Lq, np.inf), 1)
c = D.c; tr20 = np.sign(c - c.rolling(20).mean()).shift(1).to_numpy(); tr50 = np.sign(c - c.rolling(50).mean()).shift(1).to_numpy()
rng = np.random.default_rng(8)
def erst2(u, d_):
    ent = np.where((u >= 0) & ((d_ < 0) | (u <= d_)), u, d_); return ent, np.where(ent < 0, 0, np.where((u >= 0) & (ent == u), 1, -1))
def zeig(nm, en, dr, filt=None, mz=False):
    en = np.asarray(en, np.int64); dr = np.asarray(dr, np.int64)
    if filt is not None: m = filt == dr; en = np.where(m, en, -1); dr = np.where(m, dr, 0)
    out = []
    for xn, (h, sk, zk) in (("Sitzungsende", (0, 0, 0)), ("Stop 0,5 ATR", (0, 0.5, 0))):
        r = sim(X["PH"], X["PL"], X["P"], en, dr, e, h, sk * np.nan_to_num(aU), zk * np.nan_to_num(aU), 1.74); ok = ~np.isnan(r)
        q = [pf(r[ok & (X["per"] == k)]) for k in range(3)]; out.append(f"{xn}: {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} ${np.nansum(r) * 2:+8,.0f}")
        if mz and xn == "Sitzungsende":
            g = pf(r[ok]); z = []
            for _ in range(300):
                d2 = np.where(dr != 0, rng.choice(np.array([-1, 1]), S), 0); r2 = sim(X["PH"], X["PL"], X["P"], en, d2, e, 0, np.zeros(S), np.zeros(S), 1.74); z.append(pf(r2[~np.isnan(r2)]))
            out.append(f"p(Muenze>=) {np.mean(np.array(z) >= g):.3f}"); out.append(" ".join(f"{y}:{pf(r[ok & (X['jahr'] == y)]):.2f}" for y in range(2021, 2027)))
    print(f"{nm:70s} N {((en >= 0) & (dr != 0)).sum():4d} | " + " | ".join(out), flush=True)
    return en, dr
print("=== A: SMT am Vortages-Extrem, MIT MNQ (gegen ES) ===")
for tol_n, tol in (("ES noch nicht gebrochen", 0.0), ("ES >= 0,05 ATR vom Level entfernt", 0.05), ("ES >= 0,15 ATR entfernt", 0.15)):
    for art in ("Beruehrung", "Schluss"):
        brH = (H > ph[:, None]) if art == "Beruehrung" else (C > ph[:, None]); brL = (L < pl[:, None]) if art == "Beruehrung" else (C < pl[:, None])
        s_ = erste(brH & (rqH < (qa - tol * qatr)[:, None]), r0, e - 30); l_ = erste(brL & (rqL > (qb + tol * qatr)[:, None]), r0, e - 30)
        en, dr = erst2(s_, l_)          # Bruch oben (ES nicht) -> +1 = long MIT MNQ; Bruch unten -> short
        for fn, f in (("ohne Filter", None), ("SMA20", tr20), ("SMA50", tr50)): zeig(f"{tol_n}, {art}, {fn}", en, dr, f, mz=(tol == 0 and art == "Beruehrung"))
print("\n=== Vergleich: gleicher Vortages-Ausbruch OHNE ES-Bedingung ===")
for art in ("Beruehrung", "Schluss"):
    brH = (H > ph[:, None]) if art == "Beruehrung" else (C > ph[:, None]); brL = (L < pl[:, None]) if art == "Beruehrung" else (C < pl[:, None])
    en, dr = erst2(erste(brH, r0, e - 30), erste(brL, r0, e - 30))
    for fn, f in (("ohne Filter", None), ("SMA20", tr20), ("SMA50", tr50)): zeig(f"Vortages-Ausbruch {art}, {fn}", en, dr, f)
    # nur Faelle, in denen ES zum selben Zeitpunkt SCHON gebrochen hat (Gegenprobe)
    s_ = erste(brH & (rqH >= qa[:, None]), r0, e - 30); l_ = erste(brL & (rqL <= qb[:, None]), r0, e - 30); en, dr = erst2(s_, l_)
    for fn, f in (("ohne Filter", None), ("SMA20", tr20)): zeig(f"Vortages-Ausbruch {art}, ES hat SCHON gebrochen, {fn}", en, dr, f)
print("\n=== Andere Level (MNQ fuehrt, ES nicht) ===")
for nm, lo_, hi_ in (("Uebernacht-Extrem", 0, r0), ("erste Stunde", r0, r0 + 60), ("erste 30 Min", r0, r0 + 30)):
    lh, ll = H[:, lo_:hi_].max(1), L[:, lo_:hi_].min(1); qh, ql = np.nanmax(Hq[:, lo_:hi_], 1), np.nanmin(Lq[:, lo_:hi_], 1); s0 = max(hi_, r0)
    rH = np.fmax.accumulate(np.where(j >= s0, Hq, -np.inf), 1); rL = np.fmin.accumulate(np.where(j >= s0, Lq, np.inf), 1)
    en, dr = erst2(erste((H > lh[:, None]) & (rH < qh[:, None]), s0, e - 30), erste((L < ll[:, None]) & (rL > ql[:, None]), s0, e - 30))
    for fn, f in (("ohne Filter", None), ("SMA20", tr20)): zeig(f"{nm}: MNQ bricht, ES nicht -> mit MNQ, {fn}", en, dr, f)
print("\n=== B: Judas Swing London (Nachbarn) und C: 08:30-Magnet ===")
mo = O[:, tny(0)]
for x in (0.1, 0.15, 0.2, 0.25, 0.3):
    for hi_h in (4, 5, 6):
        lo, hi = tny(0), tny(hi_h)
        up = erste(H > (mo + x * a)[:, None], lo, hi); dn = erste(L < (mo - x * a)[:, None], lo, hi)
        s_ = erste((C < mo[:, None]) & (j > np.where(up < 0, M, up)[:, None]), lo, hi + 60); l_ = erste((C > mo[:, None]) & (j > np.where(dn < 0, M, dn)[:, None]), lo, hi + 60)
        s_ = np.where((up >= 0) & ((dn < 0) | (up < dn)), s_, -1); l_ = np.where((dn >= 0) & ((up < 0) | (dn < up)), l_, -1)
        en, dr = erst2(l_, s_); zeig(f"Judas London {x} ATR bis {hi_h}:00, SMA50", en, dr, tr50)
for x in (0.1, 0.2, 0.3, 0.4):
    dd = (C[:, r0 - 1] - O[:, tny(8, 30)]) / a; m = abs(dd) > x
    zeig(f"08:30-Magnet > {x} ATR, 5-Tage-Rendite", np.where(m, r0, -1), np.where(m, -np.sign(dd), 0).astype(int), np.sign(c - c.shift(5)).shift(1).to_numpy())
