# Runde 168: Prop-Firmen mit INTRADAY-Pruefung auf Minutenpfad (r167). Regeln aus oeffentlichen Uebersichten 09/2026 (Sekundaerquellen, vor Kauf pruefen).
# EOD-Trailing: Grenze = hoechster TAGESSCHLUSS - DD (sperrt bei Start+100, sobald Schluss >= Start+DD+100), aber waehrend des Tages durchgesetzt
#   (tiefster Minutenstand mit unguenstigstem Kurs). TPT PRO: intraday trailing (hoechster Minutenstand - DD). Apex: Tagesverlustgrenze beendet den Tag.
# Kontraktfaktor + Mischung NUR auf 2021-09..2023 gewaehlt, geprueft 2024-25 und 2026. Ein Konto gleichzeitig; bei Platzen/Ende -> neue Eval.
import numpy as np, pandas as pd, itertools
P = pd.read_parquet("nacht/r167_pfad.parquet")
MIX = {"gleich": dict(A=1, B=1, M=1, C=1, P=1, Q=1), "r153-Mix": dict(A=4, B=3, M=4, C=4, P=4, Q=2), "ohne A/Q": dict(A=0, B=1, M=1, C=1, P=1, Q=0),
       "nur B+M+C": dict(A=0, B=1, M=1, C=1, P=0, Q=0)}
def tage(W):
    E = sum(P[k] * v for k, v in W.items()); g = pd.DataFrame({"E": E.to_numpy(), "tag": P.tag.to_numpy()}).groupby("tag").E
    cl = g.last(); mn = g.min(); mx = g.max(); op = cl.shift(1).fillna(0)
    return pd.DataFrame({"pnl": cl - op, "tief": mn - op, "hoch": mx - op})
FIRMEN = {
 "Lucid Flex 50K":            dict(fee=136, mon=0, akt=0, ziel=3000, dd=2000, kons=0.5, gmin=150, nt=5, ant=0.5, cap=2000, maxa=5, split=0.9, dll=None, puffer=0, intra=False, maxm=40),
 "Lucid Flex 150K":           dict(fee=370, mon=0, akt=0, ziel=9000, dd=4500, kons=0.5, gmin=250, nt=5, ant=0.5, cap=3000, maxa=5, split=0.9, dll=None, puffer=0, intra=False, maxm=100),
 "Tradeify Select Flex 150K": dict(fee=221, mon=0, akt=0, ziel=9000, dd=4500, kons=0.4, gmin=250, nt=5, ant=0.5, cap=5000, maxa=99, split=0.9, dll=None, puffer=0, intra=False, maxm=150),
 "Alpha Futures Adv 150K":    dict(fee=272, mon=0, akt=0, ziel=12000, dd=5250, kons=None, gmin=200, nt=5, ant=0.5, cap=15000, maxa=99, split=0.9, dll=None, puffer=0, intra=False, maxm=150),
 "Apex EOD 150K":             dict(fee=200, mon=0, akt=0, ziel=9000, dd=4000, kons=None, gmin=0, nt=8, ant=1.0, cap=3000, maxa=6, split=1.0, dll=2500, puffer=4100, intra=False, maxm=100),
 "Take Profit Trader 150K":   dict(fee=0, mon=360, akt=130, ziel=9000, dd=4500, kons=0.5, gmin=0, nt=1, ant=1.0, cap=1e9, maxa=99, split=0.8, dll=None, puffer=4500, intra=True, maxm=150),
}
def platz(T, R):
    ph = "eval"; bal = hoch_s = best = 0.0; peak_i = 0.0; gt = 0; kosten = R["fee"]; aus = 0.0; na = 0; nevals = 1; mon_last = None
    for tag, pnl, tief, hoch in zip(T.index, T.pnl.to_numpy(), T.tief.to_numpy(), T.hoch.to_numpy()):
        if ph == "eval" and R["mon"] and tag[:7] != mon_last: kosten += R["mon"]; mon_last = tag[:7]
        if pnl == 0 and tief == 0: continue
        if R["dll"] and tief <= -R["dll"]: pnl = -R["dll"]; tief = -R["dll"]
        if R["intra"] and ph == "funded":
            peak_i = max(peak_i, bal + hoch); grenze = min(peak_i - R["dd"], 0.0)
        else:
            grenze = 100.0 if hoch_s >= R["dd"] + 100 else hoch_s - R["dd"]
        if bal + tief <= grenze:                       # waehrend des Tages durchgebrochen -> Konto weg
            ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; nevals += 1; kosten += R["fee"]; continue
        bal += pnl; hoch_s = max(hoch_s, bal); best = max(best, pnl)
        if ph == "eval":
            if bal >= R["ziel"] and (R["kons"] is None or best <= R["kons"] * bal):
                ph = "funded"; kosten += R["akt"]; bal = hoch_s = peak_i = 0.0; gt = 0; na = 0
        else:
            gt += pnl >= max(R["gmin"], 1); frei = bal - R["puffer"]
            if gt >= R["nt"] and frei > 500:
                b = min(R["ant"] * frei, R["cap"]); aus += R["split"] * b; bal -= b; gt = 0; na += 1
                if na >= R["maxa"]: ph = "eval"; bal = hoch_s = best = peak_i = 0.0; gt = 0; na = 0; nevals += 1; kosten += R["fee"]
    return aus, kosten, nevals
TG = {mn: tage(W) for mn, W in MIX.items()}
def per(T, k, von, bis):
    s = (T.index >= von) & (T.index < bis); return T[s] * k, len(set(T.index[s].str[:7]))
rows = []
for fn, R in FIRMEN.items():
    best = None
    for mn, W in MIX.items():
        for k in (0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10):
            if sum(W.values()) * k > R["maxm"]: continue
            T, mo = per(TG[mn], k, "2021", "2024"); a, ko, ne = platz(T, R); v = (a - ko) / mo
            if best is None or v > best[0]: best = (v, mn, k, ne)
    v, mn, k, ne = best; out = dict(firma=fn, mix=mn, faktor=k, micros=sum(MIX[mn].values()) * k, lern_netto_mon=v, lern_evals=ne)
    for lab, a_, b_ in (("24-25", "2024", "2026"), ("2026", "2026", "2027")):
        T, mo = per(TG[mn], k, a_, b_); a, ko, ne = platz(T, R); out[f"{lab}_netto_mon"] = (a - ko) / mo; out[f"{lab}_ausz"] = a; out[f"{lab}_evals"] = ne
    rows.append(out)
X = pd.DataFrame(rows).sort_values("24-25_netto_mon", ascending=False); pd.set_option("display.width", 260)
print(X.round(0).to_string(index=False))
print("\n== Robustheit: Netto $/Monat 2024-2026 je Faktor (Mix wie gewaehlt) - wie empfindlich ist das Ergebnis auf die Groesse?")
for fn, R in FIRMEN.items():
    mn = X[X.firma == fn].mix.iloc[0]; line = []
    for k in (1, 2, 3, 4, 6, 8, 10):
        if sum(MIX[mn].values()) * k > R["maxm"]: continue
        T, mo = per(TG[mn], k, "2024", "2027"); a, ko, ne = platz(T, R); line.append(f"k{k}: {(a - ko) / mo:+,.0f} ({ne} Evals)")
    print(f"  {fn:27s} [{mn}]: " + " | ".join(line))
