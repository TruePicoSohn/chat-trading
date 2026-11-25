# r564: Malaysian SnR (MSNR) von hoeheren Zeitebenen (1h / 4h / Tag) auf Nasdaq-100 1-Min 2020-26 (Ersatz MNQ), Ausfuehrung 1-Min, raus 15:55.
# Regeln (LuxAlgo-Konzeptseite, Malaysian SnR by DanielM):
#   A-Level = Schluss einer gruenen Kerze, auf die eine rote folgt (Spitze der Schlusslinie) -> Widerstand
#   V-Level = Schluss einer roten Kerze, auf die eine gruene folgt (Tal) -> Unterstuetzung
#   fresh = seit Bestaetigung von keinem Docht beruehrt; Docht-Beruehrung -> unfresh
#   Koerper-SCHLUSS (HTF-Kerze) durch das Level -> Rollentausch (Widerstand <-> Unterstuetzung) und wieder fresh ("Flip")
# Strategien:
#   S1 erste Beruehrung eines fresh Levels (nie geflippt)  -> Limit am Level in Rollenrichtung (Abpraller)
#   S2 erste Beruehrung nach Flip (RBS/SBR-Retest)          -> Limit am Level in neuer Rollenrichtung
#   S3 Filter fuer ICT-Setups aus r563: Einstieg nahe (<= 0,2 ATR) an fresh Unterstuetzung (long) / Widerstand (short) - Gegenprobe: falsche Rolle
#   S4 Storyline-Filter: Richtung des letzten Flips der HTF (nach oben gebrochen = bullisch) - Gegenprobe: gegen die Storyline
import sys; sys.path.insert(0, "nacht")
src = open("nacht/r563_luxalgo_ict.py").read().split("pf = lambda v: v[v > 0].sum()")[0]
src = src.replace("@numba.njit(cache=True)", "@numba.njit")   # cache geht nicht mit exec
exec(src)
import numpy as np, pandas as pd, numba, itertools, time
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

def htf_kerzen(tfmin):
    key = ((LM - 18 * 60) // tfmin) if tfmin >= 240 else LM // tfmin
    idx = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); end = np.r_[idx[1:], len(key)] - 1
    o, c = O[idx], C[end]; h = np.maximum.reduceat(H, idx); l = np.minimum.reduceat(L, idx)
    tr = np.maximum(h - l, np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]]))
    atr = pd.Series(tr).rolling(14).mean().to_numpy()
    return o, h, l, c, idx, end, atr

@numba.njit(cache=True)
def msnr(o, h, l, c, end, atr, H1, L1, C1, maxalter):
    """Verfolgt A/V-Level einer HTF auf 1-Min-Kerzen. Rueckgabe:
       ereignis-Listen (1-Min-Index, Level, Rolle +1 Unterst./-1 Widerst., Art 0 = erste Beruehrung fresh / 1 = Beruehrung nach Flip, HTF-ATR),
       je 1-Min-Kerze: naechste fresh Unterstuetzung unter / Widerstand ueber dem Kurs (NaN = keine), Storyline (+1/-1/0), ATR."""
    n1 = len(C1); nh = len(c); NMAX = 400
    lv = np.full(NMAX, np.nan); ro = np.zeros(NMAX, np.int64); fr = np.zeros(NMAX, np.bool_); fl = np.zeros(NMAX, np.bool_); geb = np.zeros(NMAX, np.int64); nl = 0
    ev_i = []; ev_lv = []; ev_ro = []; ev_art = []; ev_atr = []
    sup = np.full(n1, np.nan); res = np.full(n1, np.nan); story = np.zeros(n1, np.int64); atr1 = np.full(n1, np.nan)
    st = 0
    for b in range(1, nh):
        # (1) Level aus Kerze b-1 (Farbe) + b (Gegenfarbe) wird mit Schluss von b bestaetigt -> gilt ab end[b]+1
        neu_lv = np.nan; neu_ro = 0
        if c[b - 1] > o[b - 1] and c[b] < o[b]: neu_lv = c[b - 1]; neu_ro = -1
        elif c[b - 1] < o[b - 1] and c[b] > o[b]: neu_lv = c[b - 1]; neu_ro = 1
        if neu_lv == neu_lv:
            if nl == NMAX:
                for q in range(NMAX - 1): lv[q] = lv[q + 1]; ro[q] = ro[q + 1]; fr[q] = fr[q + 1]; fl[q] = fl[q + 1]; geb[q] = geb[q + 1]
                nl -= 1
            lv[nl] = neu_lv; ro[nl] = neu_ro; fr[nl] = True; fl[nl] = False; geb[nl] = b; nl += 1
        # (2) 1-Min-Kerzen der NAECHSTEN HTF-Kerze b+1: Docht-Beruehrungen, danach HTF-Schluss -> Flips
        if b + 1 >= nh: break
        a1 = end[b] + 1; e1 = end[b + 1]
        for j in range(a1, e1 + 1):
            bs = np.nan; br = np.nan; px = C1[j]
            for q in range(nl):
                if not fr[q]: continue
                if ro[q] == -1 and H1[j] >= lv[q]:
                    ev_i.append(j); ev_lv.append(lv[q]); ev_ro.append(-1); ev_art.append(1 if fl[q] else 0); ev_atr.append(atr[b]); fr[q] = False
                elif ro[q] == 1 and L1[j] <= lv[q]:
                    ev_i.append(j); ev_lv.append(lv[q]); ev_ro.append(1); ev_art.append(1 if fl[q] else 0); ev_atr.append(atr[b]); fr[q] = False
                if fr[q]:
                    if ro[q] == 1 and lv[q] <= px and (bs != bs or lv[q] > bs): bs = lv[q]
                    if ro[q] == -1 and lv[q] >= px and (br != br or lv[q] < br): br = lv[q]
            sup[j] = bs; res[j] = br; story[j] = st; atr1[j] = atr[b]
        # HTF-Schluss b+1: Koerper durch Level -> Flip (fresh), alte Level verwerfen
        cb = c[b + 1]; w = 0
        for q in range(nl):
            if b + 1 - geb[q] > maxalter: continue
            if ro[q] == -1 and cb > lv[q]: ro[q] = 1; fr[q] = True; fl[q] = True; st = 1
            elif ro[q] == 1 and cb < lv[q]: ro[q] = -1; fr[q] = True; fl[q] = True; st = -1
            lv[w] = lv[q]; ro[w] = ro[q]; fr[w] = fr[q]; fl[w] = fl[q]; geb[w] = geb[q]; w += 1
        nl = w
    return (np.array(ev_i), np.array(ev_lv), np.array(ev_ro), np.array(ev_art), np.array(ev_atr), sup, res, story, atr1)

t1 = time.time(); M = {}
for tfm, name in ((60, "1h"), (240, "4h"), (1440, "Tag")):
    o, h, l, c, i0h, endh, atr = htf_kerzen(tfm)
    M[name] = msnr(o, h, l, c, endh, atr, H, L, C, 120)
    ev = M[name]; print(f"MSNR {name}: Beruehrungen fresh {int((ev[3] == 0).sum())}, nach Flip {int((ev[3] == 1).sum())} ({time.time() - t1:.0f}s)", flush=True)

# ---- S1/S2: Beruehrung -> Limit am Level (die Beruehrungs-Minute ist die Fuellminute: Platzierung = Beruehrungsminute, Limit = Level)
zeilen = []
for name, art, sitz, sf, rr in itertools.product(("1h", "4h", "Tag"), (0, 1), ("RTH 09:30-15:00", "alle 02-15 NY"), (0.15, 0.3), (1.0, 2.0, 3.0)):
    ev_i, ev_lv, ev_ro, ev_art, ev_atr = M[name][:5]
    mi = MI[ev_i]; m = (ev_art == art) & (WT[ev_i] < 5) & np.isfinite(ev_atr)
    m &= ((mi >= 570) & (mi < 900)) if sitz.startswith("RTH") else ((mi >= 120) & (mi < 900))
    k = np.flatnonzero(m)
    if len(k) < 50: continue
    d = ev_ro[k]; e = ev_lv[k]; R = np.clip(sf * ev_atr[k], 5, 140); s = e - d * R
    out, fi = sim(ev_i[k].astype(np.int64), d.astype(np.int64), np.zeros(len(k), np.int64), e, s, np.full(len(k), rr), ev_i[k].astype(np.int64) + 1, O, H, L, MI, TAG, KOST)
    ok = fi >= 0; jj = JAHR[fi[ok]]
    for v, vn in ((0, "mit"), (1, "gegen")):
        x = out[ok, v]; mm = ~np.isnan(x); x, j_ = x[mm], jj[mm]
        if len(x) < 40: continue
        zeilen.append({"HTF": name, "Art": "S1 fresh-Abpraller" if art == 0 else "S2 Flip-Retest", "Sitzung": sitz, "Stop xATR": sf, "Ziel": f"{rr:g}R", "Richtung": vn,
                       "N": len(x), "N/J": round(len(x) / 6.8), "Pkt/Trade": round(x.mean(), 2), "PF": round(pf(x), 2), "PF 20-23": round(pf(x[j_ <= 2023]), 2),
                       "PF 24-26": round(pf(x[j_ >= 2024]), 2), "$ 24-26": round(2 * x[j_ >= 2024].sum()), "Jahre+": int(sum(x[j_ == y].sum() > 0 for y in range(2020, 2027)))})
S12 = pd.DataFrame(zeilen); S12.to_csv("nacht/r564_msnr_s12.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
print("\n=== S1/S2 MSNR allein ===")
for vn in ("mit", "gegen"):
    X = S12[S12.Richtung == vn]; b = (X["PF 20-23"] >= 1.1) & (X["PF 24-26"] >= 1.1) & (X.N >= 100)
    print(f"{vn:6s}: {len(X)} Varianten | beide Haelften >= 1,1: {b.sum()} | Median-PF {X.PF.median():.2f}")
print(S12.groupby(["HTF", "Art", "Richtung"]).PF.median().unstack().round(2).to_string())
X = S12[(S12.Richtung == "mit") & (S12.N >= 100)].assign(minPF=lambda d: d[["PF 20-23", "PF 24-26"]].min(axis=1)).sort_values("minPF", ascending=False)
print(X.head(15).drop(columns=["Richtung"]).to_string(index=False))

# ---- S3/S4: Filter fuer ICT-Setups (die starken/typischen Varianten aus r563)
ICT = [("F", 5, "NY 09:30-12", "swing", 3.0, None), ("F", 5, "NY 09:30-12", "swing", 2.0, None), ("F", 5, "alle 02-15 NY", "swing", 3.0, None),
       ("A", 5, "NY 09:30-12", "swing", 2.0, None), ("A", 5, "NY-KZ 07-09", "swing", 2.0, None), ("B", 5, "NY 09:30-12", "swing", 2.0, "retest"),
       ("B", 1, "NY 09:30-12", "fvg", 2.0, "retest"), ("C", 5, None, "mitte", 2.0, 15), ("D", 1, None, "gegen", 2.0, 30), ("E", 5, "NY 09:30-12", "swing", 2.0, None)]
print("\n=== S3/S4: ICT-Setups mit MSNR-Filter (PF gesamt | 20-23 | 24-26 | N/J) ===")
zeilen = []
for (m_, tf, sz, st, rr, ex) in ICT:
    su = setups(m_, tf, sz, st, rr, ex)
    if su is None: continue
    P, D_, T_, E_, S_, RR_, A_ = su
    def lauf(mask, txt):
        if mask.sum() < 30: return
        out, fi = sim(P[mask], D_[mask], T_[mask], E_[mask], S_[mask], RR_[mask], A_[mask], O, H, L, MI, TAG, KOST)
        ok = fi >= 0; x = out[ok, 0]; jj = JAHR[fi[ok]]; mm = ~np.isnan(x); x, jj = x[mm], jj[mm]
        if len(x) < 20: return
        zeilen.append({"ICT": f"{m_} {tf}m {sz or 'ORB'} {st} {rr:g}R {ex or ''}", "Filter": txt, "N": len(x), "N/J": round(len(x) / 6.8), "Pkt/Trade": round(x.mean(), 2),
                       "PF": round(pf(x), 2), "PF 20-23": round(pf(x[jj <= 2023]), 2), "PF 24-26": round(pf(x[jj >= 2024]), 2), "Jahre+": int(sum(x[jj == y].sum() > 0 for y in range(2020, 2027)))})
    alle = np.ones(len(P), bool); lauf(alle, "ohne")
    pi = np.minimum(P - 1, len(C) - 1)                    # letzte Minute der Signalkerze (kein Vorgriff)
    E_eff = np.where(T_ == 1, C[pi], E_)                   # Markt-Einstieg: Kurs bei Signal
    for name in ("1h", "4h", "Tag"):
        sup, res, story, atr1 = M[name][5:]
        nah = 0.2 * atr1[pi]
        n_l = np.isfinite(sup[pi]) & (np.abs(E_eff - sup[pi]) <= nah); n_s = np.isfinite(res[pi]) & (np.abs(E_eff - res[pi]) <= nah)
        passt = ((D_ == 1) & n_l) | ((D_ == -1) & n_s); falsch = ((D_ == 1) & n_s) | ((D_ == -1) & n_l)
        lauf(passt, f"S3 nahe fresh {name}-Level (richtige Rolle)"); lauf(falsch, f"S3 Gegenprobe {name} (falsche Rolle)")
        lauf(story[pi] == D_, f"S4 mit {name}-Storyline"); lauf(story[pi] == -D_, f"S4 gegen {name}-Storyline")
F3 = pd.DataFrame(zeilen); F3.to_csv("nacht/r564_msnr_filter.csv", index=False)
print(F3.to_string(index=False))
