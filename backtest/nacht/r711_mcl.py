# r711: MCL/Oel - EIA-Bericht, Intraday-Momentum zur Settlement-Zeit, Drift nach dem Settlement (Vorab nacht/r711_vorab.json).
# Entwicklung WTI 2017-2021, Test 1 WTI 2022-01..2023-11, Test 2 Brent 2024-01..2026-11. Ergebnis in R = netto / ATR20.
import glob, itertools, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
KOST = 0.035; NM = 1380
def ix(hhmm): h, m = divmod(hhmm, 100); return ((h * 60 + m) - 1080) % 1440


def lade(markt):
    muster = {"WTI": "daten/hd_wtiusd*_1m.parquet", "BRENT": "daten/hd_bcousd*_1m.parquet"}[markt]
    K = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(muster))]).sort_values("t").drop_duplicates("t")
    ny = pd.to_datetime(K.t.values, unit="s", utc=True).tz_convert("America/New_York")
    mi = ((ny.hour * 60 + ny.minute).to_numpy() - 1080) % 1440
    tag = (ny.tz_localize(None) + pd.Timedelta(hours=6)).normalize()
    ok = (mi < NM) & (tag.weekday < 5)
    tage, inv = np.unique(tag[ok], return_inverse=True); mi = mi[ok]
    A = {c: np.full((len(tage), NM), np.nan) for c in "ohlc"}
    for c in "ohlc": A[c][inv, mi] = K[c].values[ok]
    n_bars = (~np.isnan(A["c"])).sum(axis=1); gut = n_bars > 600                     # Sitzungen mit genug Minuten
    tage = pd.DatetimeIndex(tage[gut]); O, H, L, C = (A[c][gut] for c in "ohlc")
    Cf = pd.DataFrame(C).ffill(axis=1).to_numpy()
    P0 = pd.DataFrame(O).bfill(axis=1).to_numpy()[:, 0]                              # erste Eroeffnung der Sitzung
    hi, lo = np.nanmax(H, axis=1), np.nanmin(L, axis=1); last = Cf[:, -1]
    pc = np.r_[np.nan, last[:-1]]; tr = np.fmax(hi, pc) - np.fmin(lo, pc); tr[0] = hi[0] - lo[0]
    atr = pd.Series(tr).ewm(alpha=1 / 20, adjust=False).mean().shift(1).to_numpy()
    folge = np.r_[(tage[1:] - tage[:-1]).days <= 3, False]                          # naechste Sitzung ist der naechste Handelstag
    return dict(tage=tage, O=O, H=H, L=L, Cf=Cf, P0=P0, atr=atr, folge=folge, wt=tage.weekday.to_numpy(), jahr=tage.year.to_numpy())


def P(M, x):
    return M["P0"] if x == 0 else M["Cf"][:, x - 1]


def handel(M, e, x, stop_k):
    """netL, netS je Tag (Preis-Einheiten, nach Kosten) fuer Einstieg Uhr-Index e, Ausstieg x (x > NM = naechster Tag)."""
    O, H, L, Cf = M["O"], M["H"], M["L"], M["Cf"]
    if x > NM:                                                                          # ueber Nacht: naechste Sitzung anhaengen
        nx = lambda A: np.vstack([A[1:], np.full((1, NM), np.nan)])
        O, H, L, Cf = (np.hstack([A, nx(A)]) for A in (O, H, L, Cf))
    ein = Cf[:, e - 1]; aus = Cf[:, x - 1]; out = {}
    for d in (1, -1):
        ex = aus.copy()
        if stop_k > 0:
            st = ein - d * stop_k * M["atr"]
            seg = L[:, e:x] if d > 0 else H[:, e:x]
            hit = (seg <= st[:, None]) if d > 0 else (seg >= st[:, None]); hit &= ~np.isnan(seg)
            j = np.argmax(hit, axis=1); hat = hit.any(axis=1)
            op = O[np.arange(len(ein)), e + j]
            gap = np.where(d > 0, np.fmin(st, np.where(np.isnan(op), st, op)), np.fmax(st, np.where(np.isnan(op), st, op)))
            ex = np.where(hat, gap, ex)
        out[d] = d * (ex - ein) - KOST
    ok = ~np.isnan(ein) & ~np.isnan(aus) & ~np.isnan(M["atr"])
    if x > NM: ok &= M["folge"]
    return out[1], out[-1], ok


def varianten(M):
    """Liste: (familie, name, e, x, stop, signal, schwelle, richtung, tagmaske)"""
    V = []; atr = M["atr"]; wt = M["wt"]
    mi = wt == 2; dido = (wt == 1) | (wt == 3)
    for N, xa, st, k, ri in itertools.product((1, 5, 15, 30), (1130, 1230, 1430), (0, 0.25, 0.5), (0, 0.1), (1, -1)):
        e = ix(1030) + N; sig = P(M, e) - P(M, ix(1030))
        for fam, mask in (("A EIA Mittwoch", mi), ("A-Kontrolle Di+Do", dido)):
            V.append((fam, f"10:30+{N} -> {xa}, Stop {st}, k {k}, {'mit' if ri > 0 else 'gegen'}", e, ix(xa), st, sig, k * atr, ri, mask))
    prev1430 = np.r_[np.nan, P(M, ix(1430))[:-1]]
    sigs = {"18:00->09:30": (P(M, ix(930)) - M["P0"], ix(930), 15.5), "09:00->09:30": (P(M, ix(930)) - P(M, ix(900)), ix(930), 0.5),
            "Vortag 14:30->09:30": (P(M, ix(930)) - prev1430, ix(930), 19.0), "09:00->10:00": (P(M, ix(1000)) - P(M, ix(900)), ix(1000), 1.0)}
    alle = np.ones(len(wt), bool)
    for (sn, (sig, send, lang)), tw, st, k, ri in itertools.product(sigs.items(), ("14:00->14:30", "13:30->14:30", "Signalende->14:30"), (0, 0.5), (0, 0.5), (1, -1)):
        e = {"14:00->14:30": ix(1400), "13:30->14:30": ix(1330), "Signalende->14:30": send}[tw]
        V.append(("B Intraday-Momentum", f"{sn} => {tw}, Stop {st}, k {k}, {'mit' if ri > 0 else 'gegen'}", e, ix(1430), st, sig, k * atr * np.sqrt(lang / 23), ri, alle))
    for (sn, s0), xa, st, k, ri in itertools.product((("14:00->14:30", ix(1400)), ("13:30->14:30", ix(1330))), ("15:30", "16:55", "naechster Tag 09:30"), (0, 0.5), (0, 0.1), (1, -1)):
        x = {"15:30": ix(1530), "16:55": ix(1655), "naechster Tag 09:30": NM + ix(930)}[xa]
        V.append(("C Nach Settlement", f"{sn} => 14:30->{xa}, Stop {st}, k {k}, {'mit' if ri > 0 else 'gegen'}", ix(1430), x, st, P(M, ix(1430)) - P(M, s0), k * atr, ri, alle))
    return V


def auswerten(M, V, zeitraum, zufall=None):
    cache = {}; rows = []; Z = {}
    sel_z = (M["tage"] >= zeitraum[0]) & (M["tage"] <= zeitraum[1])
    for fam, nm, e, x, st, sig, thr, ri, mask in V:
        if (e, x, st) not in cache: cache[(e, x, st)] = handel(M, e, x, st)
        nL, nS, ok = cache[(e, x, st)]
        sel = ok & mask & sel_z & np.isfinite(sig) & (np.abs(sig) > np.nan_to_num(thr, nan=np.inf)) & (sig != 0)
        d = np.sign(sig[sel]) * ri; R = np.where(d > 0, nL[sel], nS[sel]) / M["atr"][sel]; j = M["jahr"][sel]
        pos, neg = R[R > 0].sum(), -R[R < 0].sum(); js = pd.Series(R).groupby(j).sum()
        rows.append(dict(Familie=fam, Variante=nm, n=len(R), PF_R=round(pos / neg, 3) if neg > 0 else np.nan, R_Summe=round(R.sum(), 1), R_je_Trade=round(R.mean(), 3) if len(R) else np.nan,
                         Bloecke_plus=int((js > 0).sum()), Bloecke=len(js), Treffer=round(100 * (R > 0).mean(), 1) if len(R) else np.nan))
        if zufall is not None:
            Z[(fam, nm)] = (np.where(sel)[0], nL[sel] / M["atr"][sel], nS[sel] / M["atr"][sel], j)
    return pd.DataFrame(rows), Z


def robust(df): return (df.n >= 60) & (df.PF_R >= 1.2) & (df.Bloecke_plus >= 4)


if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80); pd.set_option("display.max_rows", 200)
    W = lade("WTI"); B = lade("BRENT")
    print(f"WTI {W['tage'][0].date()}..{W['tage'][-1].date()} ({len(W['tage'])} Sitzungen), Brent {B['tage'][0].date()}..{B['tage'][-1].date()} ({len(B['tage'])})", flush=True)
    VW = varianten(W); VB = varianten(B)
    dev, Z = auswerten(W, VW, ("2017-01-01", "2021-12-31"), zufall=True)
    t1, _ = auswerten(W, VW, ("2022-01-01", "2023-12-31")); t2, _ = auswerten(B, VB, ("2024-01-01", "2026-12-31"))
    info, _ = auswerten(B, VB, ("2017-01-01", "2021-12-31"))
    T = dev.merge(t1, on=["Familie", "Variante"], suffixes=("", "_T1")).merge(t2, on=["Familie", "Variante"], suffixes=("", "_T2")).merge(info, on=["Familie", "Variante"], suffixes=("", "_BrentDev"))
    T["robust_dev"] = robust(dev).values; T.to_csv("nacht/r711_varianten.csv", index=False)
    # Familientest: 100 Zufalls-Landschaften, gleiche Zufallsrichtung je Tag fuer alle Varianten
    rng = np.random.default_rng(711); nT = len(W["tage"])
    print("\n=== FAMILIENTEST (Entwicklung WTI 2017-2021): robuste Varianten echt vs. Zufall ===")
    for fam in dev.Familie.unique():
        keys = [k for k in Z if k[0] == fam]; echt = int(robust(dev[dev.Familie == fam]).sum()); zz = []
        for _ in range(100):
            sg = rng.choice([-1, 1], nT); c = 0
            for k in keys:
                idx, rl, rs, j = Z[k]
                if len(idx) < 60: continue
                R = np.where(sg[idx] > 0, rl, rs); pos, neg = R[R > 0].sum(), -R[R < 0].sum(); js = pd.Series(R).groupby(j).sum()
                if neg > 0 and pos / neg >= 1.2 and (js > 0).sum() >= 4: c += 1
            zz.append(c)
        zz = np.array(zz); traegt = echt > zz.max()
        print(f"  {fam:22s}: echt {echt:3d} von {len(keys)} | Zufall Median {np.median(zz):.0f}, 95 % {np.quantile(zz, .95):.0f}, Max {zz.max()} -> {'TRAEGT' if traegt else 'traegt nicht'}", flush=True)
        T.loc[T.Familie == fam, "familie_traegt"] = traegt
    sp = ["Variante", "n", "PF_R", "R_je_Trade", "Bloecke_plus", "n_T1", "PF_R_T1", "R_Summe_T1", "n_T2", "PF_R_T2", "R_Summe_T2", "PF_R_BrentDev"]
    for fam in T.Familie.unique():
        X = T[(T.Familie == fam) & T.robust_dev].sort_values("PF_R", ascending=False)
        print(f"\n=== {fam}: {len(X)} robuste Varianten (Entwicklung) - Top 12 nach PF_R Entwicklung, dazu die Tests ===")
        if len(X): print(X[sp].head(12).to_string(index=False))
        if len(X):
            print(f"  Median der robusten Varianten: Entwicklung PF_R {X.PF_R.median():.2f} | Test 1 PF_R {X.PF_R_T1.median():.2f} (R>0: {(X.R_Summe_T1 > 0).mean() * 100:.0f} %) | "
                  f"Test 2 PF_R {X.PF_R_T2.median():.2f} (R>0: {(X.R_Summe_T2 > 0).mean() * 100:.0f} %)")
            if T.loc[T.Familie == fam, "familie_traegt"].iloc[0] and not fam.startswith("A-Kontrolle"):
                s = X.iloc[0]; ok = s.PF_R_T1 > 1.15 and s.R_Summe_T1 > 0 and s.PF_R_T2 > 1.15 and s.R_Summe_T2 > 0
                print(f"  AUSWAHL (vorab): {s.Variante} -> Test 1 PF_R {s.PF_R_T1}, Test 2 PF_R {s.PF_R_T2} -> {'KANDIDAT' if ok else 'faellt durch'}")
