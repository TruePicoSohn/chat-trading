# r573: >100 weitere Indikatoren (TA-Lib) EINZELN, gleiches 16-Jahre-Protokoll wie r571 (gepruefte Maschine ict_lib v2):
#   NQ 2010-2018 (Kosten/R-Grenzen kursproportional zum Rohkurs) | MNQ 2019-2022 | MNQ 2023-2026; Gegenrichtung als Zufallskontrolle.
# Signal am Schluss einer 5-/15-Min-Kerze, Markt zur naechsten Minute, 09:45-15:00 NY, Stop 1 ATR14, Ziel 2R oder 15:55.
# Regeln je Indikator-Typ (vor dem Lauf festgelegt): Oszillator mit Grenzen -> Rueckkehr aus der Zone (Mean Reversion); Nulllinien-Oszillator -> Kreuz folgen;
# gleitende Durchschnitte (14 Arten x 20/50) -> Kurs kreuzt folgen; Baender -> Rueckkehr in das Band; SAR -> Wechsel folgen; Volumen -> Kreuz mit eigenem EMA20;
# Zyklus -> HT_SINE-Kreuz bzw. Trendmodus + Kreuz HT_TRENDLINE; Kerzenmuster (61) -> Mustersignal folgen.
# VORAB FESTGELEGT: bestanden = PF >= 1,10 in allen drei Zeitraeumen und N >= 100 je Zeitraum. Kalibrierung: bestandene "gegen" = Zufallsniveau.
import sys, itertools, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, talib as ta
import ict_lib as I
exec(open("nacht/r571_indikatoren.py").read().split('ZEITRAEUME = (')[0].replace("def daten(pfad):", "def daten_alt(pfad):"))

def katalog(o, h, l, c, v):
    S = {}; f = lambda x: np.asarray(x, dtype=np.float64)
    def mr(name, x, lo, hi): x = f(x); S[name] = np.where(kreuz_auf(x, lo), 1, np.where(kreuz_ab(x, hi), -1, 0))
    def null(name, x): x = f(x); S[name] = np.where(kreuz_auf(x, 0), 1, np.where(kreuz_ab(x, 0), -1, 0))
    def kreuz_ma(name, ma): d = c - f(ma); S[name] = np.where(kreuz_auf(d, 0), 1, np.where(kreuz_ab(d, 0), -1, 0))
    mr("RSI14 30/70", ta.RSI(c, 14), 30, 70); mr("RSI7 20/80", ta.RSI(c, 7), 20, 80); mr("RSI21 35/65", ta.RSI(c, 21), 35, 65)
    mr("CMO14 -50/50", ta.CMO(c, 14), -50, 50); mr("MFI14 20/80", ta.MFI(h, l, c, v, 14), 20, 80); mr("STOCH k 20/80", ta.STOCH(h, l, c)[0], 20, 80)
    mr("STOCHF k 20/80", ta.STOCHF(h, l, c)[0], 20, 80); mr("STOCHRSI 20/80", ta.STOCHRSI(c)[0], 20, 80); mr("ULTOSC 30/70", ta.ULTOSC(h, l, c), 30, 70)
    mr("WILLR -80/-20", ta.WILLR(h, l, c), -80, -20); mr("CCI14 -100/100", ta.CCI(h, l, c, 14), -100, 100); mr("CCI50 -100/100", ta.CCI(h, l, c, 50), -100, 100)
    mr("AROONOSC -50/50", ta.AROONOSC(h, l, 25), -50, 50); mr("BOP-SMA14 -0.3/0.3", ta.SMA(ta.BOP(o, h, l, c), 14), -0.3, 0.3)
    null("APO 12/26", ta.APO(c, 12, 26)); null("PPO 12/26", ta.PPO(c, 12, 26)); null("MACD-Hist", ta.MACD(c)[2]); null("MACDFIX-Hist", ta.MACDFIX(c)[2])
    null("MOM10", ta.MOM(c, 10)); null("MOM30", ta.MOM(c, 30)); null("ROC10", ta.ROC(c, 10)); null("TRIX15", ta.TRIX(c, 15)); null("CMO14 0", ta.CMO(c, 14))
    null("AROONOSC 0", ta.AROONOSC(h, l, 25)); null("DI-Differenz", f(ta.PLUS_DI(h, l, c, 14)) - f(ta.MINUS_DI(h, l, c, 14))); null("LINREG-Steigung14", ta.LINEARREG_SLOPE(c, 14))
    null("LINREG-Steigung50", ta.LINEARREG_SLOPE(c, 50)); null("ADOSC", ta.ADOSC(h, l, c, v)); null("BOP-SMA14 0", ta.SMA(ta.BOP(o, h, l, c), 14))
    null("PPO 5/35", ta.PPO(c, 5, 35)); null("MACD 5/35/5-Hist", ta.MACD(c, 5, 35, 5)[2])
    for p in (20, 50):
        for name, fn in (("SMA", ta.SMA), ("EMA", ta.EMA), ("WMA", ta.WMA), ("DEMA", ta.DEMA), ("TEMA", ta.TEMA), ("TRIMA", ta.TRIMA), ("KAMA", ta.KAMA),
                         ("T3", ta.T3), ("MIDPOINT", ta.MIDPOINT), ("TSF", ta.TSF), ("LINEARREG", ta.LINEARREG)):
            kreuz_ma(f"Kurs x {name}{p}", fn(c, p))
        kreuz_ma(f"Kurs x MIDPRICE{p}", ta.MIDPRICE(h, l, p))
    kreuz_ma("Kurs x HT_TRENDLINE", ta.HT_TRENDLINE(c)); kreuz_ma("Kurs x MAMA", ta.MAMA(c)[0])
    up, mid, lo = ta.BBANDS(c, 20, 2, 2); S["BBANDS 20/2 Rueckkehr"] = np.where(kreuz_auf(c - f(lo), 0), 1, np.where(kreuz_ab(c - f(up), 0), -1, 0))
    up, mid, lo = ta.BBANDS(c, 50, 2.5, 2.5); S["BBANDS 50/2.5 Rueckkehr"] = np.where(kreuz_auf(c - f(lo), 0), 1, np.where(kreuz_ab(c - f(up), 0), -1, 0))
    for name, sar in (("SAR", ta.SAR(h, l)), ("SAREXT", ta.SAREXT(h, l))):
        sr = np.sign(c - np.abs(f(sar))); S[f"{name}-Wechsel"] = np.where((sr == 1) & (np.r_[0, sr[:-1]] == -1), 1, np.where((sr == -1) & (np.r_[0, sr[:-1]] == 1), -1, 0))
    obv = f(ta.OBV(c, v)); null("OBV x EMA20", obv - f(ta.EMA(obv, 20))); ad = f(ta.AD(h, l, c, v)); null("AD x EMA20", ad - f(ta.EMA(ad, 20)))
    sine, lead = ta.HT_SINE(c); null("HT_SINE-Kreuz", f(sine) - f(lead))
    tm = f(ta.HT_TRENDMODE(c)); d = c - f(ta.HT_TRENDLINE(c)); S["HT Trendmodus + Kreuz"] = np.where((tm == 1) & kreuz_auf(d, 0), 1, np.where((tm == 1) & kreuz_ab(d, 0), -1, 0))
    natr = f(ta.NATR(h, l, c, 14)); exp_ = kreuz_auf(natr - f(ta.SMA(natr, 50)), 0); S["NATR-Ausdehnung folgen"] = np.where(exp_, np.sign(c - o), 0)
    for fn in ta.get_function_groups()["Pattern Recognition"]:
        S[fn.replace("CDL", "Muster ")] = np.sign(f(getattr(ta, fn)(o, h, l, c)))
    return {k: np.nan_to_num(v_, nan=0.0).astype(np.int64) for k, v_ in S.items()}

def daten(pfad):
    D = I.lade_daten(pfad); R = pd.read_parquet(pfad, columns=["v", "c"]); D["V"] = R.v.to_numpy(np.float64); D["CROH"] = R.c.to_numpy(np.float64)
    TF = {}
    for tf in (5, 15):
        o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); v = np.add.reduceat(D["V"], i0)
        pc = np.r_[c[0], c[:-1]]; tr = np.maximum(np.maximum(h - l, np.abs(h - pc)), np.abs(l - pc)); atr = pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().to_numpy()
        TF[tf] = (katalog(o, h, l, c, v), atr, c, i0, i1)
    return D, TF

ZEITRAEUME = (("NQ 2010-18", "nq", (2010, 2018), True), ("MNQ 2019-22", "mnq", (2019, 2022), False), ("MNQ 2023-26", "mnq", (2023, 2026), False))
if __name__ == "__main__":
    t0 = time.time()
    DS = {"nq": daten("daten/nq_1m_db.parquet"), "mnq": daten("daten/mnq_1m_db.parquet")}; namen = list(DS["mnq"][1][5][0].keys())
    print(f"{len(namen)} Indikator-Signale berechnet ({time.time() - t0:.0f}s)", flush=True)
    zeilen = []
    for name, tf, rr in itertools.product(namen, (5, 15), (2.0, 0.0)):
        z = {"Indikator": name, "TF": f"{tf}m", "Ziel": f"{rr:g}R" if rr else "15:55"}
        for zr, key, jahre, skal in ZEITRAEUME:
            D, TF = DS[key]; su = setups(D, TF, tf, name, rr)
            if len(su[0]) == 0:
                for vn in ("mit", "gegen"): z[f"{vn} N {zr}"] = 0; z[f"{vn} PF {zr}"] = np.nan
                continue
            r = lauf(D, su, jahre, skal)
            for v, vn in ((0, "mit"), (1, "gegen")):
                x = r[v][0]; z[f"{vn} N {zr}"] = len(x); z[f"{vn} PF {zr}"] = round(pf(x), 2) if len(x) else np.nan
        zeilen.append(z)
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r573_talib.csv", index=False)
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300)
    print(f"Varianten: {len(R)} ({len(namen)} Signale x 2 Zeitebenen x 2 Ziele), Laufzeit {time.time() - t0:.0f}s")
    for vn in ("mit", "gegen"):
        pfc = [f"{vn} PF {zr}" for zr, *_ in ZEITRAEUME]; nc = [f"{vn} N {zr}" for zr, *_ in ZEITRAEUME]
        ok = (R[pfc] >= 1.10).all(axis=1) & (R[nc] >= 100).all(axis=1)
        print(f"\n{vn}: BESTANDEN {ok.sum()} von {len(R)}")
        if ok.sum(): print(R.loc[ok, ["Indikator", "TF", "Ziel"] + pfc + nc].to_string(index=False))
        X = R[(R[nc] >= 100).all(axis=1)].assign(minPF=lambda d: d[pfc].min(axis=1)).sort_values("minPF", ascending=False)
        print(f"  beste 12 ({vn}) nach schwaechstem Zeitraum:"); print(X[["Indikator", "TF", "Ziel"] + pfc + ["minPF"]].head(12).to_string(index=False))
    for vn in ("mit", "gegen"):
        pfc = [f"{vn} PF {zr}" for zr, *_ in ZEITRAEUME]; print(f"\nMedian-PF aller Varianten ({vn}):", R[pfc].median().round(2).to_dict())
