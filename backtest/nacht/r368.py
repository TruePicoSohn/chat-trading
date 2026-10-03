# Runde 368: Instagram-Reel (Tim Hutter / FiFi Trades, Roboquant "Daily Anchored VWAP Signal Strategy") auf MNQ nachgebaut.
# Video: MES 3m, 2023-01..2026-09, 395 Trades (~0,3/Tag), Winrate 56,5 %, PF 1,69, aus 2.520 Parametersaetzen optimiert, Fuellung OHLCV, Kosten 0,5 $/Kontrakt.
# Regeln (Video): Einstieg wenn Kerze durch die ab 9:30 verankerte VWAP (typischer Preis) bricht und darueber/darunter schliesst; Ausstieg wenn Kerze durch die EMA schliesst.
# Parameter Video: Session 9:30-16:00, EMA 12, Volatilitaetsfilter ATR14/ATR50 <= 1,1, nach erstem Verlust 2 weitere Versuche (nach Gewinn Schluss), ATR-Stop aus.
# Unser Nachbau: MNQ 1m (2025-09..2026-09, 277 Tage), Einstieg/Ausstieg naechste Kerze offen +-1 Tick, Lucid 1 $ je Runde. Lernen/Test 2/3 : 1/3.
import sys, itertools; sys.path.insert(0, "nacht"); import numpy as np, pandas as pd
from metriken import kennzahlen
TK = 0.25; FEE = 0.5
x = pd.read_parquet("daten/mnq_1m_delta.parquet"); x["z"] = pd.to_datetime(x.t, unit="s", utc=True).dt.tz_convert("America/New_York")
x["m"] = x.z.dt.hour * 60 + x.z.dt.minute; x = x[(x.m >= 570) & (x.m < 960)].copy()
def balken(tf):
    y = x.copy(); y["b"] = (y.m - 570) // tf
    a = y.groupby(["dt", "b"]).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")).reset_index()
    tp = (a.h + a.l + a.c) / 3; a["vw"] = (tp * a.v).groupby(a.dt).cumsum() / a.v.groupby(a.dt).cumsum()
    tr = np.maximum(a.h - a.l, np.maximum((a.h - a.c.shift()).abs(), (a.l - a.c.shift()).abs())); a["atr"] = tr.rolling(14).mean(); a["atrb"] = tr.rolling(50).mean()
    return a
def lauf(a, ema, maxrel, versuche, stop_atr):
    E = a.c.ewm(span=ema, adjust=False).mean().to_numpy(); o, h, l, c, vw, dt = (a[k].to_numpy() for k in ("o", "h", "l", "c", "vw", "dt")); rel = (a.atr / a.atrb).to_numpy(); atr = a.atr.to_numpy()
    out = []; n = len(a); i = 1
    tagwechsel = np.r_[True, dt[1:] != dt[:-1]]; letzt = np.r_[dt[1:] != dt[:-1], True]
    pos = 0; e = 0.0; stp = np.nan; verl = 0; fertig = False
    for i in range(n):
        if tagwechsel[i]: pos = 0; verl = 0; fertig = False
        if pos != 0:
            if not np.isnan(stp) and ((pos == 1 and l[i] <= stp) or (pos == -1 and h[i] >= stp)):
                ex = (min(o[i], stp) if pos == 1 else max(o[i], stp)) - pos * TK; r = (ex - e) * pos - FEE; out.append((dt[i], r)); pos = 0
            elif (pos == 1 and c[i] < E[i]) or (pos == -1 and c[i] > E[i]) or letzt[i]:
                if letzt[i] or i + 1 >= n: ex = c[i] - pos * TK
                else: ex = o[i + 1] - pos * TK
                r = (ex - e) * pos - FEE; out.append((dt[i], r)); pos = 0
            else: continue
            if r > 0: fertig = True
            else:
                verl += 1
                if verl > versuche: fertig = True
            continue
        if fertig or letzt[i] or tagwechsel[i]: continue
        d = 1 if (c[i] > vw[i] and c[i - 1] <= vw[i - 1]) else (-1 if (c[i] < vw[i] and c[i - 1] >= vw[i - 1]) else 0)
        if d == 0 or (maxrel and not (rel[i] <= maxrel)): continue
        pos = d; e = o[i + 1] + d * TK; stp = e - d * stop_atr * atr[i] if stop_atr else np.nan
    return out
alle = sorted(x.dt.unique()); grenze = alle[int(len(alle) * 2 / 3)]; rows = []; B = {}
for tf in (1, 2, 3, 5, 10):
    a = balken(tf); B[tf] = a
    for ema, mr, ve, sa in itertools.product((4, 8, 12, 20), (0, 0.9, 1.1), (0, 2, 99), (0, 2)):
        r = lauf(a, ema, mr, ve, sa)
        if len(r) < 20: continue
        d = np.array([q[0] for q in r]); v = np.array([q[1] for q in r]) * 2; L = d < grenze
        pf = lambda m: round(v[m & (v > 0)].sum() / max(-v[m & (v <= 0)].sum(), 1e-9), 2)
        rows.append(dict(TF=tf, EMA=ema, max_rel_ATR=mr or "aus", Versuche=("unbegrenzt" if ve == 99 else ve), ATR_Stop=sa or "aus", Trades=len(v), Trades_je_Tag=round(len(v) / len(alle), 2),
                         Winrate=round((v > 0).mean() * 100, 1), Brutto_Pkt=round((v / 2 + 1.0).mean(), 2), PF=pf(np.ones(len(v), bool)), PF_L=pf(L), PF_T=pf(~L), PnL_je_Tag=round(v.sum() / len(alle), 1)))
R = pd.DataFrame(rows); R.to_csv("nacht/r368_vwap_ema.csv", index=False); pd.set_option("display.width", 300); pd.set_option("display.max_rows", 200); pd.set_option("display.max_columns", 30)
print(f"Varianten {len(R)} | PF > 1: {(R.PF > 1).mean():.1%} | Brutto > 0: {(R.Brutto_Pkt > 0).mean():.1%} | PF_L>1 & PF_T>1: {((R.PF_L > 1) & (R.PF_T > 1)).mean():.1%}")
print("\nVideo-Einstellung (EMA 12, ATR-Filter 1,1, 2 Versuche, ohne Stop) je Zeiteinheit:"); print(R[(R.EMA == 12) & (R.max_rel_ATR == 1.1) & (R.Versuche == 2) & (R.ATR_Stop == "aus")].to_string(index=False))
print("\nMedian PF je TF x EMA:"); print(R.pivot_table(index="TF", columns="EMA", values="PF", aggfunc="median").round(2).to_string())
top = R.sort_values("PF_L", ascending=False).head(15); print(f"\nTop 15 nach PF Lernen -> PF Test Median {top.PF_T.median():.2f}"); print(top.to_string(index=False))
K = []
for tf, ema, mr, ve, sa, nm in ((3, 12, 1.1, 2, 0, "Video-Einstellung 3m"), (5, 12, 1.1, 2, 0, "Video-Einstellung 5m")) + tuple((int(t.TF), int(t.EMA), (0 if t.max_rel_ATR == "aus" else t.max_rel_ATR), (99 if t.Versuche == "unbegrenzt" else int(t.Versuche)), (0 if t.ATR_Stop == "aus" else 2), f"Bester Lernen #{k+1}") for k, t in enumerate(top.head(3).itertuples())):
    r = lauf(B[tf], ema, mr, ve, sa); K.append(kennzahlen([q[1] * 2 for q in r], [q[0] for q in r], alle, f"{nm} (TF {tf}, EMA {ema})"))
print("\nKennzahlen (1 MNQ, $):"); print(pd.DataFrame(K).to_string(index=False))
