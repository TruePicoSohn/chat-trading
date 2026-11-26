# r623: LucidFlex 50K - wie lange bis die Challenge (Eval) bestanden ist, und wie hoch ist die Bestehensquote? Eval-Regeln wie r620/r621 (Ziel +3.000, EOD-MLL 2.000
# mit Lock bei +2.100 -> +100, Konsistenz 40 %). Start an JEDEM Handelstag (echte Reihenfolge), bis bestanden oder geplatzt; Starts ohne Ergebnis bis Datenende zaehlen
# nicht. Daten: MT5-Trades des Nutzers (NAS100ft M3 Kerzenschluss 2024-26) und Backtest Standard-Bot (1 Min Stop-Order) 2021-23 / 2024-26. 1 $ Kommission je MNQ (MT5)
# bzw. Kosten im Backtest schon drin.
import io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
m = {"__name__": "modul"}; g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r620_montecarlo_lucidflex.py").read().rsplit('if __name__ == "__main__":', 1)[0], m)
    exec(open("nacht/r620b_montecarlo_regime.py").read().split("z = []")[0], g)

def eval_ab(tage, s, N, komm, pess=False):
    f = 2.0 * N; bal = peak = 0.0; mll = -2000.0; lock = False; maxtag = 0.0; ht = 0
    for i in range(s, len(tage)):
        tg = tage[i]; tp = 0.0
        for p, rk in tg:
            if pess and bal - rk * f < mll: return "geplatzt", i - s + 1, ht
            u = p * f - komm * N; bal += u; tp += u
            if bal < mll: return "geplatzt", i - s + 1, ht + 1
        if tg: ht += 1; maxtag = max(maxtag, tp)
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - 2000.0)
            if peak >= 2100.0: mll = 100.0; lock = True
        if bal >= 3000.0 and maxtag <= 0.4 * bal: return "bestanden", i - s + 1, ht
    return "offen", len(tage) - s, ht

def auswertung(tage, name, komm, groessen=(2, 3, 4, 10)):
    zeilen = []
    for N in groessen:
        for pess in (False, True):
            E = pd.DataFrame([eval_ab(tage, s, N, komm, pess) for s in range(len(tage))], columns=["erg", "tage", "handelstage"]); E = E[E.erg != "offen"]
            b = E[E.erg == "bestanden"]; p = E[E.erg == "geplatzt"]; q = len(b) / len(E)
            zeilen.append({"Daten": name, "Groesse": f"{N} MNQ" + (" (=1 NQ)" if N == 10 else ""), "Pruefung": "voller Stop" if pess else "nach Trade-Ende",
                           "Starts": len(E), "BESTEHENSQUOTE %": round(100 * q, 1),
                           "bis bestanden: Mittel (Boersentage)": round(b.tage.mean(), 1), "Median": int(b.tage.median()), "25 %": int(b.tage.quantile(.25)), "75 %": int(b.tage.quantile(.75)),
                           "davon Tage mit Trade (Median)": int(b.handelstage.median()), "bis geplatzt: Median (Boersentage)": int(p.tage.median()) if len(p) else None,
                           "Evals je Bestehen (1/Quote)": round(1 / q, 1) if q > 0 else None, "Gebuehren je Bestehen (150 $)": round(150 / q) if q > 0 else None,
                           "erwartete Zeit bis bestanden inkl. Fehlversuche (Boersentage)": round(b.tage.mean() + (1 / q - 1) * p.tage.mean(), 0) if q > 0 else None})
    return zeilen

z = auswertung(m["TAGE"], "MT5-Trades M3 Kerzenschluss 2024-26", 1.0)
acc = g["angenommen"](g["g"]["kandidaten"](g["P"], 2021, 2026))
for j0, j1 in ((2021, 2023), (2024, 2026)):
    z += auswertung(g["tage_liste"](acc, j0, j1), f"Backtest Standard-Bot {j0}-{j1 % 100:02d}", 0.0, groessen=(2, 3, 4))
R = pd.DataFrame(z); R.to_csv("nacht/r623_challenge_dauer.csv", index=False)
pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30); print(R.to_string(index=False))
