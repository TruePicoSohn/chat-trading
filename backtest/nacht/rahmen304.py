# Rahmen fuer die Nacht-Zyklen ab Runde 304: Sitzungs-Matrizen (Sitzung x Minute), gemeinsame Ausstiege, Kontrollen, Kreuz-Tests.
# MNQ: Sitzung = 18:00-16:00 NY (Index 0 = 18:00, 930 = 09:30, 1320 = 16:00 flat). BTC: Sitzung = UTC-Tag, "Eroeffnung" r0 = 13:30 UTC (US-Start), Ende 24:00.
# Signale duerfen nur fertige Minuten bis einschliesslich Einstiegsminute nutzen; Tagesmerkmale nur aus VORHERIGEN Sitzungen.
# Einstieg = Schluss der Signalminute. PnL in Punkten (MNQ, Kosten 1,74) bzw. Basispunkten (BTC, log, Kosten 8).
import sys, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt

CFG = {"MNQ": dict(M=1320, r0=930, end=1320, asia=(0, 480), london=(540, 870), on=(0, 930), kost=1.74, usd=2.0),
       "BTC": dict(M=1440, r0=810, end=1440, asia=(0, 420), london=(420, 750), on=(0, 810), kost=8.0, usd=None)}

def matrizen(mk, raster=None):
    # BTC: Binance BTCUSDT 24/7 inkl. Taker-Kauf/-Verkauf (m1_BTC ist auf CME-Zeiten beschnitten -> hier die vollen Daten aus den Monats-Zips)
    krypto = mk in ("BTC", "ETH", "SOL"); raster = raster or ("utc" if krypto else "ny"); cfg = dict(CFG["BTC" if raster == "utc" else "MNQ"])
    KOSTEN = {"MNQ": (1.74, 2.0), "ES": (1.0, 5.0), "MGC": (0.45, 10.0), "MCL": (0.045, 100.0)}   # Punkte je Runde (2,48 $ + 1 Tick je Seite), $ je Punkt
    cfg["kost"] = 8.0 if krypto else KOSTEN.get(mk, (1.74, 2.0))[0]
    if not krypto: cfg["usd"] = KOSTEN.get(mk, (1.74, 2.0))[1]
    d = pd.read_parquet(f"daten/{mk.lower()}_binance_1m_247.parquet") if krypto else markt.lade(mk).reset_index(drop=True)
    if raster == "ny":
        ny = pd.to_datetime(d.t.to_numpy(), unit="s", utc=True).tz_convert("America/New_York"); nym = (ny.hour * 60 + ny.minute).to_numpy()
        sd = (ny + pd.Timedelta(hours=6)).tz_localize(None).normalize()            # Sitzungsdatum: 18:00 NY -> naechster Tag
        sid = np.asarray((sd - pd.Timestamp("1970-01-01")) // pd.Timedelta("1D"), np.int64)
        idx = (nym - 1080) % 1440
    else:
        sid = d.t.to_numpy() // 86400; idx = (d.t.to_numpy() % 86400) // 60
    M = cfg["M"]; ok = idx < M; d = d[ok]; sid = sid[ok]; idx = idx[ok]
    tage, s = np.unique(sid, return_inverse=True); S = len(tage)
    def mat(col, fill):
        A = np.full((S, M), np.nan); A[s, idx] = d[col].to_numpy(float); return A
    C = mat("c", None); O = mat("o", None); H = mat("h", None); L = mat("l", None); V = np.nan_to_num(mat("v", None))
    B = np.nan_to_num(mat("buy", None)) if "buy" in d else np.zeros_like(V); SE = np.nan_to_num(mat("sell", None)) if "sell" in d else np.zeros_like(V)
    # Luecken fuellen: Schluss vorwaerts, O/H/L = Schluss
    Cf = pd.DataFrame(C.T).ffill().bfill().to_numpy().T
    leer = np.isnan(C); O[leer] = Cf[leer]; H[leer] = Cf[leer]; L[leer] = Cf[leer]; C = Cf
    anz = (~leer).sum(1)
    datum = pd.to_datetime(tage, unit="D") if raster == "ny" else pd.to_datetime(tage * 86400, unit="s")
    behalten = anz > (1200 if (krypto and raster == "utc") else 300)
    X = dict(mk=mk, raster=raster, O=O[behalten], H=H[behalten], L=L[behalten], C=C[behalten], V=V[behalten], B=B[behalten], SE=SE[behalten], datum=datum[behalten], **cfg)
    if krypto:
        X["P"] = np.log(X["C"]) * 1e4; X["PH"] = np.log(X["H"]) * 1e4; X["PL"] = np.log(X["L"]) * 1e4
    else:
        X["P"], X["PH"], X["PL"] = X["C"], X["H"], X["L"]
    tagesdaten(X); return X

def tagesdaten(X):
    r0, e = X["r0"], X["end"]; O, H, L, C = X["O"], X["H"], X["L"], X["C"]
    a = 0 if X["raster"] == "utc" else r0                       # Tageskerze: BTC ganzer UTC-Tag, MNQ 09:30-16:00
    D = pd.DataFrame(dict(o=O[:, a], h=H[:, a:e].max(1), l=L[:, a:e].min(1), c=C[:, e - 1], v=X["V"][:, a:e].sum(1)), index=X["datum"])
    D["ro"] = O[:, r0]                                      # Kurs bei "Eroeffnung" r0
    tr = np.maximum(D.h - D.l, np.maximum(abs(D.h - D.c.shift(1)), abs(D.l - D.c.shift(1))))
    D["atr"] = tr.rolling(14).mean().shift(1)               # nur Vortage
    X["D"] = D; X["jahr"] = X["datum"].year.to_numpy()
    X["per"] = np.where(X["jahr"] <= 2023, 0, np.where(X["jahr"] <= 2025, 1, 2))
    X["atrU"] = (D.atr / D.c.shift(1) * 1e4).to_numpy() if X["mk"] in ("BTC", "ETH", "SOL") else D.atr.to_numpy()

def erste(mask, lo, hi):
    """erster Minutenindex in [lo, hi) mit mask True, sonst -1 (je Sitzung). lo/hi Skalare oder Arrays."""
    S, M = mask.shape; lo = np.broadcast_to(lo, S); hi = np.broadcast_to(hi, S)
    j = np.arange(M)[None, :]; m = mask & (j >= lo[:, None]) & (j < hi[:, None])
    has = m.any(1); return np.where(has, m.argmax(1), -1)

@numba.njit
def sim(PH, PL, P, ent, dr, ende, hold, stop, ziel, kost):
    S = len(ent); r = np.full(S, np.nan)
    for s in range(S):
        e = ent[s]
        if e < 0 or dr[s] == 0 or e >= ende - 1: continue
        p0 = P[s, e]; last = ende - 1
        if hold > 0 and e + hold < last: last = e + hold
        out = P[s, last] - p0 if dr[s] > 0 else p0 - P[s, last]
        sd = stop[s]; zd = ziel[s]
        for j in range(e + 1, last + 1):
            if dr[s] > 0:
                if sd > 0 and PL[s, j] <= p0 - sd: out = -sd; break
                if zd > 0 and PH[s, j] >= p0 + zd: out = zd; break
            else:
                if sd > 0 and PH[s, j] >= p0 + sd: out = -sd; break
                if zd > 0 and PL[s, j] <= p0 - zd: out = zd; break
        r[s] = out - kost
    return r

@numba.njit
def sim_flach(PH, PL, P, ent, dr, hold, stop, kost):
    # Krypto: ueber Sitzungsgrenzen halten (Matrix flach, Zeilen = aufeinanderfolgende UTC-Tage)
    S = len(ent); r = np.full(S, np.nan); n = len(P)
    for s in range(S):
        if ent[s] < 0 or dr[s] == 0: continue
        e = ent[s]; last = e + hold
        if last >= n: continue
        p0 = P[e]; out = (P[last] - p0) * dr[s]
        if stop[s] > 0:
            for k in range(e + 1, last + 1):
                if dr[s] > 0 and PL[k] <= p0 - stop[s]: out = -stop[s]; break
                if dr[s] < 0 and PH[k] >= p0 + stop[s]: out = -stop[s]; break
        r[s] = out - kost
    return r

AUSSTIEGE_LANG = {"1 Tag halten": (1440, 0), "3 Tage halten": (4320, 0), "3 Tage, Stop 1 ATR": (4320, 1.0)}
AUSSTIEGE = {"Sitzungsende": (0, 0, 0), "60 Min": (60, 0, 0), "Stop 0,3 ATR / Ziel 0,6": (0, 0.3, 0.6), "Stop 0,5 ATR": (0, 0.5, 0)}
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

def bewerte(X, ent, dr, rng, kontrollen=True):
    """alle Ausstiege, mit/gegen/Muenze -> Liste von dicts"""
    out = []; ent = np.asarray(ent, np.int64); dr = np.asarray(dr, np.int64)
    n = ((ent >= 0) & (dr != 0)).sum()
    if n < 40: return out
    a = np.nan_to_num(X["atrU"])
    for xn, (h, sk, zk) in AUSSTIEGE.items():
        for ko in (("mit", "Muenze") if kontrollen else ("mit",)):
            d2 = dr if ko == "mit" else np.where(dr != 0, rng.choice(np.array([-1, 1]), len(dr)), 0)
            r = sim(X["PH"], X["PL"], X["P"], ent, d2, X["end"], h, sk * a, zk * a, X["kost"])
            ok = ~np.isnan(r) & ((sk == 0) | (a > 0))
            z = dict(Ausstieg=xn, Kontrolle=ko, N=int(ok.sum()))
            for k, lab in enumerate("LPT"):
                v = r[ok & (X["per"] == k)]; z["PF_" + lab] = round(pf(v), 3) if len(v) >= 8 else np.nan; z["n_" + lab] = len(v)
            z["Summe"] = round(np.nansum(r[ok]) * (X["usd"] or 1), 0)
            out.append(z)
    if X["raster"] == "utc":
        S, M = X["P"].shape; ef = np.where(ent >= 0, np.arange(S) * M + ent, -1)
        if "Pf" not in X: X["Pf"], X["PHf"], X["PLf"] = X["P"].ravel(), X["PH"].ravel(), X["PL"].ravel()
        for xn, (h, sk) in AUSSTIEGE_LANG.items():
            for ko in (("mit", "Muenze") if kontrollen else ("mit",)):
                d2 = dr if ko == "mit" else np.where(dr != 0, rng.choice(np.array([-1, 1]), len(dr)), 0)
                r = sim_flach(X["PHf"], X["PLf"], X["Pf"], ef, d2, h, sk * a, X["kost"]); ok = ~np.isnan(r) & ((sk == 0) | (a > 0))
                z = dict(Ausstieg=xn, Kontrolle=ko, N=int(ok.sum()))
                for k, lab in enumerate("LPT"):
                    v = r[ok & (X["per"] == k)]; z["PF_" + lab] = round(pf(v), 3) if len(v) >= 8 else np.nan; z["n_" + lab] = len(v)
                z["Summe"] = round(np.nansum(r[ok]), 0); out.append(z)
    return out

def bericht(R, titel, gruppe=("Ebene",)):
    R = R.copy(); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
    print(f"\n################ {titel}")
    print(R.groupby(list(gruppe) + ["Kontrolle"]).agg(Varianten=("besteht", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(3).to_string())
    for keys, g in R.groupby(list(gruppe) + ["Kontrolle"]):
        y = g.assign(s=np.minimum(g.PF_L, g.PF_P)).sort_values("s", ascending=False).head(30)
        print(f"  Auswahl-Test {keys}: Top-30 nach min(Lernen,Pruefen) -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
    return R

def ausrichten(Xz, Xq):
    """Quell-Markt Xq auf die Sitzungen von Xz legen (gleiches Datum); fehlende Sitzungen = NaN"""
    pos = pd.Index(Xq["datum"]).get_indexer(Xz["datum"]); ok = pos >= 0; A = {}
    for k in ("O", "H", "L", "C", "V", "B", "SE"):
        Z = np.full(Xz["C"].shape, np.nan); Z[ok] = Xq[k][pos[ok]]; A[k] = Z
    return A, ok

def filter_tag(X):
    import talib
    D = X["D"]; c = D.c
    ri = lambda s: np.sign(s).shift(1).to_numpy()
    F = {"SMA20-Trend": ri(c - c.rolling(20).mean()), "SMA50-Trend": ri(c - c.rolling(50).mean()), "SMA200-Trend": ri(c - c.rolling(200).mean()),
         "Vortag": ri(c - D.o), "5-Tage-Rendite": ri(c - c.shift(5)), "20-Tage-Rendite": ri(c - c.shift(20)),
         "Ichimoku (Kurs vs. 26T-Mitte)": ri(c - (D.h.rolling(26).max() + D.l.rolling(26).min()) / 2), "RSI14 > 50": ri(pd.Series(talib.RSI(c.to_numpy(), 14), index=D.index) - 50)}
    vk = ((D.h - D.l).rolling(5).mean() / (D.h - D.l).rolling(20).mean()).shift(1).to_numpy(); am = (D.atr / D.atr.rolling(250, min_periods=60).median()).to_numpy()
    R = {"Vola hoch (ATR5>ATR20)": vk > 1, "Vola niedrig (ATR5<ATR20)": vk < 1, "ATR ueber 1-Jahres-Median": am > 1, "ATR unter 1-Jahres-Median": am < 1}
    return F, R

def lauf(runde, maerkte, setupfn, paare=True, seed=0):
    import itertools
    t0 = time.time(); rows = []; rng = np.random.default_rng(seed)
    for mk in maerkte:
        X = matrizen(mk); T = setupfn(X); F, R = filter_tag(X); print(mk, len(T), "Setups", f"{time.time() - t0:.0f}s", flush=True)
        T = {k: (np.asarray(e_, np.int64), np.where(np.asarray(e_) >= 0, np.nan_to_num(np.asarray(d_, float)), 0).astype(np.int64)) for k, (e_, d_) in T.items()}
        T = {k: (np.where((e_ >= X["end"] - 1), -1, e_), d_) for k, (e_, d_) in T.items()}
        for nm, (en, dr) in T.items():
            for z in bewerte(X, en, dr, rng): rows.append(dict(Markt=mk, Ebene="1 allein", Setup=nm, Filter="-", **z))
            for fn, f in F.items():
                for modus, m in (("zustimmend", f == dr), ("gegen", f == -dr)):
                    for z in bewerte(X, np.where(m, en, -1), np.where(m, dr, 0), rng): rows.append(dict(Markt=mk, Ebene=f"2 Tagesfilter {modus}", Setup=nm, Filter=fn, **z))
            for fn, m in R.items():
                for z in bewerte(X, np.where(m, en, -1), np.where(m, dr, 0), rng): rows.append(dict(Markt=mk, Ebene="2 Regime", Setup=nm, Filter=fn, **z))
        if paare:
            for a_, b_ in itertools.combinations(list(T), 2):
                ea, da = T[a_]; eb, db = T[b_]; m = (ea >= 0) & (eb >= 0) & (da == db) & (da != 0)
                if m.sum() < 40: continue
                for z in bewerte(X, np.where(m, np.maximum(ea, eb), -1), np.where(m, da, 0), rng): rows.append(dict(Markt=mk, Ebene="3 Paar", Setup=a_ + " + " + b_, Filter="-", **z))
        print(mk, "fertig", f"{time.time() - t0:.0f}s", flush=True)
    Xr = pd.DataFrame(rows); Xr.to_csv(f"nacht/{runde}_ergebnisse.csv.gz", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); pd.set_option("display.max_colwidth", 80)
    for mk in maerkte:
        Y = bericht(Xr[Xr.Markt == mk], f"{mk}: alle Ebenen")
        m = Y[(Y.Kontrolle == "mit") & Y.besteht & (Y.n_T >= 15)].assign(s=lambda q: np.minimum(q.PF_L, q.PF_P)).sort_values("s", ascending=False)
        print(f"\n  {mk} beste bestandene (min. 15 Trades 2026), sortiert nach min(Lernen, Pruefen):")
        print(m.head(25)[["Ebene", "Setup", "Filter", "Ausstieg", "N", "PF_L", "PF_P", "PF_T", "n_T", "Summe"]].to_string(index=False))
        a1 = Y[(Y.Ebene == "1 allein") & (Y.Kontrolle == "mit")]; a0 = Y[(Y.Ebene == "1 allein") & (Y.Kontrolle == "Muenze")]
        print(f"\n  {mk} Einzel-Setups bestanden (irgendein Ausstieg): {a1.groupby('Setup').besteht.any().sum()} von {a1.Setup.nunique()} | Muenze: {a0.groupby('Setup').besteht.any().sum()}")
    return Xr
