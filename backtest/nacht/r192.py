# Runde 192: ChatGPT-ORB systematisch verbessern (Grundidee bleibt: Box, Ausbruch per Kerzenschluss, mehrere Trades, fester Stop/Ziel, Trailing).
# Varianten: Box 09:30-09:45 (Original) / 09:15-09:30; Signal-Kerze 1/3/5/15 Min; max. Trades/Tag 1 oder 3; Stop 20 Pkt (Original) oder hinter der Box (max. 150);
# Ziel 20 Pkt (Original) / 2R / keins; Trailing aus / 1,5-1 (Original) / 10-5 / 20-10; Filter aus / Staerke |Trend|>=3. Handel bis 16:00, flat 16:00.
# Ausfuehrung: 2026 auf 1-SEKUNDEN-Kerzen aus ECHTEN TICKS (Stop zuerst, Trailing je Sekunde), Einstieg erste Sekunde nach Kerzenschluss +1 Tick.
# Lernen Jan-Mai, Pruefen Jun-Sep; Kontrolle Muenzwurf-Richtung. Danach Gegenpruefung der Auswahl auf 1m-Kerzen 2021-2025 (Stop zuerst, Trailing erst naechste Minute).
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, bib
TICK = 0.25
@numba.njit(cache=True)
def trade(t, o, h, l, c, i, d, sl_abst, tp_abst, trs, tro, t_ende):
    e = o[i] + d * TICK; sl = e - d * sl_abst; stp = sl; tp = e + d * tp_abst if tp_abst > 0 else 0.0; akt = False; best = e; j = i
    while j < len(t):
        if t[j] >= t_ende: return j, (o[j] - d * TICK - e) * d
        if (d == 1 and l[j] <= stp) or (d == -1 and h[j] >= stp): return j, ((min(o[j], stp) if d == 1 else max(o[j], stp)) - d * TICK - e) * d
        if tp_abst > 0 and ((d == 1 and h[j] >= tp + TICK) or (d == -1 and l[j] <= tp - TICK)): return j, (tp - e) * d
        if trs > 0:
            ex = h[j] if d == 1 else l[j]
            if not akt and (ex - e) * d >= trs: akt = True; best = ex
            if akt:
                best = max(best, ex) if d == 1 else min(best, ex)
                stp = max(stp, best - tro) if d == 1 else min(stp, best + tro)
        j += 1
    return len(t) - 1, (c[len(t) - 1] - e) * d
def minuten(t, o, h, l, c):
    g = t // 60; ix = np.flatnonzero(np.r_[g[1:] != g[:-1], True]); ia = np.r_[0, ix[:-1] + 1]
    M = pd.DataFrame({"t": g[ix] * 60, "o": o[ia], "h": np.maximum.reduceat(h, ia), "l": np.minimum.reduceat(l, ia), "c": c[ix]})
    ny = pd.to_datetime(M.t, unit="s", utc=True).dt.tz_convert("America/New_York"); M["mi"] = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); M["dt"] = ny.dt.strftime("%Y-%m-%d").to_numpy()
    return M
TT = bib.trend_minute("MNQ")
def lauf(ex, M, cfg, rng=None):
    t, o, h, l, c = ex; box, tf, maxT, stopart, ziel, trail, filt = cfg; a, b_ = box; trs, tro = trail; out = []
    for dt, g in M.groupby("dt"):
        bx = g[(g.mi >= a) & (g.mi < b_)]
        if len(bx) < (b_ - a) - 2: continue
        bH, bL = bx.h.max(), bx.l.min(); frei_t = 0; n = 0
        s = g[(g.mi >= b_) & (g.mi < 960)]
        s = s[((s.mi - b_ + 1) % tf) == 0] if tf > 1 else s                   # Schluss der tf-Kerze
        te = int(pd.Timestamp(f"{dt} 16:00", tz="America/New_York").timestamp())
        for r in s.itertuples():
            if n >= maxT: break
            ts = r.t + 60
            if ts < frei_t: continue
            d = 1 if r.c > bH else -1 if r.c < bL else 0
            if d == 0: continue
            if filt and abs(r.tt) < 3: continue
            if rng is not None: d = 1 if rng.random() < 0.5 else -1
            sl_abst = 20.0 if stopart == "20 Pkt" else ((r.c - bL) if d == 1 else (bH - r.c)) + TICK
            if sl_abst > 150 or sl_abst < 2: continue
            tp_abst = 20.0 if ziel == "20 Pkt" else (2 * sl_abst if ziel == "2R" else 0.0)
            i = np.searchsorted(t, ts)
            if i >= len(t) or t[i] - ts > 120 or t[i] >= te: continue
            j, pts = trade(t, o, h, l, c, i, d, sl_abst, tp_abst, float(trs), float(tro), te)
            out.append((dt, pts * 2.0 - 2.48)); frei_t = t[j] + 1; n += 1
    return pd.DataFrame(out, columns=["dt", "usd"])
if __name__ == "__main__":
    z = np.load("nacht/r179_sek.npz"); ex = (z["t"].astype(np.int64), z["o"], z["h"], z["l"], z["c"]); M = minuten(*ex)
    ROLL = {"2026-03-15", "2026-03-16", "2026-03-17", "2026-03-18", "2026-06-15", "2026-06-16", "2026-09-14", "2026-09-15", "2026-09-16"}; M["tt"] = TT.reindex(M.t.to_numpy() + 60).fillna(0).to_numpy(); M = M[~M.dt.isin(ROLL)]
    GRID = list(itertools.product([(570, 585), (555, 570)], (1, 3, 5, 15), (1, 3), ("20 Pkt", "Box"), ("20 Pkt", "2R", "keins"), ((0, 0), (1.5, 1.0), (10, 5), (20, 10)), (False, True)))
    pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
    rows = []
    for k, cfg in enumerate(GRID):
        for zuf in (False, True):
            T = lauf(ex, M, cfg, np.random.default_rng(k) if zuf else None)
            if len(T) < 40: continue
            a = T[T.dt < "2026-06-01"].usd.to_numpy(); b = T[T.dt >= "2026-06-01"].usd.to_numpy()
            rows.append(dict(box=f"{cfg[0][0] // 60}:{cfg[0][0] % 60:02d}", tf=cfg[1], maxT=cfg[2], stop=cfg[3], ziel=cfg[4], trail=f"{cfg[5][0]}/{cfg[5][1]}", staerke=cfg[6], zufall=zuf,
                             n_A=len(a), pf_A=pf(a), usd_A=a.sum(), n_B=len(b), pf_B=pf(b), usd_B=b.sum()))
        if k % 50 == 0: print(k, "/", len(GRID), flush=True)
    R = pd.DataFrame(rows); R.to_pickle("nacht/r192.pkl"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
    R["min"] = R[["pf_A", "pf_B"]].min(axis=1)
    orig = R[(R.box == "9:30") & (R.tf == 15) & (R.maxT == 3) & (R.stop == "20 Pkt") & (R.ziel == "20 Pkt") & (R.trail == "1.5/1.0") & ~R.staerke & ~R.zufall]
    print("\n== ORIGINAL ChatGPT (auf Ticks):"); print(orig.round(2).to_string(index=False))
    for zuf, g in R.groupby("zufall"): print(f"{'Zufall' if zuf else 'Echt  '}: {len(g)} Varianten, PF>1 in beiden {((g.pf_A > 1) & (g.pf_B > 1)).mean():.0%}, beide >=1,3: {((g.pf_A >= 1.3) & (g.pf_B >= 1.3)).sum()}")
    e = R[~R.zufall]
    print("\n== Einfluss jedes Bausteins (Median PF Jun-Sep, echt):")
    for col in ("box", "tf", "maxT", "stop", "ziel", "trail", "staerke"): print(f"  {col:8s}: " + " | ".join(f"{k}: {v:.2f}" for k, v in e.groupby(col).pf_B.median().items()))
    print("\n== Top 20 stabil (echt):"); print(e.sort_values("min", ascending=False).head(20).round(2).to_string(index=False))
