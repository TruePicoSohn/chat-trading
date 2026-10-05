# Runde 419 (Nutzer: Kontraktzahl fuer Prop-Firm 50K mit 2.000 $ Max-Drawdown; Live 1.000 $ Start mit festen bzw. prozentual wachsenden Kontrakten).
#   Grundlage: Walk-Forward-Trades von r417 (CHoCH auf 1-Min-Renko, Limit-Einstieg auf Steinpreis, Stop auf 1-Min-Schluss + Notstop 3x), Apr-Sep 2026,
#   aus den gespeicherten r416-Ergebnissen (gleiche Auswahlregel wie r417). Kosten je MNQ: 1 $ + Schlupf bereits drin.
#   Prop: Drawdown nachlaufend vom hoechsten Tagesschluss-Kontostand (EOD-Trailing), stoppt beim Startkontostand + 100 $ (dann fest), Verstoss nach jedem Trade geprueft. Live: Ruin = Konto < 200 $.
#   Historischer Verlauf + Monte-Carlo (2.000 Laeufe, Handelstage zufaellig neu gemischt, 60 bzw. 126 Tage).
import numpy as np, pandas as pd, itertools, os
Z = pd.Timestamp("2026-01-02"); TK = 0.25
G16 = [(b, L, em_, tf, sl, be) for b in (4.0, 5.0, 6.0, 8.0) for L in (3, 5, 7) for em_ in (1, 2) for tf in (1, 3, 5) for sl in (2.0, 3.0, 4.0) for be in (0.0, 3.0, 5.0)]
G17 = [(b, L, 2, 1, sl, be) for b in (5.0, 6.0, 8.0) for L in (5, 7) for sl in (2.0, 3.0) for be in (0.0, 5.0)]
def pf(v): v = np.asarray(v); return v[v > 0].sum() / max(-v[v <= 0].sum(), 1e-9)
RES = []
for g in G17:
    z = np.load(f"nacht/r416_erg/{G16.index(g)}.npz"); t = z["t"]
    RES.append((z["r"], t, np.array([(Z + pd.Timedelta(minutes=int(x))).strftime("%Y-%m") for x in t])))
um = sorted(set(np.concatenate([x[2] for x in RES]))); rows = []
for i in range(3, len(um)):
    best = (0.0, -1)
    for c in range(len(G17)):
        x = RES[c][0][np.isin(RES[c][2], um[i - 3:i])] * 2 - 1.0
        if len(x) >= 60: best = max(best, (pf(x), c))
    c = best[1]; r, t, m = RES[c]; sel = m == um[i]
    for pk, tt in zip(r[sel], t[sel]):
        rows.append(dict(zeit=Z + pd.Timedelta(minutes=int(tt)), pkt=pk, pnl1=pk * 2 - 1.0, risiko_pkt=G17[c][4] * G17[c][0], monat=um[i]))
T = pd.DataFrame(rows).sort_values("zeit").reset_index(drop=True)
T["tag"] = (T.zeit + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")          # Handelstag beginnt 18:00 NY
tage = sorted(T.tag.unique()); TAGE = [T[T.tag == d] for d in tage]
print(f"Walk-Forward-Trades {len(T)} an {len(tage)} Handelstagen ({tage[0]}..{tage[-1]}) | PF {pf(T.pnl1):.3f} | {T.pnl1.sum() / len(tage):+.1f} $/Tag je MNQ | Risiko je Trade (Stop) {T.risiko_pkt.min():g}-{T.risiko_pkt.max():g} Pkt", flush=True)
def prop(tagliste, n, dd=2000.0, ziel=None):
    bal = 50000.0; hoch = bal; minimum = 0.0
    for d in tagliste:
        for x in d.pnl1.values:
            bal += x * n
            if bal <= min(hoch - dd, 50000.0 + 100.0): return bal - 50000, True, minimum   # Grenze laeuft nach, bis sie den Start (+100 $) erreicht, dann fest
            minimum = min(minimum, bal - hoch)
        hoch = max(hoch, bal)                                            # EOD-Trailing
        if ziel is not None and bal - 50000 >= ziel: return bal - 50000, False, minimum
    return bal - 50000, False, minimum
rng = np.random.default_rng(7)
print("\n=== PROP-FIRM 50K, max. Drawdown 2.000 $ (nachlaufend vom hoechsten Tagesschluss, fest ab Start+100 $) ===")
print(" MNQ | historisch Apr-Sep: Gewinn / gesprengt? | Monte-Carlo 60 Handelstage: Gesprengt-Quote, Median-Gewinn, 10%-schlechtester | Eval-Ziel +3.000 $: erreicht vor Sprengung")
for n in (1, 2, 3, 4, 5, 6, 8, 10):
    g, x, mn = prop(TAGE, n)
    mc = [prop([TAGE[k] for k in rng.integers(0, len(TAGE), 60)], n) for _ in range(2000)]
    ev = [prop([TAGE[k] for k in rng.integers(0, len(TAGE), 120)], n, ziel=3000) for _ in range(2000)]
    gs = np.array([a for a, b, c in mc]); fl = np.mean([b for a, b, c in mc]); ziel_ok = np.mean([(not b) and a >= 3000 for a, b, c in ev])
    print(f" {n:3d} | {g:+9.0f} $ {'GESPRENGT' if x else 'ok':9s} (tiefster Ruecksetzer {mn:+.0f} $) | {fl:5.1%} gesprengt, Median {np.median(gs):+7.0f} $, 10% {np.quantile(gs, 0.1):+7.0f} $ | {ziel_ok:5.1%}", flush=True)
def live(tagliste, modus, wert, start=1000.0, marg=100.0, maxk=50):
    bal = start; hoch = start; mdd = 0.0; ks = []
    for d in tagliste:
        for x, rp in zip(d.pnl1.values, d.risiko_pkt.values):
            if modus == "fest": n = wert
            else: n = max(1, int(bal * wert / 100 // (rp * 2)))
            n = int(min(n, maxk, max(bal // marg, 0)))
            if n < 1: return bal, True, mdd, ks
            ks.append(n); bal += x * n; hoch = max(hoch, bal); mdd = min(mdd, (bal - hoch) / hoch)
            if bal < 200: return bal, True, mdd, ks
    return bal, False, mdd, ks
print("\n=== LIVE-KONTO 1.000 $ Start (Margin 100 $ je MNQ, max. 50 MNQ, Ruin = Konto < 200 $) ===")
print(" Variante | historisch Apr-Sep: Endkonto, max. Rueckgang, Kontrakte min-max | Monte-Carlo 126 Tage: Ruin-Quote, Median-Endkonto, 10%-schlechtester, 90%-bester")
for modus, wert, nm in (("fest", 1, "fest 1 MNQ"), ("fest", 2, "fest 2 MNQ"), ("prozent", 1, "1 % Risiko je Trade"), ("prozent", 2, "2 % Risiko je Trade"), ("prozent", 3, "3 % Risiko je Trade"), ("prozent", 5, "5 % Risiko je Trade")):
    b, ru, mdd, ks = live(TAGE, modus, wert)
    mc = [live([TAGE[k] for k in rng.integers(0, len(TAGE), 126)], modus, wert) for _ in range(2000)]
    eb = np.array([a for a, r_, m_, k_ in mc]); rq = np.mean([r_ for a, r_, m_, k_ in mc])
    print(f" {nm:20s} | {b:9.0f} $ {'RUIN' if ru else '    '} {mdd:6.0%} {min(ks) if ks else 0}-{max(ks) if ks else 0} | {rq:5.1%} Ruin, Median {np.median(eb):9.0f} $, 10% {np.quantile(eb, 0.1):8.0f} $, 90% {np.quantile(eb, 0.9):9.0f} $", flush=True)
T.to_csv("nacht/r419_wf_trades.csv", index=False)
