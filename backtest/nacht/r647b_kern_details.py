# r647b: NACHTRAEGLICHE Beschreibung (keine Auswahl, kein neuer Test) der Kern-Mitte aus r647 und der FOMC-Regel. NUR TICKS (5-s-Raster Bid/Ask 2009-03..2026-11).
# Kern-Mitte vorab hier festgelegt = Mitte der robusten Flaeche, NICHT die beste Zeile: 30m und 1h, EMA 20/50, Trend-EMA 200, ruhig ATR14/ATR100 <= 0,9, Stop 2,5 ATR.
# Ausgabe: Trades, Trefferquote, $/Trade (Datenspread und MGC-Kosten), Long vs. Short, Jahre, groesster Rueckgang je 1 MGC (10 oz); FOMC: Abhaengigkeit von Einzeltagen.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r646_gold_breit.py").read().rsplit('if __name__ == "__main__":', 1)[0]
with contextlib.redirect_stdout(io.StringIO()): exec(src)

def beschreibe(nm, rows, pnl, side):
    jahr = JAHR_TAG[DAYR[rows]]; usd = pnl * OZ; eq = np.cumsum(usd); dd = (np.maximum.accumulate(np.r_[0, eq])[1:] - eq).max()
    pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
    tage = (t[rows[-1]] - t[rows[0]]) / 86400 / 7
    print(f"  {nm}: N {len(usd)} ({len(usd) / tage:.2f}/Woche), Treffer {100 * (usd > 0).mean():.0f} %, {usd.mean():+.1f} $/Trade, PF {pf(usd):.2f}, Summe {usd.sum():+,.0f} $, "
          f"groesster Rueckgang {dd:,.0f} $ | Long N {(side == 1).sum()} PF {pf(usd[side == 1]):.2f} {usd[side == 1].sum():+,.0f} $ | Short N {(side == -1).sum()} PF {pf(usd[side == -1]):.2f} {usd[side == -1].sum():+,.0f} $")
    return pd.Series({j: usd[jahr == j].sum() for j in range(2009, 2027)}, name=nm).round(0)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    print("KERN-MITTE je 1 MGC (10 oz); Datenspread = HistData-CFD-Spread, MGC = Mitte-Ausfuehrung - 0,22 $/oz je Runde")
    jahre = []
    for tfn, m in (("30m", 30), ("1h", 60)):
        k = t // (m * 60); st_ = np.r_[0, np.flatnonzero(np.diff(k)) + 1]; en_ = np.r_[st_[1:], len(k)]
        h = np.maximum.reduceat(MH, st_).astype(np.float64); l = np.minimum.reduceat(ML, st_).astype(np.float64); c = MC[en_ - 1].astype(np.float64); nb = len(c)
        a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12); e200 = ema(c, 200); vm = vr <= 0.9
        eb, ed, ea, opp = ereignisse(kreuz(ema(c, 20), ema(c, 50)), (c > e200) & vm, (c < e200) & vm, a)
        side_of = dict(zip(eb, ed))
        for kosten, arrs in (("Datenspread", (BO, BH, BL, AO, AH, AL)), ("MGC", (MO, MH, ML, MO, MH, ML))):
            rows, pnl = sim3(eb, ed, ea, opp, st_, nb, *arrs, TSR, DAYR, FLAT, 2, 2.5, 0.0, 0, EIN_SPAET)
            pnl = pnl.astype(np.float64) - (0.22 if kosten == "MGC" else 0.0)
            bar_of_row = np.searchsorted(st_, rows, side="right") - 2                                          # Signalkerze = Kerze vor der Einstiegskerze
            side = np.array([side_of[b] for b in bar_of_row])
            jahre.append(beschreibe(f"{tfn} {kosten}", rows, pnl, side))
    print("\nJe Jahr ($ je 1 MGC):"); print(pd.DataFrame(jahre).T.to_string())
    # ---- FOMC (korrigierte Uhrzeit, Ausstieg 15:30, MGC-Kosten): Abhaengigkeit von Einzeltagen ----
    fomc = sorted({pd.Timestamp(x.strip()) for x in open("nacht/fomc_termine.txt") if x.strip() and not x.startswith("#")})
    PK = {pd.Timestamp(x) for x in ("2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25", "2012-04-25", "2012-06-20", "2012-09-13", "2012-12-12")}
    tsr = lambda sek: (sek - 18 * 3600) % 86400
    zeit = lambda f: 12 * 3600 + 1800 if f in PK else (14 * 3600 + 900 if f < pd.Timestamp("2013-03-01") else 14 * 3600)
    fdat = {(f - pd.Timestamp("2000-01-01")).days - d0: f for f in fomc}; z = []
    for a_, b_ in zip(ds, de):
        d = int(DAYR[a_]); f = fdat.get(d)
        if f is None: continue
        g = lambda sek: (lambda kk: kk if kk < b_ else None)(a_ + np.searchsorted(TSR[a_:b_], tsr(sek)))
        k0, k15, kx = g(zeit(f)), g(zeit(f) + 900), g(15 * 3600 + 1800)
        if None in (k0, k15, kx) or k0 == a_ or kx <= k15: continue
        r = MC[k15 - 1] - MC[k0 - 1]
        if r == 0: continue
        sd = 1 if r > 0 else -1; z.append((f.date(), sd, float(r), sd * float(MO[kx] - MO[k15]) - 0.22))
    F = pd.DataFrame(z, columns=["datum", "richtung", "erste15", "netto_oz"]); x = F.netto_oz.values
    pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); srt = np.sort(x)[::-1]
    print(f"\nFOMC 15:30 MGC: {len(x)} Termine, Summe {x.sum():+.0f} $/oz, Median {np.median(x):+.2f}, Treffer {100 * (x > 0).mean():.0f} %, PF {pf(x):.2f}")
    for n_ in (1, 3, 5): print(f"  ohne die {n_} besten Tage: Summe {srt[n_:].sum():+.0f} $/oz, PF {pf(srt[n_:]):.2f}")
    print(f"  nur bis 2023: Summe {x[pd.to_datetime(F.datum).dt.year <= 2023].sum():+.0f} $/oz, PF {pf(x[pd.to_datetime(F.datum).dt.year <= 2023]):.2f}")
    print("  beste 8 Tage:"); print(F.sort_values("netto_oz", ascending=False).head(8).to_string(index=False))
