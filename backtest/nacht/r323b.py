# Runde 323b: Zweit-Umsetzung von B (Brooks Ausbruch-Ruecklauf) und N (NFP-Fade) als Minuten-Zustandsmaschine wie im Pine-Script -> Abgleich mit dem Rahmen.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt, kalender
d = markt.lade("MNQ")[["t", "o", "h", "l", "c"]].reset_index(drop=True)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); nym = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); heute = ny.dt.strftime("%Y-%m-%d").to_numpy()
O, H, L, C = (d[k].to_numpy() for k in "ohlc"); NFP = set(kalender.NFP)
tB = []; tN = []
orH = orL = vorH = vorL = bHi = bLo = np.nan; bu = bd = fertigB = False; sigBar = -1; sigDir = 0; sigH = sigL = np.nan; posB = 0; einB = -1; pB = 0.0
nfpOpen = np.nan; posN = 0; pN = 0.0
for i in range(len(d)):
    m = nym[i]
    if m == 570: orH = orL = vorH = vorL = np.nan; bu = bd = fertigB = False; sigBar = -1; sigDir = 0
    k15 = (m - 570) // 15
    if 570 <= m < 930:
        if sigBar >= 0 and k15 == sigBar + 1 and not fertigB and posB == 0:
            if sigDir > 0 and H[i] > sigH: posB = 1; einB = i; pB = C[i]; fertigB = True; tagB = heute[i]
            elif sigDir < 0 and L[i] < sigL: posB = -1; einB = i; pB = C[i]; fertigB = True; tagB = heute[i]
        if sigBar >= 0 and k15 > sigBar + 1: fertigB = True
        if (m - 570) % 15 == 0: bHi, bLo = H[i], L[i]
        else: bHi, bLo = max(bHi, H[i]), min(bLo, L[i])
        if (m - 570) % 15 == 14:
            if k15 < 6: orH = bHi if np.isnan(orH) else max(orH, bHi); orL = bLo if np.isnan(orL) else min(orL, bLo)
            else:
                bu = bu or C[i] > orH; bd = bd or C[i] < orL
                if k15 > 6 and sigBar < 0 and k15 <= 22:
                    if bu and not bd and bLo > orH and bLo < vorL and bHi < vorH: sigBar, sigDir, sigH = k15, 1, bHi
                    elif bd and not bu and bHi < orL and bHi > vorH and bLo > vorL: sigBar, sigDir, sigL = k15, -1, bLo
            vorH, vorL = bHi, bLo
    if posB != 0 and (i - einB == 60 or m == 959):
        tB.append((tagB, posB, (C[i] - pB) * posB - 1.74)); posB = 0
    if heute[i] in NFP:
        if m == 510: nfpOpen = O[i]
        if m == 524 and not np.isnan(nfpOpen) and posN == 0 and C[i] != nfpOpen: posN = -1 if C[i] > nfpOpen else 1; pN = C[i]; tagN = heute[i]
    if posN != 0 and m == 959: tN.append((tagN, posN, (C[i] - pN) * posN - 1.74)); posN = 0; nfpOpen = np.nan
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
for nm, tt in (("B", tB), ("N", tN)):
    T = pd.DataFrame(tt, columns=["tag", "dr", "pkt"]); per = np.where(T.tag < "2024", 0, np.where(T.tag < "2026", 1, 2))
    print(f"{nm} Zweit-Umsetzung: {len(T)} Trades PF {pf(T.pkt[per == 0].values):.2f}/{pf(T.pkt[per == 1].values):.2f}/{pf(T.pkt[per == 2].values):.2f} Summe {T.pkt.sum() * 2:+,.0f} $")
    T.to_csv(f"nacht/r323b_{nm}.csv", index=False)
# Abgleich B mit Rahmen
from rahmen304 import matrizen, sim, pf
exec(open("nacht/r314b.py").read().split("def lauf_")[0].split("rng = np.random.default_rng(14)")[1].replace('X = matrizen("MNQ")', 'X = matrizen("MNQ")'))
X = matrizen("MNQ"); O, H, L, C = X["O"], X["H"], X["L"], X["C"]; S, M = C.shape; r0, e = X["r0"], X["end"]; j = np.arange(M)[None, :]
enB, drB = signal(15, 90); R = pd.DataFrame(dict(tag=X["datum"].strftime("%Y-%m-%d"), dr=drB))[drB != 0]
TB = pd.DataFrame(tB, columns=["tag", "dr", "pkt"]); z = TB.merge(R, on="tag", how="outer", suffixes=("_pine", "_rahmen"), indicator=True)
print(f"B Abgleich: Rahmen {len(R)} | gleich {((z._merge == 'both') & (z.dr_pine == z.dr_rahmen)).sum()} | nur Pine-Logik {(z._merge == 'left_only').sum()} | nur Rahmen {(z._merge == 'right_only').sum()}")
print(z[z._merge != "both"].head(10).to_string(index=False))
