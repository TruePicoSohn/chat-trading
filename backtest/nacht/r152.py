# Runde 152: Paket A + B + Monatswechsel (M) Monat fuer Monat 09/2021-09/2026 (je 1 MNQ) und Lucid-50K-Auszahlungen.
# A: Box 09:15-09:30, 3m, Staerke>=3, Trail 20/10, flat 12:00, Max-Stop 150 - 2021-25 auf 1m-Kerzen (4 Pseudo-Ticks, TradingView-Kursweg,
#    Stop-Fuellung korrigiert, r140), 2026 auf ECHTEN Ticks. B: r148-Regeln auf 1m. M: letzter + erste 2 Handelstage, Long 09:35-15:59, Stop 0,5 ATR.
# Kontraktmix NUR auf 2021-2023 gewaehlt (max. Ø Auszahlung/Monat), dann 2024-25 und 2026 geprueft.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, itertools, bib, r140, r129
from r147 import simb
import r150, r151
from r150 import S_, sim
# --- A auf Kerzen (Staerke-Filter)
src = open("nacht/r140_sim.py").read().replace("cache=True", "cache=False").replace("if d * trend_v[k] < tmin", "if abs(trend_v[k]) < tmin")
g = {}; exec(compile(src, "r140s", "exec"), g); tsb = g["tag_sim_bar"]
TG = [t for t in r140.tage("MNQ") if t[0] >= "2021-09-24"]; A = []
for tag, mm, o, h, l, c, trm, trv in TG:
    if tag >= "2026-01-01": continue
    tm, px = r140.pfad(mm, o, h, l, c, "tv")
    for r in tsb(tm, px, trm, trv, 555 * 60000, 570 * 60000, 690 * 60000, 719 * 60000, 3 * 60000, 1, 3, 0.0, 20.0, 10.0, 150.0): A.append((tag, (r[4] - r[3]) * r[2] * 2.0 - 2.48))
src = open("nacht/r130.py").read(); a_ = src.index("@numba.njit"); b_ = src.index("TAGE = None")
g = {"np": np, "numba": numba, "TICK": 0.25}; exec(src[a_:b_].replace("cache=True", "cache=False").replace("if d * trend_v[k] < tmin", "if abs(trend_v[k]) < tmin"), g)
for tag, tm, px, trm, trv in r129.lade():
    for r in g["tag_sim"](tm, px, trm, trv, 555 * 60000, 570 * 60000, 690 * 60000, 720 * 60000, 3 * 60000, 1, 3, 0.0, 20.0, 10.0, 150.0): A.append((tag, (r[4] - r[3]) * r[2] * 2.0 - 2.48))
A = pd.DataFrame(A, columns=["tag", "usd"])
# --- B
d, S, ctx = bib.signale("MNQ"); R_, B_, r60, tt = bib.filter_minute("MNQ", d, S, ctx)
j, dr, st = (np.asarray(x) for x in S["ORB NYSE 09:30 15m"]); ok = (np.abs(tt[j]) >= 3) & (st >= 4) & (st <= 150)
t, o, h, l, c = (d[x].to_numpy() for x in "tohlc"); nm = d.nymin.to_numpy().astype(np.int64)
r = simb(t, o, h, l, c, nm, j[ok], dr[ok].astype(np.int64), st[ok], 3.0, 0.0, 0.0, 0.25, 2.0, 2.48); k = ~np.isnan(r[:, 0])
B = pd.DataFrame({"tag": pd.to_datetime(r[k, 1], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d"), "usd": r[k, 0]})
# --- M
dd, R, arr, jidx = r151.basis("MNQ"); J = np.asarray(jidx(S_(934)), float); mask = ((R.rev < 1) | (R.pos < 2)).to_numpy() & np.isfinite(J)
x = R[mask]; jj = J[mask].astype(np.int64); n = len(jj)
r = sim(*arr, jj, np.ones(n, np.int64), (0.5 * x.atr).to_numpy(float), np.zeros(n), np.full(n, S_(1559), np.int64), 0.25, 2.0, 2.48); k = ~np.isnan(r[:, 0])
M = pd.DataFrame({"tag": pd.to_datetime(r[k, 1], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d"), "usd": r[k, 0]})
tage = pd.bdate_range("2021-09-27", "2026-09-24").strftime("%Y-%m-%d")
D = pd.DataFrame({n_: X.groupby("tag").usd.sum().reindex(tage, fill_value=0.0) for n_, X in (("A", A), ("B", B), ("M", M))})
D.to_pickle("nacht/r152_tage.pkl")
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum()
for n_, X in (("A", A), ("B", B), ("M", M)): print(f"{n_}: {len(X)} Trades, PF {pf(X.usd):.2f}, Summe je Kontrakt {X.usd.sum():+,.0f} $")
Mo = D.groupby(D.index.str[:7]).sum(); Mo["A+B+M"] = Mo.sum(axis=1)
print("\n== Monate je 1 Kontrakt (A, B, M, Summe):"); print(Mo.round(0).to_string())
print(f"\nMonate im Plus: A {(Mo.A > 0).mean():.0%} B {(Mo.B > 0).mean():.0%} M {(Mo.M > 0).mean():.0%} Paket {(Mo['A+B+M'] > 0).mean():.0%}")
print("Korrelation der Tages-Ergebnisse:\n", D[(D != 0).any(axis=1)].corr().round(2).to_string())
# --- Lucid
def lucid(x, tg):
    ph = "eval"; bal = hoch = best = 0.0; gt = 0; ev = 1; aus = []
    for tag, v in zip(tg, x):
        if v == 0: continue
        bal += v; best = max(best, v); hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0): ph = "eval"; bal = hoch = best = 0.0; gt = 0; ev += 1; continue
        if ph == "eval":
            if bal >= 3000 and best <= 0.5 * bal: ph = "funded"; bal = hoch = 0.0; gt = 0
        else:
            gt += v >= 150
            if gt >= 5 and bal >= 1000: b_ = min(0.5 * bal, 2000); aus.append((tag, 0.9 * b_)); bal -= b_; hoch = max(bal, 0); gt = 0
    return aus, ev
def periode(von, bis, KA, KB, KM):
    sel = (D.index >= von) & (D.index < bis); x = (D.A * KA + D.B * KB + D.M * KM)[sel]; aus, ev = lucid(x.to_numpy(), x.index)
    mon = len(set(x.index.str[:7])); s = sum(a for _, a in aus)
    return len(aus), s, ev, (s - 140 * ev) / mon, mon
print("\n== Kontraktmix gewaehlt NUR auf 2021-2023 (ein Lucid-Konto, bei Platzen neue Eval):")
res = []
for KA, KB, KM in itertools.product((0, 2, 4, 6, 8), (0, 1, 2, 3, 4), (0, 1, 2, 3, 4)):
    if KA + KB + KM == 0: continue
    n1, s1, e1, pm1, _ = periode("2021", "2024", KA, KB, KM); res.append((KA, KB, KM, n1, s1, e1, pm1))
T = pd.DataFrame(res, columns=["A", "B", "M", "ausz", "summe", "evals", "netto_je_monat"]).sort_values("netto_je_monat", ascending=False)
print(T.head(10).round(0).to_string(index=False))
print("\n== Die 5 besten Mixe aus 2021-23 in den spaeteren Zeitraeumen:")
for _, w in T.head(5).iterrows():
    z = " | ".join(f"{a}-{b}: {n} Ausz. {s:,.0f} $, Evals {e}, netto/Monat {pm:+,.0f} $" for a, b, (n, s, e, pm, mo) in
                   (("2024", "2025", periode("2024", "2025-99", int(w.A), int(w.B), int(w.M))), ("2026", "", periode("2026", "2027", int(w.A), int(w.B), int(w.M)))))
    print(f"A{int(w.A)} B{int(w.B)} M{int(w.M)}: {z}")
