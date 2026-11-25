# r580: Orderflow-Filter (nur mit Ticks moeglich) fuer die FVG-Kante-Familie, rein auf Tick-Basis wie r579 (Kerzen/Level je Block aus Ticks, Tick-Ausfuehrung).
# Basis-Varianten (5): A0 FVG-Kante Ziel 2R auf 10/15/30 Min, A1 10 Min Ziel MSNR-4h, A1 10 Min Ziel MSNR-Tag (Puffer 0,1 ATR, 12 Kerzen).
# Filter (VORAB): OF1 Delta der Verdraengungskerze in FVG-Richtung: passt > +10 % des Volumens, Gegenteil < 0.
#                 OF2 Delta der 5 Minuten VOR dem Fill (Ticks) in Trade-Richtung: passt >= 0, Gegenteil < 0.
#                 OF3 Netto-Volumen der Grossauftraege (>= 10 Kontrakte) in der Verdraengungskerze in FVG-Richtung: passt > 0, Gegenteil < 0.
# Gemessen an den ausgefuehrten Trades der Basis (Aufteilung nach Filterwert). VORAB-URTEIL je Filter: hilft, wenn PF(passt) > PF(Gegenteil) in mind. 4 von 5
# Basis-Varianten UND in allen drei Daten-Bloecken (Trades der 5 Basen zusammengefasst). Kleine Stichprobe -> bestenfalls Hypothese fuer spaetere Tick-Daten.
import sys, os, time, warnings; sys.path.insert(0, "nacht"); warnings.filterwarnings("ignore")
exec(open("nacht/r579_tick_fvg.py").read().split('if __name__ == "__main__":')[0])
BASEN = ["A0 FVG 10m Kante Ziel 2R", "A0 FVG 15m Kante Ziel 2R", "A0 FVG 30m Kante Ziel 2R", "A1 FVG 10m Kante Ziel MSNR-4h", "A1 FVG 10m Kante Ziel MSNR-Tag"]

def lauf_mit_info(D, K, SX):
    TS = K.t.to_numpy(np.int64); OFF = K.off.to_numpy(); TAGb = D["TAG"]; MIb = D["MI"]; erg = {nm: [] for nm in SX}; tagliste = {}
    for nm, X in SX.items():
        for s in np.argsort(X[:, 0], kind="stable"):
            i = int(X[s, 0])
            if i < len(TS): tagliste.setdefault(int(TAGb[i]), []).append((i, nm, s))
    for tg in sorted(tagliste):
        dat = (pd.Timestamp("2000-01-01") + pd.Timedelta(days=tg)).strftime("%Y-%m-%d"); f = TICKS.get(dat)
        if f is None: continue
        dd = lies(f); t = dd.t.to_numpy(np.int64); p = dd.price.to_numpy(np.float64)
        sg = np.where(dd.side.to_numpy() == "B", 1.0, np.where(dd.side.to_numpy() == "A", -1.0, 0.0)) * dd["size"].to_numpy(np.float64); cs = np.r_[0.0, np.cumsum(sg)]
        t_ende = int(pd.Timestamp(f"{dat} 15:55", tz="America/New_York").tz_convert("UTC").value); zustand = {}
        for i, nm, s in sorted(tagliste[tg]):
            X = SX[nm]; frei_ns, tag_n = zustand.get(nm, (0, 0)); t0 = int(TS[i]) * 10**9
            if t0 < frei_ns or tag_n >= 3 or MIb[i] >= 955: continue
            k0 = np.searchsorted(t, t0)
            if k0 >= len(t): continue
            d = int(X[s, 1]); e = X[s, 3] - OFF[i]; sl = X[s, 4] - OFF[i]; t_abl = int(TS[min(int(X[s, 6]), len(TS) - 1)]) * 10**9
            res, j, kx = tick_trade(t, p, k0, d, 0, e, sl, 0.0, t_abl, t_ende)
            if j < 0: continue
            R = (e - sl) * d
            if R < 4 or R > 150: continue
            rr = X[s, 5]; tp = e + d * rr * R if rr > 0 else 0.0
            r_m, kx = tick_ausstieg(t, p, j, d, e, sl, tp, t_ende)
            if np.isnan(r_m): continue
            a5 = np.searchsorted(t, t[j] - 300 * 10**9); delta5 = (cs[j] - cs[a5]) * d               # Trades VOR dem Fill-Trade (Index j ausgeschlossen)
            erg[nm].append((s, r_m - KOM, delta5)); zustand[nm] = (int(t[kx]) + 1, tag_n + 1)
    return erg

def verdraengung(D, Kb, X, tf):
    """OF1/OF3 je Setup aus der Verdraengungskerze (Kerze vor der FVG-Bestaetigungskerze) der Zeitebene tf."""
    o, h, l, c, i0, i1 = I.tf_kerzen(D, tf); vb, va, v = (np.add.reduceat(Kb[x].to_numpy(np.float64), i0) for x in ("vb", "va", "v"))
    vbg, vag = (np.add.reduceat(Kb[x].to_numpy(np.float64), i0) for x in ("vbg", "vag"))
    k = np.searchsorted(i1, X[:, 0].astype(np.int64) - 1); assert (i1[k] == X[:, 0] - 1).all(); kv = k - 1; d = X[:, 1]
    return d * (vb[kv] - va[kv]) / np.maximum(v[kv], 1), d * (vbg[kv] - vag[kv])

if __name__ == "__main__":
    t0 = time.time(); K = tick_daten(); pk = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/tick_block.parquet"; zeilen = []
    for b in sorted(K.block.unique()):
        Kb = K[K.block == b].reset_index(drop=True); Kb.to_parquet(pk); D, LV = g8["laden"](pk); S = g8["setups_alle"](D, LV, 0.1, 12)
        tage_b = np.unique(D["TAG"][(D["MI"] >= 570) & (D["MI"] < 960)]); ab_tag = tage_b[min(10, len(tage_b) - 1)]; SX = {}; OF = {}
        for nm in BASEN:
            X = S[nm]; X = X[D["TAG"][np.minimum(X[:, 0].astype(int), len(D["TAG"]) - 1)] >= ab_tag]; SX[nm] = X
            OF[nm] = verdraengung(D, Kb, X, int(nm.split("FVG ")[1].split("m")[0]))
        ER = lauf_mit_info(D, Kb, SX)
        for nm in BASEN:
            for s, r, d5 in ER[nm]: zeilen.append({"Basis": nm, "Block": b, "R": r, "OF1": OF[nm][0][s], "OF2": d5, "OF3": OF[nm][1][s]})
        print(f"Block {b} fertig ({time.time() - t0:.0f}s)", flush=True)
    T = pd.DataFrame(zeilen); T.to_csv("nacht/r580_orderflow_trades.csv", index=False); os.remove(pk)
    klasse = {"OF1": (lambda x: x > 0.10, lambda x: x < 0), "OF2": (lambda x: x >= 0, lambda x: x < 0), "OF3": (lambda x: x > 0, lambda x: x < 0)}
    pd.set_option("display.width", 220)
    for of, (passt, gegen) in klasse.items():
        z = []
        for nm in BASEN + ["alle 5"]:
            X = T if nm == "alle 5" else T[T.Basis == nm]; P_ = X[passt(X[of])]; G_ = X[gegen(X[of])]
            z.append({"Basis": nm, "N": len(X), "PF ohne": round(pf(X.R.to_numpy()), 2), "N passt": len(P_), "PF passt": round(pf(P_.R.to_numpy()), 2),
                      "N Gegenteil": len(G_), "PF Gegenteil": round(pf(G_.R.to_numpy()), 2),
                      **{f"Block {b} passt/gegen": f"{pf(P_[P_.Block == b].R.to_numpy()):.2f}/{pf(G_[G_.Block == b].R.to_numpy()):.2f}" for b in sorted(T.Block.unique())}})
        Z = pd.DataFrame(z); print(f"\n{of}:"); print(Z.to_string(index=False))
        basen_ok = (Z.iloc[:5]["PF passt"] > Z.iloc[:5]["PF Gegenteil"]).sum(); alle = T
        bloecke_ok = all(pf(alle[(alle.Block == b) & passt(alle[of])].R.to_numpy()) > pf(alle[(alle.Block == b) & gegen(alle[of])].R.to_numpy()) for b in sorted(T.Block.unique()))
        print(f"VORAB-URTEIL {of}: passt > Gegenteil in {basen_ok}/5 Basen, in allen Bloecken: {bloecke_ok} -> {'HILFT (Hypothese)' if basen_ok >= 4 and bloecke_ok else 'hilft nicht'}")
    print(f"Laufzeit {time.time() - t0:.0f}s")
