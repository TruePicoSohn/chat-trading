# Runde 160: SYSTEMATISCHE Regel-Suche auf MBT-Ticks (2025 Lernen / 2026 Pruefen) mit ZUFALLS-NULLVERTEILUNG (gegen Mehrfachtest-Irrtum).
# Regel = Merkmal (aus Ticks, 1/5/15/60 Min) standardisiert mit Mittel/Streuung der letzten 7 Tage; Ereignis wenn z >= +T oder <= -T;
# Richtung mit/gegen das Merkmal; Haltedauer 5/15/30/60/120/240 Min; Sitzung (Asien 18-02, Europa 02-09:30, USA 09:30-16, alle).
# Einstieg Eroeffnung der naechsten Minute, Ausstieg Schluss nach H Minuten, keine Ueberlappung, Kosten 5 Bp je Runde.
# Nullverteilung: Ereignisreihe zufaellig zeitlich verschoben (1-30 Tage, Haeufung bleibt erhalten), 40 Laeufe -> wie gut ist die BESTE Regel reiner Zufall?
import numpy as np, pandas as pd, numba, itertools
F = pd.read_pickle("nacht/r156_F.pkl"); Z, jahr, ok, M = pd.read_pickle("nacht/r156_Z.pkl")
lc = np.log(M.c.to_numpy()); lo = np.log(M.o.fillna(M.c).to_numpy()); N = len(lc)
H_ = (5, 15, 30, 60, 120, 240)
fw = {h: np.r_[lc[h:], np.full(h, np.nan)] - np.r_[lo[1:], np.nan] for h in H_}          # log(c[t+h]) - log(o[t+1])
fw = {h: (np.r_[lc[h:], np.full(h, np.nan)] - np.r_[lo[1:], [np.nan]]) * 1e4 for h in H_}
hr = pd.to_datetime(M.index.to_numpy() * 60, unit="s", utc=True).tz_convert("America/New_York"); mm = (hr.hour * 60 + hr.minute).to_numpy()
SES = {"alle": np.ones(N, bool), "Asien 18-02": (mm >= 1080) | (mm < 120), "Europa 02-09:30": (mm >= 120) & (mm < 570), "USA 09:30-16": (mm >= 570) & (mm < 960)}
cols = [c for c in F.columns if c != "Stunde NY"]
X = F[cols].replace([np.inf, -np.inf], np.nan)
Zs = ((X - X.rolling(10080, min_periods=2000).mean().shift(1)) / X.rolling(10080, min_periods=2000).std().shift(1)).to_numpy()
okv = ok & np.isfinite(lc)
y25 = jahr == 2025; y26 = jahr == 2026
@numba.njit(cache=True)
def greedy(ev_idx, h, f, y25, y26):
    last = -10**9; s25 = 0.0; q25 = 0.0; n25 = 0; s26 = 0.0; q26 = 0.0; n26 = 0
    for i in ev_idx:
        if i - last < h: continue
        v = f[i]
        if v != v: continue
        last = i
        if y25[i]: s25 += v; q25 += v * v; n25 += 1
        elif y26[i]: s26 += v; q26 += v * v; n26 += 1
    return n25, s25, q25, n26, s26, q26
def alle_regeln(shift=0):
    out = []
    for ci, c in enumerate(cols):
        z = np.roll(Zs[:, ci], shift) if shift else Zs[:, ci]
        for T in (2.0, 3.0, 4.0):
            for sgn in (1, -1):
                base = (z * sgn >= T) & okv
                for sn, sm in SES.items():
                    idx = np.flatnonzero(base & sm)
                    if len(idx) < 30: continue
                    for dr in (1, -1):        # 1 = in Richtung des Merkmals (bei sgn), -1 = dagegen
                        d = dr * sgn
                        for h in H_:
                            f = fw[h] * d - 5.0
                            n25, s25, q25, n26, s26, q26 = greedy(idx, h, f, y25, y26)
                            if n25 < 30 or n26 < 20: continue
                            m25 = s25 / n25; m26 = s26 / n26
                            t25 = m25 / np.sqrt(max(q25 / n25 - m25 ** 2, 1e-9) / n25); t26 = m26 / np.sqrt(max(q26 / n26 - m26 ** 2, 1e-9) / n26)
                            out.append((c, T, "hoch" if sgn == 1 else "tief", sn, "mit" if dr == 1 else "gegen", h, n25, m25, t25, n26, m26, t26))
    return pd.DataFrame(out, columns=["merkmal", "T", "extrem", "sitzung", "richtung", "H", "n25", "bp25", "t25", "n26", "bp26", "t26"])
R = alle_regeln(); R.to_pickle("nacht/r160_R.pkl")
def kennz(D):
    both = D[(D.t25 > 2) & (D.t26 > 2)]
    sel = D[D.t25 > 3]                              # Auswahl nur nach 2025
    return len(D), len(both), (sel.bp26 > 0).mean() if len(sel) else np.nan, sel.bp26.mean() if len(sel) else np.nan, np.minimum(D.bp25, D.bp26).max()
k = kennz(R); print(f"ECHT: {k[0]} Regeln | beide Jahre t>2: {k[1]} | Auswahl t25>3 -> 2026 im Plus {k[2]:.0%}, Ø {k[3]:+.1f} Bp | beste min(Bp25,Bp26) {k[4]:+.1f}", flush=True)
rng = np.random.default_rng(1); NUL = []
for r_ in range(40):
    D = alle_regeln(int(rng.integers(1440, 30 * 1440))); kk = kennz(D); NUL.append(kk)
    print(f"  Null {r_:2d}: beide t>2: {kk[1]:4d} | Auswahl -> 2026 im Plus {kk[2]:.0%} Ø {kk[3]:+.1f} | beste min {kk[4]:+.1f}", flush=True)
NU = pd.DataFrame(NUL, columns=["n", "beide", "plus26", "bp26", "bestmin"])
print(f"\nNULL (40 Laeufe): 'beide t>2' Median {NU.beide.median():.0f}, 95%-Wert {NU.beide.quantile(0.95):.0f} | beste min Median {NU.bestmin.median():+.1f}, 95% {NU.bestmin.quantile(0.95):+.1f}")
print(f"ECHT liegt bei 'beide t>2' ueber {(NU.beide < k[1]).mean():.0%} der Null-Laeufe, bei 'beste min' ueber {(NU.bestmin < k[4]).mean():.0%}")
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
print("\n== Regeln mit t>2 in BEIDEN Jahren (echt):")
print(R[(R.t25 > 2) & (R.t26 > 2)].sort_values("bp26", ascending=False).round(2).to_string(index=False))
NU.to_pickle("nacht/r160_null.pkl")
