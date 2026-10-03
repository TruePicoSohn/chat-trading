# Rahmen fuer die Nacht-Zyklen ab Runde 304: Sitzungs-Matrizen (Sitzung x Minute), gemeinsame Ausstiege, Kontrollen, Kreuz-Tests.
# MNQ: Sitzung = 18:00-16:00 NY (Index 0 = 18:00, 930 = 09:30, 1320 = 16:00 flat). BTC: Sitzung = UTC-Tag, "Eroeffnung" r0 = 13:30 UTC (US-Start), Ende 24:00.
# Signale duerfen nur fertige Minuten bis einschliesslich Einstiegsminute nutzen; Tagesmerkmale nur aus VORHERIGEN Sitzungen.
# Einstieg = Schluss der Signalminute. PnL in Punkten (MNQ, Kosten 1,74) bzw. Basispunkten (BTC, log, Kosten 8).
import sys, time; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, markt

CFG = {"MNQ": dict(M=1320, r0=930, end=1320, asia=(0, 480), london=(540, 870), on=(0, 930), kost=1.74, usd=2.0),
       "BTC": dict(M=1440, r0=810, end=1440, asia=(0, 420), london=(420, 750), on=(0, 810), kost=8.0, usd=None)}

def matrizen(mk):
    # BTC: Binance BTCUSDT 24/7 inkl. Taker-Kauf/-Verkauf (m1_BTC ist auf CME-Zeiten beschnitten -> hier die vollen Daten aus den Monats-Zips)
    d = markt.lade(mk).reset_index(drop=True) if mk == "MNQ" else pd.read_parquet("daten/btc_binance_1m_247.parquet")
    if mk == "MNQ":
        sid = d.tag.to_numpy(); idx = ((d.nymin.to_numpy() - 1080) % 1440)
    else:
        sid = d.t.to_numpy() // 86400; idx = (d.t.to_numpy() % 86400) // 60
    M = CFG[mk]["M"]; ok = idx < M; d = d[ok]; sid = sid[ok]; idx = idx[ok]
    tage, s = np.unique(sid, return_inverse=True); S = len(tage)
    def mat(col, fill):
        A = np.full((S, M), np.nan); A[s, idx] = d[col].to_numpy(float); return A
    C = mat("c", None); O = mat("o", None); H = mat("h", None); L = mat("l", None); V = np.nan_to_num(mat("v", None))
    B = np.nan_to_num(mat("buy", None)) if "buy" in d else np.zeros_like(V); SE = np.nan_to_num(mat("sell", None)) if "sell" in d else np.zeros_like(V)
    # Luecken fuellen: Schluss vorwaerts, O/H/L = Schluss
    Cf = pd.DataFrame(C.T).ffill().bfill().to_numpy().T
    leer = np.isnan(C); O[leer] = Cf[leer]; H[leer] = Cf[leer]; L[leer] = Cf[leer]; C = Cf
    anz = (~leer).sum(1)
    datum = pd.to_datetime(tage, unit="D") if mk == "MNQ" else pd.to_datetime(tage * 86400, unit="s")
    behalten = anz > (300 if mk == "MNQ" else 1200)
    X = dict(mk=mk, O=O[behalten], H=H[behalten], L=L[behalten], C=C[behalten], V=V[behalten], B=B[behalten], SE=SE[behalten], datum=datum[behalten], **CFG[mk])
    if mk == "BTC":
        X["P"] = np.log(X["C"]) * 1e4; X["PH"] = np.log(X["H"]) * 1e4; X["PL"] = np.log(X["L"]) * 1e4
    else:
        X["P"], X["PH"], X["PL"] = X["C"], X["H"], X["L"]
    tagesdaten(X); return X

def tagesdaten(X):
    r0, e = X["r0"], X["end"]; O, H, L, C = X["O"], X["H"], X["L"], X["C"]
    a = 0 if X["mk"] == "BTC" else r0                       # Tageskerze: BTC ganzer UTC-Tag, MNQ 09:30-16:00
    D = pd.DataFrame(dict(o=O[:, a], h=H[:, a:e].max(1), l=L[:, a:e].min(1), c=C[:, e - 1], v=X["V"][:, a:e].sum(1)), index=X["datum"])
    D["ro"] = O[:, r0]                                      # Kurs bei "Eroeffnung" r0
    tr = np.maximum(D.h - D.l, np.maximum(abs(D.h - D.c.shift(1)), abs(D.l - D.c.shift(1))))
    D["atr"] = tr.rolling(14).mean().shift(1)               # nur Vortage
    X["D"] = D; X["jahr"] = X["datum"].year.to_numpy()
    X["per"] = np.where(X["jahr"] <= 2023, 0, np.where(X["jahr"] <= 2025, 1, 2))
    X["atrU"] = (D.atr / D.c.shift(1) * 1e4).to_numpy() if X["mk"] == "BTC" else D.atr.to_numpy()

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
    return out

def bericht(R, titel, gruppe=("Ebene",)):
    R = R.copy(); R["besteht"] = (R.PF_L > 1) & (R.PF_P > 1) & (R.PF_T > 1)
    print(f"\n################ {titel}")
    print(R.groupby(list(gruppe) + ["Kontrolle"]).agg(Varianten=("besteht", "size"), bestanden=("besteht", "mean"), PF_L=("PF_L", "median"), PF_P=("PF_P", "median"), PF_T=("PF_T", "median")).round(3).to_string())
    for keys, g in R.groupby(list(gruppe) + ["Kontrolle"]):
        y = g.assign(s=np.minimum(g.PF_L, g.PF_P)).sort_values("s", ascending=False).head(30)
        print(f"  Auswahl-Test {keys}: Top-30 nach min(Lernen,Pruefen) -> PF 2026 Median {y.PF_T.median():.2f} ({(y.PF_T > 1).mean():.0%} > 1)")
    return R
