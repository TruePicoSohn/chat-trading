# r620: Monte-Carlo LucidFlex 50K mit den Trades aus dem MT5-Bericht des Nutzers (Kern-Bot-EA, NAS100ft, M3, Kerzenschluss-Modus, 2024-01..2026-11, eine Position).
# Regeln (support.lucidtrading.com, gelesen 26.11.2026): Eval Ziel +3.000, MLL 2.000 EOD-nachlaufend, lockt bei Hoechststand 52.100 auf 50.100, Konsistenz 40 %
# (groesster Tagesgewinn / Gesamtgewinn), Einmalgebuehr (Preis nicht im Hilfezentrum: 150 $ laut Vergleichsseiten, mit Code 105 $), keine Aktivierungsgebuehr,
# Tagesverlustlimit aus. Funded: gleiche MLL, keine Konsistenz; Auszahlung wenn >= 5 Tage mit >= 150 $ im Zyklus und Zyklus-Netto > 0; Betrag min(50 % des Gewinns, 2.000),
# mind. 500; 90 % an den Trader; danach MLL fest 50.100; nach 5 Auszahlungen "live" (hier: Konto endet als Erfolg, neue Eval). Nur ein Konto gleichzeitig.
# Trades: Index-Punkte je Kontrakt aus dem Bericht (CFD-Spread schon drin), als MNQ 2 $/Pkt x N, Kommission 1 $ je MNQ und Rundturn (Annahme).
# Pruefung des Verlustlimits: "nach Trade-Ende" (Hauptrechnung) und "voller Stop" (vorsichtig: jeder Trade koennte erst bis zum Stop laufen).
# Monte-Carlo: Block-Bootstrap der Handelstage (Bloecke von 20 Tagen, behaelt Serien/Phasen), 5.000 Laeufe x 12 Monate (252 Handelstage) je Einstellung;
# dazu die echte Reihenfolge 2024-26 (Start jeden Monat, 12 Monate).
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, openpyxl
P = sys.argv[1] if len(sys.argv) > 1 else "/root/.claude/uploads/753563d0-4c33-5f8a-8539-feba54a2882c/03feecbe-nasdaq_3_min_.xlsx"
rows = [r for r in openpyxl.load_workbook(P, data_only=True).active.iter_rows(values_only=True)]
io = next(i for i, r in enumerate(rows) if r[0] == "Orders"); it = next(i for i, r in enumerate(rows) if r[0] == "Trades")
O = pd.DataFrame([r for r in rows[io + 2:it] if r[0] and r[1] is not None], columns=[str(x) for x in rows[io + 1]])
T = pd.DataFrame([r for r in rows[it + 2:] if r[0] and r[2] not in (None, "balance")], columns=[str(x) for x in rows[it + 1]]).dropna(subset=["Richtung"]).reset_index(drop=True)
T["Zeit"] = pd.to_datetime(T.Zeit); T[["Preis", "Gewinn", "Volumen"]] = T[["Preis", "Gewinn", "Volumen"]].astype(float)
assert (T.Richtung.values[0::2] == "in").all() and (T.Richtung.values[1::2] == "out").all()
E, X = T.iloc[0::2].reset_index(drop=True), T.iloc[1::2].reset_index(drop=True)
d = np.where(E.Typ == "buy", 1, -1); pkt = d * (X.Preis.values - E.Preis.values); assert np.allclose(pkt * E.Volumen.values / 0.01, X.Gewinn.values, atol=1.0)
O = O.loc[:, ~O.columns.duplicated()]; sl = pd.Series(pd.to_numeric(O["S / L"], errors="coerce").values, index=pd.to_numeric(O["Auftrag"], errors="coerce").astype("Int64").values)
risiko = np.abs(E.Preis.values - sl.reindex(pd.to_numeric(E.Auftrag, errors="coerce").astype("Int64").values).values.astype(float))
risiko = np.where(np.isfinite(risiko), risiko, np.nanmedian(risiko))
ny = X.Zeit - pd.Timedelta(hours=7); tag = ny.dt.normalize()
alle = pd.bdate_range(tag.min(), tag.max()); TAGE = [[] for _ in alle]; pos = {t: i for i, t in enumerate(alle)}
for t, p, r in zip(tag, pkt, risiko): TAGE[pos[t]].append((p, r))
print(f"{len(pkt)} Trades, {pkt.sum():,.1f} Pkt je Kontrakt, {len(alle)} Handelstage ({alle[0].date()} .. {alle[-1].date()}), Treffer {100 * (pkt > 0).mean():.1f} %, "
      f"mittlerer Stop {np.median(risiko):.1f} Pkt")

def karriere(tage, N, pess, preis, komm=1.0):
    f = 2.0 * N; ph = "eval"; bal = peak = 0.0; mll = -2000.0; lock = False; maxtag = 0.0; zt = 0; zstart = 0.0; npay = 0
    r = dict(evals=1, platzt_eval=0, platzt_funded=0, bestanden=0, auszahlungen=0, ausz_usd=0.0, live=0, erste=None, ausgaben_bis_erste=preis)
    for i, tg in enumerate(tage):
        tp = 0.0; bruch = False
        for p, rk in tg:
            if pess and bal - rk * f < mll: bruch = True; break
            u = p * f - komm * N; bal += u; tp += u
            if bal < mll: bruch = True; break
        if bruch:
            r["platzt_" + ph] += 1; r["evals"] += 1
            if r["erste"] is None: r["ausgaben_bis_erste"] += preis
            ph = "eval"; bal = peak = 0.0; mll = -2000.0; lock = False; maxtag = 0.0; continue
        peak = max(peak, bal)
        if not lock:
            mll = max(mll, peak - 2000.0)
            if peak >= 2100.0: mll = 100.0; lock = True
        if ph == "eval":
            if tg: maxtag = max(maxtag, tp)
            if bal >= 3000.0 and maxtag <= 0.4 * bal:
                r["bestanden"] += 1; ph = "funded"; bal = peak = 0.0; mll = -2000.0; lock = False; zt = 0; zstart = 0.0; npay = 0
        else:
            if tp >= 150.0: zt += 1
            if zt >= 5 and bal - zstart > 0 and 0.5 * bal >= 500.0:
                b = min(0.5 * bal, 2000.0); bal -= b; r["auszahlungen"] += 1; r["ausz_usd"] += 0.9 * b; npay += 1
                if r["erste"] is None: r["erste"] = i
                mll = 100.0; lock = True; zt = 0; zstart = bal
                if npay >= 5:
                    r["live"] += 1; r["evals"] += 1; ph = "eval"; bal = peak = 0.0; mll = -2000.0; lock = False; maxtag = 0.0
    r["gebuehren"] = r["evals"] * preis; r["netto"] = r["ausz_usd"] - r["gebuehren"]; return r

def mc(N, pess, preis, n=5000, laenge=252, block=20, seed=7):
    rng = np.random.default_rng(seed); nT = len(TAGE); out = []
    for _ in range(n):
        seq = []
        while len(seq) < laenge: s = rng.integers(0, nT - block); seq.extend(TAGE[s:s + block])
        out.append(karriere(seq[:laenge], N, pess, preis))
    return pd.DataFrame(out)

def zus(R, name):
    n = R.netto
    return {"Einstellung": name, "Netto Median $": round(n.median()), "Netto Mittel $": round(n.mean()), "5 %": round(n.quantile(0.05)), "25 %": round(n.quantile(0.25)),
            "75 %": round(n.quantile(0.75)), "95 %": round(n.quantile(0.95)), "P(Netto>0) %": round(100 * (n > 0).mean(), 1),
            "Evals gekauft": round(R.evals.mean(), 1), "geplatzt Eval": round(R.platzt_eval.mean(), 1), "geplatzt Funded": round(R.platzt_funded.mean(), 1),
            "bestanden": round(R.bestanden.mean(), 1), "Auszahlungen": round(R.auszahlungen.mean(), 1), "Ausz. $": round(R.ausz_usd.mean()), "Gebuehren $": round(R.gebuehren.mean()),
            "live erreicht": round(R.live.mean(), 2), "P(>=1 Ausz.) %": round(100 * (R.auszahlungen > 0).mean(), 1),
            "Tage bis 1. Ausz. (Median)": (int(R.erste.dropna().median()) if R.erste.notna().any() else None), "Einsatz bis 1. Ausz. (Median) $": round(R.ausgaben_bis_erste.median()),
            "je Eval: Bestehensquote %": round(100 * R.bestanden.sum() / R.evals.sum(), 1), "je Eval: Erwartungswert $": round(R.netto.sum() / R.evals.sum()),
            "ROI je Gebuehren-$": round(R.ausz_usd.sum() / R.gebuehren.sum(), 2)}

if __name__ == "__main__":
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    zeilen = []
    for N in (1, 2, 3, 4, 5):
        for pess in (False, True):
            zeilen.append(zus(mc(N, pess, 150.0), f"{N} MNQ, {'voller Stop' if pess else 'nach Trade-Ende'}, 150 $")); print(zeilen[-1]["Einstellung"], "fertig", flush=True)
    for N in (2, 3): zeilen.append(zus(mc(N, False, 105.0), f"{N} MNQ, nach Trade-Ende, 105 $ (Rabatt)"))
    zeilen.append(zus(mc(25, False, 150.0), "25 MNQ = Liste in Dollar (0,5 Lot x 100)"))
    R = pd.DataFrame(zeilen); R.to_csv("nacht/r620_montecarlo.csv", index=False)
    with pd.option_context("display.max_colwidth", 45): print(R.T.to_string())
    print("\nEchte Reihenfolge 2024-26, Start jeden Monatsersten, je 12 Monate (nach Trade-Ende, 150 $):")
    starts = [i for i in range(len(alle)) if (i == 0 or alle[i].month != alle[i - 1].month) and i + 252 <= len(alle)]
    for N in (1, 2, 3, 4, 5):
        H = pd.DataFrame([karriere(TAGE[s:s + 252], N, False, 150.0) for s in starts])
        print(f"  {N} MNQ: {len(H)} Starts | Netto Median {H.netto.median():,.0f} $ (min {H.netto.min():,.0f}, max {H.netto.max():,.0f}) | Auszahlungen Mittel {H.auszahlungen.mean():.1f} | "
              f"Evals {H.evals.mean():.1f} | geplatzt {(H.platzt_eval + H.platzt_funded).mean():.1f} | Starts mit Gewinn {100 * (H.netto > 0).mean():.0f} %")
