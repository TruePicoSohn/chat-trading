# Runde 451: S1 (Asien+London CHoCH-Trend + Limit-Ruecksetzer auf Tick-Renko, r404/r413 - einzige bisher BESTANDENE Strategie, nur auf 2026 gefunden) auf 5 JAHREN pruefen.
#   Daten: echte MNQ 1 Min 2021-09..2026-09 (Databento). Ersatz-Tickstrom je Minute O,L,H,C bzw. O,H,L,C (TradingView-Emulator-Annahme), je Handelstag 18:00-16:00 NY.
#   Gleiche Engine trend_limit_be, gleiches 48er-Raster, Kosten GEB wie r413. (a) S1-Kern je Jahr; (b) Walk-Forward wie r413 (3 Monate Training, Folgemonat) je Jahr;
#   Abgleich 2026 Ersatz-Ticks vs. echte Ticks (r413: WF Apr-Sep PF 1,116), damit die Naeherung beurteilt werden kann.
import sys; _s = open("nacht/r413_london_plus.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def tage5():
    x = pd.read_parquet("daten/hist/m1_MNQ.parquet"); ny = pd.to_datetime(x.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    x["td"] = (ny + pd.Timedelta(hours=6)).dt.date.astype(str).to_numpy(); x["tod"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); x.loc[x.tod >= 1080, "tod"] -= 1440
    haupt = x.groupby("td").sym.agg(lambda s: s.value_counts().index[0]); x = x[x.sym.to_numpy() == haupt.reindex(x.td).to_numpy()]; x = x[(x.tod >= -360) & (x.tod < 960)]
    out = []
    for td, g in x.groupby("td"):
        if len(g) < 600 or g.tod.iloc[0] > -300: continue
        o, h, l, c = (g[k].to_numpy(float) for k in ("o", "h", "l", "c")); gr = c >= o
        P = np.column_stack([o, np.where(gr, l, h), np.where(gr, h, l), c]).ravel(); mi = np.repeat(g.tod.to_numpy(np.int64), 4)
        out.append((td, np.round(P / TK).astype(np.int64), mi))
    return out
if __name__ == "__main__":
    pd.set_option("display.width", 250); DATA = tage5(); print(f"Tage: {len(DATA)} {DATA[0][0]} .. {DATA[-1][0]}", flush=True)
    GG = [grid_tag(px, mi) for tg, px, mi in DATA]; MON = [d[0][:7] for d in DATA]; JAHR = np.array([d[0][:4] for d in DATA]); fn = "Asien+London 18-9:30"
    kern = GRID.index((36, 12, 2, 3, 3, False)); print(f"\n=== (a) S1-Kern {gname(GRID[kern])}, {fn}, je Jahr (1 MNQ) ===")
    for y in sorted(set(JAHR)):
        idx = np.flatnonzero(JAHR == y); v = np.concatenate([fen(GG[d][kern], fn) for d in idx])
        print(f"  {y}: {len(v):5d} Trades ({len(v) / len(idx):.1f}/Tag), WR {(v > 0).mean():.0%}, PF {pf(v):.2f}, {v.sum() / len(idx):+.1f} $/Tag", flush=True)
    rows = []
    for c, g in enumerate(GRID):
        rows.append([gname(g)] + [round(pf(np.concatenate([fen(GG[d][c], fn) for d in np.flatnonzero(JAHR == y)])), 2) for y in sorted(set(JAHR))])
    R = pd.DataFrame(rows, columns=["Variante"] + sorted(set(JAHR))); R.to_csv("nacht/r451_s1_raster_jahre.csv", index=False)
    print(f"\n  Raster (48 Varianten): Median PF je Jahr: " + ", ".join(f"{y} {R[y].median():.2f}" for y in sorted(set(JAHR))) + " | Anteil Varianten mit PF > 1 in ALLEN Jahren: " + f"{(R[sorted(set(JAHR))] > 1).all(axis=1).mean():.0%}", flush=True)
    for fn_ in FENSTER:
        p_wf, v, wahl, tage = wf(GG, MON, fn_); tj = np.array([t[:4] for t in tage])
        print(f"\n=== (b) Walk-Forward {fn_} (5 Jahre): PF {p_wf:.3f}, {len(v)} Trades, WR {(v > 0).mean():.0%}, Summe {v.sum():+.0f} $ ===", flush=True)
        for y in sorted(set(tj)): x = v[tj == y]; print(f"  {y}: {len(x)} Trades, PF {pf(x):.2f}, {x.sum():+.0f} $", flush=True)
        m26 = np.array([t[:7] >= "2026-04" for t in tage]); print(f"  Abgleich Apr-Sep 2026 (Ersatz-Ticks, WF mit Vorlauf aus 2026-01..03): PF {pf(v[m26]):.3f}  (echte Ticks r413: 1,116 bei Asien+London)", flush=True)
