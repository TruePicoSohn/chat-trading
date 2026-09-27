# Runde 241: BTC EINHEITLICHER NEUTEST (Binance BTCUSDT 1m 2019-01..2026-09). Kandidaten:
#  K  Kapitulations-Kauf (60-Min-Rendite <= -4 x Sigma, Sigma = Std der 1m-Renditen 7 Tage x sqrt(60)), Kauf naechste Minute, 60 Min halten, Sperre 60 Min
#  H  verbesserte Hoss (VWAP-2-Band, RSI<30, Long/Short-Ratio unteres 20 %, Funding unter 90T-Mittel; Limit; TP 0,6 %, SL 3,5 %, 6 h)  [ab 12/2021]
#  RS RSI2 5/95 GEGEN (=Trendfolge) 60m, RTH-Zeit, Stop 2 ATR, raus 16:00 NY   |  Z  Zufalls-Long 60 Min (Kontrolle)
# Kosten: "Boerse" 6 Bp je Runde (Hoss: Maker 2,7/Taker 5 Bp je Seite), "CFD" 12 Bp je Runde. Lernen 2019-22 | Pruefen 2023-24 | Test 2025-26.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
exec(open("nacht/r239.py").read().split("PER = lambda")[0])                  # Daten, VWAP, RSI, Funding, LSR, lauf()
r1 = np.r_[0, np.diff(np.log(C))]; sig7 = pd.Series(r1).rolling(7 * 1440, min_periods=1440).std().shift(1).to_numpy() * np.sqrt(60)
ret60 = np.log(C / np.r_[np.full(60, C[0]), C[:-60]]); zk = ret60 / sig7
PERf = lambda i: 0 if JAHR[i] <= 2022 else (1 if JAHR[i] <= 2024 else 2)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-12)
def halten(sig, n, kosten_bp):
    out = []; i = 1500; N = len(C)
    while i < N - n - 2:
        if sig[i]: out.append((i, (C[i + n] / O[i + 1] - 1) - kosten_bp / 1e4)); i += n + 60
        else: i += 1
    return out
def zeig(name, res):
    a = np.array(res); p = np.array([PERf(int(i)) for i in a[:, 0]]); r = a[:, 1]
    print(f"  {name:48s} N {len(r):5d} Treffer {(r > 0).mean():.0%} Ø {r.mean() * 1e4:+6.1f} Bp | PF " + " / ".join(f"{pf(r[p == q]):.2f} ({(p == q).sum()})" for q in range(3)) +
          f" | Wachstum bei 100 % Einsatz x{np.prod(1 + r):.2f}")
for kosten in (6, 12):
    print(f"\n=== Kosten {kosten} Bp je Runde ({'Boerse' if kosten == 6 else 'CFD'})")
    zeig("K Kapitulations-Kauf Z<=-4, 60 Min", halten(zk <= -4, 60, kosten))
    zeig("K Kapitulations-Kauf Z<=-3,5, 60 Min", halten(zk <= -3.5, 60, kosten))
    rng = np.random.default_rng(1); rz = np.zeros(len(C), bool); rz[rng.choice(np.arange(1500, len(C) - 100), 800, replace=False)] = True
    zeig("Z Zufalls-Long 60 Min (Kontrolle)", halten(rz, 60, kosten))
    fm, ft = (0.00027, 0.0005) if kosten == 6 else (0.0006, 0.0006)
    sigH = (C < vw - 2 * sd) & (RSI < 30) & (LSR < LQ20) & (FR < FM)
    zeig("H verbesserte Hoss (LSR 20 %, Funding)", [(i, r) for i, r in lauf(O, H, L, C, sigH, 0.006, 0.035, 360, fm, ft)])
print("\nBewertung: ein Kandidat zaehlt nur, wenn PF > 1 in allen drei Zeitraeumen UND deutlich besser als die Zufalls-Kontrolle.")
