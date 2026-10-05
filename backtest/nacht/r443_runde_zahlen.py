# Runde 443 (Nutzer: "such nach allem"): RUNDE ZAHLEN als eigene Strategie (Osler 2003: Stop-Orders haeufen sich knapp HINTER runden Kursen -> Durchbruch beschleunigt;
#   Gewinnmitnahmen liegen AUF runden Kursen -> Abprall davor). Bisher nur als Filter-Merkmal getestet (r37x).
#   Marken alle 50/100/250/500/1000 Pkt. Kurs (Schluss) naeher als n x ATR an der naechsten Marke ->
#     AUSBRUCH: Stop-Order k Ticks hinter der Marke (Fuellung max(Eroeffnung, Stop) + 1 Tick), ABPRALL: Limit k Ticks vor der Marke (1 Tick durch).
#   Ausstieg: Ziel z Pkt (Limit, 1 Tick durch, ab Folgekerze), Stop s Pkt (+1 Tick, in der Einstiegskerze schon moeglich), Zeit T Min, Tagesende. 0,5 Pkt Gebuehr.
#   FIX (eigener Fehler 1. Lauf): Ausbruch-Stop in der Einstiegskerze nur per Schlusskurs (Kerzentief lag vor dem Einstieg).
#   Eichung: identische Strategie an VERSCHOBENEN Marken (Versatz 37 %% / 61 %% der Schrittweite) - wenn runde Zahlen besonders sind, muss echt > verschoben.
import sys, itertools; _s = open("nacht/r428_grosssuche.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def rund_sim(O, H, L, C, tag, ok, atr, step, off, modus, k, z, s, T, nah):
    n = len(O); res = np.empty(n); rt = np.empty(n, np.int64); q = 0; pos = 0; e = 0.0; st = 0.0; zi = 0.0; ti = 0
    for i in range(1, n):
        if pos == 0 and tag[i] == tag[i - 1] and ok[i - 1] and atr[i - 1] > 0:
            c = C[i - 1]; up = np.floor((c - off) / step) * step + off + step; dn = up - step
            if c - dn < 1e-9: dn = dn - step
            d = 0; lvl = 0.0
            if up - c <= nah * atr[i - 1] and (up - c) <= (c - dn): d = 1; lvl = up
            elif c - dn <= nah * atr[i - 1]: d = -1; lvl = dn
            if d != 0:
                if modus == 0:                                   # Ausbruch: Stop-Order hinter der Marke in Richtung Marke
                    p = lvl + d * k * TK
                    if (d == 1 and H[i] >= p) or (d == -1 and L[i] <= p):
                        pos = d; e = (max(O[i], p) if d == 1 else min(O[i], p)) + d * TK; ti = i
                else:                                            # Abprall: Limit vor der Marke gegen die Richtung
                    p = lvl - d * k * TK
                    if (d == 1 and H[i] >= p + TK) or (d == -1 and L[i] <= p - TK):
                        pos = -d; e = max(O[i], p) if d == 1 else min(O[i], p); ti = i
                if pos != 0:
                    st = e - pos * s; zi = e + pos * z
                    if modus == 0: hit = (pos == 1 and C[i] <= st) or (pos == -1 and C[i] >= st)     # Ausbruch: Kerzen-Extrem lag VOR dem Einstieg -> nur Schluss zaehlt
                    else: hit = (pos == 1 and L[i] <= st) or (pos == -1 and H[i] >= st)
                    if hit:
                        res[q] = (st - pos * TK - e) * pos - 0.5; rt[q] = tag[i]; q += 1; pos = 0
                    continue
        if pos != 0 and i > ti:
            ende = i + 1 >= n or tag[i + 1] != tag[i]
            if (pos == 1 and L[i] <= st) or (pos == -1 and H[i] >= st):
                x = (min(O[i], st) if pos == 1 else max(O[i], st)) - pos * TK; res[q] = (x - e) * pos - 0.5; rt[q] = tag[i]; q += 1; pos = 0
            elif (pos == 1 and H[i] >= zi + TK) or (pos == -1 and L[i] <= zi - TK):
                res[q] = (zi - e) * pos - 0.5; rt[q] = tag[i]; q += 1; pos = 0
            elif i - ti >= T or ende:
                res[q] = (C[i] - pos * TK - e) * pos - 0.5; rt[q] = tag[i]; q += 1; pos = 0
    return res[:q] * 2.0, rt[:q]
def suche(B, name, off_frac):
    O, H, L, C, tod = B["O"], B["H"], B["L"], B["C"], B["tod"]; tag = B["tag"].astype(np.int64)
    tr_ = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); atr = np.nan_to_num(rolling_tag(tr_, 14, "mean", tag))
    tage = np.unique(tag); nT = len(tage); g1 = tage[int(nT * 0.55)]; g2 = tage[int(nT * 0.75)]; n1 = np.sum(tage < g1); n3 = np.sum(tage >= g2)
    sess = {"alle": np.ones(len(C), bool), "Asien+London": tod < 570, "NY": (tod >= 570) & (tod < 960)}; rows = []
    for step, modus, k, z, s, T, nah, (sn, sv) in itertools.product((50, 100, 250, 500, 1000), (0, 1), (1, 2, 4), (5, 10, 20), (5, 10, 20), (15, 60), (1.0, 3.0), sess.items()):
        v, t = rund_sim(O, H, L, C, tag, sv, atr, float(step), off_frac * step, modus, k, float(z), float(s), T, nah)
        a1 = v[t < g1]
        if len(a1) < 0.3 * n1: continue
        a2 = v[(t >= g1) & (t < g2)]; a3 = v[t >= g2]
        rows.append((step, "Ausbruch" if modus == 0 else "Abprall", k, z, s, T, nah, sn, len(a1) / n1, (a1 > 0).mean(), pf(a1), pf(a2), pf(a3), len(a3) / n3, a3.sum() / n3))
    R = pd.DataFrame(rows, columns=["Schritt", "Modus", "k_Ticks", "Ziel", "Stop", "Zeit", "Naehe_ATR", "Sitzung", "T1_Tag", "WR1", "PF1", "PF2", "PF3", "T3_Tag", "USD3_Tag"])
    f = R[(R.PF1 >= 1.1) & (R.PF2 >= 1.1)]; top = f.sort_values("PF1", ascending=False).head(20)
    print(f"  {name}: {len(R)} Varianten (>= 0,3/Tag) | Median PF ges. Teil 1/2/3 {R.PF1.median():.3f}/{R.PF2.median():.3f}/{R.PF3.median():.3f} | bester PF1 {R.PF1.max():.2f} | PF1&PF2 >= 1,1: {len(f)}"
          + (f" | Endtest Top 20: Median PF3 {top.PF3.median():.2f}, bester {top.PF3.max():.2f}, Anteil > 1 {(top.PF3 > 1).mean():.0%}, >= 4: {(top.PF3 >= 4).sum()}" if len(top) else ""), flush=True)
    print("   je Modus/Schritt Median PF (alle 3 Teile zusammen gemittelt): " + ", ".join(f"{m} {st}: {g[['PF1', 'PF2', 'PF3']].median().mean():.3f}" for (m, st), g in R.groupby(["Modus", "Schritt"])), flush=True)
    return R, top
if __name__ == "__main__":
    pd.set_option("display.width", 250); B = balken()
    R, top = suche(B, "ECHT (runde Marken)", 0.0); R.to_csv("nacht/r443_runde_zahlen.csv", index=False); print(top.round(2).to_string(index=False), flush=True)
    for off in (0.37, 0.61): suche(B, f"VERSCHOBEN um {off:.0%} der Schrittweite", off)
