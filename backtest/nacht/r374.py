# Runde 374: "Ich will die eingezeichneten Wellen mitnehmen" (Nutzer-Bild 01.10. MNQ 4REN: Wellen 35-50 Pkt in 2-3 min).
# Frage: Wie weit laeuft eine Welle NACHDEM sie erkennbar ist? Zickzack mit Schwelle T Punkten: Welle bestaetigt, sobald Kurs T vom Extrem weg ist.
# Bester realistischer Fang = Einstieg bei Bestaetigung, Ausstieg bei Bestaetigung der Gegenwelle = Wellenlaenge L - 2T. Zufallsweg: E[L] = 2T -> Fang 0.
# Lucid-Kosten ~1 Pkt je Runde (Gebuehr + Schlupf). Alle Sitzungen, Ticks.
import sys; sys.argv = ["x"]
exec(open("nacht/r370.py").read().split("\nif __name__ == ")[0].split("BOX = (")[0])
@numba.njit
def zickzack(px, T):
    out = np.empty(len(px)); k = 0; ri = 0; ext = px[0]; start = px[0]
    for i in range(len(px)):
        p = px[i]
        if ri >= 0 and p > ext: ext = p
        if ri <= 0 and p < ext: ext = p
        if ri == 0:
            if p >= start + T: ri = 1; ext = p
            elif p <= start - T: ri = -1; ext = p
        elif ri == 1 and p <= ext - T: out[k] = ext - start; k += 1; start = ext; ri = -1; ext = p
        elif ri == -1 and p >= ext + T: out[k] = start - ext; k += 1; start = ext; ri = 1; ext = p
    return out[:k]
rows = []
for sn in SITZ:
    L = {T: [] for T in (3, 5, 8, 10, 15, 20, 30)}; n = 0
    for tg, px, ts, sz, sg, ts0, te, vor in tage(sn):
        n += 1
        for T in L: L[T].append(zickzack(px, float(T))[1:])
    for T, l in L.items():
        a = np.concatenate(l); fang = a - 2 * T
        rows.append(dict(Sitzung=sn, Schwelle_T=T, Wellen_je_Tag=round(len(a) / n, 1), Welle_Schnitt=round(a.mean(), 1), Welle_Median=round(np.median(a), 1), Verhaeltnis_L_zu_2T=round(a.mean() / (2 * T), 3),
                         Anteil_L_ueber_2T_plus_Kosten=f"{(a > 2 * T + 1).mean():.0%}", Fang_je_Welle_vor_Kosten=round(fang.mean(), 2), Fang_nach_Kosten_USD_Tag=round((fang - 1).mean() * 2 * len(a) / n, 1),
                         Wellen_ueber_35=round((a >= 35).sum() / n, 1)))
R = pd.DataFrame(rows); R.to_csv("nacht/r374_wellen.csv", index=False); pd.set_option("display.width", 300)
print(R.to_string(index=False))
