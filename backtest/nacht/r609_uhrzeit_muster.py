# r609: KOMPLETT ANDERS (3) - wiederkehrende Uhrzeit-Muster ("Periodizitaet", Heston/Korajczyk/Sadka 2010 fuer Aktien), nur MNQ 2021-heute.
# Halbstunden 09:30, 10:00, ..., 15:30 (letzte bis 15:55). Signal fuer Halbstunde s an Tag d = Vorzeichen des MITTELS der Rendite derselben Halbstunde an den N Handelstagen
# DAVOR ("Tage") bzw. am selben Wochentag der N Wochen davor ("Wochentag"); optional nur bei |t| >= 1,5. Einstieg Eroeffnung der Halbstunde, Ausstieg Eroeffnung der
# naechsten (bzw. 15:55). Kosten streng 1,74 Pkt je Trade, 3 MNQ. VORAB festgelegt (vor jedem Ergebnis):
#   Raster: Tage N in {5, 10, 20, 40}, Wochentag N in {4, 8, 12}; t-Schwelle in {0, 1,5} = 14 Varianten.
#   ENTWICKLUNG 2021-23: Kandidat, wenn PF >= 1,10 UND Sharpe > 0 UND PF >= 1,0 in JEDEM Jahr 2021/22/23 UND die N-Nachbarn (gleiche Art, gleiche t-Schwelle,
#   eine Stufe) PF >= 1,03. Wahl = hoechste Sharpe; sonst KEIN Test.  TEST 2024-26 einmal: BESTANDEN, wenn PF >= 1,10 UND Sharpe >= 0,5 UND >= 2 von 3 Jahren Gewinn.
import sys, json, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g7 = {"__name__": "modul"}; exec(open("nacht/r607_lernmodell.py").read().split('if __name__ == "__main__":', 1)[0], g7)
KOST = 1.74; QTY = 3; SLOTS = [(k, min(k + 30, 385)) for k in range(0, 390, 30) if k < 385]
VAR = [("Tage", n, t) for t in (0.0, 1.5) for n in (5, 10, 20, 40)] + [("Wochentag", n, t) for t in (0.0, 1.5) for n in (4, 8, 12)]

def renditen(M):
    O = M["O"]; return np.stack([O[:, b] - O[:, a] for a, b in SLOTS], 1)                       # (Tage, Slots) in Pkt

def handeln(M, R, art, n, tmin, jahre):
    nD = len(R); wt = pd.DatetimeIndex(M["tage"]).weekday.to_numpy(); jahr = pd.DatetimeIndex(M["tage"]).year.to_numpy(); aktiv = M["echt"].any(1)
    z = np.zeros(nD); ntr = np.zeros(nD, int); pos = pd.Series(range(nD))
    for d in np.flatnonzero(np.isin(jahr, range(jahre[0], jahre[1] + 1))):
        if art == "Tage": hist = np.arange(max(d - n, 0), d)
        else: hist = np.flatnonzero(wt[:d] == wt[d])[-n:]
        if len(hist) < n: continue
        Hh = R[hist]; mu = Hh.mean(0); sd = Hh.std(0, ddof=1); tt = np.where(sd > 0, mu / (sd / np.sqrt(n)), 0)
        sig = np.where(np.abs(tt) >= tmin, np.sign(mu), 0)
        offen = np.array([M["echt"][d, a:min(a + 5, 390)].any() for a, b in SLOTS])          # Markt zu Beginn der Halbstunde offen (Halbtage)
        sig = sig * offen; z[d] = ((sig * R[d] - KOST * np.abs(sig)) * 2 * QTY).sum(); ntr[d] = int(np.abs(sig).sum())
    m = np.isin(jahr, range(jahre[0], jahre[1] + 1)); return pd.DataFrame({"jahr": jahr[m], "usd": z[m], "n": ntr[m]})

def kennz(D, R_tr=None):
    y = D.usd; out = {"Trades": int(D.n.sum()), "Trades/Tag": round(D.n.mean(), 1), "Sharpe": round(y.mean() / y.std() * np.sqrt(252), 2) if y.std() > 0 else np.nan,
                      "$/Monat": round(y.sum() / (len(y) / 21.0))}
    for j in sorted(D.jahr.unique()): out[f"$ {j}"] = round(D.usd[D.jahr == j].sum())
    return out

def pf_trades(M, R, art, n, tmin, jahre):
    """PF ueber EINZELTRADES (nicht Tage)."""
    nD = len(R); wt = pd.DatetimeIndex(M["tage"]).weekday.to_numpy(); jahr = pd.DatetimeIndex(M["tage"]).year.to_numpy(); u = []; uj = []
    for d in np.flatnonzero(np.isin(jahr, range(jahre[0], jahre[1] + 1))):
        hist = np.arange(max(d - n, 0), d) if art == "Tage" else np.flatnonzero(wt[:d] == wt[d])[-n:]
        if len(hist) < n: continue
        Hh = R[hist]; mu = Hh.mean(0); sd = Hh.std(0, ddof=1); tt = np.where(sd > 0, mu / (sd / np.sqrt(n)), 0); sig = np.where(np.abs(tt) >= tmin, np.sign(mu), 0)
        offen = np.array([M["echt"][d, a:min(a + 5, 390)].any() for a, b in SLOTS]); sig = sig * offen
        for s in np.flatnonzero(sig != 0): u.append((sig[s] * R[d, s] - KOST) * 2 * QTY); uj.append(jahr[d])
    u = np.array(u); uj = np.array(uj); f = lambda v: round(v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9), 3) if len(v) else np.nan
    return f(u), {j: f(u[uj == j]) for j in range(jahre[0], jahre[1] + 1)}

if __name__ == "__main__":
    modus = sys.argv[1] if len(sys.argv) > 1 else "entwicklung"; pd.set_option("display.width", 250)
    M = g7["lade"](); R = renditen(M)
    if modus == "entwicklung":
        z = []
        for art, n, t in VAR:
            p, pj = pf_trades(M, R, art, n, t, (2021, 2023)); z.append(dict(Art=art, N=n, t=t, PF=p, **{f"PF {j}": v for j, v in pj.items()}, **kennz(handeln(M, R, art, n, t, (2021, 2023)))))
        E = pd.DataFrame(z); ok = []
        for i, r in E.iterrows():
            ns = sorted(E[(E.Art == r.Art)].N.unique()); j = ns.index(r.N); nb = E[(E.Art == r.Art) & (E.t == r.t) & (E.N.isin([ns[x] for x in (j - 1, j + 1) if 0 <= x < len(ns)]))]
            ok.append(r.PF >= 1.10 and r.Sharpe > 0 and all(r[f"PF {y}"] >= 1.0 for y in (2021, 2022, 2023)) and (nb.PF >= 1.03).all())
        E["Kandidat"] = ok; print(E.to_string(index=False)); E.to_csv("nacht/r609_entwicklung.csv", index=False)
        K_ = E[E.Kandidat].sort_values("Sharpe", ascending=False)
        if len(K_):
            w = K_.iloc[0]; json.dump({"erstellt": "VOR dem Blick auf 2024-2026", "Art": w.Art, "N": int(w.N), "t": float(w.t), "Entwicklung": {"PF": float(w.PF), "Sharpe": float(w.Sharpe)},
                                      "Urteil": "BESTANDEN, wenn 2024-26 PF >= 1,10 UND Sharpe >= 0,5 UND >= 2 von 3 Jahren Gewinn"}, open("nacht/r609_vorab.json", "w"), indent=1, ensure_ascii=False)
            print("VORAB festgeschrieben:", w.Art, int(w.N), w.t)
        else: print("KEIN Kandidat -> kein Test")
    if modus == "test":
        V = json.load(open("nacht/r609_vorab.json")); p, pj = pf_trades(M, R, V["Art"], V["N"], V["t"], (2024, 2026)); K_ = kennz(handeln(M, R, V["Art"], V["N"], V["t"], (2024, 2026)))
        print("Test 2024-26: PF", p, pj, K_); jg = sum(int(K_[f"$ {j}"] > 0) for j in (2024, 2025, 2026)); ok = p >= 1.10 and K_["Sharpe"] >= 0.5 and jg >= 2
        print(f"VORAB-URTEIL: {'BESTANDEN' if ok else 'NICHT bestanden'} (Gewinnjahre {jg}/3)")
