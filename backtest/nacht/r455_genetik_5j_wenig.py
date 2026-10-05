# Runde 455: Wie hoch kann der PF ROBUST werden, wenn man auf viele Trades verzichtet? Robuste GP auf 5 Jahren MNQ (wie r448), aber Mindest 0,3 Trades/Tag je Lernblock
#   (statt 3). Gibt die ehrliche Grenze "PF gegen Trade-Zahl" fuer echte Fuellung und Mehrjahres-Robustheit.
import sys; _s = open("nacht/r448_genetik_5jahre.py").read(); exec(_s[:_s.rindex('\nif __name__')])
def fitness(ind):
    ps = []; n = 0
    for k in range(3):
        v = handel(ind, G["bl"][k], G["bl"][k + 1])
        if len(v) < 0.3 * G["nb"][k]: return -1e9, 0.0
        ps.append(min(pf(v), 4)); n += len(v)
    return (min(ps) - 1) * np.sqrt(n), float(np.mean(ps))
if __name__ == "__main__":
    pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 220); B, t, DATEN = lade5()
    R = lauf2(B, t, "ECHT 5 Jahre, >= 0,3 Trades/Tag", list(range(701, 713))); R.to_csv("nacht/r455_genetik_5j_wenig.csv", index=False)
    print(R.sort_values("PF2", ascending=False).head(12).round(2).to_string(index=False), flush=True)
    Z = lauf2(mischen(B, np.random.default_rng(455)), t, "ZUFALL 5 Jahre, >= 0,3 Trades/Tag", list(range(801, 813))); Z.to_csv("nacht/r455_zufall.csv", index=False)
