# Runde 149: Lucid-50K-Auszahlungen 2026 fuer A, B, und A+B (zwei Konten bzw. ein Paket-Konto).
# A = Pine-Voreinstellung A (Box 09:15-09:30, 3m-Schluss, Staerke |Trend|>=3, Trail 20/10, flat 12:00, Max-Stop 150) auf ECHTEN MNQ-Ticks 2026.
# B = Voreinstellung B (r148, 1m-Kerzen, Ziel 3R, flat 16:10) + 25.09. aus TradingView.
# Lucid-Regeln wie r148. Paket = beide Strategien auf EINEM Konto (Tagesergebnisse addiert; braucht ein kombiniertes Skript, da Tradovate netto fuehrt).
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd, numba, r129, r130
src = open("nacht/r130.py").read(); a = src.index("@numba.njit"); b = src.index("TAGE = None")
g = {"np": np, "numba": numba, "TICK": 0.25}; exec(src[a:b].replace("cache=True", "cache=False").replace("if d * trend_v[k] < tmin", "if abs(trend_v[k]) < tmin"), g); tag_sim_st = g["tag_sim"]
TG = r129.lade(); A = []
for tag, tm, px, trm, trv in TG:
    for r in tag_sim_st(tm, px, trm, trv, 555 * 60000, 570 * 60000, 690 * 60000, 720 * 60000, 3 * 60000, 1, 3, 0.0, 20.0, 10.0, 150.0):
        A.append((tag, (r[4] - r[3]) * r[2] * 2.0 - 2.48))
A = pd.DataFrame(A, columns=["tag", "usd"])
import re
B = pd.DataFrame(re.findall(r"(\d\d-\d\d) ([+-]\d+)", open("nacht/r148.log").read().split("Trades: ")[1].split("\n")[0]), columns=["tag", "usd"]); B["usd"] = B.usd.astype(float)
B["tag"] = "2026-" + B.tag
tage = pd.bdate_range("2026-01-02", "2026-09-25").strftime("%Y-%m-%d")
dA = A.groupby("tag").usd.sum().reindex(tage, fill_value=0.0); dB = B.groupby("tag").usd.sum().reindex(tage, fill_value=0.0)
pf = lambda u: u[u > 0].sum() / -u[u < 0].sum()
print(f"A (echte Ticks, bis {A.tag.max()}): {len(A)} Trades, Treffer {(A.usd > 0).mean():.0%}, PF {pf(A.usd):.2f}, Netto je Kontrakt {A.usd.sum():+,.0f} $")
print(f"B (1m-Kerzen): {len(B)} Trades, Treffer {(B.usd > 0).mean():.0%}, PF {pf(B.usd):.2f}, Netto je Kontrakt {B.usd.sum():+,.0f} $")
print(f"Tage mit Trade: A {int((dA != 0).sum())}, B {int((dB != 0).sum())}, beide am selben Tag {int(((dA != 0) & (dB != 0)).sum())}\n")
EVAL = 140
def lucid(x):
    ph = "eval"; bal = hoch = best = 0.0; gt = 0; evals = 1; aus = []; log = []
    for tag, v in zip(tage, x):
        if v == 0: continue
        bal += v; best = max(best, v); hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0):
            log.append(f"{tag[5:]} {'Eval' if ph == 'eval' else 'Funded'} geplatzt"); ph = "eval"; bal = hoch = best = 0.0; gt = 0; evals += 1; continue
        if ph == "eval":
            if bal >= 3000 and best <= 0.5 * bal: log.append(f"{tag[5:]} bestanden"); ph = "funded"; bal = hoch = 0.0; gt = 0
        else:
            gt += v >= 150
            if gt >= 5 and bal >= 1000:
                b_ = min(0.5 * bal, 2000); aus.append(0.9 * b_); log.append(f"{tag[5:]} AUSZAHLUNG {0.9 * b_:,.0f}"); bal -= b_; hoch = max(bal, 0); gt = 0
    return len(aus), sum(aus), evals, ph, log
def zeile(nm, x):
    n, s, ev, ph, log = lucid(x); print(f"{nm:34s}: {n} Auszahlungen = {s:6,.0f} $ | Evals {ev} ({ev * EVAL} $) | netto {s - ev * EVAL:+7,.0f} $ | Ende: {ph}"); print("      " + " | ".join(log)); return s - ev * EVAL
print("== Einzeln")
for K in (2, 4, 6, 8): zeile(f"A allein, {K} MNQ", dA.to_numpy() * K)
for K in (2, 3, 4): zeile(f"B allein, {K} MNQ", dB.to_numpy() * K)
print("\n== Zwei getrennte Konten (A-Konto + B-Konto)")
for KA, KB in ((4, 2), (6, 2), (8, 2), (6, 3), (8, 4)):
    print(f"-- A {KA} MNQ + B {KB} MNQ:"); s = zeile("   Konto A", dA.to_numpy() * KA) + zeile("   Konto B", dB.to_numpy() * KB); print(f"   SUMME netto {s:+,.0f} $")
print("\n== Paket auf EINEM Konto (braucht kombiniertes Skript)")
for KA, KB in ((4, 2), (6, 2), (6, 3), (8, 2), (8, 4)): zeile(f"Paket A {KA} + B {KB} MNQ", dA.to_numpy() * KA + dB.to_numpy() * KB)
