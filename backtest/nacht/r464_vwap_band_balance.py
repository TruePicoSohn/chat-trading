# Runde 464 (Nutzer-Reel Andrea Cimi/Deepcharts): VWAP +-2-Sigma-Fade NUR im ausgeglichenen Markt, Ziel VWAP. 5 Jahre echte MNQ-1-Min (2021-09..2026-09), Kassa 09:30-16:00.
#   VWAP + volumengewichtete Std.-Abw. ab 09:30. Signal: Kerze sticht durch +-k Sigma (k 1,5/2/2,5) und SCHLIESST wieder innerhalb (Ablehnung) -> Markt naechste Kerze gegen die Bewegung.
#   Balance-Filter (Ersatz fuer Market Profile): VWAP-Steigung der letzten 60 Min < s x Bandbreite (s 0,1/0,25/aus) UND Kurs hat den VWAP heute >= n mal gekreuzt (n 0/2/4).
#   Stop: Extrem der Signalkerze + m x Sigma (m 0,25/0,5/1), Ziel VWAP (zum Einstieg) bzw. Halbweg; spaetestens 15:55. Ab 10:00, max 1 Trade gleichzeitig. Kosten 0,5 Pkt + 1 Tick je Markt-Seite.
#   Kontrolle: Balance-Filter AUS (= nackter Band-Fade, den Cimi selbst durchstreicht) und Gegenrichtung (Ausbruch mit). Lernen 2/3 / Test 1/3.
import sys, itertools; _s = open("nacht/r448_genetik_5jahre.py").read(); exec(_s[:_s.rindex('\nif __name__')])
@numba.njit
def fade(O, H, L, C, tag, tod, vw, sd, slope, kreuz, k, smax, nmin, m, ziel, modus):
    n = len(O); res = np.empty(n); rt = np.empty(n, np.int64); q = 0; pos = 0; e = 0.0; st = 0.0; zi = 0.0
    for i in range(1, n - 1):
        if pos != 0:
            if (pos == 1 and L[i] <= st) or (pos == -1 and H[i] >= st):
                x = (min(O[i], st) if pos == 1 else max(O[i], st)) - pos * TK; res[q] = (x - e) * pos - 0.5; rt[q] = tag[i]; q += 1; pos = 0
            elif (pos == 1 and H[i] >= zi + TK) or (pos == -1 and L[i] <= zi - TK):
                res[q] = (zi - e) * pos - 0.5; rt[q] = tag[i]; q += 1; pos = 0
            elif tod[i] >= 955 or tag[i + 1] != tag[i]:
                res[q] = (C[i] - pos * TK - e) * pos - 0.5; rt[q] = tag[i]; q += 1; pos = 0
            continue
        if tod[i] < 600 or tod[i] >= 940 or sd[i] <= 0 or tag[i + 1] != tag[i]: continue
        oben = vw[i] + k * sd[i]; unten = vw[i] - k * sd[i]; d = 0
        if H[i] >= oben and C[i] < oben: d = -1
        elif L[i] <= unten and C[i] > unten: d = 1
        if d == 0: continue
        if smax > 0 and abs(slope[i]) > smax * 2 * k * sd[i]: continue
        if kreuz[i] < nmin: continue
        if modus == 1: d = -d
        e = O[i + 1] + d * TK
        if modus == 0:
            ext = L[i] if d == 1 else H[i]; st = ext - d * m * sd[i]
            zi = vw[i] if ziel == 0 else e + (vw[i] - e) * 0.5
            if (zi - e) * d <= 2 * TK or (e - st) * d <= 0: continue
        else:
            st = vw[i]; zi = e + d * abs(e - vw[i])
            if (e - st) * d <= 0: continue
        pos = d
    return res[:q] * 2.0, rt[:q]
if __name__ == "__main__":
    pd.set_option("display.width", 250); B, t, DATEN = lade5(); tag = B["tag"]; tod = B["tod"]; O, H, L, C, V = B["O"], B["H"], B["L"], B["C"], B["V"]
    rth = (tod >= 570) & (tod < 960); g = pd.DataFrame({"tag": tag, "p": (H + L + C) / 3, "v": np.where(rth, np.maximum(V, 1), 0.0)})
    g["pv"] = g.p * g.v; g["p2v"] = g.p ** 2 * g.v
    cv = g.groupby("tag").v.cumsum(); vw = (g.groupby("tag").pv.cumsum() / cv.replace(0, np.nan)).to_numpy(); var = (g.groupby("tag").p2v.cumsum() / cv.replace(0, np.nan)).to_numpy() - vw ** 2
    sd = np.sqrt(np.maximum(np.nan_to_num(var), 0)); vw = np.nan_to_num(vw)
    slope = vw - np.r_[np.full(60, np.nan), vw[:-60]]; slope[np.r_[np.ones(60, bool), tag[60:] != tag[:-60]]] = np.nan; slope = np.nan_to_num(slope, nan=1e9)
    seite = np.sign(C - vw); x = (seite != np.r_[0, seite[:-1]]) & rth & np.r_[False, tag[1:] == tag[:-1]] & (seite != 0)
    kreuz = pd.Series(x.astype(int)).groupby(tag).cumsum().to_numpy().astype(np.int64)
    tage = np.unique(tag); gL = tage[int(len(tage) * 2 / 3)]; rows = []
    for k, smax, nmin, m, ziel, modus in itertools.product((1.5, 2.0, 2.5), (0.0, 0.1, 0.25), (0, 2, 4), (0.25, 0.5, 1.0), (0, 1), (0, 1)):
        if modus == 1 and (m != 0.5 or ziel != 0): continue
        v, rt_ = fade(O, H, L, C, tag, tod, vw, sd, slope, kreuz, k, smax, nmin, m, ziel, modus)
        if len(v) < 50: continue
        jj = np.array([DATEN[q][2:6] for q in rt_])
        rows.append(("Fade" if modus == 0 else "Ausbruch (Kontrolle)", k, "aus" if smax == 0 else smax, nmin, m, "VWAP" if ziel == 0 else "halber Weg", len(v), len(v) / len(tage), (v > 0).mean(), pf(v[rt_ < gL]), pf(v[rt_ >= gL]), pf(v), v.mean(), min(pf(v[jj == y]) for y in set(jj) if (jj == y).sum() >= 10)))
    R = pd.DataFrame(rows, columns=["Modus", "Sigma", "Steigung_max", "VWAP_Kreuzungen_min", "Stop_Sigma", "Ziel", "Trades", "je_Tag", "WR", "PF_Lernen", "PF_Test", "PF_ges", "USD_je_Trade", "schlechtestes_Jahr"])
    R.to_csv("nacht/r464_vwap.csv", index=False)
    print("Median PF (Lernen/Test) nach Filter:"); print(R.groupby(["Modus", "Steigung_max", "VWAP_Kreuzungen_min"])[["PF_Lernen", "PF_Test", "je_Tag"]].median().round(2).to_string())
    print("\nBeste 12 nach Lernteil (Fade):"); print(R[R.Modus == "Fade"].sort_values("PF_Lernen", ascending=False).head(12).round(2).to_string(index=False))
