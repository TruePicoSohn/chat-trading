# Runde 459: TradingView-Export "MNQ Renko CHoCH - Breathing Trail" (v1 auf Renko-Chart, 2026-09-10..10-05, 211 Trades) gegen ECHTE MNQ-Ticks pruefen.
#   Je Trade: TV-Einstiegs-/Ausstiegspreis vs. echter Tickpreis in derselben Minute. Echt-Rechnung: Einstieg = letzter Tick der Einstiegsminute +1 Tick (Signal erst am Kerzenende bekannt),
#   Ausstieg = letzter Tick der Ausstiegsminute -1 Tick; 1 MNQ, 0,5 Pkt Gebuehr. Zeitzone automatisch per kleinstem Preisabstand bestimmt.
import numpy as np, pandas as pd, glob, os
f = "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/41ae687a-MNQ_Renko_CHoCH_-_Breathing_Trail_CME_MINI_MNQ1_2026-10-06.csv"
x = pd.read_csv(f); x.columns = [c.strip("﻿") for c in x.columns]
e = x[x.Type.str.startswith("Entry")].set_index("Trade number"); a = x[x.Type.str.startswith("Exit")].set_index("Trade number")
T = pd.DataFrame({"dir": np.where(e.Type.str.contains("long"), 1, -1), "t_ein": pd.to_datetime(e["Date and time"]), "p_ein": e["Price USD"], "t_aus": pd.to_datetime(a["Date and time"]), "p_aus": a["Price USD"], "sig": a.Signal, "q": e["Size (qty)"]})
T["pkt_tv"] = (T.p_aus - T.p_ein) * T.dir; pf = lambda v: v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9)
v = T.pkt_tv * 2 - 1.0
print(f"TV-Export: {len(T)} Trades {T.t_ein.min()} .. {T.t_ein.max()} | je 1 MNQ: WR {(v > 0).mean():.0%}, PF {pf(v):.2f}, {T.pkt_tv.mean():+.2f} Pkt/Trade, Summe {v.sum():+.0f} $")
print("  Verlust-Trades Pkt (Median):", T.pkt_tv[T.pkt_tv < 0].median(), "| Ausstiegsgruende:", T.sig.value_counts().to_dict())
tick = {}
for fn in sorted(glob.glob("daten/ticks_MNQ/*/2026-09-*.parquet")):
    y = pd.read_parquet(fn, columns=["price", "t"]); tick.setdefault(os.path.basename(fn)[:10], []).append(y)
ticks = pd.concat([pd.concat(v) for v in tick.values()]).sort_values("t"); ticks["m"] = ticks.t // 60000
last = ticks.groupby("m").price.last(); lo = ticks.groupby("m").price.min(); hi = ticks.groupby("m").price.max()
best = None
for tz in ("America/New_York", "UTC", "Europe/Berlin"):
    m = (T.t_ein.dt.tz_localize(tz).dt.tz_convert("UTC").astype("int64") // 60_000_000_000)
    ok = m.isin(last.index); d = (T.p_ein[ok] - last.reindex(m[ok]).to_numpy()).abs().median() if ok.any() else 1e9
    if best is None or d < best[1]: best = (tz, d, ok.sum())
tz = best[0]; print(f"Zeitzone des Exports: {tz} (Median-Abstand TV-Preis zu echtem Minutenschluss {best[1]:.2f} Pkt, {best[2]} Trades mit Tickdaten)")
me = T.t_ein.dt.tz_localize(tz).dt.tz_convert("UTC").astype("int64") // 60_000_000_000; mx = T.t_aus.dt.tz_localize(tz).dt.tz_convert("UTC").astype("int64") // 60_000_000_000
ok = me.isin(last.index) & mx.isin(last.index); S = T[ok].copy()
S["real_ein"] = last.reindex(me[ok]).to_numpy() + S.dir * 0.25; S["real_aus"] = last.reindex(mx[ok]).to_numpy() - S.dir * 0.25
S["ein_in_min"] = (S.p_ein >= lo.reindex(me[ok]).to_numpy()) & (S.p_ein <= hi.reindex(me[ok]).to_numpy())
S["vorteil_ein"] = (S.real_ein - S.p_ein) * S.dir; S["vorteil_aus"] = (S.p_aus - S.real_aus) * S.dir
S["pkt_real"] = (S.real_aus - S.real_ein) * S.dir
vt = S.pkt_tv * 2 - 1.0; vr = S.pkt_real * 2 - 1.0
print(f"\nVergleich auf {len(S)} Trades mit Tickdaten ({S.t_ein.min()} .. {S.t_ein.max()}), je 1 MNQ:")
print(f"  TradingView: WR {(vt > 0).mean():.0%}, PF {pf(vt):.2f}, {S.pkt_tv.mean():+.2f} Pkt/Trade, Summe {vt.sum():+.0f} $")
print(f"  ECHT (Minutenschluss +-1 Tick): WR {(vr > 0).mean():.0%}, PF {pf(vr):.2f}, {S.pkt_real.mean():+.2f} Pkt/Trade, Summe {vr.sum():+.0f} $")
print(f"  TV-Einstieg besser als echt um Median {S.vorteil_ein.median():+.2f} Pkt (Mittel {S.vorteil_ein.mean():+.2f}); TV-Ausstieg besser um Median {S.vorteil_aus.median():+.2f} (Mittel {S.vorteil_aus.mean():+.2f})")
print(f"  TV-Einstiegspreis lag ueberhaupt in der echten Spanne dieser Minute: {S.ein_in_min.mean():.0%}")
S.to_csv("nacht/r459_breathing_vergleich.csv", index=False)
