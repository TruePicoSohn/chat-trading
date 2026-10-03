# Runde 309c: ZWEITE, UNABHAENGIGE UMSETZUNG des Fuehrungs-Ausbruchs (F) als Minuten-Zustandsmaschine wie im Pine-Script
# (pine/mnq-beobachtung-fuehrung-nfp.pine) direkt auf den Rohdaten (ohne Sitzungs-Matrizen) -> Abgleich mit dem Rahmen-Ergebnis (r309b).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
m = markt.lade("MNQ")[["t", "o", "h", "l", "c"]]; e = markt.lade("ES")[["t", "h", "l"]].rename(columns={"h": "eh", "l": "el"})
d = m.merge(e, on="t", how="left").sort_values("t").reset_index(drop=True); d[["eh", "el"]] = d[["eh", "el"]].ffill()   # wie gaps_off
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); nym = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
sitz = (ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").to_numpy()
O, H, L, C, EH, EL = (d[k].to_numpy() for k in ("o", "h", "l", "c", "eh", "el"))
trades = []; mH = mL = eH = eL = pmH = pmL = peH = peL = np.nan; rthC = np.nan; sch = []; fertig = False; pos = 0; ein = 0.0; tag_ = None
for i in range(len(d)):
    if i == 0 or sitz[i] != sitz[i - 1]:
        if not np.isnan(mH): pmH, pmL, peH, peL = mH, mL, eH, eL; sch.append(rthC)
        mH = mL = eH = eL = np.nan; fertig = False
    rth = 570 <= nym[i] < 960
    tr = 0
    if len(sch) >= 20:
        sm = np.mean(sch[-20:]); tr = 1 if sch[-1] > sm else (-1 if sch[-1] < sm else 0)
    if rth:
        eH = EH[i] if np.isnan(eH) else max(eH, EH[i]); eL = EL[i] if np.isnan(eL) else min(eL, EL[i])
    if rth and not fertig and nym[i] < 930 and not np.isnan(pmH) and not np.isnan(peH) and pos == 0:
        lg = H[i] > pmH and eH < peH; sh = L[i] < pmL and eL > peL
        if lg or sh:
            fertig = True; dr = 1 if (lg and not sh) else (-1 if (sh and not lg) else 0)
            if dr != 0 and dr == tr: pos = dr; ein = C[i]; tag_ = sitz[i]
    if rth:
        mH = H[i] if np.isnan(mH) else max(mH, H[i]); mL = L[i] if np.isnan(mL) else min(mL, L[i]); rthC = C[i]
    if pos != 0 and nym[i] == 959:
        trades.append((tag_, pos, (C[i] - ein) * pos - 1.74)); pos = 0
T = pd.DataFrame(trades, columns=["tag", "dr", "pkt"]); T["per"] = np.where(T.tag < "2024", 0, np.where(T.tag < "2026", 1, 2))
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print(f"Zweit-Umsetzung: {len(T)} Trades, PF {pf(T.pkt[T.per == 0].values):.2f}/{pf(T.pkt[T.per == 1].values):.2f}/{pf(T.pkt[T.per == 2].values):.2f}, Summe {T.pkt.sum() * 2:+,.0f} $")
# Abgleich mit Rahmen
from rahmen304 import matrizen, ausrichten, erste, sim
X = matrizen("MNQ"); Y = matrizen("ES"); A, _ = ausrichten(X, Y); S, M = X["C"].shape; r0, ee = X["r0"], X["end"]; j = np.arange(M)[None, :]
Hm, Lm = X["H"], X["L"]; Hq, Lq = A["H"], A["L"]; D_ = X["D"]; ph, pl = D_.h.shift(1).to_numpy(), D_.l.shift(1).to_numpy()
qa = pd.Series(np.nanmax(Hq[:, r0:ee], 1)).shift(1).to_numpy(); qb = pd.Series(np.nanmin(Lq[:, r0:ee], 1)).shift(1).to_numpy()
rqH = np.fmax.accumulate(np.where(j >= r0, Hq, -np.inf), 1); rqL = np.fmin.accumulate(np.where(j >= r0, Lq, np.inf), 1)
u = erste((Hm > ph[:, None]) & (rqH < qa[:, None]), r0, ee - 30); dd = erste((Lm < pl[:, None]) & (rqL > qb[:, None]), r0, ee - 30)
en = np.where((u >= 0) & ((dd < 0) | (u <= dd)), u, dd); dr = np.where(en < 0, 0, np.where((u >= 0) & (en == u), 1, -1))
tr20 = np.sign(D_.c - D_.c.rolling(20).mean()).shift(1).to_numpy(); mk = (tr20 == dr) & (dr != 0)
R = pd.DataFrame(dict(tag=X["datum"].strftime("%Y-%m-%d"), dr=dr))[mk]
z = T.merge(R, on="tag", how="outer", suffixes=("_pine", "_rahmen"), indicator=True)
gleich = (z._merge == "both") & (z.dr_pine == z.dr_rahmen)
print(f"Rahmen: {mk.sum()} Trades | gleiche Tage+Richtung: {gleich.sum()} | nur Pine-Logik: {(z._merge == 'left_only').sum()} | nur Rahmen: {(z._merge == 'right_only').sum()} | Richtung verschieden: {((z._merge == 'both') & ~gleich).sum()}")
print(z[z._merge != "both"].head(12).to_string(index=False))
