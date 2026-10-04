# Runde 399: Fehlersuche (Nutzer: "Tests sagen was anderes, finde bei dir den Fehler").
#   1) Gleiche Trades in TV-Export und Nachbau-ECHT paaren -> Unterschied in Einstieg vs Ausstieg zerlegen.
#   2) Ein Trade Tick fuer Tick zeigen (Kurs um den Signalzeitpunkt).
import sys; _s = open("nacht/r398_tv_export_pruefung.py").read(); exec(_s[:_s.rindex('\nif __name__')])
tage = list(pd.bdate_range("2026-09-14", "2026-09-24").strftime("%Y-%m-%d")); P_, M_ = [], []
for tg in tage:
    pxi, mi = lade_tag(tg); d0 = (pd.Timestamp(tg) - pd.Timestamp("2026-09-14")).days
    P_.append(pxi.astype(np.float64) * TK); M_.append(mi.astype(np.int64) + d0 * 1440)
px = np.concatenate(P_); am = np.concatenate(M_); Z = pd.Timestamp("2026-09-14")
tv = pd.read_csv("nacht/tv_export/tv_trades_aufbereitet.csv", parse_dates=["zeit"]); tv = tv[tv.zeit < "2026-09-24 16:00"].reset_index(drop=True)
E = sim(px, am, 3.0, 5, 5.0, False); ee = pd.DataFrame({"zeit": [Z + pd.Timedelta(minutes=int(m)) for m in E[:, 0]], "dir": E[:, 1].astype(int), "ein": E[:, 2], "aus": E[:, 3], "art": E[:, 4].astype(int)})
rows = []
for _, r in tv.iterrows():
    q = ee[(ee.zeit >= r.zeit - pd.Timedelta(minutes=1)) & (ee.zeit <= r.zeit + pd.Timedelta(minutes=1)) & (ee.dir == r.dir)]
    if len(q):
        x = q.iloc[0]; rows.append(dict(zeit=r.zeit, dir=r.dir, tv_ein=r.ein, echt_ein=x.ein, tv_aus=r.aus, echt_aus=x.aus, tv_art=r.art, echt_art=["Stop/BE", "Gegen-CHoCH", "Ende"][x.art],
                                    ein_nachteil=(x.ein - r.ein) * r.dir, aus_nachteil=(r.aus - x.aus) * r.dir, tv_pkt=r.pkt, echt_pkt=(x.aus - x.ein) * x.dir))
G = pd.DataFrame(rows); G.to_csv("nacht/r399_gepaarte_trades.csv", index=False)
print(f"Gepaarte Trades: {len(G)} von {len(tv)}")
print(f"TV-Export  Pkt/Trade {G.tv_pkt.mean():+.2f} | Nachbau echt Pkt/Trade {G.echt_pkt.mean():+.2f} | Unterschied {G.tv_pkt.mean() - G.echt_pkt.mean():+.2f}")
print(f"  davon Einstieg (echter Preis schlechter als TV-Preis): {G.ein_nachteil.mean():+.2f} Pkt/Trade | Median {G.ein_nachteil.median():+.2f} | echter Einstieg besser als TV in {(G.ein_nachteil < 0).mean():.0%} der Faelle")
print(f"  davon Ausstieg: {G.aus_nachteil.mean():+.2f} Pkt/Trade")
print(f"  gleiche Ausstiegsart in {(G.tv_art.str.startswith('SL') == (G.echt_art == 'Stop/BE')).mean():.0%} der Faelle")
print("\nVerteilung Einstiegs-Nachteil (Pkt):", np.percentile(G.ein_nachteil, [10, 25, 50, 75, 90]).round(2))
# 2) Ein Trade Tick fuer Tick
r = G.iloc[(G.ein_nachteil - G.ein_nachteil.median()).abs().argsort().iloc[0]]
m0 = int((r.zeit - Z).total_seconds() // 60)
print(f"\nBEISPIEL (typischer Trade): {r.zeit} {'LONG' if r.dir == 1 else 'SHORT'} | TV-Einstieg {r.tv_ein} | echter Einstieg {r.echt_ein} | TV {r.tv_pkt:+.2f} Pkt, echt {r.echt_pkt:+.2f} Pkt")
print("Minute (NY) | erster Tick | tiefster | hoechster | Schluss  (Renko 3 Pkt baut auf dem Schluss)")
for m in range(m0 - 3, m0 + 3):
    s = px[am == m]
    if len(s): print(f"{(Z + pd.Timedelta(minutes=m)).strftime('%m-%d %H:%M')} | {s[0]:9.2f} | {s.min():9.2f} | {s.max():9.2f} | {s[-1]:9.2f}")
