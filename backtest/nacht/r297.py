# Runde 297: SSRN-/Forschungs-Effekte, regelgetreu nachgebaut (1 Mikro, Kosten 2,48 $ + 1 Tick je Seite), MNQ / ES(=MES) / MGC / MCL 1m 10/2021-09/2026.
# A Gao/Han/Li/Zhou (SSRN 2552752): Rendite Vortagesschluss->erste 30 Min sagt letzte 30 Min voraus -> letzte 30 Min in diese Richtung handeln.
# B Zarattini/Aziz/Barbon (SSRN 4824172) "Beat the Market": Noise Area = Mittel |Close_m/Open-1| der letzten 14 Tage je Minute, Baender um max/min(Open, Vortagesschluss);
#   alle 30 Min: Schluss ueber Band -> Long, unter -> Short; Ausstieg/Wende bei Rueckkehr unter max(Band, VWAP) bzw. ueber min(Band, VWAP); flat Sitzungsende.
# C Lucca/Moench (Pre-FOMC Drift): Long von Eroeffnung bis 13:55 am FOMC-Tag vs. dieselbe Zeit an allen anderen Tagen.
# D Boyarchenko et al. (NY Fed, Overnight Drift): Long 02:00-04:00 NY (Europa-Eroeffnung), Variante nur nach rotem Vortag; Kontrolle: unbedingt / Short.
# E Gap-Fade: Eroeffnungsluecke >= k x ATR(Tag) wird Richtung Vortagesschluss ausgefadet; Ziel Vortagesschluss, Stop = Luecke nochmal, sonst Sitzungsende.
# F Turn-of-Month (Lakonishok/Smidt; Etula et al.): Long vom Schluss des vorletzten Handelstags bis Schluss des 3. Handelstags (haelt ueber Nacht -> eigenes Konto).
# G Vor-Feiertag: Eroeffnung->Schluss am letzten Handelstag vor US-Boersenfeiertag vs. andere Tage.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
FOMC = set("""2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03
2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13 2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29
2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16""".split())
RTH = {"MNQ": (570, 960), "ES": (570, 960), "MGC": (500, 810), "MCL": (540, 870)}
per = lambda dt: 0 if dt < "2024" else (1 if dt < "2026" else 2)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
OUT = []
def bericht(test, mk, var, X):
    X = pd.DataFrame(X, columns=["dt", "usd"])
    if len(X) < 10: return
    v = X.usd.to_numpy(); p = X.dt.map(per).to_numpy(); z = dict(Test=test, Markt=mk, Variante=var, N=len(X))
    for k, lab in enumerate("LPT"): w = v[p == k]; z[f"PF_{lab}"] = round(pf(w), 2); z[f"${lab}"] = round(w.sum())
    z["Summe"] = round(v.sum()); z["besteht"] = z["PF_L"] > 1 and z["PF_P"] > 1 and z["PF_T"] > 1; OUT.append(z)
for mk in ("MNQ", "ES", "MGC", "MCL"):
    tick, pv = markt.SPEC[mk]; kost = 2.48 + 2 * tick * pv
    d = markt.lade(mk).reset_index(drop=True); ts = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    d["dt"] = ts.dt.strftime("%Y-%m-%d"); d["nm"] = ts.dt.hour * 60 + ts.dt.minute; r0, r1 = RTH[mk]
    R = d[(d.nm >= r0) & (d.nm < r1)]; G = {dt: g.set_index("nm") for dt, g in R.groupby("dt")}
    tage = [t for t in sorted(G) if len(G[t]) > 0.8 * (r1 - r0)]
    pnl = lambda dd, a, b: dd * (b - a) * pv - kost
    # Tagesgroessen
    op = {t: G[t].o.iloc[0] for t in tage}; cl = {t: G[t].c.iloc[-1] for t in tage}
    atr = pd.Series({t: G[t].h.max() - G[t].l.min() for t in tage}).rolling(14).mean().shift(1).to_dict()
    # ---- A Intraday-Momentum
    for var, m_sig in (("Vortag->erste 30 Min", r0 + 29), ("nur erste 30 Min", r0 + 29)):
        X = []; Y = []
        for i in range(1, len(tage)):
            t, tv = tage[i], tage[i - 1]; g = G[t]
            if m_sig not in g.index or (r1 - 31) not in g.index: continue
            ref = cl[tv] if var.startswith("Vortag") else op[t]; s = np.sign(g.c[m_sig] - ref)
            if s == 0: continue
            a, b = g.c[r1 - 31], g.c.iloc[-1]; X.append((t, pnl(s, a, b))); Y.append((t, pnl(-s, a, b)))
        bericht("A Gao Intraday-Momentum", mk, var + " | mit", X); bericht("A Gao Intraday-Momentum", mk, var + " | gegen", Y)
    # ---- B Noise Area (Zarattini) - nur Aktienindizes
    if mk in ("MNQ", "ES"):
        mins = np.arange(r0, r1); M = np.full((len(tage), len(mins)), np.nan)
        for i, t in enumerate(tage): M[i] = (G[t].c.reindex(mins) / op[t] - 1).abs().to_numpy()
        sig = pd.DataFrame(M).rolling(14, min_periods=10).mean().shift(1).to_numpy()
        for schritt in (30, 60):
            X = []; Y = []
            for i in range(15, len(tage)):
                t = tage[i]; g = G[t]; o = op[t]; pc = cl[tage[i - 1]]; ob, ub = max(o, pc), min(o, pc)
                vw = ((g.h + g.l + g.c) / 3 * g.v).cumsum() / g.v.cumsum().replace(0, np.nan)
                pos = 0; ein = 0.0; usd = 0.0
                for m in range(r0 + schritt, r1, schritt):
                    if m - 1 not in g.index: continue
                    c = g.c[m - 1]; s_ = sig[i, m - 1 - r0]
                    if s_ != s_: continue
                    UB, LB, w = ob * (1 + s_), ub * (1 - s_), vw[m - 1]
                    if pos == 1 and c < max(UB, w): usd += pnl(1, ein, c); pos = 0
                    if pos == -1 and c > min(LB, w): usd += pnl(-1, ein, c); pos = 0
                    if pos == 0 and c > UB: pos, ein = 1, c
                    elif pos == 0 and c < LB: pos, ein = -1, c
                if pos != 0: usd += pnl(pos, ein, g.c.iloc[-1])
                X.append((t, usd)) if usd != 0 else None
            bericht("B Zarattini Noise Area", mk, f"Pruefung alle {schritt} Min", X)
    # ---- C FOMC
    if mk in ("MNQ", "ES"):
        X = []; Y = []
        for t in tage:
            g = G[t]
            if 834 not in g.index: continue
            (X if t in FOMC else Y).append((t, pnl(1, g.o.iloc[0], g.c[834])))
        bericht("C Pre-FOMC-Drift", mk, "FOMC-Tag Long 09:30-13:55", X); bericht("C Pre-FOMC-Drift", mk, "Kontrolle: alle anderen Tage", Y)
    # ---- D Overnight Drift 02:00-04:00
    N2 = d[(d.nm >= 120) & (d.nm < 240)].groupby("dt").agg(o=("o", "first"), c=("c", "last"), n=("o", "size"))
    rot = {tage[i]: cl[tage[i - 1]] < op[tage[i - 1]] for i in range(1, len(tage))}   # Vortag RTH rot
    X = []; Y = []; Z = []
    for t, r in N2.iterrows():
        if r.n < 100: continue
        X.append((t, pnl(1, r.o, r.c)))
        if rot.get(t): Y.append((t, pnl(1, r.o, r.c))); Z.append((t, pnl(-1, r.o, r.c)))
    bericht("D Overnight-Drift 02-04 NY", mk, "Long immer", X); bericht("D Overnight-Drift 02-04 NY", mk, "Long nach rotem Vortag", Y); bericht("D Overnight-Drift 02-04 NY", mk, "Kontrolle Short nach rotem Vortag", Z)
    # ---- E Gap-Fade
    for k in (0.2, 0.5):
        X = []; Y = []
        for i in range(15, len(tage)):
            t = tage[i]; g = G[t]; pc = cl[tage[i - 1]]; o = op[t]; gap = o - pc; a_ = atr.get(t)
            if not a_ or abs(gap) < k * a_: continue
            dd = -np.sign(gap); st = o + np.sign(gap) * abs(gap); aus = g.c.iloc[-1]
            for m, row in g.iterrows():
                if (dd == 1 and row.l <= st) or (dd == -1 and row.h >= st): aus = st - dd * tick; break
                if (dd == 1 and row.h >= pc) or (dd == -1 and row.l <= pc): aus = pc; break
            X.append((t, pnl(dd, o + dd * tick, aus))); Y.append((t, -pnl(dd, o + dd * tick, aus) - 2 * kost))
        bericht("E Gap-Fade", mk, f"Luecke >= {k} ATR | Fade", X); bericht("E Gap-Fade", mk, f"Luecke >= {k} ATR | Kontrolle mit Luecke", Y)
    # ---- F Turn-of-Month (Schluss T-2 .. Schluss 3. Tag)
    S = pd.Series(cl); mon = pd.Series([t[:7] for t in S.index], index=S.index); X = []
    for mm in sorted(set(mon))[1:]:
        neu = S[mon == mm]; alt = S[mon < mm]
        if len(neu) < 3 or len(alt) < 2: continue
        X.append((neu.index[2], pnl(1, alt.iloc[-2], neu.iloc[2])))
    bericht("F Turn-of-Month (ueber Nacht)", mk, "Long T-2 bis T+3", X)
    # Kontrolle: 5 zufaellige aufeinanderfolgende Tage je Monat (Mitte)
    Y = []
    for mm in sorted(set(mon)):
        m_ = S[mon == mm]
        if len(m_) >= 15: Y.append((m_.index[12], pnl(1, m_.iloc[7], m_.iloc[12])))
    bericht("F Turn-of-Month (ueber Nacht)", mk, "Kontrolle: Monatsmitte 5 Tage", Y)
    # ---- G Vor-Feiertag
    alle = pd.bdate_range(tage[0], tage[-1]).strftime("%Y-%m-%d"); fehlt = set(alle) - set(tage)
    X = []; Y = []
    for i, t in enumerate(tage[:-1]):
        nach = pd.bdate_range(t, periods=2).strftime("%Y-%m-%d")[1]
        (X if nach in fehlt else Y).append((t, pnl(1, op[t], cl[t])))
    bericht("G Vor-Feiertag", mk, "Long Eroeffnung->Schluss", X); bericht("G Vor-Feiertag", mk, "Kontrolle: andere Tage", Y)
    print(mk, "fertig", flush=True)
R_ = pd.DataFrame(OUT); R_.to_csv("nacht/r297_ssrn.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(R_.to_string(index=False))
