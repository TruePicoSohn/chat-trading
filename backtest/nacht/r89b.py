# Runde 89b: wie 89, aber Tagesgrenze/statischer Boden mit offenem Verlust (jeder Trade kann bis zum Stop laufen).
# Runde 89: Kontenvergleich mit dem 17er-Grundpaket (echte Tages-Trades 2021-2026):
#  Futures 50k (EOD-Trailing 2.000, Ziel 3.000, Konsistenz 50 %) vs. Futures 150k (EOD-Trailing 4.500, Ziel 9.000, Konsistenz 50 %)
#  vs. Forex/CFD 2 Phasen 50k (statischer Max-Verlust 5.000, Tagesverlust 2.500, Phase 1 +5.000, Phase 2 +2.500, keine Konsistenz).
# Risiko-Regeln: fest (% vom Max-Drawdown), dynamisch (% vom Abstand zur Verlustgrenze), Zinseszins (% vom Kontostand).
# Funded danach 150 Handelstage: Auszahlung sobald Gewinn ueber Puffer (= Drawdown + 100), Split 90 % (Futures) / 80 % (Forex).
import sys, io, contextlib, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r78.py").read(); src = src[:src.index("ECHT = gierig")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
TR = pd.concat([blocke(v).assign(m=m_) for m_, v in {m_: [BASE[m_]] for m_ in BASE}.items()]); TR["tag"] = datum(TR.t_aus); TR["pv"] = TR.m.map(PVx)
grp = {d: g for d, g in TR.groupby("tag")}; D = [grp[d][["R", "stop", "pv"]].to_numpy() if d in grp else np.zeros((0, 3)) for d in tage_idx]
def tag_pnl(arr, risk, qmax):
    if len(arr) == 0: return 0.0, 0.0
    q = np.clip(np.floor(risk / (arr[:, 1] * arr[:, 2])), 1, qmax); x = q * arr[:, 0] * arr[:, 1] * arr[:, 2]
    risk = q * arr[:, 1] * arr[:, 2]; vorher = np.r_[0.0, np.cumsum(x)[:-1]]
    return x.sum(), min(0.0, (vorher - risk).min())     # Tagesergebnis, schlechtester Stand inkl. offenem Trade bis zum Stop (vorsichtig)
KONTEN = {
    "Futures 50k  (DD 2.000 / Ziel 3.000)": dict(groesse=50e3, dd=2000, trail=True, phasen=[3000], kons=0.5, tagesgrenze=None, qmax=20, split=0.9),
    "Futures 150k (DD 4.500 / Ziel 9.000)": dict(groesse=150e3, dd=4500, trail=True, phasen=[9000], kons=0.5, tagesgrenze=None, qmax=60, split=0.9),
    "Forex 2-Phasen 50k (statisch 5.000, Ziel 5.000 + 2.500)": dict(groesse=50e3, dd=5000, trail=False, phasen=[5000, 2500], kons=None, tagesgrenze=2500, qmax=40, split=0.8),
}
def risiko(regel, k, bal, room):
    art, p = regel
    if art == "fest": r = p * k["dd"]
    elif art == "dynamisch": r = p * room
    else: r = p * (k["groesse"] + bal)                                  # Zinseszins: % vom Kontostand
    return float(np.clip(r, 0.02 * k["dd"], 0.25 * k["dd"]))
def lauf(s0, k, regel, fregel, eval_max=250, fund_tage=150):
    i = s0; start = s0
    for ziel in k["phasen"]:
        bal = hoch = best = 0.0; ok = False
        while i < min(start + eval_max, len(D)):
            boden = min(hoch - k["dd"], 0.0) if k["trail"] else -k["dd"]; room = bal - boden
            tp, tief = tag_pnl(D[i], risiko(regel, k, bal, room), k["qmax"])
            if k["tagesgrenze"] and tief <= -k["tagesgrenze"]: return "geplatzt", i - s0, 0.0
            if bal + tief <= boden and not k["trail"]: return "geplatzt", i - s0, 0.0
            bal += tp; best = max(best, tp); hoch = max(hoch, bal); i += 1
            if bal <= (min(hoch - k["dd"], 0.0) if k["trail"] else -k["dd"]): return "geplatzt", i - s0, 0.0
            if bal >= ziel and (k["kons"] is None or best <= k["kons"] * bal): ok = True; break
        if not ok: return "Zeit", i - s0, 0.0
    tage = i - s0; bal = hoch = 0.0; aus = 0.0
    for j in range(i, min(i + fund_tage, len(D))):
        boden = min(hoch - k["dd"], 0.0) if k["trail"] else -k["dd"]; room = bal - boden
        tp, tief = tag_pnl(D[j], risiko(fregel, k, bal, room), k["qmax"])
        if k["tagesgrenze"] and tief <= -k["tagesgrenze"]: break
        bal += tp; hoch = max(hoch, bal)
        if bal <= (min(hoch - k["dd"], 0.0) if k["trail"] else -k["dd"]): break
        puffer = k["dd"] + 100
        if bal - puffer >= 0.02 * k["groesse"] * 0.2:
            b = bal - puffer; aus += k["split"] * b; bal -= b; hoch = min(hoch, bal) if not k["trail"] else bal
    return "bestanden", tage, aus
REGELN = {"fest 5 % des DD": (("fest", 0.05), ("fest", 0.04)), "fest 10 % des DD": (("fest", 0.10), ("fest", 0.06)),
          "dynamisch 15 % / 8 % vom Abstand": (("dynamisch", 0.15), ("dynamisch", 0.08)),
          "Zinseszins 0,25 % vom Konto": (("zins", 0.0025), ("zins", 0.0015)), "Zinseszins 0,5 % vom Konto": (("zins", 0.005), ("zins", 0.003)),
          "Zinseszins 1 % vom Konto": (("zins", 0.01), ("zins", 0.005))}
pd.set_option("display.width", 250); rows = []
for kn, k in KONTEN.items():
    for rn, (er, fr) in REGELN.items():
        res = [lauf(s, k, er, fr) for s in range(0, len(D) - 400, 5)]; st = np.array([r[0] for r in res])
        tage = [r[1] for r in res if r[0] == "bestanden"]; aus = np.array([r[2] for r in res])
        rows.append(dict(konto=kn, risiko=rn, bestanden=(st == "bestanden").mean(), geplatzt=(st == "geplatzt").mean(), Zeit=(st == "Zeit").mean(),
                         tage_bis_bestanden=np.median(tage) if tage else np.nan, auszahlung_je_eval=aus.mean(), auszahlung_wenn_bestanden=aus[st == "bestanden"].mean() if (st == "bestanden").any() else 0))
        print(kn, rn, flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r89b.pkl")
print(e.to_string(index=False, float_format=lambda v: f"{v:,.2f}"))
