#!/usr/bin/env python3
# r778: Mehr-Markt-Trendfolge ueber Tage (CTA-Stil) - genau nach r778_vorab.json (Commit 691da28). Feste Regel (Trend-Mix), keine Auswahl.
import sys, glob, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/btc"); from lesen import histdata_echt_utc
SP = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"
H = "/home/user/btc/histdata"
rng = np.random.default_rng(778)
LOG = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

TAGE = pd.bdate_range("2012-06-01", "2026-11-13")
def tagesschluss(t, x, hh, mm, maxalt=7200):
    lok = pd.DatetimeIndex([pd.Timestamp(d.date()).replace(hour=hh, minute=mm) for d in TAGE]).tz_localize("America/New_York")
    ts = ((lok - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(seconds=1)).values.astype(np.int64)
    i = np.searchsorted(t, ts, "right") - 1; i2 = np.maximum(i, 0)
    return pd.Series(np.where((i >= 0) & (ts - t[i2] <= maxalt), x[i2], np.nan), index=TAGE)

K = {}
Z = np.load(SP + "gold5s.npz"); tg = (histdata_echt_utc(Z["t"].astype(np.int64) * 1000) // 1000).astype(np.int64)
q = Z["q"]; mg = (q[:, 3].astype(np.float64) + q[:, 7]) / 2; del q, Z; o_ = np.argsort(tg, kind="stable")
K["Gold"] = tagesschluss(tg[o_], mg[o_], 16, 55); del tg, mg
for nm, sym in (("Silber", "XAGUSD"), ("EURUSD", "EURUSD"), ("USDJPY", "USDJPY"), ("Brent", "BCOUSD")):
    d = pd.concat([pd.read_parquet(f, columns=["t", "c"]) for f in sorted(glob.glob(f"{H}/{sym}_1m/*.parquet"))]).sort_values("t").drop_duplicates("t")
    K[nm] = tagesschluss(d.t.values.astype(np.int64) + 60, d.c.values, 16, 55)
b = pd.read_parquet("/home/user/btc/binance/spot_1d/spot_1d.parquet"); b = b[b.sym == "BTC"]
K["BTC"] = pd.Series(b.c.values, index=pd.to_datetime(b.datum)).reindex(TAGE)
m = pd.read_parquet("daten/mnq_1m_db.parquet", columns=["t", "c_adj"]).sort_values("t")
K["MNQ"] = tagesschluss(m.t.values.astype(np.int64) + 60, m.c_adj.values, 16, 0); K["MNQ"][K["MNQ"].index.year < 2021] = np.nan
C = pd.DataFrame(K)
KOST = dict(Gold=0.0002, Silber=0.001, EURUSD=0.0001, USDJPY=0.0001, Brent=0.0005, BTC=0.001, MNQ=0.0001); SWAP = 0.0002
for c in C: p(f"  {c:7s}: {C[c].notna().sum()} Tage ab {C[c].first_valid_index().date()}")

R = C / C.shift(1) - 1
R[(C.shift(1).isna()) | (C.isna())] = np.nan
VOL = R.rolling(60, min_periods=40).std()

def korb(laengen, shift=0):
    sig = sum(np.sign(C / C.shift(L) - 1) for L in laengen) / len(laengen)
    pos = (sig * 0.005 / VOL)                                  # 0,5 % Tages-Schwankung je Markt
    if shift: pos = pd.DataFrame(np.roll(pos.values, shift, axis=0), index=pos.index, columns=pos.columns)
    pos = pos.where(np.isfinite(pos))
    held = pos.shift(1)                                       # Einstieg am Folgetag
    roh = (held * R)
    kost = (pos.fillna(0).diff().abs() * pd.Series(KOST)).shift(1) + held.abs() * SWAP
    netto = (roh - kost).where(held.notna() & R.notna())
    return netto

def sharpe(x):
    x = x.dropna(); return x.mean() / x.std() * np.sqrt(252) if len(x) > 50 and x.std() > 0 else np.nan

def bericht(netto, name):
    port = netto.mean(axis=1, skipna=True)                    # gleiches Risiko je verfuegbarem Markt
    L, P = port[port.index.year <= 2019], port[port.index.year >= 2020]
    return port, sharpe(L), sharpe(P)

MIX = (20, 60, 120, 250)
N = korb(MIX); port, sL, sP = bericht(N, "Mix")
p(f"\n=== Trend-Mix-Korb (fest): Sharpe nach Kosten Lernen 2013-19 {sL:.2f} | Pruefen 2020-26 {sP:.2f}")
p("  je Jahr (Rendite bei 0,5 % Tages-Schwankung je Markt): " + " | ".join(f"{y} {100 * g.sum():+.1f} %" for y, g in port.groupby(port.index.year) if y >= 2013))
p("  je Markt Sharpe Lernen / Pruefen: " + " | ".join(f"{c} {sharpe(N[c][N.index.year <= 2019]):.2f}/{sharpe(N[c][N.index.year >= 2020]):.2f}" for c in N))
for L in MIX:
    _, a, b_ = bericht(korb((L,)), str(L)); p(f"  (Info) nur {L}-Tage-Trend: Lernen {a:.2f} | Pruefen {b_:.2f}")
ktr = []
for _ in range(200):
    ktr.append(bericht(korb(MIX, shift=int(rng.integers(60, 501))), "k")[2])
ktr = np.array(ktr); pz = (np.sum(ktr >= sP) + 1) / 201
ok = sL > 0.5 and sP > 0.5 and pz < 0.05
p(f"  Kontrolle (verschobene Signale, 200x): Pruefen-Sharpe Median {np.nanmedian(ktr):.2f}, 95 % {np.nanquantile(ktr, .95):.2f} -> p = {pz:.3f}")
eq = (1 + port.fillna(0)).cumprod(); dd = (1 - eq / eq.cummax()).max()
p(f"  groesster Rueckgang des Korbs (bei 0,5 % je Markt): {100 * dd:.1f} %")
try:
    T = pd.read_excel("berichte/FTMO_100K_Alle_Bots_Plan_Final.xlsx", sheet_name="Tagesergebnisse", parse_dates=["Datum"]).set_index("Datum")
    j = pd.concat([port.rename("trend"), T.Summe.rename("tag")], axis=1).dropna(); p(f"  Korrelation zu den Tages-Bots (Tagesergebnisse 2021-26, {len(j)} Tage): {j.corr().iloc[0, 1]:+.2f}")
except Exception as e:
    p("  Korrelation nicht berechnet:", type(e).__name__)
p(f"\n>>> r778: {'BESTANDEN' if ok else 'NICHT bestanden'} (Vorab: Sharpe > 0,5 in beiden Zeitraeumen und p < 0,05)")
port.rename("trend_korb").to_frame().to_csv("nacht/r778_trend_korb_tage.csv")
open("nacht/r778_log.txt", "w").write("\n".join(LOG) + "\n")
