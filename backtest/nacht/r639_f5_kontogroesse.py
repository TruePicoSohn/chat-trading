# r639: Kern-Bot Fassung 5 - ist eine groessere Kontogroesse besser? (Nutzer 26.11.). NUR TICKS: F5-Trades aus 2 Jahren MNQ-Ticks (r602/r603-Motor, 1-Min-Kerzen aus Ticks,
# nur eine Position, Tagessperre 600 $ je 3 MNQ, Kosten wie r603). LucidFlex-Regeln je Groesse laut Lucid-Hilfezentrum (gelesen 26.11.2026):
#   Ziel 1.250/3.000/6.000/9.000, MLL 1.000/2.000/3.000/4.500 EOD-nachlaufend, rastet ein bei +1.100/+2.100/+3.100/+4.600 auf Start+100; Eval-Konsistenz 40 %;
#   Funded: 5 Tage >= 100/150/200/250 $, Auszahlung min(50 % Gewinn, 1.000/2.000/2.500/3.000), mind. 500, 90 %; nach Auszahlung MLL fest Start+100.
#   Preise (nicht im Hilfezentrum; Listenpreise laut Vergleichsseiten, schwanken mit Rabatten): 75 / 175 / 295 / 345 $.
# Rechnung wie r621: chronologisch, Funded bleibt Funded, Zyklus nach jeder Auszahlung neu, nur bei Bruch neue Eval. Pruefung "nach Trade-Ende" und "voller Stop" (vorsichtig).
# Zwei Groessen-Regeln: (a) immer 3 MNQ (nur mehr Puffer), (b) Kontrakte mit der Verlustgrenze skaliert (3 x MLL/2.000, gerundet), Tagessperre mitskaliert.
# Dazu Monte-Carlo 12 Monate (Block-Bootstrap 20 Handelstage, 3.000 Laeufe) aus denselben Tick-Tagen.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r603_not_aus.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
GROESSEN = {"25K": dict(start=25000, ziel=1250, mll=1000, lock=1100, tag_min=100, cap=1000, preis=75),
            "50K": dict(start=50000, ziel=3000, mll=2000, lock=2100, tag_min=150, cap=2000, preis=175),
            "100K": dict(start=100000, ziel=6000, mll=3000, lock=3100, tag_min=200, cap=2500, preis=295),
            "150K": dict(start=150000, ziel=9000, mll=4500, lock=4600, tag_min=250, cap=3000, preis=345)}

def f5_tage(T, qty, kal):
    """Nur eine Position, Tagessperre 600 $ x qty/3 nach geschlossenen Verlusten (wie r603 tage_lauf mit eine=True). Rueckgabe: je Kalendertag Liste (usd, risiko_usd)."""
    sperre = 600.0 * qty / 3.0; tage = {}
    for tag, G in T.sort_values(["tag", "j_ein"]).groupby("tag"):
        offen_bis = -1; geschl = []; L = []
        for r in G.itertuples():
            zu = sum(u for ja, u in geschl if ja <= r.j_ein)
            if zu <= -sperre or r.j_ein < offen_bis: continue
            u = r.pkt * 2 * qty; L.append((u, r.R * 2 * qty)); geschl.append((r.j_aus, u)); offen_bis = r.j_aus
        tage[tag] = L
    return [tage.get(t, []) for t in kal]

def lauf(tage, K, pess=False):
    ph = "eval"; bal = peak = 0.0; mll = -K["mll"]; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0
    st = dict(evals=1, platzt=0, bestanden=0, ausz=0, ausz_usd=0.0)
    for tg in tage:
        tp = 0.0; bruch = False
        for u, rk in tg:
            if pess and bal - rk < mll: bruch = True; break
            bal += u; tp += u
            if bal < mll: bruch = True; break
        if bruch:
            st["platzt"] += 1; st["evals"] += 1; ph = "eval"; bal = peak = 0.0; mll = -K["mll"]; lock = False; maxtag = 0.0; continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - K["mll"])
            if peak >= K["lock"]: mll = 100.0; lock = True
        if ph == "eval":
            if tg: maxtag = max(maxtag, tp)
            if bal >= K["ziel"] and maxtag <= 0.4 * bal:
                st["bestanden"] += 1; ph = "funded"; bal = peak = 0.0; mll = -K["mll"]; lock = False; zt = 0; zstart = 0.0
        else:
            if tp >= K["tag_min"]: zt += 1
            if zt >= 5 and bal - zstart > 0 and 0.5 * bal >= 500.0:
                b = min(0.5 * bal, K["cap"]); bal -= b; st["ausz"] += 1; st["ausz_usd"] += 0.9 * b; mll = 100.0; lock = True; zt = 0; zstart = bal
    st["gebuehren"] = st["evals"] * K["preis"]; st["netto"] = st["ausz_usd"] - st["gebuehren"]; return st

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    g2 = g["g"]; P = dict(g2["BASIS"], eine=False, bBis=720, limit=600.0); T = g2["kandidaten"](P); TAG, MI = g["TAG"], g["MI"]   # r602-Namensraum liegt in r603 unter g
    kal = np.array(sorted(set(int(t) for t in np.unique(TAG[MI == 600]) if t >= (pd.Timestamp("2024-11-25") - pd.Timestamp("2000-01-01")).days)))
    print(f"F5-Kandidaten aus Ticks: {len(T)}, Handelstage {len(kal)} ({pd.Timestamp('2000-01-01') + pd.Timedelta(days=int(kal[0]))} .. {pd.Timestamp('2000-01-01') + pd.Timedelta(days=int(kal[-1]))})", flush=True)
    monate = len(kal) / 21.0; z = []
    for regel in ("immer 3 MNQ", "Kontrakte mit MLL skaliert"):
        for gr, K in GROESSEN.items():
            qty = 3 if regel == "immer 3 MNQ" else max(1, int(round(3 * K["mll"] / 2000)))
            tage = f5_tage(T, qty, kal); tagsum = np.array([sum(u for u, _ in tg) for tg in tage])
            for pess in (False, True):
                s = lauf(tage, K, pess)
                rng = np.random.default_rng(5); R = []
                for _ in range(3000):
                    seq = []
                    while len(seq) < 252: s0 = rng.integers(0, len(tage) - 20); seq.extend(tage[s0:s0 + 20])
                    R.append(lauf(seq[:252], K, pess)["netto"])
                R = np.array(R)
                z.append({"Groessen-Regel": regel, "Konto": gr, "MNQ": qty, "Pruefung": "voller Stop" if pess else "Trade-Ende", "Handel $/Monat": round(tagsum.sum() / monate),
                          "Evals": s["evals"], "geplatzt": s["platzt"], "bestanden": s["bestanden"], "Auszahlungen": s["ausz"], "Ausz. $": round(s["ausz_usd"]),
                          "Gebuehren $": s["gebuehren"], "NETTO 2 J. $": round(s["netto"]), "NETTO $/Monat": round(s["netto"] / monate),
                          "MC 12 Mon. Median $": round(np.median(R)), "MC 5 %": round(np.quantile(R, .05)), "MC P(>0) %": round(100 * (R > 0).mean())})
                print(z[-1], flush=True)
    D = pd.DataFrame(z); D.to_csv("nacht/r639_f5_kontogroesse.csv", index=False)
    for regel in ("immer 3 MNQ", "Kontrakte mit MLL skaliert"):
        print(f"\n===== {regel} ====="); print(D[D["Groessen-Regel"] == regel].drop(columns=["Groessen-Regel"]).to_string(index=False))
