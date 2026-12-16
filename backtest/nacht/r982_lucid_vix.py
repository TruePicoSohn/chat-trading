# r982: Lucid 50K - VIX-Sprung-Regel (kein Handel am Tag nach VIX > +10 %) fuer W4 (v6) und W0. Vorab nacht/r982_vorab.json.
# Basis: r973-Code unveraendert bis zu den Varianten. Aufruf: cd backtest && python3 nacht/r982_lucid_vix.py
import numpy as np, pandas as pd, numba
exec(open("nacht/r804a_kontext_analyse.py").read().rsplit('if __name__ == "__main__":', 1)[0])
s70 = open("nacht/r870_orb_weiter.py").read(); exec(s70[s70.index("@numba.njit(cache=True)\ndef walk"):s70.index("def weiter(")].replace("@numba.njit(cache=True)", "@numba.njit"))
LOG2 = []
def q(s=""): print(s, flush=True); LOG2.append(s)
D = vorbereiten(lade("daten/mnq_1m_db.parquet")); O_, H_, L_, C_, MI, TAG = (D[k] for k in ("O", "H", "L", "C", "MI", "TAG"))
jt = pd.Series(D["JAHR"], index=TAG).groupby(level=0).first()
kal = np.array(sorted(int(t) for t in np.unique(TAG[MI == 600]) if 2019 <= jt.get(t, 0) <= 2026))
T = kand(D, BASIS, False); T = T[T.tag.isin(kal)].reset_index(drop=True)
EP = pd.Timestamp("2000-01-01")
# Volumen fuer EFF aus der Parquet-Datei (Datum NY)
P = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "v", "o", "c"]); ny = pd.to_datetime(P.t.to_numpy(), unit="s").tz_localize("UTC").tz_convert("America/New_York").tz_localize(None)
mm = ny.hour * 60 + ny.minute; s5 = (mm >= 570) & (mm < 575); g5 = P[s5].groupby(ny[s5].normalize()).agg(v=("v", "sum"), o=("o", "first"), c=("c", "last"), n_=("v", "size")); g5 = g5[g5.n_ >= 4]
eff = (g5.c - g5.o).abs() / g5.v; effr = eff / eff.rolling(20, min_periods=15).mean().shift(1)
# ORB je Tag aus den Kern-Arrays
u, st = np.unique(TAG, return_index=True); en = np.r_[st[1:], len(TAG)]; sp = []; ers = []; Z = []
for tg, a, b in zip(u, st, en):
    ii = np.arange(a, b); r = ii[(MI[ii] >= 570) & (MI[ii] < 960)]
    if len(r) < 300: continue
    w = r[MI[r] < 575]; e5 = r[MI[r] == 575]; ex = r[MI[r] == 955]
    if len(w) >= 4 and len(e5) and len(ex) and MI[w[0]] == 570 and len(sp) >= 14:
        A = float(np.mean(sp[-14:])); body = C_[w[-1]] - O_[w[0]]; weg = abs(C_[w[0]] - O_[w[0]]) + np.abs(np.diff(C_[w])).sum(); er = abs(body) / weg if weg > 0 else np.nan
        rel = er / np.mean(ers[-20:]) if len(ers) >= 15 and np.isfinite(er) else np.nan
        if np.isfinite(er): ers.append(er)
        if abs(body) > 0.05 * A:
            d = 1 if body > 0 else -1; e = O_[e5[0]]; R = 0.1 * A
            x, _, _, _ = walk(O_, H_, L_, C_, e5[0], 1, d, e, e - d * R, e + d * 10 * R, ex[0])
            Z.append(dict(tag=int(tg), usd1=d * (x - e) * 2.0 - 3.5, er=rel, eff=effr.get(EP + pd.Timedelta(days=int(tg)), np.nan)))
    sp.append(H_[r].max() - L_[r].min())
OR = pd.DataFrame(Z).set_index("tag"); OR = OR[OR.index.isin(kal)]
q(f"r972 - MNQ 2019-2026: {len(kal)} Tage | Kern-Trades {len(T)} | ORB-Trades {len(OR)} (EFF bekannt {OR.eff.notna().mean():.0%}) | ORB $ je 1 MNQ: Summe {OR.usd1.sum():+,.0f}, PF {OR.usd1[OR.usd1 > 0].sum() / -OR.usd1[OR.usd1 < 0].sum():.2f}")
# Kern-A Vor-Eroeffnung
o900 = pd.Series(O_[MI == 540], index=TAG[MI == 540]).groupby(level=0).first()
isA = (T.bot == "A").to_numpy(); bestA = (np.sign(T.o930 - o900.reindex(T.tag).to_numpy()) == T.d).to_numpy()
qA = np.where(isA, np.where(bestA, 4.0, 2.0), 3.0)
kern0 = tagesreihe(T, kal)[0]; kern1 = tagesreihe(T, kal, qty=qA)[0]
def orb(n_ja, n_nein, flag, nur=False):
    f = OR[flag].fillna(False).astype(bool) if flag else pd.Series(True, index=OR.index)
    n = np.where(f, n_ja, 0 if nur else n_nein); return (OR.usd1 * n).groupby(level=0).sum().reindex(kal, fill_value=0.0)
OR["eff_b"] = OR.eff > 1; OR["er_b"] = OR.er > 1
qA2 = np.where(isA, np.where(bestA, 3.0, 1.0), 2.0)
k2 = tagesreihe(T, kal, qty=np.full(len(T), 2.0))[0]; k2a = tagesreihe(T, kal, qty=qA2)[0]
V = {"W0 Kern 3 MNQ (jetzt)": kern0, "W1 Kern 2 MNQ": k2, "W2 Kern 2 + ORB 1 nur EFF": k2 + orb(1, 0, "eff_b", True), "W3 Kern 2, A 3/1 Vor-Er.": k2a,
     "W4 W3 + ORB 1 nur EFF": k2a + orb(1, 0, "eff_b", True), "W5 Kern 2 + ORB 1 nur Pfad-Eff.": k2 + orb(1, 0, "er_b", True), "W6 Kern 3 + ORB 1 nur EFF": kern0 + orb(1, 0, "eff_b", True)}
F = pd.read_csv("daten/fred_VIXCLS.csv", index_col=0, parse_dates=True, na_values=".").iloc[:, 0].dropna()
spr = (F.pct_change() > 0.10).rename("spr").reset_index().rename(columns={"observation_date": "dt"})
dts = pd.DataFrame({"dt": [EP + pd.Timedelta(days=int(t)) for t in kal]})
flag = pd.merge_asof(dts, spr.sort_values("dt"), on="dt", allow_exact_matches=False).spr.fillna(False).astype(bool).to_numpy()
q(f"VIX-Sprung-Tage (Folgetag) in 2019-26: {flag.sum()} von {len(kal)} ({flag.mean():.1%})")
V = {"W0 Kern 3 MNQ (alt)": V["W0 Kern 3 MNQ (jetzt)"], "W0 ohne VIX-Sprung-Tage": V["W0 Kern 3 MNQ (jetzt)"].where(~flag, 0.0),
     "W4 v6": V["W4 W3 + ORB 1 nur EFF"], "W4 v6 ohne VIX-Sprung-Tage": V["W4 W3 + ORB 1 nur EFF"].where(~flag, 0.0)}
for nm, y in V.items(): q(f"  {nm:28s} Summe 2019-26 {y.sum():+10,.0f} $ | an Sprung-Tagen {y[flag].sum():+8,.0f} $ ({y[flag].mean():+.0f} $/Tag) vs sonst {y[~flag].mean():+.0f} $/Tag")
N = 10000; BLK = 10
def pfade(rng, y, n):
    st_ = rng.integers(0, len(y) - BLK, size=(N, n // BLK + 1)); return y[(st_[:, :, None] + np.arange(BLK)).reshape(N, -1)[:, :n]]
def lucid(y):
    rng = np.random.default_rng(982); y = np.maximum(y, -1500.0)                      # gleiche Bloecke fuer jede Variante
    E = np.minimum(pfade(rng, y, 120), 1150).cumsum(1); peak = np.maximum.accumulate(np.maximum(E, 0), 1); gr = np.minimum(peak, 2000) - 2000
    ok = E >= 3000; tot = E <= gr; t_ok = np.where(ok.any(1), ok.argmax(1), 999); t_tot = np.where(tot.any(1), tot.argmax(1), 999); best = (t_ok < t_tot) & (t_ok < 999)
    F_ = pfade(rng, y, 252).cumsum(1); pk = np.maximum.accumulate(np.maximum(F_, 0), 1); grf = np.minimum(pk, 2100) - 2000; weg = (F_ <= grf).any(1)
    return best.mean(), np.median(t_ok[best]) + 1 if best.any() else np.nan, np.median(F_[:, -1]), weg.mean()
ERG = {}
for zeit, (j0, j1) in (("2019-26", (2019, 2026)), ("2019-22", (2019, 2022)), ("2023-26", (2023, 2026))):
    m = np.array([j0 <= jt.get(t, 0) <= j1 for t in kal]); q(f"\n{zeit}:")
    for nm, y in V.items():
        b, tage, jahr, weg = lucid(y.to_numpy()[m]); ERG[(zeit, nm)] = (b, weg, jahr)
        q(f"  {nm:28s} | Eval bestanden {b:4.0%} (Median {tage:4.0f} Tage) | finanziert: Jahr Median {jahr:+8,.0f} $, Konto weg im Jahr {weg:4.0%}")
for basis, neu_ in (("W0 Kern 3 MNQ (alt)", "W0 ohne VIX-Sprung-Tage"), ("W4 v6", "W4 v6 ohne VIX-Sprung-Tage")):
    ok = all(ERG[(z, neu_)][0] > ERG[(z, basis)][0] and ERG[(z, neu_)][1] < ERG[(z, basis)][1] for z in ("2019-26", "2019-22", "2023-26"))
    q(f"\n  {neu_}: {'BESTANDEN' if ok else 'nicht bestanden'} (Eval hoeher UND Konto-weg niedriger in allen drei Zeitraeumen)")
open("nacht/r982_log.txt", "w").write("\n".join(LOG2) + "\n")
# Nachtrag (Beschreibung, keine Hypothese): je Jahr Ergebnis W4 an VIX-Sprung-Folgetagen
y4 = V["W4 v6"]; jj = np.array([jt.get(t, 0) for t in kal])
zeilen = [f"{j}: {int(flag[jj == j].sum()):2d} Tage {y4[(jj == j) & flag].sum():+7,.0f} $ ({y4[(jj == j) & flag].mean():+5.0f}/Tag, sonst {y4[(jj == j) & ~flag].mean():+4.0f})" for j in range(2019, 2027)]
q("\nW4 je Jahr an Sprung-Folgetagen:\n  " + "\n  ".join(zeilen)); open("nacht/r982_log.txt", "w").write("\n".join(LOG2) + "\n")
