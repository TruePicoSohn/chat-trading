# Runde 298b: Nachpruefung Tages-OCO 00:00 UTC (Orders +-Abstand, 24 Std gueltig, Stop = andere Order, kein Ziel, raus 48 Std nach Anker) auf BTC (Binance) und BTCK (CME).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt
for mk in ("BTC", "BTCK"):
    d = markt.lade(mk).reset_index(drop=True); T = d.t.to_numpy(); O, H, L, C = (d[x].to_numpy(float) for x in "ohlc"); N = len(T)
    utc = pd.to_datetime(T, unit="s", utc=True); UM = (utc.hour * 60 + utc.minute).to_numpy()
    k60 = T // 3600; G = pd.DataFrame({"k": k60, "h": H, "l": L, "c": C}).groupby("k").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    tr = np.maximum(G.h - G.l, np.maximum(abs(G.h - G.c.shift()), abs(G.l - G.c.shift()))); ATR = tr.rolling(14).mean().shift(1).reindex(k60).to_numpy()
    A = np.flatnonzero(UM == 0); A = A[A > 1440]
    print(f"\n===== {mk} ({utc[0]:%Y-%m} bis {utc[-1]:%Y-%m}), Kosten 6 Bp")
    for lv in ("P 0.6", "P 1.0", "A 0.5", "A 1"):
        res = []; frei = 0
        for a in A:
            if a < frei: continue
            c0 = C[a]; dist = c0 * float(lv[2:]) / 100 if lv[0] == "P" else float(lv[2:]) * ATR[a]
            if not dist > 0: continue
            up, dn = c0 + dist, c0 - dist; f = -1; dd = 0
            for k in range(a + 1, min(a + 1440, N)):
                if T[k] - T[a] >= 86400: break
                if H[k] >= up or L[k] <= dn:
                    dd = 1 if (H[k] >= up and (L[k] > dn or abs(O[k] - up) <= abs(O[k] - dn))) else -1; f = k; break
            if f < 0: frei = a + 1; continue
            px = max(O[f], up) if dd == 1 else min(O[f], dn); st = dn if dd == 1 else up; k = f
            while True:
                if (dd == 1 and L[k] <= st) or (dd == -1 and H[k] >= st): aus = st if k == f else (min(O[k], st) if dd == 1 else max(O[k], st)); break
                if k + 1 >= N or T[k + 1] - T[a] >= 2 * 86400: aus = C[k]; break
                k += 1
            res.append((utc[f].year, dd, dd * (aus - px) / px * 1e4 - 6)); frei = k + 1
        X = pd.DataFrame(res, columns=["j", "dd", "bp"]); eq = X.bp.cumsum()
        pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
        print(f"  {lv}: {len(X)} Trades | Summe {X.bp.sum():+,.0f} Bp | PF {pf(X.bp):.2f} | Treffer {(X.bp > 0).mean():.0%} | max. Rueckgang {(eq - eq.cummax()).min():,.0f} Bp | Long {X.bp[X.dd > 0].sum():+,.0f} / Short {X.bp[X.dd < 0].sum():+,.0f} Bp")
        print("     je Jahr (Bp):", X.groupby("j").bp.sum().round().astype(int).to_dict())
    bh = (C[-1] / C[A[0]] - 1) * 1e4; print(f"  Kaufen und Halten: {bh:+,.0f} Bp")
