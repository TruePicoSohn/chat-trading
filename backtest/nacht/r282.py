# Runde 282: "Simple Harmonic Pattern Strategy" (TradingView, XABCD Gartley/Bat/Butterfly/Crab) - exakter Nachbau + ehrlicher Test.
# Zigzag aus ta.pivothigh/-low(n,n) (bestaetigt n Kerzen spaeter), gleiche Richtung -> extremeren Pivot ersetzen. Muster auf den letzten 5 Pivots bei jedem neuen Pivot,
# >= minMatch von 4 Verhaeltnissen (Toleranz 0,10). Einstieg Markt naechste Kerze (Pine-Standard), Stop X -/+ 0,25 ATR14, Ziel D +/- RR x |D - Stop|, Cooldown 5 Kerzen,
# pyramiding 1 -> Gegensignal dreht die Position. Varianten: Zeitebene 5/15/60m, Pivot-Laenge 3/4/6/10, minMatch 3/4, RR 1/2/3, 24h (Original) oder Lucid (Einstieg 09:30-15:30 NY, flat 16:45).
# Kontrollen: gegen (Richtung umgedreht) | "Chart-Illusion": Einstieg zum Preis von D (so sieht es auf dem Chart aus, unmoeglich).
# MNQ + MGC, 1 Mikro, Kosten 2,48 $ je Runde + 1 Tick je Seite. Lernen 21-23 | Pruefen 24-25 | Test 2026.
import sys, itertools, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt
t0 = time.time()
PV = {"MNQ": (2.0, 0.25), "MGC": (10.0, 0.1)}
REG = {"Gartley": ((.618, .618), (.382, .886), (1.13, 1.618), (.786, .786)), "Bat": ((.382, .5), (.382, .886), (1.618, 2.618), (.886, .886)),
       "Butterfly": ((.786, .786), (.382, .886), (1.618, 2.618), (1.27, 1.618)), "Crab": ((.382, .618), (.382, .886), (2.24, 3.618), (1.618, 1.618))}
def muster(H, L, n, minM, tol=0.10):
    N = len(H); pp, pb, pd_ = [], [], []; sig = []          # (Bestaetigungs-Bar, Richtung, X, D)
    hh = pd.Series(H); ll = pd.Series(L)
    lmaxH = hh.shift(1).rolling(n).max().to_numpy(); rmaxH = hh[::-1].shift(1).rolling(n).max()[::-1].to_numpy()
    lminL = ll.shift(1).rolling(n).min().to_numpy(); rminL = ll[::-1].shift(1).rolling(n).min()[::-1].to_numpy()
    isPH = (H > lmaxH) & (H >= rmaxH); isPL = (L < lminL) & (L <= rminL)
    def push(p, b, d):
        if pd_ and pd_[-1] == d:
            if (d == 1 and p > pp[-1]) or (d == -1 and p < pp[-1]): pp[-1] = p; pb[-1] = b
        else: pp.append(p); pb.append(b); pd_.append(d)
        if len(pd_) > 20: pp.pop(0); pb.pop(0); pd_.pop(0)
    for i in range(n, N):
        c = i - n; neu = False
        if isPH[c]: push(H[c], c, 1); neu = True
        if isPL[c]: push(L[c], c, -1); neu = True
        if neu and len(pd_) >= 5:
            X, A, B, C, D = pp[-5:]
            XA, AB, BC, CD, XD = abs(A - X), abs(B - A), abs(C - B), abs(D - C), abs(D - X)
            if XA > 0 and AB > 0 and BC > 0:
                r = (AB / XA, BC / AB, CD / BC, XD / XA)
                best = max(sum(lo - tol <= v <= hi + tol for v, (lo, hi) in zip(r, g)) for g in REG.values())
                if best >= minM: sig.append((i, 1 if pd_[-1] == -1 else -1, X, D))
    return sig
@numba.njit
def sim(sb, sd, sx, sdp, flip, illus, O, H, L, C, ATR, NM, TAG, PER, lucid, RR, kost, tick, pv):
    out = np.zeros((3, 3)); n = len(C); pos = 0; px = 0.0; st = 0.0; tp = 0.0; lastE = -999; z = 0; pe = 0
    for i in range(1, n):
        # Ausstieg laufender Position auf Kerze i
        if pos != 0:
            aus = np.nan
            if (pos > 0 and L[i] <= st) or (pos < 0 and H[i] >= st): aus = (min(O[i], st) if pos > 0 else max(O[i], st)) - pos * tick
            elif (pos > 0 and H[i] >= tp + tick) or (pos < 0 and L[i] <= tp - tick): aus = max(O[i], tp) if pos > 0 else min(O[i], tp)
            elif lucid and (TAG[i] != TAG[i - 1] or NM[i] >= 1005): aus = (O[i] if TAG[i] != TAG[i - 1] else C[i]) - pos * tick
            if aus == aus:
                r = pos * (aus - px) * pv - kost; p = PER[pe]
                if r > 0: out[p, 0] += r
                else: out[p, 1] -= r
                out[p, 2] += 1; pos = 0
        # Signal auf Kerze i-1 bestaetigt -> Einstieg Eroeffnung i
        while z < len(sb) and sb[z] < i - 1: z += 1
        if z < len(sb) and sb[z] == i - 1:
            d = sd[z] * flip; b = i - 1
            if b - lastE >= 5 and d != pos and not (lucid and (NM[i] < 570 or NM[i] >= 930 or TAG[i] != TAG[b])):
                if pos != 0:                                      # Umkehr
                    aus = O[i] - pos * tick; r = pos * (aus - px) * pv - kost; p = PER[pe]
                    if r > 0: out[p, 0] += r
                    else: out[p, 1] -= r
                    out[p, 2] += 1
                s_ = sx[z] - sd[z] * 0.25 * ATR[b]; risk = abs(sdp[z] - s_); t_ = sdp[z] + sd[z] * RR * risk
                if flip < 0: s_, t_ = t_, s_                     # gegen: Stop/Ziel getauscht (Spiegel)
                pos = d; px = sdp[z] if illus else O[i] + d * tick; st = s_; tp = t_; lastE = b; pe = i
                # Einstieg auf Kerze i sofort pruefen (Stop/Ziel ab derselben Kerze wie Pine mit Bar Magnifier grob)
    return out
rows = []
for m, (pv, tick) in PV.items():
    d = markt.lade(m).reset_index(drop=True); d["ts"] = pd.to_datetime(d.t, unit="s", utc=True)
    for tf in ("5min", "15min", "60min"):
        b = d.set_index("ts").resample(tf, label="left", closed="left").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), tag=("tag", "last")).dropna().reset_index()
        O, H, L, C = (b[x].to_numpy(np.float64) for x in "ohlc"); ny = b.ts.dt.tz_convert("America/New_York")
        NM = (ny.dt.hour * 60 + ny.dt.minute).to_numpy().astype(np.int64); TAG = b.tag.to_numpy().astype(np.int64); J = ny.dt.year.to_numpy()
        PER = np.where(J <= 2023, 0, np.where(J <= 2025, 1, 2)).astype(np.int64)
        tr = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); ATR = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        for zn, mm in itertools.product((3, 4, 6, 10), (3, 4)):
            S = muster(H, L, zn, mm)
            if len(S) < 30: continue
            sb, sd, sx, sdp = (np.array([s[k] for s in S]) for k in range(4)); sb = sb.astype(np.int64); sd = sd.astype(np.int64)
            for lucid, RR, (mod, fl, il) in itertools.product((False, True), (1.0, 2.0, 3.0), (("mit", 1, False), ("gegen", -1, False), ("Chart-Illusion", 1, True))):
                a = sim(sb, sd, sx.astype(np.float64), sdp.astype(np.float64), fl, il, O, H, L, C, ATR, NM, TAG, PER, lucid, RR, 2.48, tick, pv)
                z = dict(Markt=m, TF=tf, Pivot=zn, minMatch=mm, Lucid=lucid, RR=RR, Modus=mod, Muster=len(S), N=int(a[:, 2].sum()))
                for p_, lab in enumerate("LPT"): z[f"PF_{lab}"] = round(a[p_, 0] / max(a[p_, 1], 1e-9), 2); z[f"${lab}"] = round(a[p_, 0] - a[p_, 1])
                rows.append(z)
        print(m, tf, f"{time.time() - t0:.0f}s", flush=True)
R = pd.DataFrame(rows); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
R.to_csv("nacht/r282_harmonic.csv", index=False); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
print(R.groupby(["Markt", "Modus"]).agg(Varianten=("N", "size"), bestanden=("besteht", "mean"), Median_PF_L=("PF_L", "median"), Median_PF_P=("PF_P", "median"), Median_PF_T=("PF_T", "median")).round(2).to_string())
print("\nOriginal-Einstellung (Pivot 4, minMatch 3, RR 2, 24h):")
print(R[(R.Pivot == 4) & (R.minMatch == 3) & (R.RR == 2) & (~R.Lucid)].drop(columns=["Pivot", "minMatch", "RR", "Lucid"]).to_string(index=False))
for m in PV:
    for mod in ("mit", "gegen"):
        y = R[(R.Markt == m) & (R.Modus == mod)].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); y = y.sort_values("s", ascending=False).head(20)
        print(f"Auswahl-Test {m} {mod}: Top-20 nach Lernen+Pruefen -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
print("\nBeste 'mit' nach min(PF_L,PF_P):")
y = R[R.Modus == "mit"].copy(); y["s"] = np.minimum(y.PF_L, y.PF_P); print(y.sort_values("s", ascending=False).head(12).to_string(index=False))
