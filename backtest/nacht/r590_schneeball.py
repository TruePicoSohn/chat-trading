# r590: Schneeball mit mehreren Prop-Konten (Nutzer 25.11.: "mit 10 Accounts das 10-fache", "ein Account kostet 70 $, mit einer Auszahlung mehrere Konten holen").
# Alle Konten handeln DIESELBEN Trades (Mischung V3 + VB 85 + MSNR + FVG, je 3 MNQ, strenge Kosten, 16 Jahre aus r589). Regeln je Konto wie r575 (MFFU Builder 50K),
# Eval-Preis 70 $ EINMALIG je Versuch (statt 107 $/Monat-Abo); geplatztes Konto -> sofort neuer Versuch (70 $).
# Schneeball: Start mit 1 Konto; von jeder Auszahlung fliessen 50 % in neue Konten (je 70 $), bis max. K Konten (10 bzw. 20). Neue Konten starten am Auszahlungstag in der Eval.
# Vergleich: sofort 10 Konten. Start jeden Monat 2010-08..2024-11, Horizont 24 Monate.
import sys, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
src = open("nacht/r589_kombination.py").read().rsplit('    zeilen = []; kombis = []', 1)[0]
exec(src.replace('if __name__ == "__main__":', 'if True:').replace('print("EINZELN', 'pass #').replace('print("\\nKORRELATION', 'pass #'))
# konto() mit Auszahlungsliste und einmaliger Gebuehr (Quelle r575, nur Gebuehren-Takt und Rueckgabe geaendert)
ksrc = open("nacht/r575_mffu_2k.py").read(); i_def = ksrc.index("def konto("); ksrc = ksrc[i_def:ksrc.index('if __name__ == "__main__":', i_def)]   # Guard NACH der Definition (Zeile 15 enthaelt den Text auch)
def ersetze(a, b):
    global ksrc
    assert ksrc.count(a) == 1, f"Ersetzung nicht eindeutig/fehlt: {a!r} ({ksrc.count(a)}x)"; ksrc = ksrc.replace(a, b)
ersetze("def konto(kal, tr, i0, i1, risiko, preis=107.0):", "def konto2(kal, tr, i0, i1, risiko, preis=70.0):")
ersetze("naechste_gebuehr = kal[i0] + 30", "naechste_gebuehr = kal[i0] + 10**9"); ersetze("naechste_gebuehr = t + 30", "naechste_gebuehr = t + 10**9")
ersetze("    mon = {}; ph = \"eval\"", "    ausz = []; mon = {}; ph = \"eval\"")
ersetze("b = min(bal - 2100.0, 2000.0); bal -= b; buche(t, a=0.8 * b)", "b = min(bal - 2100.0, 2000.0); bal -= b; buche(t, a=0.8 * b); ausz.append((t, 0.8 * b))")
ersetze("    return mon, evals, anz, erste", "    return mon, evals, anz, erste, ausz")
exec(ksrc)
# Selbsttest: konto2 = konto (r575) bis auf die Gebuehren; Auszahlungsliste = Monatssummen
_tr = {}
for nm in ["V3 Noise-Area", "MSNR-Durchbruch"]:
    for t, p in zip(ST[nm].tag, ST[nm].pkt): _tr.setdefault(int(t), []).append((p * 3, 1.0))
_i0 = int(np.searchsorted(kal, (pd.Timestamp("2015-03-02") - EPOCHE).days)); _i1 = _i0 + 500
_m1, _e1, _a1, _ = konto(kal, _tr, _i0, _i1, 2.0); _m2, _e2, _a2, _, _au = konto2(kal, _tr, _i0, _i1, 2.0, 70.0)
assert (_e1, _a1) == (_e2, _a2) and all(abs(_m1.get(k, [0, 0])[0] - _m2.get(k, [0, 0])[0]) < 1e-9 for k in set(_m1) | set(_m2)), "konto2 weicht bei Auszahlungen von konto ab"
assert abs(sum(b for _, b in _au) - sum(v[0] for v in _m2.values())) < 1e-6 and abs(sum(v[1] for v in _m2.values()) - 70.0 * _e2) < 1e-6
print(f"Selbsttest konto2 OK (Evals {_e2}, Auszahlungen {_a2}, Gebuehr = 70 $ x Evals)", flush=True)
k = 3; tr = {}
for nm in ["V3 Noise-Area", "VB 85", "MSNR-Durchbruch", "FVG 10m MSNR-4h"]:
    for t, p in zip(ST[nm].tag, ST[nm].pkt): tr.setdefault(int(t), []).append((p * k, 1.0))
H = 24; PREIS = 70.0
starts = [np.flatnonzero(kal >= (pd.Timestamp(f"{y}-{m_:02d}-01") - EPOCHE).days)[0] for y in range(2010, 2025) for m_ in range(1, 13)
          if pd.Timestamp("2010-08-01") <= pd.Timestamp(f"{y}-{m_:02d}-01") <= pd.Timestamp("2024-11-01")]
cache = {}
def slot(i_start, i1):
    if (i_start, i1) not in cache:
        mon, ev, anz, erste, ausz = konto2(kal, tr, i_start, i1, 2.0, PREIS); geb = sum(v[1] for v in mon.values()); cache[(i_start, i1)] = (ausz, geb, mon)
    return cache[(i_start, i1)]
zeilen = []
for modus, K, anteil in (("sofort 10 Konten", 10, 0.0), ("Schneeball bis 10", 10, 0.5), ("Schneeball bis 20", 20, 0.5), ("1 Konto", 1, 0.0)):
    E = []
    for s in starts:
        ende = (EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=H) - EPOCHE).days; i1 = int(np.searchsorted(kal, ende))
        offen = [s] * (K if modus.startswith("sofort") else 1); ereig = []; gebuehr = 0.0; topf = 0.0; n_konten = len(offen)
        for i_s in offen:
            a, g_, _ = slot(i_s, i1); gebuehr += g_; ereig += a
        ereig.sort()
        if anteil > 0:                                                                  # Schneeball: Auszahlungen der Reihe nach, neue Konten kaufen
            q = 0
            while q < len(ereig):
                t, b = ereig[q]; topf += anteil * b
                while topf >= PREIS and n_konten < K:
                    topf -= PREIS; n_konten += 1; i_neu = int(np.searchsorted(kal, t)) + 1
                    if i_neu < i1:
                        a, g_, _ = slot(i_neu, i1); gebuehr += g_ - PREIS; ereig += [x for x in a]; ereig.sort()   # Kaufpreis aus dem Topf (nicht doppelt zaehlen)
                q += 1
        aus = np.array([b for _, b in ereig]); monate = pd.Series([b for _, b in ereig], index=[(EPOCHE + pd.Timedelta(days=int(t))).strftime("%Y-%m") for t, _ in ereig]).groupby(level=0).sum()
        alle_monate = [(EPOCHE + pd.Timedelta(days=int(kal[s])) + pd.DateOffset(months=q_)).strftime("%Y-%m") for q_ in range(H)]; mm = monate.reindex(alle_monate, fill_value=0.0)
        netto = aus.sum() - gebuehr - (anteil * aus.sum() - topf if anteil > 0 else 0)   # bar: Auszahlungen - Gebuehren - in Konten gesteckt (abzgl. Resttopf)
        E.append(dict(netto=netto, konten=n_konten, m2000=(mm >= 2000).mean(), mpos=(mm > 0).mean(), gebuehr=gebuehr, jahr1=mm.iloc[:12].sum(), jahr2=mm.iloc[12:].sum()))
    D_ = pd.DataFrame(E)
    zeilen.append({"Modus": modus, "Netto 24 Mon. Median $": round(D_.netto.median()), "25 %": round(D_.netto.quantile(0.25)), "75 %": round(D_.netto.quantile(0.75)),
                   "schlechteste 5 %": round(D_.netto.quantile(0.05)), "Verlust-Faelle %": round(100 * (D_.netto < 0).mean()), "Konten am Ende (Median)": D_.konten.median(),
                   "Monate >= 2.000 $ %": round(100 * D_.m2000.mean()), "Monate mit Auszahlung %": round(100 * D_.mpos.mean()), "Gebuehren Median $": round(D_.gebuehr.median()),
                   "Auszahlung Jahr 2 Median $": round(D_.jahr2.median())})
    if modus == "sofort 10 Konten": NET10 = D_.netto.to_numpy()
    if modus == "1 Konto": assert np.allclose(NET10, 10 * D_.netto.to_numpy()), "10 gleiche Konten != 10 x 1 Konto"; print("Selbsttest: sofort 10 Konten = genau 10 x 1 Konto (je Start) OK")
R = pd.DataFrame(zeilen); R.to_csv("nacht/r590_schneeball.csv", index=False); pd.set_option("display.width", 260); print(R.to_string(index=False))
