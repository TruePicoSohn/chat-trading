# r979: Big-Trade-ORB zu allen Sitzungs-Eroeffnungen (Globex, Asien, London, NY, COMEX) + Stop S3 unter dem Big Trade.
# Vorab nacht/r979_vorab.json (Commits f387114, b41e6dd). Kerzen/Pfad wie r978. Aufruf: cd backtest && python3 nacht/r979_bigtrade_sitzungen.py
import sys, glob, collections, numpy as np, pandas as pd
from scipy.stats import ttest_ind, ttest_1samp
sys.path.insert(0, "/home/user/btc"); from lesen import lies
src = open("nacht/r978_bigtrade_orb.py").read(); exec(src[src.index("def kerzen("):src.index("def handel(")])   # kerzen(), lauf() unveraendert
LOG = []
def q(s=""): print(s, flush=True); LOG.append(s)
NS = 10**9; N = 390; RB = 15; AUS = (150, 385); FL = ("P99", "P999", "C2")
pf = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)

def filter_fn(o, a, hist):
    """o = (t, seite, groesse, pmin, pmax) der Aggressor-Orders. Schwellen aus den letzten 20 Tagen dieses Fensters."""
    k = (o[0] - a) // (60 * NS); m = (k >= 0) & (k < N)
    dm = np.bincount(k[m].astype(int), weights=(o[1] * o[2])[m], minlength=N); s2 = dm + np.r_[0.0, dm[:-1]]
    ok = len(hist) == 20
    if ok:
        gr = np.concatenate([h[0] for h in hist]); p99, p999 = np.percentile(gr, [99, 99.9]); c2 = np.percentile(np.concatenate([h[1] for h in hist]), 99)
    def fl(kb, d):
        w = np.flatnonzero((o[0] >= a + (kb - 1) * 60 * NS) & (o[0] < a + (kb + 1) * 60 * NS) & (o[1] == d))
        ext = lambda i: o[3][i] if d == 1 else o[4][i]                       # tiefster (long) / hoechster (short) Fuellpreis der Order
        r = {}
        for nm, sch in (("P99", p99), ("P999", p999)):
            ii = w[o[2][w] > sch]; r[nm] = len(ii) > 0; r[nm + "_sl"] = ext(ii[-1]) if len(ii) else np.nan
        r["C2"] = bool(d * s2[kb] > c2); r["C2_sl"] = ext(w[np.argmax(o[2][w])]) if (r["C2"] and len(w)) else np.nan
        return r
    return ok, fl, (o[2], np.abs(s2[1:]))

def handel(O, H, L, C, fl, kost, tick):
    if np.isnan(H[:RB]).sum() > RB // 5: return []
    RH, RL = np.nanmax(H[:RB]), np.nanmin(L[:RB])
    if not RH > RL: return []
    for kb in range(RB, AUS[0]):
        if np.isnan(C[kb]): continue
        d = 1 if C[kb] > RH else (-1 if C[kb] < RL else 0)
        if d == 0: continue
        out = []; k0 = kb + 1
        while k0 < N and np.isnan(O[k0]): k0 += 1
        if k0 >= AUS[1]: return out
        big = fl(kb, d); flags = {f: big[f] for f in FL}; e = O[k0]
        stops = [("S1", RL if d == 1 else RH, True), ("S2", (RH + RL) / 2, True)] + [(f"S3 {f}", big[f + "_sl"] - d * tick, big[f]) for f in FL]
        for snm, sl, gilt in stops:
            if not gilt or not np.isfinite(sl): continue
            R = d * (e - sl)
            if R < tick / 2: continue                                          # Gleitkomma-Rest (~1e-13 bei Gold) = kein Risiko -> kein Trade
            x = lauf(O, H, L, C, k0, d, e, sl, e + d * 2 * R, AUS[1])
            out.append(dict(art=f"ORB {snm}", r=(d * (x - e) - kost) / R, **flags))
        for kr in range(kb + 1, min(kb + 4, AUS[1])):                          # Umkehr bei Absorption wie r978
            if np.isnan(C[kr]): continue
            if (d == 1 and C[kr] < RH) or (d == -1 and C[kr] > RL):
                k1 = kr + 1
                while k1 < N and np.isnan(O[k1]): k1 += 1
                if k1 >= AUS[1]: break
                ext = np.nanmax(H[kb:kr + 1]) if d == 1 else np.nanmin(L[kb:kr + 1]); sl = ext + d * tick; e2 = O[k1]; R = d * (sl - e2)
                if R >= tick / 2:
                    x = lauf(O, H, L, C, k1, -d, e2, sl, e2 - d * 2 * R, AUS[1])
                    out.append(dict(art="Umkehr", r=(-d * (x - e2) - kost) / R, **flags))
                break
        return out
    return []

def auswerten(name, Z, s12):
    Z = pd.DataFrame(Z); H = []
    if Z.empty: q(f"\n{name}: keine Trades"); return H
    Z["haelfte"] = np.where(Z.nr < Z.nr.median(), 1, 2)
    b1, b2 = Z[Z.art == "ORB S1"].r, Z[Z.art == "ORB S2"].r
    q(f"\n{name}: {Z.nr.nunique()} Ausbruchstage | ohne Filter: S1 PF {pf(b1.values):.2f} ({b1.mean():+.3f} R), S2 PF {pf(b2.values):.2f} ({b2.mean():+.3f} R)")
    for fl in FL:
        zeile = []
        if s12:
            for art in ("ORB S1", "ORB S2"):
                X = Z[Z.art == art]; bb = X[fl].astype(bool); b, n = X[bb].r, X[~bb].r
                p = ttest_ind(b, n, equal_var=False, alternative="greater").pvalue if len(b) > 2 and len(n) > 2 else 1.0
                hl = [X[(X.haelfte == h) & bb].r.mean() - X[(X.haelfte == h) & ~bb].r.mean() for h in (1, 2)]
                zeile.append(f"{art[-2:]} mit {len(b)} ({len(b) / max(len(X), 1):.0%}) PF {pf(b.values):.2f} {b.mean():+.2f} vs ohne {n.mean():+.2f} p {p:.2f}")
                H.append(dict(k=f"{name} {fl} {art}", p=p, ok=bool(p < 0.05 and np.nanmin(hl) > 0 and pf(b.values) > 1.1)))
            X = Z[Z.art == "Umkehr"]; b = X[X[fl].astype(bool)].r
            p = ttest_1samp(b, 0, alternative="greater").pvalue if len(b) > 2 else 1.0
            hl = [X[(X.haelfte == h) & X[fl].astype(bool)].r.mean() for h in (1, 2)]
            zeile.append(f"Umkehr n {len(b)} PF {pf(b.values):.2f} {b.mean():+.2f} p {p:.2f}")
            H.append(dict(k=f"{name} {fl} Umkehr", p=p, ok=bool(p < 0.05 and np.nanmin(hl) > 0 and pf(b.values) > 1.1)))
        X = Z[Z.art == f"ORB S3 {fl}"]; b = X.r
        p = ttest_1samp(b, 0, alternative="greater").pvalue if len(b) > 2 else 1.0
        hl = [X[X.haelfte == h].r.mean() for h in (1, 2)]
        zeile.append(f"S3 unter Big n {len(b)} PF {pf(b.values):.2f} {b.mean():+.2f} R p {p:.2f} Haelften {hl[0]:+.2f}/{hl[1]:+.2f}")
        H.append(dict(k=f"{name} {fl} ORB S3", p=p, ok=bool(p < 0.05 and np.nanmin(hl) > 0 and pf(b.values) > 1.1)))
        q(f"  {fl:4s} | " + " | ".join(zeile))
    return H

class Lader:
    def __init__(self, muster, ns_faktor):
        self.dat = {f[-18:-8]: f for f in sorted(glob.glob(muster))}; self.c = {}; self.f = ns_faktor
    def tag(self, ds):
        if ds not in self.c:
            if len(self.c) > 3: self.c.pop(next(iter(self.c)))
            x = lies(self.dat[ds]) if ds in self.dat else None
            if x is not None and self.f != 1: x["t"] = x.t.astype(np.int64) * self.f
            self.c[ds] = x
        return self.c[ds]
    def fenster(self, a, b):
        tage = pd.date_range(pd.Timestamp(a, unit="ns").normalize(), pd.Timestamp(b, unit="ns").normalize(), freq="D").strftime("%Y-%m-%d")
        teile = [self.tag(x) for x in tage]
        if any(x is None for x in teile): return None
        G = pd.concat(teile, ignore_index=True); return G[(G.t >= a) & (G.t < b)]

SITZ = {"Globex": ("America/New_York", 18, 0, {6, 0, 1, 2, 3}), "Asien": ("Asia/Tokyo", 9, 0, {0, 1, 2, 3, 4}), "London": ("Europe/London", 8, 0, {0, 1, 2, 3, 4}),
        "NY": ("America/New_York", 9, 30, {0, 1, 2, 3, 4}), "COMEX": ("America/New_York", 8, 20, {0, 1, 2, 3, 4})}
MARKT = {"MNQ": ("/home/user/btc/databento/MNQ_trades/20*/*.parquet", 1, ("Globex", "Asien", "London", "NY"), 1.75, 0.25, 30000),
         "Gold": ("/home/user/btc/binance/XAUUSDT_perp_ticks/*.parquet", 10**6, ("Globex", "Asien", "London", "NY", "COMEX"), 0.35, 0.01, 1000)}
WAHL = [x for x in sys.argv[1:] if x in MARKT] or list(MARKT)
HYP = []
for mk, (muster, fak, sitz, kost, tick, minimum) in [(k, MARKT[k]) for k in WAHL]:
    ld = Lader(muster, fak); ds = sorted(ld.dat); Z = {s: [] for s in sitz}; hist = {s: collections.deque(maxlen=20) for s in sitz}; nr = {s: 0 for s in sitz}
    q(f"r979 - {mk}: {ds[0]} - {ds[-1]} ({len(ds)} Tagesdateien)")
    for tag in pd.date_range(pd.Timestamp(ds[0]) + pd.Timedelta(days=1), pd.Timestamp(ds[-1]) - pd.Timedelta(days=1), freq="D"):
        for s in sitz:
            tz, hh, mm, wt = SITZ[s]
            if tag.dayofweek not in wt: continue
            a = (tag + pd.Timedelta(hours=hh, minutes=mm)).tz_localize(tz).tz_convert("UTC").value; b = a + N * 60 * NS
            G = ld.fenster(a, b)
            if G is None or len(G) < minimum: continue
            if "inst" in G: G = G[G.inst == G.groupby("inst")["size"].sum().idxmax()]
            G = G.sort_values("t", kind="stable")
            O, H, L, C = kerzen(G.t.to_numpy(), G.price.to_numpy().astype(float), a, N)
            G = G[G.side.isin(["B", "A"])]
            g = G.groupby(["t", "side"], sort=False).agg(q_=("size", "sum"), pmin=("price", "min"), pmax=("price", "max")).reset_index()
            o = (g.t.to_numpy(), np.where(g.side.to_numpy() == "B", 1, -1), g.q_.to_numpy().astype(float), g.pmin.to_numpy(), g.pmax.to_numpy())
            ok, fl, h = filter_fn(o, a, hist[s])
            if ok:
                for x in handel(O, H, L, C, fl, kost, tick): Z[s].append(dict(nr=nr[s], **x))
                nr[s] += 1
            hist[s].append(h)
    for s in sitz: HYP += auswerten(f"{mk} {s}", Z[s], not (mk == "MNQ" and s == "NY"))
H = pd.DataFrame(HYP).sort_values("p").reset_index(drop=True); m = len(H)
H["bh"] = H.p <= 0.10 * (np.arange(m) + 1) / m; H["bh"] = H.bh[::-1].cummax()[::-1]; H["best"] = H.ok & H.bh
q(f"\n{m} Hypothesen | Kriterien erfuellt: {int(H.ok.sum())} | BESTANDEN (mit BH): {int(H.best.sum())}")
for r in H.head(12).itertuples(): q(f"  {r.k:30s} p {r.p:.4f} | {'Kriterien ok' if r.ok else '-'} {'BH' if r.bh else '-'} -> {'BESTANDEN' if r.best else 'nicht'}")
open("nacht/r979_log.txt" if len(WAHL) == len(MARKT) else f"nacht/r979_log_{'_'.join(WAHL)}_korr.txt", "w").write("\n".join(LOG) + "\n")
