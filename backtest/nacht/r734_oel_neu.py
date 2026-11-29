# r734 (Vorab nacht/r734_vorab.json, Commit df0e35d): Oel taeglich - neue Familien neben Trend+Carry. Rahmen und Daten wie r712.
import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
m = {"__name__": "modul"}; exec(open("nacht/r712_oel_tag.py").read().split('\nif __name__ == "__main__":')[0], m)
F = m["lade_futures"](); pnl, roll = m["tagesergebnis"](F); datum = pd.DatetimeIndex(F.datum); n = len(F)
preis = np.nancumsum(np.nan_to_num(pnl)); sig60 = pd.Series(pnl).rolling(60, min_periods=40).std().to_numpy(); sig20 = pd.Series(pnl).rolling(20, min_periods=15).std().to_numpy()
carry = (F.c1.values - F.c2.values) / F.c1.values
def halten(sig_dir, H):
    pos = np.zeros(n)
    for t in np.flatnonzero(sig_dir != 0): pos[t:t + H] = sig_dir[t]
    return pos
V = {}
r = np.nan_to_num(pnl / np.r_[np.nan, sig20[:-1]])
for k in (2.0, 2.5, 3.0):
    ext = np.where(np.abs(r) > k, np.sign(r), 0.0)
    for H in (1, 3, 5):
        V[("O1 Extremtage", f"Umkehr k {k} halten {H}")] = halten(-ext, H); V[("O1 Extremtage", f"Fortsetzung k {k} halten {H}")] = halten(ext, H)
for W in (10, 20, 40):
    d = np.nan_to_num(np.sign(carry - np.r_[np.full(W, np.nan), carry[:-W]]))
    for H in (5, 20):
        pos = np.zeros(n)
        for t in range(0, n, H): pos[t:t + H] = d[t]
        V[("O2 Kurvenwechsel", f"Aenderung {W} T, alle {H} T")] = pos
cm = pd.Series(carry).rolling(250, min_periods=200).mean().to_numpy(); cs = pd.Series(carry).rolling(250, min_periods=200).std().to_numpy(); z = np.nan_to_num((carry - cm) / cs)
for thr in (1.5, 2.0):
    e = np.where(z > thr, 1.0, np.where(z < -thr, -1.0, 0.0))
    V[("O3 Kurvenextrem", f"mit |z| > {thr}")] = halten(e, 20); V[("O3 Kurvenextrem", f"gegen |z| > {thr}")] = halten(-e, 20)
tc = np.nan_to_num(np.sign(preis - np.r_[np.full(60, np.nan), preis[:-60]])); cc = np.sign(np.nan_to_num(F.c1.values - F.c2.values)); basis = np.where(tc == cc, tc, 0.0)
V[("O4 Vol-gesteuert", "Trend 60 + Carry, Groesse 1/Std(20)")] = basis * np.nan_to_num(np.clip(sig60 / sig20, 0.5, 2.0), nan=1.0)
wt_folge = np.r_[datum.weekday[1:], -1]
for w, nm in enumerate(("Mo", "Di", "Mi", "Do", "Fr")):
    V[("O5 Wochentag", f"{nm} long")] = (wt_folge == w).astype(float); V[("O5 Wochentag", f"{nm} short")] = -(wt_folge == w).astype(float)
def bewerte(pos):
    rr = m["ergebnis"](pos, pnl, roll.astype(float), sig60); d = m["kennz"](rr, datum, *m["DEV"], m["BL_DEV"]); t = m["kennz"](rr, datum, *m["TEST"], m["BL_TEST"]); return d, t
def rob(d, t): return d["Sharpe"] >= 0.3 and t["Sharpe"] >= 0.3 and t["Bloecke_plus"] >= 2
rows = []
for (fam, nm), pos in V.items():
    d, t = bewerte(pos); rows.append(dict(Familie=fam, Variante=nm, Sharpe_Dev=d["Sharpe"], Sharpe_Test=t["Sharpe"], Bloecke_Test=t["Bloecke_plus"], Jahre_Test=t["Jahre_plus"],
                                       Jahr_R_Test=t["Jahr_R"], Zeit_im_Markt=f"{100*np.mean(pos != 0):.0f} %", robust=rob(d, t)))
T = pd.DataFrame(rows); pd.set_option("display.width", 220); pd.set_option("display.max_rows", 80); print(T.to_string(index=False))
rng = np.random.default_rng(734)
print("\nFAMILIEN gegen 100 zirkulaere Verschiebungen (robust = Dev UND Test):")
for fam in [f for f in T.Familie.unique() if f != "O4 Vol-gesteuert"]:
    keys = [k for k in V if k[0] == fam]; echt = int(T[T.Familie == fam].robust.sum()); zz = []
    for _ in range(100):
        sh = int(rng.integers(250, n - 250)); zz.append(sum(rob(*bewerte(np.roll(V[k], sh))) for k in keys))
    zz = np.array(zz); ok = echt >= max(2 * np.median(zz), np.quantile(zz, 0.95)) and echt >= len(keys) / 3 and echt > 0
    print(f"  {fam:18s}: echt {echt}/{len(keys)} | verschoben Median {np.median(zz):.0f}, 95 % {np.quantile(zz, .95):.0f} -> {'BESTEHT' if ok else 'besteht NICHT'}", flush=True)
o4 = T[T.Familie == "O4 Vol-gesteuert"].iloc[0]; d0, t0 = bewerte(basis)
print(f"\nO4: Vol-gesteuert Test-Sharpe {o4.Sharpe_Test} vs. r712-Auswahl {t0['Sharpe']} (Dev {o4.Sharpe_Dev} vs {d0['Sharpe']}) -> {'BESTEHT' if o4.Sharpe_Test > t0['Sharpe'] else 'besteht NICHT'}")
T.to_csv("nacht/r734_varianten.csv", index=False)
