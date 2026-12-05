# r825: Swing-Bausteine (Monatswechsel, Vor-Feiertag, Vor-FOMC, Ueber-Nacht) + V3-Vol-Steuerung; danach FTMO-100K-Gitter mit Kern/V3/Rueckkauf.
# Vorab r825_vorab.json (Commit 6a1c7b4). Streng zeitlich, je Baustein eine Position, feste Ein-/Ausstiegszeiten (Lehre r824).
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r825_swing.py
import itertools, io, contextlib, numpy as np, pandas as pd
from math import erf, sqrt
with contextlib.redirect_stdout(io.StringIO()):
    src = open("r808_ftmo200k_swing.py").read(); exec(src[:src.index('    q("r808 -')].replace('if __name__ == "__main__":', "if True:"))
import r788_lib as L
LOG.clear()
M = L.lade("MNQ"); B = M["tag"]; o, c, dat = B.o, B.c, B.datum; n = len(c); m5 = M["m5"]
KOST, SWAP = 1.5, 0.0002
def trade_ret(e, pe, x, px): return (px - pe) / pe - KOST / pe - SWAP * (dat[x] - dat[e]).days
def reihe(T, anteil, konto=100000.0):                       # Tagesbewertung (Schluss) in $, wie ibs_tage r789
    s = np.zeros(n); nenn = anteil * konto
    for e, pe, x, px in T:
        st = nenn / pe; s[e] -= st * 0.75; s[x] -= st * 0.75
        for i in range(e + 1, x + 1): s[i] += st * ((px if i == x else c[i]) - c[i - 1]) - nenn * SWAP * (dat[i] - dat[i - 1]).days
    return pd.Series(s, index=dat)
# ---------------------------------------------------------------- Kandidaten (Trades: Einstiegstag-Index, Kurs, Ausstiegstag-Index, Kurs)
per = pd.Series(np.arange(n), index=dat).groupby(dat.to_period("M"))
mon = [g.values for _, g in per]
K = {"K1_Monatswechsel": [(a[-2], c[a[-2]], b[2], c[b[2]]) for a, b in zip(mon[:-1], mon[1:]) if len(a) >= 2 and len(b) >= 3]}
gap = np.r_[(dat[1:] - dat[:-1]).days, 0]; wt = dat.weekday.values
vf = [d for d in range(1, n - 1) if gap[d] > 1 and not (wt[d] == 4 and gap[d] == 3) and gap[d] <= 4]
K["K2_Vor_Feiertag"] = [(d - 1, c[d - 1], d, c[d]) for d in vf]
FOMC = pd.DatetimeIndex(sorted({pd.Timestamp(x.strip()) for x in open("fomc_termine.txt") if x.strip() and not x.startswith("#")}))
p1355 = pd.Series(m5.c[m5.mi == 830], index=pd.DatetimeIndex(m5.datum[m5.mi == 830]))   # 5-Min-Kerze 13:50-13:55 -> Kurs 13:55
pos = {d: i for i, d in enumerate(dat)}
K["K3_Vor_FOMC"] = [(pos[f] - 1, c[pos[f] - 1], pos[f], p1355[f]) for f in FOMC if f in pos and f in p1355.index and pos[f] > 0]
K["K4_Ueber_Nacht"] = [(d, c[d], d + 1, o[d + 1]) for d in range(n - 1) if gap[d] <= 4]
for nm, T in K.items():                                      # Selbstpruefung: Ausstieg nach Einstieg, Kurse endlich
    assert all(x > e and np.isfinite(pe) and np.isfinite(px) for e, pe, x, px in T), nm
q(f"r825 - Daten {dat[0].date()}..{dat[-1].date()} ({n} Tage) | Trades: " + ", ".join(f"{k} {len(v)}" for k, v in K.items()) + f" | Vor-Feiertag je Jahr ~{len(vf) / 16.4:.1f}")
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))                 # einseitig
ERG = {}
q("\n1) Swing-Bausteine (Netto je Trade in % vom Nennwert, Kosten 1,5 Pkt + 0,02 %/Tag):")
for nm, T in K.items():
    r = np.array([trade_ret(*t) for t in T]) * 100; y = np.array([dat[t[0]].year for t in T]); Lm, Pm = y <= 2018, y >= 2019
    t_ = r.mean() / r.std(ddof=1) * np.sqrt(len(r)); ERG[nm] = dict(r=r, t=t_, p=pw(t_), l=r[Lm].mean(), pr=r[Pm].mean())
    q(f"  {nm:18s} n {len(r):5d} | Lernen 2010-18 {r[Lm].mean():+.3f} % (n {Lm.sum()}) | Pruefen 2019-26 {r[Pm].mean():+.3f} % (n {Pm.sum()}) | Treffer {(r > 0).mean():.0%} | t {t_:+.2f} p {pw(t_):.4f}")
ps = sorted(ERG.items(), key=lambda kv: kv[1]["p"]); m_ = len(ps); bh = set()
for i, (nm, e) in enumerate(ps, 1):
    if e["p"] <= 0.10 * i / m_: bh = {k for k, _ in ps[:i]}
OK = [nm for nm, e in ERG.items() if e["l"] > 0 and e["pr"] > 0 and e["t"] >= 2 and nm in bh]
q(f"  BH-FDR (q 0,10) bestanden: {sorted(bh) or 'keine'} | BESTANDEN (beide Zeitraeume > 0, t >= 2, BH): {OK or 'keine'}")
# ---------------------------------------------------------------- K5 V3 mit Vol-Steuerung
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D")
ret = pd.Series(c, index=dat).pct_change(); sig = ret.rolling(14).std().shift(1).reindex(T.index).ffill()
Lz = T.index.year <= 2018; ziel = 1.0 / np.nanmean(1.0 / sig[Lz]); fak = (ziel / sig).clip(0, 4).fillna(1.0)
v3, v3v = T.V3, T.V3 * fak
sh = lambda x: x.mean() / x.std() * np.sqrt(252)
k5 = all(sh(v3v[m]) > sh(v3[m]) for m in (Lz, ~Lz))
q(f"\n  K5 V3 Vol-Steuerung: Sharpe Lernen {sh(v3[Lz]):.2f} -> {sh(v3v[Lz]):.2f} | Pruefen {sh(v3[~Lz]):.2f} -> {sh(v3v[~Lz]):.2f} | Faktor Mittel Pruefen {fak[~Lz].mean():.2f} -> "
  + ("BESTANDEN" if k5 else "nicht bestanden"))
# ---------------------------------------------------------------- 2) FTMO 100K Gitter (100K-Einheiten, OHNE x2)
F = 17.5 / 2.0
BS = {"Kern": 0.45 * tb["Nasdaq"].reindex(alle_idx).fillna(0), "V3": 0.45 * ((v3v if k5 else v3) * F).reindex(alle_idx).fillna(0), "R9": r9a}
for nm in OK: BS[nm] = reihe(K[nm], 0.10).reindex(alle_idx).fillna(0)          # Basis 10 % Nennwert
rest = plan - tb["Nasdaq"].reindex(alle_idx).fillna(0)
dt = alle_idx; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
ENDE = [int(dt.searchsorted(dt[i] + pd.DateOffset(months=24))) for i in STARTS]; H1 = np.array([dt[i].year <= 2022 for i in STARTS])
def zeile(nm, y):
    nn, vv = [], []
    for i0, i1 in zip(STARTS, ENDE):
        r = flotte(y.values, dt, i0, i1, 2000, 1, puffer=5000); nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
    nn, vv = np.array(nn), np.array(vv); m_ = y.groupby(y.index.to_period("M")).sum(); cs = y.cumsum()
    return dict(nm=nm, mon=m_.mean(), dd=float((cs.cummax() - cs).max()), tag=y.min(), sh=sh(y), med=np.median(nn), schl=nn.min(), verl=vv.mean(),
                med1=np.median(nn[H1]), med2=np.median(nn[~H1]), verl1=vv[H1].mean(), verl2=vv[~H1].mean())
def druck(z): q(f"  {z['nm']:44s} {z['mon']:+7,.0f} $/Mon | Rueckg. {z['dd']:6,.0f} | schl. Tag {z['tag']:+6,.0f} | Sharpe {z['sh']:.2f} || 24 M Median {z['med']:+7,.0f}"
                f" | schl. Start {z['schl']:+7,.0f} | verloren {z['verl']:.2f}x | Haelften {z['med1']:+,.0f} / {z['med2']:+,.0f}")
q(f"\n2) FTMO 100K Swing, nur Nasdaq-EA (47 Starts je 24 M, Puffer 5.000). V3 {'MIT' if k5 else 'ohne'} Vol-Steuerung. Neue Bausteine: {OK or 'keine'}")
basis = zeile("r823-Basis Kern 1 V3 1 R9 1,5 (V3 alt)", BS["Kern"] + 0.45 * (v3 * F).reindex(alle_idx).fillna(0) + 1.5 * r9a); druck(basis)
G = {"Kern": (0.5, 1, 1.5), "V3": (0.5, 1, 1.5), "R9": (1, 1.5, 2)}; G.update({nm: (0, 1, 2, 3) for nm in OK})
Z = []
for g in itertools.product(*G.values()):
    y = sum(f * BS[b] for f, b in zip(g, G)); z = zeile(" ".join(f"{b[:6]} {f:g}" for f, b in zip(g, G)), y); z["g"] = g; Z.append(z)
D = pd.DataFrame(Z); ok = D[(D.verl <= 0.10) & (D.schl > 0)]
q(f"  {len(D)} Kombinationen, zulaessig {len(ok)}. Beste Mediane:")
for _, z in ok.sort_values("med", ascending=False).head(6).iterrows(): druck(z)
emp = ok[ok.med >= 0.95 * ok.med.max()].sort_values("dd").iloc[0]; q("  EMPFEHLUNG (Median >= 95 % des Besten, kleinster Rueckgang):"); druck(emp)
mit = zeile("Empfehlung + Gold/BTC/USDJPY", sum(f * BS[b] for f, b in zip(emp.g, G)) + rest); druck(mit)
besser = emp.med > basis["med"] and emp.verl <= basis["verl"] + 1e-9
q(f"\n=============== ERGEBNIS r825: Bausteine bestanden {OK or 'keine'} | V3-Vol {'ja' if k5 else 'nein'} | Empfehlung {emp.nm} Median {emp.med:+,.0f} vs Basis {basis['med']:+,.0f} -> "
  + ("BESSER" if besser else "NICHT BESSER"))
D.drop(columns="g").to_csv("r825_gitter.csv", index=False); open("r825_log.txt", "w").write("\n".join(LOG) + "\n")
