# r621: LucidFlex 50K CHRONOLOGISCH (Nutzer: "von Anfang an bis zur Auszahlung, dann zuruecksetzen und ab dem Tag noch mal; Funded bleibt Funded").
# Echte Reihenfolge der Trades (keine Zufallsmischung). Eval -> bei Bestehen Funded; das Funded-Konto handelt WEITER (kein Wechsel nach 5 Auszahlungen);
# nach jeder Auszahlung beginnt der Zyklus neu (5 Tage >= 150 $, Zyklus-Netto > 0), MLL fest 50.100. Nur bei Bruch neue Eval (150 $).
# Regeln sonst wie r620 (Lucid-Hilfezentrum). Daten: (1) MT5-Trades des Nutzers (NAS100ft M3 Kerzenschluss, 2024-01..2026-11), (2) Gegenprobe Backtest Standard-Bot
# (1 Min Stop-Order, MNQ, Kosten 1,74 Pkt) 2021-01..2026-11 und Kerzenschluss M3 2021-26. Dazu Monte-Carlo (Block-Bootstrap) mit "Funded bleibt Funded".
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
m = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r620_montecarlo_lucidflex.py").read().rsplit('if __name__ == "__main__":', 1)[0], m)

def lauf(tage, daten, N, preis=150.0, pess=False, komm=1.0, protokoll=False):
    f = 2.0 * N; ph = "eval"; bal = peak = 0.0; mll = -2000.0; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0; konto = 1; ev = []
    st = dict(evals=1, platzt_eval=0, platzt_funded=0, bestanden=0, auszahlungen=0, ausz_usd=0.0)
    def log(i, was, betrag=0.0):
        if protokoll: ev.append(dict(Datum=daten[i].strftime("%Y-%m-%d"), Konto=konto, Ereignis=was, Betrag=round(betrag), Kontostand=round(50000 + bal)))
    if protokoll: ev.append(dict(Datum=daten[0].strftime("%Y-%m-%d"), Konto=1, Ereignis="Eval gekauft", Betrag=-preis, Kontostand=50000))
    for i, tg in enumerate(tage):
        tp = 0.0; bruch = False
        for p, rk in tg:
            if pess and bal - rk * f < mll: bruch = True; break
            u = p * f - komm * N; bal += u; tp += u
            if bal < mll: bruch = True; break
        if bruch:
            st["platzt_" + ph] += 1; log(i, f"GEPLATZT ({ph})"); konto += 1; st["evals"] += 1
            ph = "eval"; bal = peak = 0.0; mll = -2000.0; lock = False; maxtag = 0.0; log(i, "neue Eval gekauft", -preis); continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - 2000.0)
            if peak >= 2100.0: mll = 100.0; lock = True
        if ph == "eval":
            if tg: maxtag = max(maxtag, tp)
            if bal >= 3000.0 and maxtag <= 0.4 * bal:
                st["bestanden"] += 1; log(i, "Eval BESTANDEN -> Funded"); ph = "funded"; bal = peak = 0.0; mll = -2000.0; lock = False; zt = 0; zstart = 0.0
        else:
            if tp >= 150.0: zt += 1
            if zt >= 5 and bal - zstart > 0 and 0.5 * bal >= 500.0:
                b = min(0.5 * bal, 2000.0); bal -= b; st["auszahlungen"] += 1; st["ausz_usd"] += 0.9 * b; log(i, "AUSZAHLUNG (90 %)", 0.9 * b)
                mll = 100.0; lock = True; zt = 0; zstart = bal
    st["gebuehren"] = st["evals"] * preis; st["netto"] = st["ausz_usd"] - st["gebuehren"]; st["noch_offen"] = round(bal) if ph == "funded" else 0
    return st, pd.DataFrame(ev)

def zeige(tage, daten, titel, groessen=(2, 3, 4, 10), details=3):
    print(f"\n######## {titel}: {daten[0].date()} .. {daten[-1].date()} ({len(daten) / 21:.0f} Monate)")
    for N in groessen:
        for pess in (False, True):
            s, ev = lauf(tage, daten, N, pess=pess, protokoll=(N == details and not pess))
            print(f"  {N:>2} MNQ{' (=1 NQ)' if N == 10 else ''}, {'voller Stop ' if pess else 'Trade-Ende '}: Evals {s['evals']:>3}, geplatzt Eval {s['platzt_eval']:>2} / Funded {s['platzt_funded']:>2}, "
                  f"bestanden {s['bestanden']:>2}, AUSZAHLUNGEN {s['auszahlungen']:>2} = {s['ausz_usd']:>8,.0f} $, Gebuehren {s['gebuehren']:>6,.0f} $, NETTO {s['netto']:>+9,.0f} $"
                  f" ({s['netto'] / (len(daten) / 21):+,.0f} $/Monat), offenes Guthaben Funded {s['noch_offen']:,} $")
            if N == details and not pess:
                ev.to_csv(f"nacht/r621_protokoll_{titel.split()[0]}.csv", index=False)
                a = ev[ev.Ereignis.str.startswith("AUSZ")]; a["Monat"] = a.Datum.str[:7]
                print("     Auszahlungen je Monat:", a.groupby("Monat").Betrag.sum().to_dict())
                print(ev.to_string(index=False))

if __name__ == "__main__":
    pd.set_option("display.width", 220); pd.set_option("display.max_rows", 400)
    zeige(m["TAGE"], m["alle"], "MT5-Trades NAS100ft M3 Kerzenschluss")
    g = {"__name__": "modul"}
    with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r620b_montecarlo_regime.py").read().split("z = []")[0], g)
    for nm, T in (("Backtest Standard 1 Min Stop-Order", g["g"]["kandidaten"](g["P"], 2021, 2026)), ("Backtest Kerzenschluss M3", g["g"]["kandidaten_tf"](g["P"], 3, 2021, 2026))):
        tage = g["tage_liste"](g["angenommen"](T), 2021, 2026); daten = pd.bdate_range("2021-01-01", "2026-11-23")
        zeige([[(p, r) for p, r in tg] for tg in tage], daten, nm, groessen=(2, 3, 4), details=None)
    # Monte-Carlo 12 Monate mit "Funded bleibt Funded" (MT5-Trades)
    print("\n######## Monte-Carlo 12 Monate, Funded bleibt Funded (MT5-Trades, Block-Bootstrap 20 Tage, 5.000 Laeufe)")
    rng = np.random.default_rng(7); TG = m["TAGE"]; nT = len(TG); daten = pd.bdate_range("2030-01-01", periods=252)
    for N in (2, 3, 4):
        R = []
        for _ in range(5000):
            seq = []
            while len(seq) < 252: s0 = rng.integers(0, nT - 20); seq.extend(TG[s0:s0 + 20])
            R.append(lauf(seq[:252], daten, N)[0])
        R = pd.DataFrame(R); n = R.netto
        print(f"  {N} MNQ: Netto Median {n.median():,.0f} $ (5 % {n.quantile(.05):,.0f} / 95 % {n.quantile(.95):,.0f}), P(>0) {100 * (n > 0).mean():.0f} %, "
              f"Auszahlungen {R.auszahlungen.mean():.1f} ({R.ausz_usd.mean():,.0f} $), Evals {R.evals.mean():.1f}, geplatzt {(R.platzt_eval + R.platzt_funded).mean():.1f}")
