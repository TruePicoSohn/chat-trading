# r628: Pruefung des einzigen Ueberlebenden aus r627 (H4 Kapitulations-Kauf: 60-Min-Absturz z <= -4 -> long, 60 Min halten). NUR PRUEFUNG, KEINE AUSWAHL:
# die Regel bleibt z <= -4 / 60 Min, egal was hier herauskommt. (1) Nachbarn (Schwelle 3,5-5, Halten 30-120 Min) -> Plateau oder Einzelspitze?
# (2) Kontrollen: nach 4-Sigma-ANSTIEG long bzw. short (ist es Umkehr oder nur "nach grossen Bewegungen steigt BTC"?). (3) Klumpen: Anzahl Tage, ohne beste 5 % Tage,
# schlechtester Trade/Tag. (4) Kosten 2-10 Bp (Spreads weiten sich in Abstuerzen!). (5) Uhrzeit/Wochenende. (6) Ticks 2026-03..11: Einstieg 0/5/15/30/60 s nach
# Minutenschluss (wie schnell muss der Bot sein?), Tick-Preise statt Minuten-Eroeffnung, Ausstieg genau 60 Min spaeter.
import io, contextlib, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g = {"__name__": "modul"}
with contextlib.redirect_stdout(io.StringIO()): exec(open("nacht/r627_btc_hypothesen.py").read().rsplit('if __name__ == "__main__":', 1)[0], g)
t, O, z, TAG, JA, MI, WT, kennz = (g[k] for k in ("t", "O", "z", "TAG", "JA", "MI", "WT", "kennz")); im = (JA >= 2021) & (JA <= 2026)

def lauf(maske, d, halten=60):
    out = []; frei = -1
    for i in np.flatnonzero(maske):
        if i + 1 >= len(t) or i + 1 <= frei or t[i + 1] != t[i] + 60: continue
        je = i + 1; jx = int(np.searchsorted(t, t[je] + 60 * halten))
        if jx >= len(t) or t[jx] != t[je] + 60 * halten: continue
        out.append(dict(i=i, tag=int(TAG[je]), jahr=int(JA[je]), d=d, j_ein=je, j_aus=jx, e=O[je], brutto=d * (O[jx] - O[je]) / O[je] * 1e4)); frei = jx
    return pd.DataFrame(out)

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
Z = lambda X, kst=2.0: [kennz(X, kst, 2021, 2023), kennz(X, kst, 2024, 2026)]
print("(1) Nachbarn, 2 Bp: PF 2021-23 / 2024-26 (N)")
for s in (-3.5, -4.0, -4.5, -5.0):
    zeile = []
    for hm in (30, 60, 120):
        a, b_ = Z(lauf(im & (z <= s), 1, hm)); zeile.append(f"{hm} Min: {a['PF']:.2f}/{b_['PF']:.2f} ({a['N']}/{b_['N']})")
    print(f"  z <= {s}: " + " | ".join(zeile))
H4 = lauf(im & (z <= -4), 1, 60)
print("\n(2) Kontrollen, 2 Bp: PF 2021-23 / 2024-26, netto Bp")
for nm, X in (("Regel: nach Absturz z<=-4 LONG", H4), ("Kontrolle: nach Anstieg z>=+4 LONG", lauf(im & (z >= 4), 1)), ("Kontrolle: nach Anstieg z>=+4 SHORT", lauf(im & (z >= 4), -1)),
              ("Kontrolle: nach Absturz z<=-4 SHORT", lauf(im & (z <= -4), -1))):
    a, b_ = Z(X); print(f"  {nm:<38} PF {a['PF']:.2f} / {b_['PF']:.2f}   netto {a['netto_Bp']:+.1f} / {b_['netto_Bp']:+.1f} Bp   N {a['N']}/{b_['N']}")
n = H4.brutto - 2.0; tg = n.groupby(H4.tag).sum().sort_values(ascending=False); k5 = max(1, int(round(0.05 * len(tg))))
pfo = lambda v: v[v > 0].sum() / -v[v < 0].sum()
print(f"\n(3) Klumpen: {len(H4)} Trades an {len(tg)} Tagen (max {H4.groupby('tag').size().max()} je Tag); PF gesamt {pfo(n):.2f}, ohne beste {k5} Tage {pfo(tg.iloc[k5:]):.2f} (Tageswerte);"
      f" schlechtester Trade {n.min():.0f} Bp, schlechtester Tag {tg.min():.0f} Bp, bester Tag {tg.max():.0f} Bp")
print("\n(4) Kosten: PF 2021-23 / 2024-26")
print("  " + " | ".join(f"{k} Bp: {kennz(H4, k, 2021, 2023)['PF']:.2f}/{kennz(H4, k, 2024, 2026)['PF']:.2f}" for k in (2, 4, 6, 8, 10, 15)))
H4["ny_std"] = MI[H4.j_ein.values] // 60; H4["we"] = WT[H4.j_ein.values] >= 5; H4["netto"] = H4.brutto - 2.0
print("\n(5) Wochenende vs. Werktag (2 Bp):", H4.groupby("we").netto.agg(["size", "mean"]).round(1).to_dict())
H4["block"] = pd.cut(H4.ny_std, [0, 4, 9, 16, 20, 24], right=False, labels=["0-4", "4-9:30", "9-16", "16-20", "20-24"])
print("    NY-Stunde (2 Bp, netto Bp je Trade):", H4.groupby("block").netto.agg(["size", "mean"]).round(1).to_dict())

# (6) Ticks 2026-03..11: Sekundenraster aus r626 (c = letzter Preis der Sekunde). Signal = Minutenschluss i (aus 1-Min-Daten bis Okt; Nov aus Ticks gebaut).
S = pd.read_parquet("daten/btc_1s_ticks_2026.parquet"); sec = S.index.values; sc = S.c.values; s0 = sec[0]
m1 = pd.Series(sc[59::60], index=sec[59::60] - 59)                                                       # 1-Min-Schluss aus Ticks (Minute beginnt bei Index)
lc_t = np.log(m1.values); lr = np.r_[np.nan, np.diff(lc_t)]
# Sigma: 1-Min-Klines bis Okt + Tick-Minuten danach zusammensetzen
K = pd.Series(np.log(g["C"]), index=t); KT = pd.Series(lc_t, index=m1.index); A = pd.concat([K, KT[KT.index > t[-1]]]).sort_index()
ta = A.index.values; la = A.values; lra = np.r_[np.nan, np.diff(la)]; lra[np.r_[False, np.diff(ta) != 60]] = np.nan
siga = pd.Series(lra).rolling(43200, min_periods=30000).std().shift(1).to_numpy(); za = np.full(len(ta), np.nan); okk = (ta[60:] - ta[:-60]) == 3600
za[60:][okk] = (la[60:][okk] - la[:-60][okk]) / (np.sqrt(60) * siga[60:][okk])
kand = np.flatnonzero((ta >= s0 + 3600) & (za <= -4))
preis = lambda ts: sc[int(ts - s0)] if 0 <= ts - s0 < len(sc) else np.nan
print(f"\n(6) Ticks 2026-03-01..11-17: Signale z<=-4 (eine Position, 60 Min):")
for v in (0, 5, 15, 30, 60):
    out = []; frei = -1
    for i in kand:
        te = ta[i] + 60 + v                                                                                   # Minutenschluss = ta[i]+60, plus Verzoegerung v s
        if te <= frei: continue
        e = preis(te); x = preis(te + 3600)
        if np.isfinite(e) and np.isfinite(x): out.append(dict(ts=te, brutto=(x - e) / e * 1e4)); frei = te + 3600
    X = pd.DataFrame(out); nn = X.brutto - 2.0
    print(f"  Verzoegerung {v:>2} s: N {len(X)}, brutto {X.brutto.mean():+.1f} Bp, netto(2 Bp) {nn.mean():+.1f} Bp, PF {pfo(nn):.2f}, Treffer {100 * (nn > 0).mean():.0f} %")
    if v == 0: X.assign(Zeit=pd.to_datetime(X.ts, unit="s")).to_csv("nacht/r628_tick_trades.csv", index=False)
# Abgleich mit 1-Min-Rechnung im selben Zeitraum (bis Okt)
H26 = H4[(t[H4.j_ein.values] >= s0) & (t[H4.j_ein.values] < t[-1] - 3600)]
print(f"  1-Min-Rechnung gleicher Zeitraum (bis 31.10.): N {len(H26)}, brutto {H26.brutto.mean():+.1f} Bp, PF(2 Bp) {pfo(H26.brutto - 2.0):.2f}")
