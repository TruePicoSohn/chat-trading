# Prop-Konto-Simulation (MFFU Rapid EOD 50K / Lucid Flex 50K) mit echten Trade-Folgen der Gold-Strategien.
# Eval: Ziel +3.000 $, Max-Verlust 2.000 $ EOD-nachlaufend (stoppt bei Startkapital), Konsistenz bester Tag <= 30 % (MFFU) / 50 % (Lucid).
# Funded: gleiche Verlustgrenze; MFFU: Auszahlung erst ueber 2.100 $ Puffer, dann je >= 500 $; Lucid: kein Puffer (Annahme), je >= 500 $.
import io, contextlib, numpy as np, pandas as pd, itertools
with contextlib.redirect_stdout(io.StringIO()):
    exec(open("alle4.py").read().split("PR = [")[0])
import alle
def trades(prio, korb, fib_ziel=2.0):
    if fib_ziel != 2.0:
        a = ms(strat2.mit_trend(strat2.fibonacci(K30, A30, 0.618, 1.0, str(fib_ziel), "ny", puf=3*tick), *TR240)).sort_values("t").reset_index(drop=True)
        a["bis"] = np.minimum(a.bis, a.t.shift(-1).fillna(2**62).astype(np.int64) - 1)
        tr = lib.backtest(SA, a, tick=tick, pv=pv, fee=1.24); nr = NAMEN.index("Fibonacci 30m")
        alt = alle.E; alle.E = pd.concat([alt[alt.s != nr], pd.DataFrame({"j": np.searchsorted(T, tr.t_ein.to_numpy().astype(np.int64)), "ein": tr.ein.to_numpy(),
                         "dir": tr.dir.to_numpy(), "stop": tr.stop.to_numpy(), "ziel": tr.ziel.to_numpy(), "s": nr})]).sort_values(["j", "s"]).reset_index(drop=True)
        t2 = alle.kombi(prio, korb, True, prio); alle.E = alt
    else:
        t2 = alle.kombi(prio, korb, True, prio)
    t2["datum"] = pd.to_datetime(t2.t1, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    return t2[["datum", "R"]]

def sim(tr, risiko, firma, tagescap=None, tagesstop=None, eval_max=120, funded_tage=180):
    kons = 0.30 if firma == "MFFU" else 0.50; puffer = 2100 if firma == "MFFU" else 0
    # Tagesergebnisse (mit Tages-Gewinn-/Verlust-Stopp: weitere Trades des Tages entfallen)
    rows = []
    for dt, g in tr.groupby("datum"):
        s = 0.0
        for r in g.R.to_numpy() * risiko:
            s += r
            if (tagescap and s >= tagescap) or (tagesstop and s <= -tagesstop): break
        rows.append((dt, s))
    tag = pd.Series(dict(rows)).sort_index()
    alleTage = pd.date_range(tag.index[0], tag.index[-1], freq="B"); tag = tag.reindex(alleTage, fill_value=0.0)
    v = tag.to_numpy(); n = len(v); starts = range(0, n - eval_max - funded_tage, 5)
    res = []
    for s0 in starts:
        # ---- Eval
        bal = 0.0; hoch = 0.0; best = 0.0; ok = None; i = s0
        while i < s0 + eval_max:
            bal += v[i]; best = max(best, v[i]); hoch = max(hoch, bal)
            grenze = min(hoch - 2000, 0.0)
            if bal <= grenze: ok = False; break
            if bal >= 3000 and best <= kons * bal: ok = True; break
            i += 1
        if ok is None: res.append(dict(ergebnis="Zeit", tage=eval_max)); continue
        if not ok: res.append(dict(ergebnis="geplatzt", tage=i - s0 + 1)); continue
        # ---- Funded
        f0 = i + 1; bal = 0.0; hoch = 0.0; ausgez = 0.0; zahl = 0; letzte = 0.0; platzt = False; erste = None
        for k in range(f0, min(f0 + funded_tage, n)):
            bal += v[k]; hoch = max(hoch, bal); grenze = min(hoch - 2000, 0.0)
            if bal <= grenze: platzt = True; break
            frei = bal - puffer
            if frei >= 500 and bal - letzte >= 500:
                betrag = frei; ausgez += 0.9 * betrag; bal -= betrag; hoch = min(hoch, bal) if puffer == 0 else hoch - betrag; letzte = bal; zahl += 1
                erste = erste or (k - f0 + 1)
        res.append(dict(ergebnis="bestanden", tage=i - s0 + 1, auszahlungen=zahl, ausgezahlt=ausgez, funded_geplatzt=platzt, erste_auszahlung=erste))
    r = pd.DataFrame(res)
    b = r[r.ergebnis == "bestanden"]
    return dict(konten=len(r), bestanden=(r.ergebnis == "bestanden").mean(), geplatzt=(r.ergebnis == "geplatzt").mean(),
                zeit=(r.ergebnis == "Zeit").mean(), tage_bis_bestanden=b.tage.median() if len(b) else np.nan,
                mit_auszahlung=(b.auszahlungen > 0).mean() * (r.ergebnis == "bestanden").mean() if len(b) else 0,
                ausgezahlt_je_konto=r.get("ausgezahlt", pd.Series(dtype=float)).fillna(0).sum() / len(r),
                tage_bis_1_auszahlung=b.erste_auszahlung.median() if len(b) else np.nan)

if __name__ == "__main__":
    TR = {"Fib+Korb 30m": trades(["Fibonacci 30m"], True),
          "Fib+Korb 30m, Fib-Ziel 1R": trades(["Fibonacci 30m"], True, 1.0),
          "nur Fibonacci 30m": trades(["Fibonacci 30m"], False),
          "Kern+Fib+Korb 1m": trades(["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Fibonacci 30m"], True),
          "Kern+Fib 1m (ohne Korb)": trades(["COMEX-Ausbruch", "News 10:00", "FOMC 14:00", "Fibonacci 30m"], False)}
    for k, t in TR.items(): print(k, "Trades", len(t), "WR", round((t.R > 0).mean(), 2), flush=True)
    rows = []
    for (nm, tr), firma, risiko, (cap, stp) in itertools.product(TR.items(), ("MFFU", "Lucid"), (75, 100, 150, 200),
                                                                    ((None, None), (800, None), (800, 500))):
        rows.append(dict(strategie=nm, firma=firma, risiko=risiko, tagescap=cap or 0, tagesstop=stp or 0, **sim(tr, risiko, firma, cap, stp)))
    e = pd.DataFrame(rows); e.to_pickle("prop.pkl")
    pd.set_option("display.width", 260); pd.set_option("display.max_rows", 300)
    for firma in ("MFFU", "Lucid"):
        x = e[e.firma == firma].sort_values("ausgezahlt_je_konto", ascending=False)
        print("\n====", firma, "- beste 15 nach Auszahlung je gestartetem Konto")
        print(x.head(15).drop(columns="firma").to_string(index=False, float_format=lambda v: f"{v:.2f}"))
