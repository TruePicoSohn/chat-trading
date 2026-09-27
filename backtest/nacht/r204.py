# Runde 204: "Beste MNQ-Strategie" aus allen gesicherten Bausteinen + Journal-Lektionen (r203: keine Filter, kein Break-even, feste Stops).
# Bausteine (je 1 Kontrakt): P = ChatGPT ORB Pro (r203-Journal), B = ORB 09:30-09:45 3R Trend>=3, C = ORB 10:00-10:30 2R Trend>=3, M = Monatswechsel-Long 09:35.
# EIN Konto: Signale chronologisch; ein Trade wird ausgelassen, wenn zu dem Zeitpunkt eine Gegenposition offen ist (Netting), gleiche Richtung = aufstocken.
# Auswahl der Kontraktzahlen NUR auf 2021-10..2025 (Lucid 50K: Eval + 12 Monate Funded), Test 2026 unberuehrt.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, bib, itertools
TICK, PV, FEE = 0.25, 2.0, 2.48
d = markt.lade("MNQ").reset_index(drop=True)
tt = bib.trend_minute("MNQ").reindex(d.t + 60).fillna(0).to_numpy()
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ny.dt.strftime("%Y-%m-%d"); d["mi"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
rth = d[(d.mi >= 570) & (d.mi < 960)]
day = rth.groupby("dt").agg(H=("h", "max"), L=("l", "min")); atr = (day.H - day.L).rolling(14).mean().shift()
def handel(g, i, dr, dist, crv, ende_mi):
    e = g.o.iat[i] + dr * TICK; sl = e - dr * dist; tp = e + dr * crv * dist if crv else None; mae = 0.0
    for k in range(i, len(g)):
        if g.mi.iat[k] >= ende_mi: return e, g.o.iat[k] - dr * TICK, k, mae
        mae = max(mae, (e - g.l.iat[k]) if dr == 1 else (g.h.iat[k] - e))
        if dr == 1 and g.l.iat[k] <= sl: return e, min(g.o.iat[k], sl) - TICK, k, dist
        if dr == -1 and g.h.iat[k] >= sl: return e, max(g.o.iat[k], sl) + TICK, k, dist
        if tp is not None and ((dr == 1 and g.h.iat[k] >= tp + TICK) or (dr == -1 and g.l.iat[k] <= tp - TICK)): return e, tp, k, mae
    return e, g.c.iat[-1] - dr * TICK, len(g) - 1, mae
rows = []
for dt, g in d[(d.dt >= "2021-10-22")].groupby("dt"):
    g = g[(g.mi >= 570) & (g.mi < 1000)].reset_index(drop=True)
    if len(g) < 300: continue
    for key, a, b, fen, crv in (("B", 570, 585, 60, 3.0), ("C", 600, 630, 120, 2.0)):
        box = g[(g.mi >= a) & (g.mi < b)]
        if len(box) < (b - a) - 1: continue
        bH, bL = box.h.max(), box.l.min()
        for k in range(len(g)):
            if g.mi.iat[k] < b or g.mi.iat[k] >= b + fen: continue
            dr = 1 if g.c.iat[k] > bH else -1 if g.c.iat[k] < bL else 0
            if dr == 0: continue
            if abs(g.tt.iat[k]) >= 3:
                dist = (g.c.iat[k] - bL if dr == 1 else bH - g.c.iat[k]) + 2 * TICK
                if 4 <= dist <= 150 and k + 1 < len(g) and g.mi.iat[k] < 945:
                    e, x, kx, mae = handel(g, k + 1, dr, dist, crv, 970)
                    rows.append((key, dt, int(g.mi.iat[k + 1]), int(g.mi.iat[kx]), dr, (x - e) * dr * PV - FEE, mae * PV))
            break
rt = pd.Series(sorted(rth.dt.unique())); mon = rt.str[:7]; pos = rt.groupby(mon).cumcount(); rev = rt.groupby(mon).cumcount(ascending=False)
mt = set(rt[(rev == 0) | (pos < 2)])
for dt, g in d[(d.dt >= "2021-10-22") & d.dt.isin(mt)].groupby("dt"):
    g = g[(g.mi >= 570) & (g.mi < 1000)].reset_index(drop=True); i = np.flatnonzero(g.mi.to_numpy() == 575)
    if not len(i) or not np.isfinite(atr.get(dt, np.nan)): continue
    e, x, kx, mae = handel(g, i[0], 1, 0.5 * atr[dt], None, 959)
    if g.mi.iat[kx] >= 959 and x == g.o.iat[kx] - TICK: x = g.c.iat[kx - 1] - TICK
    rows.append(("M", dt, 575, int(g.mi.iat[kx]), 1, (x - e) * PV - FEE, mae * PV))
J = pd.read_csv("journal/orb_pro_journal.csv")
for r in J.itertuples():
    hh, mm = map(int, r.Einstieg_Uhr.split(":")); ein = hh * 60 + mm
    rows.append(("P", r.Datum, ein, ein + r.Dauer_Min, 1 if r.Richtung == "Long" else -1, r.USD, r.MAE_Pkt * PV))
TR = pd.DataFrame(rows, columns=["s", "dt", "ein", "aus", "dr", "usd", "mae"]).sort_values(["dt", "ein"]).reset_index(drop=True)
TR = TR[TR.dt >= "2021-10-22"]
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print("Bausteine je 1 Kontrakt (alle Jahre):")
for s, g in TR.groupby("s"):
    print(f"  {s}: N {len(g):4d} PF {pf(g.usd.to_numpy()):.2f} Summe {g.usd.sum():+8,.0f} $ Ø Risiko/MAE {g.mae.mean():5.0f} $ | " +
          " ".join(f"{y}:{pf(x.usd.to_numpy()):.2f}" for y, x in g.groupby(g.dt.str[:4])))
TAGE = sorted(rth.dt.unique()); TAGE = [t for t in TAGE if t >= "2021-10-22"]
def konto(k):
    """k = dict Baustein->Kontrakte. Liefert Tages-PnL, Tages-Tief (konservativ: Summe MAE), Liste genommener Trades."""
    p = dict.fromkeys(TAGE, 0.0); tief = dict.fromkeys(TAGE, 0.0); genommen = []
    for dt, g in TR[TR.s.isin([s for s, n in k.items() if n > 0])].groupby("dt"):
        offen = []
        for r in g.itertuples():
            offen = [o for o in offen if o[1] > r.ein]
            if any(o[0] != r.dr for o in offen): continue           # Gegenposition offen -> auslassen
            offen.append((r.dr, r.aus)); n = k[r.s]
            p[dt] += r.usd * n; tief[dt] -= r.mae * n; genommen.append((dt, r.s, r.usd * n))
    return np.array([p[t] for t in TAGE]), np.array([tief[t] for t in TAGE]), genommen
def lucid(p, tief, idx):
    """Lucid Flex 50K: Eval Ziel +3000, EOD-Trailing 2000 (intraday), danach Funded 12 Monate: Trailing 2000 bis +100 gesperrt,
       Auszahlung nach 5 Gewinntagen >=150: 50 % des Gewinns, max 2000, 90 % Anteil, max 5 Auszahlungen. Start an jedem Monatsanfang in idx."""
    out = []
    for s in idx:
        bal = 0.0; peak = 0.0; n = s; ok = None
        while n < len(p):
            if bal + tief[n] <= peak - 2000: ok = False; break
            bal += p[n]; peak = max(peak, bal); n += 1
            if bal >= 3000: ok = True; break
        if not ok: out.append((0, n - s, 0.0, 0, 1)); continue
        tp = n - s; bal = 0.0; peak = 0.0; gt = 0; aus = 0.0; na = 0; platzt = 0
        for m in range(n, min(n + 250, len(p))):
            thr = min(peak - 2000, 100.0)
            if bal + tief[m] <= thr: platzt = 1; break
            bal += p[m]; peak = max(peak, bal); gt += p[m] >= 150
            if gt >= 5 and bal > 0:
                b_ = min(0.5 * bal, 2000); aus += 0.9 * b_; bal -= b_; gt = 0; na += 1
                if na >= 5: break
        out.append((1, tp, aus, na, platzt))
    X = np.array(out, float)
    return dict(Eval_bestanden=X[:, 0].mean(), Tage_bis_Eval=np.median(X[X[:, 0] == 1, 1]) if X[:, 0].any() else np.nan,
                Auszahlung_je_Versuch=X[:, 2].mean(), Auszahlungen=X[:, 3].mean(), Funded_geplatzt=X[X[:, 0] == 1, 4].mean() if X[:, 0].any() else np.nan)
starts = [i for i in range(len(TAGE)) if (i == 0 or TAGE[i][:7] != TAGE[i - 1][:7]) and TAGE[i] <= "2024-12-31"]
lern = np.array([t <= "2025-12-31" for t in TAGE]); test = ~lern
rows = []
for kP, kB, kC, kM in itertools.product((1, 2, 3, 4), (0, 1, 2), (0, 1, 2), (0, 1)):
    k = dict(P=kP, B=kB, C=kC, M=kM); p, tief, _ = konto(k)
    eq = np.cumsum(p[lern]); dd = (eq - np.maximum.accumulate(eq)).min()
    L = lucid(p, tief, starts)
    pt = p[test]; eqt = np.cumsum(pt)
    mon = pd.Series(p, index=pd.to_datetime(TAGE)).resample("ME").sum()
    rows.append(dict(P=kP, B=kB, C=kC, M=kM, PF_21_25=round(pf(p[lern][p[lern] != 0]), 2), Summe_21_25=round(p[lern].sum()), MaxDD_21_25=round(dd),
                     Monate_plus_21_25=f"{(mon[mon.index < '2026-01-01'] > 0).mean():.0%}", **{k_: round(v, 2) for k_, v in L.items()},
                     PF_2026=round(pf(pt[pt != 0]), 2), Summe_2026=round(pt.sum()), MaxDD_2026=round((eqt - np.maximum.accumulate(eqt)).min()),
                     Monate_plus_2026=f"{(mon[mon.index >= '2026-01-01'] > 0).mean():.0%}"))
R = pd.DataFrame(rows); R.to_csv("nacht/r204_kombis.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
print(f"\n{len(R)} Kombinationen (ein Lucid-50K-Konto). Rangfolge NUR nach 2021-2025 (Auszahlung je Eval-Versuch):")
top = R.sort_values("Auszahlung_je_Versuch", ascending=False)
print(top.head(12).to_string(index=False))
print("\nZum Vergleich ORB Pro allein:"); print(R[(R.B == 0) & (R.C == 0) & (R.M == 0)].to_string(index=False))
best = top.iloc[0]; print(f"\nGEWAEHLT (nur nach 2021-25): P{best.P} B{best.B} C{best.C} M{best.M}  ->  Test 2026: PF {best.PF_2026} Summe {best.Summe_2026:+,} $ MaxDD {best.MaxDD_2026} Monate im Plus {best.Monate_plus_2026}")
k = dict(P=int(best.P), B=int(best.B), C=int(best.C), M=int(best.M)); p, tief, gen = konto(k)
mon = pd.Series(p, index=pd.to_datetime(TAGE)).resample("ME").sum()
print("Monate 2026 (gewaehlte Kombi):", " ".join(f"{i.strftime('%b')}:{v:+,.0f}" for i, v in mon[mon.index >= "2026-01-01"].items()))
G = pd.DataFrame(gen, columns=["dt", "s", "usd"]); print("Anteil je Baustein an der Summe (alle Jahre):", G.groupby("s").usd.sum().round().to_dict(),
      "| ausgelassen wegen Gegenposition:", len(TR[TR.s.isin([s for s, n in k.items() if n > 0])]) - len(G))
