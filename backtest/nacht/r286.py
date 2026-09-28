# Runde 286: Reel "realavidtrader" - HTF-Level + passende LTF-Einstiegs-Zeitebene. Tages-Swing -> 1h-Einstieg, 4h-Swing -> 15m-Einstieg (Kreuzkontrolle: Tag->15m, 4h->1h).
# HTF-Swings: Pivot (2,2) auf Tages- bzw. 4h-Kerzen (Sitzung ab 18:00), bestaetigt nach Schluss der 2. rechten Kerze. Sweep: LTF-Kerze sticht unter ein ungenommenes Swing-Tief
# und schliesst innerhalb 3 LTF-Kerzen wieder darueber. Strukturbruch (MSS): LTF-Schluss ueber das Hoch der 5 Kerzen vor dem Sweep (<= 12 Kerzen). FVG im Bruch-Bein
# (juengste Luecke zwischen Sweep und MSS) -> Limit an der oberen Kante (Fuellung nur bei Durchhandeln 1 Tick, <= 20 Kerzen). Stop: Sweep-Extrem - 2 Ticks.
# Ziel: naechstes ungenommenes HTF-Swing-Hoch ueber dem Einstieg (Liquiditaet), sonst 3R; Trades mit Ziel < 1R ausgelassen. Short gespiegelt.
# Haltedauer: Lucid (Fuellung 09:30-15:30 NY, raus 16:00) | Swing (bis Stop/Ziel, max. 10 Handelstage, eigenes Konto).
# Kontrollen: gegen (gleiche Fuellung, Richtung umgedreht, Stop/Ziel getauscht) | Muenze. MNQ, MES, MGC, 1 Mikro, 2,48 $ + 1 Tick je Seite. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
PV = {"MNQ": (2.0, 0.25), "ES": (5.0, 0.25), "MGC": (10.0, 0.1)}
def htf_pivots(d, art):
    ny = d.ts.dt.tz_convert("America/New_York"); nm = ny.dt.hour * 60 + ny.dt.minute
    key = d.tag.astype(np.int64) * 10 + (((nm - 1080) % 1440) // 240 if art == "4h" else 0)
    g = d.groupby(key, sort=True).agg(h=("h", "max"), l=("l", "min"), ende=("ts", "last")); g["ende"] = g.ende + pd.Timedelta(minutes=1)
    h, l, e = g.h.to_numpy(), g.l.to_numpy(), g.ende.to_numpy(); out = []
    for j in range(2, len(g) - 2):
        if h[j] > max(h[j - 2], h[j - 1], h[j + 1], h[j + 2]): out.append((e[j + 2], h[j], 1))
        if l[j] < min(l[j - 2], l[j - 1], l[j + 1], l[j + 2]): out.append((e[j + 2], l[j], -1))
    return sorted(out, key=lambda x: x[0])
def setups(b, piv, tick):
    ts = b.ts.to_numpy(); O, H, L, C = (b[x].to_numpy() for x in "ohlc"); n = len(b); aktiv = []; k = 0; S = []
    ende_ts = ts + (ts[1] - ts[0]) if n > 1 else ts
    i = 5
    while i < n - 1:
        while k < len(piv) and piv[k][0] <= ts[i]: aktiv.append([piv[k][1], piv[k][2]]); k += 1   # Level erst nach Bestaetigung (vor Beginn dieser Kerze)
        neu = None
        for lv in aktiv:
            p, typ = lv
            if typ == -1 and L[i] < p: neu = (lv, 1); break
            if typ == 1 and H[i] > p: neu = (lv, -1); break
        if neu is None: i += 1; continue
        lv, d = neu; p = lv[0]; aktiv.remove(lv)
        # andere gleichzeitig genommene Level derselben Seite ebenfalls entfernen
        aktiv = [a for a in aktiv if not ((a[1] == -1 and L[i] < a[0]) or (a[1] == 1 and H[i] > a[0]))]
        c = -1
        for q in range(i, min(i + 3, n)):
            if (d == 1 and C[q] > p) or (d == -1 and C[q] < p): c = q; break
        if c < 0: i += 1; continue
        ref = H[i - 5:i].max() if d == 1 else L[i - 5:i].min(); m = -1
        for q in range(c, min(c + 12, n)):
            if (d == 1 and C[q] > ref) or (d == -1 and C[q] < ref): m = q; break
        if m < 0: i = c + 1; continue
        ext = L[i:m + 1].min() if d == 1 else H[i:m + 1].max(); fv = np.nan
        for q in range(m, i + 1, -1):
            if d == 1 and L[q] > H[q - 2]: fv = L[q]; break
            if d == -1 and H[q] < L[q - 2]: fv = H[q]; break
        if fv != fv: i = m + 1; continue
        st = ext - d * 2 * tick; zl = [a[0] for a in aktiv if a[1] == d and (a[0] - fv) * d > 0]
        S.append((m, d, fv, st, (min(zl) if d == 1 else max(zl)) if zl else np.nan))
        i = m + 1
    return S
def handel(b, S, tick, pv, modus, rng):
    ts = b.ts.dt.tz_convert("America/New_York"); nm = (ts.dt.hour * 60 + ts.dt.minute).to_numpy(); tag = b.tag.to_numpy(); O, H, L, C = (b[x].to_numpy() for x in "ohlc")
    n = len(b); res = []; frei = 0
    for (m, d, ent, st, zl) in S:
        if m < frei: continue
        risk = abs(ent - st)
        if risk < 4 * tick: continue
        tp = zl if zl == zl else ent + d * 3 * risk
        if abs(tp - ent) < risk: continue
        f = -1
        for q in range(m + 1, min(m + 21, n)):
            if (d == 1 and L[q] < ent - tick) or (d == -1 and H[q] > ent + tick): f = q; break
            if (d == 1 and H[q] >= tp) or (d == -1 and L[q] <= tp): break
        if f < 0: continue
        if modus[0] == "L" and not (570 <= nm[f] < 930): continue
        fl = modus[1] if modus[1] != 0 else rng.choice([-1, 1]); dd = d * fl
        sp, zp = (st, tp) if fl == 1 else (tp, st)
        k = f; tage = 0; aus = np.nan
        while True:
            if (dd == 1 and L[k] <= sp) or (dd == -1 and H[k] >= sp): aus = (sp if k == f else (min(O[k], sp) if dd == 1 else max(O[k], sp))) - dd * tick; break
            if k > f and ((dd == 1 and H[k] >= zp + tick) or (dd == -1 and L[k] <= zp - tick)): aus = zp; break
            if k + 1 >= n: aus = C[k] - dd * tick; break
            if modus[0] == "L" and (nm[k + 1] >= 960 or tag[k + 1] != tag[f]): aus = C[k] - dd * tick; break
            if tag[k + 1] != tag[k]:
                tage += 1
                if tage >= 10: aus = C[k] - dd * tick; break
            k += 1
        res.append((str(b.ts.iloc[f])[:10], dd * (aus - ent) * pv - 2.48)); frei = k + 1
    return pd.DataFrame(res, columns=["dt", "usd"])
rows = []; rng = np.random.default_rng(5)
for mk, (pv, tick) in PV.items():
    d = markt.lade(mk).reset_index(drop=True); d["ts"] = pd.to_datetime(d.t, unit="s", utc=True)
    P = {a: htf_pivots(d, a) for a in ("Tag", "4h")}
    for ltf in ("15min", "60min"):
        b = d.set_index("ts").resample(ltf, label="left", closed="left").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), tag=("tag", "last")).dropna().reset_index()
        for htf in ("Tag", "4h"):
            S = setups(b, P[htf], tick)
            paar = "Reel-Paar" if (htf, ltf) in (("Tag", "60min"), ("4h", "15min")) else "Kreuz"
            for hd, (mn, fl) in itertools.product(("Lucid", "Swing"), (("mit", 1), ("gegen", -1), ("Muenze", 0))):
                X = handel(b, S, tick, pv, (hd[0], fl), rng)
                if len(X) == 0: continue
                z = dict(Markt=mk, HTF=htf, LTF=ltf, Paar=paar, Halten=hd, Modus=mn, N=len(X), Treffer=round((X.usd > 0).mean(), 2))
                for lab, msk in (("L", X.dt < "2024"), ("P", (X.dt >= "2024") & (X.dt < "2026")), ("T", X.dt >= "2026")):
                    v = X.usd[msk]; z[f"N_{lab}"] = len(v); z[f"PF_{lab}"] = round(v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9), 2); z[f"${lab}"] = round(v.sum())
                rows.append(z)
        print(mk, ltf, "fertig", flush=True)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
R.to_csv("nacht/r286_htf_ltf_paar.csv", index=False); pd.set_option("display.width", 260); pd.set_option("display.max_rows", 200)
print(R.to_string(index=False))
