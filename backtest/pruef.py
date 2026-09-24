exec(open("/tmp/claude-0/-home-user-chat-trading/753563d0-4c33-5f8a-8539-feba54a2882c/scratchpad/mgc/prep.py").read())
import strat, strat2
LV = strat.levels_je_tag(L)
K = {n: lib.kerzen(mn, n) for n in (5, 15, 30, 60)}
A = {n: lib.atr(K[n], 14) for n in K}
TR = {n: strat2.trend_htf(mn, n) for n in (60, 240)}
KAND = {
 "A Fibonacci 30m NY 50%/Stop100%/2R +1h-Trend": strat2.mit_trend(strat2.fibonacci(K[30], A[30], 0.5, 1.0, "2.0", "ny"), *TR[60]),
 "A2 Fibonacci 30m NY 50%/Stop100%/-27% +1h-Trend": strat2.mit_trend(strat2.fibonacci(K[30], A[30], 0.5, 1.0, "-27", "ny"), *TR[60]),
 "B Kopf-Schulter 15m Messziel +1h-Trend": strat2.mit_trend(strat2.kopf_schulter(K[15], A[15], "schluss", "mess", "alle"), *TR[60]),
 "B2 Kopf-Schulter 15m Messziel ohne Filter": strat2.kopf_schulter(K[15], A[15], "schluss", "mess", "alle"),
 "C Ausbruch 30m Box12 2R +4h-Trend": strat2.mit_trend(strat2.ausbruch(K[30], A[30], 12, 2.0, "schluss", 2.0, "alle"), *TR[240]),
 "D Level+FVG 60m 3R": strat.level_fvg(K[60], L, LV, None, 2.0, 0.3, 3.0, 1.0, "alle"),
}
def pf(r): return r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.inf
def serie(r):
    b = c = 0
    for x in r: c = c + 1 if x < 0 else 0; b = max(b, c)
    return b
Q = [int(pd.Timestamp(x, tz="UTC").timestamp()) for x in ("2025-09-24", "2025-12-24", "2026-03-24", "2026-06-24", "2026-09-25")]
rng = np.random.default_rng(7)
out = {}
for name, a in KAND.items():
    tr = lib.backtest(SA, a)
    r = tr["R"].to_numpy()
    eq = np.cumsum(r); dd = (np.maximum.accumulate(eq) - eq).max()
    q = [round(pf(tr.loc[(tr.t >= Q[i]) & (tr.t < Q[i + 1]), "R"]), 2) for i in range(4)]
    # Zufallsrichtung: gleiche Zeitpunkte, Richtung gewuerfelt
    zuf = []
    for s in range(20):
        b = a.copy(); b["dir"] = rng.choice([-1, 1], len(b))
        if (b["typ"] == 1).any():   # Limit: Preis an Richtung spiegeln ist nicht sinnvoll -> nur Market-Kandidaten
            pass
        t2 = lib.backtest(SA, b); zuf.append(pf(t2["R"]) if len(t2) else np.nan)
    # Kosten-Stress: 2 Ticks Schlupf mehr + doppelte Gebuehr
    tr2 = tr.copy(); tr2["R2"] = (tr2["usd"] - 2 * lib.TICK * lib.PV - lib.FEE) / tr2["risiko"]
    print(f"\n{name}\n  Trades {len(tr)} ({len(tr)/12:.1f}/Monat) | Treffer {np.mean(r>0):.0%} | PF(R) {pf(r):.2f} | Summe {r.sum():.1f} R"
          f" | max. DD {dd:.1f} R | laengste Verlustserie {serie(r)}"
          f"\n  PF je Quartal {q} | Zufallsrichtung PF median {np.nanmedian(zuf):.2f} (max {np.nanmax(zuf):.2f})"
          f" | mit doppelten Kosten PF {pf(tr2['R2'].to_numpy()):.2f}"
          f" | Stop im Schnitt {tr['stop'].mean():.1f} Pkt = {tr['stop'].mean()*lib.PV:.0f} $/MGC")
    grund = tr["grund"].map({1: "Stop", 2: "Ziel", 3: "Tagesschluss"}).value_counts().to_dict(); print("  Ausstiege", grund)
    out[name] = tr
pd.to_pickle(out, lib.HIER + "kand_trades.pkl")
