# Runde 66a: Ausstieg per Indikator (5m/15m-EMA20, VWAP, 5m-Supertrend, 60m-EMA20) statt Tagesschluss + Stop-Treppe (BE, dann +1R),
# mit oder ohne festes Ziel, fuer die Paket-Bots. Trades speichern.
# (Vorlage 65a:) kleinere Ziele (0,5-1,5R, 1/4-1/3 Tages-ATR, naechstes Niveau ab 0,5R) fuer die Paket-Bots, Trades speichern.
# (Vorlage Runde 63b:) Trades der Paket-Bots mit Ausstieg 3R / bis Schluss / Ziel 1 Tages-ATR speichern, dann Prop-Test (bisheriges Paket, Ausstieg getauscht).
# Runde 63: individuelle SL/TP je Trade aus der Marktlage (Tages-ATR, Restplatz, Struktur, Trend-Regime) statt fester R-Ziele.
# Einstiege/Filter wie r62 (ohne Zusatzfilter). Vergleich je Basis-Kombi und fuer die Bots des bisherigen Pakets.
# (Kopf aus Runde 62:) Trades bis zum Tagesschluss laufen lassen - alle Einstiege (Eroeffnungsspannen, Crabel, Stretch, NEU Open-Drive, IFVG 15m)
# x Filter (Trend, Vortag, NEU 60m-EMA20 / VWAP / Vortagesschluss) x Ausstiege (3R wie bisher, bis Schluss, BE+bis Schluss, 5R+BE, Trailing).
# Robust = PF 2021-24 >= 1,2 UND PF 2025/26 >= 1,2. Trades der robusten Kombis werden gespeichert (fuer Pakete).
import sys, itertools, pickle, numba, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import markt, scalp
from trend5 import trend_minute
src = open("nacht/r34.py").read(); exec(src[src.index("@numba.njit"):src.index("EXITS =")].replace("cache=True", ""))
src = open("nacht/r54.py").read(); exec(src[src.index("def signale"):src.index("rows = []")].replace("def signale", "def ifvg_sig"))
T25 = pd.Timestamp("2025-01-01", tz="UTC").timestamp()
RTH = {"MGC": (500, 810), "MCL": (540, 870), "ES": (570, 960), "MNQ": (570, 960)}
EX = {"3R (bisher)": (3, 0, 0, 0, 0, 0), "2R": (2, 0, 0, 0, 0, 0), "bis Schluss": (0, 0, 0, 0, 0, 0), "BE ab 1R, bis Schluss": (0, 1, 0, 0, 0, 0),
      "5R + BE ab 1R": (5, 1, 0, 0, 0, 0), "BE 1R + Kerzen-Trail 15 ab 2R": (0, 1, 2, 0, 15, 0), "BE 1R + Kerzen-Trail 30 ab 2R": (0, 1, 2, 0, 30, 0),
      "Trail 2R Abstand ab 2R": (0, 0, 2, 2, 0, 0), "BE 1R + Trail 1,5R ab 2R": (0, 1, 2, 1.5, 0, 0)}
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()

@numba.njit
def sim2(t, o, h, l, c, nm, sj, sd_, sdist, zdist, be, tick, pv, fee):
    # wie sim, aber Ziel-Abstand je Trade (zdist <= 0: kein Ziel, bis Tagesschluss); optional Break-even ab 1R
    n = len(sj); N = len(t); out = np.full((n, 3), np.nan); frei = -1
    for q in range(n):
        i = sj[q] + 1
        if i >= N or i <= frei: continue
        if nm[i] >= 970 and nm[i] < 1080: continue
        if t[i] - t[i - 1] > 300: continue
        d = sd_[q]; sd = sdist[q]; fill = o[i] + d * tick; stop = fill - d * sd
        ziel = fill + d * zdist[q] if zdist[q] > 0 else (1e12 if d == 1 else -1e12)
        aus = np.nan; m = i; mfe = 0.0
        while m < N:
            if nm[m] >= 970 and nm[m] < 1080: aus = o[m] - d * tick; break
            if m > i and t[m] - t[m - 1] > 3600: aus = c[m - 1] - d * tick; m -= 1; break
            if d == 1 and l[m] <= stop: aus = min(o[m], stop) - tick; break
            if d == -1 and h[m] >= stop: aus = max(o[m], stop) + tick; break
            if (d == 1 and h[m] >= ziel + tick) or (d == -1 and l[m] <= ziel - tick): aus = ziel; break
            ex = h[m] if d == 1 else l[m]; mfe = max(mfe, (ex - fill) * d)
            if be > 0 and mfe >= be * sd:
                ns = fill + d * tick
                stop = max(stop, ns) if d == 1 else min(stop, ns)
            m += 1
        if np.isnan(aus): break
        out[q, 0] = ((aus - fill) * d * pv - fee) / (sd * pv); out[q, 1] = t[i]; out[q, 2] = t[min(m, N - 1)] + 60
        frei = m
    return out

@numba.njit
def sim3(t, o, h, l, c, nm, ind, sj, sd_, sdist, zdist, be_at, lock_at, lock_to, tick, pv, fee):
    # Ziel zdist (<= 0: keins); Stop-Treppe: ab be_at R Stop auf Einstieg, ab lock_at R Stop auf +lock_to R;
    # Indikator-Ausstieg: zeigt ind (am Kerzenschluss bekannt) gegen die Position -> raus zur naechsten Eroeffnung. Sonst Tagesschluss 16:10.
    n = len(sj); N = len(t); out = np.full((n, 3), np.nan); frei = -1
    for q in range(n):
        i = sj[q] + 1
        if i >= N or i <= frei: continue
        if nm[i] >= 970 and nm[i] < 1080: continue
        if t[i] - t[i - 1] > 300: continue
        d = sd_[q]; sd = sdist[q]; fill = o[i] + d * tick; stop = fill - d * sd
        ziel = fill + d * zdist[q] if zdist[q] > 0 else (1e12 if d == 1 else -1e12)
        aus = np.nan; m = i; mfe = 0.0
        while m < N:
            if nm[m] >= 970 and nm[m] < 1080: aus = o[m] - d * tick; break
            if m > i and t[m] - t[m - 1] > 3600: aus = c[m - 1] - d * tick; m -= 1; break
            if d == 1 and l[m] <= stop: aus = min(o[m], stop) - tick; break
            if d == -1 and h[m] >= stop: aus = max(o[m], stop) + tick; break
            if (d == 1 and h[m] >= ziel + tick) or (d == -1 and l[m] <= ziel - tick): aus = ziel; break
            ex = h[m] if d == 1 else l[m]; mfe = max(mfe, (ex - fill) * d)
            if be_at > 0 and mfe >= be_at * sd:
                ns = fill + d * tick
                stop = max(stop, ns) if d == 1 else min(stop, ns)
            if lock_at > 0 and mfe >= lock_at * sd:
                ns = fill + d * lock_to * sd
                stop = max(stop, ns) if d == 1 else min(stop, ns)
            if ind[m] == -d and m + 1 < N:
                aus = o[m + 1] - d * tick; m += 1; break
            m += 1
        if np.isnan(aus): break
        out[q, 0] = ((aus - fill) * d * pv - fee) / (sd * pv); out[q, 1] = t[i]; out[q, 2] = t[min(m, N - 1)] + 60
        frei = m
    return out
PB = [("MGC", "ORB Asien 20:00 30m", "T>=3", "ruhig"), ("MGC", "ORB Asien 18:00 60m", "T>=3", "unter Schnitt"), ("MGC", "ORB London 03:00 15m", "T>=3", "ruhig"),
      ("MGC", "Crabel Vortagesspanne", "T>=3", "ruhig"), ("MGC", "ORB COMEX 08:20 15m", "T>=3", "ruhig"), ("ES", "ORB NYSE 09:30 5m", "T>=3", "alle"),
      ("ES", "ORB NYSE 09:30 15m", "T>=3", "unter Schnitt"), ("MNQ", "ORB London 03:00 30m", "T>=3", "unter Schnitt"), ("MNQ", "ORB US 10:00 15m", "T>=3", "unter Schnitt"),
      ("MCL", "ORB Asien 18:00 60m", "T>=3", "alle"), ("MCL", "ORB NYSE 09:30 5m", "T>=3", "ruhig"), ("MCL", "ORB NYSE 09:30 15m", "T>=3", "ruhig"),
      ("MCL", "Stretch", "T>=3", "ruhig"), ("MCL", "ORB US 10:00 15m", "T>=2", "ruhig")]
PBS = set(PB); ORIGZ = {("MGC", "Crabel Vortagesspanne"): 2.0, ("MCL", "ORB Asien 18:00 60m"): 2.0, ("MCL", "ORB NYSE 09:30 15m"): 2.0, ("MCL", "Stretch"): 0.0}
for p_ in PB: ORIGZ.setdefault((p_[0], p_[1]), 3.0)
rows = []; SPEICHER = {}
for m in ("MGC", "MNQ", "ES", "MCL"):
    tick, pv = markt.SPEC[m]; d = markt.lade(m).reset_index(drop=True); d["t_close"] = d.t + 60
    t, o, h, l, c = (d[x].to_numpy() for x in ("t", "o", "h", "l", "c")); nm = d.nymin.to_numpy(np.int64); tcl = d.t_close.to_numpy()
    tt = trend_minute(m).reindex(tcl).fillna(0).to_numpy()
    tg = d[d.nymin < 970].groupby("tag").agg(H=("h", "max"), L=("l", "min")); r = tg.H - tg.L; ins = (tg.H < tg.H.shift()) & (tg.L > tg.L.shift())
    DF = {"ruhig": (r == r.rolling(7).min()) | ins, "unter Schnitt": (r < r.rolling(10).mean()) | ins, "NR4": (r == r.rolling(4).min()) | ins}
    DF = {k: d.tag.map(v.shift().fillna(False).astype(bool)).fillna(False).to_numpy().astype(bool) for k, v in DF.items()}
    atrd = d.tag.map(r.rolling(14).mean().shift()).to_numpy()
    vor = tg.shift(); vH = d.tag.map(vor.H).to_numpy(); vL = d.tag.map(vor.L).to_numpy()
    cl16 = d[d.nymin == 959].drop_duplicates("tag").set_index("tag").c; vS = d.tag.map(cl16.shift()).to_numpy()
    k6 = d.groupby(d.t // 3600).agg(t=("t", "first"), c=("c", "last")); k6["tz"] = k6.t // 3600 * 3600 + 3600; e20 = ema(k6.c.to_numpy(), 20)
    ix = np.searchsorted(k6.tz.to_numpy(), tcl, side="right") - 1; tr60 = np.sign(k6.c.to_numpy()[ix] - e20[ix])
    pv_ = (d.h + d.l + d.c) / 3 * d.v; vw = (pv_.groupby(d.tag).cumsum() / d.v.groupby(d.tag).cumsum().replace(0, np.nan)).to_numpy()
    minst = 3 * (2 * tick * pv + 1.24) / pv
    S = {}
    for nmx, (s0, n) in {"ORB Asien 18:00 60m": (1080, 60), "ORB Asien 20:00 30m": (1200, 30), "ORB London 03:00 15m": (180, 15), "ORB London 03:00 30m": (180, 30),
                         "ORB COMEX 08:20 15m": (500, 15), "ORB NYSE 09:30 5m": (570, 5), "ORB NYSE 09:30 15m": (570, 15), "ORB US 10:00 15m": (600, 15)}.items():
        a = scalp.orb(d, tick, s0, n, 1, fenster=60); S[nmx] = (np.searchsorted(tcl, a.t.to_numpy()), a.dir.to_numpy().astype(np.int64), a.stop.to_numpy())
    x = d[(d.nymin < 840) & ((d.c > vH) | (d.c < vL))].groupby("tag").head(1); j = x.index.to_numpy(); dr = np.where(c[j] > vH[j], 1, -1)
    S["Crabel Vortagesspanne"] = (j, dr, np.where(dr == 1, c[j] - vL[j], vH[j] - c[j]) + 2 * tick)
    s0, s1 = RTH[m]; rth = d[(d.nymin >= s0) & (d.nymin < s1)]; g = rth.groupby("tag").agg(O=("o", "first"), H=("h", "max"), L=("l", "min"))
    strc = np.minimum(g.H - g.O, g.O - g.L).rolling(10).mean().shift(); O = d.tag.map(g.O).to_numpy(); SS = d.tag.map(strc).to_numpy()
    x = d[(d.nymin >= s0) & (d.nymin < s1 - 60) & ((d.c > O + SS) | (d.c < O - SS))].groupby("tag").head(1); j = x.index.to_numpy(); dr = np.where(c[j] > O[j], 1, -1)
    S["Stretch"] = (j, dr, np.abs(c[j] - O[j]) + 2 * tick)
    for zt in (600, 630, 660):      # NEU Open-Drive: zur Uhrzeit in Tagesrichtung (ab Handelsbeginn), Bewegung >= 0,25 Tages-ATR, Stop an der Eroeffnung
        x = d[(d.nymin == zt - 1)]; x = x.drop_duplicates("tag"); j = x.index.to_numpy(); mv = c[j] - O[j]
        ok = np.abs(mv) >= 0.25 * atrd[j]; j = j[ok]; dr = np.sign(mv[ok]).astype(np.int64)
        S[f"NEU Open-Drive {zt // 60}:{zt % 60:02d}"] = (j, dr, np.abs(c[j] - O[j]) + 2 * tick)
    k15 = d.groupby(d.t // 900).agg(t=("t", "first"), o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
    s = np.array(ifvg_sig(*(k15[x].to_numpy() for x in "ohlc"), 3, False)); jk = s[:, 0].astype(int)
    j = np.searchsorted(tcl, k15.t.to_numpy()[jk] + 900) ; ok = j < len(tcl); j = j[ok]; dr = s[ok, 1].astype(np.int64)
    S["IFVG 15m"] = (j, dr, np.abs(k15.c.to_numpy()[jk][ok] - s[ok, 2]) + tick)
    # Kontext je Minute: laufendes Tageshoch/-tief (ab 18:00), Vorwoche Hoch/Tief
    kk = pd.DataFrame({"tag": d.tag, "h": h, "l": l}); dhi = kk.groupby("tag").h.cummax().to_numpy(); dlo = kk.groupby("tag").l.cummin().to_numpy()
    wk = pd.to_datetime(d.t, unit="s").dt.to_period("W"); wg = d.groupby(wk.values).agg(H=("h", "max"), L=("l", "min")).shift()
    wH = pd.Series(wk.values).map(wg.H).to_numpy(); wL = pd.Series(wk.values).map(wg.L).to_numpy()
    def htf_richtung(tfm, art):
        k = d.groupby(d.t // (60 * tfm)).agg(t=("t", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).reset_index(drop=True)
        k["tz"] = k.t // (60 * tfm) * 60 * tfm + 60 * tfm; kc = k.c.to_numpy()
        if art == "ema": r_ = np.sign(kc - ema(kc, 20))
        else:
            kh, kl = k.h.to_numpy(), k.l.to_numpy(); pc_ = np.r_[kc[0], kc[:-1]]
            atr_ = pd.Series(np.maximum(kh - kl, np.maximum(abs(kh - pc_), abs(kl - pc_)))).ewm(alpha=1 / 10, adjust=False).mean().to_numpy()
            up = (kh + kl) / 2 - 3 * atr_; dn = (kh + kl) / 2 + 3 * atr_; fu = up.copy(); fd = dn.copy(); r_ = np.ones(len(kc))
            for i_ in range(1, len(kc)):
                fu[i_] = up[i_] if (up[i_] > fu[i_ - 1] or kc[i_ - 1] < fu[i_ - 1]) else fu[i_ - 1]
                fd[i_] = dn[i_] if (dn[i_] < fd[i_ - 1] or kc[i_ - 1] > fd[i_ - 1]) else fd[i_ - 1]
                r_[i_] = (1 if kc[i_] > fd[i_ - 1] else -1) if r_[i_ - 1] == -1 else (-1 if kc[i_] < fu[i_ - 1] else 1)
        ix_ = np.searchsorted(k.tz.to_numpy(), tcl, side="right") - 1
        return np.where(ix_ >= 0, r_[np.maximum(ix_, 0)], 0).astype(np.int64)
    INDS = {"kein Indikator": np.zeros(len(c), np.int64), "5m-EMA20": htf_richtung(5, "ema"), "15m-EMA20": htf_richtung(15, "ema"),
            "VWAP": np.nan_to_num(np.sign(c - vw)).astype(np.int64), "5m-Supertrend": htf_richtung(5, "st"), "60m-EMA20": tr60.astype(np.int64)}
    for sn, (j, dr, st) in S.items():
        o_ = np.argsort(j, kind="stable"); j, dr, st = j[o_], dr[o_], st[o_]
        ok_ = j + 1 < len(o); j, dr, st = j[ok_], dr[ok_], st[ok_]
        ein = o[j + 1] + dr * tick; A = atrd[j]
        rest = np.where(dr == 1, dlo[j] + A - ein, ein - (dhi[j] - A))          # Restplatz bis zum erwarteten Tageshoch/-tief
        lev = np.stack([vH[j], vL[j], vS[j], wH[j], wL[j]], 1)
        abst = (lev - ein[:, None]) * dr[:, None]; abst = np.where(abst >= st[:, None], abst, np.inf); struk = np.nanmin(abst, 1)   # naechstes Niveau >= 1R entfernt
        struk = np.where(np.isfinite(struk), struk, 0.0)
        tv = dr * tt[j]
        TREPPE = {"keine": (0.0, 0.0, 0.0), "BE ab 1R": (1.0, 0.0, 0.0), "BE ab 1R, +1R ab 2R": (1.0, 2.0, 1.0), "BE ab 1,5R, +1R ab 2,5R": (1.5, 2.5, 1.0)}
        for (tn, tmin), dn, zielart, (inn, indarr), (trn, (b1, b2, b3)) in itertools.product((("-", -9), ("T>=2", 2), ("T>=3", 3)), ("alle", "ruhig", "unter Schnitt", "NR4"),
                                                                                           ("Ziel wie bisher", "ohne Ziel"), INDS.items(), TREPPE.items()):
            if (m, sn, tn, dn) not in PBS: continue
            orig = ORIGZ[(m, sn)]
            sda = st; zda = orig * st if zielart == "Ziel wie bisher" else np.zeros(len(st)); zn = f"{zielart} | {inn} | {trn}"
            mk = (st >= minst) & (tv >= tmin) & np.isfinite(A)
            if dn != "alle": mk &= DF[dn][j]
            if mk.sum() < 40: continue
            out = sim3(t, o, h, l, c, nm, indarr, j[mk], dr[mk], sda[mk], zda[mk], b1, b2, b3, tick, pv, 1.24)
            okk = ~np.isnan(out[:, 0]); R = out[okk, 0]; ta = out[okk, 2]
            if len(R) < 40: continue
            usd = R * np.floor(np.maximum(150 / (sda[mk][okk] * pv), 1)) * sda[mk][okk] * pv     # $ bei 150 $ Risiko (mind. 1 Kontrakt)
            SPEICHER[(m, sn, tn, dn, zn)] = pd.DataFrame({"t_ein": out[okk, 1], "t_aus": ta, "R": R, "stop": sda[mk][okk]})
            rows.append(dict(m=m, strategie=sn, trend=tn, vortag=dn, ausstieg=zn, n=len(R), mon=len(R) / 60, wr=(R > 0).mean(), pf=scalp.pf(R), avgR=R.mean(), usd150=usd.sum(),
                             pf_21_24=scalp.pf(R[ta < T25]), pf_25_26=scalp.pf(R[ta >= T25])))
        print(m, sn, len(rows), flush=True)
import pickle; pickle.dump(SPEICHER, open("nacht/r66_tr.pkl", "wb")); print(len(SPEICHER))
