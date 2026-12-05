#!/usr/bin/env python3
# r797 (beschreibend, Nutzerfrage 30.11.2026): "Erste Auszahlung schon bei 2.000 statt 10.000 und davon 3 weitere Konten kaufen?"
# FTMO 100K 2-Step mit Kern-Bot V2 + 9 Rueckkauf-Regeln je 10 %. Alle Konten handeln DENSELBEN Bot -> gleiche Tages-GuV je Konto
# (volle Korrelation), nur der Startzeitpunkt unterscheidet sich.
# Annahmen: Gebuehr 540 je Challenge (wird mit der ersten Auszahlung des Kontos erstattet), Gewinnanteil 80 %,
# Auszahlung fruehestens 14 Tage nach dem ersten Handelstag auf dem funded Konto bzw. nach der letzten Auszahlung,
# nach Auszahlung Kontostand wieder 100.000 (Verlustgrenze bleibt 90.000, Tagesgrenze 5.000). Phase 2 einen Tag nach Phase 1,
# funded Konto 3 Handelstage nach Phase 2. Neue Challenges nur aus ausgezahltem Geld; ist kein Konto mehr aktiv, wird
# eines aus eigener Tasche gekauft. Hoechstens 4 Konten gleichzeitig (FTMO: max. 400.000 zusammen).
# Daten: r794-Tagesreihe 2021-01..2026-11 (Tagesbewertung inkl. offener Positionen, CFD-Kosten) und MT5-Tester 2026.
# Aufruf: python3 r797_ftmo_flotte.py <kern_plus_alle.xlsx>
import sys, pandas as pd, numpy as np
from r796_ftmo_dauer import deals, tage

LOG = []
def q(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.append(s)

GEB, SPLIT = 540.0, 0.80

# ACHTUNG: Grenzen fest fuer FTMO 100K (x = Tages-$ eines 100K-Kontos). 200K = 100K-Reihe rechnen und Ergebnis x 2.
def flotte(x, dt, i0, i_end, ab_auszahlung, max_konten, pause=1, frei=3, abstand=14, log=None, puffer=0.0, carry=None):   # puffer: bleibt nach Auszahlung stehen
    # carry (r828): offener Gewinn/Verlust ueber-Nacht-Positionen zum Vortagesschluss (FTMO: Grenze = Kontostand 00:00 - 5 %, Equity inkl. offener Positionen)
    L = (lambda *e: log.append(e)) if log is not None else (lambda *e: None)
    n = len(x)
    K = [dict(ph=1, cum=0.0, ht=0, ab=i0, letzte=None, erste=False, tot=False, nr=1)]; L(dt[i0], 1, "gekauft", -GEB)
    geb = GEB; aus = 0.0; topf = 0.0; eigen = GEB; verl = 0; funded = 0; defizit = GEB; max_f = 0
    for j in range(i0, i_end):
        v = x[j]
        for k in K:
            if k["tot"] or j < k["ab"]:
                continue
            k["cum"] += v; k["ht"] += v != 0
            if v + (carry[j] if carry is not None else 0.0) <= -5000 or k["cum"] <= -10000:
                k["tot"] = True; verl += 1; L(dt[j], k["nr"], "verloren", 0.0); continue
            if k["ph"] == 1 and k["cum"] >= 10000 and k["ht"] >= 4:
                k.update(ph=2, cum=0.0, ht=0, ab=j + 1 + pause); L(dt[j], k["nr"], "Phase 1 bestanden", 0.0)
            elif k["ph"] == 2 and k["cum"] >= 5000 and k["ht"] >= 4:
                s = min(j + 1 + frei, n - 1); k.update(ph=3, cum=0.0, ht=0, ab=s, letzte=dt[s]); funded += 1
                L(dt[j], k["nr"], "Phase 2 bestanden", 0.0); L(dt[s], k["nr"], "funded (erster Handelstag)", 0.0)
            elif k["ph"] == 3 and k["cum"] >= ab_auszahlung + puffer and (dt[j] - k["letzte"]).days >= abstand:
                b = SPLIT * (k["cum"] - puffer) + (0.0 if k["erste"] else GEB)
                L(dt[j], k["nr"], "Auszahlung" + ("" if k["erste"] else " (inkl. Gebuehr zurueck)"), b)
                aus += b; topf += b; k.update(cum=puffer, letzte=dt[j], erste=True)
        aktiv = [k for k in K if not k["tot"]]
        max_f = max(max_f, sum(k["ph"] == 3 for k in aktiv))
        while len(aktiv) < max_konten and (topf >= GEB or not aktiv):
            if topf >= GEB: topf -= GEB
            else: eigen += GEB
            geb += GEB; k = dict(ph=1, cum=0.0, ht=0, ab=j + 1, letzte=None, erste=False, tot=False, nr=len(K) + 1); K.append(k); aktiv.append(k)
            L(dt[min(j + 1, n - 1)], k["nr"], "gekauft", -GEB)
        defizit = max(defizit, geb - aus)
    offen = sum(SPLIT * max(k["cum"], 0) for k in K if not k["tot"] and k["ph"] == 3)
    return dict(netto=aus - geb, aus=aus, geb=geb, eigen=defizit, verl=verl, funded=funded, max_f=max_f,
                konten=len(K), offen=offen)

def _selbsttest():                                                         # kleine erfundene Reihe: Phase 1/2, Auszahlung mit Puffer, Verlust
    dt = pd.bdate_range("2024-01-01", periods=60); x = np.zeros(60)
    x[0:4] = 2500; x[6:10] = 1250; x[30] = 9000; x[50] = -4999; x[51] = -4999; x[52] = -4999; x[53] = -10
    ev = []; r = flotte(x, dt, 0, 60, 2000, 1, log=ev, puffer=5000)
    was = [w for _, _, w, _ in ev]
    assert "Phase 1 bestanden" in was and "Phase 2 bestanden" in was and any(w.startswith("Auszahlung") for w in was), was
    b = [v for _, _, w, v in ev if w.startswith("Auszahlung")][0]; assert abs(b - (SPLIT * (9000 - 5000) + GEB)) < 1e-6, b   # Puffer bleibt stehen
    assert r["verl"] == 1, r                                                 # 5.000 Puffer - 3 x 4.999 - 10 = -10.007 -> verloren
_selbsttest()

PLAENE = [("A  1 Konto, Auszahlung erst ab 10.000", 10000, 1),
          ("B  1 Konto, Auszahlung ab 2.000", 2000, 1),
          ("C  ab 2.000 auszahlen + bis 3 weitere Konten (max. 4)", 2000, 4),
          ("D  ab 10.000 auszahlen + bis 3 weitere Konten (max. 4)", 10000, 4)]

def vergleich(tag, starts, monate, titel):
    x = tag.values; dt = tag.index
    q(f"\n== {titel}: {monate} Monate ab {len(starts)} Starttagen (jeweils Monatsanfang)")
    q(f"   {'Plan':55s} | netto Median (schlechtester/bester) | eigenes Geld max | Konten verloren | funded Konten max gleichz. | nicht ausgezahlt Median")
    for nm, ab, mk in PLAENE:
        E = []
        for s in starts:
            i0 = int(dt.searchsorted(s)); i_end = int(dt.searchsorted(s + pd.DateOffset(months=monate)))
            E.append(flotte(x, dt, i0, i_end, ab, mk))
        E = pd.DataFrame(E)
        q(f"   {nm:55s} | {E.netto.median():+9,.0f} ({E.netto.min():+8,.0f} / {E.netto.max():+8,.0f}) | {E.eigen.max():7,.0f}"
          f" | {E.verl.mean():.1f} (max {E.verl.max()}) | {E.max_f.median():.0f} | {E.offen.median():6,.0f}")
    return

if __name__ == "__main__":
    q("r797 - FTMO-Konten-Flotte: frueh auszahlen und Konten nachkaufen? (Kern-Bot V2 + 9 Regeln je 10 %, Gebuehr 540, 80 %)")
    _LOG = LOG; exec(open("r789_nasdaq_kombi.py").read().split('p("r789 -')[0]); LOG = _LOG
    REG = ["D01", "D06", "D12", "D14", "D18", "D28", "D32", "D35", "D118"]
    idx = pd.DatetimeIndex(sorted(set(V2.index) | set(dat[dat >= "2021-01-04"])))
    v2 = V2.reindex(idx).fillna(0); v2 = v2[(v2.index >= "2021-01-04") & (v2.index <= "2026-11-23")]
    r9 = pd.concat([ibs_tage(s, 0.10)[0] for s in REG], axis=1).fillna(0).sum(axis=1).reindex(v2.index).fillna(0)
    reihe = v2 + r9
    st12 = pd.date_range("2021-01-01", "2025-11-01", freq="MS"); st24 = pd.date_range("2021-01-01", "2024-11-01", freq="MS")
    vergleich(reihe, st12, 12, "r794-Reihe 2021-2026")
    vergleich(reihe, st24, 24, "r794-Reihe 2021-2026")
    A = deals(sys.argv[1]); A["vorher"] = A.saldo - A.gewinn - A.komm - A.swap; A["kern"] = A.vol > 1.0
    A["geld"] = np.where(A.kern, (A.gewinn + A.komm + A.swap) * 100000.0 / A.vorher, A.gewinn + A.komm + A.swap)
    t26 = tage(A, "geld", pd.bdate_range("2026-01-02", "2026-11-27"))
    q("\n== MT5-Tester 2026, ein Lauf 02.01.-27.11.2026 (Tester ohne Swap/Kommission)")
    x = t26.values; dt = t26.index
    for nm, ab, mk in PLAENE:
        r = flotte(x, dt, 0, len(x), ab, mk)
        q(f"   {nm:55s} | netto {r['netto']:+9,.0f} | ausgezahlt {r['aus']:8,.0f} | Gebuehren {r['geb']:6,.0f} | Konten gekauft {r['konten']} | verloren {r['verl']}"
          f" | funded max {r['max_f']} | noch nicht ausgezahlt {r['offen']:6,.0f}")
    open("r797_log.txt", "w").write("\n".join(LOG) + "\n")
