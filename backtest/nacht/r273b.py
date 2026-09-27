# Runde 273b: Kosten-Empfindlichkeit der einzigen Impuls-Scalp-Familie (Impuls 1,5 ATR, duenn, Schluss am Extrem, RTH, Limit an der Kerzenmitte).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
exec(open("nacht/r273.py").read().split("ZIEL = np.array")[0])
ZIEL = np.array([16, 32, 48], np.int64); STOP = np.array([16, 32, 48], np.int64); ZEIT = np.array([1, 3, 10], np.int64)
m = (np.abs(body) >= 1.5 * ATR) & np.where(body > 0, C >= H - 0.2 * rg, C <= L + 0.2 * rg) & (NM >= 570) & (NM < 955); idx = np.flatnonzero(m)
ref = pd.Series(dichte[idx]).shift(1).rolling(100, min_periods=30).median().to_numpy(); idx = idx[dichte[idx] < ref]; dr = np.sign(body[idx]).astype(np.int64)
lim = (H[idx] + L[idx]) / 2; fl = np.ones((1, len(idx)), np.int64)
print(f"Signale: {len(idx)} ({len(idx) / 1250:.1f} je Tag)")
for kost in (0.0, 0.62, 1.24, 2.48):
    out = sim(idx.astype(np.int64), dr, lim, O, H, L, C, SES, NM, PER, ZIEL, STOP, ZEIT, fl, kost, TICK)
    pfs = np.array([[out[q, p, 0] / max(out[q, p, 1], 1e-9) for p in range(3)] for q in range(out.shape[0])])
    best = [(ZIEL[q // 9], STOP[(q // 3) % 3], ZEIT[q % 3], *pfs[q].round(2), round(out[q, :, 0].sum() - out[q, :, 1].sum())) for q in range(out.shape[0])]
    ok = sum(1 for b in best if min(b[3:6]) > 1)
    print(f"Kosten {kost:.2f} $ je Runde (+1 Tick Schlupf am Stop): Varianten mit PF>1 in allen 3 Zeitraeumen: {ok}/27 | beste nach Summe: {sorted(best, key=lambda b: -b[6])[:2]}")
