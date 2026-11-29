#!/usr/bin/env python3
# r761: Devisen-Fixing (London 16:00 / Tokio 09:55 JST) auf EURUSD und Gold/Silber-Verhaeltnis - genau nach r761_vorab.json (Commit 3ab1f25).
# Lernen 2013-2019, Pruefen 2020-2026 einmal. Je Familie EINE Variante (bester Lern-Schnitt, mind. 60 Trades, Lern-PF > 1).
import sys, glob
import numpy as np, pandas as pd
from pathlib import Path
sys.path.insert(0, "/home/user/btc")
from lesen import histdata_echt_utc

AUS = Path(__file__).resolve().parent
H = "/home/user/btc/histdata"
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
NZ = 1000
rng = np.random.default_rng(761)
LOG, CSV = [], []


def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)


def kenn(x):
    x = np.asarray(x, float)
    if len(x) == 0:
        return dict(n=0, schnitt=np.nan, pf=np.nan, treffer=np.nan, summe=0.0)
    g, v = x[x > 0].sum(), -x[x < 0].sum()
    return dict(n=len(x), schnitt=x.mean() * 100, pf=g / v if v > 0 else np.inf, treffer=(x > 0).mean() * 100, summe=x.sum() * 100)


def fmt(k):
    return f"n={k['n']:4d}  Schnitt {k['schnitt']:+.4f} %  PF {k['pf']:.2f}  Treffer {k['treffer']:.0f} %  Summe {k['summe']:+.1f} %"


def auswahl(fam, var):
    p("  Alle Varianten (Lernen | Pruefen nur zur Offenlegung, NICHT zur Auswahl):")
    best, bm = None, -np.inf
    for name, (rl, rp) in var.items():
        kl, kp = kenn(rl), kenn(rp)
        CSV.append(dict(familie=fam, variante=name, **{f"lern_{a}": b for a, b in kl.items()}, **{f"pruef_{a}": b for a, b in kp.items()}))
        p(f"   {name:34s} L: {fmt(kl)}\n   {'':34s} P: {fmt(kp)}")
        if kl["n"] >= 60 and kl["pf"] > 1 and kl["schnitt"] > bm:
            best, bm = name, kl["schnitt"]
    return best


def urteil(fam, name, kp, pz):
    if name is None:
        p(f"\n  >>> {fam}: keine Variante erfuellt die Auswahl -> nichts zu pruefen."); return False
    ok = kp["pf"] > 1.1 and kp["schnitt"] > 0 and pz < 0.05
    p(f"\n  >>> {fam}: gewaehlt '{name}' | PRUEFEN: {fmt(kp)} | Kontroll-p = {pz:.3f} -> {'ERFOLG' if ok else 'durchgefallen'}")
    return ok


p("r761 - Devisen-Fixing (EURUSD) und Gold/Silber-Verhaeltnis (Vorab: r761_vorab.json, Commit 3ab1f25)")
p("Lernen 2013-2019 | Pruefen 2020-2026\n")
ergebnis = {}

# ================================================================ F1/F2 Fixing
E = pd.concat([pd.read_parquet(f, columns=["t", "o"]) for f in sorted(glob.glob(f"{H}/EURUSD_1m/*.parquet"))]).sort_values("t")
E = E.drop_duplicates("t")
tE, oE = E.t.values.astype(np.int64), E.o.values
p(f"EURUSD: {len(E):,} Minuten {pd.to_datetime(tE[0], unit='s').date()} - {pd.to_datetime(tE[-1], unit='s').date()}")
KOST_E = 0.00008                       # 0,8 Pip je Runde


def preis(ts):
    """Eroeffnung der ersten Minute >= ts (hoechstens 5 Min spaeter), sonst NaN."""
    i = np.searchsorted(tE, ts)
    i2 = np.minimum(i, len(tE) - 1)
    ok = (i < len(tE)) & (tE[i2] - ts < 300)
    return np.where(ok, oE[i2], np.nan)


def sek(ix):
    """UTC-Sekunden unabhaengig von der Zeiteinheit (pandas speichert hier Mikrosekunden - eigener Fehler im 1. Lauf)."""
    return ((ix - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values


tage = pd.bdate_range("2013-01-02", "2026-11-13")
# letzter Handelstag je Monat (unter den Werktagen mit Daten)
def fix_zeiten(art):
    if art == "London":
        lok = pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=16) for d in tage]).tz_localize("Europe/London")
        return (sek(lok)).astype(np.int64)
    return (sek((tage + pd.Timedelta(minutes=55)).tz_localize("UTC"))).astype(np.int64)


def fam_fix(art):
    fz = fix_zeiten(art)
    da = ~np.isnan(preis(fz))
    tg = tage[da]; fz = fz[da]
    me = pd.Series(tg).groupby([tg.year, tg.month]).transform("max").values == tg.values
    lern = np.asarray(tg.year <= 2019); pruef = np.asarray(tg.year >= 2020)
    var, det = {}, {}
    for seite in ("vor", "nach"):
        for W in (30, 60, 120):
            a = fz - W * 60 if seite == "vor" else fz
            b = fz if seite == "vor" else fz + W * 60
            pa, pb = preis(a), preis(b)
            r = ((pa - pb) if seite == "vor" else (pb - pa)) / pa - KOST_E / pa
            for tagart in ("alle", "Monatsende"):
                m = ~np.isnan(r) & (me if tagart == "Monatsende" else True)
                name = f"{seite} W{W} {tagart}"
                var[name] = (r[m & lern], r[m & pruef])
                det[name] = (seite, W, tagart, m & pruef)
    best = auswahl(f"F{1 if art == 'London' else 2}", var)
    if best is None:
        return urteil(art, None, None, 1)
    seite, W, tagart, m0 = det[best]
    a0 = (fz - W * 60 if seite == "vor" else fz)[m0]
    ist = var[best][1]; kp = kenn(ist)
    # Kontrolle: gleiche Fensterlaenge zu zufaelliger anderer Uhrzeit (Abstand >= 3 h + W), gleiche Tage, gleiche Ausrichtung
    zm = []
    while len(zm) < NZ:
        d = int(rng.integers(-720, 721))
        if abs(d) < 180 + W:
            continue
        a, b = a0 + d * 60, a0 + d * 60 + W * 60
        pa, pb = preis(a), preis(b)
        r = ((pa - pb) if seite == "vor" else (pb - pa)) / pa - KOST_E / pa
        r = r[~np.isnan(r)]
        if len(r) > 0.8 * len(a0):
            zm.append(r.mean())
    zm = np.array(zm)
    pz = (np.sum(zm >= np.mean(ist)) + 1) / (NZ + 1)
    p(f"   Kontrolle: Zufalls-Uhrzeiten Schnitt {zm.mean() * 100:+.4f} % (95 %-Grenze {np.quantile(zm, 0.95) * 100:+.4f} %)")
    # Empfindlichkeit Kosten (nur Info)
    for kpip in (0.0, 1.5):
        r2 = ist + KOST_E / 1.1 - kpip * 1e-4 / 1.1
        p(f"   Kosten {kpip} Pip statt 0,8: Schnitt {r2.mean() * 100:+.4f} %, PF {kenn(r2)['pf']:.2f}")
    # Jahre im Pruefen
    tp = tg[m0]
    p("   je Jahr (Pruefen): " + " | ".join(f"{y}: {kenn(ist[tp.year == y])['pf']:.2f}" for y in sorted(set(tp.year))))
    return urteil(f"F{1 if art == 'London' else 2} {art}-Fixing", best, kp, pz)


for art in ("London", "Tokio"):
    p(f"\n=============== F{1 if art == 'London' else 2}  {art}-Fixing EURUSD (vor: short bis zum Fix, nach: long ab dem Fix)")
    ergebnis[art] = fam_fix(art)
del E, tE, oE

# ================================================================ F3 Gold/Silber-Verhaeltnis
p("\n=============== F3  Gold/Silber-Verhaeltnis (Tagesbasis 16:00 NY, gegen die Abweichung)")
Z = np.load(SP + "gold5s.npz")
tG = (histdata_echt_utc(Z["t"].astype(np.int64) * 1000) // 1000).astype(np.int64)
q = Z["q"]; mG = (q[:, 3].astype(np.float64) + q[:, 7]) / 2; del q, Z
o_ = np.argsort(tG, kind="stable"); tG, mG = tG[o_], mG[o_]
S = pd.concat([pd.read_parquet(f, columns=["t", "c"]) for f in sorted(glob.glob(f"{H}/XAGUSD_1m/*.parquet"))]).sort_values("t").drop_duplicates("t")
tS, cS = S.t.values.astype(np.int64), S.c.values; del S
p(f"Gold 5 s: {len(tG):,} | Silber 1 Min: {len(tS):,}")

ny = pd.bdate_range("2013-01-15", "2026-11-13")


def tageskurs(t, x, hh, mm, maxalt):
    lok = pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=hh, minute=mm) for d in ny]).tz_localize("America/New_York")
    ts = (sek(lok)).astype(np.int64)
    i = np.searchsorted(t, ts, "right") - 1
    ok = (i >= 0) & (ts - t[np.maximum(i, 0)] <= maxalt)
    return np.where(ok, x[np.maximum(i, 0)], np.nan)


G16, S16 = tageskurs(tG, mG, 16, 0, 600), tageskurs(tS, cS, 15, 59, 600)       # Silber-Kerze 15:59 schliesst 16:00
G165, S165 = tageskurs(tG, mG, 16, 5, 600), tageskurs(tS, cS, 16, 4, 600)       # Ausfuehrung 5 Min nach dem Signal
ok = ~np.isnan(G16) & ~np.isnan(S16) & ~np.isnan(G165) & ~np.isnan(S165)
D = pd.DataFrame(dict(G=G16, S=S16, Ge=G165, Se=S165), index=ny)[ok]
D["L"] = np.log(D.G / D.S)
p(f"Tage mit beiden Kursen: {len(D)} ({D.index[0].date()} - {D.index[-1].date()}), Verhaeltnis {D.G.iloc[0] / D.S.iloc[0]:.1f} -> {D.G.iloc[-1] / D.S.iloc[-1]:.1f}")
KOST_GS, SWAP = 0.0009, 0.0002
idx = D.index; Ge, Se = D.Ge.values, D.Se.values


def zreihe(N):
    L = D.L
    return ((L - L.rolling(N).mean()) / L.rolling(N).std()).values


def handel(z, e, Hmax):
    """Liefert Liste (einstiegs_tag_index, rendite)."""
    out, pos, i0 = [], 0, 0
    for i in range(len(z)):
        zi = z[i]
        if pos == 0:
            if np.isnan(zi):
                continue
            if zi > e:
                pos, i0 = -1, i
            elif zi < -e:
                pos, i0 = 1, i
        else:
            raus = (i - i0 >= Hmax) or (not np.isnan(zi) and ((pos == -1 and zi <= 0) or (pos == 1 and zi >= 0)))
            if raus or i == len(z) - 1:
                nacht = (idx[i] - idx[i0]).days
                r = pos * (0.5 * (Ge[i] / Ge[i0] - 1) - 0.5 * (Se[i] / Se[i0] - 1)) - KOST_GS - SWAP * nacht
                out.append((i0, r)); pos = 0
    return out


lernT = idx.year <= 2019
var3, det3 = {}, {}
for N in (20, 60):
    z = zreihe(N)
    for e in (1.5, 2.0):
        for Hm in (10, 20):
            tr = handel(z, e, Hm)
            ii = np.array([a for a, _ in tr], int); rr = np.array([b for _, b in tr])
            name = f"N{N} e{e} H{Hm}"
            var3[name] = (rr[lernT[ii]], rr[~lernT[ii]])
            det3[name] = (N, e, Hm)
b3 = auswahl("F3", var3)
if b3:
    N, e, Hm = det3[b3]
    z = zreihe(N); ist = var3[b3][1]; kp = kenn(ist)
    zm = []
    n = len(z)
    for _ in range(NZ):
        k = int(rng.integers(250, n - 250))
        tr = handel(np.roll(z, k), e, Hm)
        rr = np.array([b for a, b in tr if not lernT[a]])
        if len(rr):
            zm.append(rr.mean())
    zm = np.array(zm)
    pz = (np.sum(zm >= ist.mean()) + 1) / (len(zm) + 1)
    p(f"   Kontrolle (Signal verschoben): Schnitt {zm.mean() * 100:+.3f} % (95 %-Grenze {np.quantile(zm, 0.95) * 100:+.3f} %)")
    ergebnis["GoldSilber"] = urteil("F3 Gold/Silber", b3, kp, pz)

p("\n=============== ERGEBNIS")
for k_, v_ in ergebnis.items():
    p(f"  {k_}: {'ERFOLG' if v_ else 'kein Erfolg'}")
pd.DataFrame(CSV).to_csv(AUS / "r761_varianten.csv", index=False)
(AUS / "r761_log.txt").write_text("\n".join(LOG) + "\n")
p("Geschrieben: r761_varianten.csv, r761_log.txt")
