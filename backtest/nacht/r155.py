# Runde 155: (1) Vorlauf anderer Maerkte: Nacht-Bewegung (Vortag 16:00 -> 09:30) von BTC, Gold, ES, MNQ selbst als Richtung fuer MNQ 09:35-15:59 (Stop 0,5 ATR).
# (2) Volatilitaets-Steuerung des Pakets (Kontrakte ~ 1/ATR des Vortags), (3) Equity-Filter (Strategie pausiert, wenn ihre letzten 20 Trades < 0).
# Paket = A B M C P Q je 1 MNQ (r153). Auswahl-Regeln vorher festgelegt, keine Optimierung.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, r150, r151
from r150 import S_, sim
dN, R, arr, jidx = r151.basis("MNQ"); J = np.asarray(jidx(S_(934)), float)
def nacht(m):
    d = markt.lade(m); ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    dt = ny.dt.strftime("%Y-%m-%d"); mi = ny.dt.hour * 60 + ny.dt.minute
    c16 = d[mi == 959].groupby(dt[mi == 959]).c.last(); o930 = d[mi == 570].groupby(dt[mi == 570]).o.first()
    return (o930 - c16.shift(1).reindex(o930.index)) / c16.shift(1).reindex(o930.index)   # nicht exakt Vortag bei Luecken, reicht als Signal
dts = R.dt.dt.strftime("%Y-%m-%d").to_numpy(); pf = lambda z: z[z > 0].sum() / -z[z < 0].sum()
print("== (1) Nacht-Bewegung anderer Maerkte -> MNQ-Tagesrichtung (Long wenn Nacht positiv), 09:35-15:59:")
for m in ("BTC", "MGC", "ES", "MNQ"):
    s = nacht(m).reindex(dts).to_numpy()
    for art, f in (("mit", 1), ("gegen", -1)):
        ok = np.isfinite(s) & (s != 0) & np.isfinite(J); x = R[ok]; jj = J[ok].astype(np.int64); dr = (np.sign(s[ok]) * f).astype(np.int64)
        r = sim(*arr, jj, dr, (0.5 * x.atr).to_numpy(float), np.zeros(len(jj)), np.full(len(jj), S_(1559), np.int64), 0.25, 2.0, 2.48); k = ~np.isnan(r[:, 0])
        u = r[k, 0]; y = pd.to_datetime(r[k, 1], unit="s").year.to_numpy()
        print(f"  {m:4s} {art:5s}: {len(u)} Tr PF {pf(u):.2f} | 21-23 {pf(u[y <= 2023]):.2f} 24-25 {pf(u[(y >= 2024) & (y <= 2025)]):.2f} 2026 {pf(u[y >= 2026]):.2f}")
D = pd.read_pickle("nacht/r153_tage.pkl")
atr = pd.Series(R.atr.to_numpy(), index=dts).reindex(D.index).ffill()
ref = atr.rolling(250, min_periods=60).median()
w = (ref / atr).clip(0.5, 2.0).fillna(1.0)
def kennz(x, nm_):
    mo = x.groupby(x.index.str[:7]).sum(); eq = x.cumsum(); y = mo[mo.index >= "2024"]
    print(f"  {nm_:42s}: Ø Monat {mo.mean():+,.0f} $ | Monate im Plus {(mo > 0).mean():.0%} (seit 2024 {(y > 0).mean():.0%}) | schlechtester Monat {mo.min():+,.0f} | max. Rueckgang {(eq - eq.cummax()).min():,.0f} | Rendite/Rueckgang {x.sum() / -(eq - eq.cummax()).min():.1f}")
print("\n== (2) Volatilitaets-Steuerung, Paket je 1 MNQ:")
P = D[list("ABMCPQ")].sum(axis=1); kennz(P, "fest 1 Kontrakt je Strategie")
kennz(D[list("ABMCPQ")].mul(w, axis=0).sum(axis=1), "Kontrakte ~ 1/ATR (0,5x-2x)")
kennz(D[list("ABMCPQ")].mul(w.clip(0.5, 1.0), axis=0).sum(axis=1), "nur verkleinern bei hoher Vola")
print("\n== (3) Equity-Filter je Strategie (Pause, wenn Summe der letzten 20 Trades < 0):")
G = pd.DataFrame(index=D.index)
for s_ in "ABMCPQ":
    x = D[s_]; tr = x[x != 0]; roll = tr.rolling(20, min_periods=20).sum().shift(1); aktiv = (roll.isna() | (roll > 0)).reindex(D.index).fillna(True)
    G[s_] = x * aktiv; print(f"  {s_}: ohne Filter {x.sum():+,.0f} $ | mit Filter {G[s_].sum():+,.0f} $ | pausierte Trades {(~aktiv & (x != 0)).sum()}")
kennz(G.sum(axis=1), "Paket mit Equity-Filter")
