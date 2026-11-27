# r671: Vorab nacht/r671_vorab.json (Commit ff51c63). BTC-Zeitstruktur wie Gold-GNF: B Fenster->Fenster (1.980) + W Wochenende (36, Replik).
# Daten: Binance BTCUSDT 1-Min 2017-11..2026-10 (= Tick-Minutenkerzen, geprueft). Handelstag 18:00 -> 17:00 NY, Werktags-Sitzungen. Kosten 0,08 % je Trade.
import sys, glob, zipfile, itertools, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba
s50 = open("nacht/r650_nacht_ny_pruefung.py").read(); exec(s50[s50.index("@numba.njit"):s50.rindex('if __name__ == "__main__":')])   # handel, tagestabelle
pf_ = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-12) if len(x) else np.nan
tsr_ = lambda sek: (sek - 18 * 3600) % 86400
def rma(x, n): return pd.Series(x).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; return rma(np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc))), n)
BLOECKE = [("2018-19", 2018, 2019), ("2020-21", 2020, 2021), ("2022", 2022, 2022), ("2023-24", 2023, 2024), ("2025-26", 2025, 2026)]
blk = lambda jahr, x: [float(x[(jahr >= j0) & (jahr <= j1)].sum()) for _, j0, j1 in BLOECKE]
KOST = 0.0008; KOST_INFO = 0.0004; NPL = 50
TB = [None, 72000, 0, 10800, 21600, 30600, 34200, 39600, 48600, 57600, 61200]
nm_ = lambda s: "18:00" if s is None else f"{s // 3600:02d}:{s % 3600 // 60:02d}"
tsr = lambda s: 0 if s is None else (s - 64800) % 86400

# ---------------- Daten
teile = []
for f in sorted(glob.glob("/home/user/btc/binance/BTCUSDT_1m_klines/BTCUSDT-1m-*.zip")):
    if f[-11:-4] < "2017-11": continue
    z = zipfile.ZipFile(f); k = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4])
    t = k[0].to_numpy(np.int64); t = np.where(t > 10**14, t // 1000, t) // 1000; teile.append(np.column_stack([t, k[1], k[2], k[3], k[4]]))
X = np.concatenate(teile); X = X[np.argsort(X[:, 0], kind="mergesort")]; X = X[np.r_[True, np.diff(X[:, 0]) > 0]]
t = X[:, 0].astype(np.int64); MO, MH, ML, MC = (np.ascontiguousarray(X[:, i]) for i in (1, 2, 3, 4))
ny = pd.to_datetime(t, unit="s", utc=True).tz_convert("America/New_York"); sod = (ny.hour * 3600 + ny.minute * 60 + ny.second).to_numpy()
TSR = (sod - 64800) % 86400
DAYR = ((ny + pd.Timedelta(hours=6)).tz_localize(None).normalize() - pd.Timestamp("2000-01-01")).days.to_numpy().astype(np.int64)
d0 = DAYR.min(); DAYR -= d0; nd = int(DAYR.max()) + 1; TAGD = pd.to_datetime(np.arange(nd) + d0, unit="D", origin="2000-01-01")
WT_TAG, JAHR_TAG = TAGD.weekday.to_numpy(), TAGD.year.to_numpy()
ds = np.r_[0, np.flatnonzero(np.diff(DAYR)) + 1]; de = np.r_[ds[1:], len(DAYR)]

def bewertung(net, jahr, Lsel, Ssel, rng):
    bl = blk(jahr, net); p = pf_(net)
    plc = np.array([pf_(np.where(rng.random(len(net)) < 0.5, Lsel, Ssel)) for _ in range(NPL)]); p95 = float(np.quantile(plc, 0.95))
    cn = np.where(rng.random(len(net)) < 0.5, Lsel, Ssel); cbl = blk(jahr, cn)
    return dict(N=len(net), PF=round(p, 3), Bl_pos=sum(b > 0 for b in bl), Bl_pct=[round(100 * b, 1) for b in bl], P95=round(p95, 3),
                robust=bool(len(net) >= 100 and p >= 1.15 and sum(b > 0 for b in bl) >= 4 and p > p95),
                muenze=bool(len(net) >= 100 and pf_(cn) >= 1.15 and sum(b > 0 for b in cbl) >= 4 and pf_(cn) > p95),
                min_bl_pf=round(min(pf_(net[(jahr >= j0) & (jahr <= j1)]) for _, j0, j1 in BLOECKE), 3), summe_pct=round(100 * net.sum(), 1))

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 200)
    zeiten = sorted({s for s in TB if s is not None and s != 61200}, key=lambda s: (s - 64800) % 86400) + [61200]
    T = tagestabelle(ds, de, DAYR, TSR, MO, MH, ML, MC, zeiten)          # ATR ueber ALLE Tage (BTC handelt immer)
    T["jahr"] = JAHR_TAG[T.d.values]; T["wt"] = WT_TAG[T.d.values]
    T = T[T.jahr >= 2018].reset_index(drop=True)
    print(f"BTC 1-Min: {len(t):,} Kerzen {pd.to_datetime(t[0], unit='s').date()} .. {pd.to_datetime(t[-1], unit='s').date()}; Handelstage gesamt {len(T)}, Werktage {(T.wt < 5).sum()}", flush=True)
    a = T.a.values; atrv = T.ATRv.values; jahr = T.jahr.values; werk = T.wt.values < 5; nT = len(T); rng = np.random.default_rng(671)
    kcol = lambda s: a if s is None else T[f"k{s}"].values
    LS = {}
    def ls(e_s, x_s, st, kost=KOST):
        key = (e_s, x_s, st, kost)
        if key not in LS:
            e = kcol(e_s).astype(np.int64); x = kcol(x_s).astype(np.int64); ok = ((e >= a) if e_s is None else (e > a)) & (x > e) & np.isfinite(atrv) & werk; i = np.flatnonzero(ok)
            sa = np.nan_to_num(atrv) * st; L = np.full(nT, np.nan); S = np.full(nT, np.nan)
            L[i] = handel(e[i], x[i], np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - kost
            S[i] = handel(e[i], x[i], -np.ones(len(i), np.int64), sa[i], MO, MH, ML) / MO[e[i]] - kost
            LS[key] = (L, S, ok)
        return LS[key]
    # ---------------- B
    zB = []; SEL = {}
    for i_, j_, l_ in itertools.combinations(range(len(TB)), 3):
        s0, s1, x = TB[i_], TB[j_], TB[l_]; lang = (tsr(s1) - tsr(s0)) / 82800.0; k0, k1 = kcol(s0), kcol(s1)
        r = np.where((k0 >= a) & (k1 > k0), MC[np.maximum(k1 - 1, 0)] - MO[np.maximum(k0, 0)], np.nan)
        for st in (0.0, 0.5):
            L, S, ok = ls(s1, x, st)
            for k in (0.5, 1.0, 1.5):
                sel = ok & np.isfinite(r) & (np.abs(r) > k * atrv * np.sqrt(lang))
                if sel.sum() < 20: continue
                for rich, sg in (("mit", 1), ("gegen", -1)):
                    net = np.where(sg * r[sel] > 0, L[sel], S[sel]); B_ = bewertung(net, jahr[sel], L[sel], S[sel], rng)
                    nm = f"{nm_(s0)}-{nm_(s1)} -> {nm_(s1)}-{nm_(x)} {rich} k{k} st{st}"; SEL[nm] = (sel, sg * np.sign(r), s1, x, st)
                    zB.append(dict(Signal=f"{nm_(s0)}-{nm_(s1)}", Handel=f"{nm_(s1)}-{nm_(x)}", Richtung=rich, k=k, Stop=st, **B_, je_Jahr=round(len(net) / 8.8, 1), Name=nm))
    B = pd.DataFrame(zB); B.to_csv("nacht/r671_btc_B.csv", index=False)
    print(f"\nB Fenster->Fenster: {len(B)} Varianten, robust {B.robust.sum()} ({100 * B.robust.mean():.1f} %), Muenze {100 * B.muenze.mean():.1f} %")
    for dim in ("Richtung", "k", "Stop"):
        G = B.groupby(dim).agg(rob=("robust", "mean"), pf=("PF", "median")); print(f"  je {dim}: " + " | ".join(f"{i}: {100 * r.rob:.1f} % (PF {r.pf:.2f})" for i, r in G.iterrows()))
    print("  Robust-Anteil je Handelsfenster (%):", (100 * B.groupby("Handel").robust.mean()).round(0).sort_values(ascending=False).head(12).to_dict())
    print("  Robust-Anteil je Signalfenster (%):", (100 * B.groupby("Signal").robust.mean()).round(0).sort_values(ascending=False).head(12).to_dict())
    rB, cB = B.robust.mean(), B.muenze.mean(); traegtB = rB >= max(2 * cB, 0.05)
    print(f"FAMILIE B: robust {100 * rB:.1f} % vs. Muenze {100 * cB:.1f} % -> {'TRAEGT' if traegtB else 'traegt nicht'}")
    print("\n  beste 25 robuste nach kleinstem Block-PF:"); print(B[B.robust].sort_values("min_bl_pf", ascending=False).head(25).drop(columns=["Name"]).to_string(index=False), flush=True)
    # ---------------- W Wochenende (Replik)
    pos = {int(d): n for n, d in enumerate(T.d.values)}; zW = []
    mo = np.flatnonzero(T.wt.values == 0); fr = np.array([pos.get(int(T.d.values[m]) - 3, -1) for m in mo]); okw = fr >= 0; mo, fr = mo[okw], fr[okw]
    kfr = T.k57600.values[fr]; am = a[mo]; rW = np.where((kfr > a[fr]) & (am > kfr), MC[am - 1] - MO[np.maximum(kfr, 0)], np.nan); atrW = atrv[mo]
    for xs, xn in ((10800, "Mo 03:00"), (34200, "Mo 09:30"), (57600, "Mo 16:00")):
        for st in (0.0, 0.5):
            L, S, ok = ls(None, xs, st); Lm, Sm, okm = L[mo], S[mo], ok[mo]
            for k in (0.5, 1.0, 1.5):
                sel = okm & np.isfinite(rW) & np.isfinite(atrW) & (np.abs(rW) > k * atrW * np.sqrt(50 / 23))
                if sel.sum() < 20: continue
                for rich, sg in (("mit", 1), ("gegen", -1)):
                    net = np.where(sg * rW[sel] > 0, Lm[sel], Sm[sel]); W_ = bewertung(net, jahr[mo][sel], Lm[sel], Sm[sel], rng)
                    zW.append(dict(Handel=f"So 18:00 -> {xn}", Richtung=rich, k=k, Stop=st, **W_, je_Jahr=round(len(net) / 8.8, 1)))
    W = pd.DataFrame(zW); W.to_csv("nacht/r671_btc_W.csv", index=False)
    print(f"\nW Wochenende (Replik r555): {len(W)} Varianten, robust {W.robust.sum()} ({100 * W.robust.mean():.1f} %), Muenze {100 * W.muenze.mean():.1f} %")
    print(W.sort_values("min_bl_pf", ascending=False).head(12).to_string(index=False))
    # ---------------- Kandidaten (B robust, Familie traegt, >= 10/Jahr) + Info
    kand = B[B.robust & (B.je_Jahr >= 10)].sort_values("min_bl_pf", ascending=False)
    print(f"\nKANDIDATEN B: Familie traegt = {traegtB} -> {'Kandidaten' if traegtB else 'NUR INFO (Familie traegt nicht, kein Kandidat)'}; robust mit >= 10/Jahr: {len(kand)}")
    for _, z in kand.head(8).iterrows():
        sel, rich, s1, x, st = SEL[z.Name]; L, S, ok = ls(s1, x, st); Li, Si, _ = ls(s1, x, st, KOST_INFO)
        net = np.where(rich[sel] > 0, L[sel], S[sel]); net4 = np.where(rich[sel] > 0, Li[sel], Si[sel]); lg = rich[sel] > 0
        jj = pd.Series(net).groupby(jahr[sel]).sum()
        print(f"  {z.Name}: N {len(net)}, PF {pf_(net):.2f} (Kosten 0,04 %: {pf_(net4):.2f}), Long {lg.sum()} PF {pf_(net[lg]):.2f} / Short {(~lg).sum()} PF {pf_(net[~lg]):.2f}, "
              f"Jahre plus {int((jj > 0).sum())}/{len(jj)}, Summe {100 * net.sum():.0f} %, je Trade {10000 * net.mean():.1f} Bp")
