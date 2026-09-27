# Runde 198: "Tagesziel-Bot": handelt jeden Tag so lange, bis +150 $ erreicht sind (dann Schluss), oder bis Tagesverlust-Grenze / max. Trades / 16:00.
# Einstiege: Ausbruch-Signale der 09:15-Box (5m-Schluss ausserhalb, beide Richtungen, nach jedem Ausstieg das naechste Signal).
# Ziel je Trade = genau der Rest bis +150 $ (inkl. Kosten), Stop fest S Pkt. MNQ 1m-Kerzen 10/2021-09/2026, Stop zuerst in der Minute (vorsichtig).
# Bewertung: Anteil Tage >= +150, Tages-PF, Ø Tag, schlimmster Tag, max. Rueckgang; dazu Lucid Flex 50K FUNDED (Start mit 3.000 $ Puffer, DD gesperrt bei +100):
# 5 Gewinntage >= 150 $ -> Auszahlung 50 % (max. 2.000, 90 %), max. 5 Auszahlungen; Start an jedem Monatsanfang, 12 Monate.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
src = open("nacht/r194.py").read().split("pf = lambda")[0]; g = {}; exec(src, g); D = g["daten"]("MNQ")
D = D[(D.mi >= 555) & (D.mi < 961)].reset_index(drop=True)
tage = D.dt.unique(); idx = {t: np.flatnonzero(D.dt.to_numpy() == t) for t in tage}
O, H, L, C, MI = (D[k].to_numpy() for k in ("o", "h", "l", "c", "mi"))
@numba.njit(cache=True)
def tag_sim(o, h, l, c, mi, k, S, N, Lgrenze, ziel_usd):
    n = len(o); box_h = -1e18; box_l = 1e18
    for i in range(n):
        if mi[i] >= 555 and mi[i] < 570: box_h = max(box_h, h[i]); box_l = min(box_l, l[i])
    if box_h < 0: return 0.0, 0, 0.0
    pnl = 0.0; tr = 0; tief = 0.0; i = 0
    while i < n - 1:
        if mi[i] >= 574 and mi[i] < 955 and (mi[i] - 574) % 5 == 0:
            d = 1 if c[i] > box_h else (-1 if c[i] < box_l else 0)
            if d != 0:
                rest = ziel_usd - pnl + 3.48 * k                               # noetiger Brutto-Gewinn
                tp_abst = max(rest / (2.0 * k), 1.0)
                e = o[i + 1] + d * 0.25; sl = e - d * S; tp = e + d * tp_abst; x = 0.0; m = i + 1; done = False
                while m < n:
                    if mi[m] >= 960: x = o[m] - d * 0.25; done = True; break
                    if (d == 1 and l[m] <= sl) or (d == -1 and h[m] >= sl): x = (min(o[m], sl) if d == 1 else max(o[m], sl)) - d * 0.25; done = True; break
                    tief = min(tief, pnl + ((l[m] if d == 1 else h[m]) - e) * d * 2.0 * k)
                    if (d == 1 and h[m] >= tp + 0.25) or (d == -1 and l[m] <= tp - 0.25): x = tp; done = True; break
                    m += 1
                if not done: x = c[n - 1] - d * 0.25; m = n - 1
                pnl += (x - e) * d * 2.0 * k - 3.48 * k * 0 - 2.48 * k; tr += 1; tief = min(tief, pnl)
                if pnl >= ziel_usd or tr >= N or pnl <= -Lgrenze: break
                i = m
        i += 1
    return pnl, tr, tief
def lauf(k, S, N, Lg, ziel=150.0):
    res = np.array([tag_sim(O[idx[t]], H[idx[t]], L[idx[t]], C[idx[t]], MI[idx[t]], k, float(S), N, float(Lg), ziel) for t in tage]); return res
def lucid_funded(p, tief):
    rows = []
    starts = [i for i in range(len(tage)) if i == 0 or tage[i][:7] != tage[i - 1][:7]]
    for s in starts:
        if tage[s] > "2025-09-30": break
        bal = 3000.0; gt = 0; na = 0; aus = 0.0; platzt = False
        for n_ in range(s, min(s + 250, len(tage))):
            if bal + tief[n_] <= 100: platzt = True; break
            bal += p[n_]; gt += p[n_] >= 150
            if gt >= 5 and bal >= 1000:
                b = min(0.5 * bal, 2000); aus += 0.9 * b; bal -= b; gt = 0; na += 1
                if na >= 5: break
        rows.append((aus, platzt, na))
    X = np.array(rows, dtype=float); return X[:, 0].mean(), X[:, 1].mean(), X[:, 2].mean()
out = []
for k, S, N, Lg in itertools.product((2, 4, 6), (20, 30, 40), (1, 3, 5, 10), (300, 600, 1000)):
    r = lauf(k, S, N, Lg); p, tr, tief = r[:, 0], r[:, 1], r[:, 2]; eq = np.cumsum(p); ht = tr > 0
    a, b, c_ = lucid_funded(p, tief)
    out.append(dict(kontrakte=k, stop=S, max_trades=N, tagesverlust_grenze=Lg, tage_mit_trade=f"{ht.mean():.0%}", tage_ueber_150=f"{(p[ht] >= 150).mean():.0%}",
                    tages_pf=round(p[p > 0].sum() / -p[p < 0].sum(), 2), avg_tag=round(p[ht].mean(), 1), schlimmster_tag=round(p.min()), max_rueckgang=round((eq - np.maximum.accumulate(eq)).min()),
                    lucid_ausz_12M=round(a), lucid_geplatzt=f"{b:.0%}", lucid_anzahl_ausz=round(c_, 1)))
R = pd.DataFrame(out); R.to_pickle("nacht/r198.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 120)
print("== Tagesziel-Bot +150 $: Top 20 nach Lucid-Auszahlung (12 Monate, Funded mit 3.000 $ Puffer), dazu die Tageskennzahlen:")
print(R.sort_values("lucid_ausz_12M", ascending=False).head(20).to_string(index=False))
print("\n== Hoechster Anteil Tage mit >= +150 $:"); print(R.sort_values("tage_ueber_150", ascending=False).head(10).to_string(index=False))
print("\n== Vergleich ORB Pro normal (1 Trade, kein Ziel, Stop 30) im gleichen Funded-Test:")
src2 = open("nacht/r196.py").read()
