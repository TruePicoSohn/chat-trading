# Runde 210b: Wiedereroeffnungs-Fade 2026 - Kerzen (r207/r147) vs. Ticks (r210) Tag fuer Tag. Warum 45 vs. 75 Trades?
import numpy as np, pandas as pd
T = pd.read_parquet("nacht/r207_trades.parquet", columns=["einstieg", "j", "dr", "stop", "tag", "1R|gegen"])
S, F, b = pd.read_pickle("nacht/r147_MNQ.pkl")
K = T[(T.einstieg == "ORB-Raster 16:00 15m") & (T.tag >= "2026-01-01")].copy()
ny = pd.to_datetime(b["t"][K.j.to_numpy()] + 60, unit="s", utc=True).tz_convert("America/New_York")
K["datum"] = (ny - pd.Timedelta(hours=18)).strftime("%Y-%m-%d")          # Einstieg 18:01 an Tag D -> Box von Tag D
K = K.rename(columns={"1R|gegen": "usd_kerze", "stop": "abstand_kerze"}); K["richt_kerze"] = np.where(K.dr > 0, "Short", "Long")
Tk = pd.read_csv("nacht/r210_trades.csv").rename(columns={"tag": "datum", "usd": "usd_tick", "abstand": "abstand_tick", "richtung": "richt_tick"})
M = Tk[["datum", "richt_tick", "abstand_tick", "usd_tick", "box"]].merge(K[["datum", "richt_kerze", "abstand_kerze", "usd_kerze"]], on="datum", how="outer", indicator=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
beide = M[M._merge == "both"]
print(f"Kerzen-Trades 2026: {len(K)} | Tick-Trades: {len(Tk)} | gemeinsame Tage: {len(beide)} | nur Ticks: {(M._merge == 'left_only').sum()} | nur Kerzen: {(M._merge == 'right_only').sum()}")
print(f"Gemeinsame Tage: gleiche Richtung {(beide.richt_tick == beide.richt_kerze).mean():.0%} | PF Ticks {pf(beide.usd_tick.to_numpy()):.2f} ({beide.usd_tick.sum():+,.0f} $) | PF Kerzen {pf(beide.usd_kerze.to_numpy()):.2f} ({beide.usd_kerze.sum():+,.0f} $)")
nt = M[M._merge == "left_only"]; nk = M[M._merge == "right_only"]
print(f"Nur in Ticks: PF {pf(nt.usd_tick.to_numpy()):.2f} ({nt.usd_tick.sum():+,.0f} $) | Nur in Kerzen: PF {pf(nk.usd_kerze.to_numpy()):.2f} ({nk.usd_kerze.sum():+,.0f} $)")
print(f"Abstand Median: Ticks {beide.abstand_tick.median():.1f} vs. Kerzen {beide.abstand_kerze.median():.1f} Pkt")
pd.set_option("display.width", 220); print(M.sort_values("datum").head(40).to_string(index=False))
