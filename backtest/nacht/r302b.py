# Runde 302b: ~100 FILTER je Markt auf die besten Strategien: MNQ-Sitzungsplan (r240-Trades) und BTC-Ichimoku 1D (L/S, r301).
# Filter = "Trade nur nehmen, wenn Bedingung" (nur Wissen vor dem Einstieg). Verbessert = PF in ALLEN drei Zeitraeumen hoeher als ohne Filter und >= 40 % der Trades bleiben.
# Kontrolle: 300 Zufallsfilter mit gleichem Anteil behaltener Trades -> wie oft "verbessert" der Zufall?
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, markt, talib
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
zper = lambda s: np.where(s < "2024", 0, np.where(s < "2026", 1, 2))
FOMC = set(open("nacht/r297.py").read().split('FOMC = set("""')[1].split('"""')[0].split())
def auswerten(name, TR, FIL, rng):
    p = zper(TR.dt.to_numpy()); u = TR.usd.to_numpy(); base = [pf(u[p == k]) for k in range(3)]
    print(f"\n######## {name}: {len(TR)} Trades | ohne Filter PF {base[0]:.2f} / {base[1]:.2f} / {base[2]:.2f} | Summe {u.sum():+,.0f}")
    rows = []
    for fn, m in FIL.items():
        m = np.asarray(m, bool)
        if m.mean() < 0.4 or m.mean() > 0.97: continue
        q = [pf(u[(p == k) & m]) for k in range(3)]
        rows.append(dict(Filter=fn, behalten=round(m.mean(), 2), PF_L=round(q[0], 2), PF_P=round(q[1], 2), PF_T=round(q[2], 2), Summe=round(u[m].sum()),
                         verbessert=all(q[k] > base[k] for k in range(3))))
    X = pd.DataFrame(rows); zuf = []
    for _ in range(300):
        fr = rng.uniform(0.4, 0.97); m = rng.random(len(u)) < fr; q = [pf(u[(p == k) & m]) for k in range(3)]; zuf.append(all(q[k] > base[k] for k in range(3)))
    print(f"  Filter getestet: {len(X)} | 'verbessert' (alle 3 Zeitraeume): {X.verbessert.mean():.0%} | Zufallsfilter: {np.mean(zuf):.0%}")
    print(X[X.verbessert].sort_values("PF_T", ascending=False).head(20).to_string(index=False))
    return X
rng = np.random.default_rng(4)
# ---------------- MNQ: Sitzungsplan-Trades
exec(open("nacht/r275.py").read().split("for fen in (5, 15, 30):")[0])
TR = TR.reset_index(drop=True); TR["dt"] = TR.dt.astype(str)
d = markt.lade("MNQ").reset_index(drop=True); ts = pd.to_datetime(d.t, unit="s", utc=True).dt.tz_convert("America/New_York"); d["dt"] = ts.dt.strftime("%Y-%m-%d"); d["nm"] = ts.dt.hour * 60 + ts.dt.minute
r = d[(d.nm >= 570) & (d.nm < 960)].groupby("dt").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"))
on = d[(d.nm >= 1080) | (d.nm < 570)].groupby("dt").agg(oh=("h", "max"), ol=("l", "min"))
r = r.join(on); r["rng"] = r.h - r.l; r["ret"] = r.c / r.o - 1; r["atr"] = r.rng.rolling(14).mean()
V = pd.DataFrame(index=r.index)        # Werte des VORTAGES bzw. vor 09:30 bekannt
V["vrng_q"] = (r.rng / r.atr).shift(1); V["vret"] = r.ret.shift(1); V["gap"] = ((r.o - r.c.shift(1)) / r.atr.shift(1)); V["onr"] = ((r.oh - r.ol) / r.atr.shift(1))
V["atr_reg"] = (r.atr / r.atr.rolling(250, min_periods=60).median()).shift(1); V["sma20"] = np.sign(r.c - r.c.rolling(20).mean()).shift(1); V["sma50"] = np.sign(r.c - r.c.rolling(50).mean()).shift(1)
V["sma200"] = np.sign(r.c - r.c.rolling(200).mean()).shift(1); V["vol_q"] = (r.v / r.v.rolling(20).mean()).shift(1); V["ups"] = (r.ret > 0).astype(int).groupby((r.ret <= 0).cumsum()).cumsum().shift(1)
V["nr7"] = (r.rng <= r.rng.rolling(7).min()).shift(1); V["inside"] = ((r.h < r.h.shift(1)) & (r.l > r.l.shift(1))).shift(1); V["hoch52"] = (r.c / r.c.rolling(250, min_periods=60).max()).shift(1)
V["rv5_20"] = (r.ret.rolling(5).std() / r.ret.rolling(20).std()).shift(1)
T = TR.join(V, on="dt"); dts = pd.to_datetime(T.dt); wd = dts.dt.dayofweek; mon = dts.dt.month; dr = T.dr.to_numpy()
F = {}
for i, n in enumerate(["Mo", "Di", "Mi", "Do", "Fr"]): F[f"ohne {n}"] = wd != i
for mm in range(1, 13): F[f"ohne Monat {mm}"] = mon != mm
dritter_fr = dts.apply(lambda x: x.weekday() == 4 and 15 <= x.day <= 21); F["ohne Verfalls-Freitag"] = ~dritter_fr
F["ohne Verfallswoche"] = ~dts.apply(lambda x: 15 <= x.day + (4 - x.weekday()) <= 21); F["ohne FOMC-Tag"] = ~T.dt.isin(FOMC)
F["ohne Tag nach FOMC"] = ~(dts - pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d").isin(FOMC)
F["ohne 1. Handelstag Monat"] = dts.dt.day > 3; F["ohne letzte 2 Tage Monat"] = dts.dt.day < 27
for col, nm_ in (("vrng_q", "Vortagesspanne"), ("gap", "Luecke"), ("onr", "Uebernachtspanne"), ("atr_reg", "ATR-Regime"), ("vol_q", "Vortagesvolumen"), ("rv5_20", "Vol 5/20"), ("hoch52", "Abstand 52W-Hoch"), ("vret", "Vortagesrendite")):
    x = T[col].astype(float); qs = x.quantile([0.2, 0.4, 0.6, 0.8]).to_numpy()
    F[f"{nm_} nicht unterstes 20 %"] = x > qs[0]; F[f"{nm_} nicht oberstes 20 %"] = x < qs[3]; F[f"{nm_} unter Median"] = x < x.median(); F[f"{nm_} ueber Median"] = x >= x.median()
    F[f"{nm_} mittlere 60 %"] = (x > qs[0]) & (x < qs[3])
frueh = (T.ein < 570).to_numpy()
for k_ in list(F):
    if k_.startswith("Luecke") or k_.startswith("Uebernachtspanne"): F[k_] = np.asarray(F[k_], bool) | frueh
F["Gap in Trade-Richtung"] = (np.sign(T.gap) == dr) | frueh; F["Gap gegen Trade-Richtung"] = (np.sign(T.gap) == -dr) | frueh
F["Vortag in Trade-Richtung"] = np.sign(T.vret) == dr; F["Vortag gegen Trade-Richtung"] = np.sign(T.vret) == -dr
for s_ in ("sma20", "sma50", "sma200"): F[f"mit {s_}-Trend"] = T[s_] == dr; F[f"ohne gegen {s_}-Trend"] = T[s_] != -dr
F["kein NR7-Vortag"] = ~T.nr7.astype(bool); F["kein Innentag-Vortag"] = ~T.inside.astype(bool); F["nach >= 2 gruenen Tagen"] = T.ups >= 2; F["nicht nach >= 3 gruenen Tagen"] = T.ups < 3
F["nur Long"] = dr > 0; F["nur Short"] = dr < 0
for a, b_ in ((180, 570), (570, 600), (570, 630), (600, 720), (720, 960)): F[f"Einstieg nicht {a // 60:02d}:{a % 60:02d}-{b_ // 60:02d}:{b_ % 60:02d}"] = ~((T.ein >= a) & (T.ein < b_))
TR["usd"] = TR.usd.astype(float); XM = auswerten("MNQ Sitzungsplan", TR, F, rng)
# ---------------- BTC: Ichimoku 1D L/S
src = open("nacht/r301.py").read(); exec(src.split("rows = []")[0])
x = b.resample("1D").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), buy=("buy", "sum"), sell=("sell", "sum")).dropna()
R_, F_ = regeln(x); pos = np.nan_to_num(np.asarray(R_["Ichimoku Wolke+TK"], float)); c = x.c.to_numpy(); tr_ = []; i = 1
while i < len(pos):
    if pos[i - 1] != 0:
        dd = pos[i - 1]; a = i - 1; j = i
        while j < len(pos) and pos[j - 1] == dd: j += 1
        tr_.append((x.index[a].strftime("%Y-%m-%d"), a, dd, dd * np.log(c[j - 1] / c[a]) * 1e4 - 8 - (1.9 * (j - 1 - a) if dd > 0 else 0))); i = j
    else: i += 1
BT = pd.DataFrame(tr_, columns=["dt", "a", "dr", "usd"]); ai = BT.a.to_numpy(); dr = BT.dr.to_numpy()
cs = pd.Series(c); lr = np.log(cs).diff(); FB = {}
feats = {"Vol 20T": lr.rolling(20).std(), "Vol 5/20": lr.rolling(5).std() / lr.rolling(20).std(), "Abstand SMA200": cs / cs.rolling(200).mean() - 1,
         "Rendite 30T": np.log(cs).diff(30), "Volumen 20T": x.v.reset_index(drop=True) / x.v.reset_index(drop=True).rolling(20).mean(),
         "Taker-Kaufanteil": (x.buy / (x.buy + x.sell)).reset_index(drop=True).rolling(5).mean(), "ADX": pd.Series(talib.ADX(x.h.to_numpy(), x.l.to_numpy(), c)),
         "Abstand 1J-Hoch": cs / cs.rolling(365, min_periods=100).max(), "RSI14": pd.Series(talib.RSI(c, 14)), "Choppiness-Proxy": (lr.abs().rolling(14).sum() / np.log(cs).diff(14).abs())}
for nm_, s in feats.items():
    xv = s.to_numpy()[ai]; qs = np.nanquantile(xv, [0.2, 0.4, 0.6, 0.8])
    for lab, m in (("nicht unterstes 20 %", xv > qs[0]), ("nicht oberstes 20 %", xv < qs[3]), ("unter Median", xv < np.nanmedian(xv)), ("ueber Median", xv >= np.nanmedian(xv)), ("mittlere 60 %", (xv > qs[0]) & (xv < qs[3]))):
        FB[f"{nm_} {lab}"] = m
wdb = x.index[ai].dayofweek; mb = x.index[ai].month
for i_, n in enumerate(["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]): FB[f"Einstieg nicht {n}"] = wdb != i_
for mm in range(1, 13): FB[f"ohne Monat {mm}"] = mb != mm
FB["nur Long"] = dr > 0; FB["nur Short"] = dr < 0; FB["mit SMA200-Trend"] = np.sign(feats["Abstand SMA200"].to_numpy()[ai]) == dr
FB["mit 30T-Momentum"] = np.sign(feats["Rendite 30T"].to_numpy()[ai]) == dr
XB = auswerten("BTC Ichimoku 1D L/S", BT, FB, rng)
pd.concat([XM.assign(Markt="MNQ"), XB.assign(Markt="BTC")]).to_csv("nacht/r302b_filter.csv", index=False)
print(f"\nFilter gesamt: MNQ {len(XM)}, BTC {len(XB)}")
