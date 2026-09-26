# Runde 139: Breite Strategie-Suche auf ECHTEN MNQ-Ticks 2026 (09:14-12:00 NY) + Pakete.
# Lernzeit Jan-Mai, Pruefzeit Jun-Sep (ungesehen), Muenzwurf-Kontrolle (gleiche Einstiege, Zufallsrichtung, gespiegelte Abstaende).
# Familien: ORB-Ausbruch (Box 09:15/09:30, 5/15/30 min, Signal 1/3/5 min, Stop Box/Mitte), ORB-Fehlausbruch (Fade), Initial Balance 09:30-10:30,
# VWAP-Ruecklauf im Trend, Gap-Fade, Vortages-Hoch/-Tief (Sweep-Umkehr und Ausbruch), Overnight-Hoch/-Tief (Sweep-Umkehr), Opening Drive.
# Jede Familie mit Trendfilter aus/>=3 und Ausstiegen 1R/2R/3R, Trailing 10/5, 20/10, 40/20, 2R+Trail 20/10.
# Fuellung: Einstieg erster Tick nach Signal-Kerzenschluss +1 Tick; Stop/Trail erster Tick am Stop -1 Tick; Ziel nur wenn 1 Tick durch.
# Max. 1 Trade je Strategie und Tag, flat 11:59. 1 MNQ, 1,24 $ je Seite.
import sys, glob, itertools, numpy as np, pandas as pd, numba
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
TICK, PV, FEE = 0.25, 2.0, 1.24
ENDE = 719 * 60000

@numba.njit(cache=True)
def sim_tag(tm, px, s_t, s_d, s_sl, s_tp, s_trs, s_tro):
    # Signale einer Strategie an einem Tag (nach Zeit sortiert); immer nur 1 Position; Rueckgabe (t_ein, t_aus, dir, ein, aus, risiko)
    res = []; n = len(tm); i = 0
    for q in range(len(s_t)):
        while i < n and tm[i] <= s_t[q]: i += 1
        if i >= n or tm[i] >= ENDE: break
        d = s_d[q]; e = px[i] + d * TICK; sl = s_sl[q]; tp = s_tp[q]; trs = s_trs[q]; tro = s_tro[q]
        risk = d * (e - sl)
        if risk < 2.0: continue
        if tp > 0 and d * (tp - e) <= TICK: continue
        best = e; aktiv = False; t_e = tm[i]; aus = 0.0; j = i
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
        res.append((t_e, tm[j], d, e, aus, risk)); i = j
    return res

def lade():
    import bib
    d, S, ctx = bib.signale("MNQ"); R, B, r60, tt = bib.filter_minute("MNQ", d, S, ctx)
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["tag"] = ny.dt.strftime("%Y-%m-%d"); d["m"] = ny.dt.hour * 60 + ny.dt.minute; d["tt"] = tt
    import os, markt
    os.environ["ROH"] = "1"; dr = markt.lade("MNQ"); os.environ.pop("ROH")                      # unangepasste Kurse (wie die Ticks) fuer Vortages-/Overnight-Level
    nyr = pd.to_datetime(dr.t, unit="s", utc=True).dt.tz_convert("America/New_York"); dr["tag"] = nyr.dt.strftime("%Y-%m-%d"); dr["m"] = nyr.dt.hour * 60 + nyr.dt.minute
    rth = dr[(dr.m >= 570) & (dr.m < 960)].groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last"))
    tage_liste = sorted(rth.index); vor = {tage_liste[k]: rth.loc[tage_liste[k - 1]] for k in range(1, len(tage_liste))}
    TAGE = []
    for f in sorted(glob.glob("daten/ticks_MNQ/trades/*.parquet")):
        tag = f[-18:-8]
        if tag not in vor: continue
        x = pd.read_parquet(f, columns=["t", "price", "size"])
        ny = pd.to_datetime(x.t, unit="ms", utc=True).dt.tz_convert("America/New_York")
        ms = (((ny.dt.hour * 60 + ny.dt.minute) * 60 + ny.dt.second) * 1000 + (x.t % 1000)).to_numpy(np.int64); px = x.price.to_numpy(float); sz = x["size"].to_numpy(float)
        # Overnight 18:00 Vortag - 09:30 aus 1m-Daten
        on = dr[(dr.tag == tag) & (dr.m < 570)]
        tg = d[d.tag == tag]; trm = tg.m.to_numpy(np.int64); trv = tg.tt.to_numpy(float)
        mi = ms // 60000; g = pd.DataFrame({"m": mi, "p": px, "s": sz}).groupby("m")
        b = pd.DataFrame({"o": g.p.first(), "h": g.p.max(), "l": g.p.min(), "c": g.p.last(), "pv": g.apply(lambda z: (z.p * z.s).sum()), "v": g.s.sum()}).reset_index()
        TAGE.append(dict(tag=tag, ms=ms, px=px, bars=b, trm=trm, trv=trv, vH=vor[tag].H, vL=vor[tag].L, vC=vor[tag].C,
                         onH=on.h.max() if len(on) else np.nan, onL=on.l.min() if len(on) else np.nan))
    return TAGE

def trend_bei(T, m):
    k = np.searchsorted(T["trm"], m, side="right") - 1; return T["trv"][k] if k >= 0 else 0.0

def ziel_trail(e, d, sl, ex):
    r = abs(e - sl)
    if ex[0] == "R": return e + d * ex[1] * r, 0.0, 0.0
    if ex[0] == "T": return 0.0, ex[1], ex[2]
    return e + d * ex[1] * r, ex[2], ex[3]          # "RT": Ziel + Trail

def signale_tag(T, fam, p, ex, tmin):
    b = T["bars"]; m = b.m.to_numpy(); o = b.o.to_numpy(); h = b.h.to_numpy(); l = b.l.to_numpy(); c = b.c.to_numpy(); out = []
    def add(mm, d, sl, tp_fix=None):
        if tmin and d * trend_bei(T, mm) < tmin: return
        e = c[m == mm][0]
        if tp_fix is not None: tp, trs, tro = tp_fix, 0.0, 0.0
        else: tp, trs, tro = ziel_trail(e, d, sl, ex)
        out.append(((mm + 1) * 60000 - 1, d, sl, tp, trs, tro))
    blk = lambda mm, tf: (mm + 1) % tf == 0
    if fam in ("ORB", "ORBFADE", "IB"):
        bs, bl, tf, stopart = p if fam != "IB" else (570, 60, 5, "Mitte")
        inb = (m >= bs) & (m < bs + bl)
        if inb.sum() < bl * 0.8: return out
        H, L = h[inb].max(), l[inb].min(); mid = (H + L) / 2
        nach = np.flatnonzero((m >= bs + bl) & (m < 690))
        if fam in ("ORB", "IB"):
            for k in nach:
                if not blk(m[k], tf): continue
                if c[k] > H: add(m[k], 1, (L - TICK) if stopart == "Box" else mid); break
                if c[k] < L: add(m[k], -1, (H + TICK) if stopart == "Box" else mid); break
        else:
            br = 0; ext = 0.0
            for k in nach:
                if br == 0 and blk(m[k], tf):
                    if c[k] > H: br = 1; ext = h[k]
                    elif c[k] < L: br = -1; ext = l[k]
                    continue
                if br != 0:
                    ext = max(ext, h[k]) if br == 1 else min(ext, l[k])
                    if blk(m[k], tf) and ((br == 1 and c[k] < H) or (br == -1 and c[k] > L)):
                        add(m[k], -br, ext + br * TICK, None if ex[0] != "BOX" else (L if br == 1 else H)); break
    elif fam == "VWAP":
        abst, = p; cpv = np.cumsum(np.where(m >= 570, b.pv.to_numpy(), 0)); cv = np.cumsum(np.where(m >= 570, b.v.to_numpy(), 0)); vw = cpv / np.maximum(cv, 1)
        for k in np.flatnonzero((m >= 600) & (m < 690)):
            tr = trend_bei(T, m[k])
            if tr >= 2 and l[k] <= vw[k] < c[k] and (c[max(0, k - 15):k] > vw[max(0, k - 15):k]).all(): add(m[k], 1, vw[k] - abst); break
            if tr <= -2 and h[k] >= vw[k] > c[k] and (c[max(0, k - 15):k] < vw[max(0, k - 15):k]).all(): add(m[k], -1, vw[k] + abst); break
    elif fam == "GAP":
        thr, = p; k = np.flatnonzero(m == 570)
        if not len(k) or np.isnan(T["vC"]): return out
        k = k[0]; g = o[k] - T["vC"]
        if thr <= abs(g) <= 250:
            d = -int(np.sign(g)); add(570, d, o[k] - d * abs(g), T["vC"] if ex[0] == "R" else None)
    elif fam in ("PDSWEEP", "ONSWEEP", "PDBREAK"):
        tf, = p; HH, LL = (T["vH"], T["vL"]) if fam != "ONSWEEP" else (T["onH"], T["onL"])
        if np.isnan(HH): return out
        oben = unten = False; ext_h = -1e18; ext_l = 1e18
        for k in np.flatnonzero((m >= 570) & (m < 690)):
            ext_h = max(ext_h, h[k]); ext_l = min(ext_l, l[k])
            if fam == "PDBREAK":
                if blk(m[k], tf) and c[k] > HH and o[max(0, k - tf + 1)] <= HH: add(m[k], 1, c[k] - 25.0); break
                if blk(m[k], tf) and c[k] < LL and o[max(0, k - tf + 1)] >= LL: add(m[k], -1, c[k] + 25.0); break
                continue
            if h[k] > HH: oben = True
            if l[k] < LL: unten = True
            if oben and blk(m[k], tf) and c[k] < HH: add(m[k], -1, ext_h + TICK); break
            if unten and blk(m[k], tf) and c[k] > LL: add(m[k], 1, ext_l - TICK); break
    elif fam == "DRIVE":
        mind, = p; k = np.flatnonzero((m >= 570) & (m < 575))
        if len(k) < 4: return out
        oo, cc, hh, ll = o[k[0]], c[k[-1]], h[k].max(), l[k].min()
        if abs(cc - oo) >= mind: d = int(np.sign(cc - oo)); add(574, d, (ll - TICK) if d == 1 else (hh + TICK))
    return out

EXITS = [("R", 1.0), ("R", 2.0), ("R", 3.0), ("T", 10.0, 5.0), ("T", 20.0, 10.0), ("T", 40.0, 20.0), ("RT", 2.0, 20.0, 10.0)]
def strategien():
    L = []
    for bs, bl, tf, st in itertools.product((555, 570), (5, 15, 30), (1, 3, 5), ("Box", "Mitte")):
        for ex in EXITS: L.append(("ORB", (bs, bl, tf, st), ex))
    for bs, bl, tf in itertools.product((555, 570), (15, 30), (1, 3, 5)):
        for ex in [("BOX",), ("R", 1.0), ("R", 2.0), ("T", 20.0, 10.0)]: L.append(("ORBFADE", (bs, bl, tf, "Box"), ex))
    for ex in EXITS: L.append(("IB", (570, 60, 5, "Mitte"), ex))
    for a in (10.0, 20.0, 30.0):
        for ex in EXITS: L.append(("VWAP", (a,), ex))
    for thr in (15.0, 30.0, 60.0):
        for ex in [("R", 1.0), ("T", 20.0, 10.0), ("GAPZIEL",)]: L.append(("GAP", (thr,), ex if ex[0] != "GAPZIEL" else ("R", 0.0)))
    for fam in ("PDSWEEP", "ONSWEEP", "PDBREAK"):
        for tf in (1, 5):
            for ex in EXITS: L.append((fam, (tf,), ex))
    for mind in (15.0, 30.0, 50.0):
        for ex in EXITS: L.append(("DRIVE", (mind,), ex))
    return [(f, p, ex, tmin) for (f, p, ex) in L for tmin in (0, 3)]

TAGE = None
def init():
    global TAGE; TAGE = lade()
def name(s):
    f, p, ex, tmin = s; return f"{f} {p} {ex} T{tmin}"
def eval_(s, zufall=False):
    f, p, ex, tmin = s; rows = []; rng = np.random.default_rng(abs(hash(name(s))) % 2**32)
    for T in TAGE:
        sig = signale_tag(T, f, p, ex, tmin)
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
        for nm, x in (("lern", T[T.tag < "2026-06-01"]), ("pruef", T[T.tag >= "2026-06-01"])):
            u = x.usd.to_numpy(); v = -u[u < 0].sum(); k = ("z_" if z else "") + nm
            out[f"n_{k}"] = len(u); out[f"pf_{k}"] = (u[u > 0].sum() / v) if v > 0 else (np.inf if len(u) else np.nan); out[f"usd_{k}"] = u.sum()
        if not z: out["trades"] = rows
    f, p, ex, tmin = s; out.update(familie=f, param=str(p), exit=str(ex), trend=tmin, name=name(s)); return out

if __name__ == "__main__":
    ST = strategien(); print("Strategien:", len(ST), flush=True)
    with Pool(4, initializer=init) as pool:
        E = pd.DataFrame(pool.map(auswert, ST, chunksize=4))
    E.to_pickle("nacht/r139.pkl"); pd.set_option("display.width", 280); F = lambda v: f"{v:.2f}"
    k = ["familie", "param", "exit", "trend", "n_lern", "pf_lern", "usd_lern", "n_pruef", "pf_pruef", "usd_pruef", "pf_z_lern", "pf_z_pruef"]
    ok = E[(E.n_lern >= 25) & (E.n_pruef >= 15)]
    print(f"\n== Strategien mit genug Trades: {len(ok)} | PF>1 Lernzeit {(ok.pf_lern > 1).mean():.0%} (Muenze {(ok.pf_z_lern > 1).mean():.0%}) | PF>1 Pruefzeit {(ok.pf_pruef > 1).mean():.0%} (Muenze {(ok.pf_z_pruef > 1).mean():.0%})")
    print("== Median PF je Familie (Lernzeit / Pruefzeit / Muenze Pruefzeit):")
    for f_, g in ok.groupby("familie"): print(f"   {f_:8s} n={len(g):4d}  {g.pf_lern.median():.2f} / {g.pf_pruef.median():.2f} / {g.pf_z_pruef.median():.2f}")
    kand = ok[(ok.pf_lern >= 1.3)].sort_values("pf_lern", ascending=False)
    print(f"\n== In der Lernzeit ausgewaehlt (PF >= 1,3): {len(kand)} | davon in der Pruefzeit PF > 1: {(kand.pf_pruef > 1).mean():.0%}, Median PF Pruefzeit {kand.pf_pruef.median():.2f}")
    print(kand.head(30)[k].to_string(index=False, float_format=F))
    # Pakete: je Familie+Parameter die beste Lernzeit-Variante, dann die besten N nach Lernzeit-PF; Paket = Summe der Tages-PnL (je 1 MNQ)
    top = kand.drop_duplicates(["familie", "param"]).head(12)
    alle = sorted({T for T in pd.concat([pd.DataFrame(r, columns=["tag", "usd"]) for r in E.trades if r]).tag})
    for N in (3, 5, 8, 12):
        P = pd.concat([pd.DataFrame(r, columns=["tag", "usd"]) for r in top.head(N).trades]); tu = P.groupby("tag").usd.sum().reindex(alle, fill_value=0)
        for nm, x in (("Lernzeit", tu[tu.index < "2026-06-01"]), ("Pruefzeit", tu[tu.index >= "2026-06-01"])):
            eq = x.cumsum(); u = P[P.tag.isin(x.index)].usd
            print(f"PAKET Top {N:2d} {nm:9s}: Trades {len(u)} PF {u[u > 0].sum() / -u[u < 0].sum():.2f} Netto {u.sum():+,.0f} $ | Tage im Plus {(x[x != 0] > 0).mean():.0%} | maxDD {(eq - eq.cummax()).min():,.0f} $")
    print("\nPaket-Bestandteile:", list(top.name))
