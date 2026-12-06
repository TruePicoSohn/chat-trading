# r840b: UMGEDREHT (Nutzer: Long-Signal -> Short und umgekehrt, Stop/Ziel/Trailing gleich). Basis r840: Gold_NY_ORB_Trail_EA (mt5/) 1:1 auf HistData-Gold-TICKS 2009-2026 (Bid/Ask je Tick, Zeit korrigiert).
# Regel wie EA (Standard-Eingaben): ORB = Bid-Hoch/Tief der M1-Kerzen 09:15-09:29 NY; ab Schluss der 09:30-Kerze bis 16:00: M1-Schluss (Bid) ueber ORB-Hoch -> Kauf zum Ask,
# unter ORB-Tief -> Verkauf zum Bid; SL/TP 3 $, Trailing ab 0,6 $ Gewinn mit 0,4 $ Abstand (jeder Tick), mehrere Trades/Tag, 1 Position, Schluss 16:00.
# Stop = Markt (erster Tick jenseits), TP = Limit (zum TP-Kurs). Spread: HistData echt, 0,18 $ (Vantage gemessen r836), 0,30 $ (FTMO-Schaetzung).
# Aufruf: cd backtest/nacht && python3 r840_gold_orb_trail.py
import glob, sys, numpy as np, pandas as pd, numba
from multiprocessing import Pool
sys.path.insert(0, "/home/user/btc"); from lesen import lies, histdata_echt_utc
@numba.njit(cache=True)
def tag(m, b, a, ts, ta, slx=3.0, tpx=3.0, ov=555, ob=570, bis=960, maxk=63, inv=1):
    n = len(m); oh = -1e18; ol = 1e18; oda = False; cur = -1; lb = 0.0; pos = 0; ein = 0.0; sl = 0.0; tp = 0.0; best = 0.0
    out = np.zeros(64); k = 0
    for i in range(n):
        mi = m[i]; bi = b[i]; ai = a[i]
        if mi != cur:
            if cur >= ob and cur < bis and oda and pos == 0 and k < maxk:      # M1-Kerze 'cur' fertig: Schluss = letzter Bid
                sig = 1 if lb > oh else (-1 if lb < ol else 0)
                sig *= inv
                if sig == 1: pos = 1; ein = ai; sl = ein - slx; tp = ein + tpx; best = ein
                elif sig == -1: pos = -1; ein = bi; sl = ein + slx; tp = ein - tpx; best = ein
            cur = mi
        if mi >= ov and mi < ob: oh = max(oh, bi); ol = min(ol, bi); oda = True
        if pos == 1:
            if mi >= bis: out[k] = bi - ein; k += 1; pos = 0
            else:
                if bi > best: best = bi
                if ts > 0 and best - ein >= ts and best - ta > sl: sl = best - ta
                if bi <= sl: out[k] = bi - ein; k += 1; pos = 0
                elif bi >= tp: out[k] = tp - ein; k += 1; pos = 0
        elif pos == -1:
            if mi >= bis: out[k] = ein - ai; k += 1; pos = 0
            else:
                if ai < best: best = ai
                if ts > 0 and ein - best >= ts and best + ta < sl: sl = best + ta
                if ai >= sl: out[k] = ein - ai; k += 1; pos = 0
                elif ai <= tp: out[k] = ein - tp; k += 1; pos = 0
        lb = bi
    if pos == 1: out[k] = lb - ein; k += 1
    elif pos == -1: out[k] = ein - (lb + (a[n - 1] - b[n - 1])); k += 1
    return out[:k]
# Selbstpruefung: Ausbruch nach oben, laeuft +5 $ -> TP 3 $ ab Ask (Bid muss 3,2 steigen)
_m = np.array([555] * 5 + [570] * 5 + [571] * 5 + [572] * 50, np.int64); _b = np.concatenate([np.full(5, 100.0), np.full(5, 101.0), np.full(5, 101.0), np.linspace(101, 106, 50)])
_r = tag(_m, _b, _b + 0.2, 0.0, 0.0); assert len(_r) == 1 and abs(_r[0] - 3.0) < 1e-9, _r
VAR = {"0.00": 0.0, "0.18": 0.18, "0.30": 0.30, "echt": None}
def datei(f):
    x = lies(f); t = histdata_echt_utc(x.t.to_numpy()); bid, ask = x.bid.to_numpy(), x.ask.to_numpy(); ok = np.isfinite(bid) & np.isfinite(ask)
    if ok.sum() < 1000: return None
    t, bid, ask = t[ok], bid[ok], ask[ok]; mid = (bid + ask) / 2; spr = np.abs(ask - bid)            # fruehe Jahre Bid/Ask vertauscht
    ny = pd.to_datetime(t, unit="ms").tz_localize("UTC").tz_convert("America/New_York")
    if ny[len(ny) // 2].weekday() >= 5: return None
    mi = (ny.hour * 60 + ny.minute).to_numpy().astype(np.int64); w = (mi >= 555) & (mi <= 961)
    if w.sum() < 500: return None
    z = {"tag": ny[len(ny) // 2].normalize().tz_localize(None)}
    for nm, s in VAR.items():
        hs = spr[w] / 2 if s is None else np.full(w.sum(), s / 2)
        for ts in (0.6, 0.0):
            for mk in (63, 1):                                                       # 63 = EA-Standard (mehrere/Tag), 1 = InpEinProTag
                r = tag(mi[w], mid[w] - hs, mid[w] + hs, ts, 0.4, maxk=mk, inv=-1); e = f"{nm}|{ts}|{mk}"; z[e + "|n"] = len(r); z[e + "|g"] = r[r > 0].sum(); z[e + "|v"] = -r[r < 0].sum()
    return z
if __name__ == "__main__":
    fs = sorted(glob.glob("/home/user/btc/histdata/XAUUSD_ticks/*/*.parquet"))
    with Pool(4) as p: Z = [z for z in p.map(datei, fs, chunksize=20) if z]
    R = pd.DataFrame(Z).set_index("tag").sort_index(); R.to_parquet("r840b_tage.parquet")
    LOG = []
    def q(s=""): print(s, flush=True); LOG.append(s)
    j = R.index.year; L, P = j <= 2017, j >= 2018
    q(f"r840b - UMGEDREHT Gold NY ORB + Trailing (EA-Standard) auf Ticks, {len(R)} Tage {R.index[0].date()}..{R.index[-1].date()}, $ je Unze")
    for nm in VAR:
        for ts, mk in ((0.6, 63), (0.0, 63), (0.6, 1), (0.0, 1)):
            g, v, n = R[f"{nm}|{ts}|{mk}|g"], R[f"{nm}|{ts}|{mk}|v"], R[f"{nm}|{ts}|{mk}|n"]
            pfx = lambda s: g[s].sum() / max(v[s].sum(), 1e-9)
            netto = g - v; jj = netto.groupby(j).sum()
            q(f"  Spread {nm:5s} Trailing {'an ' if ts else 'aus'} {'1/Tag ' if mk == 1 else 'mehrere'}: Trades/Tag {n.mean():.2f} | PF 2009-17 {pfx(L):.2f} | 2018-26 {pfx(P):.2f} | 2024-26 {pfx(j >= 2024):.2f} | "
              f"Summe {netto.sum():+,.0f} $/oz | Jahre im Plus {(jj > 0).sum()}/{len(jj)}")
    for nm in ("0.18", "0.30"):
        netto = R[f"{nm}|0.6|1|g"] - R[f"{nm}|0.6|1|v"]; q(f"  je Jahr (Spread {nm}, Trailing an, 1/Tag): " + " ".join(f"{y}:{s:+.0f}" for y, s in netto.groupby(j).sum().items()))
    open("r840b_log.txt", "w").write("\n".join(LOG) + "\n")
