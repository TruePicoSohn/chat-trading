# r826: Rueckkauf-9er-Korb des Bots auf anderen Index-CFDs, danach FTMO 100K mit dem Nasdaq-EA. Vorab r826_vorab.json (Commit dcd4f17).
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r826_indizes.py
import io, contextlib, itertools, numpy as np, pandas as pd
from math import erf, sqrt
src = open("r825_swing.py").read(); exec(src[:src.index("for nm, T in K.items():")])      # r808-Plan, flotte, r9a, tb, alle_idx, K3-Trades, reihe()
LOG.clear()
exec(open("r809_lauf.py").read().split("def lauf")[0])                                      # IDX, tageskerzen(), L8, KAT
REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]; FN = {k[0]: k for k in KAT.K}
KREL, HALT = 0.0003, 0.0002
def korb(sym, anteil=0.10, konto=100000.0):
    B = tageskerzen(sym); c = B.c; dat = B.datum; s = np.zeros(len(c)); nenn = anteil * konto; ntr = 0
    for rid in REG:
        E, X, Dd = L8._trades(np.asarray(FN[rid][4](B), float), c)
        assert (np.asarray(Dd) > 0).all(), (sym, rid)                                         # nur long
        for e, x in zip(E, X):
            st = nenn / c[e]; s[e] -= nenn * KREL / 2; s[x] -= nenn * KREL / 2; ntr += 1
            for i in range(e + 1, x + 1): s[i] += st * (c[i] - c[i - 1]) - nenn * HALT * (dat[i] - dat[i - 1]).days
    return pd.Series(s, index=dat), ntr
sh = lambda x: x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0.0
pfd = lambda x: x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9)
pw = lambda t: 0.5 * (1 - erf(t / sqrt(2)))
MK = ["JPXJPY", "AUXAUD", "GRXEUR", "FRXEUR", "UKXGBP", "HKXHKD", "SPXUSD", "NSXUSD"]; S, ERG = {}, {}
q("r826 - Rueckkauf-Korb (9 Regeln je 10 % Nennwert von 100K, Kosten 0,03 %/Runde + 0,02 %/Tag), Lernen 2013-19 / Pruefen 2020-26")
r9nq = r9a                                                                                    # NQ-Korb (r789) zum Vergleich
for sym in MK:
    y, ntr = korb(sym); S[sym] = y; Lm, Pm = (y.index.year >= 2013) & (y.index.year <= 2019), y.index.year >= 2020
    mon = y[Pm].groupby(y[Pm].index.to_period("M")).sum(); t_ = mon.mean() / mon.std(ddof=1) * np.sqrt(len(mon))
    kor = np.corrcoef(*[z.reindex(alle_idx).fillna(0) for z in (y, r9nq)])[0, 1]
    ERG[sym] = dict(shL=sh(y[Lm]), shP=sh(y[Pm]), pfL=pfd(y[Lm]), pfP=pfd(y[Pm]), p=pw(t_), kor=kor)
    q(f"  {sym}  Trades {ntr:4d} | Lernen Sharpe {sh(y[Lm]):5.2f} PF {pfd(y[Lm]):.2f} {y[Lm].sum() / 7:+7,.0f} $/J | Pruefen Sharpe {sh(y[Pm]):5.2f} PF {pfd(y[Pm]):.2f} "
      f"{y[Pm].sum() / 6.9:+7,.0f} $/J | Monats-t {t_:+.2f} p {pw(t_):.4f} | Korr. zum NQ-Korb 2021-26 {kor:+.2f}" + ("   (KONTROLLE)" if sym == "NSXUSD" else ""))
T7 = [m for m in MK if m != "NSXUSD"]; ps = sorted(T7, key=lambda m: ERG[m]["p"]); bh = set()
for i, m in enumerate(ps, 1):
    if ERG[m]["p"] <= 0.10 * i / len(ps): bh = set(ps[:i])
OK = [m for m in T7 if m in bh and min(ERG[m]["shL"], ERG[m]["shP"]) >= 0.3 and min(ERG[m]["pfL"], ERG[m]["pfP"]) >= 1.1]
q(f"  BH-FDR q 0,10: {sorted(bh) or 'keine'} | BESTANDEN: {OK or 'keine'}")
if OK:
    q("  Korrelation der bestandenen Koerbe untereinander (Tage 2020-26):")
    q("  " + pd.DataFrame({m: S[m][S[m].index.year >= 2020] for m in OK + ["NSXUSD"]}).fillna(0).corr().round(2).to_string().replace("\n", "\n  "))
# ---------------------------------------------------------------- FTMO 100K (100K-Einheiten)
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D")
idx = alle_idx.union(pd.DatetimeIndex(sorted(set().union(*[set(S[m].index) for m in OK])) if OK else alle_idx))
idx = idx[(idx >= alle_idx[0]) & (idx <= alle_idx[-1])]
R = lambda z: z.reindex(idx).fillna(0)
Kern, V3, FO = R(0.45 * tb["Nasdaq"]), R(0.45 * T.V3 * 8.75), R(reihe(K["K3_Vor_FOMC"], 0.10) * 3)
NEU = sum(R(S[m]) for m in OK) if OK else R(pd.Series(dtype=float))
dt = idx; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
ENDE = [int(dt.searchsorted(dt[i] + pd.DateOffset(months=24))) for i in STARTS]; H1 = np.array([dt[i].year <= 2022 for i in STARTS])
def zeile(nm, y):
    nn, vv = [], []
    for i0, i1 in zip(STARTS, ENDE):
        r = flotte(y.values, dt, i0, i1, 2000, 1, puffer=5000); nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
    nn, vv = np.array(nn), np.array(vv); cs = y.cumsum()
    return dict(nm=nm, mon=y.groupby(y.index.to_period("M")).sum().mean(), dd=float((cs.cummax() - cs).max()), tag=y.min(), sh=sh(y), med=np.median(nn), schl=nn.min(),
                verl=vv.mean(), med1=np.median(nn[H1]), med2=np.median(nn[~H1]))
def druck(z): q(f"  {z['nm']:40s} {z['mon']:+7,.0f} $/Mon | Rueckg. {z['dd']:6,.0f} | schl. Tag {z['tag']:+6,.0f} | Sharpe {z['sh']:.2f} || 24 M Median {z['med']:+7,.0f}"
                f" | schl. Start {z['schl']:+7,.0f} | verloren {z['verl']:.2f}x | Haelften {z['med1']:+,.0f} / {z['med2']:+,.0f}")
q(f"\nFTMO 100K Swing (47 Starts je 24 M, Puffer 5.000), Nasdaq-EA + bestandene Maerkte {OK or '-'}:")
basis = zeile("Basis: Kern 1 V3 1 R9-NQ 1,5 FOMC 3", Kern + V3 + 1.5 * R(r9a) + FO); druck(basis)
Z = []
if OK:
    for r9f, f in itertools.product((1, 1.5), (0.5, 1, 1.5, 2)):
        z = zeile(f"R9-NQ {r9f:g} + Indizes x{f:g}", Kern + V3 + r9f * R(r9a) + FO + f * NEU); z["g"] = (r9f, f); Z.append(z); druck(z)
    D = pd.DataFrame(Z); ok = D[(D.verl <= 0.10) & (D.schl > 0)]
    if len(ok):
        emp = ok[ok.med >= 0.95 * ok.med.max()].sort_values("dd").iloc[0]; q("  EMPFEHLUNG:"); druck(emp)
        besser = emp.med > basis["med"] and emp.verl <= basis["verl"] + 1e-9
        q(f"\n=============== ERGEBNIS r826: bestanden {OK} | Empfehlung {emp.nm}: Median {emp.med:+,.0f} vs Basis {basis['med']:+,.0f} -> " + ("BESSER" if besser else "NICHT BESSER"))
    else: q("\n=============== ERGEBNIS r826: keine zulaessige Kombination -> NICHT BESSER")
else: q("\n=============== ERGEBNIS r826: kein Markt bestanden -> Basis bleibt")
pd.DataFrame(S).to_parquet("r826_koerbe.parquet"); open("r826_log.txt", "w").write("\n".join(LOG) + "\n")
