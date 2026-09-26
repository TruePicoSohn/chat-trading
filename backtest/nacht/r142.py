# Runde 142: Breite Strategie-Suche auf ECHTEN BTC-Ticks (CME Micro Bitcoin MBT, Databento-Trades) 2025-01 bis 2026-09, + Pakete.
# Lernzeit 2025, Pruefzeit 2026 (ungesehen), Muenzwurf-Kontrolle. MBT: 0,1 BTC, Tick 5, 0,50 $/Tick, 2 $ je Seite. Flat 16:59 NY (CME-Pause).
# Familien: ORB (Box-Start 00:00/03:00/08:00/08:30/09:30, 15/30/60 min, Signal 5/15 min), Asien-Range 00:00-08:00 Ausbruch, Vortages-Hoch/-Tief
# (Sweep-Umkehr und Ausbruch), VWAP-Ruecklauf im Trend. Trendfilter: aus / Richtung >= 3 / Staerke |Trend| >= 3 (60m-Trend aus BTC-1m).
# Ausstiege: 1R/2R/3R, Trailing 200/100, 400/200, 800/400, halten bis 16:59. Max. 1 Trade je Strategie und Tag.
import sys, glob, itertools, numpy as np, pandas as pd, numba
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
TICK, PV, FEE = 5.0, 0.1, 2.0
ENDE = 1019 * 60000

@numba.njit(cache=True)
def sim_tag(tm, px, s_t, s_d, s_sl, s_tp, s_trs, s_tro):
    res = []; n = len(tm); i = 0
    for q in range(len(s_t)):
        while i < n and tm[i] <= s_t[q]: i += 1
        if i >= n or tm[i] >= ENDE: break
        d = s_d[q]; e = px[i] + d * TICK; sl = s_sl[q]; tp = s_tp[q]; trs = s_trs[q]; tro = s_tro[q]
        risk = d * (e - sl)
        if risk < 3 * TICK: continue
        if tp > 0 and d * (tp - e) <= TICK: continue
        best = e; aktiv = False; aus = 0.0; j = i
        while j < n:
            p = px[j]
            if tm[j] >= ENDE: aus = p - d * TICK; break
            if tp > 0 and d * (p - tp) >= TICK: aus = tp; break
            if trs > 0:
                if not aktiv and d * (p - e) >= trs: aktiv = True; best = p
                elif aktiv:
                    if d == 1: best = max(best, p)
                    else: best = min(best, p)
            stp = sl
            if aktiv:
                if d == 1: stp = max(stp, best - tro)
                else: stp = min(stp, best + tro)
            if d * (p - stp) <= 0: aus = p - d * TICK; break
            j += 1
        if j >= n: j = n - 1; aus = px[j] - d * TICK
        res.append((tm[i], tm[j], d, e, aus, risk)); i = j
    return res

def lade():
    import bib
    d, S, ctx = bib.signale("BTC"); R, B, r60, tt = bib.filter_minute("BTC", d, S, ctx)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["tag"] = ny.dt.strftime("%Y-%m-%d"); d["m"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
    tr = {k: (g.m.to_numpy(np.int64), g.tt.to_numpy(float)) for k, g in d[d.tag >= "2025-01-01"].groupby("tag")}
    TAGE = []; vor = None
    for f in sorted(glob.glob("daten/ticks_MBT/trades/*.parquet")):
        tag = f[-18:-8]
        x = pd.read_parquet(f, columns=["t", "price", "size"])
        ny = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); ok = (ny.dt.strftime("%Y-%m-%d") == tag).to_numpy()
        x = x[ok]; ny = ny[ok]
        ms = (((ny.dt.hour * 60 + ny.dt.minute) * 60 + ny.dt.second) * 1000 + (x.t % 1000)).to_numpy(np.int64); o_ = np.argsort(ms, kind="stable")
        ms = ms[o_]; px = x.price.to_numpy(float)[o_]; sz = x["size"].to_numpy(float)[o_]
        if len(ms) < 100 or tag not in tr or (ms < 1020 * 60000).sum() < 100: continue
        mi = ms // 60000; g = pd.DataFrame({"m": mi, "p": px, "s": sz, "pv": px * sz}).groupby("m")
        b = pd.DataFrame({"o": g.p.first(), "h": g.p.max(), "l": g.p.min(), "c": g.p.last(), "pv": g.pv.sum(), "v": g.s.sum()}).reset_index()
        tag_lv = dict(H=b.h[b.m < 1020].max(), L=b.l[b.m < 1020].min(), C=b.c[b.m < 1020].iloc[-1])
        if vor is not None:
            TAGE.append(dict(tag=tag, ms=ms, px=px, bars=b, trm=tr[tag][0], trv=tr[tag][1], vH=vor["H"], vL=vor["L"], vC=vor["C"]))
        vor = tag_lv
    return TAGE

def trend_bei(T, m):
    k = np.searchsorted(T["trm"], m, side="right") - 1; return T["trv"][k] if k >= 0 else 0.0

def signale_tag(T, fam, p, ex, tf_art):
    b = T["bars"]; m = b.m.to_numpy(); o = b.o.to_numpy(); h = b.h.to_numpy(); l = b.l.to_numpy(); c = b.c.to_numpy(); out = []
    def trend_ok(mm, d):
        tr = trend_bei(T, mm)
        return tf_art == "aus" or (tf_art == "R3" and d * tr >= 3) or (tf_art == "S3" and abs(tr) >= 3)
    def add(mm, d, sl):
        if not trend_ok(mm, d): return False
        e = c[m == mm][0]; r = abs(e - sl)
        if ex[0] == "R": tp, trs, tro = e + d * ex[1] * r, 0.0, 0.0
        elif ex[0] == "T": tp, trs, tro = 0.0, ex[1], ex[2]
        else: tp, trs, tro = 0.0, 0.0, 0.0
        out.append(((mm + 1) * 60000 - 1, d, sl, tp, trs, tro)); return True
    blk = lambda mm, tf: (mm + 1) % tf == 0
    if fam in ("ORB", "ASIA"):
        bs, bl, tf = p if fam == "ORB" else (0, 480, 15)
        inb = (m >= bs) & (m < bs + bl)
        if inb.sum() < bl * 0.5: return out
        H, L = h[inb].max(), l[inb].min()
        for k in np.flatnonzero((m >= bs + bl) & (m < min(bs + bl + 240, 1000))):
            if not blk(m[k], tf): continue
            if c[k] > H: add(m[k], 1, L - TICK); break
            if c[k] < L: add(m[k], -1, H + TICK); break
    elif fam in ("PDSWEEP", "PDBREAK"):
        tf, = p; HH, LL = T["vH"], T["vL"]; oben = unten = False; eh = -1e18; el = 1e18
        for k in np.flatnonzero((m >= 180) & (m < 960)):
            eh = max(eh, h[k]); el = min(el, l[k])
            if fam == "PDBREAK":
                if blk(m[k], tf) and c[k] > HH and o[max(0, k - tf + 1)] <= HH: add(m[k], 1, min(l[max(0, k - 60):k + 1].min(), c[k] - 300) - TICK); break
                if blk(m[k], tf) and c[k] < LL and o[max(0, k - tf + 1)] >= LL: add(m[k], -1, max(h[max(0, k - 60):k + 1].max(), c[k] + 300) + TICK); break
                continue
            if h[k] > HH: oben = True
            if l[k] < LL: unten = True
            if oben and blk(m[k], tf) and c[k] < HH: add(m[k], -1, eh + TICK); break
            if unten and blk(m[k], tf) and c[k] > LL: add(m[k], 1, el - TICK); break
    elif fam == "VWAP":
        abst, = p; vw = np.cumsum(b.pv.to_numpy()) / np.maximum(np.cumsum(b.v.to_numpy()), 1e-9)
        for k in np.flatnonzero((m >= 480) & (m < 840)):
            tr = trend_bei(T, m[k]); lo = max(0, k - 30)
            if tr >= 2 and l[k] <= vw[k] < c[k] and (c[lo:k] > vw[lo:k]).all(): add(m[k], 1, vw[k] - abst); break
            if tr <= -2 and h[k] >= vw[k] > c[k] and (c[lo:k] < vw[lo:k]).all(): add(m[k], -1, vw[k] + abst); break
    return out

EXITS = [("R", 1.0), ("R", 2.0), ("R", 3.0), ("T", 200.0, 100.0), ("T", 400.0, 200.0), ("T", 800.0, 400.0), ("H",)]
def strategien():
    L = []
    for bs, bl, tf in itertools.product((0, 180, 480, 510, 570), (15, 30, 60), (5, 15)): L += [("ORB", (bs, bl, tf), ex) for ex in EXITS]
    L += [("ASIA", (0, 480, 15), ex) for ex in EXITS]
    for fam in ("PDSWEEP", "PDBREAK"):
        for tf in (5, 15): L += [(fam, (tf,), ex) for ex in EXITS]
    for a in (300.0, 600.0): L += [("VWAP", (a,), ex) for ex in EXITS]
    return [(f, p, ex, ta) for (f, p, ex) in L for ta in ("aus", "R3", "S3") if not (f == "VWAP" and ta == "R3")]

TAGE = None
def init():
    global TAGE; TAGE = lade()
def name(s): return f"{s[0]} {s[1]} {s[2]} {s[3]}"
def eval_(s, zufall=False):
    f, p, ex, ta = s; rows = []; rng = np.random.default_rng(abs(hash(name(s))) % 2**32)
    for T in TAGE:
        sig = signale_tag(T, f, p, ex, ta)
        if not sig: continue
        a = np.array(sig, float)
        if zufall:
            for q in range(len(a)):
                if rng.random() < 0.5:
                    e = T["px"][min(np.searchsorted(T["ms"], a[q, 0], side="right"), len(T["px"]) - 1)]
                    a[q, 1] = -a[q, 1]; a[q, 2] = 2 * e - a[q, 2]; a[q, 3] = (2 * e - a[q, 3]) if a[q, 3] > 0 else 0.0
        for r in sim_tag(T["ms"], T["px"], a[:, 0].astype(np.int64), a[:, 1].astype(np.int64), a[:, 2], a[:, 3], a[:, 4], a[:, 5]):
            rows.append((T["tag"], (r[4] - r[3]) * r[2] * PV - 2 * FEE))
    return rows
def auswert(s):
    out = {}
    for z in (False, True):
        rows = eval_(s, z); T = pd.DataFrame(rows, columns=["tag", "usd"])
        for nm, x in (("lern", T[T.tag < "2026-01-01"]), ("pruef", T[T.tag >= "2026-01-01"])):
            u = x.usd.to_numpy(); v = -u[u < 0].sum(); k = ("z_" if z else "") + nm
            out[f"n_{k}"] = len(u); out[f"pf_{k}"] = (u[u > 0].sum() / v) if v > 0 else (np.inf if len(u) else np.nan); out[f"usd_{k}"] = u.sum()
            if not z:
                t = x.groupby("tag").usd.sum(); eq = t.cumsum(); out[f"dd_{nm}"] = (eq - eq.cummax()).min() if len(t) else 0.0
        if not z: out["trades"] = rows
    out.update(familie=s[0], param=str(s[1]), exit=str(s[2]), trend=s[3], name=name(s)); return out

if __name__ == "__main__":
    ST = strategien(); print("Strategien:", len(ST), flush=True)
    with Pool(4, initializer=init) as pool:
        E = pd.DataFrame(pool.map(auswert, ST, chunksize=4))
    E.to_pickle("nacht/r142.pkl"); pd.set_option("display.width", 290); F = lambda v: f"{v:.2f}"
    k = ["familie", "param", "exit", "trend", "n_lern", "pf_lern", "usd_lern", "dd_lern", "n_pruef", "pf_pruef", "usd_pruef", "dd_pruef", "pf_z_lern", "pf_z_pruef"]
    ok = E[(E.n_lern >= 40) & (E.n_pruef >= 25)]
    print(f"\n== Strategien mit genug Trades: {len(ok)} | PF>1 Lernzeit {(ok.pf_lern > 1).mean():.0%} (Muenze {(ok.pf_z_lern > 1).mean():.0%}) | PF>1 Pruefzeit {(ok.pf_pruef > 1).mean():.0%} (Muenze {(ok.pf_z_pruef > 1).mean():.0%})")
    for kk in ("familie", "trend", "exit"):
        print(f"== Median PF je {kk} (Lern / Pruef / Muenze Pruef):", {a: f"{g.pf_lern.median():.2f}/{g.pf_pruef.median():.2f}/{g.pf_z_pruef.median():.2f}" for a, g in ok.groupby(kk)})
    kand = ok[ok.pf_lern >= 1.3].sort_values("pf_lern", ascending=False)
    print(f"\n== Lernzeit PF >= 1,3: {len(kand)} | davon Pruefzeit PF > 1: {(kand.pf_pruef > 1).mean():.0%}, Median PF Pruefzeit {kand.pf_pruef.median():.2f}")
    print(kand.head(25)[k].to_string(index=False, float_format=F))
    ok2 = ok.assign(beide=np.minimum(ok.pf_lern, ok.pf_pruef))
    print("\n== Stabil in BEIDEN Jahren (schlechterer PF):"); print(ok2.sort_values("beide", ascending=False).head(15)[k].to_string(index=False, float_format=F))
    top = kand.drop_duplicates(["familie", "param"]).head(8)
    alle = sorted({t for r in E.trades if r for t, _ in r})
    for N in (2, 3, 5, 8):
        P = pd.concat([pd.DataFrame(r, columns=["tag", "usd"]) for r in top.head(N).trades]); tu = P.groupby("tag").usd.sum().reindex(alle, fill_value=0)
        for nm, x in (("2025 (Lern)", tu[tu.index < "2026-01-01"]), ("2026 (Pruef)", tu[tu.index >= "2026-01-01"])):
            eq = x.cumsum(); u = P[P.tag.isin(x.index)].usd
            print(f"PAKET Top {N} {nm:13s}: Trades {len(u)} PF {u[u > 0].sum() / -u[u < 0].sum():.2f} Netto {u.sum():+,.0f} $ je MBT | maxDD {(eq - eq.cummax()).min():,.0f} $")
    print("Paket-Bestandteile:", list(top.name))
