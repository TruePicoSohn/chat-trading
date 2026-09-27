# Runde 268: FVG / IFVG WIE IM RETAIL-TRADING (viele Luecken je Tag, alle aktiv, erster Ruecklauf; Einstieg Kante / Mitte (CE) / Beruehrung+1m;
# Stop hinter Luecke oder hinter Kerze 1; Mindest-Lueckengroesse 0,25/0,5/1 ATR; IFVG = durchbrochene Luecke als Gegenzone). Basis Runde 267: ORDER BLOCKS WIE IM RETAIL-TRADING - VIELE Zonen je Tag, alle bleiben aktiv, jede wird beim ersten Ruecklauf gehandelt. MARKT per Umgebung.
# Definitionen (Zonen-TF 1/5/15/60m): Order Block = letzte Gegenkerze (max. 5 Kerzen zurueck) vor einer Impulskerze (Koerper >= k x ATR14, Schluss ueber dem OB-Hoch)
#   Varianten: nur Impuls | Impuls + Strukturbruch (Schluss ueber letztem bestaetigtem Swing-Hoch) | Impuls + FVG (Luecke nach dem Impuls).
# Zone: Kerzenkoerper oder ganze Kerze. Gueltig bis Sitzungsende oder 3 Sitzungen. Stop 2 Ticks hinter dem OB-Extrem.
# Einstieg (auf 1m): Limit an der Zonenkante | Limit an der Zonenmitte | Beruehrung + 1m-Schluss zurueck aus der Zone (30 Min).
# Ziel 2R / 3R / keins (16:00). Fenster: RTH 09:30-15:30, NY-Vormittag 09:30-12:00, 24h. Filter: keiner / 4h-Trend / Trend-Score >= 3.
# Eine Position je Variante gleichzeitig. Kosten 2,48 $ + 1 Tick je Seite. Kontrollen: gegen (gespiegelt am Einstieg) und Muenzwurf.
import sys, os, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
from numba import prange
t0 = time.time(); M = os.environ.get("MARKT", "MNQ"); TICK, PV = markt.SPEC[M]; KOST = (2 * 2.48 + 2 * TICK * PV) / PV
d = markt.lade(M).reset_index(drop=True); T = d.t.to_numpy(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); N = len(T)
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
SES = d.tag.to_numpy().astype(np.int64); J = ny.year.to_numpy(); PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
k240 = T // 14400; e240 = pd.Series(C).groupby(k240).last().ewm(span=50, adjust=False).mean(); TR4 = np.sign(e240.diff()).reindex(k240 - 1).fillna(0).to_numpy()
from trend5 import trend_minute
TT = trend_minute(M).reindex(T + 60).fillna(0).to_numpy()
print(f"{M}: Daten {time.time() - t0:.0f}s", flush=True)

@numba.njit
def zonen(o, h, l, c, atr, kd, art, voll):
    """FVG-Zonen (art 0 = FVG, 1 = FVG mit Impuls-Mittelkerze >= 1 ATR, 2 = IFVG: FVG wird mit Schluss durchbrochen -> Gegenzone).
    kd = Mindestgroesse der Luecke in ATR. voll = Stop hinter Kerze 1 (sonst hinter der Luecke). Rueckgabe wie OB: Start-Kerze, Richtung, proximal, distal, Stop-Extrem."""
    n = len(c); ZI = []; ZD = []; TOP = []; BOT = []; SL = []
    for j in range(2, n):
        a = atr[j - 1]
        if not (a > 0): continue
        for dd in (1, -1):
            if dd == 1 and not (l[j] > h[j - 2]): continue
            if dd == -1 and not (h[j] < l[j - 2]): continue
            lo_ = h[j - 2] if dd == 1 else h[j]; hi_ = l[j] if dd == 1 else l[j - 2]
            if hi_ - lo_ < kd * a: continue
            if art == 1 and abs(c[j - 1] - o[j - 1]) < a: continue
            if art < 2:
                ZI.append(j); ZD.append(dd); TOP.append(hi_ if dd == 1 else lo_); BOT.append(lo_ if dd == 1 else hi_)
                SL.append((l[j - 2] if dd == 1 else h[j - 2]) if voll else (lo_ if dd == 1 else hi_))
            else:
                for q in range(j + 1, min(j + 200, n)):                     # Durchbruch mit Schluss -> invertiert
                    if (dd == 1 and c[q] < lo_) or (dd == -1 and c[q] > hi_):
                        nd = -dd; ZI.append(q); ZD.append(nd); TOP.append(lo_ if nd == -1 else hi_); BOT.append(hi_ if nd == -1 else lo_)
                        ext = h[q] if nd == -1 else l[q]
                        for r_ in range(j + 1, q + 1): ext = max(ext, h[r_]) if nd == -1 else min(ext, l[r_])
                        SL.append(ext if voll else (hi_ if nd == -1 else lo_)); break
    return np.array(ZI, np.int64), np.array(ZD, np.int64), np.array(TOP), np.array(BOT), np.array(SL)

@numba.njit
def fuellen(s, zd, top, bot, sl, H, L, C, O, NM, SES, modus, alter, w0, w1, tick):
    """Je Zone: erster Ruecklauf ab Minute s -> (Fuell-Minute, Kurs); alter = Anzahl Sitzungen (1 oder 3)."""
    n = len(C); F = np.full(len(s), -1, np.int64); P = np.zeros(len(s))
    for z in range(len(s)):
        i = s[z]; dd = zd[z]; ses0 = SES[i] if i < n else -1; stop = sl[z] - dd * 2 * tick
        lvl = top[z] if modus != 1 else (top[z] + bot[z]) / 2
        while i < n and SES[i] - ses0 < alter:
            if NM[i] >= 960 and NM[i] < 1080: i += 1; continue
            if (dd == 1 and L[i] <= lvl - tick / 2) or (dd == -1 and H[i] >= lvl + tick / 2):
                if not (w0 <= NM[i] < w1) and not (w0 == 0 and w1 == 1440): break                        # erster Ruecklauf ausserhalb des Fensters -> verfallen
                if modus < 2: F[z] = i; P[z] = min(lvl, O[i]) if dd == 1 else max(lvl, O[i]); break
                k = i
                while k < n and k < i + 30 and SES[k] == SES[i]:                                          # Bestaetigung: 1m-Schluss wieder ausserhalb der Zone
                    if (dd == 1 and L[k] <= stop) or (dd == -1 and H[k] >= stop): break
                    if (dd == 1 and C[k] > top[z]) or (dd == -1 and C[k] < top[z]):
                        if k + 1 < n: F[z] = k + 1; P[z] = O[k + 1]
                        break
                    k += 1
                break
            i += 1
    return F, P

@numba.njit(parallel=True)
def handel(F, P, zd, sl, flips, RR, O, H, L, C, NM, SES, PER, kost, tick):
    ord_ = np.argsort(F); nq = flips.shape[0] * len(RR); out = np.zeros((nq, 3, 3)); brut = np.zeros((nq, 2)); n = len(C)
    for q in prange(nq):
        fl = flips[q // len(RR)]; R = RR[q % len(RR)]; frei = 0
        for zz in range(len(ord_)):
            z = ord_[zz]; f = F[z]
            if f < 0 or f < frei: continue
            dd0 = zd[z]; dist = abs(P[z] - (sl[z] - dd0 * 2 * tick))
            if dist < 4 * tick: continue
            dd = dd0 * fl[z]; px = P[z]; st = px - dd * dist; tp = px + dd * R * dist; k = f; aus = np.nan
            while True:
                if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = st if k == f else (min(st, O[k]) if dd > 0 else max(st, O[k])); break
                if R > 0 and k > f and ((dd > 0 and H[k] >= tp) or (dd < 0 and L[k] <= tp)): aus = tp; break
                if k + 1 >= n or SES[k + 1] != SES[f] or (NM[k + 1] >= 960 and NM[k + 1] < 1080): aus = C[k]; break
                k += 1
            g = dd * (aus - px); r = g - kost; p = PER[f]
            if r > 0: out[q, p, 0] += r
            else: out[q, p, 1] -= r
            out[q, p, 2] += 1
            if g > 0: brut[q, 0] += g
            else: brut[q, 1] -= g
            frei = k + 1
    return out, brut

RR = np.array([2.0, 3.0, 0.0]); ZN = ["2R", "3R", "16:00"]; FEN = {"RTH": (570, 930), "NY-Vormittag": (570, 720), "24h": (0, 1440)}
rng = np.random.default_rng(9); rows = []
for tf in (1, 5, 15, 60):
    k = T // (tf * 60); B = pd.DataFrame({"k": k, "o": O, "h": H, "l": L, "c": C, "i": np.arange(N)}).groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), il=("i", "last"))
    o, h, l, c = (B[x].to_numpy() for x in "ohlc"); il = B.il.to_numpy()
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]]))); atr = pd.Series(tr).rolling(14).mean().to_numpy()
    for kd, art, voll in itertools.product((0.25, 0.5, 1.0), (0, 1, 2), (False, True)):
        zi, zd, top, bot, sl = zonen(o, h, l, c, atr, kd, art, voll)
        if len(zi) < 50: continue
        s = np.minimum(il[zi] + 1, N - 1); w = s - 1
        for fen, (w0, w1) in FEN.items():
            for alter, modus in itertools.product((1, 3), (0, 1, 2)):
                F, P = fuellen(s, zd, top, bot, sl, H, L, C, O, NM, SES, modus, alter, w0, w1, TICK)
                for filt in ("keiner", "4h-Trend", "Score3"):
                    m = F >= 0
                    if filt == "4h-Trend": m &= TR4[w] == zd
                    if filt == "Score3": m &= (np.sign(TT[w]) == zd) & (np.abs(TT[w]) >= 3)
                    if m.sum() < 60: continue
                    Fm, Pm, zdm, slm = F[m], P[m], zd[m], sl[m]; nz = len(Fm)
                    flips = np.vstack([np.ones(nz, np.int64), -np.ones(nz, np.int64), rng.choice(np.array([-1, 1]), nz)])
                    out, brut = handel(Fm, Pm, zdm, slm, flips, RR, O, H, L, C, NM, SES, PER, KOST, TICK)
                    tage = len(np.unique(SES[Fm]))
                    for q in range(out.shape[0]):
                        a = out[q]; z = dict(TF=tf, Luecke_ATR=kd, Art=["FVG", "FVG+Impuls", "IFVG"][art], Stop="hinter Kerze 1 / Extrem" if voll else "hinter Luecke", Fenster=fen,
                                             Alter=f"{alter} Sitzung(en)", Einstieg=["Limit Kante", "Limit Mitte", "Beruehrung+1m"][modus], Filter=filt,
                                             Ziel=ZN[q % 3], Modus=["Regel", "gegen", "Muenze"][q // 3], Zonen_je_Tag=round(nz / max(tage, 1), 1))
                        for p_, lab in enumerate("LPT"): z[f"N_{lab}"] = int(a[p_, 2]); z[f"PF_{lab}"] = a[p_, 0] / max(a[p_, 1], 1e-9)
                        z["N"] = int(a[:, 2].sum()); z["PF"] = a[:, 0].sum() / max(a[:, 1].sum(), 1e-9); z["PF_brutto"] = brut[q, 0] / max(brut[q, 1], 1e-9)
                        z["Summe$"] = (a[:, 0].sum() - a[:, 1].sum()) * PV; rows.append(z)
    print(f"  TF {tf}m fertig {time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1) & (R.N_L >= 30) & (R.N_P >= 20) & (R.N_T >= 10)
R["robust"] = R.besteht & (R.PF_L > 1.1) & (R.PF_P > 1.1); R.to_csv(f"nacht/r268_{M}_fvg.csv.gz", index=False, float_format="%.3f")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
print(f"\n##### {M}: {(R.Modus == 'Regel').sum()} FVG-Varianten je Modus")
print(R.groupby("Modus").agg(bestanden=("besteht", "mean"), robust=("robust", "sum"), Median_PF=("PF", "median"), Median_PF_brutto=("PF_brutto", "median"), Trades_Median=("N", "median")).round(3).to_string())
for dim in ("TF", "Art", "Einstieg", "Stop", "Fenster", "Filter", "Ziel", "Luecke_ATR"):
    x = R.pivot_table(index=dim, columns="Modus", values="besteht", aggfunc="mean").round(3); x["PF_brutto_Regel"] = R[R.Modus == "Regel"].groupby(dim).PF_brutto.median().round(3)
    print(f"\n=== nach {dim}"); print(x.to_string())
X = R[(R.Modus == "Regel") & R.robust].sort_values("PF", ascending=False)
print(f"\n=== Robuste Regel-Varianten: {len(X)}"); print(X.head(12)[["TF", "Luecke_ATR", "Art", "Stop", "Fenster", "Alter", "Einstieg", "Filter", "Ziel", "N", "Zonen_je_Tag", "PF_L", "PF_P", "PF_T", "N_T"]].round(2).to_string(index=False))
