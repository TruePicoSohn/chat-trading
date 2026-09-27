# Runde 277: BREAKOUT + RETEST + FLIP (Short von DanielHolmesTrades) - MNQ 1m 10/2021-09/2026.
# 1) Struktur nach Sitzungseroeffnung: Box NY 09:30-10:00, NY 09:30-10:30, London 03:00-04:00. 2) Support/Resistance = Box-Tief/-Hoch.
# 3) Ausbruch = erster 5m-Schluss ausserhalb; Retest = spaetere 5m-Kerze beruehrt das gebrochene Level wieder (<= 1 Tick), innerhalb 12 Kerzen,
#    ungueltig bei 5m-Schluss zurueck unter die Box-Mitte. 4) Einstieg auf dem "Flip": erste 5m-Kerze ab dem Retest, die in Ausbruchsrichtung schliesst.
# Vergleich: direkter Einstieg beim Ausbruch (ohne Retest). Stop: Retest-Extrem bzw. andere Box-Seite (+2 Ticks) oder fest 30 Pkt. Ziel 2R/3R/16:00.
# Filter keiner / Trend-Score>=3. Kontrollen gegen/Muenze. Kosten 2,48 $ + 1 Tick je Seite. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
t0 = time.time(); TICK = 0.25
d = markt.lade("MNQ").reset_index(drop=True); T = d.t.to_numpy(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); N = len(T)
ny = pd.to_datetime(T, unit="s", utc=True).tz_convert("America/New_York"); NM = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64)
SES = d.tag.to_numpy().astype(np.int64); J = ny.year.to_numpy(); PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
from trend5 import trend_minute
TT = trend_minute("MNQ").reindex(T + 60).fillna(0).to_numpy()
k5 = T // 300; B = pd.DataFrame({"k": k5, "o": O, "h": H, "l": L, "c": C, "i": np.arange(N)}).groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), il=("i", "last"))
o5, h5, l5, c5, il5 = (B[x].to_numpy() for x in ("o", "h", "l", "c", "il")); s5 = SES[il5]; m5 = (NM[il5] + 1) % 1440
BOXEN = {"NY 09:30-10:00": (570, 600, 900), "NY 09:30-10:30": (570, 630, 900), "London 03:00-04:00": (180, 240, 480)}
def signale(b0, b1, bend):
    out = []
    st = np.flatnonzero(np.r_[True, s5[1:] != s5[:-1]]); en = np.r_[st[1:], len(s5)]
    for a, b in zip(st, en):
        mm = m5[a:b]; bx = (mm > b0) & (mm <= b1)
        if bx.sum() < (b1 - b0) // 5 * 0.8: continue
        bh, bl = h5[a:b][bx].max(), l5[a:b][bx].min(); mid = (bh + bl) / 2
        for j in range(a, b):
            if not (b1 < m5[j] <= bend): continue
            dd = 1 if c5[j] > bh else (-1 if c5[j] < bl else 0)
            if dd == 0: continue
            lvl = bh if dd == 1 else bl
            out.append(("direkt", il5[j] + 1, dd, bl - 2 * TICK if dd == 1 else bh + 2 * TICK, il5[j]))
            rt = -1; ext = np.nan
            for k in range(j + 1, min(j + 13, b)):
                if (dd == 1 and c5[k] < mid) or (dd == -1 and c5[k] > mid): break
                if rt < 0 and ((dd == 1 and l5[k] <= lvl + TICK) or (dd == -1 and h5[k] >= lvl - TICK)): rt = k; ext = l5[k] if dd == 1 else h5[k]
                if rt >= 0:
                    ext = min(ext, l5[k]) if dd == 1 else max(ext, h5[k])
                    if (dd == 1 and c5[k] > o5[k] and c5[k] > lvl) or (dd == -1 and c5[k] < o5[k] and c5[k] < lvl):
                        out.append(("Retest+Flip", il5[k] + 1, dd, ext - 2 * TICK * dd, il5[k])); break
            break
    return out
@numba.njit
def sim(E, D, SL, flips, R, fest, O, H, L, C, NM, SES, PER, kost, tick):
    out = np.zeros((3, 3)); frei = 0; n = len(C)
    for z in range(len(E)):
        f = E[z]
        if f >= n or f < frei or SES[f] != SES[f - 1]: continue
        dd = D[z] * flips[z]; px = O[f] + dd * tick
        dist = 30.0 if fest else abs(px - SL[z])
        if dist < 4 * tick: continue
        st = px - dd * dist; tp = px + dd * R * dist; k = f
        while True:
            if (dd > 0 and L[k] <= st) or (dd < 0 and H[k] >= st): aus = (min(O[k], st) if dd > 0 else max(O[k], st)) - dd * tick; break
            if R > 0 and k > f and ((dd > 0 and H[k] >= tp + tick) or (dd < 0 and L[k] <= tp - tick)): aus = tp; break
            if k + 1 >= n or SES[k + 1] != SES[f] or NM[k + 1] >= 960: aus = C[k] - dd * tick; break
            k += 1
        r = dd * (aus - px) * 2.0 - kost; p = PER[f]
        if r > 0: out[p, 0] += r
        else: out[p, 1] -= r
        out[p, 2] += 1; frei = k + 1
    return out
pf = lambda a: a[0] / max(a[1], 1e-9)
rng = np.random.default_rng(3); rows = []
for bn, (b0, b1, bend) in BOXEN.items():
    S = pd.DataFrame(signale(b0, b1, bend), columns=["art", "e", "d", "sl", "sig"])
    for art, g in S.groupby("art"):
        for filt in ("keiner", "Trend"):
            x = g if filt == "keiner" else g[(np.sign(TT[g.sig.to_numpy()]) == g.d) & (np.abs(TT[g.sig.to_numpy()]) >= 3)]
            if len(x) < 60: continue
            E, D, SLv = x.e.to_numpy(np.int64), x.d.to_numpy(np.int64), x.sl.to_numpy()
            for mod, fl in (("mit", np.ones(len(x), np.int64)), ("gegen", -np.ones(len(x), np.int64)), ("Muenze", rng.choice(np.array([-1, 1]), len(x)))):
                for R, fest in itertools.product((2.0, 3.0, 0.0), (False, True)):
                    a = sim(E, D, SLv, fl, R, fest, O, H, L, C, NM, SES, PER, 2.48, TICK)
                    rows.append(dict(Box=bn, Einstieg=art, Filter=filt, Modus=mod, Ziel=R, Stop="fest 30" if fest else "Struktur", N=int(a[:, 2].sum()),
                                     PF_L=pf(a[0]), PF_P=pf(a[1]), PF_T=pf(a[2]), N_T=int(a[2, 2]), Summe=round(a[:, 0].sum() - a[:, 1].sum())))
R_ = pd.DataFrame(rows); R_["besteht"] = (R_.PF_L > 1) & (R_.PF_P > 1) & (R_.PF_T > 1)
R_.to_csv("nacht/r277_breakout_retest.csv", index=False, float_format="%.3f"); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
print(R_.pivot_table(index=["Box", "Einstieg"], columns="Modus", values="besteht", aggfunc="mean").round(2).to_string())
print(); print(R_[R_.Modus == "mit"].sort_values(["Box", "Einstieg", "PF_L"], ascending=[True, True, False]).groupby(["Box", "Einstieg"]).head(3)[["Box", "Einstieg", "Filter", "Ziel", "Stop", "N", "PF_L", "PF_P", "PF_T", "N_T", "Summe"]].round(2).to_string(index=False))
print(f"\nLaufzeit {time.time() - t0:.0f}s")
