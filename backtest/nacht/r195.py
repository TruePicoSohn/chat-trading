# Runde 195: ChatGPT ORB Pro auf BITCOIN adaptieren/optimieren. Regel: Box (15 Min), erster 5m-Schluss ausserhalb, Stop fest in % des Kurses, kein Ziel,
# Ausstieg nach fester Haltezeit (bis 16:00 NY bei NY-Boxen, sonst +8 Std), 1 Trade/Tag. Boxen NY: 08:30, 09:15, 09:30, 18:00, 20:00, 03:00. Stop 0,3/0,5/0,75/1,0/1,5 %.
# Kosten wie CME MBT: 4 $ + 1 Tick (5 Pkt) je Seite, 0,1 $/Pkt. Auswahl NUR Binance 2021-2024; Pruefung Binance 2025-2026 und CME MBT 2025-2026 (1m aus echten Ticks, Kontraktwechsel-Tage raus).
import sys, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
TICK, PV, FEE = 5.0, 0.1, 4.0
def prep(d):
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d = d.assign(mi=(ny.dt.hour * 60 + ny.dt.minute).to_numpy(), ts=d.t.to_numpy(np.int64))
    return d.reset_index(drop=True), ny
def regel(d, ny, box, stop_pct, sperre=None):
    a = box; b = a + 15; t = d.ts.to_numpy(); o, h, l, c, mi = (d[k].to_numpy() for k in ("o", "h", "l", "c", "mi")); out = []
    starts = np.flatnonzero((mi == a) & np.r_[True, np.diff(t) > 0])
    for s in starts:
        if s + 20 >= len(t) or t[s + 14] - t[s] > 14 * 60 + 300: continue
        H, L = h[s:s + 15].max(), l[s:s + 15].min(); t_box_ende = t[s] + 15 * 60
        t_aus = t[s] + (int((960 - a) * 60) if 480 <= a < 960 else 8 * 3600 + 15 * 60)
        tag = (pd.Timestamp(t[s], unit="s", tz="UTC").tz_convert("America/New_York") + pd.Timedelta(hours=6)).strftime("%Y-%m-%d")
        if sperre and tag in sperre: continue
        k = s + 15
        while k < len(t) and t[k] < t_aus - 300:
            if ((t[k] - t_box_ende) // 60 + 1) % 5 == 0:
                dr = 1 if c[k] > H else -1 if c[k] < L else 0
                if dr:
                    if k + 1 >= len(t): break
                    e = o[k + 1] + dr * TICK; st = e * stop_pct / 100; sl = e - dr * st; x = None
                    for m in range(k + 1, len(t)):
                        if t[m] >= t_aus or t[m] - t[m - 1] > 3600: x = (o[m] if t[m] >= t_aus else c[m - 1]) - dr * TICK; break
                        if dr == 1 and l[m] <= sl: x = min(o[m], sl) - TICK; break
                        if dr == -1 and h[m] >= sl: x = max(o[m], sl) + TICK; break
                    if x is None: x = c[-1] - dr * TICK
                    out.append((tag, (x - e) * dr * PV - FEE)); break
            k += 1
    return pd.DataFrame(out, columns=["dt", "usd"])
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
B, nyB = prep(markt.lade("BTC")[["t", "o", "h", "l", "c"]])
z = np.load("nacht/r188_mbt_sek.npz"); g = z["t"] // 60; ix = np.flatnonzero(np.r_[g[1:] != g[:-1], True]); ia = np.r_[0, ix[:-1] + 1]
M = pd.DataFrame({"t": g[ix] * 60, "o": z["o"][ia], "h": np.maximum.reduceat(z["h"], ia), "l": np.minimum.reduceat(z["l"], ia), "c": z["c"][ix]}); M, nyM = prep(M)
_r = ['2025-01-08', '2025-01-27', '2025-02-03', '2025-03-03', '2025-03-31', '2025-04-28', '2025-05-05', '2025-06-02', '2025-06-30', '2025-07-28', '2025-08-01', '2025-09-01', '2025-09-29', '2025-11-03', '2025-12-01', '2025-12-29', '2026-02-02', '2026-03-02', '2026-03-30', '2026-04-27', '2026-06-01', '2026-06-29', '2026-08-03', '2026-08-31']
ROLL = set(_r) | set((pd.to_datetime(pd.Series(_r)) + pd.offsets.BDay(1)).dt.strftime('%Y-%m-%d'))
BOX = {"08:30": 510, "09:15": 555, "09:30": 570, "18:00 (CME)": 1080, "20:00 (Asien)": 1200, "03:00 (London)": 180}
rows = []
for (bn, a), sp in itertools.product(BOX.items(), (0.3, 0.5, 0.75, 1.0, 1.5)):
    T = regel(B, nyB, a, sp); y = T.dt.str[:4]; lern = T[y <= "2024"].usd.to_numpy(); pr = T[y >= "2025"].usd.to_numpy()
    TM = regel(M, nyM, a, sp, ROLL)
    rows.append(dict(box=bn, stop_pct=sp, n_lern=len(lern), pf_lern_21_24=round(pf(lern), 2), n_pruef=len(pr), pf_binance_25_26=round(pf(pr), 2),
                     n_cme=len(TM), pf_cme_mbt_25_26=round(pf(TM.usd.to_numpy()), 2), cme_summe=round(TM.usd.sum()), jahre=" ".join(f"{a_}:{pf(T[y == a_].usd.to_numpy()):.2f}" for a_ in sorted(y.unique()))))
    print(rows[-1], flush=True)
R = pd.DataFrame(rows).sort_values("pf_lern_21_24", ascending=False); pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 70)
print("\n== sortiert nach Lernzeit 2021-2024 (Auswahl), mit Pruefung Binance und CME:"); print(R.to_string(index=False))
