# r751b: wie r751, aber (1) nur Starts mit >= 12 Monaten Daten danach (01-11/2025) und (2) zusaetzlich der ganze FTMO-Plan:
# Gold aus dem MT5-Bericht des Nutzers + Index-System (R 1.250) + BTC (625 $) aus r748b, je Handelstag. FTMO-Regeln wie r748 (ftmo_p-Logik, streng).
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g1 = {"__name__": "modul"}; s1 = open("nacht/r751_gold_bericht_ftmo_dauer.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s1[:s1.index("def ftmo(")], g1)
T = g1["T"]
g = {"__name__": "modul"}; s2 = open("nacht/r748b_ftmo_krypto_klein.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s2[:s2.index('VAR = {"A ')], g)
KAL, tage, krypto_tage, T0 = g["KAL"], g["tage"], g["krypto_tage"], g["T0"]
nas = tage(1250, None); btc = krypto_tage(625, 0)
gold = [[] for _ in KAL]
for r in T.itertuples():
    p = int(np.searchsorted(KAL, (r.tag - T0).days)); n = 2 if r.teile == "ALT+NEU" else 1
    if p < len(KAL): gold[p].append((r.R * 625 * n, 625 * n))
dat = T0 + pd.to_timedelta(KAL, unit="D")
def lauf(tg, i0, puffer):
    """FTMO 100K ab Tag i0: Monate bis Phase 1, Freigabe, 1. Auszahlung (Neustart nach Bruch, streng: voller Stop darf Grenze nicht reissen)."""
    ph = 1; bal = 1e5; nt = 0; erst = None; t = {}; br = 0
    for i in range(i0, len(tg)):
        d = tg[i]
        if not d: continue
        st = bal; nt += 1; bruch = False
        for u, rk in d:
            boden = max(90000.0, st - 5000.0)
            if bal - rk < boden or bal + u < boden: bruch = True; break
            bal += u
        if bruch: br += 1; ph = 1; bal = 1e5; nt = 0; erst = None; continue
        if ph == 3 and erst is None: erst = KAL[i]
        if ph == 1 and bal >= 110000 and nt >= 4: ph = 2; bal = 1e5; nt = 0; t["p1"] = KAL[i]
        elif ph == 2 and bal >= 105000 and nt >= 4: ph = 3; bal = 1e5; nt = 0; t["p3"] = KAL[i]
        elif ph == 3 and erst is not None and KAL[i] - erst >= 14 and bal > 1e5 + puffer: t["a1"] = KAL[i]; t["b"] = 0.8 * (bal - 1e5 - puffer); break
    return {k: (v - KAL[i0]) / 30.44 if k != "b" else v for k, v in t.items()}, br
i_von = int(np.searchsorted(KAL, (pd.Timestamp("2025-01-01") - T0).days)); i_bis = int(np.searchsorted(KAL, (pd.Timestamp("2025-11-24") - T0).days))
starts = list(range(i_von, i_bis, 5))
for nm, tg in (("nur Gold (MT5-Bericht), 0,625 % je Teil", gold), ("Plan: Index + Gold (MT5) + BTC", [a + b + c for a, b, c in zip(nas, gold, btc)]),
               ("nur Gold (MT5-Bericht), 1 % je Teil", [[(u * 1.6, rk * 1.6) for u, rk in d] for d in gold])):
    for puffer, pl in ((10000.0, "mit 10.000 $ Puffer"), (0.0, "ohne Puffer")):
        R = [lauf(tg, i, puffer) for i in starts]
        def q(k): v = np.array([x[0].get(k, np.nan) for x in R]); return np.nanmedian(v), np.nanquantile(v, .75), 100 * np.mean(np.isnan(v))
        p1, p3, a1 = q("p1"), q("p3"), q("a1"); b = np.nanmedian([x[0].get("b", np.nan) for x in R]); ist = lauf(tg, i_von, puffer)[0]
        print(f"{nm:42s} {pl:20s}: Phase 1 {p1[0]:.1f} (75 %: {p1[1]:.1f}) | frei {p3[0]:.1f} ({p3[1]:.1f}) | 1. Auszahlung {a1[0]:.1f} ({a1[1]:.1f}) Mon., nicht erreicht {a1[2]:.0f} % | "
              f"Betrag ~{b:,.0f} $ | Brueche {np.mean([x[1] for x in R]):.2f} | Start 1.1.2025: {ist.get('p1', np.nan):.1f} / {ist.get('p3', np.nan):.1f} / {ist.get('a1', np.nan):.1f}")
print(f"Starts: {len(starts)} (jede Woche {dat[i_von].date()}..{dat[i_bis].date()}), Daten bis {dat[-1].date()}")
