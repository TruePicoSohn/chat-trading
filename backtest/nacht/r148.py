# Runde 148: Lucid-50K-Auszahlungen seit 2026 fuer Pine-Voreinstellung B (Box 09:30-09:45, erster 1m-Ausbruch bis 10:45, Staerke>=3, Max-Stop 150,
# Ziel 3R, flat 16:10), 1m-Kerzen MNQ 02.01.-24.09.2026 + 25.09. aus TradingView-Liste (-1.033 $ bei 4 MNQ = -258 $/Kontrakt).
# Ablauf wie echt: Eval startet 02.01.; Eval: EOD-Drawdown 2.000 (Grenze steigt bis Startsaldo), Ziel +3.000, Konsistenz: bester Tag <= 50 % des Gewinns.
# Funded: Auszahlung wenn >= 5 Gewinntage (>= 150 $) seit letzter Auszahlung und Gewinn >= 1.000: 50 % vom Gewinn, max. 2.000, davon 90 % an dich.
# Konto geplatzt -> am naechsten Tag neue Eval (Gebuehr gezaehlt). Varianten 1-4 Kontrakte.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, bib
from r147 import simb
d, S, ctx = bib.signale("MNQ"); R, B, r60, tt = bib.filter_minute("MNQ", d, S, ctx)
j, dr, st = (np.asarray(x) for x in S["ORB NYSE 09:30 15m"]); ok = (np.abs(tt[j]) >= 3) & (st >= 4) & (st <= 150)
t, o, h, l, c = (d[x].to_numpy() for x in "tohlc"); nm = d.nymin.to_numpy().astype(np.int64)
r = simb(t, o, h, l, c, nm, j[ok], dr[ok].astype(np.int64), st[ok], 3.0, 0.0, 0.0, 0.25, 2.0, 2.48); k = ~np.isnan(r[:, 0])
T = pd.DataFrame({"tag": pd.to_datetime(r[k, 1], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d"), "usd": r[k, 0]})
T = T[T.tag >= "2026-01-01"]; T = pd.concat([T, pd.DataFrame({"tag": ["2026-09-25"], "usd": [-1032.96 / 4]})]).reset_index(drop=True)
tage = pd.bdate_range("2026-01-02", "2026-09-25").strftime("%Y-%m-%d"); tg = T.groupby("tag").usd.sum().reindex(tage, fill_value=0.0)
print(f"Trades 2026: {len(T)} | Netto je Kontrakt {T.usd.sum():+,.0f} $ | Treffer {(T.usd > 0).mean():.0%}\n")
print("Trades:", " | ".join(f"{a[5:]} {b:+.0f}" for a, b in zip(T.tag, T.usd)), "\n")
EVAL = 140
for K in (1, 2, 3, 4):
    x = tg.to_numpy() * K; ph = "eval"; bal = hoch = best = 0.0; gt = 0; evals = 1; aus = []; log = []
    for i, (tag, v) in enumerate(zip(tage, x)):
        if v == 0: continue
        bal += v; best = max(best, v); hoch = max(hoch, bal); grenze = min(hoch - 2000, 0)
        if bal <= grenze:
            log.append(f"{tag} {'Eval' if ph == 'eval' else 'Funded'} geplatzt"); ph = "eval"; bal = hoch = best = 0.0; gt = 0; evals += 1; continue
        if ph == "eval":
            if bal >= 3000 and best <= 0.5 * bal: log.append(f"{tag} Eval bestanden"); ph = "funded"; bal = hoch = 0.0; gt = 0
        else:
            gt += v >= 150
            if gt >= 5 and bal >= 1000:
                b = min(0.5 * bal, 2000); aus.append((tag, 0.9 * b)); log.append(f"{tag} AUSZAHLUNG {0.9 * b:,.0f} $"); bal -= b; hoch = max(bal, 0); gt = 0
    print(f"== {K} MNQ: {len(aus)} Auszahlungen = {sum(a for _, a in aus):,.0f} $ | Evals gekauft {evals} (~{evals * EVAL} $) | Stand Ende: {ph}, Saldo {bal:+,.0f} $")
    print("   " + " | ".join(log))
