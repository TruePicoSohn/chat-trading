# Runde 50: monatliche Auszahlung - Konten-Pipeline: jeden Monat (21 Handelstage) ein neues Konto starten, 13 Zeit-Bots, dynamisches Risiko.
# Auszahlungsereignisse aller Konten nach Kalendermonat summiert. Funded bis zu 12 Monate (oder bis geplatzt).
import sys, io, contextlib, itertools, numpy as np, pandas as pd; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r49.py").read(); src = src[:src.index("fix = lambda")]
with contextlib.redirect_stdout(io.StringIO()): exec(src)
def konto_ev(s0, pol, firma, eval_max=250, fund_tage=250):
    kons = 0.5 if firma == "Lucid" else 0.3; bal = hoch = best = 0.0; i = s0; ok = False
    while i < min(s0 + eval_max, len(DAYS)):
        room = bal - min(hoch - 2000, 0.0); tagp = pnl(DAYS[i][1], pol["eval"](bal, room)).sum()
        bal += tagp; best = max(best, tagp); hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0.0): return "geplatzt", []
        if bal >= 3000 and best <= kons * bal: ok = True; break
        i += 1
    if not ok: return "Zeit", []
    ev = []; bal = hoch = 0.0; gtage = 0
    for k in range(i + 1, min(i + 1 + fund_tage, len(DAYS))):
        room = bal - min(hoch - 2000, 0.0); tagp = pnl(DAYS[k][1], pol["fund"](bal, room)).sum(); bal += tagp; hoch = max(hoch, bal)
        if bal <= min(hoch - 2000, 0.0): break
        if firma == "Lucid":
            gtage += tagp >= 150
            if gtage >= 5 and bal >= 1000:
                b = min(0.5 * bal, 2000); ev.append((k, 0.9 * b)); bal -= b; hoch = bal; gtage = 0
        elif bal - 2100 >= 500:
            b = bal - 2100; ev.append((k, 0.9 * b)); bal -= b; hoch -= b
    return "bestanden", ev
dyn = lambda anteil, lo, hi: (lambda bal, room: float(np.clip(anteil * room, lo, hi)))
POL = {"dynamisch 15 % / 8 %": dict(eval=dyn(0.15, 100, 400), fund=dyn(0.08, 100, 300)),
       "dynamisch 20 % / 12 %": dict(eval=dyn(0.20, 100, 500), fund=dyn(0.12, 100, 500))}
GEB = {"Lucid": 140.0, "MFFU": 150.0}      # Eval-Gebuehr je Konto (Annahme, bitte pruefen)
M = 21; rows = []
for (pn, pol), firma, je_monat in itertools.product(POL.items(), ("Lucid", "MFFU"), (1, 2)):
    starts = range(0, len(DAYS) - 250, M)
    res = {s: konto_ev(s, pol, firma) for s in starts}
    ev_m = pd.Series(0.0, index=range(len(DAYS) // M + 1)); gestartet = pd.Series(0, index=ev_m.index)
    for s, (st, ev) in res.items():
        gestartet[s // M] += je_monat
        for k, b in ev: ev_m[k // M] += b * je_monat
    netto = ev_m - gestartet * GEB[firma]
    stabil = ev_m.iloc[6:len(DAYS) // M - 12]          # nach Anlaufzeit, ohne Randmonate
    ns = netto.iloc[6:len(DAYS) // M - 12]
    n_ok = sum(1 for st, _ in res.values() if st == "bestanden")
    rows.append(dict(regel=pn, firma=firma, neue_konten_je_monat=je_monat, bestanden=n_ok / len(res),
                     monate_mit_auszahlung=(stabil > 0).mean(), auszahlung_je_monat=stabil.mean(), netto_je_monat=ns.mean(),
                     schlechtester_monat_netto=ns.min(), median_monat=stabil.median()))
    print(pn, firma, je_monat, flush=True)
e = pd.DataFrame(rows); e.to_pickle("nacht/r50.pkl"); pd.set_option("display.width", 250)
print(e.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
# Wie oft zahlt EIN Funded-Konto aus?
for firma in ("Lucid", "MFFU"):
    ab = []
    for s in range(0, len(DAYS) - 500, 5):
        st, ev = konto_ev(s, POL["dynamisch 15 % / 8 %"], firma)
        if st == "bestanden" and ev: ab += list(np.diff([k for k, _ in ev]))
    print(firma, "Abstand zwischen Auszahlungen eines Funded-Kontos (Handelstage): Median", np.median(ab) if ab else None, "| 75 %:", np.percentile(ab, 75) if ab else None)
