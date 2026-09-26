# Runde 150: EIGENE Strategien von Grund auf (keine Bibliothek). Hypothesen ueber Marktverhalten, je wenige Parameter, VORHER festgelegt.
# Auswahl NUR auf A (09/2021-2023), Pruefung B (2024-2025), Endpruefung C (2026). Gegenprobe: gleiche Regeln auf ES (MES-Werte).
# Kontrolle: Muenzwurf-Richtung. Ausfuehrung 1m-Kerzen: Einstieg naechste Eroeffnung +1 Tick, Stop zuerst, Ziel 1 Tick durch, flat 16:10 NY.
# H1 Intraday-Momentum: Richtung der ersten 30 Min (opt. + Nacht) -> Einstieg 15:00/15:30, raus 15:59.
# H2 Nacht-Range-Ausbruch: Hoch/Tief 18:00-09:30, erster 5m-Schluss ausserhalb ab 09:45/10:00 -> mitgehen.
# H3 Gap-Fade: Eroeffnungsluecke zum Vortag 16:00 in Band x ATR -> gegen die Luecke, Ziel = Luecke geschlossen.
# H4 Gap-and-Go: grosse Luecke, erste 15 Min bestaetigen -> mit der Luecke.
# H5 Nachmittag: Tagesbewegung 09:30-14:30 > x ATR -> Fortsetzung oder Umkehr bis 15:59.
# H6 Vortages-Schlusslage: Vortag schloss im oberen/unteren 20 % -> Fortsetzung oder Umkehr, 09:35-15:59.
# H7 NQ/ES-Bestaetigung: 30m-ORB-Ausbruch auf NQ nur, wenn ES auch ausserhalb seiner Range (bzw. Fade, wenn ES NICHT bestaetigt).
# H8 Enge erste Stunde: Range 09:30-10:30 < x ATR -> Ausbruch der Stunden-Range.
# H9 Monatswechsel: Long an letzten 1 / ersten 3 Handelstagen, 09:35-15:59.
# H10 VWAP-Dehnung: 11:00-14:00 Kurs > k ATR von VWAP entfernt und Tag ruhig -> zurueck zum VWAP.
import sys, itertools, numpy as np, pandas as pd, numba
sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt
SP = {"MNQ": (0.25, 2.0, 2.48), "ES": (0.25, 5.0, 2.48)}
def S_(hhmm): h, m = divmod(hhmm, 100); return ((h * 60 + m) - 1080) % 1440      # Sitzungsminute ab 18:00
FLAT = S_(1610)

@numba.njit(cache=True)
def sim(t, o, h, l, c, sm, day, sj, sdr, sst, szd, sex, tick, pv, fee):
    N = len(t); res = np.full((len(sj), 2), np.nan); frei = -1
    for q in range(len(sj)):
        i = sj[q] + 1
        if i >= N or i <= frei or day[i] != day[sj[q]] or sm[i] >= sex[q]: continue
        d = sdr[q]; e = o[i] + d * tick; stp = e - d * sst[q]; zd = szd[q]; tp = e + d * zd; m = i; aus = np.nan
        while m < N:
            if day[m] != day[i] or sm[m] >= sex[q]: aus = o[m] - d * tick if day[m] == day[i] else c[m - 1] - d * tick; break
            if d == 1 and l[m] <= stp: aus = min(o[m], stp) - tick; break
            if d == -1 and h[m] >= stp: aus = max(o[m], stp) + tick; break
            if zd > 0 and ((d == 1 and h[m] >= tp + tick) or (d == -1 and l[m] <= tp - tick)): aus = tp; break
            m += 1
        if np.isnan(aus): break
        res[q, 0] = (aus - e) * d * pv - fee; res[q, 1] = t[i]; frei = m
    return res

def tagesdaten(m):
    d = markt.lade(m).reset_index(drop=True); d["sm"] = (d.nymin - 1080) % 1440
    d["day"] = pd.factorize(d.tag)[0]; return d

def signale(d, es=None):
    sm = d.sm.to_numpy(); o, h, l, c, v = (d[x].to_numpy() for x in "ohlcv"); day = d.day.to_numpy(); N = len(d)
    rth = (sm >= S_(930)) & (sm < S_(1600))
    g = d[rth].groupby("day"); R = pd.DataFrame({"H": g.h.max(), "L": g.l.min(), "C": g.c.last()})
    R["atr"] = (R.H - R.L).rolling(14).mean().shift(); R["vC"] = R.C.shift(); R["vH"] = R.H.shift(); R["vL"] = R.L.shift()
    on = d[sm < S_(930)].groupby("day"); R["onH"] = on.h.max(); R["onL"] = on.l.min()
    idx = {}   # (day, sm) -> Zeile
    first = pd.Series(np.arange(N)).groupby(day).first().to_numpy(); starts = dict(zip(np.unique(day), first))
    def at(dy, t):   # Index der ersten Kerze mit sm >= t am Tag dy (oder -1)
        a = starts[dy]; b = starts.get(dy + 1, N); k = a + np.searchsorted(sm[a:b], t)
        return k if k < b else -1
    tp = (h + l + c) / 3; cv = pd.Series(np.where(rth, tp * v, 0)).groupby(day).cumsum().to_numpy(); vv = pd.Series(np.where(rth, v, 0)).groupby(day).cumsum().to_numpy()
    vwap = np.where(vv > 0, cv / np.maximum(vv, 1), np.nan)
    if es is not None:
        e = es.set_index("t").reindex(d.t); eh, el, ec = (e[x].to_numpy() for x in "hlc")
    X = []   # (hyp, variante, j, dr, stop, zd, exit_sm)
    ex_ = S_(1559)
    for dy, r in R.iterrows():
        A = r.atr
        if not np.isfinite(A) or A <= 0: continue
        i930 = at(dy, S_(930)); i959 = at(dy, S_(959))
        if i930 < 0 or i959 < 0 or sm[i930] != S_(930): continue
        # H1
        r30 = c[i959] - o[i930]; rN = o[i930] - r.vC if np.isfinite(r.vC) else 0.0
        for ein, sig, th in itertools.product((1500, 1530), ("erste30", "Nacht+erste30"), (0.0, 0.15)):
            s = r30 + (rN if sig == "Nacht+erste30" else 0.0)
            if abs(s) <= th * A: continue
            j = at(dy, S_(ein) - 1)
            if j > 0: X.append(("H1 Intraday-Momentum", f"ein {ein} {sig} schw {th}", j, int(np.sign(s)), 0.3 * A, 0.0, ex_))
        # H2
        if np.isfinite(r.onH):
            for ab, stp, zr in itertools.product((945, 1000), ("Mitte", "Gegenseite"), (0.0, 2.0)):
                a0 = at(dy, S_(ab))
                if a0 < 0: continue
                for k in range(a0 + 4, min(a0 + 240, N), 5):
                    if day[k] != dy or sm[k] >= S_(1400): break
                    dr = 1 if c[k] > r.onH else -1 if c[k] < r.onL else 0
                    if dr:
                        ref = (r.onH + r.onL) / 2 if stp == "Mitte" else (r.onL if dr == 1 else r.onH); st = abs(c[k] - ref)
                        if 0.05 * A < st < 1.0 * A: X.append(("H2 Nacht-Range-Ausbruch", f"ab {ab} Stop {stp} Ziel {zr}R", k, dr, st, zr * st, FLAT))
                        break
        # H3 / H4
        if np.isfinite(r.vC):
            gap = o[i930] - r.vC
            for lo_, hi_, sm_ in itertools.product((0.1, 0.2), (0.5, 1.0), (0.5, 1.0)):
                if lo_ * A <= abs(gap) <= hi_ * A:
                    X.append(("H3 Gap-Fade", f"Luecke {lo_}-{hi_} ATR Stop {sm_}xLuecke", i930 - 1, -int(np.sign(gap)), sm_ * abs(gap) + 1, abs(gap), FLAT))
            i944 = at(dy, S_(944))
            for mn, zr in itertools.product((0.3, 0.5), (2.0, 0.0)):
                if i944 > 0 and abs(gap) >= mn * A and (c[i944] - o[i930]) * gap > 0:
                    seg = slice(i930, i944 + 1); ext = l[seg].min() if gap > 0 else h[seg].max(); st = abs(c[i944] - ext) + 0.5
                    X.append(("H4 Gap-and-Go", f"Luecke >={mn} ATR Ziel {zr}R", i944, int(np.sign(gap)), st, zr * st, FLAT))
        # H5
        i1429 = at(dy, S_(1429))
        if i1429 > 0:
            mv = c[i1429] - o[i930]
            for x, art in itertools.product((0.5, 0.8), ("Fortsetzung", "Umkehr")):
                if abs(mv) > x * A: X.append(("H5 Nachmittag", f">{x} ATR {art}", i1429, int(np.sign(mv)) * (1 if art == "Fortsetzung" else -1), 0.3 * A, 0.0, ex_))
        # H6
        if np.isfinite(r.vH) and r.vH > r.vL:
            lage = (r.vC - r.vL) / (r.vH - r.vL); i934 = at(dy, S_(934))
            for q_, art in itertools.product((0.2, 0.1), ("Fortsetzung", "Umkehr")):
                s = 1 if lage >= 1 - q_ else -1 if lage <= q_ else 0
                if s and i934 > 0: X.append(("H6 Vortages-Schlusslage", f"Rand {q_} {art}", i934, s * (1 if art == "Fortsetzung" else -1), 0.4 * A, 0.0, ex_))
        # H7
        if es is not None:
            seg = slice(i930, i959 + 1); nH, nL = h[seg].max(), l[seg].min(); eH, eL = np.nanmax(eh[seg]), np.nanmin(el[seg])
            for k in range(i959 + 1, min(i959 + 120, N)):
                if day[k] != dy: break
                dr = 1 if c[k] > nH else -1 if c[k] < nL else 0
                if dr:
                    esb = (ec[k] > eH) if dr == 1 else (ec[k] < eL); st = abs(c[k] - (nL if dr == 1 else nH))
                    if 0.05 * A < st < 1.0 * A:
                        for zr in (2.0, 0.0):
                            if esb: X.append(("H7 NQ/ES-Bestaetigung", f"ES bestaetigt -> mit, Ziel {zr}R", k, dr, st, zr * st, FLAT))
                            else: X.append(("H7 NQ/ES-Bestaetigung", f"ES NICHT bestaetigt -> Fade, Ziel {zr}R", k, -dr, 0.5 * st, zr * 0.5 * st, FLAT))
                    break
        # H8
        i1029 = at(dy, S_(1029))
        if i1029 > 0:
            seg = slice(i930, i1029 + 1); hH, hL = h[seg].max(), l[seg].min()
            for x, zr in itertools.product((0.3, 0.4), (2.0, 0.0)):
                if hH - hL < x * A:
                    for k in range(i1029 + 1, min(i1029 + 240, N)):
                        if day[k] != dy or sm[k] >= S_(1500): break
                        dr = 1 if c[k] > hH else -1 if c[k] < hL else 0
                        if dr: st = abs(c[k] - (hL if dr == 1 else hH)); X.append(("H8 Enge erste Stunde", f"<{x} ATR Ziel {zr}R", k, dr, st, zr * st, FLAT)); break
        # H10
        for k_, zeit in itertools.product((0.5, 0.7), ((1100, 1400),)):
            a0 = at(dy, S_(zeit[0]))
            if a0 < 0: continue
            for k in range(a0, min(a0 + 180, N), 5):
                if day[k] != dy: break
                seg = slice(i930, k + 1)
                if h[seg].max() - l[seg].min() > A: break
                dv = c[k] - vwap[k]
                if abs(dv) > k_ * 0.5 * A: X.append(("H10 VWAP-Dehnung", f">{k_} halbe ATR", k, -int(np.sign(dv)), 0.4 * A, abs(dv), ex_)); break
    # H9 Monatswechsel
    tg = pd.Series(R.index.to_numpy(), index=pd.to_datetime(d.groupby("day").tag.first().reindex(R.index).to_numpy(), unit="D"))
    mon = tg.index.to_period("M"); pos = tg.groupby(mon).cumcount().to_numpy(); rev = tg.groupby(mon).cumcount(ascending=False).to_numpy()
    for (dy, p_, r_) in zip(tg.to_numpy(), pos, rev):
        A = R.atr.get(dy, np.nan); i934 = at(dy, S_(934)) if dy in starts else -1
        if np.isfinite(A) and i934 > 0:
            for n_ in (2, 3):
                if r_ == 0 or p_ < n_: X.append(("H9 Monatswechsel", f"letzter + erste {n_} Tage", i934, 1, 0.5 * A, 0.0, ex_))
    return pd.DataFrame(X, columns=["hyp", "var", "j", "dr", "st", "zd", "ex"])

def bewerten(d, X, m):
    tick, pv, fee = SP[m]; arr = (d.t.to_numpy(np.int64), *(d[x].to_numpy() for x in "ohlc"), d.sm.to_numpy(np.int64), d.day.to_numpy(np.int64))
    rows = []; rng = np.random.default_rng(5)
    for (hy, va), g in X.groupby(["hyp", "var"]):
        g = g.sort_values("j", kind="stable"); j = g.j.to_numpy(np.int64)
        for zuf in (False, True):
            dr = (rng.choice(np.array([-1, 1]), len(g)) if zuf else g.dr.to_numpy()).astype(np.int64)
            r = sim(*arr, j, dr, g.st.to_numpy(float), g.zd.to_numpy(float), g.ex.to_numpy(np.int64), tick, pv, fee); k = ~np.isnan(r[:, 0])
            u = r[k, 0]; y = pd.to_datetime(r[k, 1], unit="s").year.to_numpy()
            pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.nan
            a, b, cc = u[y <= 2023], u[(y >= 2024) & (y <= 2025)], u[y >= 2026]
            rows.append(dict(markt=m, hyp=hy, var=va, zufall=zuf, n_A=len(a), pf_A=pf(a), n_B=len(b), pf_B=pf(b), n_C=len(cc), pf_C=pf(cc), usd_C=cc.sum(), usd=u.sum()))
    return pd.DataFrame(rows)

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300); F = lambda v: f"{v:.2f}"
    dN = tagesdaten("MNQ"); dE = tagesdaten("ES")
    XN = signale(dN, dE[["t", "h", "l", "c"]]); XE = signale(dE, dN[["t", "h", "l", "c"]])
    E = pd.concat([bewerten(dN, XN, "MNQ"), bewerten(dE, XE, "ES")]); E.to_pickle("nacht/r150.pkl")
    e = E[~E.zufall]; k = ["var", "n_A", "pf_A", "n_B", "pf_B", "n_C", "pf_C", "usd_C"]
    for hy, g in e[e.markt == "MNQ"].groupby("hyp"):
        print(f"\n===== {hy} (MNQ)"); print(g[k].to_string(index=False, float_format=F))
    print("\n\n===== AUSWAHL NUR NACH A (je Hypothese beste Variante mit n_A>=40), dann B, C und dieselbe Regel auf ES:")
    for hy, g in e[(e.markt == "MNQ") & (e.n_A >= 40)].groupby("hyp"):
        w = g.sort_values("pf_A", ascending=False).iloc[0]; es = e[(e.markt == "ES") & (e.hyp == hy) & (e["var"] == w["var"])]
        es_t = f"ES: A {es.pf_A.iloc[0]:.2f} B {es.pf_B.iloc[0]:.2f} C {es.pf_C.iloc[0]:.2f}" if len(es) else ""
        print(f"{hy:26s} {w['var']:40s} A {w.pf_A:.2f} ({w.n_A}) -> B {w.pf_B:.2f} ({w.n_B}) -> C {w.pf_C:.2f} ({w.n_C}, {w.usd_C:+,.0f} $) | {es_t}")
    print("\n===== Ueberlebende: MNQ A>1,15 und B>1,15 (echt vs. Muenzwurf-Anzahl), mit C und ES:")
    for zuf in (False, True):
        x = E[(E.markt == "MNQ") & (E.zufall == zuf) & (E.n_A >= 40) & (E.n_B >= 25) & (E.pf_A > 1.15) & (E.pf_B > 1.15)]
        print(f"{'MUENZWURF' if zuf else 'ECHT'}: {len(x)} von {len(E[(E.markt == 'MNQ') & (E.zufall == zuf)])}")
        if not zuf:
            x = x.merge(E[(E.markt == "ES") & ~E.zufall][["hyp", "var", "pf_A", "pf_B", "pf_C"]], on=["hyp", "var"], how="left", suffixes=("", "_ES"))
            print(x[["hyp", "var", "n_A", "pf_A", "n_B", "pf_B", "n_C", "pf_C", "usd_C", "pf_A_ES", "pf_B_ES", "pf_C_ES"]].to_string(index=False, float_format=F))
