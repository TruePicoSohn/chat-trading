# Runde 166: Prop-Firmen-Vergleich fuer das MNQ-Paket (A ORB-Trail, B ORB 09:30 3R, M Monatswechsel, C ORB 10:00, P PO3 Midnight Open, Q BB-Squeeze;
# Tagesergebnisse je 1 MNQ aus r153, 2021-09 bis 2026-09). Regeln aus oeffentlichen Uebersichten (Stand 09/2026, Sekundaerquellen - vor Kauf pruefen!).
# "Ein Platz": immer genau ein Konto; platzt es oder sind die max. Auszahlungen erreicht -> neue Eval (Gebuehr). EOD-Trailing-Drawdown, Sperre bei Start+100.
# Kontraktfaktor k und Mischung NUR auf 2021-09..2023 gewaehlt, geprueft 2024-2025 und 2026.
import itertools, numpy as np, pandas as pd
D = pd.read_pickle("nacht/r153_tage.pkl")
MIX = {"gleich": dict(A=1, B=1, M=1, C=1, P=1, Q=1), "r153-Mix": dict(A=4, B=3, M=4, C=4, P=4, Q=2), "ohne A/Q": dict(A=0, B=1, M=1, C=1, P=1, Q=0)}
FIRMEN = {   # gebuehr, ziel, dd, konsistenz_eval, gewinntag_min, n_tage, anteil, cap, max_ausz, split, dll, puffer(Profit ueber Start, der stehen bleiben muss), max_micros
    "Lucid Flex 50K":   dict(fee=136, ziel=3000, dd=2000, kons=0.5, gmin=150, nt=5, ant=0.5, cap=2000, maxa=5, split=0.9, dll=None, puffer=0, maxm=40),
    "Lucid Flex 150K":  dict(fee=370, ziel=9000, dd=4500, kons=0.5, gmin=250, nt=5, ant=0.5, cap=3000, maxa=5, split=0.9, dll=None, puffer=0, maxm=100),
    "Tradeify Select Flex 150K": dict(fee=221, ziel=9000, dd=4500, kons=0.4, gmin=250, nt=5, ant=0.5, cap=5000, maxa=99, split=0.9, dll=None, puffer=0, maxm=150),
    "Take Profit Trader 150K":   dict(fee=216, ziel=9000, dd=4500, kons=0.5, gmin=0, nt=1, ant=1.0, cap=1e9, maxa=99, split=0.9, dll=None, puffer=4500, maxm=150),
    "Apex EOD 150K":    dict(fee=200, ziel=9000, dd=4000, kons=None, gmin=0, nt=8, ant=1.0, cap=3000, maxa=6, split=1.0, dll=2500, puffer=4100, maxm=100),
    "Alpha Futures Adv 150K":    dict(fee=210, ziel=12000, dd=5250, kons=None, gmin=0, nt=5, ant=0.5, cap=15000, maxa=99, split=0.9, dll=None, puffer=0, maxm=150),
}
def platz(x, R):
    ph = "eval"; bal = hoch = best = 0.0; gt = 0; evals = 1; aus = 0.0; na = 0; zeit = []
    for v in x:
        if v == 0: continue
        if R["dll"]: v = max(v, -R["dll"])
        bal += v; hoch = max(hoch, bal); best = max(best, v)
        grenze = min(hoch - R["dd"], 100) if hoch - R["dd"] < 100 else 100.0
        if bal <= grenze and not (hoch >= R["dd"] + 100 and bal > 100): pass
        lock = 100.0 if hoch >= R["dd"] + 100 else hoch - R["dd"]
        if bal <= lock:
            ph = "eval"; bal = hoch = best = 0.0; gt = 0; evals += 1; na = 0; continue
        if ph == "eval":
            if bal >= R["ziel"] and (R["kons"] is None or best <= R["kons"] * bal): ph = "funded"; bal = hoch = 0.0; gt = 0; na = 0
        else:
            gt += v >= max(R["gmin"], 1)
            frei = bal - R["puffer"]
            if gt >= R["nt"] and frei > 500:
                b = min(R["ant"] * frei, R["cap"]); aus += R["split"] * b; bal -= b; gt = 0; na += 1
                if na >= R["maxa"]: ph = "eval"; bal = hoch = best = 0.0; gt = 0; evals += 1; na = 0
    return aus, evals
def auswerten(von, bis, R, K):
    s = (D.index >= von) & (D.index < bis); x = sum(D[k] * v for k, v in K.items())[s].to_numpy(); mon = len(set(D.index[s].str[:7]))
    aus, ev = platz(x, R); return aus, ev, (aus - ev * R["fee"]) / mon
rows = []
for fn, R in FIRMEN.items():
    best = None
    for mn, W in MIX.items():
        for k in (0.5, 1, 1.5, 2, 3, 4, 5, 6, 8):
            K = {a: b * k for a, b in W.items()}
            if sum(K.values()) > R["maxm"]: continue
            a = auswerten("2021", "2024", R, K)
            if best is None or a[2] > best[0][2]: best = (a, mn, k, K)
    a, mn, k, K = best; b = auswerten("2024", "2026", R, K); c = auswerten("2026", "2027", R, K)
    rows.append(dict(firma=fn, mix=mn, faktor=k, micros=sum(K.values()), lern_netto_mon=a[2], lern_evals=a[1], pruef_netto_mon=b[2], pruef_ausz=b[0], pruef_evals=b[1], j2026_netto_mon=c[2], j2026_ausz=c[0], j2026_evals=c[1]))
T = pd.DataFrame(rows).sort_values("pruef_netto_mon", ascending=False); pd.set_option("display.width", 250)
print("== Beste Einstellung je Firma (gewaehlt 2021-23), netto $/Monat nach Eval-Gebuehren fuer EIN Konto gleichzeitig:")
print(T.round(0).to_string(index=False))
