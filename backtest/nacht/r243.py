# Runde 243: Dr. Alexander Elder ("Alles, was Sie ueber Trading wissen muessen" / The New Trading for a Living) - Kernregeln getestet.
#  Triple Screen: Bildschirm 1 (Gezeiten) = Impuls-System auf der hoeheren Zeiteinheit (EMA13-Steigung + MACD-Histogramm-Steigung
#                 12/26/9: gruen = beide steigen, rot = beide fallen, blau = gemischt).  Faktor ~5 zwischen den Zeiteinheiten.
#                 Bildschirm 2 (Welle) = Force Index EMA2 gegen die Gezeiten (Ruecksetzer: FI2 < 0 im Aufwaertstrend).
#                 Bildschirm 3 = Buy-Stop 1 Tick ueber dem Hoch der Signalkerze (Sell-Stop unter dem Tief), gilt N Kerzen.
#  Stop: SafeZone (Mittel der Unterschreitungen der Vorkerzen-Tiefs ueber 10 Kerzen x Faktor, unter dem Signal-Tief) oder Signal-Tief.
#  Ziel: 1,5R / 2R / 3R / Kanal (EMA22 + Kanalbreite, Hoehe so dass 95 % der letzten 100 Schluesse innen lagen) / Zeitausstieg.
#  Geldregeln 2 % / 6 % beeinflussen nur die Groesse, nicht die Kante -> hier 1 Kontrakt, Kante zuerst.
#  A) MNQ intraday: 5m-Einstieg, 30m- bzw. 60m-Gezeiten, nur RTH 09:35-15:00 Signal, raus 15:59.  Kosten 2,48 $ + 1 Tick je Seite.
#  B) MNQ Swing: Tages-Einstieg, Wochen-Gezeiten (Elders Original), Zeitausstieg 10 Tage.
#  C) BTC Swing (Binance 1m -> Tag/Woche UTC), Kosten 12 Bp je Runde.
#  Kontrollen: "gegen" (Gezeiten umgedreht) und "Muenze" (Richtung zufaellig, gleiche Einstiegslogik).  Lernen 2021-23 | Pruefen 2024-25 | Test 2026.
import sys, glob, zipfile, itertools; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt

def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()
def impuls(c):
    e = ema(c, 13); m = ema(c, 12) - ema(c, 26); hi = m - ema(m, 9)
    de, dh = np.r_[0, np.diff(e)], np.r_[0, np.diff(hi)]
    return np.where((de > 0) & (dh > 0), 1, np.where((de < 0) & (dh < 0), -1, 0))
def balken(t, o, h, l, c, v, sek):
    k = t // sek; g = pd.DataFrame({"k": k, "o": o, "h": h, "l": l, "c": c, "v": v}).groupby("k")
    b = g.agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")).reset_index(); return b

@numba.njit
def lauf(o, h, l, c, sig, stopd, ziel, darf, raus, gueltig, maxh, kosten_pkt, tick):
    # sig: +1/-1 an Kerze j (Schluss). Stop-Order an h[j]+tick / l[j]-tick fuer 'gueltig' Kerzen; Stop = Einstieg -/+ stopd[j]
    # ziel: R-Vielfaches (0 = kein Ziel); raus[i]: Zwangsausstieg zum Schluss von i; maxh: max Kerzen im Trade.  Konservativ: Stop vor Ziel.
    N = len(c); res = np.zeros(N); ein_i = np.full(N, -1); i = 1
    while i < N - 1:
        s = sig[i]
        if s == 0 or not darf[i]: i += 1; continue
        lvl = h[i] + tick if s > 0 else l[i] - tick; j = i + 1; gef = -1
        while j < N and j <= i + gueltig:
            if raus[j - 1]: break
            if s > 0 and h[j] >= lvl: gef = j; break
            if s < 0 and l[j] <= lvl: gef = j; break
            j += 1
        if gef < 0: i += 1; continue
        e = max(lvl, o[gef]) if s > 0 else min(lvl, o[gef])
        st = e - s * stopd[i]; tp = e + s * ziel * stopd[i] if ziel > 0 else np.nan; k = gef; aus = np.nan
        while k < N:
            if s > 0 and l[k] <= st: aus = min(st, o[k]) if k > gef else st; break
            if s < 0 and h[k] >= st: aus = max(st, o[k]) if k > gef else st; break
            if ziel > 0 and ((s > 0 and h[k] >= tp) or (s < 0 and l[k] <= tp)): aus = tp; break
            if raus[k] or k - gef >= maxh: aus = c[k]; break
            k += 1
        if k >= N: break
        res[k] += s * (aus - e) - kosten_pkt; ein_i[k] = gef; i = k + 1
    return res, ein_i

def safezone(l, h, rich, n=10, f=2.0):
    pen_d = np.maximum(np.r_[0, l[:-1] - l[1:]], 0); pen_u = np.maximum(np.r_[0, h[1:] - h[:-1]], 0)
    cnt_d = pd.Series((pen_d > 0).astype(float)).rolling(n).sum().to_numpy(); cnt_u = pd.Series((pen_u > 0).astype(float)).rolling(n).sum().to_numpy()
    avg_d = pd.Series(pen_d).rolling(n).sum().to_numpy() / np.maximum(cnt_d, 1); avg_u = pd.Series(pen_u).rolling(n).sum().to_numpy() / np.maximum(cnt_u, 1)
    return np.where(rich > 0, f * avg_d, f * avg_u)

def kanal_ziel(c, n=100):
    e = ema(c, 22); a = np.abs(c - e) / e; w = pd.Series(a).rolling(n, min_periods=50).quantile(0.95).to_numpy(); return e, w

pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12)
def zeile(name, r, per, einheit):
    m = r != 0; x = r[m]; p = per[m]
    if len(x) < 20: return None
    return dict(Variante=name, N=len(x), Treffer=round((x > 0).mean(), 2), PF=round(pf(x), 2), Summe=round(x.sum() * einheit),
                PF_L=round(pf(x[p == 0]), 2), PF_P=round(pf(x[p == 1]), 2), PF_T=round(pf(x[p == 2]), 2), N_T=int((p == 2).sum()))

def teste(tag, o, h, l, c, v, tide, per, darf, raus, tick, kosten_pkt, einheit, maxh, stopvar, zielvar, gueltigvar):
    fi2 = ema(np.r_[0, np.diff(c)] * v, 2); rng = np.random.default_rng(7); rows = []
    for modus, tmode, sv, zv, gv in itertools.product(("Elder", "gegen", "Muenze"), ("gruen", "nicht rot"), stopvar, zielvar, gueltigvar):
        if tmode == "gruen": lang, kurz = tide == 1, tide == -1
        else: lang, kurz = tide >= 0, tide <= 0
        sig = np.where(lang & (fi2 < 0), 1, np.where(kurz & (fi2 > 0), -1, 0))   # blau bei 'nicht rot': beide Richtungen
        if modus == "gegen": sig = -sig
        if modus == "Muenze": sig = np.where(sig != 0, rng.choice([-1, 1], len(sig)), 0)
        # Stop-Abstand gemessen vom EINSTIEGSNIVEAU (1 Tick jenseits der Signalkerze): Kerze = hinter dem anderen Kerzenende,
        # SafeZone = hinter dem Signalkerzen-Extrem minus Faktor x mittlere Unterschreitung
        sd = (h - l) + 2 * tick
        if sv == "SafeZone": sd = sd + safezone(l, h, sig)
        sd = np.maximum(sd, 4 * tick)
        zz = zv if isinstance(zv, float) else 0.0
        r, _ = lauf(o, h, l, c, sig.astype(np.int64), sd, zz, darf, raus, gv, maxh, kosten_pkt, tick)
        z = zeile(f"{modus:6s} {tmode:9s} {sv:8s} Ziel {zv} gueltig {gv}", r, per, einheit)
        if z: z["modus"] = modus; rows.append(z)
    R = pd.DataFrame(rows)
    print(f"\n######## {tag}: {len(R)} Varianten")
    for mo in ("Elder", "gegen", "Muenze"):
        q = R[R.modus == mo]; print(f"  {mo:6s}: Median-PF {q.PF.median():.2f} | PF>1: {(q.PF > 1).mean():.0%} | alle 3 Zeitraeume >1: {((q.PF_L > 1) & (q.PF_P > 1) & (q.PF_T > 1)).mean():.0%}")
    q = R[R.modus == "Elder"].sort_values("PF_L", ascending=False)
    print("  Elder - Top 8 nach LERN-PF (Pruefen/Test sind die ehrlichen Spalten):"); print(q.head(8).drop(columns="modus").to_string(index=False))
    return R

# ---------------- A) MNQ intraday
d = markt.lade("MNQ"); t = d.t.to_numpy(np.int64)
jahr = pd.to_datetime(t, unit="s").year.to_numpy()
for tide_sek, name in ((1800, "30m"), (3600, "60m")):
    b = balken(t, *(d[x].to_numpy(np.float64) for x in "ohlcv"), 300)
    tb = b.k.to_numpy() * 300; ny = pd.to_datetime(tb, unit="s", utc=True).tz_convert("America/New_York"); nm = (ny.hour * 60 + ny.minute).to_numpy()
    B = balken(t, *(d[x].to_numpy(np.float64) for x in "ohlcv"), tide_sek); imp = impuls(B.c.to_numpy())
    fertig = (tb + 300) // tide_sek - 1; pos = np.searchsorted(B.k.to_numpy(), fertig, side="right") - 1
    tide = np.where(pos >= 0, imp[np.clip(pos, 0, None)], 0)
    y = ny.year.to_numpy(); per = np.where(y <= 2023, 0, np.where(y <= 2025, 1, 2))
    darf = (nm >= 575) & (nm <= 900); raus = (nm == 955) | np.r_[(tb[1:] - tb[:-1]) > 3600, True]
    teste(f"MNQ intraday 5m, Gezeiten {name}", b.o.to_numpy(), b.h.to_numpy(), b.l.to_numpy(), b.c.to_numpy(), b.v.to_numpy(), tide, per, darf, raus,
          0.25, (2 * 2.48 + 2 * 0.5) / 2.0, 2.0, 80, ("SafeZone", "Kerze"), (1.5, 2.0, 3.0, "Zeit"), (1, 3))

# ---------------- B) MNQ Swing Tag/Woche (Tag = NY-Sitzung 18:00-17:00)
sess = pd.to_datetime(t + 6 * 3600, unit="s", utc=True).tz_convert("America/New_York").normalize()
sid = sess.tz_localize(None).to_numpy().astype("datetime64[D]").astype(np.int64)   # Tagesnummer (Einheit-sicher)
D = pd.DataFrame({"k": sid, "o": d.o, "h": d.h, "l": d.l, "c": d.c, "v": d.v}).groupby("k").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")).reset_index()
D = D[D.v > 0].reset_index(drop=True); dt = pd.to_datetime(D.k * 86400, unit="s"); wk = (dt - pd.to_timedelta(dt.dt.weekday, unit="D")).dt.normalize()
W = D.groupby(wk).c.last(); impw = pd.Series(impuls(W.to_numpy()), index=W.index)
tideD = np.array([impw.get(x - pd.Timedelta(days=7), 0) for x in wk])     # nur ABGESCHLOSSENE Vorwoche
yD = dt.dt.year.to_numpy(); perD = np.where(yD <= 2023, 0, np.where(yD <= 2025, 1, 2))
teste("MNQ Swing Tag, Gezeiten Woche", D.o.to_numpy(), D.h.to_numpy(), D.l.to_numpy(), D.c.to_numpy(), D.v.to_numpy(), tideD, perD,
      np.ones(len(D), bool), np.zeros(len(D), bool), 0.25, (2 * 2.48 + 2 * 0.5) / 2.0, 2.0, 10, ("SafeZone", "Kerze"), (2.0, 3.0, "Zeit"), (1, 3))

# ---------------- C) BTC Swing Tag/Woche
X = []
for f in sorted(glob.glob("daten/binance_1m/*.zip")):
    with zipfile.ZipFile(f) as z: x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5])
    x.columns = ["t", "o", "h", "l", "c", "v"]; x = x[pd.to_numeric(x.t, errors="coerce").notna()].astype(float)
    x["t"] = (np.where(x.t > 1e14, x.t // 1000, x.t) // 1000).astype(np.int64); X.append(x)
x = pd.concat(X).drop_duplicates("t").sort_values("t")
Db = balken(x.t.to_numpy(), *(x[q].to_numpy() for q in "ohlcv"), 86400); dtb = pd.to_datetime(Db.k * 86400, unit="s")
wkb = (dtb - pd.to_timedelta(dtb.dt.weekday, unit="D")).dt.normalize(); Wb = Db.groupby(wkb).c.last(); iw = pd.Series(impuls(Wb.to_numpy()), index=Wb.index)
tideB = np.array([iw.get(q - pd.Timedelta(days=7), 0) for q in wkb]); yb = dtb.dt.year.to_numpy(); perB = np.where(yb <= 2022, 0, np.where(yb <= 2024, 1, 2))
cb = Db.c.to_numpy()
# BTC: Ergebnis in Prozent je Trade (Kosten 12 Bp je Runde) -> Preise logarithmisch, 1 Punkt = 1 %
lg = lambda a: np.log(a) * 100
teste("BTC Swing Tag, Gezeiten Woche (Einheit %, 12 Bp)", lg(Db.o.to_numpy()), lg(Db.h.to_numpy()), lg(Db.l.to_numpy()), lg(cb), Db.v.to_numpy(), tideB, perB,
      np.ones(len(Db), bool), np.zeros(len(Db), bool), 0.001, 0.12, 1.0, 10, ("SafeZone", "Kerze"), (2.0, 3.0, "Zeit"), (1, 3))
print("\nLesart BTC: Summe = Summe der %-Ergebnisse je Trade (1 Einheit).  Perioden BTC: Lernen 2019-22 | Pruefen 2023-24 | Test 2025-26.")
