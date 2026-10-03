# Runde 369b: Nacht-Paket aus den robusten Renko-Limit-Regeln (r369): Asien Renko 24 Sw5 L3 Z4 + London Renko 24 Sw6 L3 Z6 (Stop unter Swing).
# Asien-Sitzung (18-24 Uhr am Tag D) zaehlt zum Handelstag D+1 (naechster Werktag), wie bei Lucid/CME.
import sys; sys.argv = ["x"]
src = open("nacht/r369.py").read(); exec(src.split("rows = []\nfor sn in SITZ:")[0]); exec("def lucid" + src.split("def lucid")[1].split("K = []; LU = []")[0])
P = {"Asien": ("24", 5, 3, 4, 0), "London": ("24", 6, 3, 6, 0)}
S = {}
for sn, c in P.items():
    DATEN[sn] = tage_laden(sn); l = netto(laufe(sn, c))
    for tg, a in l:
        d = pd.Timestamp(tg) + (pd.offsets.BDay(1) if sn == "Asien" else pd.Timedelta(0))
        S.setdefault(d, []).append((sn, a))
tage = sorted(d for d in S if len({s for s, _ in S[d]}) == 2)            # nur Tage mit beiden Sitzungen
K = []; LU = []
for nm, wahl in (("Asien", ("Asien",)), ("London", ("London",)), ("Nacht-Paket Asien+London", ("Asien", "London"))):
    tr = [(d, x) for d in tage for s, a in sorted(S[d], key=lambda q: q[0] != "Asien") if s in wahl for x in a]
    v = np.array([x for _, x in tr]); K.append(kennzahlen(v, [d for d, _ in tr], tage, nm))
    pe = np.array([sum(a.sum() for s, a in S[d] if s in wahl) for d in tage]); te = np.array([min(0, np.cumsum(np.concatenate([np.zeros(1)] + [a for s, a in sorted(S[d], key=lambda q: q[0] != "Asien") if s in wahl])).min()) for d in tage])
    for m in (1, 2, 3): z = lucid(None, pe * m, te * m, m); z["Strategie"] = nm; LU.append(z)
    print(nm, "Monate:", pd.Series(pe, index=tage).resample("ME").sum().round().astype(int).tolist())
pd.set_option("display.width", 400); pd.set_option("display.max_columns", 40)
print(f"\nGemeinsame Tage: {len(tage)} ({tage[0]:%Y-%m-%d} bis {tage[-1]:%Y-%m-%d})\n"); print(pd.DataFrame(K).to_string(index=False)); print(); print(pd.DataFrame(LU).to_string(index=False))
