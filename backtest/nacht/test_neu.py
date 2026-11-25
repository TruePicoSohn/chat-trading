# Pruefprogramm 2 fuer die neuen Bausteine r574-r576c (Nutzer 25.11.: "schau dass dein Backtesting-Programm perfekt ist und keine Fehler hat").
# T6  sim() mit verschobener Uhr (CME-Tag ab 18:00 NY, r576) gegen einen unabhaengigen Python-Referenz-Simulator, Zufalls-Setups zu ALLEN Uhrzeiten + Invarianten
# T7  Zufalls-Einstiege Nacht/Tag auf verschobener Uhr: brutto ~ 0 (Maschine fair, auch nachts)
# T8  MFFU-Kontosimulator konto() (r575) gegen Handrechnungen (Eval-Ziel, nachlaufende MLL, Sperre bei +100, Tagespause, Groesse, 40 Micros, Konsistenz, Puffer, Abo)
# T9  Abschneide-Tests (kein Zukunftswissen): r574 strategien(), r574b setups(), r576 setups_sitzung() (10 Eroeffnungen), r576b familie(), r568/r575 MSNR-Ereignisse
# T10 Sommerzeit: Eroeffnungs-Minuten von London/Frankfurt/Tokio/Hongkong/London-Schluss in NY-Zeit plausibel und jeden Handelstag vorhanden
# T11 MSNR-R aus echtem Fuellkurs (r575-Fix): mit Kosten 0 und Ziel 2R darf kein Trade ueber +2R liegen; Zieltreffer genau +2R
# T12 bestehendes Testprogramm test_ict_lib.py (T1-T5) erneut
# Aufruf: python3 nacht/test_neu.py
import sys, os, subprocess, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import ict_lib as I
fehler = 0; SCR = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/"; os.makedirs(SCR, exist_ok=True)
def melde(ok, text):
    global fehler
    print(f"  {'OK    ' if ok else 'FEHLER'} {text}", flush=True); fehler += 0 if ok else 1
def ns(datei, marker=None, rsplit=False):
    code = open(datei).read()
    if marker: code = code.rsplit(marker, 1)[0] if rsplit else code.split(marker)[0]
    g = {"__name__": "modul"}; exec(code, g); return g
N576 = ns("nacht/r576_sitzungen.py", 'ZR = ((')
D = N576["laden"]("daten/mnq_1m_db.parquet"); O, H, L, C, MS, TS = D["O"], D["H"], D["L"], D["C"], D["MS"], D["TS"]

# ---------------------------------------------------------------- T6
print("T6 sim() auf CME-Tag (ab 18:00 NY) gegen Referenz-Simulator")
def ref_sim(setups, MIa, TAGa, ende, kost, rmin, rmax):
    erg = []; frei = 0; tag = None; anz = 0
    def pfad(k): return [O[k], L[k], H[k], C[k]] if O[k] - L[k] <= H[k] - O[k] else [O[k], H[k], L[k], C[k]]
    def treffer(pk, d, stop, ziel):
        for a, b in zip(pk[:-1], pk[1:]):
            if d == 1 and b < a and b <= stop: return stop
            if d == 1 and b > a and ziel and b >= ziel: return ziel
            if d == -1 and b > a and b >= stop: return stop
            if d == -1 and b < a and ziel and b <= ziel: return ziel
        return None
    for (p, d, typ, lim, sl, rr, ab) in setups:
        r = [np.nan, np.nan, -1, -1]
        if p >= len(O) or p < frei: erg.append(r); continue
        if TAGa[p] != tag: tag = TAGa[p]; anz = 0
        if anz >= 3 or MIa[p] >= ende: erg.append(r); continue
        j = None
        if typ == 1: j, e, rest = p, O[p], pfad(p)
        else:
            for k in range(p, min(ab, len(O))):
                if TAGa[k] != TAGa[p] or MIa[k] >= ende: break
                if (d == 1 and O[k] <= lim - 0.25) or (d == -1 and O[k] >= lim + 0.25): j, e, rest = k, O[k], pfad(k); break
                pk = pfad(k); hit = None
                for q in range(1, 4):
                    if d == 1 and pk[q - 1] > lim - 0.25 >= pk[q]: hit = q; break
                    if d == -1 and pk[q - 1] < lim + 0.25 <= pk[q]: hit = q; break
                if hit is not None: j, e, rest = k, lim, [lim] + pk[hit:]; break
        if j is None: erg.append(r); continue
        R = (e - sl) * d
        if R > rmax or 0 < R < rmin: erg.append(r); continue
        anz += 1; r[2] = j
        for v, dd in ((0, d), (1, -d)):
            ex = j
            if R <= 0: r[v] = -kost
            else:
                stop = e - dd * R; ziel = e + dd * rr * R if rr > 0 else 0.0; x = treffer(rest, dd, stop, ziel)
                if x is not None: r[v] = (x - e) * dd - kost
                else:
                    letzte = j
                    for k in range(j + 1, len(O)):
                        if TAGa[k] != TAGa[j]: r[v] = (C[letzte] - e) * dd - kost; ex = letzte; break
                        if MIa[k] >= ende: r[v] = (O[k] - e) * dd - kost; ex = k; break
                        if (dd == 1 and O[k] <= stop) or (dd == -1 and O[k] >= stop): r[v] = (O[k] - e) * dd - kost; ex = k; break
                        if ziel and ((dd == 1 and O[k] >= ziel) or (dd == -1 and O[k] <= ziel)): r[v] = (ziel - e) * dd - kost; ex = k; break
                        x = treffer(pfad(k), dd, stop, ziel)
                        if x is not None: r[v] = (x - e) * dd - kost; ex = k; break
                        letzte = k
            if v == 0: frei = ex + 1; r[3] = ex
        erg.append(r)
    return np.array(erg, float)
rng = np.random.default_rng(576); jahr = D["JAHR"]
for ende in (240, 900, 1315):
    pool = np.flatnonzero((MS < ende) & (jahr >= 2023)); idx = np.sort(rng.choice(pool, 1500, replace=False))
    dr = rng.choice([-1, 1], len(idx)); typ = rng.choice([0, 1], len(idx)); dist = rng.uniform(2, 40, len(idx))
    lim = np.where(typ == 0, C[idx - 1] - dr * rng.uniform(0, 15, len(idx)), 0.0); ref = np.where(typ == 0, lim, C[idx - 1])
    sl = ref - dr * dist; rr = rng.choice([0.0, 1.0, 2.0, 3.0], len(idx)); ab = idx + rng.integers(1, 120, len(idx))
    out, fi, ex = I.sim(idx.astype(np.int64), dr.astype(np.int64), typ.astype(np.int64), lim, sl, rr, ab.astype(np.int64), O, H, L, C, MS, TS, 1.99, ende, 4.0, 150.0)
    Rf = ref_sim(list(zip(idx, dr, typ, lim, sl, rr, ab)), MS, TS, ende, 1.99, 4.0, 150.0)
    ok = np.array_equal(fi, Rf[:, 2].astype(int)) and np.array_equal(np.isnan(out), np.isnan(Rf[:, :2])) and np.nanmax(np.abs(out - Rf[:, :2])) < 1e-9 \
         and np.array_equal(ex[fi >= 0], Rf[fi >= 0, 3].astype(int))
    g = fi >= 0; inv = (TS[ex[g]] == TS[fi[g]]).all() and (MS[fi[g]] < ende).all() and ((MS[ex[g]] <= ende) | (MS[np.maximum(ex[g] - 1, 0)] < ende)).all()
    melde(ok, f"Ende {ende:4d} (Min. seit 18:00): 1.500 Zufalls-Setups gleich der Referenz (gefuellt {g.sum()})")
    melde(inv, f"Ende {ende:4d}: kein Trade ueber die 18:00-Tagesgrenze, Einstieg vor Ende, Ausstieg spaetestens zur Ende-Minute")

# ---------------------------------------------------------------- T7
print("T7 Zufalls-Einstiege auf verschobener Uhr (Kosten 0 -> Erwartung brutto 0)")
for nm, lo, hi in (("Nacht 18:00-09:00", 0, 900), ("Tag 09:30-15:00", 930, 1260)):
    pool = np.flatnonzero((MS >= lo) & (MS < hi) & (jahr >= 2019)); idx = np.sort(rng.choice(pool, 40000, replace=False))
    dr = rng.choice([-1, 1], len(idx)); sl = C[idx - 1] - dr * 10.0
    out, fi, ex = I.sim(idx.astype(np.int64), dr.astype(np.int64), np.ones(len(idx), np.int64), np.zeros(len(idx)), sl, np.full(len(idx), 1.0), idx + 1,
                        O, H, L, C, MS, TS, 0.0, 1315, 4.0, 150.0)
    x = out[fi >= 0, 0]; x = x[~np.isnan(x)]; se = x.std() / np.sqrt(len(x))
    melde(abs(x.mean()) < 3 * se + 0.05, f"{nm}: {len(x)} Trades, brutto Mittel {x.mean():+.3f} Pkt (3 SE = {3 * se:.3f})")

# ---------------------------------------------------------------- T8
print("T8 MFFU-Kontosimulator gegen Handrechnungen")
N575 = ns("nacht/r575_mffu_2k.py", 'if __name__ == "__main__":', rsplit=True); konto = N575["konto"]; EP = N575["EPOCHE"]
k0 = (pd.Timestamp("2024-01-01") - EP).days
def lauf_k(tagesliste, risiko=1000.0, Req=50.0, extra_tage=0):
    """tagesliste: je Tag Liste von $-Ergebnissen; bei risiko 1000 / Req 50 -> 10 Micros -> 1 R = 1.000 $."""
    n = int(min(risiko // (Req * 2), 40)); kal = np.arange(k0, k0 + len(tagesliste) + extra_tage)
    tr = {int(kal[i]): [(p / (Req * 2 * n), Req) for p in tg] for i, tg in enumerate(tagesliste) if tg}
    return konto(kal, tr, 0, len(kal), risiko)
mon, ev, anz, erste = lauf_k([[1500], [1600], [1400], [1300], [200], [600], [500], [100]])
aus = sum(v[0] for v in mon.values()); geb = sum(v[1] for v in mon.values())
melde(ev == 1 and anz == 2 and abs(aus - 0.8 * (800 + 1200)) < 1e-6 and abs(geb - 107) < 1e-6,
      f"Eval bestanden (3.100 $ an Tag 2), Konsistenz verhindert 1. Auszahlung bei 2.700 $ (bester Tag 1.400 > 50 %), dann 800 $ + 1.200 $ brutto -> {aus:.0f} $ an Trader (Soll 1.600), Gebuehr {geb:.0f} (Soll 107)")
mon, ev, *_ = lauf_k([[1500], [-1600]]); melde(ev == 1, "nachlaufende MLL: +1.500 dann -1.600 (Stand -100 > MLL -500) -> kein Bruch")
mon, ev, *_ = lauf_k([[1500], [-1600], [-450]]); melde(ev == 2, "... dann -450 (Stand -550 < -500) -> Bruch, neue Eval")
mon, ev, *_ = lauf_k([[-600, -600, -600], [-700]]); melde(ev == 1, "Tagespause 1.000 $: dritter Trade nach -1.200 entfaellt -> Stand -1.900 (sonst -2.500 = Bruch)")
mon, ev, *_ = lauf_k([[2500], [-2350]]); melde(ev == 1, "MLL-Sperre bei +100: Hoch 2.500 -> MLL 100; Stand 150 -> kein Bruch")
mon, ev, *_ = lauf_k([[2500], [-2350], [-100]]); melde(ev == 2, "... Stand 50 < 100 -> Bruch")
kal = np.arange(k0, k0 + 3); mon, ev, *_ = konto(kal, {int(k0): [(-4.2, 60.0)]}, 0, 3, 500.0); mon2, ev2, *_ = konto(kal, {int(k0): [(-4.1, 60.0)]}, 0, 3, 500.0)
melde(ev == 2 and ev2 == 1, "Groesse: 500 $ Risiko / 60 Pkt -> 4 Micros (-4,2 R = -2.016 $ Bruch, -4,1 R = -1.968 $ kein Bruch)")
kal = np.arange(k0, k0 + 3); mon, ev, *_ = konto(kal, {int(k0): [(-0.5, 50.0)]}, 0, 3, 10000.0)
melde(ev == 1, "40-Micro-Grenze: 10.000 $ Risiko / 50 Pkt -> 40 statt 100 Micros (-0,5 R = -2.000 $ statt -5.000 $, MLL -2.000 nicht unterschritten)")
mon, ev, *_ = lauf_k([[]] * 95); geb = sum(v[1] for v in mon.values()); melde(abs(geb - 4 * 107) < 1e-6, f"Abo: 95 Tage Eval ohne Abschluss -> 4 Gebuehren ({geb:.0f} $, Soll 428)")
mon, ev, anz, _ = lauf_k([[1500], [1600], [900], [900], [750]]); melde(anz == 0, "Puffer: Funded-Stand 2.550 < 2.100 + 500 -> keine Auszahlung (Konsistenz waere erfuellt)")
mon, ev, anz, _ = lauf_k([[1500], [1600], [900], [900], [750], [50]]); aus = sum(v[0] for v in mon.values())
melde(anz == 1 and abs(aus - 400) < 1e-6, f"... +50 -> 2.600: Auszahlung 500 $ brutto = {aus:.0f} $ an Trader (Soll 400)")

# ---------------------------------------------------------------- T9
print("T9 Abschneide-Tests (Daten bis 01.07.2024 12:00 NY; alles davor muss identisch sein)")
cut = int((pd.Timestamp("2024-07-01 16:00") - pd.Timestamp("1970-01-01")).total_seconds())
K = pd.read_parquet("daten/mnq_1m_db.parquet"); KT = K[K.t < cut]; pt = SCR + "mnq_schnitt.parquet"; KT.to_parquet(pt); del K
tag_cut = (pd.Timestamp("2024-07-01") - pd.Timestamp("2000-01-01")).days; i_cut = int(np.flatnonzero(D["TAG"] == tag_cut)[0])
def vergleich(name, A, B, grenze):
    a = sorted(tuple(np.round(x, 6)) for x in A if x[0] < grenze); b = sorted(tuple(np.round(x, 6)) for x in B if x[0] < grenze); return a == b, len(a), len(b)
N574 = ns("nacht/r574_strategien_100.py", 'ZR = (')
Df, tf_, Tf, TFf = N574["vorbereiten"]("daten/mnq_1m_db.parquet"); Sf = N574["strategien"](Df, tf_, Tf, TFf)
Dc, tc_, Tc, TFc = N574["vorbereiten"](pt); Sc = N574["strategien"](Dc, tc_, Tc, TFc)
schlecht = []
for nm in sorted(set(Sf) | set(Sc)):
    A = np.c_[Sf[nm]] if nm in Sf else np.zeros((0, 3)); B = np.c_[Sc[nm]] if nm in Sc else np.zeros((0, 3))
    ok, na, nb = vergleich(nm, A, B, i_cut)
    if not ok: schlecht.append(f"{nm} ({na}/{nb})")
melde(not schlecht, f"r574: {len(set(Sf) | set(Sc))} Strategien vor dem Schnitt identisch" + (f" - ABWEICHEND: {schlecht[:6]}" if schlecht else ""))
N574b = ns("nacht/r574b_momentum_nachbarn.py", "if __name__")
for (t, k, refart) in ((630, 0.2, "Eroeffnung"), (585, 0.1, "Vortagesschluss")):
    A = np.c_[N574b["setups"](Df, tf_, Tf, t, k, 0.25, refart)]; B = np.c_[N574b["setups"](Dc, tc_, Tc, t, k, 0.25, refart)]
    ok, na, nb = vergleich("", A, B, i_cut); melde(ok, f"r574b Momentum t={t} k={k} {refart}: identisch ({na}/{nb})")
del Df, Dc, TFf, TFc, Sf, Sc
Dk = N576["laden"](pt); n_c = len(Dk["O"]); schlecht = []; n_ges = 0
for nm, clock, minute, nacht in N576["SITZ"]:
    Sa = N576["setups_sitzung"](D, N576["oeffnungen"](D, clock, minute)); Sb = N576["setups_sitzung"](Dk, N576["oeffnungen"](Dk, clock, minute))
    for va in set(Sa) | set(Sb):
        A = Sa.get(va, np.zeros((0, 5))); B = Sb.get(va, np.zeros((0, 5))); ok, na, nb = vergleich("", A[:, :3], B[:, :3], n_c); n_ges += 1
        if not ok: schlecht.append(f"{nm}/{va} ({na}/{nb})")
melde(not schlecht, f"r576: {n_ges} Sitzungs-Varianten vor dem Schnitt identisch" + (f" - ABWEICHEND: {schlecht[:6]}" if schlecht else ""))
N576b = ns("nacht/r576b_nachbarn.py", 'if __name__ == "__main__":'); schlecht = []
for art, (clock, minute), p1, thr, k in (("K1", ("MI", 570), 240, 0.5, 0.5), ("K1", ("MI", 570), 120, 1.0, 0.75), ("K2", ("MIL", 960), 5, 0.2, 0.5)):
    Fa = N576b["familie"](D, N576["oeffnungen"](D, clock, minute), art, p1, thr, k); Fb = N576b["familie"](Dk, N576["oeffnungen"](Dk, clock, minute), art, p1, thr, k)
    for en in set(Fa) | set(Fb):
        ok, na, nb = vergleich("", Fa.get(en, np.zeros((0, 5)))[:, :3], Fb.get(en, np.zeros((0, 5)))[:, :3], n_c)
        if not ok: schlecht.append(f"{art} {p1}/{thr}/{k} {en}")
melde(not schlecht, "r576b K1/K2-Familien vor dem Schnitt identisch" + (f" - ABWEICHEND: {schlecht}" if schlecht else ""))
N568 = ns("nacht/r568_level_durchbruch.py", 'if __name__ == "__main__":')
_, eva = N568["ereignisse"]("daten/mnq_1m_db.parquet"); _, evb = N568["ereignisse"](pt)
for art in ("L1", "L2", "L3", "L4", "L5"):
    ok, na, nb = vergleich("", np.array(eva[art], float).reshape(-1, 4), np.array(evb[art], float).reshape(-1, 4), i_cut); melde(ok, f"r568/r575 Level-Ereignisse {art} identisch ({na}/{nb})")

# ---------------------------------------------------------------- T9b
print("T9b Abschneide-Tests INNERHALB des Tages (Schnitt 15:00 NY, der Tag bleibt drin: 330 RTH-Minuten), 8 Tage 2019-2026 + Gegenprobe")
N574 = ns("nacht/r574_strategien_100.py", 'ZR = ('); N574b = ns("nacht/r574b_momentum_nachbarn.py", "if __name__")
Df, tf_, Tf, TFf = N574["vorbereiten"]("daten/mnq_1m_db.parquet"); Sf = N574["strategien"](Df, tf_, Tf, TFf); Mf = np.c_[N574b["setups"](Df, tf_, Tf, 630, 0.2, 0.25, "Eroeffnung")]
_, evf = N568["ereignisse"]("daten/mnq_1m_db.parquet"); Kall = pd.read_parquet("daten/mnq_1m_db.parquet")
def boese(D_, tage_, T_):                       # absichtlich falsch: Stop = HEUTIGE Tagesspanne (Zukunft) -> muss auffallen
    return np.array([(int(ii[D_["MI"][ii] == 599][0]) + 1, 1, T_.h.iat[k] - T_.l.iat[k]) for k, (t, ii) in enumerate(tage_) if (D_["MI"][ii] == 599).any()], float)
Bf = boese(Df, tf_, Tf); abw = {"r574": [], "r574b": [], "Level": [], "boese": 0}; n_tage = 0
for tg in ("2019-11-05", "2020-03-17", "2021-06-08", "2022-02-15", "2023-05-10", "2024-07-01", "2025-01-14", "2026-04-21"):
    cu = pd.Timestamp(f"{tg} 15:00", tz="America/New_York").tz_convert("UTC"); cu = int((cu - pd.Timestamp("1970-01-01", tz="UTC")).total_seconds())
    Kall[Kall.t < cu].to_parquet(pt); Dc, tc_, Tc, TFc = N574["vorbereiten"](pt); n_c = len(Dc["O"])
    if tc_[-1][0] != (pd.Timestamp(tg) - pd.Timestamp("2000-01-01")).days: print(f"  Hinweis: {tg} nicht als Handelstag enthalten"); continue
    n_tage += 1; Sc = N574["strategien"](Dc, tc_, Tc, TFc)
    for nm in set(Sf) | set(Sc):
        A = np.c_[Sf[nm]] if nm in Sf else np.zeros((0, 3)); B = np.c_[Sc[nm]] if nm in Sc else np.zeros((0, 3))
        if not vergleich("", A, B, n_c)[0]: abw["r574"].append(f"{tg}:{nm}")
    if not vergleich("", Mf, np.c_[N574b["setups"](Dc, tc_, Tc, 630, 0.2, 0.25, "Eroeffnung")], n_c)[0]: abw["r574b"].append(tg)
    _, evc = N568["ereignisse"](pt)
    for art in ("L1", "L2", "L3", "L4", "L5"):
        if not vergleich("", np.array(evf[art], float).reshape(-1, 4), np.array(evc[art], float).reshape(-1, 4), n_c)[0]: abw["Level"].append(f"{tg}:{art}")
    abw["boese"] += 0 if vergleich("", Bf, boese(Dc, tc_, Tc), n_c)[0] else 1
del Kall
melde(n_tage >= 7 and not abw["r574"], f"r574: alle 101 Strategien an {n_tage} angeschnittenen Tagen identisch" + (f" - ABWEICHEND: {abw['r574'][:8]}" if abw["r574"] else ""))
melde(not abw["r574b"], "r574b Momentum identisch" + (f" - ABWEICHEND: {abw['r574b']}" if abw["r574b"] else ""))
melde(not abw["Level"], "r568/r575 Level-Ereignisse L1-L5 identisch" + (f" - ABWEICHEND: {abw['Level']}" if abw["Level"] else ""))
melde(abw["boese"] >= 1, f"Gegenprobe: absichtlich zukunftsbehaftete Regel wird erkannt (an {abw['boese']} von {n_tage} Tagen abweichend)")

# ---------------------------------------------------------------- T10
print("T10 Sommerzeit der Eroeffnungen (NY-Uhrzeit der gefundenen Eroeffnungs-Minute, MNQ 2019-26)")
erwartet = {"Tokio 09:00 JST": {1140, 1200}, "Hongkong 09:30 HKT": {1230, 1290}, "Frankfurt 08:00 MEZ": {120, 180}, "London 08:00": {180, 240},
            "London-Schluss 16:00 London": {660, 720}, "CME-Start 18:00 NY": {1080}, "NY-Kassa 09:30": {570}}
for nm, clock, minute, nacht in N576["SITZ"]:
    if nm not in erwartet: continue
    op = N576["oeffnungen"](D, clock, minute); i = np.array([v[0] for v in op.values()]); u0 = np.array([v[1] for v in op.values()])
    ny = (pd.to_datetime(u0 * 60, unit="s", utc=True).tz_convert("America/New_York")); m = ny.hour * 60 + ny.minute
    tab = pd.Series(m).value_counts(); pro_jahr = len(op) / 7.5
    melde(set(tab.index) <= erwartet[nm] and 240 <= pro_jahr <= 262, f"{nm:28s} NY-Minuten {dict(tab)} | {pro_jahr:.0f} Tage/Jahr")

# ---------------------------------------------------------------- T11
print("T11 MSNR-R aus echtem Fuellkurs (Kosten 0, Ziel 2R)")
Dm, ev = N568["ereignisse"]("daten/mnq_1m_db.parquet"); E_ = np.array(ev["L4"], float); E_ = E_[np.argsort(E_[:, 0], kind="stable")]
ei = E_[:, 0].astype(np.int64); lv = E_[:, 1]; ro = E_[:, 2].astype(np.int64); a = E_[:, 3]; R = np.clip(0.3 * a, 4, 150)
out, fi, ex = I.sim(ei, ro, np.zeros(len(ei), np.int64), lv, lv - ro * R, np.full(len(ei), 2.0), ei + 1, Dm["O"], Dm["H"], Dm["L"], Dm["C"], Dm["MI"], Dm["TAG"], 0.0, 955, 4.0, 150.0)
ok = (fi >= 0) & ~np.isnan(out[:, 1]); Om = Dm["O"][fi[ok]]; gap = ((ro[ok] == 1) & (Om <= lv[ok] - I.TICK)) | ((ro[ok] == -1) & (Om >= lv[ok] + I.TICK))
e = np.where(gap, Om, lv[ok]); Ra = (e - (lv[ok] - ro[ok] * R[ok])) * ro[ok]; Ra = np.where(Ra > 0, Ra, R[ok]); Rm = out[ok, 1] / Ra; Rp = out[ok, 1] / R[ok]
melde(Rm.max() <= 2 + 1e-9 and np.isclose(Rm[Rm > 1.999], 2.0).all(), f"neu: max {Rm.max():.4f} R, Zieltreffer genau 2R ({(Rm > 1.999).sum()}); Fuellung durch Luecke: {gap.sum()} von {ok.sum()}")
print(f"         (alte Rechnung mit geplantem R: max {Rp.max():.3f} R, mittlere Abweichung bei Lueckentrades {np.abs(Rm - Rp)[gap].mean() if gap.any() else 0:.3f} R)")

# ---------------------------------------------------------------- T12
print("T12 bestehendes Testprogramm test_ict_lib.py")
r = subprocess.run([sys.executable, "nacht/test_ict_lib.py"], capture_output=True, text=True); letzte = [z for z in r.stdout.splitlines() if z.startswith("ERGEBNIS")]
melde(bool(letzte) and letzte[-1].strip() == "ERGEBNIS: 0 Fehler", f"test_ict_lib.py: {letzte[-1] if letzte else r.stderr[-300:]}")
os.remove(pt); print(f"\nERGEBNIS: {fehler} Fehler")
