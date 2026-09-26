# Runde 112: restliche nachbildbare Grundpaket-Bots auf beiden Epochen (2021-26 Futures, 2016-21 HistData):
#  MNQ Gap-Fill (Pine: Luecke 09:30 zum 16:00-Schluss, 0,1-0,6 x ATR14, gegen die Luecke, Stop 0,5 x Luecke + 2 Ticks, Ziel = Vortagesschluss,
#  spaetestens 12:00, ruhiger Vortag) und Oel Stretch (Eroeffnung 09:00, Stretch = 10-Tage-Mittel min(H-O, O-L) 09:00-14:30, erster Schluss
#  jenseits O +/- Stretch bis 14:30, Stop an Eroeffnung + 2 Ticks, kein Ziel, raus 14:30, ruhiger Vortag).
import sys, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp, bib
_s = open("nacht/r63.py").read(); exec(_s[_s.index("@numba.njit\ndef sim2"):_s.index("rows = []; SPEICHER")].replace("@numba.njit", "@__import__('numba').njit"))
def tagesfilter(d):
    nm = d.nymin.to_numpy(); g = d[nm < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); r = g.H - g.L
    ruhig = (r == r.rolling(7).min()).shift().fillna(False); atr14 = r.rolling(14).mean().shift()
    vs = d[nm == 959].drop_duplicates("tag").set_index("tag").c.shift(); return ruhig, atr14, vs
def gapfill(m):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); N = len(d); nm = d.nymin.to_numpy(); ruhig, atr14, vs = tagesfilter(d)
    arr = (d.t.to_numpy(np.int64), d.o.to_numpy(), d.h.to_numpy(), d.l.to_numpy(), d.c.to_numpy(), d.nymin.to_numpy(np.int64))
    idx = np.flatnonzero(nm == 570); tag = d.tag.to_numpy()[idx]; o = d.o.to_numpy()[idx]
    v = vs.reindex(tag).to_numpy(); a = atr14.reindex(tag).to_numpy(); rh = ruhig.reindex(tag).fillna(False).to_numpy().astype(bool)
    gap = o - v; rel = np.abs(gap) / a; ok = np.isfinite(rel) & (rel >= 0.1) & (rel <= 0.6) & rh
    j = idx[ok]; dr = -np.sign(gap[ok]).astype(np.int64); sd = 0.5 * np.abs(gap[ok]) + 2 * tick; ziel = np.abs(gap[ok])
    t, o_, h_, l_, c_ = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); res = []
    for q in range(len(j)):
        i = j[q] + 1
        if i >= N or nm[i] != 571: continue
        ein = o_[i] + dr[q] * tick; stop = ein - dr[q] * sd[q]; zp = v[ok][q]; aus = None
        for k in range(i, min(i + 200, N)):
            if nm[k] >= 720: aus = o_[k] - dr[q] * tick; break                        # spaetestens 12:00
            if (dr[q] == 1 and l_[k] <= stop) or (dr[q] == -1 and h_[k] >= stop): aus = (min(o_[k], stop) - tick) if dr[q] == 1 else (max(o_[k], stop) + tick); break
            if (dr[q] == 1 and h_[k] >= zp + tick) or (dr[q] == -1 and l_[k] <= zp - tick): aus = zp; break
        if aus is None: continue
        res.append((t[i], ((aus - ein) * dr[q] * pv - 1.24) / (sd[q] * pv)))
    return pd.DataFrame(res, columns=["t", "R"])
def stretch(m, s0=540, s1=870):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); nm = d.nymin.to_numpy(); ruhig, atr14, vs = tagesfilter(d)
    x = d[(nm >= s0) & (nm < s1)]; g = x.groupby("tag"); O = g.o.first(); H = g.h.max(); L = g.l.min()
    stv = pd.concat([H - O, O - L], axis=1).min(axis=1).rolling(10).mean().shift()
    res = []
    for tg_, gg in x.groupby("tag"):
        if not bool(ruhig.get(tg_, False)) or not np.isfinite(stv.get(tg_, np.nan)): continue
        o0 = gg.o.iloc[0]; s = stv[tg_]; c = gg.c.to_numpy(); h = gg.h.to_numpy(); l = gg.l.to_numpy(); oo = gg.o.to_numpy(); t = gg.t.to_numpy()
        hit = np.flatnonzero((c > o0 + s) | (c < o0 - s))
        if not len(hit) or hit[0] + 1 >= len(c): continue
        i = hit[0]; dr = 1 if c[i] > o0 + s else -1; ein = oo[i + 1] + dr * tick; stop = o0 - dr * 2 * tick if dr == 1 else o0 + 2 * tick
        sd = abs(ein - stop); aus = c[-1] - dr * tick
        for k in range(i + 1, len(c)):
            if (dr == 1 and l[k] <= stop) or (dr == -1 and h[k] >= stop): aus = (min(oo[k], stop) - tick) if dr == 1 else (max(oo[k], stop) + tick); break
        res.append((t[i + 1], ((aus - ein) * dr * pv - 1.24) / (sd * pv)))
    return pd.DataFrame(res, columns=["t", "R"])
for m, per in (("MNQ", "2021-26"), ("MNQD", "2016-21")):
    g = gapfill(m); R = g.R.to_numpy(); y = pd.to_datetime(g.t, unit="s").dt.year.to_numpy()
    print(f"MNQ Gap-Fill {per}: n {len(R)} | PF {scalp.pf(R):.2f} | " + " ".join(f"{yy}:{scalp.pf(R[y == yy]):.2f}" for yy in sorted(set(y))), flush=True)
for m, per in (("MCL", "2021-26"), ("MCLD", "2016-21")):
    g = stretch(m); R = g.R.to_numpy(); y = pd.to_datetime(g.t, unit="s").dt.year.to_numpy()
    print(f"Oel Stretch {per}: n {len(R)} | PF {scalp.pf(R):.2f} | " + " ".join(f"{yy}:{scalp.pf(R[y == yy]):.2f}" for yy in sorted(set(y))), flush=True)
