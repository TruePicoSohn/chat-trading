# Runde 190: "CME-Gap" bei Bitcoin (MBT, ECHTE Ticks 2025-01..2026-09). Luecke = erster Trade ab 18:00 NY minus letzter Trade vor 17:00 NY (Vortag / Freitag->Sonntag).
# Regel (vorher festgelegt): Luecke >= x Bp -> GEGEN die Luecke handeln (Luecke schliessen), Einstieg erster Tick ab 18:00 mit 2/4 Ticks Schlupf (duenne Eroeffnung),
# Ausstieg: Luecke geschlossen (Ziel = Schlusskurs 17:00) oder Zeitstopp 30/60/120 Min, optional Stop = 1x Luecke. Kosten 4 $ + Schlupf.
# Kontraktwechsel-Tage ausgeschlossen. Lernen 2025, Pruefen 2026. Kontrolle: MIT der Luecke.
import glob, os, numpy as np, pandas as pd
_r = ['2025-01-08', '2025-01-27', '2025-02-03', '2025-03-03', '2025-03-31', '2025-04-28', '2025-05-05', '2025-06-02', '2025-06-30', '2025-07-28', '2025-08-01', '2025-09-01', '2025-09-29', '2025-11-03', '2025-12-01', '2025-12-29', '2026-02-02', '2026-03-02', '2026-03-30', '2026-04-27', '2026-06-01', '2026-06-29', '2026-08-03', '2026-08-31']
ROLL = set(_r) | set((pd.to_datetime(pd.Series(_r)) + pd.offsets.BDay(1)).dt.strftime('%Y-%m-%d'))
x = pd.concat([pd.read_parquet(f, columns=["t", "price"]) for f in sorted(glob.glob("daten/ticks_MBT/trades/*.parquet"))]).drop_duplicates().sort_values("t", kind="stable")
t = x.t.to_numpy(np.int64); p = x.price.to_numpy(float)
ny = pd.to_datetime(t, unit="ms", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy()
# Wiedereroeffnungen: erster Trade mit mi >= 1080 nach einer Pause > 30 Min
pause = np.r_[True, np.diff(t) > 30 * 60000]; k = np.flatnonzero(pause & (mi >= 1080) & (mi < 1110))
rows = []
for i in k:
    tag = (ny[i] + pd.Timedelta(hours=6)).strftime("%Y-%m-%d")
    if tag in ROLL or i == 0: continue
    alt = p[i - 1]; gap = (p[i] - alt) / alt * 1e4
    rows.append((tag, i, alt, gap))
G = pd.DataFrame(rows, columns=["tag", "i", "alt", "gap_bp"]); print(f"Wiedereroeffnungen: {len(G)} | Luecke |Bp| Median {G.gap_bp.abs().median():.1f}, 90% {G.gap_bp.abs().quantile(.9):.1f}")
def handel(i, d, ziel, stop_abst, H, slip):
    e = p[i] + d * slip * 5; t_end = t[i] + H * 60000
    for j in range(i + 1, len(t)):
        if t[j] >= t_end: return p[j] - d * 5
        if stop_abst and d * (p[j] - (e - d * stop_abst)) <= 0: return p[j] - d * 5
        if d * (p[j] - ziel) >= 0: return ziel
    return p[-1]
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
out = []
for xbp in (10, 20, 40):
    for H in (30, 60, 120):
        for stp in (False, True):
            for slip in (2, 4):
                for art in ("gegen (schliessen)", "mit"):
                    u = []; jj = []
                    for _, r in G[G.gap_bp.abs() >= xbp].iterrows():
                        d = -np.sign(r.gap_bp) if art.startswith("gegen") else np.sign(r.gap_bp)
                        ziel = r.alt if art.startswith("gegen") else p[r.i] + d * abs(p[r.i] - r.alt)
                        xx = handel(int(r.i), d, ziel, abs(p[r.i] - r.alt) if stp else 0, H, slip)
                        e = p[int(r.i)] + d * slip * 5; u.append((xx - e) * d * 0.1 - 4.0); jj.append(r.tag[:4])
                    u = np.array(u); jj = np.array(jj)
                    if len(u) < 30: continue
                    a, b_ = u[jj == "2025"], u[jj == "2026"]
                    out.append((xbp, H, "Stop 1x Luecke" if stp else "ohne Stop", slip, art, len(a), pf(a), a.mean(), len(b_), pf(b_), b_.mean()))
R = pd.DataFrame(out, columns=["luecke_min_bp", "zeitstopp_min", "stop", "schlupf_ticks", "richtung", "n_2025", "pf_2025", "usd_2025", "n_2026", "pf_2026", "usd_2026"])
pd.set_option("display.width", 220); pd.set_option("display.max_rows", 100); print(R.round(2).to_string(index=False))
