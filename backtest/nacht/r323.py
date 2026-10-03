# Runde 323: Kandidaten der Nacht auf dem Lucid-50K-Flex-Konto (Regeln wie r285), zusammen mit dem Sitzungsplan.
# F = Fuehrungs-Ausbruch (SMA20), N = NFP-Fade 08:30-08:45 bis 16:00, B = Brooks Ausbruch-Ruecklauf 15m/90 Min, 60 Min halten. Je 1 MNQ.
# Tagestal: "vorsichtig" = Plan-Tal + Summe der schlechtesten Zwischenstaende der neuen Trades (alles gleichzeitig); "optimistisch" = Plan-Tal + min(0, Tagesergebnis neu).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
exec(open("nacht/r285.py").read().split("R = [pfad")[0]); P0, T0, TAGE0 = p.copy(), t.copy(), list(TAGE)
from rahmen304 import matrizen, ausrichten, erste
import kalender
X = matrizen("MNQ"); Y = matrizen("ES"); A, _ = ausrichten(X, Y); S, M = X["C"].shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D_ = X["D"]; tag = X["datum"].strftime("%Y-%m-%d")
@numba.njit
def pfad_(L_, H_, C_, en, dr, hold, ende, kost):
    out = np.zeros(len(en)); worst = np.zeros(len(en))
    for s in range(len(en)):
        if en[s] < 0 or dr[s] == 0: continue
        p0 = C_[s, en[s]]; last = ende - 1 if hold == 0 else min(en[s] + hold, ende - 1); w = 0.0
        for k in range(en[s] + 1, last + 1):
            x = (L_[s, k] - p0) if dr[s] > 0 else (p0 - H_[s, k])
            if x < w: w = x
        out[s] = dr[s] * (C_[s, last] - p0) - kost; worst[s] = w - kost
    return out * 2.0, worst * 2.0
# F
ph, pl = D_.h.shift(1).to_numpy(), D_.l.shift(1).to_numpy(); Hq, Lq = A["H"], A["L"]
qa = pd.Series(np.nanmax(Hq[:, r0:e], 1)).shift(1).to_numpy(); qb = pd.Series(np.nanmin(Lq[:, r0:e], 1)).shift(1).to_numpy()
rqH = np.fmax.accumulate(np.where(j >= r0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= r0, Lq, np.inf), 1)
u = erste((H > ph[:, None]) & (rqH < qa[:, None]), r0, e - 30); d = erste((L < pl[:, None]) & (rqL > qb[:, None]), r0, e - 30)
enF = np.where((u >= 0) & ((d < 0) | (u <= d)), u, d); drF = np.where(enF < 0, 0, np.where((u >= 0) & (enF == u), 1, -1))
tr20 = np.sign(D_.c - D_.c.rolling(20).mean()).shift(1).to_numpy(); m = tr20 == drF; enF = np.where(m, enF, -1); drF = np.where(m, drF, 0)
# N
t830 = (8 * 60 + 30 - 1080) % 1440; nfp = np.isin(tag, sorted(kalender.NFP)); mv = C[:, t830 + 14] - O[:, t830]
enN = np.where(nfp & (mv != 0), t830 + 14, -1); drN = np.where(nfp, -np.sign(mv), 0).astype(int)
# B
exec(open("nacht/r314b.py").read().split("def lauf_")[0].split("rng = np.random.default_rng(14)")[1])
enB, drB = signal(15, 90)
NEU = {}
for nm, (en, dr, hold) in {"F": (enF, drF, 0), "N": (enN, drN, 0), "B": (enB, drB, 60)}.items():
    r_, w_ = pfad_(L, H, C, np.asarray(en, np.int64), np.asarray(dr, np.int64), hold, e, 1.74)
    NEU[nm] = (pd.Series(r_, index=tag), pd.Series(w_, index=tag)); print(nm, f"{(np.asarray(dr) != 0).sum()} Trades, Summe {r_.sum():+,.0f} $")
def lauf(namen, modus):
    global p, t
    np_ = sum(NEU[n][0].reindex(TAGE0).fillna(0).to_numpy() for n in namen) if namen else np.zeros(len(TAGE0))
    nw_ = sum(NEU[n][1].reindex(TAGE0).fillna(0).to_numpy() for n in namen) if namen else np.zeros(len(TAGE0))
    p = P0 + np_; t = T0 + (np.minimum(nw_, 0) if modus == "vorsichtig" else np.minimum(np_, 0))
    R = [pfad(s) for s in range(N - 20)]; R = [r for r in R if r is not None and TAGE0[r["start"]] <= "2025-12-31"]
    erste_ = [(D[r["aus"][0][0]] - D[r["start"]]).days / 7 for r in R if r["aus"]]
    netto = [sum(b for _, b in r["aus"]) - r["geb"] for r in R]
    return dict(Kombination="Plan" + ("".join(" + " + n for n in namen)), Modell=modus, erste_Auszahlung=f"{len(erste_) / len(R):.0%}", Wochen_bis_Geld=round(np.median(erste_), 1),
                Eval_Versuche=round(np.mean([r["versuche"] for r in R]), 2), Auszahlungen=round(np.mean([len(r["aus"]) for r in R]), 2),
                Netto_Median=round(np.median(netto)), Netto_Mittel=round(np.mean(netto)), Netto_schlechteste_25=round(np.percentile(netto, 25)))
rows = [lauf([], "vorsichtig")]
for k in (["F"], ["N"], ["B"], ["N", "B"], ["F", "N", "B"]):
    for mo in ("vorsichtig", "optimistisch"): rows.append(lauf(k, mo))
pd.set_option("display.width", 220); print(pd.DataFrame(rows).to_string(index=False))
