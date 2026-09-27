# Runde 258: PRUEFUNG Gold-Bot - unabhaengige Python-Umsetzung der Pine-Logik (pine/mgc-gold-bot.pine), Minute fuer Minute,
# Vergleich der Signale (Datum, Schlussminute, Richtung) je Baustein mit der Maschine (r256/r257, Bausteine aus r257_MGC.pkl).
import sys, os; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
os.environ["MARKT"] = "MGC"
import numpy as np, pandas as pd
NS = {}; exec(open("nacht/r256.py").read().split("rows = []; rng")[0], NS)
T, O, H, L, C, V, MP, SD = (NS[x] for x in ("T", "O", "H", "L", "C", "V", "MP", "SD")); N = len(T)
ny = NS["ny"]; NM = (ny.hour * 60 + ny.minute).to_numpy(); SM = (NM + 1) % 1440; DT = ny.strftime("%Y-%m-%d").to_numpy()
K = pd.read_pickle("nacht/r257_MGC.pkl")["K"]
# ---------------- Maschine: Signale der gewaehlten Varianten (Einstiegs-Fenster wie in der Maschine)
MASCH = {}
kurz = {"ORB-Fehlausbruch RTH-Open": "F", "Range-Ausbruch+Vol": "R", "VWAP-Kreuz": "V", "Asien-Range Ausbruch": "A", "MACD-Kreuz": "M", "Pinbar": "P"}
for r in K.itertuples():
    S, e, bh, bl, bm, atrtf = NS["merkmale2"](r.TF); s0, s1, s2 = [x for x in NS["SESS"] if x[0] == r.Sitzung][0][1:]
    j = np.flatnonzero(S[r.Signal] != 0); j = j[(MP[e[j]] >= s0) & (MP[e[j]] < s1)]
    MASCH[kurz[r.Familie]] = {(DT[e[q]], int(NM[e[q]]), int(S[r.Signal][q])) for q in j}
# ---------------- Pine-Logik (Trend-Score wie Pine: 60m ganze Stunden, 4h ab 18:00-Sitzung)
ema = lambda x, n: pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy(); sma = lambda x, n: pd.Series(x).rolling(n).mean().to_numpy()
def donch(c, n):
    hi = pd.Series(c).rolling(n).max().shift(1).to_numpy(); lo = pd.Series(c).rolling(n).min().shift(1).to_numpy(); out = np.zeros(len(c)); cur = 0.0
    for i in range(len(c)):
        if not np.isnan(lo[i]):
            cur = -1.0 if c[i] <= lo[i] else (1.0 if c[i] >= hi[i] else cur)
        out[i] = cur
    return out
g = pd.DataFrame({"k": T // 3600, "c": C}).groupby("k").c.last(); c60 = g.to_numpy(); s50 = sma(c60, 50)
mL = ema(c60, 12) - ema(c60, 26); st = np.sign(c60 - s50) + np.sign(mL - ema(mL, 9)) + donch(c60, 20) + np.sign(c60 / np.r_[np.full(16, np.nan), c60[:-16]] - 1) + np.sign(ema(c60, 5) - ema(c60, 13))
V60 = np.nan_to_num(np.vstack([np.sign(s50 - sma(c60, 200)), np.sign(sma(c60, 10) - s50), donch(c60, 50), np.sign(mL - ema(mL, 9)), np.where(st >= 4, 1.0, np.where(st <= -4, -1.0, 0.0))]))
p60 = np.searchsorted(g.index.to_numpy(), T // 3600) - 1; P60 = np.where(p60[:, None] >= 0, V60.T[np.maximum(p60, 0)], 0.0)
SES = SD; k240 = SES * 6 + ((NM - 1080) % 1440) // 240; g4 = pd.DataFrame({"k": k240, "c": C}).groupby("k").c.last(); v4 = np.nan_to_num(np.sign(g4.to_numpy() - sma(g4.to_numpy(), 50)))
p4 = np.searchsorted(g4.index.to_numpy(), k240) - 1; tr4s = np.where(p4 >= 0, v4[np.maximum(p4, 0)], 0.0)
TREND = P60[:, :4].sum(1) + np.where(P60[:, 4] == tr4s, P60[:, 4], 0.0)
score3 = lambda i, d: d != 0 and np.sign(TREND[i]) == d and abs(TREND[i]) >= 3
PINE = {k: set() for k in "FRVAMP"}
# Zustand
agg = {n: dict(o=np.nan, h=np.nan, l=np.nan, v=0.0, O=[], H=[], L=[], C=[], V=[]) for n in (5, 15, 60)}
slotV = {}; pv = vv = 0.0; vw60prev = c60prev = np.nan; b4 = None; c4 = e4 = np.nan; tr4 = 0.0
m12 = m26 = msig = mhPrev = np.nan; fH = fL = aH = aL = np.nan; fFertig = False
for i in range(N):
    neu = i == 0 or SES[i] != SES[i - 1]
    fertig = {}
    for n, a in agg.items():
        if (T[i] // 60) % n == 0 or np.isnan(a["o"]): a["o"], a["h"], a["l"], a["v"] = O[i], H[i], L[i], V[i]
        else: a["h"] = max(a["h"], H[i]); a["l"] = min(a["l"], L[i]); a["v"] += V[i]
        fertig[n] = ((T[i] + 60) // 60) % n == 0
        if fertig[n]:
            for kk, val in (("O", a["o"]), ("H", a["h"]), ("L", a["l"]), ("C", C[i]), ("V", a["v"])):
                a[kk].append(val); a[kk] = a[kk][-40:]
            a["o"] = np.nan
    rvol60 = np.nan
    if fertig[60]:
        hs = slotV.setdefault(SM[i], [])
        if len(hs) >= 10: rvol60 = agg[60]["V"][-1] / max(np.mean(hs), 1e-9)
        hs.append(agg[60]["V"][-1]); slotV[SM[i]] = hs[-20:]
    if neu: pv = vv = 0.0
    pv += (H[i] + L[i] + C[i]) / 3 * V[i]; vv += V[i]; vwap = pv / vv if vv > 0 else C[i]
    bN = T[i] // 14400
    if b4 is None: b4 = bN
    if bN != b4:
        eN = c4 if np.isnan(e4) else e4 + 2 / 51 * (c4 - e4); tr4 = 0.0 if np.isnan(e4) else np.sign(eN - e4); e4 = eN; b4 = bN
    c4 = C[i]
    mh = np.nan
    if fertig[60]:
        c = C[i]; m12 = c if np.isnan(m12) else m12 + 2 / 13 * (c - m12); m26 = c if np.isnan(m26) else m26 + 2 / 27 * (c - m26)
        md = m12 - m26; msig = md if np.isnan(msig) else msig + 2 / 10 * (md - msig); mh = md - msig
    if neu: fH = fL = aH = aL = np.nan; fFertig = False
    if 500 <= NM[i] < 530: fH = H[i] if np.isnan(fH) else max(fH, H[i]); fL = L[i] if np.isnan(fL) else min(fL, L[i])
    if NM[i] >= 1080 or NM[i] < 120: aH = H[i] if np.isnan(aH) else max(aH, H[i]); aL = L[i] if np.isnan(aL) else min(aL, L[i])
    sm = SM[i]; key = lambda d: (DT[i + 1] if i + 1 < N else DT[i], int(sm), d)
    a5, a60, a15 = agg[5], agg[60], agg[15]
    if fertig[5] and not fFertig and not np.isnan(fH) and 530 <= sm < 800:
        roh = -1 if (a5["H"][-1] > fH and a5["C"][-1] < fH) else (1 if (a5["L"][-1] < fL and a5["C"][-1] > fL) else 0)
        if roh != 0:
            fFertig = True
            if score3(i, roh) and 500 <= sm < 810: PINE["F"].add(key(roh))
    if fertig[60]:
        c6 = a60["C"][-1]; n6 = len(a60["C"])
        if n6 >= 9 and not np.isnan(rvol60) and rvol60 >= 2 and 655 <= sm < 810:
            hh = max(a60["H"][-9:-1]); ll = min(a60["L"][-9:-1]); d = 1 if c6 > hh else (-1 if c6 < ll else 0)
            if d: PINE["R"].add(key(d))
        if not np.isnan(rvol60) and rvol60 >= 1 and not np.isnan(c60prev) and 655 <= sm < 810:
            roh = 1 if (c6 > vwap and c60prev <= vw60prev) else (-1 if (c6 < vwap and c60prev >= vw60prev) else 0)
            if roh != 0 and roh == tr4: PINE["V"].add(key(roh))
        if not np.isnan(mh) and not np.isnan(mhPrev) and 500 <= sm < 655:
            roh = 1 if (mh > 0 and mhPrev <= 0) else (-1 if (mh < 0 and mhPrev >= 0) else 0)
            if roh != 0 and roh == tr4: PINE["M"].add(key(roh))
        vw60prev = vwap; c60prev = c6; mhPrev = mh
    if fertig[5] and len(a5["C"]) >= 2 and not np.isnan(aH) and 655 <= sm < 810:
        c5, cp5 = a5["C"][-1], a5["C"][-2]; roh = 1 if (c5 > aH and cp5 <= aH) else (-1 if (c5 < aL and cp5 >= aL) else 0)
        if score3(i, roh): PINE["A"].add(key(roh))
    if fertig[15] and len(a15["C"]) >= 10 and 500 <= sm < 655:
        o_, h_, l_, c_ = a15["O"][-1], a15["H"][-1], a15["L"][-1], a15["C"][-1]; rg = max(h_ - l_, 0.1)
        lw = (min(o_, c_) - l_) / rg; uw = (h_ - max(o_, c_)) / rg
        roh = 1 if (lw >= 0.6 and l_ <= min(a15["L"][-10:])) else (-1 if (uw >= 0.6 and h_ >= max(a15["H"][-10:])) else 0)
        if score3(i, roh): PINE["P"].add(key(roh))
print("Baustein | Maschine | Pine-Logik | gleich | nur Maschine | nur Pine")
for k in "FRVAMP":
    a, b = MASCH.get(k, set()), PINE[k]; gl = len(a & b)
    print(f"  {k} | {len(a):4d} | {len(b):4d} | {gl:4d} ({gl / max(len(a), 1):.0%}) | {len(a - b):3d} | {len(b - a):3d}   Beispiele nur Maschine {sorted(a - b)[:3]} | nur Pine {sorted(b - a)[:3]}")
