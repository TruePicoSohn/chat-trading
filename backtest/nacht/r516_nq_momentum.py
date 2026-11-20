# Runde 516: Einfache MFFU-taugliche Intraday-Familien auf 9 Jahren NAS100-TICKS (HistData 2017-2025, 1-s-Ausfuehrung, flat 16:00 NY),
# alle Abstaende relativ zur Tages-ATR (skaliert mit dem Kursniveau). Kosten 1,74 Punkte je Runde (MNQ: 2,48 $ Gebuehr + 2 Ticks Schlupf).
# F1 ORB 09:30 (Box 5/15/30 min; Einstieg erster 5-min-Schluss ausserhalb bis 11:00/12:00; Stop Gegenseite der Box oder 0,25 Tages-ATR; Ziel 1R/2R/16:00; Trend aus/an)
# F2 Intraday-Momentum: um 15:00/15:30 in Richtung (Kurs - Vortagesschluss 16:00) bzw. (Kurs - Eroeffnung 09:30), bis 16:00, Schutzstop 0,3/0,6 Tages-ATR
# F3 Erste 30 min: um 10:00 in Richtung 09:30->10:00, bis 16:00 oder Ziel, Stop 0,3/0,6 Tages-ATR. Kontrolle: gleiche Einstiege mit Zufallsrichtung.
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen
from r481_ict_grid import ausfuehren
pf = lambda r: r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
KOST = 1.74; rng = np.random.default_rng(516); zeilen = []
def flat16(sec):
    ny = pd.DatetimeIndex(pd.to_datetime(sec, unit="s", utc=True)).tz_convert("America/New_York")
    f = ny.normalize() + pd.Timedelta(hours=16); f = f.where(ny < f, f + pd.Timedelta(days=1))
    return ((f.tz_convert("UTC") - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).to_numpy().astype(np.int64)
for asset in [f"NQH{j}" for j in range(17, 26)]:
    jahr = 2000 + int(asset[-2:]); s0, c1, hi, lo, *_ = raster(asset); k = kerzen(asset, 5)
    t = k.index.to_numpy(np.int64); o, h, l, c = (k[x].to_numpy(np.float64) for x in "ohlc")
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); mi = (ny.hour * 60 + ny.minute).to_numpy(); tag = ny.strftime("%Y-%m-%d").to_numpy()
    rth = (mi >= 570) & (mi < 960); D = pd.DataFrame({"tag": tag[rth], "h": h[rth], "l": l[rth], "c": c[rth], "o": o[rth]}).groupby("tag").agg(H=("h", "max"), L=("l", "min"), C=("c", "last"), O=("o", "first"))
    D["atr"] = (D.H - D.L).rolling(14).mean().shift(1); D["vc"] = D.C.shift(1); D["trend"] = np.sign(D.C - D.C.ewm(span=20, adjust=False).mean()).shift(1)
    sig = {}
    for td, g in pd.DataFrame({"i": np.arange(len(t)), "tag": tag, "mi": mi}).groupby("tag"):
        if td not in D.index or not np.isfinite(D.at[td, "atr"]): continue
        A = D.at[td, "atr"]; ii = g.i.to_numpy(); mm = g.mi.to_numpy(); tr = D.at[td, "trend"]
        for X in (5, 15, 30):
            box = ii[(mm >= 570) & (mm < 570 + X)]
            if len(box) < X // 5: continue
            rH, rL = h[box].max(), l[box].min()
            for ende in (660, 720):
                kand = ii[(mm + 5 >= 570 + X + 5) & (mm >= 570 + X) & (mm + 5 <= ende)]
                for j in kand:
                    d = 1 if c[j] > rH else (-1 if c[j] < rL else 0)
                    if d == 0: continue
                    for stopart in ("box", "atr"):
                        st = (rL if d == 1 else rH) if stopart == "box" else c[j] - d * 0.25 * A
                        if abs(c[j] - st) < 0.03 * A or abs(c[j] - st) > 0.6 * A: continue
                        for trf in (False, True):
                            if trf and tr != d: continue
                            sig.setdefault(("F1 ORB", f"{X}|{ende}|{stopart}|T{int(trf)}"), []).append((t[j] + 300, d, c[j], st))
                    break
        for te in (900, 930):
            jj = ii[mm == te - 5]
            if not len(jj): continue
            j = jj[0]
            for ref in ("vortag", "eroeffnung"):
                r0 = D.at[td, "vc"] if ref == "vortag" else D.at[td, "O"]
                if not np.isfinite(r0) or c[j] == r0: continue
                d = 1 if c[j] > r0 else -1
                for sm in (0.3, 0.6): sig.setdefault(("F2 IntradayMom", f"{te}|{ref}|{sm}"), []).append((t[j] + 300, d, c[j], c[j] - d * sm * A))
        jj = ii[mm == 595]; j0 = ii[mm == 570]
        if len(jj) and len(j0) and c[jj[0]] != o[j0[0]]:
            j = jj[0]; d = 1 if c[j] > o[j0[0]] else -1
            for sm in (0.3, 0.6): sig.setdefault(("F3 Erste30", f"{sm}"), []).append((t[j] + 300, d, c[j], c[j] - d * sm * A))
    for (fam, par), v in sig.items():
        S = np.array(v, dtype=np.float64); sec = S[:, 0].astype(np.int64); fl = flat16(sec); dd = S[:, 1].astype(np.int64)
        for rr in ((99.0,) if fam != "F1 ORB" else (1.0, 2.0, 99.0)):
            R, _ = ausfuehren(s0, c1, hi, lo, sec, dd, np.zeros(len(S), np.int64), S[:, 2], S[:, 3], np.full(len(S), rr), sec, fl, KOST)
            dz = rng.choice([-1, 1], len(S)).astype(np.int64); stz = S[:, 2] - dz * np.abs(S[:, 2] - S[:, 3])
            Rz, _ = ausfuehren(s0, c1, hi, lo, sec, dz, np.zeros(len(S), np.int64), S[:, 2], stz, np.full(len(S), rr), sec, fl, KOST)
            r = R[np.isfinite(R)]; rz = Rz[np.isfinite(Rz)]
            zeilen.append(dict(jahr=jahr, fam=fam, par=f"{par}|{rr:.0f}R", n=len(r), R=r.sum(), pf=pf(r), Rz=rz.sum(), pfz=pf(rz)))
    print(asset, len(sig), "Signalgruppen", flush=True); del c1, hi, lo
Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r516_nq_momentum.csv", index=False)
for fam, g in Z.groupby("fam"):
    P = g.pivot_table(index="par", columns="jahr", values="pf"); S = g.pivot_table(index="par", columns="jahr", values="R"); Sz = g.pivot_table(index="par", columns="jahr", values="Rz")
    plus = (P > 1).sum(axis=1)
    print(f"\n== {fam}: {len(P)} Varianten | PF>1 je Jahr: " + " ".join(f"{j}:{(P[j] > 1).mean():.0%}" for j in P.columns))
    print(f"   Jahre plus je Variante: Median {plus.median():.0f}/9, >=7/9: {(plus >= 7).mean():.0%} | Gewinn 9 Jahre: {(S.sum(axis=1) > 0).mean():.0%} (Zufallsrichtung: {(Sz.sum(axis=1) > 0).mean():.0%}) | "
          f"Median Summe {S.sum(axis=1).median():+.1f} R (Zufall {Sz.sum(axis=1).median():+.1f} R)")
    best = S.sum(axis=1).sort_values(ascending=False).head(5)
    for p_, v in best.items(): print(f"   {p_:28s} {v:+6.1f} R | Jahre plus {plus[p_]}/9 | " + " ".join(f"{P.at[p_, j]:.2f}" for j in P.columns))
