# Runde 287: Reel "smart.forexpips" - Vortageshoch ausfaden: Kurs laeuft ans Vortageshoch (PDH) -> Short knapp darunter, Stop knapp darueber, Ziel Vortagestief (PDL). Long am PDL gespiegelt.
# Vortag = RTH 09:30-16:00 NY (Variante: ganze Sitzung ab 18:00). Einstieg Limit bei PDH - b, Stop PDH + b, b = 0,05 / 0,1 / 0,2 x ATR14 (Tag). Fuellung nur bei Durchhandeln (1 Tick).
# Ziel: PDL | 2R | 4R. Je Tag und Seite nur die erste Beruehrung, Fenster 09:30-15:30 (Lucid, raus 16:00) oder 24h-Sitzung. Auch Tage, an denen der Kurs UEBER dem PDH eroeffnet, werden ausgelassen.
# Kontrollen: gegen (Ausbruch: gleiche Fuellung, Long, Stop/Ziel getauscht) | Muenze. MNQ, ES(MES), MGC 1m, 1 Mikro, 2,48 $ + 1 Tick bei Stop/Schluss. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
PV = {"MNQ": (2.0, 0.25), "ES": (5.0, 0.25), "MGC": (10.0, 0.1)}
@numba.njit
def sim(O, H, L, C, NM, TAGI, PDH, PDL, ATR, PER, bf, zielArt, fen, flipArr, tick, pv):
    out = np.zeros((3, 3)); n = len(C); i = 1
    usedH = -1; usedL = -1; z = 0
    while i < n - 1:
        t = TAGI[i]
        ok = (NM[i] >= 570 and NM[i] < 930) if fen == 0 else True
        if not ok or PDH[i] != PDH[i] or ATR[i] != ATR[i]: i += 1; continue
        b = bf * ATR[i]; d = 0
        if usedH != t and H[i] >= PDH[i] - b + tick and O[i] < PDH[i] - b: d = -1; ent = PDH[i] - b; st = PDH[i] + b; usedH = t
        elif usedL != t and L[i] <= PDL[i] + b - tick and O[i] > PDL[i] + b: d = 1; ent = PDL[i] + b; st = PDL[i] - b; usedL = t
        if d == 0: i += 1; continue
        risk = abs(ent - st)
        if risk < 4 * tick: i += 1; continue
        tp = (PDL[i] if d == -1 else PDH[i]) if zielArt == 0 else ent + d * zielArt * risk
        if (tp - ent) * d <= 0: i += 1; continue
        fl = flipArr[z % len(flipArr)]; z += 1; dd = d * fl
        sp, zp = (st, tp) if fl == 1 else (tp, st)
        k = i
        while True:
            if (dd == 1 and L[k] <= sp) or (dd == -1 and H[k] >= sp): aus = (sp if k == i else (min(O[k], sp) if dd == 1 else max(O[k], sp))) - dd * tick; break
            if k > i and ((dd == 1 and H[k] >= zp + tick) or (dd == -1 and L[k] <= zp - tick)): aus = zp; break
            if k + 1 >= n or TAGI[k + 1] != t or (fen == 0 and NM[k + 1] >= 960): aus = C[k] - dd * tick; break
            k += 1
        r = dd * (aus - ent) * pv - 2.48; p = PER[i]
        if r > 0: out[p, 0] += r
        else: out[p, 1] -= r
        out[p, 2] += 1; i = k + 1
    return out
rows = []; rng = np.random.default_rng(9)
for mk, (pv, tick) in PV.items():
    d = markt.lade(mk).reset_index(drop=True); ts = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    NM = (ts.dt.hour * 60 + ts.dt.minute).to_numpy().astype(np.int64); TAGI = d.tag.to_numpy().astype(np.int64); J = ts.dt.year.to_numpy()
    PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc")
    rth = (NM >= 570) & (NM < 960)
    for vt in ("RTH", "Sitzung"):
        g = d[rth] if vt == "RTH" else d
        dg = g.groupby("tag").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        tr = np.maximum(dg.h - dg.l, np.maximum(abs(dg.h - dg.c.shift()), abs(dg.l - dg.c.shift()))); atr = tr.rolling(14).mean()
        prev = pd.DataFrame({"pdh": dg.h.shift(), "pdl": dg.l.shift(), "atr": atr.shift()}, index=dg.index)
        m = prev.reindex(d.tag.to_numpy()); PDH, PDL, ATR = (m[x].to_numpy(np.float64) for x in ("pdh", "pdl", "atr"))
        for bf, za, fen in itertools.product((0.05, 0.1, 0.2), (0.0, 2.0, 4.0), (0, 1)):
            for mn, fa in (("mit (Fade)", np.ones(1, np.int64)), ("gegen (Ausbruch)", -np.ones(1, np.int64)), ("Muenze", rng.choice(np.array([-1, 1]), 5000))):
                a = sim(O, H, L, C, NM, TAGI, PDH, PDL, ATR, PER, bf, za, fen, fa, tick, pv)
                z = dict(Markt=mk, Vortag=vt, Puffer_ATR=bf, Ziel="PDL/PDH" if za == 0 else f"{za:.0f}R", Fenster="RTH" if fen == 0 else "24h", Modus=mn, N=int(a[:, 2].sum()))
                for p_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(a[p_, 0] / max(a[p_, 1], 1e-9), 2); z[f"${lab}"] = round(a[p_, 0] - a[p_, 1])
                rows.append(z)
    print(mk, "fertig", flush=True)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
R.to_csv("nacht/r287_vortageshoch.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400)
print(R.groupby(["Markt", "Modus"]).agg(Varianten=("N", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median"), Summe=("$L", "median")).round(2).to_string())
print("\nReel-Variante (Vortag RTH, Ziel PDL/PDH, RTH-Fenster):")
print(R[(R.Vortag == "RTH") & (R.Ziel == "PDL/PDH") & (R.Fenster == "RTH")].to_string(index=False))
for mk in PV:
    for mn in ("mit (Fade)", "gegen (Ausbruch)", "Muenze"):
        y = R[(R.Markt == mk) & (R.Modus == mn)].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(10)
        print(f"Auswahl-Test {mk} {mn}: Top-10 -> PF 2026 Median {y.PF_T.median():.2f}")
