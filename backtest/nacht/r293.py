# Runde 293: KOMPLETTER SITZUNGSPLAN auf ECHTEN TICKS vs. 1m-Kerzen (01-09/2026, Tage mit London+Vormittag+Nachmittag-Ticks).
# Signale aus der unabhaengigen Pine-Umsetzung r252 (L, P, C, B, W, N, I). Jeder Trade zweimal ausgefuehrt:
#  KERZEN = r252/TradingView-Logik (naechste Eroeffnung + 1 Tick, Stop vor Ziel, Ziel bei Beruehrung, flat 16:00)
#  TICKS  = Tick fuer Tick: Einstieg erster Tick ab Eroeffnung der naechsten Minute + 1 Tick, Stop bei erstem Handel auf/durch Stop (Fuellung Stop bzw.
#           schlechterer Tickpreis, -1 Tick Schlupf), Ziel bei Beruehrung (Variante streng: 1 Tick durch), Trailing (N) tickgenau, Schluss erster Tick ab 16:00 -1 Tick.
# KORREKTUR: Tick-Preise werden je Tag um die Back-Adjust-Verschiebung der Kerzen verschoben (sonst Stops/Ziele auf falschem Preisniveau).
# 1 Kontrakt je Trade, ohne Netting (Vergleich je Trade). Plan-Summe mit Standard-Kontrakten L2 P2 sonst 1.
import sys, os; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r252.py").read()
exec(src.split('if os.environ.get("CUT"): pd.to_pickle')[0])
exec("def ausf" + src.split("def ausf")[1].split("NEU = {")[0])
TD = "daten/ticks_MNQ/"
tage_ok = sorted(set(f[:10] for f in os.listdir(TD + "trades_london")) & set(f[:10] for f in os.listdir(TD + "trades")) & set(f[:10] for f in os.listdir(TD + "trades_nachmittag")))
cache = {}
def ticks(dt):
    if dt not in cache:
        x = pd.concat([pd.read_parquet(f"{TD}{o}/{dt}.parquet", columns=["price", "t"]) for o in ("trades_london", "trades", "trades_nachmittag")]).sort_values("t", kind="stable")
        # Kerzen sind rueckwaerts angepasst (back-adjusted), Ticks haben echte Preise -> Verschiebung je Tag aus Kerzen-Schluss minus letztem Tick je Minute
        m = x.t // 60000 * 60; last = x.groupby(m).price.last(); bc = pd.Series(C, index=T).reindex(last.index)
        off = float(np.round((bc - last).median() / TICK) * TICK)
        cache.clear(); cache[dt] = (x.t.to_numpy() // 1000, x.t.to_numpy(), x.price.to_numpy() + off)
    return cache[dt]
def tick_ausf(i, dd, sl, tp, trail, streng):
    j = i + 1
    if j >= N or SES[j] != SES[i]: return None
    dt = DT[j]
    if dt not in tage_ok: return None
    ts, tms, p = ticks(dt)
    t_ende = int(pd.Timestamp(f"{dt} 16:00", tz="America/New_York").timestamp())
    k = np.searchsorted(ts, T[j])
    if k >= len(p) or ts[k] >= t_ende: return None
    e = p[k] + dd * TICK; best = e; akt = False; x = None
    for q in range(k, len(p)):
        if ts[q] >= t_ende: x = p[q] - dd * TICK; break
        pr = p[q]
        if (dd > 0 and pr <= sl) or (dd < 0 and pr >= sl): x = (min(pr, sl) if dd > 0 else max(pr, sl)) - dd * TICK; break
        if not np.isnan(tp) and ((dd > 0 and pr >= tp + streng * TICK) or (dd < 0 and pr <= tp - streng * TICK)): x = tp; break
        if not np.isnan(trail):
            if not akt and (pr - e) * dd >= trail: akt = True
            if akt:
                best = max(best, pr) if dd > 0 else min(best, pr); ns = best - dd * trail
                if (ns - sl) * dd > 0: sl = ns
    if x is None: x = p[-1] - dd * TICK
    return (x - e) * dd * PV - FEE
KT = dict(L=2, P=2, C=1, B=1, W=1, N=1, I=1)
rows = []
for kname, lst in sig.items():
    for s in lst:
        i = s[0]
        if i + 1 >= N or DT[i + 1] not in tage_ok: continue
        b = ausf(*s)
        if b is None: continue
        t1 = tick_ausf(*s, 0); t2 = tick_ausf(*s, 1)
        if t1 is None: continue
        rows.append(dict(k=kname, dt=b[0], min=b[1], dd=b[2], kerze=b[3], tick=t1, tick_streng=t2))
X = pd.DataFrame(rows); X.to_csv("nacht/r293_ticks_vs_kerzen.csv", index=False)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print(f"{len(tage_ok)} Tick-Tage ({tage_ok[0]} bis {tage_ok[-1]}), {len(X)} Trades\n")
print("Baustein |   N | Kerzen PF / Summe     | Ticks PF / Summe      | Ticks streng PF / Summe | gleiches Ergebnis (+-5 $) | Vorzeichen gleich")
for kname in "LPCBWNI":
    g = X[X.k == kname]
    if not len(g): continue
    print(f"   {kname}     | {len(g):3d} | {pf(g.kerze):4.2f} / {g.kerze.sum():+8,.0f} $ | {pf(g.tick):4.2f} / {g.tick.sum():+8,.0f} $ | {pf(g.tick_streng):4.2f} / {g.tick_streng.sum():+8,.0f} $   | {(abs(g.kerze - g.tick) <= 5).mean():5.0%} | {(np.sign(g.kerze) == np.sign(g.tick)).mean():5.0%}")
for col in ("kerze", "tick", "tick_streng"):
    X[col + "_plan"] = X[col] * X.k.map(KT)
print(f"\nPLAN (Standard-Kontrakte, ohne Netting): Kerzen {X.kerze_plan.sum():+,.0f} $ PF {pf(X.kerze_plan):.2f} | Ticks {X.tick_plan.sum():+,.0f} $ PF {pf(X.tick_plan):.2f} | Ticks streng {X.tick_streng_plan.sum():+,.0f} $ PF {pf(X.tick_streng_plan):.2f}")
X["diff"] = X.tick - X.kerze
print("\nGroesste Abweichungen je Trade (Ticks - Kerzen, 1 Kontrakt):")
print(X.reindex(X["diff"].abs().sort_values(ascending=False).index).head(8)[["k", "dt", "min", "dd", "kerze", "tick", "diff"]].round(1).to_string(index=False))
