# Speicherarme Footprint-Kerzen (gleiche Ergebnisse wie die dichten Versionen in r346/r346c/r346d, aber ohne Kerzen x Preisstufen-Matrix).
import numpy as np, pandas as pd
TK = 0.25
def _fp(t, p, z, sg, ci):
    nC = int(ci[-1]) + 1; pmin = p.min(); li = np.round((p - pmin) / TK).astype(np.int64); K = int(li.max()) + 1
    key = ci * K + li; uk, inv = np.unique(key, return_inverse=True)
    vol = np.bincount(inv, z, len(uk)); dl = np.bincount(inv, z * sg, len(uk)); kc = uk // K; kl = uk % K; lev = pmin + kl * TK
    first = np.searchsorted(ci, np.arange(nC)); last = np.r_[first[1:], len(ci)] - 1; ok = first <= last
    f2 = np.minimum(first, len(p) - 1); l2 = np.maximum(last, 0)
    O, Cc = p[f2], p[l2]
    H = np.full(nC, np.nan); L = np.full(nC, np.nan); np.fmax.at(H, ci, p); np.fmin.at(L, ci, p)
    V = np.bincount(kc, vol, nC); D = np.bincount(kc, dl, nC)
    o = np.lexsort((-kl, vol, kc))                                   # je Kerze: groesstes Volumen zuletzt (bei Gleichstand niedrigste Stufe wie argmax)
    letzte = np.r_[kc[o][1:] != kc[o][:-1], True]; poc = np.full(nC, np.nan); poc[kc[o][letzte]] = lev[o][letzte]
    bo, bu = np.maximum(O, Cc), np.minimum(O, Cc)
    du = np.bincount(kc, dl * (lev < bu[kc]), nC); do = np.bincount(kc, dl * (lev > bo[kc]), nC)
    return dict(O=O, H=H, L=L, C=Cc, V=V, D=D, poc=poc, du=du, do=do), first, last, ok
def kerzen_ci(x, ci):
    t = x.t.to_numpy(np.int64); p = x.price.to_numpy(); z = x["size"].to_numpy().astype(float); sg = np.where(x.side.to_numpy() == "B", 1, -1)
    K_, first, last, ok = _fp(t, p, z, sg, ci); ok = ok.copy(); ok[-1] = False
    first = np.minimum(first, len(p) - 1); last = np.maximum(last, first)
    K_.update(ok=ok & (K_["V"] > 0), ende=t[last] + 1, start=t[first]); return K_, t, p
def kerzen_t(x, N):
    t = x.t.to_numpy(np.int64); p = x.price.to_numpy(); z = x["size"].to_numpy().astype(float); sg = np.where(x.side.to_numpy() == "B", 1, -1)
    ci = np.arange(len(t)) // N; K_, first, last, ok = _fp(t, p, z, sg, ci)
    K_.update(ok=(last - first + 1) == N, ende=t[last] + 1, start=t[first]); return K_, t, p
def kerzen(x, N, t930):
    t = x.t.to_numpy(np.int64); m = t >= t930; t = t[m]; p = x.price.to_numpy()[m]; z = x["size"].to_numpy()[m].astype(float); sg = np.where(x.side.to_numpy()[m] == "B", 1, -1)
    ci = (t - t930) // int(N * 60000); K_, first, last, ok = _fp(t, p, z, sg, ci); nC = len(K_["O"])
    K_.update(ok=ok & (K_["V"] > 0), ende=t930 + (np.arange(nC) + 1) * int(N * 60000)); return K_, t, p
