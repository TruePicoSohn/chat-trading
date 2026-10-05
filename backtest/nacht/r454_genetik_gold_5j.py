# Runde 454: ROBUSTE GENETISCHE PROGRAMMIERUNG auf GOLD (MGC, Nutzer handelt MGC) - 5 Jahre echte 1-Min-Daten 2021-09..2026-09 (Databento). Nie zuvor GP auf Gold.
#   Wie r448 (Fitness = schlechtester von 3 Lern-Bloecken, >= 3 Trades/Tag je Block; Teil 2 ~2024-07..2025-06, Endtest ~2025-07..2026-09), aber MGC-Kosten:
#   1 Tick = 0,1 Pkt (Schlupf 1 Tick je Markt-/Stop-Seite), Gebuehr 1 $ je Runde = 0,1 Pkt (10 $/Pkt). Eichung: gleiche Evolution auf je Tag gemischten Kerzen.
import sys; _s = open("nacht/r437_genetik_robust.py").read(); exec(_s[:_s.rindex('\nif __name__')])
_s5 = open("nacht/r448_genetik_5jahre.py").read(); exec(_s5[_s5.index("def lade5"):_s5.rindex("\nif __name__")].replace("m1_MNQ.parquet", "m1_MGC.parquet"))
TK = 0.1; GEBP = 0.1
_s2 = open("nacht/r429_limit_fabrik.py").read(); exec(_s2[_s2.index("@numba.njit\ndef sim_limit"):_s2.index("def kontexte")].replace("return res[:k] - 0.5, rt[:k]", "return res[:k] - GEBP, rt[:k]"))
def handel(ind, lo, hi):
    X, Q, atr = G["X"], G["Q"], G["atr"]; m = G["sess"][ind["s"], lo:hi].copy()
    for f, op, q in ind["conds"]:
        x = X[lo:hi, f]; m &= (x > Q[f, q]) if op == 1 else (x < Q[f, q])
    sig = np.where(m, ind["d"], 0).astype(np.int64); a = atr[lo:hi]; O, H, L, C, tag = (G[k][lo:hi] for k in ("O", "H", "L", "C", "tag"))
    if LIMK[ind["lk"]] == 0.0: r, t = sim2(O, H, L, C, tag, sig, a * STOP[ind["st"]], a * ZIEL[ind["zi"]], ZEIT[ind["ze"]], TK, GEBP)
    else: r, t = sim_limit(O, H, L, C, tag, sig, np.where(m, C - ind["d"] * LIMK[ind["lk"]] * a, 0.0), GUELT[ind["v"]], a * ZIEL[ind["zi"]], a * STOP[ind["st"]], ZEIT[ind["ze"]])
    return r * 10.0
if __name__ == "__main__":
    pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 220)
    B, t, DATEN = lade5(); print(f"MGC 5 Jahre: {len(B['O'])} Kerzen, {len(DATEN)} Tage {DATEN[0][2:12]} .. {DATEN[-1][2:12]}", flush=True)
    R = lauf2(B, t, "GOLD ECHT 5 Jahre", list(range(501, 513))); R.to_csv("nacht/r454_gold_5j.csv", index=False)
    print(R.sort_values("PF2", ascending=False).head(12).round(2).to_string(index=False), flush=True)
    Z = lauf2(mischen(B, np.random.default_rng(454)), t, "GOLD ZUFALL 5 Jahre (Kerzen je Tag gemischt)", list(range(601, 613))); Z.to_csv("nacht/r454_gold_5j_zufall.csv", index=False)
