# Runde 167: Minuten-genauer Kontoverlauf des Pakets (je 1 MNQ je Strategie): realisierter + unrealisierter Gewinn (unguenstigster Kurs der Minute),
# damit Prop-Regeln mit INTRADAY-Pruefung (EOD-Grenze wird waehrend des Tages durchgesetzt; TPT PRO sogar intraday trailing) realistisch simuliert werden.
# Ausgabe: je Strategie und Handelstag: Tagesergebnis, tiefster Stand im Tag, hoechster Stand im Tag (relativ zum Tagesstart) - fuer Kombinationen
# wird die Summe der Minutenpfade gebildet (nicht Summe der Tiefs), daher speichern wir den Minutenpfad je Strategie.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, bib, r140, r151
from r150 import S_
d = bib.signale("MNQ")[0] if False else None
@numba.njit(cache=True)
def simb2(t, o, h, l, c, nm, sj, sdr, sdist, crv, trs, tro, tick, pv, fee):
    N = len(t); res = np.full((len(sj), 5), np.nan); frei = -1
    for q in range(len(sj)):
        i = sj[q] + 1
        if i >= N or i <= frei: continue
        if nm[i] >= 970 and nm[i] < 1080: continue
        if t[i] - t[i - 1] > 300: continue
        d = sdr[q]; dist = sdist[q]; e = o[i] + d * tick; sl = e - d * dist; stp = sl
        tp = e + d * crv * dist if crv > 0 else 0.0; akt = False; best = e; m = i; aus = np.nan
        while m < N:
            if m > i and t[m] - t[m - 1] > 3600: aus = c[m - 1] - d * tick; m -= 1; break
            if nm[m] >= 970 and nm[m] < 1080: aus = o[m] - d * tick; break
            if d == 1 and l[m] <= stp: aus = min(o[m], stp) - tick; break
            if d == -1 and h[m] >= stp: aus = max(o[m], stp) + tick; break
            if crv > 0 and ((d == 1 and h[m] >= tp + tick) or (d == -1 and l[m] <= tp - tick)): aus = tp; break
            if trs > 0:
                ex = h[m] if d == 1 else l[m]
                if not akt and (ex - e) * d >= trs * dist: akt = True; best = ex
                if akt:
                    best = max(best, ex) if d == 1 else min(best, ex)
                    stp = max(sl, best - tro * dist) if d == 1 else min(sl, best + tro * dist)
            m += 1
        if np.isnan(aus): break
        res[q, 0] = i; res[q, 1] = m; res[q, 2] = d; res[q, 3] = e; res[q, 4] = aus; frei = m
    return res
@numba.njit(cache=True)
def pfad(n, l, h, tr, pv, fee):
    # Minutenweise Summe: realisiert (ab Ausstiegsminute) + offen (unguenstigster Kurs); kumulativ ueber alles (Tagesbezug spaeter)
    real = np.zeros(n); offen = np.zeros(n)
    for q in range(len(tr)):
        i = int(tr[q, 0]); m = int(tr[q, 1]); d = tr[q, 2]; e = tr[q, 3]; x = tr[q, 4]
        if i < 0: continue
        for k in range(i, min(m, n)):
            w = l[k] if d == 1 else h[k]; offen[k] += (w - e) * d * pv - fee
        if m < n: real[m] += (x - e) * d * pv - fee
    return np.cumsum(real) + offen
S, F, b = pd.read_pickle("nacht/r147_MNQ.pkl"); t, o, h, l, c = (b[x] for x in ("t", "o", "h", "l", "c")); nm = b["nm"]; N = len(t)
def lauf(name, filt, crv, trs, tro, rth=True):
    j, dr, st = S[name]; mk = np.ones(len(j), bool)
    if rth: mk &= (nm[j] >= 570) & (nm[j] < 945)
    fa = F[filt]
    if fa is not None: mk &= (fa[j] * dr > 0) if filt.startswith("R:") else fa[j]
    if name == "ORB NYSE 09:30 15m": mk &= (st >= 4) & (st <= 150)
    r = simb2(t, o, h, l, c, nm, j[mk], dr[mk].astype(np.int64), st[mk], crv, trs, tro, 0.25, 2.0, 2.48); return r[~np.isnan(r[:, 0])]
TR = {"B": lauf("ORB NYSE 09:30 15m", "B:Staerke |Trend|>=3", 3.0, 0, 0), "C": lauf("ORB-Raster 10:00 30m", "B:Staerke |Trend|>=3", 2.0, 0, 0),
      "P": lauf("PO3 Midnight Open", "R:Wochen-POC-Seite", 3.0, 0, 0, False), "Q": lauf("BB-Squeeze 60m", "R:240m-SMA50", 0.0, 1.0, 1.0, False)}
# M: Monatswechsel, Long 09:35 bis 15:59, Stop 0,5 ATR  (auf denselben Kerzen)
dd_, R_, arr, jidx = r151.basis("MNQ"); J = np.asarray(jidx(S_(934)), float); mask = ((R_.rev < 1) | (R_.pos < 2)).to_numpy() & np.isfinite(J)
tpos = pd.Series(np.arange(N), index=t)
rows = []
for jj, atr in zip(J[mask].astype(np.int64), R_.atr.to_numpy()[mask]):
    ts = dd_.t.iloc[jj]; i = tpos.get(ts, -1) + 1
    if i <= 0: continue
    e = o[i] + 0.25; st = e - 0.5 * atr; m = i; x = np.nan
    while m < N and nm[m] < 959 and nm[m] >= 570:
        if l[m] <= st: x = min(o[m], st) - 0.25; break
        m += 1
    if np.isnan(x): x = c[m - 1] - 0.25
    rows.append((i, m, 1, e, x))
TR["M"] = np.array(rows, float)
# A: ORB 09:15 Trail 20/10 Staerke, Kerzen-Nachbildung (r140), Minute der Zeitstempel -> Index
src = open("nacht/r140_sim.py").read().replace("cache=True", "cache=False").replace("if d * trend_v[k] < tmin", "if abs(trend_v[k]) < tmin")
g = {}; exec(compile(src, "r140s", "exec"), g); tsb = g["tag_sim_bar"]
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); key = pd.Series(np.arange(N), index=ny.strftime("%Y-%m-%d") + "_" + (ny.hour * 60 + ny.minute).astype(str))
key = key[~key.index.duplicated()]; rows = []
for tag, mm, oo, hh, ll, cc, trm, trv in r140.tage("MNQ"):
    if tag < "2021-09-24": continue
    tm, px = r140.pfad(mm, oo, hh, ll, cc, "tv")
    for r in tsb(tm, px, trm, trv, 555 * 60000, 570 * 60000, 690 * 60000, 719 * 60000, 3 * 60000, 1, 3, 0.0, 20.0, 10.0, 150.0):
        i = key.get(f"{tag}_{int(r[0] // 60000)}", -1); m = key.get(f"{tag}_{int(r[1] // 60000)}", -1)
        if i >= 0 and m >= 0: rows.append((i, m, r[2], r[3], r[4]))
TR["A"] = np.array(rows, float)
tag = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); tagstr = (tag + pd.Timedelta(hours=6)).strftime("%Y-%m-%d").to_numpy()   # Handelstag 18:00-17:59
P = {}
for k, tr in TR.items():
    fee = 2.48 if k in "BCPQ" else 2.48
    P[k] = pfad(N, l, h, tr, 2.0, fee); print(k, len(tr), "Trades, Summe", round(P[k][-1]), flush=True)
Pdf = pd.DataFrame(P); Pdf["tag"] = tagstr; Pdf = Pdf[Pdf.tag >= "2021-09-27"]
Pdf.to_parquet("nacht/r167_pfad.parquet"); print("gespeichert", len(Pdf))
