# r828: Groessenwahl Nasdaq-EA mit KORRIGIERTER FTMO-Tagesgrenze (offene Verluste aus Vortagen zaehlen). Vorab r828_vorab.json (Commit c252b4e).
# Aufruf: cd backtest/nacht && PYTHONPATH=. python3 r828_carry.py
import itertools, numpy as np, pandas as pd
src = open("r825_swing.py").read(); exec(src[:src.index("for nm, T in K.items():")])      # r808-Plan, flotte, r9a, tb, alle_idx, B/c/dat, FN, _trades, K3-Trades
LOG.clear()
REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
def carry_von(trades, anteil=0.10, konto=100000.0):        # trades: (e, x) Tagesindizes; Offenbetrag zum Schluss Tag i (e <= i < x) -> zaehlt am Tag i+1
    s = np.zeros(n); nenn = anteil * konto
    for e, x in trades:
        st = nenn / c[e]
        for i in range(e, x): s[i + 1] += st * (c[i] - c[e]) - st * 0.75 - nenn * SWAP * (dat[i] - dat[e]).days
    return pd.Series(s, index=dat)
TR9 = [(int(e), int(x)) for sid in REG for e, x in zip(*_trades(np.asarray(FN[sid][4](B), float), c)[:2])]
cR9 = carry_von(TR9).reindex(alle_idx).fillna(0)
cFO = carry_von([(e, x) for e, pe, x, px in K["K3_Vor_FOMC"]]).reindex(alle_idx).fillna(0)
# Selbstpruefung: Rueckkauf-Tagesreihe aus denselben Trades = r9a (r789)
r9chk = reihe([(e, c[e], x, c[x]) for e, x in TR9], 0.10).reindex(alle_idx).fillna(0)
assert np.corrcoef(r9chk, r9a)[0, 1] > 0.99, np.corrcoef(r9chk, r9a)[0, 1]
T = pd.read_parquet("r819_tage.parquet"); T.index = pd.Timestamp("2000-01-01") + pd.to_timedelta(T.index, unit="D")
Kern, V3 = 0.45 * tb["Nasdaq"].reindex(alle_idx).fillna(0), 0.45 * (T.V3 * 8.75).reindex(alle_idx).fillna(0)
FO = reihe(K["K3_Vor_FOMC"], 0.10).reindex(alle_idx).fillna(0); rest = plan - tb["Nasdaq"].reindex(alle_idx).fillna(0)
dt = alle_idx; STARTS = [int(dt.searchsorted(s)) for s in pd.date_range("2021-01-01", "2024-11-01", freq="MS")]
ENDE = [int(dt.searchsorted(dt[i] + pd.DateOffset(months=24))) for i in STARTS]; JAHRE = (dt[-1] - dt[0]).days / 365.25
sh = lambda x: x.mean() / x.std() * np.sqrt(252)
def zeile(nm, y, cr):
    nn, vv = [], []
    for i0, i1 in zip(STARTS, ENDE):
        r = flotte(y.values, dt, i0, i1, 2000, 1, puffer=5000, carry=None if cr is None else cr.values); nn.append(r["netto"] + r["offen"]); vv.append(r["verl"])
    nn, vv = np.array(nn), np.array(vv); cs = y.cumsum(); dl = y + (0 if cr is None else cr)
    return dict(nm=nm, mon=y.groupby(y.index.to_period("M")).sum().mean(), dd=float((cs.cummax() - cs).max()), sh=sh(y), dlmin=dl.min(),
                schutz=(dl <= -4500).sum() / JAHRE, med=np.median(nn), schl=nn.min(), verl=vv.mean())
def druck(z): q(f"  {z['nm']:40s} {z['mon']:+6,.0f} $/Mon | Rueckg. {z['dd']:6,.0f} | Sharpe {z['sh']:.2f} | schlimmster Tag inkl. offen {z['dlmin']:+6,.0f} | Schutz-Tage/J {z['schutz']:.1f}"
                f" || 24 M Median {z['med']:+7,.0f} | schl. Start {z['schl']:+7,.0f} | verloren {z['verl']:.2f}x")
q("r828 - FTMO 100K Swing, Nasdaq-EA, Tagesgrenze inkl. offener Verluste aus Vortagen (47 Starts je 24 M, Puffer 5.000)")
q(f"  Offenbetrag Rueckkauf (10 %/Regel) zum Vortagesschluss: schlimmster {cR9.min():+,.0f} $, Tage < -2.000 $: {(cR9 < -2000).sum()}")
akt = Kern + V3 + 1.5 * r9a + 3 * FO
druck(zeile("aktuell (R9 15 %, FOMC 30 %) ALTE Regel", akt, None)); druck(zeile("aktuell (R9 15 %, FOMC 30 %) NEUE Regel", akt, 1.5 * cR9 + 3 * cFO))
G = {"Kern": (0.5, 1, 1.5), "V3": (0.5, 1, 1.5), "R9": (0, 0.5, 1, 1.5), "FO": (0, 3)}; Z = []
for g in itertools.product(*G.values()):
    y = g[0] * Kern + g[1] * V3 + g[2] * r9a + g[3] * FO; cr = g[2] * cR9 + g[3] * cFO
    z = zeile(f"Kern {g[0]:g} V3 {g[1]:g} R9 {10 * g[2]:g}% FOMC {10 * g[3]:g}%", y, cr); z["g"] = g; Z.append(z)
D = pd.DataFrame(Z); ok = D[(D.verl <= 0.10) & (D.schl > 0) & (D.schutz <= 1.0)]
q(f"\n  {len(D)} Kombinationen, zulaessig {len(ok)}. Beste Mediane:")
for _, z in ok.sort_values("med", ascending=False).head(8).iterrows(): druck(z)
emp = ok[ok.med >= 0.95 * ok.med.max()].sort_values("dd").iloc[0]; q("  EMPFEHLUNG:"); druck(emp)
g = emp.g; druck(zeile("Empfehlung + Gold/BTC/USDJPY", g[0] * Kern + g[1] * V3 + g[2] * r9a + g[3] * FO + rest, g[2] * cR9 + g[3] * cFO))
q(f"\n=============== ERGEBNIS r828: Empfehlung {emp.nm} | Median {emp.med:+,.0f} | verloren {emp.verl:.2f}x | Schutz-Tage/J {emp.schutz:.1f}")
D.drop(columns="g").to_csv("r828_gitter.csv", index=False); open("r828_log.txt", "w").write("\n".join(LOG) + "\n")
