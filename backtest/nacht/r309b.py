# Runde 309b: Lucid 50K Flex mit Plan + neuem Baustein "MNQ-Fuehrungs-Ausbruch" (Vortages-Hoch/-Tief, ES noch nicht, SMA20 zustimmend, flat 16:00).
# Tagesverlauf des neuen Bausteins: Endergebnis + schlechtester Zwischenstand (MAE) je Trade; Kombination konservativ: Tal = Plan-Tal + MAE neu (als ob gleichzeitig).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
src = open("nacht/r285.py").read(); exec(src.split("R = [pfad")[0])
P0, T0, TAGE0 = p.copy(), t.copy(), list(TAGE)
from rahmen304 import matrizen, ausrichten, erste, sim
X = matrizen("MNQ"); Y = matrizen("ES"); A, _ = ausrichten(X, Y); S, M = X["C"].shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
H, L, C = X["H"], X["L"], X["C"]; Hq, Lq = A["H"], A["L"]; D_ = X["D"]
ph, pl = D_.h.shift(1).to_numpy(), D_.l.shift(1).to_numpy()
qa = pd.Series(np.nanmax(Hq[:, r0:e], 1)).shift(1).to_numpy(); qb = pd.Series(np.nanmin(Lq[:, r0:e], 1)).shift(1).to_numpy()
rqH = np.fmax.accumulate(np.where(j >= r0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= r0, Lq, np.inf), 1)
u = erste((H > ph[:, None]) & (rqH < qa[:, None]), r0, e - 30); d = erste((L < pl[:, None]) & (rqL > qb[:, None]), r0, e - 30)
en = np.where((u >= 0) & ((d < 0) | (u <= d)), u, d); dr = np.where(en < 0, 0, np.where((u >= 0) & (en == u), 1, -1))
c_ = D_.c; tr20 = np.sign(c_ - c_.rolling(20).mean()).shift(1).to_numpy(); m = tr20 == dr; en = np.where(m, en, -1); dr = np.where(m, dr, 0)
@numba.njit
def mae(L_, H_, C_, en, dr, ende, kost):
    out = np.zeros(len(en)); worst = np.zeros(len(en))
    for s in range(len(en)):
        if en[s] < 0 or dr[s] == 0: continue
        p0 = C_[s, en[s]]; w = 0.0
        for k in range(en[s] + 1, ende):
            x = (L_[s, k] - p0) if dr[s] > 0 else (p0 - H_[s, k])
            if x < w: w = x
        out[s] = dr[s] * (C_[s, ende - 1] - p0) - kost; worst[s] = w - kost
    return out, worst
res, wst = mae(L, H, C, en.astype(np.int64), dr.astype(np.int64), e, 1.74)
tag = X["datum"].strftime("%Y-%m-%d")
neu_p = pd.Series(res * 2.0, index=tag); neu_t = pd.Series(wst * 2.0, index=tag)
print(f"Neuer Baustein: {(dr != 0).sum()} Trades, Summe {neu_p.sum():+,.0f} $ (1 MNQ), schlechtester Zwischenstand Median {neu_t[neu_t < 0].median():,.0f} $")
def lauf(k):
    global p, t
    np_ = neu_p.reindex(TAGE0).fillna(0).to_numpy() * k; nt_ = neu_t.reindex(TAGE0).fillna(0).to_numpy() * k
    p = P0 + np_; t = T0 + np.minimum(nt_, 0)
    R = [pfad(s) for s in range(N - 20)]; R = [r for r in R if r is not None and TAGE0[r["start"]] <= "2025-12-31"]
    erste = [(D[r["aus"][0][0]] - D[r["start"]]).days / 7 for r in R if r["aus"]]
    n_aus = [len(r["aus"]) for r in R]; summe = [sum(b for _, b in r["aus"]) - r["geb"] for r in R]
    platzt = np.mean([r["platzt"] is not None and len(r["aus"]) < 5 for r in R]); vers = np.mean([r["versuche"] for r in R])
    print(f"  {'Plan' if k == 0 else f'Plan + {k} MNQ neu':18s} | erste Auszahlung erreicht {len(erste) / len(R):.0%} | Wochen bis erstes Geld Median {np.median(erste):5.1f} (75 % {np.percentile(erste, 75):5.1f})"
          f" | Eval-Versuche {vers:.2f} | Auszahlungen je Pfad {np.mean(n_aus):.2f} | netto je Pfad Median {np.median(summe):7,.0f} $ | Funded geplatzt vor 5 Auszahlungen {platzt:.0%}")
for k in (0, 1, 2): lauf(k)
