# Runde 274: "Ohne Stopp, viel Hebel in den Impuls" - MNQ 1m. Einstieg naechste Minute (+1 Tick) in Impulsrichtung, KEIN Stopp, raus nach 1/3/10 Min (-1 Tick).
# Je Kontrakt: Mittelwert, schlimmster Trade, schlimmster Zwischenstand (MAE). Dann: wie viele Kontrakte vertraegt ein Lucid-50K-Konto (2.000 $ Rueckgang)?
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
d = markt.lade("MNQ").reset_index(drop=True); O, H, L, C = (d[x].to_numpy(np.float64) for x in "ohlc"); N = len(C)
ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); NM = (ny.dt.hour * 60 + ny.dt.minute).to_numpy(); SES = d.tag.to_numpy(); DT = ny.dt.strftime("%Y-%m-%d").to_numpy()
tr = np.maximum(H - L, np.abs(H - np.r_[C[0], C[:-1]])); ATR = pd.Series(tr).rolling(14).mean().shift(1).to_numpy(); body = C - O
for k in (1.5, 2.0, 3.0):
    idx = np.flatnonzero((np.abs(body) >= k * ATR) & (NM >= 570) & (NM < 945)); idx = idx[idx < N - 12]
    for tm in (1, 3, 10):
        ok = SES[idx + tm] == SES[idx]; ii = idx[ok]; dr = np.sign(body[ii])
        e = O[ii + 1] + dr * 0.25; x = C[ii + tm] - dr * 0.25
        mae = np.array([np.min((L[i + 1:i + tm + 1] - e_) * s) if s > 0 else np.min((e_ - H[i + 1:i + tm + 1])) for i, e_, s in zip(ii, e, dr)])
        u = (x - e) * dr * 2.0 - 2.48; g = (x - e) * dr * 2.0
        print(f"Impuls {k} ATR, {tm} Min halten: {len(u)} Trades | je Kontrakt: Mittel brutto {g.mean():+.2f} $, netto {u.mean():+.2f} $ | Treffer {np.mean(u > 0):.0%} | "
              f"schlimmster Trade {u.min():,.0f} $ | schlimmster Zwischenstand {mae.min() * 2:,.0f} $ | 1 % schlechteste Zwischenstaende {np.percentile(mae, 1) * 2:,.0f} $")
        if k == 2.0 and tm == 3:
            for q in (5, 10, 20, 40):
                tag = pd.Series(u * q).groupby(DT[ii]).sum(); tief = pd.Series(np.minimum(mae * 2 * q, 0)).groupby(DT[ii]).min()
                print(f"    {q:2d} Kontrakte: Summe 5 Jahre {u.sum() * q:+,.0f} $ | Tage mit Zwischenverlust > 2.000 $ (Lucid-50K-Grenze): {(tief <= -2000).sum()} von {len(tief)} | schlechtester Tag {tag.min():,.0f} $")
