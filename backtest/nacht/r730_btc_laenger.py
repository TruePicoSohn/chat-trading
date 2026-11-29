# r730 (Vorab nacht/r730_vorab.json, Commit deff4bd): BTC-Spuren laenger halten. Familie A (US-Vormittag, r674) und B (Kapitulations-Kauf, r629); Gegenprobe ETH.
import sys, io, glob, zipfile, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
HALT, STRESS = 0.0005, 0.0010
# ---------------- Familie A
m74 = {"__name__": "modul"}; exec(open("nacht/r674_btc_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], m74)
m74["ZEITEN"] = [72000, 0, 14400, 34200, 36000, 37800, 39600, 57600, 61200]       # letzte Zeit bleibt 61200 (ATR wie r674)
def familie_A(M, art, halt):
    T = M["T"]; a = T.a.values; atrv = T.ATRv.values; k1 = T.k39600.values; kx = T.k57600.values
    lang = (M["tsr"](39600) - M["tsr"](34200)) / 82800.0; r = m74["signal"](M, 39600)
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > 1.0 * atrv * np.sqrt(lang))
    i = np.flatnonzero(ok); d = np.sign(r[i]).astype(np.int64); aus = kx[i].astype(np.int64).copy(); extra = np.zeros(len(i))
    if art != "Grundregel":
        spalte, std = {"A1": ("k72000", 4), "A2": ("k0", 8), "A3": ("k14400", 12), "A4": ("k0", 8)}[art]
        dd = T.d.values; nxt = {int(x): j for j, x in enumerate(dd)}
        for n, ii in enumerate(i):
            if art != "A4" and d[n] < 0: continue
            j = nxt.get(int(dd[ii]) + 1)
            if j is None: continue
            k2 = int(T[spalte].values[j])
            if k2 > aus[n]: aus[n] = k2; extra[n] = std
    brutto = M["handel"](k1[i].astype(np.int64), aus, d, atrv[i] * 0.5, M["MO"], M["MH"], M["ML"]) / M["MO"][k1[i]]
    return brutto - M["KOST"] - halt * extra / 24.0, T.jahr.values[i]
# ---------------- Familie B
b = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r615_btc_kern.py").read().rsplit('if __name__ == "__main__":', 1)[0], b)
def lade_B(sym):
    teile = []
    for f in sorted(glob.glob(f"/home/user/btc/binance/{sym}USDT_1m_klines/{sym}USDT-1m-*.zip")):
        with zipfile.ZipFile(f) as zf: teile.append(pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4]))
    K = pd.concat(teile).apply(pd.to_numeric, errors="coerce").dropna(); t = K[0].astype("int64").to_numpy(); t = np.where(t > 10**14, t // 1_000_000, t // 1000)
    K = pd.DataFrame({"t": t, "o": K[1].values, "c": K[4].values}).drop_duplicates("t").sort_values("t"); t = K.t.to_numpy(); O = K.o.to_numpy(); C = K.c.to_numpy()
    lc = np.log(C); lr = np.r_[np.nan, np.diff(lc)]; lr[np.r_[False, np.diff(t) != 60]] = np.nan
    sig = pd.Series(lr).rolling(43200, min_periods=30000).std().shift(1).to_numpy()
    z = np.full(len(t), np.nan); ok = (t[60:] - t[:-60]) == 3600; z[60:][ok] = (lc[60:][ok] - lc[:-60][ok]) / (np.sqrt(60) * sig[60:][ok])
    return t, O, z
def familie_B(t, O, z, halten, kost_bp, halt):
    out = []; frei = -1; jahr = pd.to_datetime(t, unit="s").year.values
    for i in np.flatnonzero(z <= -4):
        if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
        je = i + 1; jx = int(np.searchsorted(t, t[je] + 60 * halten))
        if jx >= len(t) or abs(int(t[jx]) - int(t[je] + 60 * halten)) > 300: continue
        p = (O[jx] - O[je]) / O[je] - kost_bp / 1e4 - halt * max(halten - 60, 0) / 1440.0
        out.append((jahr[je], p)); frei = jx
    X = np.array(out); return X[:, 1], X[:, 0].astype(int)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12)
def blocke(net, j, BL): return [net[(j >= a) & (j <= e)].sum() for _, a, e in BL]
def urteil(nm, bt, bt0, eth, eth0, bt_s, BL):
    (n, j), (n0, j0) = bt, bt0; b1, b0 = blocke(n, j, BL), blocke(n0, j0, BL); besser = sum(x > y for x, y in zip(b1, b0))
    ok = n.sum() > n0.sum() and besser >= 4 and pf(n) >= pf(n0) and eth[0].sum() > eth0[0].sum() and bt_s[0].sum() > n0.sum()
    print(f"  {nm:10s} BTC: N {len(n)}, PF {pf(n):.2f}, Summe {100*n.sum():+7.1f} %, Bloecke " + " ".join(f"{100*x:+6.1f}" for x in b1) +
          f" (besser {besser}/5) | ETH: PF {pf(eth[0]):.2f}, Summe {100*eth[0].sum():+7.1f} % | BTC Stress {100*bt_s[0].sum():+7.1f} %" + ("" if nm == "Grundregel" else f"  -> {'BESTANDEN' if ok else 'nicht bestanden'}"))
print("FAMILIE A (US-Vormittag), Kosten 0,08 %:")
MA = {s: m74["markt"](s) for s in ("BTC", "ETH")}; BLA = MA["BTC"]["BL"]
base = {s: familie_A(MA[s], "Grundregel", HALT) for s in MA}
for art in ("Grundregel", "A1", "A2", "A3", "A4"):
    urteil(art, familie_A(MA["BTC"], art, HALT), base["BTC"], familie_A(MA["ETH"], art, HALT), base["ETH"], familie_A(MA["BTC"], art, STRESS), BLA)
print("\nFAMILIE B (Kapitulations-Kauf), Kosten 4 Bp (in Klammern 8 Bp):")
DB = {s: lade_B(s) for s in ("BTC", "ETH")}; BLB = [("2017-18", 2017, 2018), ("2019-20", 2019, 2020), ("2021-22", 2021, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]
for kost in (4.0, 8.0):
    print(f" Kosten {kost:.0f} Bp:")
    b0 = {s: familie_B(*DB[s], 60, kost, HALT) for s in DB}
    for nm, h in (("Grundregel", 60), ("B1 4 Std", 240), ("B2 12 Std", 720), ("B3 24 Std", 1440)):
        urteil(nm, familie_B(*DB["BTC"], h, kost, HALT), b0["BTC"], familie_B(*DB["ETH"], h, kost, HALT), b0["ETH"], familie_B(*DB["BTC"], h, kost, STRESS), BLB)
