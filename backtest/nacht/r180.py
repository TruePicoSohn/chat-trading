# Runde 180: Killzone-Tagesablaeufe (Bild @Dangstrat): Asien 18:00-00:00, London 02:00-05:00, New York ab 09:30.
# Einordnung je Tag (ATR = 14-Tage-Schnitt der Tagesspanne, nur Vergangenheit):
#   Asien-Expansion: |Asien-Schluss - Asien-Eroeffnung| >= 0,3 ATR, sonst Asien-Range.
#   London nimmt Asien-Hoch und/oder -Tief: beide -> Search & Destroy; eine Seite + Schluss >= 0,2 ATR jenseits -> London-Expansion; eine Seite -> London-Manipulation;
#   London-Spanne <= 0,6 x Asien-Spanne und keine Seite -> London-Konsolidierung.
# Regeln laut Bild: (1) Range + Manipulation -> NY-Umkehr (gegen die genommene Seite), Stop hinter London-Extrem.
#   (2) Asien-Expansion + London-Konsolidierung -> NY-Fortsetzung in Asien-Richtung, Stop hinter London-Gegenseite.
#   (3) Range + London-Expansion -> NY-Konsolidierung: Test "gegen London zurueck" (Stop hinter London-Extrem). (4) Search & Destroy -> beide Richtungen getestet.
# Einstieg 09:30 (und 08:30 als Variante), Ziel 2R oder bis 16:00. MNQ 1m-Kerzen 2021-09..2025 und 2026 auf 1-Sek-Kerzen aus Ticks. Kosten 2,48 $ + 1 Tick je Seite.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, r179
def minuten_aus_sek(z):
    t, o, h, l, c = z["t"], z["o"], z["h"], z["l"], z["c"]; g = t // 60; ix = np.flatnonzero(np.r_[g[1:] != g[:-1], True]); ia = np.r_[0, ix[:-1] + 1]
    return pd.DataFrame({"t": g[ix] * 60, "o": o[ia], "h": np.maximum.reduceat(h, ia), "l": np.minimum.reduceat(l, ia), "c": c[ix]})
def tage_einordnen(d):
    ny = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); mi = (ny.dt.hour * 60 + ny.dt.minute).to_numpy()
    sess = (ny + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d").to_numpy(); d = d.assign(mi=mi, sess=sess)
    A_ = d[d.mi >= 1080].groupby("sess").agg(AO=("o", "first"), AC=("c", "last"), AH=("h", "max"), AL=("l", "min"))
    Lo = d[(d.mi >= 120) & (d.mi < 300)].groupby("sess").agg(LH=("h", "max"), LL=("l", "min"), LC=("c", "last"))
    R = d[(d.mi >= 570) & (d.mi < 960)].groupby("sess").agg(H=("h", "max"), L=("l", "min")); atr = (R.H - R.L).rolling(14).mean().shift()
    X = A_.join(Lo, how="inner").join(atr.rename("atr"), how="inner").dropna()
    expA = (X.AC - X.AO).abs() >= 0.3 * X.atr; oben = X.LH > X.AH; unten = X.LL < X.AL
    typ = pd.Series("sonst", index=X.index)
    typ[~expA & (oben ^ unten)] = "Range+London-Manipulation"
    typ[~expA & (oben ^ unten) & (np.where(oben, X.LC - X.AH, X.AL - X.LC) >= 0.2 * X.atr)] = "Range+London-Expansion"
    typ[expA & ~oben & ~unten & ((X.LH - X.LL) <= 0.6 * (X.AH - X.AL))] = "Asien-Expansion+London-Konsolidierung"
    typ[oben & unten] = "Search & Destroy"
    X["typ"] = typ; X["oben"] = oben; X["adir"] = np.sign(X.AC - X.AO); return X
def signale(X, ein):
    S = []
    for tag, r in X.iterrows():
        ts = int(pd.Timestamp(f"{tag} {ein // 100:02d}:{ein % 100:02d}", tz="America/New_York").timestamp()); te = int(pd.Timestamp(f"{tag} 16:00", tz="America/New_York").timestamp())
        if r.typ == "Range+London-Manipulation":
            d = -1 if r.oben else 1; S.append((r.typ, "NY-Umkehr (laut Bild)", ts, d, r.LH if d == -1 else r.LL, te))
        elif r.typ == "Asien-Expansion+London-Konsolidierung":
            d = int(r.adir); S.append((r.typ, "NY-Fortsetzung (laut Bild)", ts, d, r.LL if d == 1 else r.LH, te))
        elif r.typ == "Range+London-Expansion":
            d = -1 if r.oben else 1; S.append((r.typ, "gegen London zurueck", ts, d, r.LH if d == -1 else r.LL, te))
        elif r.typ == "Search & Destroy":
            for d in (1, -1): S.append((r.typ, "Long" if d == 1 else "Short", ts, d, r.LL if d == 1 else r.LH, te))
    return pd.DataFrame(S, columns=["typ", "regel", "ts", "d", "stopkurs", "te"])
def lauf(t, o, h, l, c, S):
    i = np.searchsorted(t, S.ts.to_numpy()); i = np.minimum(i, len(t) - 1); e0 = o[i]
    dist = ((e0 - S.stopkurs.to_numpy()) * S.d.to_numpy()) + 0.5; ok = (dist >= 4) & (dist <= 300); S = S[ok]; dist = dist[ok]; out = []
    for crv, zn in ((2.0, "2R"), (50.0, "bis 16:00")):
        for (ty, rg), g in S.groupby(["typ", "regel"]):
            m = S.index.isin(g.index)
            r = r179.sim(t, o, h, l, c, g.ts.to_numpy(np.int64), g.d.to_numpy(np.int64), dist[m].astype(float), crv, g.te.to_numpy(np.int64)); k = ~np.isnan(r[:, 0])
            out.append((ty, rg, zn, r[k, 0], pd.to_datetime(r[k, 1], unit="s").year.to_numpy()))
    return out
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum() if (u < 0).any() else np.nan
d5 = markt.lade("MNQ")[["t", "o", "h", "l", "c"]]; d5 = d5[(d5.t >= pd.Timestamp("2021-09-20").timestamp()) & (d5.t < pd.Timestamp("2026-01-01").timestamp())].reset_index(drop=True)
z = np.load("nacht/r179_sek.npz"); d26 = minuten_aus_sek(z)
X5 = tage_einordnen(d5); X26 = tage_einordnen(d26)
print("Tagestypen 2021-25:", X5.typ.value_counts().to_dict()); print("Tagestypen 2026:", X26.typ.value_counts().to_dict())
for ein in (930, 830):
    print(f"\n######## Einstieg {ein // 100:02d}:{ein % 100:02d} NY")
    R5 = lauf(d5.t.to_numpy(np.int64), *(d5[k].to_numpy(float) for k in "ohlc"), signale(X5, ein))
    R26 = lauf(z["t"].astype(np.int64), z["o"], z["h"], z["l"], z["c"], signale(X26, ein))
    for (ty, rg, zn, u, y), (_, _, _, u2, _) in zip(R5, R26):
        print(f"  {ty:38s} {rg:26s} {zn:9s}: 2021-25 {len(u):3d} Tr PF {pf(u):.2f} {u.sum():+7,.0f} $ | " + " ".join(f"{a}:{pf(u[y == a]):.2f}" for a in sorted(set(y))) + f" || 2026 (Ticks) {len(u2):2d} Tr PF {pf(u2):.2f} {u2.sum():+,.0f} $")
