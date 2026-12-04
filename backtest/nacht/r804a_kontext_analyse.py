# r804a (ERKUNDUNG, NUR Lernzeitraum NQ 2010-2018, normiert): Wie haengen Kern-Bot-Trades (A/B, long/short) und ein einfacher Tages-Long
# (09:30 -> 15:55) vom Tageskontext ab (Vortages-IBS, RSI2, Vortagesbewegung, Luecke, Volatilitaets-Regime, Trend, Zahl der r788-Rueckkauf-Signale)?
# Der Pruefzeitraum 2019-2026 wird hier NICHT geladen. Hypothesen daraus -> r804_vorab.json -> einmal pruefen (r804b).
import numpy as np, pandas as pd
exec(open("nacht/r803_ict_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0].replace("@numba.njit(cache=True)", "@numba.njit"))

def rsi(c, n):
    d = np.diff(c, prepend=c[0]); up = np.clip(d, 0, None); dn = np.clip(-d, 0, None)
    au = pd.Series(up).ewm(alpha=1 / n, adjust=False).mean().to_numpy(); ad = pd.Series(dn).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    return 100 - 100 / (1 + au / np.maximum(ad, 1e-12))

def tageskontext(D):
    """RTH-Tageskerzen und Indikatoren; Rueckgabe DataFrame je Handelstag t mit dem Stand zum Schluss des VORTAGES (kein Vorgriff)."""
    O, H, L, C, MI, TAG = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG"))
    m = (MI >= 570) & (MI < 960)
    k = pd.DataFrame({"t": TAG[m], "o": O[m], "h": H[m], "l": L[m], "c": C[m]}).groupby("t").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"))
    c = k.c.to_numpy(); h = k.h.to_numpy(); l = k.l.to_numpy()
    X = pd.DataFrame(index=k.index)
    X["ibs"] = np.where(h > l, (c - l) / np.maximum(h - l, 1e-9), 0.5)
    X["rsi2"] = rsi(c, 2); X["rsi21"] = rsi(c, 21)
    sma200 = pd.Series(c).rolling(200).mean().to_numpy(); sma20 = pd.Series(c).rolling(20).mean().to_numpy(); sd20 = pd.Series(c).rolling(20).std().to_numpy()
    atr = pd.Series(h - l).rolling(14).mean().to_numpy()
    X["ret_atr"] = np.r_[np.nan, np.diff(c)] / atr
    X["ueber200"] = (c > sma200).astype(float); X.loc[np.isnan(sma200), "ueber200"] = np.nan
    X["volrang"] = pd.Series(atr / c).rolling(250, min_periods=120).rank(pct=True).to_numpy()
    lo5 = pd.Series(c).rolling(5).min().to_numpy(); hi5 = pd.Series(c).rolling(5).max().to_numpy()
    hh2 = pd.Series(h).rolling(2).max().to_numpy(); ll2 = pd.Series(l).rolling(2).min().to_numpy()
    wr = np.where(hh2 > ll2, -100 * (hh2 - c) / np.maximum(hh2 - ll2, 1e-9), -50)
    z = (c - sma20) / sd20; r2 = X.rsi2.to_numpy(); r2v = np.r_[np.nan, r2[:-1]]; ib = X.ibs.to_numpy(); lv = np.r_[np.nan, l[:-1]]; hv = np.r_[np.nan, h[:-1]]
    over = np.c_[ib < 0.2, (ib < 0.25) & (X.rsi21 < 45), (r2 < 25) & (r2v < 25) & (c > sma200), c <= lo5, wr < -90, z < -2, (c < lv) & (ib < 0.3),
                 (c < sma20 - 2 * sd20) & (r2 < 10), (c > sma200) & (r2 < 5)]
    unter = np.c_[ib > 0.8, (ib > 0.75) & (X.rsi21 > 55), (r2 > 75) & (r2v > 75) & (c < sma200), c >= hi5, wr > -10, z > 2, (c > hv) & (ib > 0.7),
                  (c > sma20 + 2 * sd20) & (r2 > 90), (c < sma200) & (r2 > 95)]
    X["n_ueberverk"] = over.sum(1); X["n_ueberkauft"] = unter.sum(1); X["d01_d06"] = (over[:, 0] | over[:, 1]).astype(int)
    V = X.shift(1)                                                           # Stand Vortag fuer Handelstag t
    V["rth_o"] = k.o; V["c_vor"] = k.c.shift(1)
    return V

def rth_long(D, kal, skal):
    """einfacher Tages-Long 09:30-Eroeffnung -> 15:55-Eroeffnung je Tag ($ fuer 3 MNQ, Kosten 1,74 Pkt, normiert)."""
    O, MI, TAG, JAHR = D["O"], D["MI"], D["TAG"], D["JAHR"]
    kurs = pd.Series(D["CROH"]).groupby(JAHR).median()
    a = pd.Series(O[MI == 570], index=TAG[MI == 570]); b = pd.Series(O[MI == 955], index=TAG[MI == 955])
    j = pd.Series(JAHR[MI == 570], index=TAG[MI == 570])
    df = pd.DataFrame({"a": a, "b": b, "j": j}).dropna(); df = df[df.index.isin(kal)]
    f = df.j.map(kurs) / 20000.0 if skal else 1.0
    return ((df.b - df.a - 1.74 * f) / f * 2 * 3).rename("usd")

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    D = lade("daten/nq_1m_db.parquet"); m_ = D["JAHR"] <= 2018; D = vorbereiten({k: v[m_] for k, v in D.items()})
    jt = pd.Series(D["JAHR"], index=D["TAG"]).groupby(level=0).first()
    kal = np.array(sorted(int(t) for t in np.unique(D["TAG"][D["MI"] == 600]) if 2010 <= jt.get(t, 0) <= 2018))
    T = kand(D, BASIS, True); T = T[T.tag.isin(kal)].reset_index(drop=True)
    V = tageskontext(D)
    yb, out = tagesreihe(T, kal); T["usd_reg"] = out                               # $ nach Kern-Regeln (3 MNQ), 0 = nicht genommen
    T["usd3"] = T.usd1 * 3
    for col in ("ibs", "rsi2", "ret_atr", "ueber200", "volrang", "n_ueberverk", "n_ueberkauft", "d01_d06"): T[col] = T.tag.map(V[col])
    T["gap_atr"] = T.gap / T.atr
    RL = rth_long(D, kal, True).to_frame()
    for col in ("ibs", "rsi2", "ret_atr", "ueber200", "volrang", "n_ueberverk", "n_ueberkauft", "d01_d06"): RL[col] = RL.index.map(V[col])
    RL["gap_atr"] = (RL.index.map(V["rth_o"]) - RL.index.map(V["c_vor"])) / RL.index.map(T.groupby("tag").atr.first()).astype(float)
    print(f"LERNEN NQ 2010-2018: {len(kal)} Tage, Kern-Kandidaten {len(T)}, Kern-Sharpe {sh(yb):.2f}; Tages-Long Schnitt {RL.usd.mean():+.1f} $/Tag (3 MNQ), PF {RL.usd[RL.usd>0].sum()/-RL.usd[RL.usd<0].sum():.2f}")
    GR = [("A long", (T.bot == "A") & (T.d == 1)), ("A short", (T.bot == "A") & (T.d == -1)), ("B long", (T.bot == "B") & (T.d == 1)), ("B short", (T.bot == "B") & (T.d == -1))]
    BINS = {"ibs": [0, .2, .4, .6, .8, 1.01], "rsi2": [0, 10, 30, 70, 90, 100.1], "ret_atr": [-99, -1, -.3, .3, 1, 99], "gap_atr": [-99, -.3, -.1, .1, .3, 99],
            "volrang": [0, 1 / 3, 2 / 3, 1.01], "ueber200": [-.5, .5, 1.5], "n_ueberverk": [-.5, .5, 1.5, 3.5, 9.5], "n_ueberkauft": [-.5, .5, 1.5, 3.5, 9.5], "d01_d06": [-.5, .5, 1.5]}
    pfx = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
    for col, bn in BINS.items():
        print(f"\n--- {col} (Vortag)  | Zellen: Schnitt $ je Kandidat (3 MNQ, vor Regeln) / PF / n")
        zeilen = []
        for lo, hi in zip(bn[:-1], bn[1:]):
            z = {"Bereich": f"{lo:g}..{hi:g}"}
            for nm, msk in GR:
                v = T.usd3[msk & (T[col] >= lo) & (T[col] < hi)].to_numpy()
                z[nm] = f"{v.mean():+6.1f} / {pfx(v):4.2f} / {len(v):4d}" if len(v) >= 10 else "-"
            v = RL.usd[(RL[col] >= lo) & (RL[col] < hi)].to_numpy()
            z["Tages-Long"] = f"{v.mean():+6.1f} / {pfx(v):4.2f} / {len(v):4d}" if len(v) >= 10 else "-"
            zeilen.append(z)
        print(pd.DataFrame(zeilen).to_string(index=False))
