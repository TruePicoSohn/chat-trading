# r561: Intraday-Momentum auf Nasdaq-100 1-Min 2020-2026 (Ersatz fuer MNQ, daten/nq_1m_hd.parquet)
# Gao/Han/Li/Zhou (JFE 2018): Rendite der ersten halben Stunde (bzw. Vortagesschluss -> 10:00) sagt die letzte halbe Stunde voraus.
# Varianten: Signalfenster -> Handelsfenster (NY-Zeit), Einstieg zum Kurs am Fensterbeginn, Ausstieg am Fensterende. MFFU-tauglich (vor 16:00 flach).
# Kosten MNQ 1,74 Pkt je Rundturn (2,48 $ Kommission + 2 Ticks). Kontrolle: Zufallsrichtung (500x), Jahr fuer Jahr.
import numpy as np, pandas as pd
K = pd.read_parquet("daten/nq_1m_hd.parquet")
ny = K.index.tz_localize("UTC").tz_convert("America/New_York")
K = K.set_axis(ny.tz_localize(None)); K = K[K.index.dayofweek < 5]
c = K.c; tag = K.index.normalize(); hm = K.index.hour * 100 + K.index.minute
KOST = 1.74
def kurs_um(hhmm):       # Schlusskurs der Minute VOR hhmm (= Kurs zum Zeitpunkt hhmm), je Tag
    h, m = divmod(hhmm, 100); vor = h * 60 + m - 1; hv, mv = divmod(vor, 60)
    s = c[hm == hv * 100 + mv]; return pd.Series(s.to_numpy(), index=s.index.normalize())
schluss_vt = kurs_um(1600).shift(1)
zeilen = []; rng = np.random.default_rng(7)
for name, (s0, s1), (h0, h1) in [("09:30-10:00 -> 15:30-16:00", (930, 1000), (1530, 1600)),
                                  ("VT-Schluss-10:00 -> 15:30-16:00", ("vt", 1000), (1530, 1600)),
                                  ("09:30-15:30 -> 15:30-16:00", (930, 1530), (1530, 1600)),
                                  ("VT-Schluss-15:30 -> 15:30-16:00", ("vt", 1530), (1530, 1600)),
                                  ("09:30-15:00 -> 15:00-16:00", (930, 1500), (1500, 1600)),
                                  ("09:30-12:00 -> 12:00-16:00", (930, 1200), (1200, 1600)),
                                  ("09:30-15:30 -> 15:30-15:55", (930, 1530), (1530, 1555))]:
    a = schluss_vt if s0 == "vt" else kurs_um(s0); b = kurs_um(s1); e = kurs_um(h0); x = kurs_um(h1)
    d = pd.concat({"a": a, "b": b, "e": e, "x": x}, axis=1).dropna()
    d = d[(d.b - d.a).abs() > 0]
    s = np.sign(d.b - d.a); g = s * (d.x - d.e); n = g - KOST
    zuf = np.array([np.mean(rng.choice([-1, 1], len(d)) * (d.x - d.e) - KOST) for _ in range(500)])
    jr = n.groupby(n.index.year).sum()
    zeilen.append({"Variante": name, "Tage": len(d), "brutto Pkt/Trade": round(g.mean(), 2), "netto Pkt/Trade": round(n.mean(), 2),
                   "Treffer%": round(100 * (n > 0).mean()), "PF": round(n[n > 0].sum() / -n[n < 0].sum(), 2), "t": round(g.mean() / g.std() * np.sqrt(len(g)), 2),
                   "Rang Zufall%": round(100 * (zuf < n.mean()).mean()), "netto Pkt je Jahr": " ".join(f"{y%100}:{v:+.0f}" for y, v in jr.items())})
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 120)
print(pd.DataFrame(zeilen).to_string(index=False))
print("\n1 MNQ = 2 $ je Punkt. Ø Bewegung 15:30-16:00 (Betrag):", round((kurs_um(1600) - kurs_um(1530)).abs().mean(), 1), "Pkt")
