# r739: Nachbau der geplanten MT5-EA-Logik (Kapitulations-Kauf) in Python und Vergleich mit r629/r730 (Trade-fuer-Trade).
# EA-Logik: rollende Std.-Abw. der letzten 43.200 GUELTIGEN 1-Min-Log-Renditen (Puffer), z = Log-Rendite der letzten 60 Min / (Wurzel(60) * Std),
# Std vor Aufnahme der aktuellen Minute (wie shift(1)), mind. 30.000 Werte; Kauf bei z <= -4 zur naechsten Minute, 60 Min halten, eine Position.
import sys, io, glob, zipfile, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
src = open("nacht/r730_btc_laenger.py").read(); g = {"__name__": "modul"}; exec(src[:src.index('print("FAMILIE A')], g)
t, O, z_ref = g["lade_B"]("BTC")
lc = np.log(np.r_[O[1:], O[-1]])                                                      # Schluss = Eroeffnung der naechsten Minute (Naeherung wie Kerzen)
K = pd.read_parquet if False else None
# echte Schlusskurse laden (lade_B gibt nur O zurueck) -> neu einlesen
teile = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    with zipfile.ZipFile(f) as zf: teile.append(pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 1, 4]))
D = pd.concat(teile).apply(pd.to_numeric, errors="coerce").dropna(); tt = D[0].astype("int64").to_numpy(); tt = np.where(tt > 10**14, tt // 1_000_000, tt // 1000)
D = pd.DataFrame({"t": tt, "o": D[1].values, "c": D[4].values}).drop_duplicates("t").sort_values("t"); tt = D.t.to_numpy(); Oc = D.o.to_numpy(); C = D.c.to_numpy()
assert len(tt) == len(t) and (tt == t).all()
N, MINW = 43200, 30000
buf = np.zeros(N); pos = 0; cnt = 0; s1 = 0.0; s2 = 0.0; z_ea = np.full(len(t), np.nan); lcC = np.log(C)
idx_by_t = {int(x): i for i, x in enumerate(tt)}
for i in range(1, len(t)):
    if cnt >= MINW:
        var = (s2 - s1 * s1 / cnt) / (cnt - 1); sd = np.sqrt(max(var, 0))
        j = idx_by_t.get(int(tt[i]) - 3600)
        if j is not None and sd > 0: z_ea[i] = (lcC[i] - lcC[j]) / (np.sqrt(60) * sd)
    if tt[i] - tt[i - 1] == 60:                                                        # Rendite nur bei lueckenloser Minute aufnehmen
        r = lcC[i] - lcC[i - 1]
        if cnt == N: old = buf[pos]; s1 -= old; s2 -= old * old
        else: cnt += 1
        buf[pos] = r; s1 += r; s2 += r * r; pos = (pos + 1) % N
def handel(z):
    out = []; frei = -1
    for i in np.flatnonzero(z <= -4):
        if i + 1 >= len(tt) or i + 1 <= frei or tt[i + 1] != tt[i] + 60: continue
        je = i + 1; jx = int(np.searchsorted(tt, tt[je] + 3600))
        if jx >= len(tt) or abs(int(tt[jx]) - int(tt[je] + 3600)) > 300: continue
        out.append((int(tt[je]), (Oc[jx] - Oc[je]) / Oc[je])); frei = jx
    return dict(out)
A, B = handel(z_ref), handel(z_ea)
gem = set(A) & set(B); pf = lambda v: v[v > 0].sum() / -v[v < 0].sum()
va = np.array(list(A.values())) - 0.0008; vb = np.array(list(B.values())) - 0.0008
print(f"Referenz (r730): {len(A)} Trades, PF {pf(va):.2f} | EA-Logik: {len(B)} Trades, PF {pf(vb):.2f} | gemeinsame Einstiege {len(gem)} ({100*len(gem)/len(A):.0f} % der Referenz)")
# Notfall-Stop 3/5/8 % (Tief der Minuten innerhalb der Haltestunde; Luecke -> Eroeffnung), Kosten 8 Bp, BTC und ETH
def mit_stop(sym, z, tt_, O_, L_, stop):
    out = []; frei = -1
    for i in np.flatnonzero(z <= -4):
        if i + 1 >= len(tt_) or i + 1 <= frei or tt_[i + 1] != tt_[i] + 60: continue
        je = i + 1; jx = int(np.searchsorted(tt_, tt_[je] + 3600))
        if jx >= len(tt_) or abs(int(tt_[jx]) - int(tt_[je] + 3600)) > 300: continue
        e = O_[je]; aus = O_[jx]
        if stop:
            st = e * (1 - stop / 100)
            for r in range(je, jx):
                if L_[r] <= st: aus = st if r == je or O_[r] > st else O_[r]; break
        out.append((pd.Timestamp(int(tt_[je]), unit="s").year, (aus - e) / e - 0.0008)); frei = jx
    return np.array(out)
for sym in ("BTC", "ETH"):
    teile = []
    for f in sorted(glob.glob(f"/home/user/btc/binance/{sym}USDT_1m_klines/{sym}USDT-1m-*.zip")):
        with zipfile.ZipFile(f) as zf: teile.append(pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 1, 3]))
    D2 = pd.concat(teile).apply(pd.to_numeric, errors="coerce").dropna(); t2 = D2[0].astype("int64").to_numpy(); t2 = np.where(t2 > 10**14, t2 // 1_000_000, t2 // 1000)
    D2 = pd.DataFrame({"t": t2, "o": D2[1].values, "l": D2[3].values}).drop_duplicates("t").sort_values("t")
    t2, O2, L2 = D2.t.to_numpy(), D2.o.to_numpy(), D2.l.to_numpy(); _, _, z2 = g["lade_B"](sym)
    for stop in (0, 3, 5, 8):
        X = mit_stop(sym, z2, t2, O2, L2, stop); v = X[:, 1]; j = X[:, 0]
        print(f"{sym} Notfall-Stop {stop if stop else 'keiner':>5}: PF {pf(v):.2f} gesamt | 2023-26 {pf(v[j >= 2023]):.2f} | schlechtester Trade {100*v.min():.1f} % | Stopps {int((v <= -stop/100 - 0.0007).sum()) if stop else 0}")
