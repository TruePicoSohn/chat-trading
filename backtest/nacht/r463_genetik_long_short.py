# Runde 463: robuste GP auf 5 Jahren MNQ (wie r455: Fitness = schlechtester von 3 Lernbloecken, >= 0,3 Trades/Tag), aber getrennt LONG-only und SHORT-only,
#   je 12 Inseln echt + 12 Inseln Zufall (je Tag gemischte Kerzen). Ziel: weitere unabhaengige Regeln neben dem Hochzonen-Dip (v. a. Short-Regeln ohne Aufwaertsdrift).
import sys; _s = open("nacht/r455_genetik_5j_wenig.py").read(); exec(_s[:_s.rindex('\nif __name__')])
RICHT = 1
_fit_alt = fitness
def fitness(ind):
    if ind["d"] != RICHT: return -1e9, 0.0
    return _fit_alt(ind)
_zuf_alt = zufalls_ind
def zufalls_ind(rng, p):
    i = _zuf_alt(rng, p); i["d"] = RICHT; return i
if __name__ == "__main__":
    pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 220); B, t, DATEN = lade5(); Bz = mischen(B, np.random.default_rng(463))
    for RICHT, name in ((1, "LONG"), (-1, "SHORT")):
        R = lauf2(B, t, f"ECHT {name}", list(range(1000 + 100 * (RICHT > 0), 1012 + 100 * (RICHT > 0)))); R.to_csv(f"nacht/r463_{name.lower()}.csv", index=False)
        print(R.drop_duplicates(["PF1", "PF2", "PF3"]).sort_values("PF2", ascending=False).head(10).round(2).to_string(index=False), flush=True)
        Z = lauf2(Bz, t, f"ZUFALL {name}", list(range(2000 + 100 * (RICHT > 0), 2012 + 100 * (RICHT > 0)))); Z.to_csv(f"nacht/r463_{name.lower()}_zufall.csv", index=False)
