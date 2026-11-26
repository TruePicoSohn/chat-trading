# r625: Monte-Carlo LucidFlex 50K je Zeitrahmen (Nutzer: "mach dafuer wieder Monte Carlo, also mit 1 Min, 2 Min etc.").
# Trades aus dem MNQ-Backtest (Kosten 1,74 Pkt drin, nur eine Position, Tagessperre 600 $): Standard (1 Min Stop-Order) und Kerzenschluss M1..M30 (r618).
# Konto: LucidFlex 50K wie r621 (Funded bleibt Funded, Zyklus nach jeder Auszahlung neu, 150 $ je Eval), 3 MNQ.
# Monte-Carlo: Block-Bootstrap 20 Handelstage, 3.000 Laeufe x 12 Monate, Tage aus 2026 (01.01.-23.11.) bzw. aus 2021-2026.
# Challenge: Start an jedem Handelstag des Zeitraums (echte Reihenfolge, r623) -> Bestehensquote, Dauer.
import io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}; r = {"__name__": "modul"}; c = {"__name__": "modul"}; b = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("nacht/r618_zeitrahmen.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
    exec(open("nacht/r621_lucidflex_chronologisch.py").read().rsplit('if __name__ == "__main__":', 1)[0], r)
    exec(open("nacht/r623_challenge_dauer.py").read().split("z = auswertung")[0], c)
    exec(open("nacht/r620b_montecarlo_regime.py").read().split("z = []")[0], b)
P = dict(g["BASIS"], eine=True); N = 3; LAEUFE = 3000

def mc(tage, seed=11):
    rng = np.random.default_rng(seed); nT = len(tage); daten = pd.bdate_range("2030-01-01", periods=252); out = []
    for _ in range(LAEUFE):
        seq = []
        while len(seq) < 252: s0 = rng.integers(0, nT - 20); seq.extend(tage[s0:s0 + 20])
        out.append(r["lauf"](seq[:252], daten, N, komm=0.0)[0])
    return pd.DataFrame(out)

def challenge(tage):
    E = pd.DataFrame([c["eval_ab"](tage, s, N, 0.0) for s in range(len(tage))], columns=["erg", "tage", "ht"]); E = E[E.erg != "offen"]
    bb = E[E.erg == "bestanden"]; pp = E[E.erg == "geplatzt"]; q = len(bb) / len(E) if len(E) else np.nan
    return q, bb.tage.median(), (bb.tage.mean() + (1 / q - 1) * pp.tage.mean()) if q and q > 0 else np.nan

VAR = [("Standard 1 Min (Stop-Order)", g["kandidaten"](P, 2021, 2026))] + [(f"Kerzenschluss M{tf}", g["kandidaten_tf"](P, tf, 2021, 2026)) for tf in g["TFS"]]
z = []
for nm, T in VAR:
    acc = b["angenommen"](T)
    for zr, (j0, j1) in (("2026", (2026, 2026)), ("2021-26", (2021, 2026))):
        tage = b["tage_liste"](acc, j0, j1); pk = sum(p for tg in tage for p, _ in tg)
        R = mc(tage); n = R.netto; q, med, bisf = challenge(tage)
        z.append({"Variante": nm, "Tage aus": zr, "Pkt/Kontrakt/Jahr": round(pk / (len(tage) / 252)), "Netto Median $": round(n.median()), "5 %": round(n.quantile(.05)),
                  "95 %": round(n.quantile(.95)), "P(Netto>0) %": round(100 * (n > 0).mean()), "Auszahlungen": round(R.auszahlungen.mean(), 1), "Ausz. $": round(R.ausz_usd.mean()),
                  "Evals": round(R.evals.mean(), 1), "geplatzt": round((R.platzt_eval + R.platzt_funded).mean(), 1),
                  "Challenge-Quote %": round(100 * q), "bis bestanden (Median, Boersentage)": int(med) if med == med else None,
                  "bis funded inkl. Fehlversuche (Boersentage)": int(round(bisf)) if bisf == bisf else None})
        print(nm, zr, "fertig", flush=True)
R = pd.DataFrame(z); R.to_csv("nacht/r625_montecarlo_zeitrahmen.csv", index=False); pd.set_option("display.width", 260); pd.set_option("display.max_columns", 30)
for zr in ("2026", "2021-26"): print(f"\n===== Monte-Carlo aus den Tagen {zr} (3 MNQ, 12 Monate, LucidFlex 50K) ====="); print(R[R["Tage aus"] == zr].drop(columns=["Tage aus"]).to_string(index=False))
