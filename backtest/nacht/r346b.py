# Runde 346b: ROBUSTHEIT der Absorptions-Familie aus r346 (2m, Docht-Delta <= -5 % Vol, POC unter Koerper, Bestaetigung B, Kill Zone, E2/E3).
# (1) Nachbarn: Kerze 1/1,5/2/2,5/3 Min, Schwelle 3/5/7/10 %, Fenster  (2) Ablation: jede Bedingung einzeln weglassen  (3) Long/Short, Monate, Bootstrap-Band.
import sys; sys.path.insert(0, "."); sys.path.insert(0, "nacht")
src = open("nacht/r346.py").read().split("GRID_S = ")[0]
src = src.replace("ci = (t - t930) // (N * 60000)", "ci = (t - t930) // int(N * 60000)").replace("ende = t930 + (np.arange(nC) + 1) * N * 60000", "ende = t930 + (np.arange(nC) + 1) * int(N * 60000)")
src = src.replace("g = np.full(len(t_s), 3 * N * 60000, np.int64)", "g = np.full(len(t_s), int(3 * N * 60000), np.int64)")
exec(src)
def signale2(K_, x_, conf, ohne=()):
    O, H, L, C, V, D, poc, du, do = (K_[k] for k in ("O", "H", "L", "C", "V", "D", "poc", "du", "do")); out = []
    for d in (1, -1):
        b = K_["ok"].copy()
        if "Farbe" not in ohne: b &= (C > O) if d == 1 else (C < O)
        if "Delta-Divergenz" not in ohne: b &= (D < 0) if d == 1 else (D > 0)
        if "POC" not in ohne: b &= (poc < np.minimum(O, C)) if d == 1 else (poc > np.maximum(O, C))
        if "Docht-Delta" not in ohne: b &= ((du <= -x_ * V) & (du < 0)) if d == 1 else ((do >= x_ * V) & (do > 0))
        for k in np.flatnonzero(b[:-1]):
            if not K_["ok"][k + 1]: continue
            c1 = C[k + 1]
            if conf == "keine" or ((c1 > C[k]) if d == 1 else (c1 < C[k])): out.append((k, d))
    return out
FEN = {"09:30-10:30": (570, 630), "Kill Zone 09:30-11:00": (570, 660), "10:00-11:00": (600, 660), "09:30-12:00": (570, 720)}
VAR = []
for N in (1, 1.5, 2, 2.5, 3): VAR.append(("Kerze", N, 0.05, "B", (), "Kill Zone 09:30-11:00"))
for x_ in (0.03, 0.07, 0.10): VAR.append(("Schwelle", 2, x_, "B", (), "Kill Zone 09:30-11:00"))
for fn in FEN: VAR.append(("Fenster", 2, 0.05, "B", (), fn))
for oh in (("Delta-Divergenz",), ("Docht-Delta",), ("POC",), ("Farbe",), ("Delta-Divergenz", "Docht-Delta"), ("Delta-Divergenz", "Docht-Delta", "POC")): VAR.append(("ohne " + "+".join(oh), 2, 0.05, "B", oh, "Kill Zone 09:30-11:00"))
VAR.append(("ohne Bestaetigung", 2, 0.05, "keine", (), "Kill Zone 09:30-11:00"))
erg = {}; t0 = time.time()
for ti, (tag, f) in enumerate(zip(TAGE, FILES)):
    x = pd.read_parquet(f, columns=["price", "size", "side", "t"])
    t930 = int(pd.Timestamp(f"{tag} 09:30", tz="America/New_York").tz_convert("UTC").value // 1_000_000)
    if (x.t >= t930).sum() < 1000: continue
    KC = {}
    for vi, (gr, N, x_, conf, oh, fn) in enumerate(VAR):
        if N not in KC: KC[N] = kerzen(x, N, t930)
        K_, ts, px = KC[N]; a0, a1 = FEN[fn]
        sg = [(k, d) for k, d in signale2(K_, x_, conf, oh) if K_["ende"][k + 1] >= t930 + (a0 - 570) * 60000]
        t_ende = t930 + (a1 - 570) * 60000
        for art in (1, 2):
            if not sg: continue
            a_ = auftraege(K_, sg, art, N)
            for rr in (1.0, 2.0, 3.0):
                r_, te = handel(ts, px, a_[0], a_[1], art, a_[2], a_[3], rr, a_[4], t_ende, 0.0)
                if len(r_):
                    dd = np.array([d for (k, d), t_ in zip(sg, a_[0])])  # Richtung je Signal (fuer Long/Short-Auswertung unten grob ueber Vorzeichen)
                    erg.setdefault((vi, art, rr), []).append((ti, r_))
    if ti % 40 == 0: print(tag, f"{time.time() - t0:.0f}s", flush=True)
pf = lambda v: v[v > 0].sum() / max(-v[v < 0].sum(), 1e-9); nT = len(TAGE); nL = int(nT * 2 / 3); KOM = 0.25
rows = []
for (vi, art, rr), lst in erg.items():
    gr, N, x_, conf, oh, fn = VAR[vi]; ti = np.concatenate([np.full(len(r), t) for t, r in lst]); v = np.concatenate([r for _, r in lst]) - KOM; L_ = ti < nL
    tp = pd.Series(v * 20).groupby(ti).sum().reindex(range(nT)).fillna(0)
    rng = np.random.default_rng(1); bs = [pf(v[rng.integers(0, len(v), len(v))]) for _ in range(500)]
    rows.append(dict(Gruppe=gr, Kerze=f"{N}m", Schwelle=f"{x_:.0%}", Fenster=fn, Einstieg="E2 Stop ueber Hoch" if art == 1 else "E3 Markt", CRV=f"1:{rr:.0f}", Zeitraum=f"{TAGE[0]} bis {TAGE[-1]}",
                     Trades=len(v), Trades_je_Tag=round(len(v) / nT, 2), Treffer=round((v > 0).mean(), 2), Pkt_je_Trade=round(v.mean(), 1), PF=round(pf(v), 2), PF_5_95=f"{np.percentile(bs, 5):.2f}-{np.percentile(bs, 95):.2f}",
                     PF_Lernen=round(pf(v[L_]), 2), PF_Test=round(pf(v[~L_]), 2), PnL_je_Tag_NQ=round(tp.mean()), PnL_je_Tag_MNQ=round(tp.mean() / 10 - len(v) / nT * 0.99 * 2, 1)))
R = pd.DataFrame(rows); R.to_csv("nacht/r346b_robust.csv", index=False); pd.set_option("display.width", 400); pd.set_option("display.max_rows", 200)
print(R[R.CRV == "1:3"].to_string(index=False)); print(); print(R[(R.CRV != "1:3") & (R.Gruppe.isin(["Kerze", "Fenster"]))].to_string(index=False))
