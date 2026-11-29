# r752 (Vorab nacht/r752_vorab.json): Wochentag weglassen? Alle 4 Bots, Lernen/Pruefen getrennt, Zufalls-Kontrolle.
import sys, io, contextlib, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0, "nacht")
import numpy as np, pandas as pd
T0 = pd.Timestamp("2000-01-01"); WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
g = {"__name__": "modul"}; s = open("nacht/r748b_ftmo_krypto_klein.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s[:s.index('VAR = {"A ')], g)
KAL, tage, G2 = g["KAL"], g["tage"], g["G2"]
# Index: Tagesergebnis in R (R = 1.250 $)
nas = tage(1250, None); IDX = pd.DataFrame([(T0 + pd.Timedelta(days=int(t)), sum(u for u, _ in d) / 1250) for t, d in zip(KAL, nas) if d], columns=["datum", "R"])
# Gold: alle G2-Tage 2009-2026 in Plan-Einheiten
GL = G2[G2.q > 0.5].copy(); GL["R"] = GL.mit / GL.risiko * np.where(GL.q > 0.75, 1.0, 0.5); GL["datum"] = T0 + pd.to_timedelta(GL.index.values, unit="D"); GOLD = GL[["datum", "R"]].reset_index(drop=True)
# BTC US-Vormittag (beide Teile) mit Datum, 2018-2026
g74 = {"__name__": "modul"}; exec(open("nacht/r674_btc_verbessern.py").read().rsplit('if __name__ == "__main__":', 1)[0], g74); g74["ZEITEN"] = [30600, 34200, 39600, 57600, 61200]
M = g74["markt"]("BTC"); T = M["T"]; a = T.a.values; atrv = T.ATRv.values; k0 = T.k30600.values; k1 = T.k39600.values; kx = T.k57600.values
lang = (M["tsr"](39600) - M["tsr"](30600)) / 82800.0; r = np.where((k0 > a) & (k1 > k0), M["MC"][np.maximum(k1 - 1, 0)] - M["MO"][np.maximum(k0, 0)], np.nan)
def teil(kk, st):
    ok = (k1 > a) & (kx > k1) & np.isfinite(atrv) & (T.wt.values < 5) & np.isfinite(r) & (np.abs(r) > kk * atrv * np.sqrt(lang)); i = np.flatnonzero(ok)
    d = np.sign(r[i]).astype(np.int64); preis = M["MO"][k1[i]]
    net = M["handel"](k1[i].astype(np.int64), kx[i].astype(np.int64), d, atrv[i] * st, M["MO"], M["MH"], M["ML"]) / preis - 0.0008
    return pd.DataFrame(dict(datum=T0 + pd.to_timedelta(T.dabs.values[i], unit="D"), R=net / (0.5 * atrv[i] / preis)))
BTC = pd.concat([teil(1.0, 0.5), teil(1.5, 0.0)]).groupby("datum", as_index=False).R.sum()
# ETH-Kapitulation mit Datum, 2017-2026
g30 = {"__name__": "modul"}; s30 = open("nacht/r730_btc_laenger.py").read()
with contextlib.redirect_stdout(io.StringIO()): exec(s30[:s30.index('print("FAMILIE A')], g30)
t, O, zz = g30["lade_B"]("ETH"); out = []; frei = -1
for i in np.flatnonzero(zz <= -4):
    if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
    je = i + 1; jx = int(np.searchsorted(t, t[je] + 3600))
    if jx >= len(t) or abs(int(t[jx]) - int(t[je] + 3600)) > 300: continue
    out.append((pd.Timestamp(int(t[je]), unit="s"), 100 * ((O[jx] - O[je]) / O[je] - 0.0008))); frei = jx
ETH = pd.DataFrame(out, columns=["datum", "R"])
BOTS = {"Index (Nasdaq V2)": (IDX, "2024-01-01", 5), "Gold": (GOLD, "2021-01-01", 5), "BTC US-Vormittag": (BTC, "2021-01-01", 5), "ETH-Kapitulation": (ETH, "2021-01-01", 7)}
def pf(x): return x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
rng = np.random.default_rng(752); zeilen = []
for nm, (D, grenze, nwt) in BOTS.items():
    D = D[D.datum <= "2026-11-30"].copy(); D["wt"] = D.datum.dt.weekday; L = D[D.datum < grenze]; P = D[D.datum >= grenze]
    print(f"\n=== {nm}: Lernen {L.datum.min().date()}..{L.datum.max().date()} ({len(L)}), Pruefen {P.datum.min().date()}..{P.datum.max().date()} ({len(P)})")
    print("Tag | Lernen n / Schnitt / PF | Pruefen n / Schnitt / PF")
    for w in range(nwt):
        l, p = L[L.wt == w].R, P[P.wt == w].R
        if len(l) + len(p) == 0: continue
        print(f" {WT[w]} | {len(l):4d} / {l.mean():+.3f} / {pf(l.values):.2f} | {len(p):4d} / {p.mean():+.3f} / {pf(p.values):.2f}")
    lm = L.groupby("wt").R.mean(); schlecht = int(lm.idxmin())
    def wirkung(w):
        ohne = P[P.wt != w].R; d = P[P.wt == w].R
        perm = np.array([P.R.values[rng.permutation(len(P)) < 0][:0].sum() for _ in range(1)])  # Platzhalter
        z = np.array([rng.permutation(P.wt.values) for _ in range(2000)]); sim = np.array([P.R.values[zz == w].mean() if (zz == w).any() else np.nan for zz in z])
        p_wert = np.mean(sim <= d.mean())
        return dict(Summe_alle=P.R.sum(), Summe_ohne=ohne.sum(), PF_alle=pf(P.R.values), PF_ohne=pf(ohne.values), Tag_Schnitt=d.mean(), p=p_wert)
    for art, w, gilt in (("Regel (schlechtester Lern-Tag)", schlecht, lm.min() < 0), ("Mittwoch (Nutzer-Beispiel)", 2, True)):
        e = wirkung(w); echt = gilt and e["Summe_ohne"] > e["Summe_alle"] and e["PF_ohne"] > e["PF_alle"] and e["p"] < 0.05
        print(f" -> {art}: {WT[w]} (Lern-Schnitt {lm.get(w, np.nan):+.3f}{'' if gilt else ', >= 0 -> laut Regel NICHT weglassen'}): Pruefen Summe {e['Summe_alle']:+.1f} -> {e['Summe_ohne']:+.1f}, "
              f"PF {e['PF_alle']:.2f} -> {e['PF_ohne']:.2f}, Zufalls-p {e['p']:.2f} => {'ECHT' if echt else 'nicht echt'}")
        zeilen.append(dict(Bot=nm, Art=art, Tag=WT[w], Lern_Schnitt=lm.get(w, np.nan), Summe_alle=e["Summe_alle"], Summe_ohne=e["Summe_ohne"], PF_alle=e["PF_alle"], PF_ohne=e["PF_ohne"], p=e["p"], echt=echt))
    pm = P.groupby("wt").R.mean(); print(f" (nur zur Anschauung: schlechtester PRUEF-Tag waere {WT[int(pm.idxmin())]} - im Lernen war es {WT[schlecht]})")
pd.DataFrame(zeilen).to_csv("nacht/r752_wochentage.csv", index=False)
