# Runde 349: ABSORPTIONS-KREUZTEST AUF ALLEN HANDELSZEITEN (Asien, London, NY-Vormittag, NY-Nachmittag), echte MNQ-Ticks 01-09/2026. Charts Min/Tick/Range/Renko, 32 Bedingungs-Sets, Einstieg, Stop, CRV, Richtung, Stunde, Trend, VWAP.
# Runde 349 (Basis r346d): ABSORPTION AUF TICK-, RANGE- UND RENKO-KERZEN "DURCH UND QUER" (Nutzerwunsch; Renko 4/8, Range 4R/8R ... wie in ATAS).
# Range N: neue Kerze, sobald Hoch-Tief > N Ticks. Renko N: Baustein fertig bei N Ticks in Trendrichtung bzw. 2N Ticks Umkehr (klassisch); OHLC/Footprint = Ticks waehrend des Bausteins. Echte NQ-Ticks 09/2025-09/2026, Kosten NQ 0,25 Pkt + Schlupf (MNQ zusaetzlich).
# Kreuz: Tick-Kerze {250..3000} x jede Bedingung an/aus (Farbe, Delta-Divergenz, POC unten, Docht-Delta >=5 %, Bestaetigung) = 32 x Einstieg {E2 Stop ueber Hoch, E3 Markt}
#        x Stop {3, 8, 16 Ticks hinter Tief bzw. POC} x CRV {1, 2, 3, 4}; nachtraeglich gefiltert nach Zeitfenster, Richtung (Long/Short/beide), Tages-VWAP-Seite, 60m-Trend.
# Alle Bedingungen aus = jede Kerze ist ein Signal (beide Richtungen) = Basis/Kontrolle. Lernen erste 2/3 Tage, Test letztes 1/3.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r346c.py").read().split("NT = (")[0])
import markt, bib
d1 = markt.lade("MNQ"); TT = pd.Series(bib.trend_minute("MNQ").reindex(d1.t + 60).fillna(0).to_numpy(), index=(d1.t + 60).to_numpy())   # Trend bekannt zum Minutenschluss
TT = TT[~TT.index.duplicated()]
CHARTS = [("Min", n) for n in (1, 2, 3, 5)] + [("Tick", n) for n in (250, 500, 1000, 2000)] + [("Range", n) for n in (4, 8, 16)] + [("Renko", n) for n in (4, 8, 16)]
BED = ("Farbe", "Delta-Divergenz", "POC", "Docht-Delta", "Bestaetigung")
SETS = [tuple(b for b, on in zip(BED, bits) if not on) for bits in itertools.product((1, 0), repeat=5)]   # Liste der WEGGELASSENEN Bedingungen
def sig_set(K_, ohne):
    O, H, L, C, V, D, poc, du, do = (K_[k] for k in ("O", "H", "L", "C", "V", "D", "poc", "du", "do")); out = []
    for d in (1, -1):
        b = K_["ok"].copy()
        if "Farbe" not in ohne: b &= (C > O) if d == 1 else (C < O)
        if "Delta-Divergenz" not in ohne: b &= (D < 0) if d == 1 else (D > 0)
        if "POC" not in ohne: b &= (poc < np.minimum(O, C)) if d == 1 else (poc > np.maximum(O, C))
        if "Docht-Delta" not in ohne: b &= ((du <= -0.05 * V) & (du < 0)) if d == 1 else ((do >= 0.05 * V) & (do > 0))
        ks = np.flatnonzero(b[:-1]); ks = ks[K_["ok"][ks + 1]]
        if "Bestaetigung" not in ohne: ks = ks[(C[ks + 1] > C[ks]) if d == 1 else (C[ks + 1] < C[ks])]
        out += [(int(k), d) for k in ks]
    return sorted(out)
def auftr(K_, sigs, art, st):
    t_s = np.array([K_["ende"][k + 1] for k, _ in sigs], np.int64); dr = np.array([d for _, d in sigs], np.int64); n = len(K_["O"])
    g = np.array([K_["ende"][min(k + 4, n - 1)] - K_["ende"][k + 1] + 1 for k, _ in sigs], np.int64)
    if art == 1:
        lvl = np.array([(K_["H"][k + 1] + TK) if d == 1 else (K_["L"][k + 1] - TK) for k, d in sigs]); sl = np.array([(K_["L"][k] - st * TK) if d == 1 else (K_["H"][k] + st * TK) for k, d in sigs])
    else:
        lvl = np.full(len(sigs), np.nan); sl = np.array([K_["poc"][k] - d * st * TK for k, d in sigs])
    return t_s, dr, lvl, sl, g
@numba.njit
def handel2(ts, px, t_sig, dr, art, lvl, sl, rr, gueltig, t_ende):
    res = np.empty(len(t_sig)); ti = np.empty(len(t_sig), np.int64); ri = np.empty(len(t_sig), np.int64); k = 0; frei = 0
    for q in range(len(t_sig)):
        if t_sig[q] < frei or t_sig[q] >= t_ende: continue
        a = np.searchsorted(ts, t_sig[q]); d = dr[q]; e = np.nan; m = a
        while m < len(ts) and ts[m] < t_sig[q] + gueltig[q]:
            p = px[m]
            if art == 2: e = p + d * TK; break
            if (d == 1 and p >= lvl[q]) or (d == -1 and p <= lvl[q]): e = max(p, lvl[q]) + TK if d == 1 else min(p, lvl[q]) - TK; break
            m += 1
        if np.isnan(e): continue
        risk = (e - sl[q]) * d
        if risk < 2 * TK: continue
        zl = e + d * rr * risk; x = np.nan; m += 1
        while m < len(ts):
            p = px[m]
            if (d == 1 and p <= sl[q]) or (d == -1 and p >= sl[q]): x = (min(p, sl[q]) if d == 1 else max(p, sl[q])) - d * TK; break
            if (d == 1 and p >= zl + TK) or (d == -1 and p <= zl - TK): x = zl; break
            m += 1
        if np.isnan(x): x = px[len(px) - 1] - d * TK; m = len(ts) - 1
        res[k] = (x - e) * d; ti[k] = t_sig[q]; ri[k] = q; frei = ts[min(m, len(ts) - 1)] + 1; k += 1
    return res[:k], ti[:k], ri[:k]
@numba.njit
def ci_range(px, n):
    ci = np.empty(len(px), np.int64); b = 0; hi = px[0]; lo = px[0]
    for i in range(len(px)):
        p = px[i]
        if max(hi, p) - min(lo, p) > n * TK + 1e-9: b += 1; hi = p; lo = p
        else: hi = max(hi, p); lo = min(lo, p)
        ci[i] = b
    return ci
@numba.njit
def ci_renko(px, n):
    ci = np.empty(len(px), np.int64); b = 0; base = px[0]; rich = 0; br = n * TK
    for i in range(len(px)):
        p = px[i]; ci[i] = b
        if rich >= 0 and p >= base + br - 1e-9: base = base + br * np.floor((p - base) / br + 1e-9); rich = 1; b += 1
        elif rich <= 0 and p <= base - br + 1e-9: base = base - br * np.floor((base - p) / br + 1e-9); rich = -1; b += 1
        elif rich == 1 and p <= base - 2 * br + 1e-9: base = base - br * np.floor((base - p) / br + 1e-9); rich = -1; b += 1
        elif rich == -1 and p >= base + 2 * br - 1e-9: base = base + br * np.floor((p - base) / br + 1e-9); rich = 1; b += 1
    return ci
def kerzen_ci(x, ci):
    t = x.t.to_numpy(np.int64); p = x.price.to_numpy(); z = x["size"].to_numpy(); sg = np.where(x.side.to_numpy() == "B", 1, -1)
    nC = int(ci[-1]) + 1; pmin = p.min(); li = np.round((p - pmin) / TK).astype(np.int64); K = int(li.max()) + 1
    vol = np.bincount(ci * K + li, z, nC * K).reshape(nC, K); dl = np.bincount(ci * K + li, z * sg, nC * K).reshape(nC, K)
    first = np.searchsorted(ci, np.arange(nC)); last = np.r_[first[1:], len(ci)] - 1; ok = (first <= last); ok[-1] = False
    first = np.minimum(first, len(p) - 1); last = np.maximum(last, first)
    O, Cc = p[first], p[last]; H = np.maximum.reduceat(p, first); L = np.minimum.reduceat(p, first)
    lev = pmin + np.arange(K) * TK; poc = lev[vol.argmax(1)]; V = vol.sum(1); D = dl.sum(1); bo, bu = np.maximum(O, Cc), np.minimum(O, Cc)
    du = (dl * (lev[None, :] < bu[:, None])).sum(1); do = (dl * (lev[None, :] > bo[:, None])).sum(1)
    return dict(O=O, H=H, L=L, C=Cc, V=V, D=D, poc=poc, du=du, do=do, ok=ok & (V > 0), ende=t[last] + 1, start=t[first]), t, p

from footprint import kerzen_ci, kerzen_t, kerzen          # speicherarm, identische Werte (geprueft)
# ---------------- Sitzung waehlen (Argument): asien 18-24, london 00-09:14, nyam 09:30-12:00, nypm 12:00-16:00 (NY-Zeit)
SITZ = {"asien": ("trades_asien", 18 * 60, 24 * 60), "london": ("trades_london", 0, 9 * 60 + 14), "nyam": ("trades", 9 * 60 + 30, 12 * 60), "nypm": ("trades_nachmittag", 12 * 60, 16 * 60)}
sn = sys.argv[1]; ordner, m0, m1 = SITZ[sn]
FILES = sorted(glob.glob(f"daten/ticks_MNQ/{ordner}/*.parquet")); TAGE = [os.path.basename(f)[:10] for f in FILES]
if sn == "nyam": FILES, TAGE = [f for f, t in zip(FILES, TAGE) if t >= "2026-01-01"], [t for t in TAGE if t >= "2026-01-01"]   # gleicher Zeitraum wie die anderen Sitzungen
if os.environ.get("TEST"): TAGE, FILES = TAGE[50:52], FILES[50:52]
NL = int(len(TAGE) * 2 / 3); ST = (3, 8, 16); RR = (1.0, 2.0, 3.0, 4.0); KOM_NQ, KOM_MNQ = 0.25, 1.24; NH = int(np.ceil((m1 - m0) / 60))
ACC = np.zeros((len(CHARTS), len(SETS), 2, 3, 4, 2, NH, 3, 3, 2, 7))   # ... Richtung, Stunde der Sitzung, Trend, VWAP, Periode, Stat
def kerzen_min(x, N, t0_):
    t = x.t.to_numpy(np.int64); ci = (t - t0_) // int(N * 60000); ci = np.maximum(ci, 0); ci = ci - ci.min()
    K_, ts, px = kerzen_ci(x, ci); K_["ende"] = t0_ + (ci.min() + np.arange(len(K_["O"])) + 1) * int(N * 60000); return K_, ts, px
t0 = time.time(); ntage = 0
for tix, (tag, f) in enumerate(zip(TAGE, FILES)):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    ts0 = int(pd.Timestamp(f"{tag} 00:00", tz="America/New_York").tz_convert("UTC").value // 1_000_000) + m0 * 60000
    ts1 = ts0 + (m1 - m0) * 60000
    x = x[(x.t >= ts0) & (x.t < ts1)].reset_index(drop=True)
    if len(x) < 2000: continue
    ntage += 1; t_ein_ende = ts1 - 10 * 60000
    tsx = x.t.to_numpy(np.int64); pxx = x.price.to_numpy(); zx = x["size"].to_numpy()
    vw = np.cumsum(pxx * zx) / np.maximum(np.cumsum(zx), 1)
    for ci_i, (typ, N) in enumerate(CHARTS):
        pxa = pxx
        if typ == "Min": K_, ts, px = kerzen_min(x, N, ts0)
        else:
            ci = (np.arange(len(pxa)) // N) if typ == "Tick" else (ci_range(pxa, N) if typ == "Range" else ci_renko(pxa, N))
            K_, ts, px = kerzen_ci(x, ci)
            if typ == "Tick": K_["ok"][-1] = (len(pxa) % N) == 0
        for si, ohne in enumerate(SETS):
            sigs = [(k, d) for k, d in sig_set(K_, ohne) if k + 1 < len(K_["O"])]
            if not sigs: continue
            for art in (1, 2):
                for st in (3, 8, 16):
                    a_ = auftr(K_, sigs, art, st)
                    for rr in (1.0, 2.0, 3.0, 4.0):
                        r_, tsig, ri = handel2(ts, px, a_[0], a_[1], art, a_[2], a_[3], rr, a_[4], t_ein_ende)
                        if not len(r_): continue
                        j = np.maximum(np.searchsorted(tsx, tsig) - 1, 0); vside = np.sign(pxx[j] - vw[j]).astype(np.int64)
                        tr = TT.reindex((tsig // 60000) * 60).fillna(0).to_numpy(); trc = (np.sign(tr) * (np.abs(tr) >= 3)).astype(np.int64)
                        dd = a_[1][ri]; di = (dd == -1).astype(np.int64); hi = np.minimum((tsig - ts0) // 3600000, NH - 1); ta = dd * trc + 1; va = dd * vside + 1
                        flat = (((di * NH + hi) * 3 + ta) * 3 + va) * 2 + (0 if tix < NL else 1)
                        sub = ACC[ci_i, si, art - 1, ST.index(st), RR.index(rr)].reshape(-1, 7)
                        vn, vm = r_ - KOM_NQ, r_ - KOM_MNQ
                        for col, val in enumerate((np.ones_like(r_), r_, np.maximum(vn, 0), np.maximum(-vn, 0), np.maximum(vm, 0), np.maximum(-vm, 0), (vm > 0).astype(float))):
                            np.add.at(sub[:, col], flat, val)
    if tix % 10 == 0: print(sn, tag, f"{time.time() - t0:.0f}s", flush=True)
np.savez_compressed(f"nacht/r349_acc_{sn}.npz" if not os.environ.get("TEST") else f"/tmp/claude-0/r349_test_{sn}.npz", ACC=ACC, charts=np.array([f"{t} {n}" for t, n in CHARTS]),
                    sets=np.array(["|".join(o) for o in SETS]), ntage=ntage, NL=NL, m0=m0, NH=NH, tage=np.array(TAGE))
print("fertig", sn, int(ACC[..., 0].sum()), "Trades,", ntage, "Tage", flush=True)
