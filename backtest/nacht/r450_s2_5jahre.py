# Runde 450: S2 (CHoCH auf 1-Min-Renko, Limit auf Steinpreis, Stop auf 1-Min-Schluss + Notstop 3x; r416/r417, gefunden NUR auf 2026) auf 5 JAHREN (2021-09..2026-09) nachtesten.
#   Daten: echte MNQ 1 Min (Databento, Globex). Ersatz-Tickstrom je Minute: O, L, H, C (gruene Kerze) bzw. O, H, L, C (rote) = Annahme des TradingView-Broker-Emulators.
#   Getrennt je Kontrakt (Rollover-Spruenge vermeiden). Kosten wie r417: 1 MNQ, Ergebnis*2 - 1 $. (a) Kernregel je Jahr; (b) r417-Walk-Forward (24 Varianten, beste der 3 Vormonate, >= 60 Trades).
import sys; _s = open("nacht/r416_ideenfabrik.py").read(); exec(_s[:_s.rindex('\nif __name__')])
GRID17 = [(b, L, 2, 1, sl, be) for b in (5.0, 6.0, 8.0) for L in (5, 7) for sl in (2.0, 3.0) for be in (0.0, 5.0)]
def strom():
    x = pd.read_parquet("daten/hist/m1_MNQ.parquet"); ny = pd.to_datetime(x.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    x["td"] = (ny + pd.Timedelta(hours=6)).dt.date.astype(str).to_numpy(); haupt = x.groupby("td").sym.agg(lambda s: s.value_counts().index[0]); x = x[x.sym.to_numpy() == haupt.reindex(x.td).to_numpy()]
    seg = []
    for sym, g in x.groupby((x.sym != x.sym.shift()).cumsum()):
        o, h, l, c = (g[k].to_numpy(float) for k in ("o", "h", "l", "c")); gr = c >= o
        P = np.column_stack([o, np.where(gr, l, h), np.where(gr, h, l), c]).ravel(); A = np.repeat(g.t.to_numpy(np.int64) // 60, 4)
        P = np.round(P / TK) * TK; seg.append((g.sym.iloc[0], P, A))
    return seg
def alle(seg, g):
    rs, ts = [], []
    for sym, P, A in seg:
        r, t = fabrik(P, A, *g); rs.append(r * 2 - 1.0); ts.append(t)
    return np.concatenate(rs), np.concatenate(ts)
if __name__ == "__main__":
    pd.set_option("display.width", 250); seg = strom(); print(f"Kontrakt-Abschnitte: {len(seg)}, Ersatz-Ticks: {sum(len(s[1]) for s in seg):,}", flush=True)
    E = {g: alle(seg, g) for g in GRID17}
    mon = lambda t: pd.to_datetime(t * 60, unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m").to_numpy()
    tage = lambda t: pd.to_datetime(t * 60, unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d").to_numpy()
    kern = (6.0, 7, 2, 1, 2.0, 0.0); r, t = E[kern]; j = np.array([m[:4] for m in mon(t)]); d = tage(t)
    print(f"\n=== (a) S2-Kern {gname(kern)} je Jahr (1 MNQ) ===")
    for y in sorted(set(j)):
        v = r[j == y]; nd = len(set(d[j == y])); print(f"  {y}: {len(v):5d} Trades ({len(v) / max(nd, 1):.1f}/Tag), WR {(v > 0).mean():.0%}, PF {pf(v):.2f}, {v.sum() / max(nd, 1):+.1f} $/Tag, Summe {v.sum():+.0f} $", flush=True)
    print("\n=== Alle 24 r417-Varianten: PF je Jahr ===")
    rows = []
    for g in GRID17:
        r, t = E[g]; jj = np.array([m[:4] for m in mon(t)]); rows.append([gname(g)] + [round(pf(r[jj == y]), 2) for y in ("2021", "2022", "2023", "2024", "2025", "2026")])
    print(pd.DataFrame(rows, columns=["Variante", "2021", "2022", "2023", "2024", "2025", "2026"]).to_string(index=False), flush=True)
    # (b) Walk-Forward wie r417
    M = {g: (E[g][0], mon(E[g][1])) for g in GRID17}; um = sorted(set(np.concatenate([m for _, m in M.values()]))); v_all = []; vm = []
    for i in range(3, len(um)):
        tr = um[i - 3:i]; b = None
        for g, (r, m) in M.items():
            x = r[np.isin(m, tr)]
            if len(x) < 60: continue
            p = pf(x)
            if b is None or p > b[0]: b = (p, g)
        if b: x = M[b[1]][0][M[b[1]][1] == um[i]]; v_all.append(x); vm += [um[i]] * len(x)
    v = np.concatenate(v_all); vm = np.array(vm); print(f"\n=== (b) Walk-Forward {um[3]}..{um[-1]}: {len(v)} Trades, PF {pf(v):.3f}, WR {(v > 0).mean():.0%}, Summe {v.sum():+.0f} $ ===")
    for y in sorted(set(x[:4] for x in vm)): x = v[np.array([m[:4] == y for m in vm])]; print(f"  {y}: {len(x)} Trades, PF {pf(x):.2f}, {x.sum():+.0f} $", flush=True)
