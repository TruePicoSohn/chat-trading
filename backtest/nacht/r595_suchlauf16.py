# r595: Suchlauf Runde 3 auf 16 Jahren Minutendaten mit Trennung (Nutzer: "such weiter"). Tick-Jahre sind verbraucht -> neue Preis-/Volumen-Familien, die in r573/r574/
# r576/r578/r585 noch NICHT vorkamen. SIEBEN NUR auf NQ 2010-18 (9 Jahre, kursproportional auf 20.000 normiert); MNQ 2019-26 bleibt bis zur Vorab-Festlegung gesperrt.
# VORAB-HUERDE Sieb: N >= 150, PF (streng) >= 1,15, t >= 2,0, PF in 2010-14 UND 2015-18 >= 1,0.
# Test (Modus "test", erst nach Commit von r595_vorab.json): MNQ 2019-22 und MNQ 2023-26 je PF >= 1,10 bei N >= 50 -> BESTAETIGT.
# Ausfuehrung wie r585 (Einstieg Eroeffnung einer Minute, Pfad O->naeheres Extrem->anderes->C, strenge Kosten 1,74 Pkt), Stops in ATR14 (Vortag), max. 1 Trade/Tag je Regel.
import sys, json, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g5 = {"__name__": "modul"}; exec(open("nacht/r585_pine_vb85_3in1.py").read().split('ZR = ((')[0], g5)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9)

def tage(D):
    """Je CME-Sitzung: Index-Karte MI->Index, RTH-Kennzahlen; Vortages-/Wochen-/RVOL-Werte nur aus der Vergangenheit."""
    TS, MI, O, H, L, C, V = D["TS"], D["MI"], D["O"], D["H"], D["L"], D["C"], D["V"]; DB = g5["tagesbalken"](D)
    u, st = np.unique(TS, return_index=True); en = np.r_[st[1:], len(TS)]; out = []
    for ts, a, b in zip(u, st, en):
        mi = MI[a:b]; idx = {int(m): a + k for k, m in enumerate(mi)}
        r = np.flatnonzero((mi >= 570) & (mi < 960)) + a
        if len(r) == 0 or MI[r[0]] != 570 or ts not in DB.index: continue                 # KEINE Mindestlaenge des Tages (waere Zukunftswissen)
        on = np.flatnonzero((mi < 570) | (mi >= 1080)) + a
        dat = pd.Timestamp("2000-01-01") + pd.Timedelta(days=int(ts))
        v30 = V[r[0]:r[0] + 30].sum()
        out.append(dict(ts=int(ts), dat=dat, a=a, b=b, idx=idx, r0=int(r[0]), r1=int(r[-1]), o=O[r[0]], h=H[r].max(), l=L[r].min(), c=C[r[-1]],
                        on_h=H[on].max() if len(on) else np.nan, on_l=L[on].min() if len(on) else np.nan, atr=DB.at[ts, "atr14_v"], v30=v30,
                        woche=dat.isocalendar()[0] * 100 + dat.isocalendar()[1], jahr=dat.year))
    T = pd.DataFrame(out)
    T["vc"] = T.c.shift(1); T["vh"] = T.h.shift(1); T["vl"] = T.l.shift(1); T["vo"] = T.o.shift(1); T["sma20"] = T.c.rolling(20).mean().shift(1)
    T["rvol"] = T.v30 / T.v30.rolling(20).mean().shift(1)
    T["up3"] = (T.c > T.c.shift(1)) & (T.c.shift(1) > T.c.shift(2)) & (T.c.shift(2) > T.c.shift(3)); T["up3"] = T.up3.shift(1).fillna(False)
    T["dn3"] = (T.c < T.c.shift(1)) & (T.c.shift(1) < T.c.shift(2)) & (T.c.shift(2) < T.c.shift(3)); T["dn3"] = T.dn3.shift(1).fillna(False)
    wk = T.groupby("woche").agg(wh=("h", "max"), wl=("l", "min")); wk_v = wk.shift(1); T = T.join(wk_v, on="woche")
    T["opex"] = (T.dat.dt.weekday == 4) & (T.dat.dt.day >= 15) & (T.dat.dt.day <= 21); T["fr"] = T.dat.dt.weekday == 4
    T["eng_b"] = (T.c.shift(1) > T.o.shift(1)) & (T.o.shift(1) <= T.c.shift(2)) & (T.c.shift(1) >= T.o.shift(2)) & (T.c.shift(2) < T.o.shift(2))
    T["eng_s"] = (T.c.shift(1) < T.o.shift(1)) & (T.o.shift(1) >= T.c.shift(2)) & (T.c.shift(1) <= T.o.shift(2)) & (T.c.shift(2) > T.o.shift(2))
    T["doji"] = (T.c.shift(1) - T.o.shift(1)).abs() <= 0.1 * (T.h.shift(1) - T.l.shift(1)); T["vpos"] = (T.vc - T.vl) / (T.vh - T.vl)
    return T

def erster_bruch(D, j_von, j_bis, Lv, d):
    H, L = D["H"], D["L"]; seg = np.arange(j_von, j_bis)
    hit = seg[H[seg] >= Lv + 0.25] if d == 1 else seg[L[seg] <= Lv - 0.25]
    return int(hit[0]) if len(hit) else None

def vwap_bis(D, r0, j):
    H, L, C, V = D["H"][r0:j + 1], D["L"][r0:j + 1], D["C"][r0:j + 1], D["V"][r0:j + 1]; tp = (H + L + C) / 3
    return np.cumsum(tp * V) / np.maximum(np.cumsum(V), 1)

def regeln(D, z):
    """Liefert {regel: (je, d, sl_atr, ende, tp_abs)} fuer EINEN Tag z (Zeile aus tage). Nur Vergangenheit bis zur Entscheidungsminute."""
    O, H, L, C, V, MI = D["O"], D["H"], D["L"], D["C"], D["V"], D["MI"]; g = z.idx.get; r0 = z.r0; A = z.atr; S = {}
    j945, j1000, j1030, j1100, j1130, j1200, j1300, j1500, j1555 = g(585), g(600), g(630), g(660), g(690), g(720), g(780), g(900), g(955)
    if None in (j945, j1000, j1030, j1100, j1200, j1300, j1500, j1555): return S
    orh, orl = H[r0:j945].max(), L[r0:j945].min()
    # F1 zweiter OR-Ausbruch
    b1 = [(erster_bruch(D, j945, j1200, orh, 1), 1), (erster_bruch(D, j945, j1200, orl, -1), -1)]; b1 = sorted([x for x in b1 if x[0] is not None])
    if b1:
        j1, d1 = b1[0]; Lv = orh if d1 == 1 else orl; zur = None
        for k in range(j1 + 1, min(j1 + 16, j1200)):
            if (d1 == 1 and C[k] < Lv) or (d1 == -1 and C[k] > Lv): zur = k; break
        if zur is not None:
            j2 = erster_bruch(D, zur + 1, j1200, Lv, d1)
            if j2 is not None: S["F1 zweiter OR-Ausbruch gleiche Richtung"] = (j2 + 1, d1, 0.2, j1555, None)
            Lg = orl if d1 == 1 else orh; j3 = erster_bruch(D, zur + 1, j1200, Lg, -d1)
            if j3 is not None: S["F1b nach Fehlausbruch Gegenseite folgen"] = (j3 + 1, -d1, 0.2, j1555, None)
    # F2 Gap im Trend / gegen Trend
    if np.isfinite(z.sma20) and np.isfinite(z.vc):
        gap = (O[r0] - z.vc) / A; tr = np.sign(z.vc - z.sma20)
        if abs(gap) >= 0.15:
            if np.sign(gap) == tr: S["F2 Gap mit 20-Tage-Trend folgen"] = (r0 + 1, int(np.sign(gap)), 0.25, j1555, None)
            else: S["F2b Gap gegen 20-Tage-Trend faden"] = (r0 + 1, -int(np.sign(gap)), 0.25, j1555, None)
    # F3 Range erschoepft um 13:00
    rg = H[r0:j1300].max() - L[r0:j1300].min(); dr = np.sign(C[j1300 - 1] - O[r0])
    if rg >= 1.0 * A and dr != 0:
        S["F3 Range >= 1 ATR um 13:00 faden"] = (j1300, -int(dr), 0.15, j1555, None); S["F3b Range >= 1 ATR um 13:00 folgen"] = (j1300, int(dr), 0.15, j1555, None)
    # F4 Overnight-Kompression -> OR-Ausbruch folgen / weite Nacht -> faden
    if np.isfinite(z.on_h) and b1:
        onr = (z.on_h - z.on_l) / A; j1, d1 = b1[0]
        if onr <= 0.35: S["F4 enge Nacht: OR15-Bruch folgen"] = (j1 + 1, d1, 0.2, j1555, None)
        if onr >= 0.7: S["F4b weite Nacht: OR15-Bruch faden"] = (j1 + 1, -d1, 0.2, j1555, None)
    # F5 Vorwochen-Hoch/-Tief
    if np.isfinite(z.wh):
        bw = [(erster_bruch(D, j945, j1500, z.wh, 1), 1), (erster_bruch(D, j945, j1500, z.wl, -1), -1)]; bw = sorted([x for x in bw if x[0] is not None])
        if bw and not (C[j945 - 1] > z.wh or C[j945 - 1] < z.wl):
            j1, d1 = bw[0]; S["F5 Vorwochen-Level Bruch folgen"] = (j1 + 1, d1, 0.2, j1555, None)
            S["F5b Vorwochen-Level Bruch faden"] = (j1 + 1, -d1, 0.15, min(j1 + 61, j1555), None)
    # F6 Relativ-Volumen der ersten 30 Min
    if np.isfinite(z.rvol):
        mv = np.sign(C[j1000 - 1] - O[r0])
        if z.rvol >= 1.5 and mv != 0: S["F6 hohes RVOL: Richtung 09:30-10:00 folgen"] = (j1000, int(mv), 0.25, j1555, None)
        if z.rvol <= 0.7 and mv != 0: S["F6b niedriges RVOL: Richtung 09:30-10:00 faden"] = (j1000, -int(mv), 0.15, j1200, None)
    # F7 Optionsverfall-Freitag: um 11:00 Abstand zum VWAP >= 0,15 ATR -> Richtung VWAP (Ziel VWAP)
    if z.fr:
        vw = vwap_bis(D, r0, j1100 - 1)[-1]; dv = C[j1100 - 1] - vw
        if abs(dv) >= 0.15 * A:
            S["F7 OpEx-Freitag VWAP-Rueckkehr" if z.opex else "F7b normaler Freitag VWAP-Rueckkehr (Kontrolle)"] = (j1100, -int(np.sign(dv)), 0.15, j1555, vw)
    # F8 Halbstunden-Drift (aus Tick-Marktbild)
    S["F8 short 10:30-11:00"] = (j1030, -1, 0.15, j1100, None); S["F8b long 13:30-14:00"] = (g(810), 1, 0.15, g(840), None) if g(810) and g(840) else None
    S["F8c short 15:00-15:30"] = (j1500, -1, 0.15, g(930), None) if g(930) else None
    # F9 drei Tage gleiche Richtung + Gap in diese Richtung -> faden
    if np.isfinite(z.vc):
        gap = (O[r0] - z.vc) / A
        if z.up3 and gap >= 0.1: S["F9 3 Tage hoch + Gap hoch faden"] = (r0 + 1, -1, 0.25, j1555, None)
        if z.dn3 and gap <= -0.1: S["F9 3 Tage hoch + Gap hoch faden"] = (r0 + 1, 1, 0.25, j1555, None)
    # F10 Vortagesschluss am Extrem
    if np.isfinite(z.vpos):
        if z.vpos >= 0.9: S["F10 Vortag schliesst am Hoch -> morgens folgen"] = (r0 + 1, 1, 0.2, j1100, None); S["F10b ... faden"] = (r0 + 1, -1, 0.2, j1100, None)
        if z.vpos <= 0.1: S["F10 Vortag schliesst am Hoch -> morgens folgen"] = (r0 + 1, -1, 0.2, j1100, None); S["F10b ... faden"] = (r0 + 1, 1, 0.2, j1100, None)
    # F12 Engulfing-Tageskerze
    if z.eng_b: S["F12 Engulfing Vortag folgen"] = (r0 + 1, 1, 0.25, j1555, None)
    if z.eng_s: S["F12 Engulfing Vortag folgen"] = (r0 + 1, -1, 0.25, j1555, None)
    # F13 erste Stunde >= 0,3 ATR -> zweite Stunde
    m1 = C[j1030 - 1] - O[r0]
    if abs(m1) >= 0.3 * A and g(690):
        S["F13 erste Stunde stark -> 10:30-11:30 faden"] = (j1030, -int(np.sign(m1)), 0.15, g(690), None); S["F13b ... folgen"] = (j1030, int(np.sign(m1)), 0.15, g(690), None)
    # F14 VWAP-Kreuz mit Volumen nach >= 60 Min einseitig
    vwa = vwap_bis(D, r0, j1500); seite = np.sign(C[r0:j1500 + 1] - vwa)
    for k in range(j1030 - r0, j1500 - r0):
        if seite[k] != 0 and seite[k] != seite[k - 1] and np.all(seite[k - 60:k] == seite[k - 1]):
            j = r0 + k; vm = V[j - 30:j].mean()
            if vm > 0 and V[j] >= 2 * vm:
                S["F14 VWAP-Kreuz mit Volumen folgen"] = (j + 1, int(seite[k]), 0.15, min(j + 61, j1555), None); S["F14b ... faden"] = (j + 1, -int(seite[k]), 0.15, min(j + 61, j1555), None)
            break
    # F15 Schlussstunde: Tagesbewegung >= 0,5 ATR und Kurs nahe Tagesextrem um 15:00
    mv = C[j1500 - 1] - O[r0]; hx, lx = H[r0:j1500].max(), L[r0:j1500].min()
    if abs(mv) >= 0.5 * A and ((mv > 0 and hx - C[j1500 - 1] <= 0.1 * A) or (mv < 0 and C[j1500 - 1] - lx <= 0.1 * A)) and g(959):
        S["F15 Schlussstunde Trend am Extrem folgen"] = (j1500, int(np.sign(mv)), 0.15, g(959), None); S["F15b ... faden"] = (j1500, -int(np.sign(mv)), 0.15, g(959), None)
    # F17 Overnight-Hoch/-Tief Test 09:30-10:30 ohne Bruch -> faden ; Bruch -> folgen
    if np.isfinite(z.on_h) and O[r0] < z.on_h and O[r0] > z.on_l:
        for Lv, d in ((z.on_h, 1), (z.on_l, -1)):
            seg = np.arange(r0, j1030); hit = seg[H[seg] >= Lv - 0.5] if d == 1 else seg[L[seg] <= Lv + 0.5]
            if len(hit) == 0: continue
            j = int(hit[0]); w = np.arange(j, min(j + 5, j1030)); br = (H[w].max() > Lv + 0.05 * A) if d == 1 else (L[w].min() < Lv - 0.05 * A)
            if br: S.setdefault("F17b ON-Level Bruch (>0,05 ATR in 5 Min) folgen", (int(w[-1]) + 1, d, 0.2, j1555, None))
            else: S.setdefault("F17 ON-Level Test ohne Bruch faden", (int(w[-1]) + 1, -d, 0.15, min(int(w[-1]) + 61, j1555), None))
    # F18 Doji-Vortag -> erster Bruch des Vortages-Hochs/-Tiefs folgen
    if z.doji and np.isfinite(z.vh) and z.vl < O[r0] < z.vh:
        bd = [(erster_bruch(D, r0, j1500, z.vh, 1), 1), (erster_bruch(D, r0, j1500, z.vl, -1), -1)]; bd = sorted([x for x in bd if x[0] is not None])
        if bd: S["F18 Doji-Vortag Bruch folgen"] = (bd[0][0] + 1, bd[0][1], 0.2, j1555, None)
    return {k: v for k, v in S.items() if v is not None and v[0] is not None and v[3] is not None and v[3] > v[0]}

def lauf(D, jahre, skal):
    T = tage(D); T = T[(T.jahr >= jahre[0]) & (T.jahr <= jahre[1])]; kurs = pd.Series(D["CROH"]).groupby(D["JAHR"]).median(); ausf = {}; erg = []
    for _, z in T.iterrows():
        f = kurs[z.jahr] / 20000.0 if skal else 1.0
        if z.jahr not in ausf: ausf[z.jahr] = g5["Ausfuehrung"](D, "min", f)
        for nm, (je, d, sl, ende, tp) in regeln(D, z).items():
            r = ausf[z.jahr].handel(int(je), int(d), sl_abst=sl * z.atr, tp_abs=tp, ende=int(ende))
            erg.append({"Regel": nm, "ts": z.ts, "jahr": z.jahr, "d": d, "pkt": r["pnl_streng"] / f})
    return pd.DataFrame(erg)

def kennzahlen(X, teil):
    z = []
    for nm, G in X.groupby("Regel"):
        x = G.pkt.to_numpy(); t = x.mean() / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
        row = {"Regel": nm, "N": len(x), "PF": round(pf(x), 3), "Pkt/Trade": round(x.mean(), 2), "t": round(t, 2), "PF long": round(pf(G.pkt[G.d > 0].to_numpy()), 2),
               "PF short": round(pf(G.pkt[G.d < 0].to_numpy()), 2)}
        for lbl, (y0, y1) in teil.items(): row[f"PF {lbl}"] = round(pf(G.pkt[(G.jahr >= y0) & (G.jahr <= y1)].to_numpy()), 2)
        z.append(row)
    return pd.DataFrame(z)

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "sieb"; t0 = time.time(); pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200)
    if modus == "sieb":
        D = g5["laden"]("daten/nq_1m_db.parquet"); X = lauf(D, (2010, 2018), True); R = kennzahlen(X, {"2010-14": (2010, 2014), "2015-18": (2015, 2018)})
        R["Kandidat"] = (R.N >= 150) & (R.PF >= 1.15) & (R.t >= 2.0) & (R["PF 2010-14"] >= 1.0) & (R["PF 2015-18"] >= 1.0)
        print(R.sort_values("PF", ascending=False).to_string(index=False)); R.to_csv("nacht/r595_sieb_nq2010_18.csv", index=False)
        print(f"\nKANDIDATEN (vorab: N>=150, PF>=1,15, t>=2, beide Haelften >=1): {R.Kandidat.sum()} von {len(R)}"); print(R[R.Kandidat].to_string(index=False))
    if modus == "test":
        VB = json.load(open("nacht/r595_vorab.json")); D = g5["laden"]("daten/mnq_1m_db.parquet"); X = lauf(D, (2019, 2026), False)
        X = X[X.Regel.isin(VB["kandidaten"])]; R = kennzahlen(X, {"2019-22": (2019, 2022), "2023-26": (2023, 2026)})
        n1 = X[X.jahr <= 2022].groupby("Regel").size(); n2 = X[X.jahr >= 2023].groupby("Regel").size(); R["N 19-22"] = R.Regel.map(n1); R["N 23-26"] = R.Regel.map(n2)
        R["Urteil"] = np.where((R["PF 2019-22"] >= 1.10) & (R["PF 2023-26"] >= 1.10) & (R["N 19-22"] >= 50) & (R["N 23-26"] >= 50), "BESTAETIGT", "nicht bestaetigt")
        print(R.to_string(index=False)); R.to_csv("nacht/r595_test_mnq2019_26.csv", index=False)
    print(f"Laufzeit {time.time() - t0:.0f}s")
