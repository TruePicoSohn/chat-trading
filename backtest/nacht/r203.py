# Runde 203: TRADING-JOURNAL fuer die eigenen (Backtest-)Trades der ChatGPT ORB Pro + Lernen daraus mit strenger Trennung:
#   Lernen 2021-10..2023  ->  Pruefen 2024-2025  ->  Abschlusstest 2026 (einmalig).
# Journal-Eintrag je Trade: nur Informationen, die beim Einstieg bekannt waren (Merkmale) + Ergebnis (USD, Grund, MFE, MAE, Dauer).
# Regel ORB Pro: Box 09:15-09:30, erster 5m-Schluss ausserhalb (bis 15:55), Einstieg naechste Minute +1 Tick, Stop 30 Pkt, raus 16:00. 1 Kontrakt MNQ.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, itertools
T = 0.25; FEE = 2.48; STOP = 30.0
d = markt.lade("MNQ")
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
d["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy(); d["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
tage = sorted(d.dt.unique()); G = {k: g.reset_index(drop=True) for k, g in d.groupby("dt")}
# Tages-Kennzahlen (RTH 09:30-16:00)
rth = {}
for k in tage:
    g = G[k]; r = g[(g.mi >= 570) & (g.mi < 960)]
    if len(r) > 300: rth[k] = dict(o=r.o.iloc[0], c=r.c.iloc[-1], h=r.h.max(), l=r.l.min(), v=r.v.sum())
rk = [k for k in tage if k in rth]
def sim(g, k, dr, e, be=None):
    """Weg ab Einstiegsminute k: Stop, optional Break-even ab MFE>=be (ab naechster Minute), sonst 16:00."""
    sl = e - dr * STOP; mfe = 0.0; mae = 0.0; bes = False
    for m in range(k, len(g)):
        if g.mi[m] >= 960: return (g.o[m] - dr * T - e) * dr, "16:00", mfe, mae, m - k
        if dr > 0 and g.l[m] <= sl: return (min(g.o[m], sl) - T - e), ("BE" if bes else "Stop"), mfe, max(mae, e - g.l[m]), m - k
        if dr < 0 and g.h[m] >= sl: return (e - max(g.o[m], sl) - T), ("BE" if bes else "Stop"), mfe, max(mae, g.h[m] - e), m - k
        mfe = max(mfe, (g.h[m] - e) if dr > 0 else (e - g.l[m])); mae = max(mae, (e - g.l[m]) if dr > 0 else (g.h[m] - e))
        if be is not None and not bes and mfe >= be: sl = e; bes = True
    return (g.c.iloc[-1] - dr * T - e) * dr, "Ende", mfe, mae, len(g) - k
rows = []; letzte = None
for i, k in enumerate(rk):
    if i < 20: continue
    g = G[k]; bx = g[(g.mi >= 555) & (g.mi < 570)]
    if len(bx) < 13: continue
    H, L = bx.h.max(), bx.l.min()
    cand = g[(g.mi >= 574) & (g.mi < 959) & (((g.mi - 574) % 5) == 0)]
    for j, r in cand.iterrows():
        dr = 1 if r.c > H else -1 if r.c < L else 0
        if dr == 0: continue
        if j + 1 >= len(g) or g.mi[j + 1] >= 960: break
        e = g.o[j + 1] + dr * T
        pts, grund, mfe, mae, dauer = sim(g, j + 1, dr, e)
        v1 = rth[rk[i - 1]]; atr5 = np.mean([rth[x]["h"] - rth[x]["l"] for x in rk[i - 5:i]])
        sma20 = np.mean([rth[x]["c"] for x in rk[i - 20:i]])
        on = d[(d.t >= pd.Timestamp(f"{rk[i-1]} 18:00", tz="America/New_York").timestamp()) & (d.t < pd.Timestamp(f"{k} 09:15", tz="America/New_York").timestamp())]
        onH, onL = (on.h.max(), on.l.min()) if len(on) > 60 else (np.nan, np.nan)
        p915 = bx.o.iloc[0]; o930 = g[g.mi >= 570].o.iloc[0] if (g.mi >= 570).any() else np.nan
        bvol = bx.v.sum(); bv20 = np.mean([G[x][(G[x].mi >= 555) & (G[x].mi < 570)].v.sum() for x in rk[i - 20:i]])
        mon = pd.Timestamp(k).month; erster = rk[i - 1][:7] != k[:7]; letzter = i + 1 < len(rk) and rk[i + 1][:7] != k[:7]
        rows.append(dict(
            Datum=k, Jahr=int(k[:4]), Wochentag=pd.Timestamp(k).day_name(locale=None)[:2], Monat=mon, Richtung="Long" if dr > 0 else "Short",
            Einstieg_Uhr=f"{g.mi[j+1]//60:02d}:{g.mi[j+1]%60:02d}", Min_nach_0930=int(g.mi[j + 1] - 570),
            Box_Pkt=round(H - L, 2), Box_zu_ATR=round((H - L) / atr5, 3), ATR5_Pkt=round(atr5, 1),
            Luecke_ATR=round((o930 - v1["c"]) / atr5, 3) if not np.isnan(o930) else np.nan,
            Mit_Vortag=int(np.sign(v1["c"] - v1["o"]) == dr), Vortag_Range_ATR=round((v1["h"] - v1["l"]) / atr5, 3),
            Mit_Trend20=int(np.sign(p915 - sma20) == dr), Abstand_SMA20_ATR=round(dr * (p915 - sma20) / atr5, 3),
            Nacht_Range_ATR=round((onH - onL) / atr5, 3) if onH == onH else np.nan,
            Nacht_Pos=round((p915 - onL) / (onH - onL), 3) if onH == onH and onH > onL else np.nan,
            Ausbruch_Staerke=round(dr * (r.c - (H if dr > 0 else L)) / max(H - L, T), 3), Boxvol_rel=round(bvol / bv20, 3) if bv20 > 0 else np.nan,
            Monatswechsel=int(erster or letzter), Vortrade=letzte,
            USD=round(pts * 2 - FEE, 2), Grund=grund, MFE_Pkt=round(mfe, 2), MAE_Pkt=round(mae, 2), Dauer_Min=int(dauer)))
        letzte = "Gewinn" if pts * 2 - FEE > 0 else "Verlust"
        break
J = pd.DataFrame(rows); J.to_csv("journal/orb_pro_journal.csv", index=False)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
tr, va, te = J[J.Jahr <= 2023], J[(J.Jahr >= 2024) & (J.Jahr <= 2025)], J[J.Jahr == 2026]
print(f"Journal: {len(J)} Trades {J.Datum.min()}..{J.Datum.max()} | Lernen {len(tr)} | Pruefen {len(va)} | Test 2026 {len(te)}")
for n, x in (("Lernen 2021-23", tr), ("Pruefen 2024-25", va), ("Test 2026", te)):
    print(f"  {n:16s} PF {pf(x.USD.to_numpy()):.2f} Summe {x.USD.sum():+8,.0f} $ Treffer {(x.USD > 0).mean():.0%}")
# ---------------- Lektion A: Merkmals-Filter (Drittel auf Lern-Daten; Kandidat = ein Bereich auslassen)
num = ["Min_nach_0930", "Box_Pkt", "Box_zu_ATR", "ATR5_Pkt", "Luecke_ATR", "Vortag_Range_ATR", "Abstand_SMA20_ATR", "Nacht_Range_ATR", "Nacht_Pos", "Ausbruch_Staerke", "Boxvol_rel"]
kat = ["Wochentag", "Richtung", "Mit_Vortag", "Mit_Trend20", "Monatswechsel", "Vortrade"]
kand = []
for f in num:
    q = tr[f].quantile([1 / 3, 2 / 3]).to_numpy()
    for b, (a_, b_) in enumerate(((-np.inf, q[0]), (q[0], q[1]), (q[1], np.inf))):
        kand.append((f, f"{['unteres', 'mittleres', 'oberes'][b]} Drittel ({a_:.2f}..{b_:.2f})", lambda x, f=f, a_=a_, b_=b_: (x[f] > a_) & (x[f] <= b_)))
for f in kat:
    for lv in tr[f].dropna().unique(): kand.append((f, f"= {lv}", lambda x, f=f, lv=lv: x[f] == lv))
res = []
for f, name, m in kand:
    a, b = tr[m(tr)].USD.to_numpy(), va[m(va)].USD.to_numpy()
    if len(a) < 40: continue
    res.append(dict(Merkmal=f, Bereich=name, N_lern=len(a), PF_lern=round(pf(a), 2), Summe_lern=round(a.sum()), N_pruef=len(b), PF_pruef=round(pf(b), 2), Summe_pruef=round(b.sum()),
                    gelernt=pf(a) < 0.85 and a.sum() < 0, bestaetigt=pf(a) < 0.85 and a.sum() < 0 and len(b) >= 20 and pf(b) < 1 and b.sum() < 0))
R = pd.DataFrame(res).sort_values("PF_lern"); R.to_csv("journal/lektionen_filter.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(f"\nLektion A - schlechte Bereiche: {len(R)} Kandidaten, {R.gelernt.sum()} auf Lern-Daten schlecht, davon {R.bestaetigt.sum()} auf Pruef-Daten bestaetigt")
print(R[R.gelernt].to_string(index=False))
ok = R[R.bestaetigt]
def filt(x):
    keep = np.ones(len(x), bool)
    for _, r in ok.iterrows():
        m = [c for c in kand if c[0] == r.Merkmal and c[1] == r.Bereich][0][2]; keep &= ~m(x).to_numpy()
    return x[keep]
print("\nAbschlusstest 2026 mit allen bestaetigten Filtern:")
for n, x in (("Lernen", tr), ("Pruefen", va), ("Test 2026", te)):
    y = filt(x); print(f"  {n:10s} ohne Filter N {len(x):4d} PF {pf(x.USD.to_numpy()):.2f} Summe {x.USD.sum():+7,.0f} | mit Filter N {len(y):4d} PF {pf(y.USD.to_numpy()):.2f} Summe {y.USD.sum():+7,.0f}")
# ---------------- Lektion B: Was passiert mit Verlierern? (MFE) -> Break-even
print("\nLektion B - Verlust-Trades: wie weit waren sie vorher im Plus? (Lern-Daten)")
L_ = tr[tr.Grund == "Stop"]
for x in (10, 20, 30, 45, 60): print(f"  MFE >= {x:2d} Pkt vor dem Stop: {(L_.MFE_Pkt >= x).mean():.0%} der Stops")
W_ = tr[tr.USD > 0]
print(f"  Gewinner: Ø MAE {W_.MAE_Pkt.mean():.1f} Pkt, {(W_.MAE_Pkt >= 20).mean():.0%} waren zwischendurch >= 20 Pkt im Minus")
be_res = []
for be in (20, 30, 45, 60, 90):
    out = {}
    for n, x in (("lern", tr), ("pruef", va), ("test", te)):
        u = []
        for _, r in x.iterrows():
            g = G[r.Datum]; hh, mm = map(int, r.Einstieg_Uhr.split(":")); k = int(np.flatnonzero(g.mi.to_numpy() == hh * 60 + mm)[0])
            dr = 1 if r.Richtung == "Long" else -1; e = g.o[k] + dr * T
            u.append(sim(g, k, dr, e, be=be)[0] * 2 - FEE)
        out[n] = np.array(u)
    be_res.append((be, out))
    print(f"  Break-even ab +{be:2d} Pkt: Lernen PF {pf(out['lern']):.2f} ({out['lern'].sum() - tr.USD.sum():+6,.0f} $) | Pruefen PF {pf(out['pruef']):.2f} ({out['pruef'].sum() - va.USD.sum():+6,.0f} $) | Test 2026 PF {pf(out['test']):.2f} ({out['test'].sum() - te.USD.sum():+6,.0f} $)")
# ---------------- Lektion C: Serien (Psychologie-Check wie im Video: "nach Verlusten weiter handeln?")
s = J.USD.to_numpy() < 0; runs = []; c = 0
for x in s:
    c = c + 1 if x else 0; runs.append(c)
J["Verlustserie_davor"] = [0] + runs[:-1]
print("\nLektion C - Ergebnis abhaengig von der Verlustserie davor (alle Jahre):")
for a_, b_ in ((0, 0), (1, 2), (3, 5), (6, 99)):
    x = J[(J.Verlustserie_davor >= a_) & (J.Verlustserie_davor <= b_)].USD.to_numpy()
    print(f"  nach {a_}-{b_} Verlusten in Folge: N {len(x):4d} PF {pf(x):.2f} Ø {x.mean():+.1f} $")
print(f"  laengste Verlustserie: {max(runs)} | Anteil Monate im Plus: {(J.groupby(J.Datum.str[:7]).USD.sum() > 0).mean():.0%}")
J.to_csv("journal/orb_pro_journal.csv", index=False)
