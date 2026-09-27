# Runde 236: SITZUNGSPLAN v2 fuer 50K: C und B an News-Tagen aussetzen (Lektion r235) + neue Kandidaten aus r233:
#  RS = RSI2-Connors 10/90 mit EMA200, 60m, London, Stop 2 ATR, raus 16:00 | CH = Camarilla H4/L4-Ausbruch, 60m, RTH, Stop 2 ATR, Ziel 2R (je 1. Signal/Tag).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r235.py").read().split("BAU = {}")[0])
s3 = open("nacht/r233.py").read(); n3 = {}; exec(s3.split("pf = lambda v:")[0], n3)
K = n3["kerzen"](n3["d"], 60); S, A = n3["signale"](K, None); PVv = n3["PV"].reindex(K.dt).to_numpy(); c_, pc = K.c.to_numpy(), np.r_[K.c.to_numpy()[0], K.c.to_numpy()[:-1]]
S["CH"] = np.where((c_ > PVv[:, 2]) & (pc <= PVv[:, 2]), 1, np.where((c_ < PVv[:, 3]) & (pc >= PVv[:, 3]), -1, 0))
iex = np.searchsorted(n3["TS"], K.t_end.to_numpy()); kmi = K.mi.to_numpy(); kdt = K.dt.to_numpy()
def reihe(sig, sitz, zr):
    out = {}
    for j in np.flatnonzero(sig != 0):
        m = kmi[j]
        if sitz == "London" and not (120 <= m < 570): continue
        if sitz == "RTH" and not (570 <= m < 930): continue
        if kdt[j] in out or iex[j] >= len(n3["O"]) - 1: continue
        i = iex[j]; dr = int(sig[j]); e = n3["O"][i] + dr * 0.25; dist = 2 * A[j]
        if not (3 <= dist <= 200): continue
        u = n3["aus"](n3["O"], n3["H"], n3["L"], n3["MI"], i, dr, e - dr * dist, e + dr * zr * dist if zr else 0.0)
        if u == u: out[kdt[j]] = u
    return pd.Series(out).reindex(TAGE).fillna(0).to_numpy()
EXTRA = {"RS": reihe(S["RSI2-Connors 10/90 mit EMA200"], "London", 0), "CH": reihe(S["CH"], "RTH", 2)}
for k_, v in EXTRA.items(): print(f"{k_}: Trades {(v != 0).sum()} PF 21-23 {pf(v[per == 0]):.2f} 24-25 {pf(v[per == 1]):.2f} 2026 {pf(v[per == 2]):.2f} Summe {v.sum():+,.0f}")
lern_st = [i for i in range(0, len(TAGE), 3) if TAGE[i] <= "2024-09-30"]; test_st = [i for i in range(0, len(TAGE), 3) if "2024-10-01" <= TAGE[i] <= "2026-03-31"]
def bewert(p, t, starts, P_):
    X = np.array([geschaeft(p, t, p, t, s, 250, P_) for s in starts]); tt = X[:, 1]; return X[:, 0].mean(), np.median(tt), (tt <= 60).mean()
def plan(ohneNewsCB, extra):
    p = np.zeros(len(TAGE)); t = np.zeros(len(TAGE))
    for s, q in (("P", (2, 0, 0)), ("L", (2, 0, 0))):
        a, b = serie({s: q, "HG": 0}); p += a; t += b
    for s, q in (("C", 1), ("B", 1)):
        a, b = serie({s: q, "HG": 0})
        if ohneNewsCB: a = np.where(nw, 0, a); b = np.where(nw, 0, b)
        p += a; t += b
    for s in ("R", "W", "N3"): p += NEU[s]; t += np.minimum(NEU[s], 0)
    for s in extra: p += EXTRA[s]; t += np.minimum(EXTRA[s], 0)
    return p, t
P_ = PAR["50K"]
for nm, a, ex in (("Sitzungsplan (r232)", False, []), ("v2: C/B ohne News-Tage", True, []), ("v2 + RSI2 London", True, ["RS"]), ("v2 + Camarilla", True, ["CH"]), ("v2 + beide", True, ["RS", "CH"])):
    p, t = plan(a, ex); nl, ml, pl = bewert(p, t, lern_st, P_); nt, mt, pt = bewert(p, t, test_st, P_)
    print(f"{nm:26s} PF {pf(p):.2f} 5J {p.sum():+,.0f} $ Tage>=150 {(p >= 150).mean():.0%} | Lernen: Median {ml:.0f} T, <=60T {pl:.0%}, Netto {nl:,.0f} $ | TEST: Median {mt:.0f} T, <=60T {pt:.0%}, Netto {nt:,.0f} $")
