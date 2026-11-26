# r644: ECHTER Aussertest 2013-2020 (nie gesehen) fuer die r643-Auswahl und die Trendfolge-Landschaft. Vorab: nacht/r644_vorab.json. NUR TICKS.
# 5-s-Raster jetzt aus allen HistData-Gold-Ticks 2013-2026 (Datenrepo histdata/XAUUSD_ticks); Motor/Regeln unveraendert aus r643 (sim4, intraday, Bid/Ask).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r643_gold_landschaft.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
for k in ("t", "BO", "BH", "BL", "AO", "AH", "AL", "TSR", "DAYR", "FLAT", "EIN_SPAET", "JAHR_TAG", "OZ", "kerzen", "atr", "ema", "kreuz", "ereignisse", "sim4", "AUS", "TFS", "FILT", "VOL"):
    globals()[k] = g[k]
PER = (("O 2013-20", 2013, 2020), ("Baer 2013-15", 2013, 2015), ("E 2021-23", 2021, 2023), ("T 2024-26", 2024, 2026))

def kz3(rows, side, pnl):
    jahr = JAHR_TAG[DAYR[rows]]; usd = pnl * OZ; r = {}
    for nm, j0, j1 in PER:
        mk = (jahr >= j0) & (jahr <= j1); x = usd[mk]; key = nm.split()[0]
        r[f"{key}_N"] = int(mk.sum()); r[f"{key}_PF"] = round(x[x > 0].sum() / max(-x[x < 0].sum(), 1e-9), 3) if mk.sum() > 4 else np.nan; r[f"{key}_usd"] = round(x.sum())
        for sn, sv in (("L", 1), ("S", -1)):
            y = usd[mk & (side == sv)]; r[f"{key}_PF_{sn}"] = round(y[y > 0].sum() / max(-y[y < 0].sum(), 1e-9), 3) if len(y) > 4 else np.nan
    r["jahre"] = {int(j): round(usd[jahr == j].sum()) for j in range(2013, 2027)}; return r

if __name__ == "__main__":
    pd.set_option("display.width", 260); pd.set_option("display.max_columns", 40)
    print(f"5-s-Zeilen {len(t):,}: {pd.to_datetime(t[0], unit='s')} .. {pd.to_datetime(t[-1], unit='s')}", flush=True)
    z = []; rng = np.random.default_rng(644); AUSW = None
    for tfn, m in TFS:
        K = kerzen(m); o, h, l, c = (K[x].astype(np.float64) for x in ("o", "h", "l", "c")); nb = len(c); a = atr(h, l, c); vr = a / np.maximum(atr(h, l, c, 100), 1e-12)
        e = {n_: ema(c, n_) for n_ in (10, 30, 20, 50, 90, 100, 200, 400)}; mb = pd.Series(c).rolling(20).mean().to_numpy(); sd = pd.Series(c).rolling(20).std().to_numpy(); macd = ema(c, 12) - ema(c, 26)
        SIG = {"EMA 10/30": kreuz(e[10], e[30]), "EMA 20/50": kreuz(e[20], e[50]), "EMA 30/90": kreuz(e[30], e[90]),
               "Bollinger-Ausbruch": np.where(kreuz(c, np.nan_to_num(mb + 2 * sd)) == 1, 1, np.where(kreuz(c, np.nan_to_num(mb - 2 * sd)) == -1, -1, 0)), "MACD": kreuz(macd, ema(macd, 9))}
        for fl in FILT:
            tl, ts = c > e[fl], c < e[fl]
            for vn in VOL:
                vm = np.ones(nb, bool) if vn == "egal" else (vr > 1 if vn == "unruhig" else vr <= 1)
                for snm, sig in SIG.items():
                    eb, ed, ea, opp = ereignisse(sig, tl & vm, ts & vm, a)
                    for xn, mod, kk in AUS:
                        r_, s_, p_ = sim4(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, kk, EIN_SPAET)
                        rec = dict(Teil="A", TF=tfn, Signal=snm, Filter=fl, Vol=vn, Ausstieg=xn, **kz3(r_, s_, p_)); z.append(rec)
                        if (tfn, snm, fl, vn, xn) == ("30m", "EMA 20/50", 200, "ruhig", "S1"): AUSW = rec
            for sd_ in range(20):
                ev = rng.random(nb) < 0.02; sig = np.where(ev, np.where(tl, 1, np.where(ts, -1, 0)), 0)
                eb, ed, ea, opp = ereignisse(sig, np.ones(nb, bool), np.ones(nb, bool), a)
                for xn, mod, kk in AUS:
                    r_, s_, p_ = sim4(eb, ed, ea, opp, K["first"], nb, BO, BH, BL, AO, AH, AL, TSR, DAYR, FLAT, mod, kk, EIN_SPAET)
                    z.append(dict(Teil="B", TF=tfn, Signal=f"Muenze {sd_}", Filter=fl, Vol="egal", Ausstieg=xn, **kz3(r_, s_, p_)))
        print(f"{tfn} fertig", flush=True)
    E = pd.DataFrame(z); E.drop(columns=["jahre"]).to_csv("nacht/r644_aussertest.csv.gz", index=False)
    w = AUSW; jp = sum(v > 0 for j, v in w["jahre"].items() if 2013 <= j <= 2020)
    best = w["O_PF"] >= 1.15 and jp >= 5 and w["O_PF_L"] > 1 and w["O_PF_S"] > 1
    print(f"\nAUSWAHL (30m | EMA 20/50 | EMA200 | ruhig | Stop 1 ATR):")
    for nm, j0, j1 in PER:
        k_ = nm.split()[0]; print(f"  {nm:<13}: N {w[k_ + '_N']}, PF {w[k_ + '_PF']} ({w[k_ + '_usd']:+,} $ je 10 oz), Long {w[k_ + '_PF_L']} / Short {w[k_ + '_PF_S']}")
    print(f"  Jahre $: {w['jahre']} -> 2013-20 im Plus: {jp}/8\n  URTEIL AUSWAHL: {'BESTANDEN' if best else 'NICHT bestanden'}")
    A = E[E.Teil == "A"]; B = E[E.Teil == "B"]; anteil = lambda X, k_: 100 * ((X[k_ + "_PF"] >= 1.1) & (X[k_ + "_N"] >= 50)).mean()
    print("\nLANDSCHAFT Anteil PF >= 1,1 (N >= 50) je Zeitraum: echt vs. Muenze+Trend")
    for nm, _, _ in PER:
        k_ = nm.split()[0]; print(f"  {nm:<13}: echt {anteil(A, k_):5.1f} % (Median-PF {A[k_ + '_PF'].median():.2f}) | Muenze+Trend {anteil(B, k_):5.1f} % (Median-PF {B[k_ + '_PF'].median():.2f})")
    alle3 = ((A.O_PF >= 1.1) & (A.E_PF >= 1.1) & (A.T_PF >= 1.1)).mean() * 100; alle3b = ((B.O_PF >= 1.1) & (B.E_PF >= 1.1) & (B.T_PF >= 1.1)).mean() * 100
    print(f"  in ALLEN drei Zeitraeumen PF >= 1,1: echt {alle3:.1f} % | Muenze+Trend {alle3b:.1f} %")
    for dim in ("TF", "Signal", "Filter", "Vol", "Ausstieg"):
        G = A.groupby(dim).agg(O_PF=("O_PF", "median"), Baer_PF=("Baer_PF", "median"), E_PF=("E_PF", "median"), T_PF=("T_PF", "median"), O_L=("O_PF_L", "median"), O_S=("O_PF_S", "median"))
        print(f"\nje {dim} (Median-PF):\n{G.round(2).to_string()}")
    T3 = A[(A.O_PF >= 1.1) & (A.E_PF >= 1.1) & (A.T_PF >= 1.1) & (A.O_N >= 100)].sort_values("O_PF", ascending=False)
    print(f"\nVarianten mit PF >= 1,1 in allen drei Zeitraeumen (N 2013-20 >= 100): {len(T3)}")
    print(T3[["TF", "Signal", "Filter", "Vol", "Ausstieg", "O_N", "O_PF", "Baer_PF", "E_PF", "T_PF", "O_PF_L", "O_PF_S"]].head(25).to_string(index=False))
