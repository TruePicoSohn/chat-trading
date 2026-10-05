# Runde 453: NASDAQ-vs-S&P-SPREAD-RUECKLAUF (statistische Arbitrage, als Spread nie getestet) auf 5 Jahren (MNQ + ES 1 Min, 2021-09..2026-09).
#   d_k = MNQ-k-Min-Rendite - beta x ES-k-Min-Rendite (beta rollend 1 Tag), z = d_k / rollende Streuung. z > s -> MNQ hat ueberzogen -> SHORT MNQ (Ruecklauf) bzw. LONG (Folge).
#   Nur MNQ gehandelt (Nutzer handelt MNQ). Ausstiege wie r431, Markt +1 Tick, 0,5 Pkt. 3-Teil-Split der 5 Jahre; Zufall: ES um 30 bzw. 90 Tage versetzt.
import sys, itertools; _s = open("nacht/r431_krypto_vorlauf.py").read(); exec(_s[:_s.rindex('\nif __name__')])
_s5 = open("nacht/r448_genetik_5jahre.py").read(); exec(_s5[_s5.index("def lade5"):_s5.rindex("\nif __name__")])
def es_z(t, versatz=0):
    e = pd.read_parquet("daten/hist/m1_ES.parquet", columns=["t", "c"]).drop_duplicates("t").set_index("t").c
    full = np.log(e.reindex(np.arange(e.index.min(), e.index.max() + 60, 60)).ffill()); return full
def signale(B, t, versatz):
    C = B["C"]; tag = B["tag"].astype(np.int64); le = es_z(t); les = le.reindex(t - versatz * 86400).to_numpy(); lm = np.log(C); out = {}
    for k in (5, 15, 30, 60):
        rm = lm - np.r_[np.full(k, np.nan), lm[:-k]]; re = les - np.r_[np.full(k, np.nan), les[:-k]]; bad = np.r_[np.ones(k, bool), tag[k:] != tag[:-k]]; rm[bad] = np.nan; re[bad] = np.nan
        s = pd.DataFrame({"m": rm, "e": re}); cov = s.m.rolling(1380, min_periods=500).cov(s.e); var = s.e.rolling(1380, min_periods=500).var(); beta = (cov / var).clip(0.5, 2.0).to_numpy()
        d = rm - beta * re; z = d / pd.Series(d).rolling(1380, min_periods=500).std().to_numpy(); out[k] = np.nan_to_num(z)
    return out
def suche(B, Z, name):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; n1 = np.sum(tage < g1); n3 = np.sum(tage >= g2)
    sess = {"alle": np.ones(len(C), bool), "Asien+London": tod < 570, "NY": (tod >= 570) & (tod < 960)}; rows = []
    for k, thr, modus, (sn, sv), (sa, za, tm) in itertools.product((5, 15, 30, 60), (2.0, 2.5, 3.0, 4.0), ("Ruecklauf", "Folge"), sess.items(), AUS2):
        z = Z[k]; s0 = np.where(z > thr, -1, np.where(z < -thr, 1, 0)); s = np.where(sv, s0 if modus == "Ruecklauf" else -s0, 0).astype(np.int64)
        r, t_ = sim2(O, H, L, C, tag, s, atr * sa, atr * za, tm, TK, 0.5); v = r * 2.0; a1 = v[t_ < g1]
        if len(a1) < 0.3 * n1: continue
        a2 = v[(t_ >= g1) & (t_ < g2)]; a3 = v[t_ >= g2]
        rows.append((k, thr, modus, sn, sa, za, tm, len(a1) / n1, (a1 > 0).mean(), pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["k_Min", "z", "Modus", "Sitzung", "Stop_ATR", "Ziel_ATR", "Zeit", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {len(R)} Varianten | Median PF 1/2/3 {R.PF1.median():.3f}/{R.PF2.median():.3f}/{R.PF3.median():.3f} | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    print("   Median PF (Teil 1/2/3) je Modus: " + "; ".join(f"{m}: {g.PF1.median():.3f}/{g.PF2.median():.3f}/{g.PF3.median():.3f}" for m, g in R.groupby("Modus")), flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); B, t, DATEN = lade5()
    R, top = suche(B, signale(B, t, 0), "ECHT 5 Jahre"); R.to_csv("nacht/r453_nq_es.csv", index=False)
    if len(top): print(top.round(2).to_string(index=False), flush=True)
    for vs in (30, 90): suche(B, signale(B, t, vs), f"ZUFALL (ES {vs} Tage versetzt)")
