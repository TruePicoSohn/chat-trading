# r584: BESTAETIGUNGSTEST auf den NEU geladenen Tick-Tagen (Databento, Konto 3, bestellt 25.11.2026): N1 = 2025-03-14..2025-10-22, N2 = 2026-02-11..2026-09-20.
# VORAB festgelegt (Commit VOR dem Eintreffen der Daten). Regeln UNVERAENDERT:
#   T1-T4 exakt wie r583 (Grenzen/z-Werte aus nacht/r583_grenzen.json = Block 0+1), Indikatoren nur aus Vergangenheit, Tick-Ausfuehrung, 30 Min halten, Kosten.
#   FVG-Familie wie r579 (Kerzen/Level aus Ticks, Puffer 0,1 ATR, 12 Kerzen, Tick-Ausfuehrung): A0 10m 2R, A1 10m MSNR-Tag, A1 10m MSNR-4h, A1 30m MSNR-Tag.
# EHRLICH: echte Aussertests sind T1 (Grossauftraege) und T3 (Absorption) - Tick-Information dieser Tage floss nie in eine Auswahl. T2 (Momentum) und die FVG-Familie
#   wurden mit Minutendaten ausgewaehlt, die diese Zeitraeume enthielten -> fuer sie nur Praezisionspruefung auf Ticks.
# VORAB-URTEIL: bestaetigt, wenn PF >= 1,10 in N1 UND N2 mit N >= 100 je Abschnitt (Gegenrichtung als Kontrolle mit ausgegeben).
import sys, os, json, time, warnings; sys.path.insert(0, "nacht"); sys.path.insert(0, "/home/user/btc"); warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
g3 = {"__name__": "modul"}; exec(open("nacht/r583_tick_strategien.py").read().rsplit('if __name__ == "__main__":', 1)[0], g3)
g9 = {"__name__": "modul"}; exec(open("nacht/r579_tick_fvg.py").read().rsplit('if __name__ == "__main__":', 1)[0], g9)
g2 = g3["g2"]; pf = g3["pf"]; GR = json.load(open("nacht/r583_grenzen.json"))
ABSCHNITTE = {"N1": ("2025-03-14", "2025-10-22"), "N2": ("2026-02-11", "2026-09-20")}
tagnr = lambda s: (pd.Timestamp(s) - pd.Timestamp("2000-01-01")).days

if __name__ == "__main__":
    t0 = time.time()
    K = g2["mikro_bauen"](); print(f"Mikro-Minuten neu gebaut: {len(K)} ({time.time() - t0:.0f}s)", flush=True)
    os.system("python3 nacht/tick_basis.py > /dev/null 2>&1"); print(f"tick_1m neu gebaut ({time.time() - t0:.0f}s)", flush=True)
    fehl = [(n, a, b) for n, (a, b) in ABSCHNITTE.items() if not ((K.tag >= tagnr(a)) & (K.tag <= tagnr(b))).any()]
    if fehl: raise SystemExit(f"Daten fehlen noch fuer {fehl}")
    zeilen = []
    # ---- T1-T4 (durchgehende Reihe; Indikatoren kausal)
    B = K.sort_values("t").reset_index(drop=True); F = g2["merkmale"](B); mi = B.mi.to_numpy(); sd = pd.Series(np.r_[np.nan, np.diff(B.c_a.to_numpy())]).rolling(60, min_periods=30).std().to_numpy()
    sig = {"T1": F["Gross-Imbalance 60"], "T2": F["Rendite 60"], "T3": -F["Fluss ohne Preis 60"]}
    sig["T4"] = np.mean(np.c_[[(sig[k] - GR["z_par"][k][0]) / GR["z_par"][k][1] for k in ("T1", "T2", "T3")]].T, axis=1)
    gr = {k: tuple(v) for k, v in GR["grenzen"].items()}
    for n, (a, b) in ABSCHNITTE.items():
        ok = (mi >= 575) & (mi < 900) & (B.tag.to_numpy() >= tagnr(a)) & (B.tag.to_numpy() <= tagnr(b)); nt = len(np.unique(B.tag[ok]))
        E = g3["tick_ausfuehrung"](B, sig, ok, sd, gr)
        for k, (m, g) in E.items():
            zeilen.append({"Strategie": k, "Abschnitt": n, "Tage": nt, "N": len(m), "Trades/Tag": round(len(m) / max(nt, 1), 2), "PF": round(pf(m), 2), "Pkt/Trade": round(m.mean(), 2) if len(m) else np.nan,
                           "$ je MNQ": round(m.sum() * 2), "PF gegen": round(pf(g), 2)})
        print(f"T1-T4 {n} fertig ({time.time() - t0:.0f}s)", flush=True)
    # ---- FVG-Familie auf Ticks (durchgehende Reihe -> ein Lauf)
    Kt = g9["tick_daten"](); pk = "/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/tick_voll.parquet"; Kt.to_parquet(pk)
    D, LV = g9["g8"]["laden"](pk); S = g9["g8"]["setups_alle"](D, LV, 0.1, 12)
    FV = {"F A0 10m 2R": "A0 FVG 10m Kante Ziel 2R", "F A1 10m MSNR-Tag": "A1 FVG 10m Kante Ziel MSNR-Tag", "F A1 10m MSNR-4h": "A1 FVG 10m Kante Ziel MSNR-4h",
          "F A1 30m MSNR-Tag": "A1 FVG 30m Kante Ziel MSNR-Tag"}
    for n, (a, b) in ABSCHNITTE.items():
        SX = {}
        for k, nm in FV.items():
            X = S[nm]; tg = D["TAG"][np.minimum(X[:, 0].astype(int), len(D["TAG"]) - 1)]; SX[k] = X[(tg >= tagnr(a)) & (tg <= tagnr(b))]
        TR = g9["tick_lauf_alle"](D, Kt, SX); nt = len(np.unique(D["TAG"][(D["TAG"] >= tagnr(a)) & (D["TAG"] <= tagnr(b)) & (D["MI"] >= 570) & (D["MI"] < 960)]))
        for k, (m, g) in TR.items():
            zeilen.append({"Strategie": k, "Abschnitt": n, "Tage": nt, "N": len(m), "Trades/Tag": round(len(m) / max(nt, 1), 2), "PF": round(pf(m), 2), "Pkt/Trade": round(m.mean(), 2) if len(m) else np.nan,
                           "$ je MNQ": round(m.sum() * 2), "PF gegen": round(pf(g[~np.isnan(g)]), 2)})
        print(f"FVG {n} fertig ({time.time() - t0:.0f}s)", flush=True)
    os.remove(pk)
    Z = pd.DataFrame(zeilen); Z.to_csv("nacht/r584_bestaetigung_neu.csv", index=False); pd.set_option("display.width", 200); print(Z.to_string(index=False))
    for k in Z.Strategie.unique():
        X = Z[Z.Strategie == k]; ok = (X.PF >= 1.10).all() and (X.N >= 100).all()
        art = "AUSSERTEST" if k in ("T1", "T3") else "nur Praezisionspruefung"
        print(f"VORAB-URTEIL {k} ({art}): {'BESTAETIGT' if ok else 'nicht bestaetigt'} (PF N1/N2 {X.PF.tolist()}, N {X.N.tolist()})")
    print(f"Laufzeit {time.time() - t0:.0f}s")
