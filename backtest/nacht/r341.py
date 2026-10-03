# Runde 341: ALTE + NEUE BAUSTEINE ZUSAMMEN, ALLE KOMBINATIONEN (2^10 = 1.024 Portfolios).
# Alt: L2 P2 C1 B1 W1 N3 1 I1 (Sitzungsplan). Neu (je 1 MNQ): F = Fuehrungs-Ausbruch (SMA20), NFP = NFP-Fade 08:45, BR = Brooks-Ruecklauf 15m.
# Konto-Rechnung exakt wie der Plan (konto_ex: Gegenpositionen werden ausgelassen, Tages-Tal = Summe der MAE). Auswahl NUR mit 2021-2025 (Sharpe), 2026 = Test.
# Danach Lucid 50K Flex fuer die besten 12 + Referenzen: Eval mit dieser Aufstellung, Funded mit L1 P1 (Rest gleich).
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])
def zeilen(s, q):
    if s in ("P", "L"): rr = trades(s, SP if s == "P" else SL, q[0], q[1], q[2], s)
    elif s == "C": rr = trades("C", SC, q, 0, 0, "C")
    elif s == "B": rr = gen_B(q)
    elif s == "I": rr = gen_I(q)
    else: rr = [(a, b, c_, d_, e_, f * q, g_ * q) for (a, b, c_, d_, e_, f, g_) in EXA[s]]
    if s in ("B", "C"): rr = [x for x in rr if x[1] not in NW]
    return [(s,) + tuple(x[1:]) for x in rr]
ALT = {"L": (2, 0, 0), "P": (2, 0, 0), "C": 1, "B": 1, "W": 1, "N3": 1, "I": 1}
ROWS = {s: zeilen(s, q) for s, q in ALT.items()}; ROWS_F = {"L": zeilen("L", (1, 0, 0)), "P": zeilen("P", (1, 0, 0))}
TAGE_ = list(TAGE)
# ---- neue Bausteine als Trade-Zeilen (ein/aus = NY-Minute der Schlusszeit)
from rahmen304 import matrizen, ausrichten, erste
import kalender
X = matrizen("MNQ"); Y = matrizen("ES"); A, _ = ausrichten(X, Y); S, M = X["C"].shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
O, H, L, C = X["O"], X["H"], X["L"], X["C"]; D_ = X["D"]; tag = X["datum"].strftime("%Y-%m-%d").to_numpy()
ph, pl = D_.h.shift(1).to_numpy(), D_.l.shift(1).to_numpy(); Hq, Lq = A["H"], A["L"]
qa = pd.Series(np.nanmax(Hq[:, r0:e], 1)).shift(1).to_numpy(); qb = pd.Series(np.nanmin(Lq[:, r0:e], 1)).shift(1).to_numpy()
rqH = np.fmax.accumulate(np.where(j >= r0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= r0, Lq, np.inf), 1)
u = erste((H > ph[:, None]) & (rqH < qa[:, None]), r0, e - 30); d = erste((L < pl[:, None]) & (rqL > qb[:, None]), r0, e - 30)
enF = np.where((u >= 0) & ((d < 0) | (u <= d)), u, d); drF = np.where(enF < 0, 0, np.where((u >= 0) & (enF == u), 1, -1))
tr20 = np.sign(D_.c - D_.c.rolling(20).mean()).shift(1).to_numpy(); m = tr20 == drF; enF = np.where(m, enF, -1); drF = np.where(m, drF, 0)
t830 = (8 * 60 + 30 - 1080) % 1440; nfp = np.isin(tag, sorted(kalender.NFP)); mv = C[:, t830 + 14] - O[:, t830]
enN = np.where(nfp & (mv != 0), t830 + 14, -1); drN = np.where(nfp, -np.sign(mv), 0).astype(int)
exec(open("nacht/r314b.py").read().split("def lauf_")[0].split("rng = np.random.default_rng(14)")[1])
enB, drB = signal(15, 90)
def neu_zeilen(nm, en, dr, hold):
    out = []
    for s_ in range(S):
        if en[s_] < 0 or dr[s_] == 0: continue
        i0 = en[s_]; last = e - 1 if hold == 0 else min(i0 + hold, e - 1); p0 = C[s_, i0]
        w = min(0.0, ((L[s_, i0 + 1:last + 1] - p0) if dr[s_] > 0 else (p0 - H[s_, i0 + 1:last + 1])).min())
        usd = (dr[s_] * (C[s_, last] - p0) - 1.74) * 2; mae = (-w + 1.74) * 2
        out.append((nm, tag[s_], (i0 + 1080) % 1440 + 1, (last + 1080) % 1440 + 1, int(dr[s_]), usd, mae))
    return out
ROWS["F"] = neu_zeilen("F", enF, drF, 0); ROWS["NFP"] = neu_zeilen("NFP", enN, drN, 0); ROWS["BR"] = neu_zeilen("BR", enB, drB, 60)
for k in ("F", "NFP", "BR"): print(k, len(ROWS[k]), "Trades", round(sum(r[5] for r in ROWS[k])), "$", flush=True)
TA = np.array(TAGE_); per = np.where(TA < "2024-01-01", 0, np.where(TA < "2026-01-01", 1, 2))
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
namen = list(ROWS); res = []
for n in range(1, len(namen) + 1):
    for comb in itertools.combinations(namen, n):
        pp, tt, _ = konto_ex(sum((ROWS[c] for c in comb), []))
        lp = pp[per < 2]; tp_ = pp[per == 2]; eq = np.cumsum(pp)
        res.append(dict(Bausteine=" ".join(comb), n=n, Sharpe_21_25=round(lp.mean() / (lp.std() + 1e-9) * np.sqrt(252), 2), Sharpe_2026=round(tp_.mean() / (tp_.std() + 1e-9) * np.sqrt(252), 2),
                        PF_L=round(pf(pp[per == 0]), 2), PF_P=round(pf(pp[per == 1]), 2), PF_T=round(pf(pp[per == 2]), 2), Summe=round(pp.sum()), Summe_2026=round(tp_.sum()),
                        maxDD=round((eq - np.maximum.accumulate(eq)).min()), schlechtester_Tag=round(tt.min())))
R = pd.DataFrame(res); R.to_csv("nacht/r341_kombis.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 80)
ref = R[R.Bausteine == "L P C B W N3 I"].iloc[0]; print("\nReferenz Plan heute:", ref.to_dict())
print("\nTop 20 nach Sharpe 2021-25 (Auswahl ohne 2026):"); top = R.sort_values("Sharpe_21_25", ascending=False); print(top.head(20).to_string(index=False))
print(f"\nAuswahl-Test: Top-20 nach Sharpe 21-25 -> Sharpe 2026 Median {top.head(20).Sharpe_2026.median():.2f} (Plan heute {ref.Sharpe_2026})")
print("\nWirkung jedes Bausteins (Mittel der Sharpe-Differenz mit vs. ohne, ueber alle Kombinationen):")
for b_ in namen:
    mit = R[R.Bausteine.str.split().apply(lambda z: b_ in z)].copy(); mit["ohne"] = mit.Bausteine.apply(lambda z: " ".join(x for x in z.split() if x != b_))
    mm = mit.merge(R[["Bausteine", "Sharpe_21_25", "Sharpe_2026", "maxDD"]].rename(columns={"Bausteine": "ohne", "Sharpe_21_25": "S0", "Sharpe_2026": "T0", "maxDD": "DD0"}), on="ohne")
    print(f"  {b_:4s} Sharpe 21-25 {(mm.Sharpe_21_25 - mm.S0).mean():+.2f} | Sharpe 2026 {(mm.Sharpe_2026 - mm.T0).mean():+.2f} | maxDD {(mm.maxDD - mm.DD0).mean():+,.0f} $ | verbessert 21-25 in {(mm.Sharpe_21_25 > mm.S0).mean():.0%}")
# ---- Lucid
exec(open("nacht/r285.py").read().split("R = [pfad")[0].replace('exec(open("nacht/r240.py").read().split("P_ = PAR[")[0])', ""))
def lucid(comb):
    pe, te, _ = konto_ex(sum((ROWS[c] for c in comb), []))
    pf_, tf_, _ = konto_ex(sum(((ROWS_F[c] if c in ROWS_F else ROWS[c]) for c in comb), []))
    out = []
    for s in range(N - 20):
        if TAGE_[s] > "2025-12-31": break
        n_ = s; geb = 0.0; vers = 0
        while True:
            vers += 1; geb += 150; bal = peak = 0.0; tage = 0; mx = 0.0; ok = False
            while n_ < N:
                if bal + te[n_] <= peak - 2000: n_ += 1; break
                bal += pe[n_]; peak = max(peak, bal); n_ += 1
                if pe[n_ - 1] != 0: tage += 1; mx = max(mx, pe[n_ - 1])
                if bal >= 3000 and tage >= 2 and mx <= 0.5 * bal: ok = True; break
            if ok or n_ >= N: break
        if not ok: continue
        bal = peak = 0.0; gt = 0; zyk = 0.0; aus = []
        while n_ < N and len(aus) < 5:
            if bal + tf_[n_] <= min(peak - 2000, 100.0): n_ += 1; break
            bal += pf_[n_]; zyk += pf_[n_]; peak = max(peak, bal); gt += pf_[n_] >= 150; n_ += 1
            if gt >= 5 and zyk > 0 and 0.5 * bal >= 500: b_ = min(0.5 * bal, 2000.0); aus.append((n_ - 1, 0.9 * b_)); bal -= b_; gt = 0; zyk = 0.0
        out.append((len(aus) > 0, sum(b for _, b in aus) - geb, len(aus), vers))
    o = np.array(out, float); return dict(erste_Ausz=f"{o[:, 0].mean():.0%}", Auszahlungen=round(o[:, 2].mean(), 2), Evals=round(o[:, 3].mean(), 2), Netto_Med=round(np.median(o[:, 1])), Netto_Mittel=round(o[:, 1].mean()), Netto_25=round(np.percentile(o[:, 1], 25)))
kand = ["L P C B W N3 I", "L P C B W N3 I NFP BR", "L P C B W N3 I F NFP BR", "L P C B W N3 I BR", "L P C B W N3 I NFP"] + list(top.head(12).Bausteine)
seen = []; rows = []
for kb in kand:
    if kb in seen: continue
    seen.append(kb); z = dict(Bausteine=kb, **R[R.Bausteine == kb].iloc[0][["Sharpe_21_25", "Sharpe_2026", "Summe", "maxDD"]].to_dict(), **lucid(kb.split())); rows.append(z); print(z, flush=True)
L_ = pd.DataFrame(rows); L_.to_csv("nacht/r341_lucid.csv", index=False); print(L_.to_string(index=False))
