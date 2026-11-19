# Runde 482: Robustheit der r481-Kandidaten auf Ticks: Nachbarschaft (Pivot-Laenge 3/5/7, Stop-Puffer 0,25/0,5/1,0 ATR, Kerzen 10/15/20 Min,
# Limit-Gueltigkeit 5/10/20 Kerzen) + Monatsstabilitaet + Zufallsrichtung 200x fuer die Kernvariante.
import sys, numpy as np, pandas as pd
sys.path.insert(0, "nacht")
from r470_hf_signale import raster
from ict_bausteine import kerzen, bausteine
from r481_ict_grid import ausfuehren, flat_zeit, KOSTEN
KAND = [("XAU", "MSS", "Asien", True), ("XAU", "FVG-Ruecklauf", "Asien", True), ("XAU", "Sweep+MSS", "Asien", True),
        ("XAG", "VI-Ruecklauf", "alle", False), ("XAG", "FVG-Ruecklauf", "alle", True), ("EUR", "FVG-Ruecklauf", "LondonClose", False)]
def signale(b, art, kz, trend, tf_s, puffer, gueltig):
    n = len(b["c"]); up = b["c"] > b["ema200"]; out = []; kzm = np.ones(n, bool) if kz == "alle" else b["kz"][kz]
    for i in range(210, n - 1):
        if not kzm[i]: continue
        d = 0; typ = 0; px = np.nan; fen = slice(max(0, i - 6), i + 1)
        if art == "MSS": d = int(b["mss"][i])
        elif art == "BOS": d = int(b["bos"][i])
        elif art == "Displacement": d = 1 if b["disp_up"][i] else (-1 if b["disp_dn"][i] else 0)
        elif art == "Sweep+MSS" and b["mss"][i] != 0:
            if b["mss"][i] == 1 and b["sweep_tief"][fen].any(): d = 1
            if b["mss"][i] == -1 and b["sweep_hoch"][fen].any(): d = -1
        elif art == "FVG-Ruecklauf":
            if b["fvg_up"][i] and (b["mss"][fen] == 1).any(): d, typ, px = 1, 1, b["fvg_up_top"][i]
            if b["fvg_dn"][i] and (b["mss"][fen] == -1).any(): d, typ, px = -1, 1, b["fvg_dn_btm"][i]
        elif art == "VI-Ruecklauf":
            if b["vi_up"][i] and up[i]: d, typ, px = 1, 1, max(b["c"][i - 1], b["o"][i - 1])
            if b["vi_dn"][i] and not up[i]: d, typ, px = -1, 1, min(b["c"][i - 1], b["o"][i - 1])
        if d == 0 or (trend and ((d == 1) != up[i])): continue
        swing = b["sl"][i] if d == 1 else b["sh"][i]; atr = b["atr"][i]
        if not (np.isfinite(swing) and np.isfinite(atr)): continue
        ref = px if typ == 1 else b["c"][i]; stop = min(swing, ref - puffer * atr) if d == 1 else max(swing, ref + puffer * atr)
        if abs(ref - stop) > 6 * atr: continue
        t_end = int(b["t"][i]) + tf_s; out.append((t_end, d, typ, ref, stop, t_end + gueltig * tf_s))
    return out
pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
if __name__ == "__main__":
    rng = np.random.default_rng(482); zeilen = []; cache = {}
    for asset in ("XAU", "XAG", "EUR"):
        s0, c, hi, lo, *_ = raster(asset); kosten = KOSTEN[asset]
        for (a, art, kz, trend) in [k for k in KAND if k[0] == asset]:
            for tf in (10, 15, 20):
                for links in (3, 5, 7):
                    b = bausteine(kerzen(asset, tf), links)
                    for puffer in (0.25, 0.5, 1.0):
                        for gueltig in ((5, 10, 20) if art.endswith("Ruecklauf") else (10,)):
                            sig = signale(b, art, kz, trend, tf * 60, puffer, gueltig)
                            if len(sig) < 20: continue
                            S = np.array(sig); sec = S[:, 0].astype(np.int64); flat = flat_zeit(sec)
                            for rr in (1.0, 2.0, 3.0):
                                R, te = ausfuehren(s0, c, hi, lo, sec, S[:, 1].astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], S[:, 4], np.full(len(S), rr), S[:, 5].astype(np.int64), flat, kosten)
                                ok = np.isfinite(R); r = R[ok]; tt = te[ok]
                                if len(r) < 20: continue
                                mon = pd.Series(r, index=pd.to_datetime(tt, unit="s")).resample("ME").sum()
                                kern = (tf == 15 and links == 5 and puffer == 0.5 and gueltig == 10)
                                p = np.nan
                                if kern:
                                    zp = []
                                    for _ in range(200):
                                        dz = rng.choice([-1, 1], len(S)); stz = np.where(dz == S[:, 1], S[:, 4], 2 * S[:, 3] - S[:, 4])
                                        Rz, _t = ausfuehren(s0, c, hi, lo, sec, dz.astype(np.int64), S[:, 2].astype(np.int64), S[:, 3], stz, np.full(len(S), rr), S[:, 5].astype(np.int64), flat, kosten)
                                        rz = Rz[np.isfinite(Rz)]; zp.append(pf(rz) if len(rz) else 0)
                                    p = (np.sum(np.array(zp) >= pf(r)) + 1) / 201
                                zeilen.append({"asset": asset, "einstieg": art, "kz": kz, "trend": trend, "tf": tf, "pivot": links, "puffer": puffer, "gueltig": gueltig, "rr": rr,
                                               "n": len(r), "PF": pf(r), "WR": (r > 0).mean(), "R": r.sum(), "Monate_plus": f"{(mon > 0).sum()}/{len(mon)}", "kern": kern, "p_zufall": p})
            print(asset, art, kz, "fertig", flush=True)
        del c, hi, lo
    e = pd.DataFrame(zeilen); e.to_csv("nacht/r482_ict_robust.csv", index=False)
    print("\nNachbarschaft je Kandidat: Anteil Varianten mit PF > 1 | Median PF | Kernvariante (15m, Pivot 5, Puffer 0,5) je RR mit p_zufall:")
    for (a, art, kz, tr), g in e.groupby(["asset", "einstieg", "kz", "trend"]):
        k = g[g.kern]; ks = " | ".join(f"{r.rr:.0f}R PF {r.PF:.2f} n {r.n} p {r.p_zufall:.3f} Mon+ {r.Monate_plus}" for r in k.itertuples())
        print(f"{a} {art} {kz} Trend={tr}: {len(g)} Var., PF>1: {(g.PF > 1).mean():.0%}, Median {g.PF.median():.2f} || {ks}")
