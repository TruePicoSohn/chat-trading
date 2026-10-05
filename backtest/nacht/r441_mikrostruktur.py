# Runde 441 (Nutzer: "such nach allem"): MARKTMIKROSTRUKTUR-KENNZAHLEN (nie zuvor benutzt) als Zustandsschalter.
#   Kyle-Lambda (Preiswirkung je Netto-Kontrakt, 30-Min-Regression dC ~ Delta), Amihud (|Rendite| / Volumen, 30 Min), VPIN-Naeherung (Summe |Delta| / Volumen, 50 Min),
#   Roll-Spread (2*sqrt(-Kov(dC_t, dC_t-1)), 30 Min). Zustand = oberes / unteres Drittel (Grenzen nur aus Teil 1).
#   Signal im Zustand: mit 5-Min-Bewegung | gegen 5-Min-Bewegung | mit 15-Min-Delta | gegen 15-Min-Delta. Einstieg Markt (naechste Kerze +1 Tick) oder Limit 1 ATR (1 Tick durch).
#   Ausstiege wie r431 (5 Kombis). 3-Teil-Pruefung + Zufall (Kerzen je Tag gemischt).
import sys, itertools; _s = open("nacht/r432_ki_entscheidet.py").read(); exec(_s[:_s.rindex('\nif __name__')])
_s2 = open("nacht/r429_limit_fabrik.py").read(); exec(_s2[_s2.index("@numba.njit\ndef sim_limit"):_s2.index("def kontexte")])
def kennz(B):
    O, H, L, C, V, DL, tod = (B[k] for k in ("O", "H", "L", "C", "V", "DL", "tod")); tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    dC = C - np.r_[C[0], C[:-1]]; dC[np.r_[True, tag[1:] != tag[:-1]]] = 0; dCl = np.r_[0, dC[:-1]]; dCl[np.r_[True, tag[1:] != tag[:-1]]] = 0
    m = lambda x, n: rolling_tag(x, n, "mean", tag)
    lam = (m(dC * DL, 30) - m(dC, 30) * m(DL, 30)) / np.maximum(m(DL * DL, 30) - m(DL, 30) ** 2, 1e-9)
    ami = m(np.abs(dC) / np.maximum(V, 1), 30); vpin = rolling_tag(np.abs(DL), 50, "sum", tag) / np.maximum(rolling_tag(V, 50, "sum", tag), 1)
    cov = m(dC * dCl, 30) - m(dC, 30) * m(dCl, 30); roll = 2 * np.sqrt(np.maximum(-cov, 0))
    r5 = C - np.r_[np.full(5, np.nan), C[:-5]]; r5[np.r_[np.ones(5, bool), tag[5:] != tag[:-5]]] = np.nan; d15 = rolling_tag(DL, 15, "sum", tag)
    return dict(Kyle=lam, Amihud=ami, VPIN=vpin, Roll=roll), np.sign(np.nan_to_num(r5)), np.sign(np.nan_to_num(d15)), atr
def suche(B, name):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64); K, s5, sd, atr = kennz(B)
    tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; n1 = np.sum(tage < g1); n3 = np.sum(tage >= g2); i1 = np.searchsorted(tag, g1)
    sess = {"alle": np.ones(len(C), bool), "Asien+London": tod < 570, "NY": (tod >= 570) & (tod < 960)}; SIG = {"mit 5-Min": s5, "gegen 5-Min": -s5, "mit 15-Min-Delta": sd, "gegen 15-Min-Delta": -sd}; rows = []
    for (kn, kv), zust, (sgn, sg), (ssn, sv), ein, (sa, za, tm) in itertools.product(K.items(), ("oben", "unten"), SIG.items(), sess.items(), ("Markt", "Limit 1 ATR"), AUS2):
        lo, hi = np.nanquantile(kv[:i1], [1 / 3, 2 / 3]); z = (kv > hi) if zust == "oben" else (kv < lo)
        s = np.where(z & sv & (atr > 0), sg, 0).astype(np.int64)
        if ein == "Markt": r, t = sim2(O, H, L, C, tag, s, atr * sa, atr * za, tm, TK, 0.5)
        else: r, t = sim_limit(O, H, L, C, tag, s, np.where(s != 0, C - s * atr, 0.0), 5, atr * za, atr * sa, tm)
        v = r * 2.0; a1 = v[t < g1]
        if len(a1) < 0.5 * n1: continue
        a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
        rows.append((kn, zust, sgn, ssn, ein, sa, za, tm, len(a1) / n1, (a1 > 0).mean(), pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["Kennzahl", "Zustand", "Signal", "Sitzung", "Einstieg", "Stop_ATR", "Ziel_ATR", "Zeit", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {len(R)} Varianten | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); B = balken()
    R, top = suche(B, "ECHT"); R.to_csv("nacht/r441_mikrostruktur.csv", index=False); print(top.round(2).to_string(index=False), flush=True)
    for z in range(2): suche(mischen(B, np.random.default_rng(441 + z)), f"ZUFALL {z + 1}")
