# r612: Pyramiding fuer Kern-Bot Fassung 5 (Nutzer 26.11.: "was wenn wir Pyramiding einbauen bei Fassung 5") - NUR 2021-heute, Logik/Kosten wie r606.
# Nachkauf in einen LAUFENDEN Gewinner: erreicht der Kurs Einstieg + k x R (R = Stop-Abstand beim Einstieg), kommt ein Nachkauf von QA MNQ dazu (Stop-Order genau dort,
# bei Kurssprung zur Eroeffnung). Alle Kontrakte gehen gemeinsam am Ziel (2R ab Ersteinstieg), am Stop oder um 15:55 raus. Stop nach dem Nachkauf: unveraendert oder
# auf Break-even des Ersteinstiegs. Nachkauf kostet ebenfalls 1,74 Pkt je Kontrakt. Grundgroesse 3 MNQ je Bot, Fassung-5-Regeln (gleiche Richtung, Sperre 600 $).
# VORAB festgelegt (vor jedem Ergebnis):
#   Raster k in {0,5, 0,75, 1,0} x Stop nach Nachkauf in {unveraendert, Break-even} x Nachkauf QA in {1, 3} MNQ = 12 Varianten.
#   ENTWICKLUNG 2021-23: Kandidat, wenn Sharpe UND PF hoeher als Fassung 5 UND Sharpe in >= 2 von 3 Jahren hoeher UND mind. ein k-Nachbar (gleicher Stop, gleiches QA)
#   die ersten zwei Bedingungen ebenfalls erfuellt. Wahl = hoechste Sharpe; sonst KEIN Test.
#   TEST 2024-26 einmal (Achtung: zweiter Test auf diesen Jahren fuer Fassung-5-Aenderungen, deshalb streng): BESTANDEN, wenn Sharpe UND PF UND $/Monat hoeher UND
#   Sharpe in >= 2 von 3 Testjahren hoeher UND max. Rueckgang nicht mehr als 25 % groesser.
import sys, json, warnings; warnings.filterwarnings("ignore")
exec(open("nacht/r606_verbessern_ab2021.py").read().rsplit('if __name__ == "__main__":', 1)[0])
ausstieg0 = ausstieg; PYR = dict(k=None, be=False, qa=0, qty=3)

def ausstieg(j_ein, e, d, sl, tp, j_ende, pfad_ein=None, be_R=None, trail_R=None):
    """Wie r606 (ohne be_R/trail_R), plus Nachkauf. Rueckgabe: Punkte je Grundkontrakt inkl. Nachkauf-Anteil (Nachkauf-Pkt nach Kosten x QA/qty), Ausstiegsbar."""
    if PYR["k"] is None: return ausstieg0(j_ein, e, d, sl, tp, j_ende, pfad_ein, be_R, trail_R)
    R0 = abs(e - sl); trig = e + d * PYR["k"] * R0; ae = None
    def erg(px, k):
        p = (px - e) * d
        if ae is not None: p += ((px - ae) * d - KOST) * PYR["qa"] / PYR["qty"]
        return p, k
    for k in range(j_ein, j_ende + 1):
        if k == j_ende: return erg(O[k], k)
        if k == j_ein and pfad_ein is not None: pp = pfad_ein
        else:
            pp = pfad(O[k], H[k], L[k], C[k])
            if k > j_ein:
                if (d == 1 and O[k] <= sl) or (d == -1 and O[k] >= sl): return erg(O[k], k)
                if not np.isnan(tp) and ((d == 1 and O[k] >= tp) or (d == -1 and O[k] <= tp)): return erg(O[k], k)
                if ae is None and (O[k] - trig) * d >= 0:
                    ae = O[k]
                    if PYR["be"] and (e - sl) * d > 0: sl = e
        a = pp[0]
        for b in pp[1:]:
            if d == 1:
                if b < a and b <= sl: return erg(sl, k)
                if b > a:
                    if ae is None and a < trig <= b:
                        ae = trig
                        if PYR["be"] and e > sl: sl = e
                    if not np.isnan(tp) and b >= tp: return erg(tp, k)
            else:
                if b > a and b >= sl: return erg(sl, k)
                if b < a:
                    if ae is None and a > trig >= b:
                        ae = trig
                        if PYR["be"] and e < sl: sl = e
                    if not np.isnan(tp) and b <= tp: return erg(tp, k)
            a = b
    return np.nan, j_ende

VAR = [(f"k {k:.2f}".replace(".", ",") + f" | Stop {'Break-even' if be else 'unveraendert'} | +{qa} MNQ", dict(k=k, be=be, qa=qa)) for qa in (1, 3) for be in (False, True) for k in (0.5, 0.75, 1.0)]

def lauf(pyr, jahre, P=BASIS):
    PYR.update(dict(k=None, be=False, qa=0, qty=P["qty"]), **pyr); T = kandidaten(P, *jahre); PYR.update(k=None); return T

def selbsttest():
    """Ohne Pyramiding identisch mit r606; Nachkauf mit QA=0 ebenfalls identisch (nur Pfad-Logik)."""
    T0 = lauf({}, (2021, 2023)); PYR.update(k=0.5, be=False, qa=0, qty=3); T1 = kandidaten(BASIS, 2021, 2023); PYR.update(k=None)
    assert len(T0) == len(T1) and np.allclose(T0.pkt.values, T1.pkt.values), "Pyramiding-Pfad ohne Nachkauf weicht ab"
    # Stop unveraendert: Grundteil identisch; Differenz = 0 (kein Nachkauf) oder (p0 - k*R - Kosten) x QA/3 (Nachkauf genau am Ausloeser) bzw. kleiner (Kurssprung)
    PYR.update(k=1.0, be=False, qa=3, qty=3); T2 = kandidaten(BASIS, 2021, 2023); PYR.update(k=None)
    assert len(T2) == len(T0) and (T2.j_aus.values == T0.j_aus.values).all(), "Ausstiege mit Nachkauf (Stop unveraendert) weichen ab"
    diff = T2.pkt.values - T0.pkt.values; p0 = T0.pkt.values + KOST; soll = (p0 - 1.0 * T0.R.values - KOST) * 1.0
    genau = np.isclose(diff, 0) | np.isclose(diff, soll); luecke = (~genau) & (diff < soll + 1e-9)
    assert (genau | luecke).all(), "Nachkauf-Rechnung unplausibel"
    print(f"SELBSTTEST OK: Pfad mit QA=0 identisch zu Fassung 5 ({len(T0)} Trades); Nachkauf k=1: {int((~np.isclose(diff, 0)).sum())} ausgeloest, "
          f"{int(luecke.sum())} davon mit Kurssprung-Fuellung (schlechter als Ausloeser)")

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "entwicklung"
    pd.set_option("display.width", 260)
    if modus == "entwicklung":
        selbsttest(); JR = (2021, 2023); B0 = kennz(lauf({}, JR), BASIS, JR); print("BASIS Fassung 5, 2021-23:", B0); z = [dict(Variante="Basis Fassung 5", k=np.nan, be=False, qa=0, **B0)]
        for nm, pyr in VAR: z.append(dict(Variante=nm, **pyr, **kennz(lauf(pyr, JR), BASIS, JR)))
        R = pd.DataFrame(z); R["besser gesamt"] = (R.Sharpe > B0["Sharpe"]) & (R.PF > B0["PF"])
        R["Jahre besser"] = sum((R[f"Sharpe {j}"] > B0[f"Sharpe {j}"]).astype(int) for j in range(2021, 2024))
        ks = [0.5, 0.75, 1.0]
        R["Nachbar ok"] = [bool(((R.be == r.be) & (R.qa == r.qa) & R.k.isin([ks[i] for i in (ks.index(r.k) - 1, ks.index(r.k) + 1) if 0 <= i < 3]) & R["besser gesamt"]).any()) if r.qa else False for r in R.itertuples()]
        R["KANDIDAT"] = R["besser gesamt"] & (R["Jahre besser"] >= 2) & R["Nachbar ok"]; print(R.drop(columns=["k", "be", "qa"]).to_string(index=False)); R.to_csv("nacht/r612_entwicklung.csv", index=False)
        K_ = R[R.KANDIDAT].sort_values("Sharpe", ascending=False)
        if len(K_):
            w = K_.iloc[0]; json.dump({"erstellt": "VOR dem Blick auf 2024-2026", "Variante": w.Variante, "pyr": {"k": float(w.k), "be": bool(w.be), "qa": int(w.qa)}, "basis_entwicklung": B0,
                                      "entwicklung": {c: float(w[c]) for c in ("PF", "Sharpe", "$/Monat", "max. Rueckgang $")},
                                      "urteil": "BESTANDEN, wenn 2024-26 Sharpe UND PF UND $/Monat hoeher UND Sharpe in >= 2/3 Testjahren hoeher UND Rueckgang <= 1,25 x Basis"},
                      open("nacht/r612_vorab.json", "w"), indent=1, ensure_ascii=False, default=float)
            print("VORAB festgeschrieben:", w.Variante)
        else: print("KEIN Kandidat -> kein Test")
    if modus == "test":
        V = json.load(open("nacht/r612_vorab.json")); JR = (2024, 2026); B = kennz(lauf({}, JR), BASIS, JR); K = kennz(lauf(V["pyr"], JR), BASIS, JR)
        P1 = dict(BASIS, eine=True); B1 = kennz(lauf({}, JR, P1), P1, JR); K1 = kennz(lauf(V["pyr"], JR, P1), P1, JR)
        R = pd.DataFrame([dict(Variante="Fassung 5", **B), dict(Variante="Fassung 5 + " + V["Variante"], **K),
                          dict(Variante="(Info) F5 nur eine Position", **B1), dict(Variante="(Info) F5 eine Position + Pyramiding", **K1)]); print(R.to_string(index=False))
        jb = sum(int(K[f"Sharpe {j}"] > B[f"Sharpe {j}"]) for j in range(2024, 2027))
        ok = K["Sharpe"] > B["Sharpe"] and K["PF"] > B["PF"] and K["$/Monat"] > B["$/Monat"] and jb >= 2 and K["max. Rueckgang $"] >= 1.25 * B["max. Rueckgang $"]
        print(f"\nVORAB-URTEIL Test 2024-26: {'BESTANDEN' if ok else 'NICHT bestanden'} (Testjahre Sharpe besser: {jb}/3)"); R.to_csv("nacht/r612_test.csv", index=False)
