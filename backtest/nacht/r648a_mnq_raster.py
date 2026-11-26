# r648a: MNQ-Ticks (Databento trades 2024-11..2026-11) -> 5-s-Raster (Tradepreise OHLC + Volumen), je NY-Handelstag Kontrakt mit dem meisten Volumen,
# rueckwaerts verkettet: Rollluecke = Median(C_neu - C_alt) in den letzten 30 Min (16:25-16:55 NY) des Vortags, sonst Eroeffnung neu - Schluss alt (gezaehlt). NUR TICKS.
import sys, glob, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, "/home/user/btc")
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
CACHE = SP + "mnq5s.npz"

def tag(f):
    from lesen import lies
    d = lies(f); b = (d.t.values // 5_000_000_000).astype(np.int64)
    g = pd.DataFrame({"b": b, "i": d.inst.values, "p": d.price.values, "q": d["size"].values}).groupby(["i", "b"], sort=True)
    a = g.agg(o=("p", "first"), h=("p", "max"), l=("p", "min"), c=("p", "last"), v=("q", "sum")).reset_index()
    return a[["b", "i", "o", "h", "l", "c", "v"]].to_numpy(np.float64)

if __name__ == "__main__":
    fs = sorted(glob.glob("/home/user/btc/databento/MNQ_trades/*/*.parquet"))
    with ProcessPoolExecutor(4) as ex: X = np.concatenate(list(ex.map(tag, fs, chunksize=4)))
    X = X[np.lexsort((X[:, 1], X[:, 0]))]
    t = (X[:, 0] * 5).astype(np.int64); inst = X[:, 1].astype(np.int64)
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
    tsr = (sod - 18 * 3600) % 86400; day = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy()
    D = pd.DataFrame({"day": day, "inst": inst, "v": X[:, 6]}); dom = D.groupby(["day", "inst"]).v.sum().reset_index().sort_values("v").groupby("day").tail(1).set_index("day").inst
    print("Kontrakte je Handelstag (Anzahl verschiedener):", D.groupby("day").inst.nunique().value_counts().to_dict(), "| Handelstage", len(dom))
    tage = np.array(sorted(dom.index)); gaps = {}; art = {"ueberlappung": 0, "notloesung": 0}
    for d_prev, d in zip(tage[:-1], tage[1:]):
        alt, neu = dom[d_prev], dom[d]
        if alt == neu: continue
        j = []
        for m in ((day == d), (day == d_prev) & (tsr >= 80700) & (tsr < 82500)):                       # zuerst Rolltag selbst (beide Kontrakte), dann Vortag 16:25-16:55
            ca = pd.Series(X[m & (inst == alt), 5], index=t[m & (inst == alt)]); cn = pd.Series(X[m & (inst == neu), 5], index=t[m & (inst == neu)])
            j = ca.index.intersection(cn.index)
            if len(j) >= 10: break
        if len(j) >= 10: gaps[d] = float(np.median(cn[j].values - ca[j].values)); art["ueberlappung"] += 1
        else:
            o_neu = X[(day == d) & (inst == neu), 2][0]; c_alt = X[(day == d_prev) & (inst == alt), 5][-1]; gaps[d] = float(o_neu - c_alt); art["notloesung"] += 1
    print("Rollen:", len(gaps), art, {pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(k)): round(v, 2) for k, v in gaps.items()})
    keep = inst == dom.reindex(day).to_numpy(); t, day, X = t[keep], day[keep], X[keep]
    adj = np.zeros(len(t))
    for d, g_ in gaps.items(): adj[day < d] += g_
    O, H, L, C = (X[:, k] + adj for k in (2, 3, 4, 5))
    bad = np.flatnonzero(np.diff(t) <= 0)
    if len(bad):
        print("doppelte/ruecklaeufige Zeitstempel:", len(bad), [(pd.to_datetime(t[b], unit="s"), t[b + 1] - t[b], int(X[b, 1]), int(X[b + 1, 1])) for b in bad[:5]])
        u = np.r_[True, np.diff(t) > 0]; t, day, X, O, H, L, C = t[u], day[u], X[u], O[u], H[u], L[u], C[u]
    assert (np.diff(t) > 0).all()
    np.savez(CACHE, t=t, O=O, H=H, L=L, C=C, V=X[:, 6])
    print(f"5-s-Zeilen {len(t):,}: {pd.to_datetime(t[0], unit='s')} .. {pd.to_datetime(t[-1], unit='s')} -> {CACHE}")
