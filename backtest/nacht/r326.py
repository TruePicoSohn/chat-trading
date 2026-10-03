# Runde 326 (Nacht-Zyklus 22): BTC MIT 100 EURO - (1) Ichimoku 1D auf ECHTEN 24/7-Tagen (r301 lief auf CME-Zeiten ohne Samstag!), (2) Positionsgroesse/Risiko:
# feste Hebel 0,5/1/2/3, Volatilitaets-Ziel 20/40/60 % p.a. (Hebel max 3), Drawdown-Bremse (halbieren ab -20/-30 %), Vantage-Mindestlot 0,01 BTC (~8-fach bei 100 EUR).
# Kennzahlen: Endwert von 100 EUR, Jahresrendite, max. Rueckgang, schlechtestes Jahr, Ruin-Wahrscheinlichkeit (Block-Bootstrap 1.000 Pfade, Ruin = Konto < 20 EUR).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
b = pd.read_parquet("daten/btc_binance_1m_247.parquet"); b.index = pd.to_datetime(b.t, unit="s", utc=True)
x = b.resample("1D").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")).dropna()
h, l, c = x.h.to_numpy(), x.l.to_numpy(), x.c.to_numpy()
tk = (pd.Series(h).rolling(9).max() + pd.Series(l).rolling(9).min()).to_numpy() / 2; kj = (pd.Series(h).rolling(26).max() + pd.Series(l).rolling(26).min()).to_numpy() / 2
sa = pd.Series((tk + kj) / 2).shift(26).to_numpy(); sb = ((pd.Series(h).rolling(52).max() + pd.Series(l).rolling(52).min()) / 2).shift(26).to_numpy()
ichi = np.where((c > np.fmax(sa, sb)) & (tk > kj), 1, np.where((c < np.fmin(sa, sb)) & (tk < kj), -1, 0))
tr = np.maximum(h - l, np.maximum(abs(h - np.r_[c[0], c[:-1]]), abs(l - np.r_[c[0], c[:-1]])))
chop = 100 * np.log10(pd.Series(tr).rolling(14).sum().to_numpy() / (pd.Series(h).rolling(14).max() - pd.Series(l).rolling(14).min()).to_numpy()) / np.log10(14)
STRAT = {"Ichimoku L/S (Vantage, 8 Bp + Swap)": (ichi.astype(float), 8.0, True), "Ichimoku nur Long + Chop<50 (Binance, 20 Bp)": (np.clip(ichi, 0, None) * (chop < 50), 20.0, False),
         "Ichimoku nur Long (Binance, 20 Bp)": (np.clip(ichi, 0, None).astype(float), 20.0, False), "Kaufen und Halten (Binance)": (np.ones(len(c)), 20.0, False)}
ret = np.r_[0, np.diff(np.log(c))]; jahr = x.index.year.to_numpy(); rv = pd.Series(ret).rolling(20).std().to_numpy() * np.sqrt(365)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)
print("(1) Ichimoku 1D auf 24/7-Tagen (1 x Hebel), PF je Zeitraum und Jahresrenditen:")
for nm, (pos, kost, swap) in STRAT.items():
    ps = np.r_[0, pos[:-1]]; r = ps * ret - np.abs(np.diff(np.r_[0, ps])) * kost / 1e4 / 2 * 2 - np.where(ps > 0, 0.00019 if swap else 0, 0)
    per = np.where(jahr <= 2023, 0, np.where(jahr <= 2025, 1, 2)); q = [pf(r[(per == k) & (r != 0)]) for k in range(3)]
    print(f"  {nm:45s} PF {q[0]:.2f}/{q[1]:.2f}/{q[2]:.2f} | " + " ".join(f"{y}:{(np.exp(r[jahr == y].sum()) - 1) * 100:+.0f}%" for y in range(2021, 2027)))
def sim(pos, kost, swap, hebel_fn, r_=None):
    r_ = ret if r_ is None else r_; eq = 100.0; peak = 100.0; kurve = np.empty(len(r_)); alt = 0.0; tot = False
    for i in range(1, len(r_)):
        lev = hebel_fn(i, eq, peak); ziel = pos[i - 1] * lev
        kosten = abs(ziel - alt) * kost / 1e4; alt = ziel
        eq *= max(1 + ziel * (np.exp(r_[i]) - 1) - kosten - (0.00019 * abs(ziel) if (swap and ziel > 0) else 0), 0.0)
        if eq < 20 and not tot: tot = True
        peak = max(peak, eq); kurve[i] = eq
    kurve[0] = 100.0; return kurve, tot
def kennz(kurve):
    dd = (kurve / np.maximum.accumulate(kurve) - 1).min(); jahre = len(kurve) / 365
    jr = [(kurve[np.where(jahr == y)[0][-1]] / kurve[max(np.where(jahr == y)[0][0] - 1, 0)] - 1) * 100 for y in range(2021, 2027) if (jahr == y).any()]
    return dict(Endwert_EUR=round(kurve[-1]), Rendite_pa=f"{((kurve[-1] / 100) ** (1 / jahre) - 1) * 100:+.0f}%", max_Rueckgang=f"{dd * 100:.0f}%", schlechtestes_Jahr=f"{min(jr):+.0f}%")
REGELN = {"fest 0,5x": lambda i, e, p: 0.5, "fest 1x": lambda i, e, p: 1.0, "fest 2x": lambda i, e, p: 2.0, "fest 3x": lambda i, e, p: 3.0,
          "Vantage-Mindestlot 0,01 BTC": lambda i, e, p: min(0.01 * c[i - 1] / max(e * 1.08, 1e-9), 50.0) if e > 0 else 0.0,
          "Vol-Ziel 20 % (max 3x)": lambda i, e, p: min(0.2 / max(rv[i - 1], 1e-9), 3.0) if np.isfinite(rv[i - 1]) else 0.5,
          "Vol-Ziel 40 % (max 3x)": lambda i, e, p: min(0.4 / max(rv[i - 1], 1e-9), 3.0) if np.isfinite(rv[i - 1]) else 0.5,
          "Vol-Ziel 60 % (max 3x)": lambda i, e, p: min(0.6 / max(rv[i - 1], 1e-9), 3.0) if np.isfinite(rv[i - 1]) else 0.5,
          "1x, halbieren ab -20 %": lambda i, e, p: 0.5 if e < 0.8 * p else 1.0, "2x, halbieren ab -30 %": lambda i, e, p: 1.0 if e < 0.7 * p else 2.0}
rng = np.random.default_rng(326); rows = []
for nm, (pos, kost, swap) in STRAT.items():
    if nm.startswith("Ichimoku nur Long (Binance"): continue
    for rn, fn in REGELN.items():
        if not nm.startswith("Ichimoku L/S") and rn.startswith("Vantage"): continue
        kurve, _ = sim(pos, kost, swap, fn); z = dict(Strategie=nm, Groesse=rn, **kennz(kurve))
        ruin = 0; ends = []
        for _ in range(200):                                                  # Block-Bootstrap (30-Tage-Bloecke), Position bleibt an den Tag gekoppelt
            st = rng.integers(0, len(ret) - 30, size=len(ret) // 30 + 1); idx = np.concatenate([np.arange(s_, s_ + 30) for s_ in st])[:len(ret)]
            k2, tot = sim(pos[idx], kost, swap, fn, ret[idx]); ruin += tot; ends.append(k2[-1])
        z["Ruin_%"] = f"{ruin / 2:.0f}%"; z["Bootstrap_Endwert_Median"] = round(np.median(ends)); z["Bootstrap_schlechteste_10%"] = round(np.percentile(ends, 10)); rows.append(z)
        print(z, flush=True)
pd.set_option("display.width", 250); R = pd.DataFrame(rows); print(R.to_string(index=False)); R.to_csv("nacht/r326_btc_100eur.csv", index=False)
