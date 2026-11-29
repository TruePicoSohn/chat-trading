# r740 (Vorab nacht/r740_vorab.json, Commit 6a0f689): (a) Kandidaten je Jahr 2023-2026, (b) Walk-forward '4 Jahre jedes Jahr positiv'.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12) if len(v) else np.nan
# ---------- (a)
s39 = open("nacht/r739_ea_logik_btc.py").read(); g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(s39, g)                          # laedt r730-Funktionen, mit_stop()
import glob, zipfile
print("(a) Gewinnfaktor je Jahr (Kosten wie angegeben):")
def jahre(nm, X):
    j, v = X[:, 0].astype(int), X[:, 1]; s = " | ".join(f"{y}: {pf(v[j == y]):.2f} ({int((j == y).sum())})" for y in (2023, 2024, 2025, 2026))
    alle = all(pf(v[j == y]) > 1 for y in (2023, 2024, 2025, 2026)); print(f"  {nm:40s} {s}  -> {'JEDES Jahr > 1' if alle else 'nicht jedes Jahr'}")
for sym in ("BTC", "ETH"):
    teile = []
    for f in sorted(glob.glob(f"/home/user/btc/binance/{sym}USDT_1m_klines/{sym}USDT-1m-*.zip")):
        with zipfile.ZipFile(f) as zf: teile.append(pd.read_csv(zf.open(zf.namelist()[0]), header=None, usecols=[0, 1, 3]))
    D2 = pd.concat(teile).apply(pd.to_numeric, errors="coerce").dropna(); t2 = D2[0].astype("int64").to_numpy(); t2 = np.where(t2 > 10**14, t2 // 1_000_000, t2 // 1000)
    D2 = pd.DataFrame({"t": t2, "o": D2[1].values, "l": D2[3].values}).drop_duplicates("t").sort_values("t"); _, _, z2 = g["g"]["lade_B"](sym)
    for stop in (0, 5): jahre(f"{sym} Kapitulation 60 Min, Stop {stop or 'keiner'}", g["mit_stop"](sym, z2, D2.t.to_numpy(), D2.o.to_numpy(), D2.l.to_numpy(), stop))
m30 = g["g"]; MA = {s: m30["m74"]["markt"](s) for s in ("BTC", "ETH")}
for s in ("BTC", "ETH"):
    net, j = m30["familie_A"](MA[s], "Grundregel", 0.0005); jahre(f"{s} US-Vormittag 11-16 Uhr", np.column_stack([j, net]))
    net, j = m30["familie_A"](MA[s], "A1", 0.0005); jahre(f"{s} US-Vormittag, Longs bis 20 Uhr", np.column_stack([j, net]))
# ---------- (b)
if False: pass
s38 = open("nacht/r738_btc_sieger.py").read(); h = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(s38[:s38.index("# (a) beschreibend")], h)
VAR = h["VAR"]; rng = np.random.default_rng(740); rows = []
for t0 in pd.date_range("2022-01-01", "2026-07-01", freq="6MS"):
    ok = {}
    for nm, s in VAR.items():
        lb = s[t0 - pd.DateOffset(months=48):t0 - pd.Timedelta(days=1)]
        if len(lb) < 60: continue
        segs = [lb[t0 - pd.DateOffset(months=48 - 12 * k):t0 - pd.DateOffset(months=36 - 12 * k) - pd.Timedelta(days=1)].values for k in range(4)]
        if all(len(x) > 0 and pf(x) > 1 for x in segs) and pf(lb.values) >= 1.15: ok[nm] = pf(lb.values)
    alle = [nm for nm, s in VAR.items() if len(s[t0 - pd.DateOffset(months=48):t0 - pd.Timedelta(days=1)]) >= 60]
    top = sorted(ok, key=ok.get, reverse=True)[:10]
    def fwd(names): v = np.concatenate([VAR[n][t0:t0 + pd.DateOffset(months=6) - pd.Timedelta(days=1)].values for n in names]) if names else np.array([]); return pf(v), len(v)
    pt, nt = fwd(top); zuf = [fwd(list(rng.choice(alle, max(1, len(top)), replace=False)))[0] for _ in range(200)]
    rows.append(dict(Halbjahr=f"{t0:%Y-%m}", qualifiziert=len(ok), gewaehlt=len(top), PF_Folge=pt, Trades_Folge=nt, PF_Zufall_Median=np.median(zuf), ueber_Zufall=pt > np.median(zuf)))
W = pd.DataFrame(rows); pd.set_option("display.width", 200); print("\n(b) Walk-forward '4 Jahre jedes Jahr positiv' (BTC-Landschaft):"); print(W.round(2).to_string(index=False))
v = W.dropna(subset=["PF_Folge"]); okr = (v.PF_Folge > 1).mean() >= 0.7 and v.PF_Folge.mean() >= 1.10 and v.ueber_Zufall.mean() > 0.5
print(f"Folge-PF > 1 in {100*(v.PF_Folge > 1).mean():.0f} % der Halbjahre, Mittel {v.PF_Folge.mean():.2f}, ueber Zufall {100*v.ueber_Zufall.mean():.0f} % -> Regel {'TAUGT' if okr else 'taugt NICHT'}")
# heutige Auswahl
t0 = pd.Timestamp("2026-11-01"); heute = {}
for nm, s in VAR.items():
    lb = s[t0 - pd.DateOffset(months=48):t0 - pd.Timedelta(days=1)]
    if len(lb) < 60: continue
    segs = [lb[t0 - pd.DateOffset(months=48 - 12 * k):t0 - pd.DateOffset(months=36 - 12 * k) - pd.Timedelta(days=1)].values for k in range(4)]
    if all(len(x) > 0 and pf(x) > 1 for x in segs) and pf(lb.values) >= 1.15: heute[nm] = (pf(lb.values), len(lb), [round(pf(x), 2) for x in segs], pf(s[:t0 - pd.DateOffset(months=48)].values))
print(f"\nHeute (11/2022-10/2026) erfuellen {len(heute)} BTC-Varianten die Regel; Top 10:")
for nm, (p, n, sg, vor) in sorted(heute.items(), key=lambda x: -x[1][0])[:10]: print(f"  {nm:46s} PF 4 J. {p:.2f} ({n} Tr.), je Jahr {sg}, davor (2018-22) {vor:.2f}")
W.to_csv("nacht/r740_walkforward.csv", index=False)
# ---------- (a2) US-Vormittag-Fassungen je Jahr auf BTC und ETH (Signal 08:30 bzw. 09:30 -> 11:00, Handel 11:00-16:00, Stop 0 bzw. 0,5 ATR, 8 Bp)
m74 = m30["m74"]; m74["ZEITEN"] = [30600, 34200, 39600, 57600, 61200]
print("\n(a2) US-Vormittag-Fassungen je Jahr (8 Bp):")
for s in ("BTC", "ETH"):
    M = m74["markt"](s); T = M["T"]; a_ = T.a.values; atrv = T.ATRv.values; k1 = T.k39600.values; kx = T.k57600.values
    for start, k, st in ((30600, 1.5, 0.0), (30600, 1.0, 0.5), (34200, 1.0, 0.5), (34200, 1.5, 0.0)):
        k0 = T[f"k{start}"].values; lang = (M["tsr"](39600) - M["tsr"](start)) / 82800.0
        r = np.where((k0 > a_) & (k1 > k0), M["MC"][np.maximum(k1 - 1, 0)] - M["MO"][np.maximum(k0, 0)], np.nan)
        ok = (k1 > a_) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang)); i = np.flatnonzero(ok)
        d = np.sign(r[i]).astype(np.int64); net = M["handel"](k1[i].astype(np.int64), kx[i].astype(np.int64), d, atrv[i] * st, M["MO"], M["MH"], M["ML"]) / M["MO"][k1[i]] - M["KOST"]
        jahre(f"{s} Signal {start//3600:02d}:{start%3600//60:02d}-11:00 k{k} Stop {st}", np.column_stack([T.jahr.values[i], net]))
        print(f"      gesamt 2018-2026 PF {pf(net):.2f} ({len(net)} Trades)")
